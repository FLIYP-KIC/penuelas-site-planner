"""Measure the Phase 2 potable water main on the February 2014 plan (sheet 18, PS102)."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import pymupdf

from data_tolerance import differences
from extract_sheet_lots import PLAN_PDF
from read_sheet4_grades import line_ends
from register_utility_sheets import MATCH_PT, RECORD as REGISTRATION, apply, nearest

ROOT = Path(__file__).resolve().parents[1]
PAGE = 18
SOURCE_SHA256 = 'fff4a9927e030425abb3e33b4fd3d97b63897de4a96f07fa4b3c7833b3dcb67c'
RECORD = 'scripts/data/water-network.json'
METRES_PER_PT = 1000 * 0.0254 / 72  # PS102 prints 1:1000
TOLERANCE = 0.01
MAX_FITTING_GAP_PT = 18  # joins across valves and tee symbols on the source sheet

# Reviewed path numbers on PS102, for the revision pinned in utility-sheet-registration.json.
# These are the 4-inch centreline strokes, with service laterals and hydrant stems set aside.
# The two branch endpoints meet the spine at Calle 3. The central tee divides the
# two west approaches, the east main and the shared feed toward PR-132.
CALLE_3_TEE = (975.15, 769.22)
SHARED_TEE = (1628.25, 1052.40)
WEST_MAIN = (
    ('West spine', (14, 13, 12, 11, 10), None, None),
    ('Calle 1 at lots 1–4', (40, 42), None, None),
    ('Calle 2', (2, 3), None, None),
    ('Calle 3 west loop', (87, 88, 99, 22, 127, 47), None, CALLE_3_TEE),
    ('Calle 3 east', (46, 45), CALLE_3_TEE, None),
    ('Calle 4 turnaround', (48, 49, 299), None, None),
    ('Calle 5 and north branch', (18, 19, 278, 9), None, None),
    ('Calle 6', (20, 21), None, None),
    ('Avenida Valdivieso west approach', (211, 210, 209, 208, 1), None, SHARED_TEE),
    ('Calle 7', (17, 16, 8, 7), None, SHARED_TEE),
)
SHARED_FEED = (0, 421, 420, 424)
HYDRANTS = {
    'phase2': (84, 148, 205, 318, 327, 3103, 3114, 3125, 3136, 3147, 3158),
    'east': (3169, 3180, 3191, 3202),
}
PRINTED_MATERIALS = {
    'main_m': 2661.0, 'copper_service_connections': 219, 'valves': 30, 'hydrants': 13, 'caps': 9, 'tees': 16,
}


def thick_stroke(drawings, number):
    path = drawings[number]
    if path['type'] != 's' or not math.isclose(path['width'], 1.2, abs_tol=0.02):
        raise ValueError(f'Sheet {PAGE} path {number} is no longer a 1.2 pt stroke')
    return path


def stroke_points(path):
    """Follow the line and curve items in a reviewed main stroke."""
    points = []
    for item in path['items']:
        if item[0] == 'l':
            span = [tuple(p) for p in item[1:]]
        elif item[0] == 'c':
            a, b, c, d = item[1:]
            span = []
            for step in range(17):
                t = step / 16
                u = 1 - t
                span.append(tuple(a*u**3 + b*(3*u*u*t) + c*(3*u*t*t) + d*t**3))
        else:
            raise ValueError(f"Unexpected item {item[0]} in main stroke {path['seqno']}")
        if points and math.dist(points[-1], span[0]) > 0.02:
            raise ValueError(f"Disconnected items in main stroke {path['seqno']}")
        points.extend(span if not points else span[1:])
    return points


def route(drawings, name, ids, start=None, end=None, trim_start=None):
    """Trace an ordered run and close small gaps where a fitting interrupts the line."""
    pieces = [stroke_points(thick_stroke(drawings, number)) for number in ids]
    first, following = pieces[:2]
    if min(math.dist(first[0], p) for p in (following[0], following[-1])) < min(
        math.dist(first[-1], p) for p in (following[0], following[-1])
    ):
        first = first[::-1]
    trace = [trim_start, *first[1:]] if trim_start is not None else first
    if start is not None:
        trace = [start, *trace]
    gaps = [math.dist(start, first[0])] if start is not None else []
    for piece in pieces[1:]:
        if math.dist(trace[-1], piece[-1]) < math.dist(trace[-1], piece[0]):
            piece = piece[::-1]
        gaps.append(math.dist(trace[-1], piece[0]))
        trace.extend(piece[1:] if gaps[-1] == 0 else piece)
    if end is not None:
        gaps.append(math.dist(trace[-1], end))
        trace = [*trace, end]
    if max(gaps) > MAX_FITTING_GAP_PT:
        raise ValueError(f'{name}: a gap of {max(gaps):.1f} pt is too long to cross a fitting')
    return {
        'name': name,
        'source_paths': list(ids),
        'page_points': [[round(x, 3), round(y, 3)] for x, y in trace],
        'main_m': round(math.fsum(math.dist(a, b) for a, b in zip(trace, trace[1:])) * METRES_PER_PT, 2),
    }


def hydrants(drawings, ids):
    records = []
    for number in ids:
        symbol = thick_stroke(drawings, number)
        rect = symbol['rect']
        # The larger crossed ring is the hydrant. The adjacent smaller ring is its valve.
        if not (all(item[0] == 'c' for item in symbol['items']) and 6.5 < rect.width < 7.8 and
                abs(rect.width - rect.height) < 0.4):
            raise ValueError(f'Sheet {PAGE} path {number} is no longer a hydrant ring')
        center = (rect.tl + rect.br) / 2
        records.append({'source_path': number, 'page_point': [round(v, 2) for v in center]})
    return records


def fit_evidence(sheet3, sheet18, stats):
    """Locate the existing fit's matched points on the water drawing."""
    a, b, c, d = stats['coefficients']
    ends = line_ends(sheet18)
    _, distance = nearest(apply((complex(a, b), complex(c, d)), ends), line_ends(sheet3))
    used = ends[distance < MATCH_PT]
    return {
        'matches': len(used), 'rms_pt': stats['rms_pt'], 'matched_extent_share': stats['matched_extent_share'],
        'sheet18_match_bounds_pt': [used.min(axis=0).tolist(), used.max(axis=0).tolist()],
        'limit': 'Matched line ends cover part of the west section. The eastern layout and the upper and outer '
                 'west edges are outside this fit. Lengths are measured on PS102 at its printed scale.',
    }


