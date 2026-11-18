"""Recover sheet-3 lots and register review candidates to documented survey coordinates.

Writes separate candidates; never edits inherited lot polygons, homes or earthwork.
"""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path

from pyproj import Transformer
from shapely.geometry import LineString, MultiPoint, Point, Polygon, mapping
from shapely.ops import unary_union

import extract_sheet_lots as sheet
import identify_sheet_lots as identify
import read_sheet_dimensions as dimensions
import street_midlines
from audit_geometry import review_streets
from clean_lot_outlines import clean_outline

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'scripts/data/sheet3-survey-controls.json'
TO_GEOGRAPHIC = Transformer.from_crs('EPSG:32161', 'EPSG:4326', always_xy=True)
FROM_GEOGRAPHIC = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)
MIN_RECOVERY_STROKE_PT = 1.0
STREET_END_CLEARANCE_M = 3.0  # a centerline this close to a lot has run past the end of the street
STREET_JOIN_REACH_M = 9.0
DASH_LENGTH_PT = (8, 45)  # the drawn centerline dashes on sheet 3
DASH_LAST_SEQNO = 3500
DASH_CHECK_REACH_M = 3.0
DASH_MIN_LOT_CLEARANCE_M = 3.2


def fit_similarity(controls):
    """Fit E=tx+a*x+b*y, N=ty+b*x-a*y (sheet y points down)."""
    if len(controls) < 4:
        raise ValueError('At least four distributed fit controls are required')
    count = len(controls)
    mx, my, me, mn = [sum(c[key] for c in controls) / count for key in ('x', 'y', 'E', 'N')]
    spread = sum((c['x']-mx)**2 + (c['y']-my)**2 for c in controls)
    if spread == 0 or MultiPoint([(c['x'], c['y']) for c in controls]).convex_hull.area < 10000:
        raise ValueError('Fit controls need two-dimensional coverage')
    a = sum((c['x']-mx)*(c['E']-me) - (c['y']-my)*(c['N']-mn) for c in controls) / spread
    b = sum((c['y']-my)*(c['E']-me) + (c['x']-mx)*(c['N']-mn) for c in controls) / spread
    return [me-a*mx-b*my, mn-b*mx+a*my, a, b]


def project_point(point, coefficients):
    tx, ty, a, b = coefficients
    x, y = point
    return tx+a*x+b*y, ty+b*x-a*y


def sheet_point(lat, lon, coefficients):
    """The sheet position of a geographic coordinate."""
    tx, ty, a, b = coefficients
    east, north = FROM_GEOGRAPHIC.transform(lon, lat)
    size = a*a+b*b
    return ((a*(east-tx)+b*(north-ty))/size, (b*(east-tx)-a*(north-ty))/size)


def geographic(point, coefficients):
    lon, lat = TO_GEOGRAPHIC.transform(*project_point(point, coefficients))
    return [lat, lon]


def registration(root=ROOT):
    import pymupdf
    config = json.loads((root / CONFIG).read_text())
    for source in (config['source_pdf'], config['boundary_source']):
        if hashlib.sha256((root / source['file']).read_bytes()).hexdigest() != source['sha256']:
            raise ValueError('Source revision changed; review the survey control correspondences')
    boundary = json.loads((root / config['boundary_source']['file']).read_text())
    by_id = {point['pt']: point for point in boundary}
    with pymupdf.open(root / sheet.PLAN_PDF) as document:
        page = document[sheet.LOTIFICATION_PAGE-1]
        page.remove_rotation()
        drawings = page.get_drawings()
        paths = {path['seqno']: path for path in drawings}
    rows = []
    seen = set()
    for control in config['controls']:
        number = control['survey_point']
        if number in seen or control['role'] not in ('fit', 'check'):
            raise ValueError('Controls must be unique with explicit fit/check roles')
        seen.add(number)
        item = paths[control['path_seqno']]['items'][control['item']]
        point = list(item[control['endpoint']])
        if item[0] != 'l' or math.dist(point, control['sheet_pt']) > .001:
            raise ValueError('A referenced vector control moved; review extraction/library version')
        rows.append({**control, 'x': point[0], 'y': point[1], 'E': by_id[number]['E'], 'N': by_id[number]['N']})
    unchecked = sorted(set(by_id)-seen)
    if unchecked != sorted(config['unlocated_survey_points']):
        raise ValueError('Unlocated control inventory changed')
    fit = [r for r in rows if r['role'] == 'fit']
    checks = [r for r in rows if r['role'] == 'check']
    if len(checks) < 4:
        raise ValueError('Independent held-out document checks are required')
    coefficients = fit_similarity(fit)
    for row in rows:
        row['residual_m'] = math.dist(project_point(row['sheet_pt'], coefficients), [row['E'], row['N']])
    metrics = {role: {'count': len(group), 'rms_m': math.sqrt(sum(r['residual_m']**2 for r in group)/len(group)),
                      'max_m': max(r['residual_m'] for r in group)} for role, group in [('fit', fit), ('check', checks)]}
    scale = math.hypot(*coefficients[2:])
    if metrics['fit']['rms_m'] > .1 or metrics['check']['max_m'] > .2 or abs(scale/sheet.METRES_PER_POINT-1) > .002:
        raise ValueError('Registration exceeds document-agreement limits; do not publish candidates')
    return {'coefficients': coefficients, 'metrics': metrics, 'controls': rows, 'unlocated_survey_points': unchecked,
            'metres_per_point': scale, 'scale_difference_pct': 100*(scale/sheet.METRES_PER_POINT-1),
            'rotation_deg': math.degrees(math.atan2(coefficients[3], coefficients[2])),
            'crs': 'EPSG:32161', 'method': config['method']}, config, drawings, boundary


