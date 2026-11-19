"""Register the utility plan sheets to the lotification sheet (page 3).

Each plan sheet repeats sheet 3's base plan. Line ends shared with sheet 3 are matched,
first by the single shift most of them agree on (as for sheet 4 in read_sheet4_grades.py),
then refined with scale and rotation by iterated nearest-neighbour least squares. Sheet 3
is already tied to survey coordinates, so a point on any registered sheet reaches the ground
through sheet 3. For the sewer sheet, the manhole symbols are placed on the ground and
compared with the existing sewer traces.

Writes scripts/data/utility-sheet-registration.json. Nothing in the plan or viewer changes.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_sheet_lots as register
from data_tolerance import differences
from extract_sheet_lots import PLAN_PDF
from read_sheet4_grades import line_ends, sheet3_offset
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'scripts/data/utility-sheet-registration.json'
CANDIDATES = 'src/data/registered_candidates.json'
SHEET3_PAGE = 3
SHEETS = {5: 'Streets', 12: 'Stormwater', 17: 'Sanitary sewer', 18: 'Potable water',
          26: 'Primary electrical', 27: 'Secondary electrical', 30: 'Electrical easements'}
REFINE_RADII_PT = (3.0, 1.5, 0.8, 0.4, 0.4, 0.4)  # nearest-neighbour reach, shrinking as the fit settles
MATCH_PT = 0.4
SEWER_PAGE = 17
MANHOLE_RING_PT = (8.5, 10.0)  # the project's manholes are filled rings about 9.1-9.4 pt across
REBUILD_TOLERANCE = 0.01


def nearest(points, targets, chunk=400):
    """Index of and distance to the nearest target for each point (brute force, numpy only)."""
    index, distance = np.empty(len(points), int), np.empty(len(points))
    for i in range(0, len(points), chunk):
        d = np.hypot(*(points[i:i+chunk, None, :]-targets[None, :, :]).transpose(2, 0, 1))
        index[i:i+chunk], distance[i:i+chunk] = d.argmin(1), d.min(1)
    return index, distance


def fit_similarity(source, target):
    """Least-squares scale, rotation and shift taking source points onto target points, as complex numbers."""
    a = source[:, 0]+1j*source[:, 1]
    b = target[:, 0]+1j*target[:, 1]
    ca, cb = a-a.mean(), b-b.mean()
    scale_rotation = (np.conj(ca)@cb)/(np.conj(ca)@ca)
    return scale_rotation, b.mean()-scale_rotation*a.mean()


def apply(transform, points):
    scale_rotation, shift = transform
    z = scale_rotation*(points[:, 0]+1j*points[:, 1])+shift
    return np.column_stack([z.real, z.imag])


def register_sheet(sheet3, sheet):
    """Transform from a sheet's page points to sheet 3's, with its match statistics."""
    shift = sheet3_offset(sheet3, sheet)
    target, source = line_ends(sheet3), line_ends(sheet)
    transform = (1+0j, shift['x']+1j*shift['y'])
    for radius in REFINE_RADII_PT:
        index, distance = nearest(apply(transform, source), target)
        matched = distance < radius
        if matched.sum() < 10:
            break
        transform = fit_similarity(source[matched], target[index[matched]])
    index, distance = nearest(apply(transform, source), target)
    matched = distance < MATCH_PT
    used = source[matched]
    extent = np.ptp(source, axis=0)
    scale_rotation, offset = transform
    return transform, {
        'shift_only': {'x': shift['x'], 'y': shift['y'], 'matched_points': shift['matched_points'], 'rms_pt': shift['rms_pt']},
        'scale': round(float(abs(scale_rotation)), 6),
        'rotation_deg': round(float(np.degrees(np.angle(scale_rotation))), 4),
        'coefficients': [round(float(v), 6) for v in (scale_rotation.real, scale_rotation.imag, offset.real, offset.imag)],
        'matched_points': int(matched.sum()),
        'line_ends': int(len(source)),
        'rms_pt': round(float(np.sqrt((distance[matched]**2).mean())), 3),
        'matched_extent_share': [round(float(v), 2) for v in np.ptp(used, axis=0)/extent],
    }


def manholes(sewer_sheet, transform, coefficients, root=ROOT):
    """Project manhole symbols on the sewer sheet and measure them against the existing sewer traces."""
    plan = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))
    project = lambda pts: [register.FROM_GEOGRAPHIC.transform(lon, lat) for lat, lon in pts]
    traces = unary_union([LineString(project(f['coordinates'])) for f in plan['features'] if f['kind'] == 'sewer'])
    found = []
    for path in sewer_sheet:
        r = path['rect']
        curves = sum(1 for item in path['items'] if item[0] == 'c')
        if path['type'] != 'f' or curves < 8 or abs(r.width-r.height) > 0.5:
            continue
        if MANHOLE_RING_PT[0] <= r.width <= MANHOLE_RING_PT[1]:
            page = np.array([[(r.x0+r.x1)/2, (r.y0+r.y1)/2]])
            easting, northing = register.project_point(tuple(apply(transform, page)[0]), coefficients)
            found.append({'page_pt': [round(float(v), 1) for v in page[0]],
                          'easting': round(easting, 2), 'northing': round(northing, 2),
                          'to_existing_trace_m': round(traces.distance(Point(easting, northing)), 2)})
    found.sort(key=lambda m: (m['page_pt'][1], m['page_pt'][0]))
    distances = np.array([m['to_existing_trace_m'] for m in found])
    return {'count': len(found),
            'to_existing_trace_m': {'median': round(float(np.median(distances)), 2),
                                    'p90': round(float(np.percentile(distances, 90)), 2),
                                    'max': round(float(distances.max()), 2)},
            'manholes': found}


def build(root=ROOT):
    pdf = root/PLAN_PDF
    plan = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))
    coefficients = plan['registration']['coefficients']
    metres_per_pt = abs(complex(coefficients[2], coefficients[3])) if len(coefficients) == 4 else None
    with pymupdf.open(pdf) as document:
        for page in [SHEET3_PAGE, *SHEETS]:
            document[page-1].remove_rotation()
        sheet3 = document[SHEET3_PAGE-1].get_drawings()
        sheets, transforms, drawings = {}, {}, {}
        for page, name in SHEETS.items():
            drawings[page] = document[page-1].get_drawings()
            transforms[page], stats = register_sheet(sheet3, drawings[page])
            sheets[str(page)] = {'name': name, **stats}
    return {
        'note': 'Generated by scripts/register_utility_sheets.py. Page points on each sheet map to sheet 3 page points '
                'by x3 = a*x - b*y + c, y3 = b*x + a*y + d with coefficients [a, b, c, d]; sheet 3 maps to EPSG:32161 '
                'through src/data/registered_candidates.json.',
        'source_pdf': PLAN_PDF,
        'source_sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
        'metres_per_pt': None if metres_per_pt is None else round(metres_per_pt, 6),
        'sheets': sheets,
        'sewer_manholes': manholes(drawings[SEWER_PAGE], transforms[SEWER_PAGE], coefficients, root),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded registration is out of date')
    args = parser.parse_args()
    record = build()
    target = ROOT/RECORD
    if args.check:
        changed = differences(json.loads(target.read_text(encoding='utf-8')), record, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{RECORD} is out of date. Review the change and regenerate.')
    else:
        target.write_text(json.dumps(record, indent=1, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
    for page, sheet in record['sheets'].items():
        print(f"sheet {page:>2} {sheet['name']:<21} scale {sheet['scale']:.6f} rotation {sheet['rotation_deg']:+.4f} deg "
              f"matched {sheet['matched_points']:>5} rms {sheet['rms_pt']:.3f} pt")
    mh = record['sewer_manholes']
    print(f"{mh['count']} sewer manholes, median {mh['to_existing_trace_m']['median']} m from the existing traces")


if __name__ == '__main__':
    main()