def build(root=ROOT):
    source = root / PLAN_PDF
    registration = json.loads((root / REGISTRATION).read_text(encoding='utf-8'))
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    if sha != SOURCE_SHA256 or sha != registration['source_sha256']:
        raise ValueError('Review the water paths against the new source PDF before measuring')
    with pymupdf.open(source) as doc:
        lot_plan, water_plan = doc[2], doc[PAGE - 1]
        lot_plan.remove_rotation()
        water_plan.remove_rotation()
        sheet18 = water_plan.get_drawings()
        fit = fit_evidence(lot_plan.get_drawings(), sheet18, registration['sheets'][str(PAGE)])

    by_number = {d['seqno']: d for d in sheet18}
    west = [route(by_number, name, ids, start, end) for name, ids, start, end in WEST_MAIN]
    west_hydrants = hydrants(by_number, HYDRANTS['phase2'])
    east_hydrants = hydrants(by_number, HYDRANTS['east'])
    shared = route(by_number, 'Shared PR-132 approach', SHARED_FEED, trim_start=SHARED_TEE)
    return {
        'source_pdf': PLAN_PDF, 'source_sha256': sha, 'page': PAGE, 'sheet': 'PS102', 'date': 'February 2014',
        'scale': '1:1000', 'coordinates': 'Unrotated PDF page points, x right and y down',
        'fit': fit, 'main_diameter_in': 4, 'printed_materials': PRINTED_MATERIALS,
        'phase2': {
            'main_m': round(math.fsum(r['main_m'] for r in west), 1),
            'hydrant_count': len(west_hydrants), 'hydrants': west_hydrants, 'main_routes': west,
        },
        'east_hydrants': east_hydrants,
        'drawn_hydrant_count': len(west_hydrants) + len(east_hydrants),
        'shared_feed': shared,
        'scope': 'West routes serve lots 1–151. The PR-132 approach south of the central tee serves both '
                 'sections and is recorded separately. The east main, individual copper service lines and hydrant '
                 'stems are outside the measured west 4-inch main.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded quantities are out of date')
    args = parser.parse_args()
    record = build()
    target = ROOT / RECORD
    if args.check:
        changed = differences(json.loads(target.read_text(encoding='utf-8')), record, TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{RECORD} is out of date. Review the sheet and regenerate.')
    else:
        target.write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    phase2 = record['phase2']
    print(f"Sheet {PAGE}: {phase2['main_m']:.1f} m of 4-inch main and {phase2['hydrant_count']} hydrants "
          f"for Phase 2, plus {record['shared_feed']['main_m']:.1f} m of shared approach")


if __name__ == '__main__':
    main()