def capped_strip_centerline(path):
    """Follow two long banks between short round caps, including frontages that double back.

    Used only for the two explicitly reviewed source paths. A generic nearest/farthest-corner
    shortcut cuts across these U-shaped cul-de-sacs instead of following the original curve.
    """
    items = path['items']
    if not items or any(item[0] not in ('l', 'c') for item in items):
        raise ValueError('Unsupported strip primitives')
    short = [math.dist(item[1], item[-1]) <= 1.3 for item in items]
    starts = [i for i, value in enumerate(short) if not value and short[i-1]]
    if len(starts) != 2:
        raise ValueError('Expected exactly two capped banks')
    sides = []
    for start in starts:
        points, i = [], start
        while not short[i]:
            item = items[i]
            run = sheet.flatten_curve(*[tuple(p) for p in item[1:]]) if item[0] == 'c' else [tuple(p) for p in item[1:]]
            points.extend(run if not points else run[1:])
            i = (i+1) % len(items)
        sides.append(LineString(points))
    sides[1] = LineString(list(sides[1].coords)[::-1])
    points, widths = [], []
    count = max(150, math.ceil(max(side.length for side in sides)))
    for i in range(count+1):
        a, b = [side.interpolate(i/count, normalized=True) for side in sides]
        points.append(((a.x+b.x)/2, (a.y+b.y)/2))
        widths.append(a.distance(b))
    center = LineString(points)
    if not center.is_simple or center.length < 25 or max(widths) > 1.3:
        raise ValueError('Recovered frontage is not a long, thin, simple strip')
    return center


def recover_shapes(root, config, drawings, boundary):
    points = {c['survey_point']: c['sheet_pt'] for c in config['controls']}
    # Complete only known consecutive parcel edges. Missing southern points are never bridged.
    edges = [LineString([points[a['pt']], points[b['pt']]])
             for a, b in zip(boundary, boundary[1:]+boundary[:1]) if a['pt'] in points and b['pt'] in points]
    paths = {p['seqno']: p for p in drawings}
    curves = [capped_strip_centerline(paths[number]) for number in config['recovery']['curved_strip_path_seqnos']]
    recovery = config['recovery']
    skipped, hatch = set(recovery['excluded_path_seqnos']), recovery['hatch_fill_start_seqno']
    lines = sheet.read_linework(root / sheet.PLAN_PDF, min_line_pt=MIN_RECOVERY_STROKE_PT,
                                keep=lambda path: path['seqno'] not in skipped and path['seqno'] < hatch)
    return sheet.lot_sized(sheet.candidate_faces(lines+edges+curves)), len(edges)


def registered_infrastructure(root, coefficients):
    """Undo the previous five-lot affine fit and apply the survey-based sheet registration.

    This changes registration only. Manual street traces and the approximate sheet-17-to-3
    sewer translation retain their original uncertainty; widths/depths are not inferred.
    """
    old = json.loads((root / 'infrastructure-review.json').read_text())
    matrix = old['registration']['matrix']
    a, b = matrix[0]; c, d = matrix[1]; ox, oy = matrix[2]
    determinant = a*d-b*c
    if abs(determinant) < 1e-12:
        raise ValueError('Original infrastructure registration is singular')
    features = []
    for feature in old['features']:
        coordinates = []
        for lat, lon in feature['coordinates']:
            east, north = FROM_GEOGRAPHIC.transform(lon, lat)
            px, py = ((east-ox)*d-(north-oy)*c)/determinant, ((north-oy)*a-(east-ox)*b)/determinant
            coordinates.append(geographic([px/.8, py/.8], coefficients))
        features.append({**feature, 'coordinates': coordinates})
    return features


def reviewed_calle_2(root, sheet3_drawings, coefficients):
    """Follow the station-to-station centerline visible in sheets SI101 and SI103."""
    import pymupdf

    with pymupdf.open(root / sheet.PLAN_PDF) as document:
        page = document[4]
        page.remove_rotation()
        sheet5_drawings = page.get_drawings()

    def dash(drawings, sequence):
        path = next(path for path in drawings if path['seqno'] == sequence)
        item, = path['items']
        if item[0] != 'l':
            raise ValueError('Calle 2 centerline reference is no longer a straight dash')
        return [tuple(point) for point in item[1:]]

    # West station, middle check and east intersection. All six endpoints agree
    # under the same sheet-5 to sheet-3 translation.
    references = [(2443, 4205), (2437, 4199), (2431, 4193)]
    lotification = [dash(sheet3_drawings, ref[0]) for ref in references]
    streets = [dash(sheet5_drawings, ref[1]) for ref in references]
    offset = (188.88, 0)
    for pair3, pair5 in zip(lotification, streets):
        for p3, p5 in zip(pair3, pair5):
            if math.dist(p3, (p5[0] - offset[0], p5[1] - offset[1])) > .002:
                raise ValueError('Calle 2 centerline dashes disagree between source sheets')
    # Endpoints of STA. 0+00 and STA. 0+92.15. The source station marks are collinear.
    endpoints = [lotification[0][1], lotification[-1][0]]
    length = LineString([project_point(point, coefficients) for point in endpoints]).length
    if abs(length - 92.15) > .15:
        raise ValueError('Calle 2 centerline length differs from the printed station distance')
    return {
        'coordinates': [geographic(point, coefficients) for point in endpoints],
        'note': 'Centerline from the marked stations on sheets 3 and 5. Calle 1 shares the marked intersection station.',
        'source_reference': {
            'sheet3_paths': [ref[0] for ref in references],
            'sheet5_paths': [ref[1] for ref in references],
            'length_m': round(length, 2),
            'printed_length_m': 92.15,
            'sheet5_to_sheet3_offset_pt': [-offset[0], 0],
        },
    }


def align_calle_1_junction(root, drawings, coefficients, features):
    """Replace the straight Calle 1 section with source-checked centerline dashes."""
    import pymupdf
    paths3 = {p['seqno']: p for p in drawings}
    with pymupdf.open(root / sheet.PLAN_PDF) as document:
        page = document[4]
        page.remove_rotation()
        paths5 = {p['seqno']: p for p in page.get_drawings()}
    for number in (2602, 2608, 2612, 2624):
        a = paths3[number]['items'][0]
        b = paths5[number + 1762]['items'][0]
        if a[0] != 'l' or b[0] != 'l':
            raise ValueError('Calle 1 source centerline changed')
        for p3, p5 in zip(a[1:], b[1:]):
            if math.dist(p3, (p5.x - 188.88, p5.y)) > .002:
                raise ValueError('Calle 1 centerlines disagree between sheets')
    north = tuple(paths3[2624]['items'][0][-1])
    south = tuple(paths3[2602]['items'][0][1])
    route = next(f for f in features if f['name'] == 'Calle 1')
    junction = next(f for f in features if f['name'] == 'Calle 2')['coordinates'][-1]
    source_line = LineString([project_point(p, coefficients) for p in (north, south)])
    point = Point(FROM_GEOGRAPHIC.transform(*junction[::-1]))
    residual = point.distance(source_line)
    if residual > .10:
        raise ValueError('Calle 2 station is too far from the Calle 1 source line')
    old = list(route['coordinates'])
    old_line = LineString([FROM_GEOGRAPHIC.transform(lon, lat) for lat, lon in old])
    former_gap = point.distance(old_line)
    route['coordinates'] = old[:2] + [geographic(north, coefficients), junction, geographic(south, coefficients)] + old[5:]
    route['note'] = 'Straight section at Calle 2 follows checked sheet 3 and 5 centerline dashes. Outer bends retain manual tracing.'
    route['source_reference'] = {'sheet3_paths': [2602,2608,2612,2624], 'sheet5_paths': [4364,4370,4374,4386],
                                'junction_source_residual_m': round(residual, 4)}
    return round(former_gap, 2)


def drawn_centerline_dashes(drawings, lots, metres_per_point):
    """The dashed centerlines drawn on sheet 3, kept clear of the lot lines."""
    dashes = []
    for path in drawings:
        if path['type'] != 's' or path['seqno'] >= DASH_LAST_SEQNO or len(path['items']) != 1:
            continue
        item = path['items'][0]
        if item[0] == 'l':
            dash = LineString([tuple(item[1]), tuple(item[2])])
        elif item[0] == 'c':
            dash = LineString(sheet.flatten_curve(*[tuple(point) for point in item[1:5]]))
        else:
            continue
        if DASH_LENGTH_PT[0] <= dash.length <= DASH_LENGTH_PT[1] and dash.distance(lots)*metres_per_point >= DASH_MIN_LOT_CLEARANCE_M:
            dashes.append(dash)
    return dashes


def dash_agreement(line, dashes, metres_per_point):
    """How far the centerline runs from the dashes the engineer drew along the same street."""
    offsets = sorted(line.distance(dash.interpolate(.5, normalized=True))*metres_per_point for dash in dashes)
    offsets = [offset for offset in offsets if offset <= DASH_CHECK_REACH_M]
    if not offsets:
        return {'dashes_checked': 0, 'median_offset_m': None}
    return {'dashes_checked': len(offsets), 'median_offset_m': round(offsets[len(offsets)//2], 3)}


def center_streets(features, lots, neighbours, config, reg, drawings):
    """Move every street trace midway between the printed lot frontages on each side of it."""
    coefficients, scale = reg['coefficients'], reg['metres_per_point']
    widths = config['recovery']['street_half_width_m']
    blockers = [*lots, *neighbours]
    edges = street_midlines.boundary_edges(blockers)
    occupied = unary_union(lots)
    streets = {f['name']: f for f in features if f['kind'] == 'street'}
    lines = {}
    for name, feature in streets.items():
        guide = LineString([sheet_point(lat, lon, coefficients) for lat, lon in feature['coordinates']])
        if name == 'Calle 2':
            lines[name] = guide  # already follows its printed stations
            continue
        centered = street_midlines.midline(guide, edges, widths.get(name, widths['default']), scale)
        lines[name] = street_midlines.trim_close_ends(centered, occupied, STREET_END_CLEARANCE_M, scale)
    joined = street_midlines.connect_ends(lines, STREET_JOIN_REACH_M, scale)
    joined['Calle 2'] = lines['Calle 2']
    joined['Calle 1'] = street_midlines.through_point(joined['Calle 1'], Point(lines['Calle 2'].coords[-1]), scale)
    dashes = drawn_centerline_dashes(drawings, occupied, scale)
    check = {}
    for name, line in joined.items():
        check[name] = dash_agreement(line, dashes, scale)
        if name != 'Calle 2':
            streets[name]['coordinates'] = [geographic(point, coefficients) for point in line.coords]
            streets[name]['note'] = 'Centered between the lot frontages printed on sheet 3 and checked against its drawn centerline dashes.'
    return check


def review_registered_streets(lots, features, legacy_calle_2):
    """Compare the source-backed correction to the same map with the older route."""
    comparison = [legacy_calle_2 if f['name'] == 'Calle 2' else f for f in features]
    before = review_streets(lots, comparison)
    review = review_streets(lots, features)
    calle_2 = next(f for f in features if f['name'] == 'Calle 2')
    calle_1 = next(f for f in features if f['name'] == 'Calle 1')
    east = Point(FROM_GEOGRAPHIC.transform(*calle_2['coordinates'][-1][::-1]))
    calle_1_line = LineString([FROM_GEOGRAPHIC.transform(lon, lat) for lat, lon in calle_1['coordinates']])
    review['calle_2'] = {
        **calle_2['source_reference'],
        'former_centerline_inside_lots_m': before['summary']['inside_lots_m'],
        'former_crossed_lots': [lot['lot'] for lot in before['lots']],
        'gap_to_calle_1_trace_m': round(east.distance(calle_1_line), 2),
    }
    review['limitations'] = ('Calle 2 follows the source centerline. Other streets retain manual-trace uncertainty. '
                             'The mapped gap to Calle 1 is a trace discrepancy. Ribbons are illustrative widths.')
    return review


def build_candidates(root=ROOT):
    reg, config, drawings, boundary = registration(root)
    shapes, edge_count = recover_shapes(root, config, drawings, boundary)
    templates = json.loads((root / identify.TEMPLATES_FILE).read_text())
    labels = identify.decode_labels(drawings, templates)
    lots = [lot for name in sheet.LOT_FILES for lot in json.loads((root / name).read_text())]
    table = {lot['lot']: lot['area_table_m2'] for lot in lots}
    rows, faces = identify.associate_labels(shapes, labels, table)
    face_by_id = {face['candidate_id']: face for face in faces}
    parcel = Polygon([(p['E'], p['N']) for p in boundary])
    projected, outlines, candidates = {}, {}, []
    printed_areas = config['recovery']['printed_area_lots']
    tolerance = reg['metrics']['check']['max_m']
    for row in rows:
        if not row['deal_lot']:
            continue
        if row['candidate_id'] is None:
            raise ValueError(f'Lot {row["lot"]} is unresolved; preserve the previously published review data')
        drawn = Polygon(face_by_id[row['candidate_id']]['geometry']['coordinates'][0])
        outline, repairs = clean_outline(drawn, reg['metres_per_point'])
        area_change = (outline.area-drawn.area)*reg['metres_per_point']**2
        outlines[row['lot']] = outline
        ring = list(outline.exterior.coords)
        polygon = Polygon([project_point(p, reg['coefficients']) for p in ring])
        if not polygon.is_valid:
            raise ValueError(f'Invalid registered polygon for lot {row["lot"]}')
        projected[row['lot']] = polygon
        outside = polygon.difference(parcel).area
        max_outside = max(Point(p).distance(parcel) for p in polygon.exterior.coords)
        printed = printed_areas.get(str(row['lot']))
        reference = printed['printed_area_m2'] if printed else row['plan_area_m2']
        delta = 100*(polygon.area/reference-1)
        # A sliver no wider than the survey check residual cannot be told apart from drawing precision.
        flags = (['area_review'] if abs(delta)>1 else []) + (['parcel_edge_review'] if outside>1 and max_outside>tolerance else [])
        candidate = {'lot': row['lot'], 'phase': 1 if row['lot']>=181 else 2,
                     'poly': [geographic(p, reg['coefficients']) for p in ring[:-1]],
                     'label': geographic(row['center_pt'], reg['coefficients']),
                     'candidate_id': row['candidate_id'], 'source_page': 3,
                     'plan_area_m2': row['plan_area_m2'], 'registered_area_m2': round(polygon.area, 2),
                     'area_basis': 'printed_dimensions' if printed else 'plan_table', 'reference_area_m2': reference,
                     'outline_repairs': repairs, 'outline_area_change_m2': round(area_change, 2),
                     'area_difference_pct': round(delta, 3), 'outside_parcel_m2': round(outside, 3),
                     'max_vertex_outside_m': round(max_outside, 4), 'flags': flags}
        candidates.append(candidate)
    expected = set(range(1,152)) | set(range(181,208))
    if {c['lot'] for c in candidates} != expected or len(candidates) != 178:
        raise ValueError('Expected all 178 unique project lot candidates')
    overlap_pairs = [{'lots': [a,b], 'area_m2': projected[a].intersection(projected[b]).area}
                     for a in sorted(projected) for b in sorted(projected) if a<b and projected[a].intersection(projected[b]).area>1]
    if overlap_pairs:
        raise ValueError('Registered candidate lots have material overlaps')
    files = [sheet.PLAN_PDF, 'survey-boundary.json', CONFIG, identify.TEMPLATES_FILE, dimensions.TEMPLATES_FILE, *sheet.LOT_FILES,
             'infrastructure-review.json', 'scripts/audit_geometry.py', 'scripts/register_sheet_lots.py', 'scripts/extract_sheet_lots.py',
             'scripts/identify_sheet_lots.py', 'scripts/clean_lot_outlines.py', 'scripts/street_midlines.py', 'scripts/read_sheet_dimensions.py']
    summary = {'project_lots': len(candidates), 'area_agrees_within_one_percent': sum('area_review' not in c['flags'] for c in candidates),
               'area_review_lots': sorted(c['lot'] for c in candidates if 'area_review' in c['flags']),
               'parcel_edge_review_lots': sorted(c['lot'] for c in candidates if 'parcel_edge_review' in c['flags']),
               'lots_with_review_flags': sum(bool(c['flags']) for c in candidates),
               'overlap_pairs_over_1m2': len(overlap_pairs), 'invalid_polygons': 0,
               'known_parcel_edges_recovered': edge_count, 'candidate_faces_before_label_filter': len(shapes),
               'lots_with_repaired_corners': sum(bool(c['outline_repairs']) for c in candidates),
               'printed_area_lots': sorted(c['lot'] for c in candidates if c['area_basis'] == 'printed_dimensions'),
               'parcel_slivers_within_document_tolerance': sorted(c['lot'] for c in candidates if c['outside_parcel_m2'] > 1 and 'parcel_edge_review' not in c['flags'])}
    result = {'registration': reg, 'summary': summary,
              'source_sha256': {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files},
              'limits': 'Document-aligned review candidates. Not field-verified. Homes and earthwork require reassessment. Seven southern survey corners are unlocated on sheet 3. Streets follow the printed lot frontages and drawn centerlines. Sanitary routes remain approximate.',
              'lots': sorted(candidates, key=lambda c:c['lot']), 'features': registered_infrastructure(root, reg['coefficients'])}
    calle_2 = next(f for f in result['features'] if f['name'] == 'Calle 2')
    legacy_calle_2 = dict(calle_2)
    calle_2.update(reviewed_calle_2(root, drawings, reg['coefficients']))
    former_gap = align_calle_1_junction(root, drawings, reg['coefficients'], result['features'])
    neighbours = [Polygon(face_by_id[row['candidate_id']]['geometry']['coordinates'][0])
                  for row in rows if not row['deal_lot'] and row['candidate_id']]
    centerline_check = center_streets(result['features'], list(outlines.values()), neighbours, config, reg, drawings)
    result['streets_review'] = review_registered_streets(result['lots'], result['features'], legacy_calle_2)
    result['streets_review']['centerline_check'] = centerline_check
    labels_read = dimensions.read_dimension_labels(drawings, root)
    comparison = dimensions.compare_lots(outlines, labels_read, reg['metres_per_point'])
    result['dimension_review'] = {'labels_read': len(labels_read), **dimensions.summarize(comparison)}
    result['streets_review']['calle_2']['former_gap_to_calle_1_trace_m'] = former_gap
    result['streets_review']['limitations'] = 'Centerlines sit midway between the lot frontages printed on sheet 3. Calle 2 follows its printed stations. Ribbons are illustrative widths, not measured pavement.'
    return result, {'source': {'page_bounds_pt':[0,0,2592,1728]}, 'labels': rows, 'candidate_shapes': faces}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'reports/registered')
    parser.add_argument('--viewer-data', type=Path, help='Optional explicit destination for reviewed preview data')
    args = parser.parse_args()
    result, sheet_review = build_candidates()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output/'registration-review.json').write_text(json.dumps(result,indent=2)+'\n')
    features = [{'type':'Feature','properties':{k:v for k,v in lot.items() if k!='poly'},
                 'geometry':mapping(Polygon([(lon,lat) for lat,lon in lot['poly']]))} for lot in result['lots']]
    (args.output/'registered-lots.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},indent=2)+'\n')
    import pymupdf
    with pymupdf.open(ROOT/sheet.PLAN_PDF) as document:
        page=document[2];page.remove_rotation();png=page.get_pixmap(alpha=False).tobytes('png')
    (args.output/'recovered-lots.svg').write_text(identify.review_svg(sheet_review, 'data:image/png;base64,'+base64.b64encode(png).decode()))
    if args.viewer_data:
        args.viewer_data.parent.mkdir(parents=True, exist_ok=True)
        args.viewer_data.write_text(json.dumps(result, separators=(',',':'))+'\n')
    print(json.dumps({'summary':result['summary'],'registration':result['registration']['metrics']},indent=2))


if __name__ == '__main__':
    main()
