"""Read sheet 30 and assemble drawing-based utility evidence for the 178 recovered lots."""
import argparse
import json
import math

from shapely import get_parts
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point, Polygon
from shapely.ops import nearest_points, unary_union

from driveway_access import DRIVEWAY_WIDTH_M, corridor, length_on_lot
from place_aligned_homes import FRONT, front_direction, to_ll, to_xy
from read_water_sheet import MATCH_PT, SOURCE_SHA256, apply, line_ends, nearest
from register_sheet_lots import FROM_GEOGRAPHIC
from utility_sheet_reader import (CANDIDATES, REGISTRATION, ROOT, geographic, heavy_shapes,
                                  load_drawings, save_or_check, sheet_to_ground, source_fields)

RECORD = 'scripts/data/lot-utilities.json'
NEARBY_M = 15
MIN_OVERLAP_M2 = 0.05
SEWER_PAGE, WATER_PAGE, EASEMENT_PAGE = 17, 18, 30

# Hatched down-guy boxes in ES105, in geographic review order. ES103 labels their size 10′ × 30′.
DOWN_GUYS = (
    (2156, 'Lots 27 / 28'), (2036, 'Lots 132 / 133'), (1964, 'Lots 97 / 98'),
    (3469, 'Lots 90 / 91'), (1988, 'Lots 72 / 73'), (2012, 'Lots 78 / 79'),
    (2060, 'Lots 147 / 148'), (2084, 'Lots 187 / 188'), (2132, 'Lots 191 / 192'),
    (2108, 'Lots 203 / 204'),
)


def read(root, file):
    return json.loads((root / file).read_text(encoding='utf-8'))


def midpoint(a, b):
    return tuple((x + y) / 2 for x, y in zip(a, b))


def ground(lat, lon):
    return FROM_GEOGRAPHIC.transform(lon, lat)


def map_points(points):
    return [list(geographic(*p)) for p in points]


def exterior(shape):
    return list(shape.exterior.coords)[:-1]


def easements(paths, project):
    """Use the outside edges of the hatching, and keep the entrance fragment width open."""
    west = paths[1289]['items']  # a thin filled outline on the west edge
    west_south = midpoint(west[0][1], west[3][2])
    west_north = midpoint(west[0][2], west[3][1])
    _, east_south, east_north = paths[1300]['items'][0]
    north_cap = paths[2490]['items'][0][1]
    south_cap = paths[2491]['items'][0][2]
    transmission = [west_north, north_cap, east_north, east_south, south_cap, west_south]
    entrance = [midpoint(*paths[2180]['items'][0][1:]), paths[2194]['items'][0][2]]
    features = [
        ('T-01', '38 kV right-of-way', 'Line 37300', 'shown existing', 30.48, None,
         '100 ft on sheet 28. Map follows the visible outer edges on sheet 30.', [1289, 1300, 2490, 2491], transmission),
        ('E-01', 'Entrance hatch fragment', 'Beside pole P6 near lot 152', 'type unconfirmed', None, None,
         'Sheets 26 and 27 put P6 at the tip of this triangular hatch on sheet 30. Sheet 28 uses similar hatching for two rights-of-way. Its purpose, width and full limits remain open.', [2180, 2181, 2194, 2195], entrance),
    ]
    for number, (seq, location) in enumerate(DOWN_GUYS, 1):
        kind, quad = paths[seq]['items'][0]
        if kind != 'qu':
            raise ValueError(f'Sheet 30 path {seq} is no longer a quadrilateral')
        features.append((f'DG-{number:02}', 'Down-guy right-of-way', location, 'shown proposed', 3.048, 9.144,
                         '10 × 30 ft on sheet 28. Map follows the hatched box on sheet 30.', [seq],
                         [quad.ul, quad.ur, quad.lr, quad.ll]))
    result = []
    for key, name, location, status, width, length, basis, ids, points in features:
        geometry = Polygon if width is not None else LineString
        shape = geometry([project(p) for p in points])
        if not shape.is_valid:
            raise ValueError(f'Invalid sheet 30 geometry for {key}')
        result.append((shape, {
            'id': key, 'name': name, 'location': location, 'plan_status': status, 'width_m': width,
            'length_m': length, 'width_basis': basis, 'source_paths': ids, 'recorded_reference': None,
            'coordinates': map_points(exterior(shape) if width is not None else shape.coords),
        }))
    return result


def water_hull(sheet3, sheet18, registration):
    """Limit published water geometry to the convex hull of the existing matched line ends."""
    a, b, c, d = registration['coefficients']
    ends = line_ends(sheet18)
    _, distances = nearest(apply((complex(a, b), complex(c, d)), ends), line_ends(sheet3))
    matches = ends[distances < MATCH_PT]
    if len(matches) != registration['matched_points']:
        raise ValueError('Recheck the sheet 18 registration before publishing water geometry')
    return MultiPoint(matches).convex_hull


def water_map(water, hull, project):
    mains, nearby, source_lines = [], [], []
    for route in water['phase2']['main_routes']:
        line = LineString(route['page_points'])
        source_lines.append((route['name'], line))
        parts = [LineString([project(p) for p in part.coords]) for part in get_parts(line.intersection(hull))
                 if part.geom_type == 'LineString' and part.length > 0]
        if parts:
            mains.append({'name': route['name'], 'source_paths': route['source_paths'],
                          'parts': [map_points(part.coords) for part in parts]})
            nearby.append((route['name'], MultiLineString(parts)))
    hydrants = [{'source_path': h['source_path'], 'point': list(geographic(*project(h['page_point'])))}
                for h in water['phase2']['hydrants'] if hull.covers(Point(h['page_point']))]
    shared = water['shared_feed']
    if LineString(shared['page_points']).intersection(hull).length > 0:
        raise ValueError('Review the shared approach if the sheet 18 fit changes')
    return ({'mains': mains, 'hydrants': hydrants, 'coverage_boundary': map_points(project(p) for p in exterior(hull)),
             'mapped_main_m': round(sum(line.length for _, line in nearby), 1),
             'shared_approach': {'name': shared['name'], 'length_m': round(shared['main_m'], 1),
                                 'source_paths': shared['source_paths'], 'coverage': 'outside_fit',
                                 'connection_detail': 'PS102 marks the connection point and labels a 4-inch valve and a 4 × 4 × 4-inch tee on the approach.'}},
            nearby, source_lines)


def pipe_runs(network, node_key, label):
    nodes = {row['id']: row for row in network[node_key]}
    for run in network['runs']:
        a, b = (nodes[run[k]] for k in ('from', 'to'))
        yield label(a, b), a, b


def sewer_label(a, b):
    if {a['id'], b['id']} == {5, 8}:
        return 'Calle 4 · MH 17–7'  # MH 17 is visible beside the turnaround on PS101.
    return f"Manholes {a.get('number', 'ID ' + str(a['id']))}–{b.get('number', 'ID ' + str(b['id']))}"


def storm_label(node):
    return f"{node['kind'].capitalize()} {node.get('name', 'ID ' + str(node['id']))}"


def sewer_lateral_lines(drawings):
    """Recover the middle of a single thin filled stroke with straight opposing edges."""
    for path, shape in heavy_shapes(drawings):
        sides = [(a, b) for kind, a, b, *_ in path['items'] if kind == 'l' and abs(a - b) > 3]
        if len(sides) not in (2, 4) or shape.geom_type != 'Polygon':
            continue
        expected_spans = len(sides) // 2
        spans = []
        while sides:
            a, b = sides.pop(0)
            match = next((i for i, (c, d) in enumerate(sides) if max(abs(a - d), abs(b - c)) < 2), None)
            if match is None:
                break
            c, d = sides.pop(match)
            spans.append(LineString([midpoint(a, d), midpoint(b, c)]))
        if len(spans) != expected_spans:
            continue
        if len(spans) == 1:
            line = spans[0]
        else:
            a, b = spans
            end_a, end_b = min(((i, j) for i in (0, 1) for j in (0, 1)),
                               key=lambda ij: math.dist(a.coords[ij[0]], b.coords[ij[1]]))
            if math.dist(a.coords[end_a], b.coords[end_b]) > 1:
                continue
            line = LineString([a.coords[1-end_a], midpoint(a.coords[end_a], b.coords[end_b]), b.coords[1-end_b]])
        if 12 <= line.length <= 68 and shape.area / line.length <= 1.3:
            yield path['seqno'], line


def water_lateral_lines(drawings, main_paths, hull):
    for path in drawings:
        if path['seqno'] in main_paths or not math.isclose(path['width'] or 0, 1.2, abs_tol=0.02):
            continue
        items = path['items']
        if len(items) == 1 and items[0][0] == 'l':
            line = LineString([tuple(p) for p in items[0][1:]])
            if 12 <= line.length <= 68 and hull.covers(line):
                yield path['seqno'], line


def lot_laterals(branches, mains, polygons, project, join_pt):
    """Require a single lot interior at one end and a drawn main at the other."""
    candidates = {}
    for seq, line in branches:
        ends = [Point(line.coords[i]) for i in (0, -1)]
        for i, end in enumerate(ends):
            tip = Point(project(end.coords[0]))
            hit = [lot for lot, poly in polygons.items() if poly.contains(tip) and poly.boundary.distance(tip) > .5]
            if len(hit) != 1:
                continue
            number = hit[0]
            join = ends[1-i]
            main, pipe = min(mains, key=lambda row: row[1].distance(join))
            if pipe.distance(join) > join_pt or pipe.buffer(join_pt).intersection(line).length > .2 * line.length:
                continue
            trace = LineString([project(p) for p in line.coords])
            if any(poly.intersection(trace).length > .15 for lot, poly in polygons.items() if lot != number):
                continue
            candidates.setdefault(number, []).append({'source_paths': [seq], 'main': main, 'status': 'drawn'})
    return {number: entries[0] for number, entries in candidates.items() if len(entries) == 1}


def closest(shape, features):
    label, distance = min(((name, line.distance(shape)) for name, line in features), key=lambda row: row[1])
    return {'feature': label, 'distance_m': round(distance, 2)} if distance <= NEARBY_M else None


def driveway(home, lot, street):
    """Rebuild the reviewed 3 m lane and the conceptual link from its gate to the street axis."""
    direction = front_direction(home['angle'])
    start = (home['x'] + direction[0] * FRONT, home['z'] + direction[1] * FRONT)
    on_lot = length_on_lot(start, direction, lot)
    if on_lot is None:
        raise ValueError(f"Driveway for lot {home['lot']} starts outside its lot")
    if abs(on_lot - home['access']['on_lot_m']) > .02:
        raise ValueError(f"Driveway for lot {home['lot']} differs from the saved access review")
    gate = Point(start[0] + direction[0] * on_lot, start[1] + direction[1] * on_lot)
    target = nearest_points(gate, street)[1]
    lane = corridor(start, direction, on_lot, DRIVEWAY_WIDTH_M)
    link = LineString([gate, target]).buffer(DRIVEWAY_WIDTH_M / 2, cap_style='flat')
    return lane, link, gate, target


def overlap(shape, feature):
    return [part for part in get_parts(shape.intersection(feature))
            if part.geom_type == 'Polygon' and part.area > MIN_OVERLAP_M2]


def review_crossings(lot, home, lane, features):
    hits = []
    for shape, feature in features:
        if feature['width_m'] is None:
            alignments = [name for name, geometry in (('lot', lot), ('home', home), ('driveway', lane))
                          if shape.intersection(geometry).length > .15]
            if alignments:
                hits.append({'id': feature['id'], 'alignment_hits': alignments})
            continue
        lot_overlap, home_overlap, lane_overlap = (overlap(geometry, shape) for geometry in (lot, home, lane))
        if lot_overlap or home_overlap or lane_overlap:
            hits.append({'id': feature['id'],
                         'lot_m2': round(sum(p.area for p in lot_overlap), 2),
                         'home_m2': round(sum(p.area for p in home_overlap), 2),
                         'driveway_m2': round(sum(p.area for p in lane_overlap), 2),
                         'lot_overlap': [map_points(exterior(p)) for p in lot_overlap],
                         'crossings': [map_points(exterior(p)) for p in home_overlap + lane_overlap]})
    return hits


def build(root=ROOT):
    source = source_fields(root)
    registration = read(root, REGISTRATION)
    if source['source_sha256'] != SOURCE_SHA256 or registration['source_sha256'] != SOURCE_SHA256:
        raise ValueError('Review the sheet features and registration against the new PDF')
    drawings = load_drawings(root, (3, SEWER_PAGE, WATER_PAGE, EASEMENT_PAGE))
    sheet18, sheet30 = drawings[WATER_PAGE], drawings[EASEMENT_PAGE]
    project = {page: sheet_to_ground(root, page)[0] for page in (SEWER_PAGE, WATER_PAGE, EASEMENT_PAGE)}
    easement_fit = registration['sheets'][str(EASEMENT_PAGE)]
    features = easements({d['seqno']: d for d in sheet30}, project[EASEMENT_PAGE])
    plan, meta, homes = (read(root, file) for file in
                         (CANDIDATES, 'src/data/meta.json', 'src/data/aligned_homes.json'))
    electrical, sewer, storm, water = (read(root, f'scripts/data/{name}-network.json')
                                       for name in ('electrical', 'sewer', 'storm', 'water'))
    if any(network['source_sha256'] != SOURCE_SHA256 for network in (electrical, sewer, storm, water)):
        raise ValueError('Reconcile the source revision of the registered utility networks')
    polygons = {lot['lot']: Polygon([ground(*p) for p in lot['poly']]) for lot in plan['lots']}
    viewer_polygons = {lot['lot']: Polygon([to_xy(*p, meta) for p in lot['poly']]) for lot in plan['lots']}
    streets = {f['name']: LineString([to_xy(*p, meta) for p in f['coordinates']])
               for f in plan['features'] if f['kind'] == 'street'}
    services = {row['lot']: row for row in electrical['services']}
    primary = [(row['poles'], MultiLineString([[ground(*p) for p in part] for part in row['parts']]))
               for row in electrical['primary']]
    feeders = [(f"Feeder {row['paths'][0]}–{row['paths'][1]}",
                MultiLineString([[ground(*p) for p in part] for part in row['parts']])) for row in electrical['feeders']]
    sewer_runs = list(pipe_runs(sewer, 'manholes', sewer_label))
    sewer_mains = [(label, LineString([a['page_pt'], b['page_pt']])) for label, a, b in sewer_runs]
    sewer_ground = [(label, LineString([(a['easting'], a['northing']), (b['easting'], b['northing'])]))
                    for label, a, b in sewer_runs]
    storm_nodes = {row['id']: row for row in storm['structures']}
    storm_ground = [(storm_label(n), Point(n['easting'], n['northing'])) for n in storm_nodes.values()]
    for label, a, b in pipe_runs(storm, 'structures', lambda a, b: f'{storm_label(a)}–{storm_label(b)} pipe'):
        storm_ground.append((label, LineString([(a['easting'], a['northing']), (b['easting'], b['northing'])])))

    hull = water_hull(drawings[3], sheet18, registration['sheets'][str(WATER_PAGE)])
    water_display, water_ground, water_mains = water_map(water, hull, project[WATER_PAGE])
    coverage = Polygon([project[WATER_PAGE](p) for p in exterior(hull)])
    water_main_paths = {p for route in water['phase2']['main_routes'] for p in route['source_paths']}
    water_services = lot_laterals(water_lateral_lines(sheet18, water_main_paths, hull), water_mains,
                                 polygons, project[WATER_PAGE], .65)
    # PS102 shows both tips beyond the match hull. Its legend identifies the D-shaped
    # symbol as a drilled cap. Lot 54's service meets the rounded side of the symbol.
    water_services.update({
        53: {'source_paths': [305, 299], 'main': 'Calle 4 turnaround', 'status': 'drawn'},
        54: {'source_paths': [304, 300, 301, 302], 'main': 'Calle 4 end fitting', 'status': 'partial',
             'fitting': '4-inch drilled cast-iron cap'},
    })
    sewer_services = lot_laterals(sewer_lateral_lines(drawings[SEWER_PAGE]), sewer_mains,
                                 polygons, project[SEWER_PAGE], .85)

    lots = {}
    def to_ground(point):
        return ground(*to_ll(*point, meta))

    for home in sorted(homes['homes'], key=lambda h: h['lot']):
        number = home['lot']
        lot = polygons[number]
        lane, link, gate, target = driveway(home, viewer_polygons[number], streets[home['street']])
        driveway_parts = [Polygon([to_ground(p) for p in exterior(part)]) for part in (lane, link) if part.area > 0]
        envelope = Polygon([to_ground(p) for p in home['envelope']])
        frontage = LineString([to_ground(gate.coords[0]), to_ground(target.coords[0])])
        water_coverage = ('outside_east' if home['phase'] == 1 else 'matched' if coverage.covers(frontage)
                          else 'partial' if coverage.intersects(frontage) else 'outside')
        service = services[number]
        lots[str(number)] = {
            'phase': home['phase'], 'street': home['street'],
            'easements': review_crossings(lot, envelope, unary_union(driveway_parts), features),
            'driveway': [map_points(exterior(part)) for part in driveway_parts],
            'power': {'primary_nearby': closest(lot, primary), 'secondary_feeder_nearby': closest(lot, feeders),
                      'secondary': {'arrow_path': service['arrow_path'], 'pedestal_path': service['pedestal_path'],
                                    'status': 'drawn' if service['pedestal_path'] is not None else 'partial'}},
            'sewer': {'service': sewer_services.get(number), 'nearby': closest(lot, sewer_ground)},
            'storm': {'nearby': closest(lot, storm_ground)},
            'water': {'coverage': water_coverage, 'service': water_services.get(number),
                      'nearby': closest(lot, water_ground) if water_coverage in ('matched', 'partial') else None},
            'field_observations': [],
        }
        if number in (53, 54):
            # SI401 encloses the turnaround in 7A. Sheets 5 and 7 identify the
            # street centreline stations and finished grade, independently of the curb.
            lots[str(number)]['storm']['catchment'] = {
                'id': '7A', 'inlet': '7A', 'next_inlet': '7', 'outfall': 'western outfall at PR-132',
                'street_grade_pct': 2.25, 'downhill_toward': 'Calle 1',
            }
    if set(map(int, lots)) != set(polygons) or set(map(int, lots)) != set(services) or len(lots) != 178:
        raise ValueError('Utility evidence must cover all 178 recovered project lots')
    return {**source, 'crs': 'EPSG:32161', 'map_coordinates': 'WGS 84 [latitude, longitude]',
            'nearby_limit_m': NEARBY_M, 'easement_sheet': 'ES105',
            'easement_date': 'September 2013', 'easement_registration_rms_pt': easement_fit['rms_pt'],
            'source_pages': {'easements': 30, 'electrical_legend': 28, 'primary': 26, 'secondary': 27,
                             'sewer': 17, 'storm': 12, 'catchments': 11, 'street_profile': 7, 'water': 18},
            'easements': [feature for _, feature in features], 'water': water_display, 'lots': lots,
            'summary': {'lots': len(lots), 'easement_areas': sum(f['width_m'] is not None for _, f in features),
                        'easement_alignments': sum(f['width_m'] is None for _, f in features),
                        'lots_with_easements': sum(bool(row['easements']) for row in lots.values()),
                        'homes_with_crossings': sum(any(h.get('home_m2', 0) for h in row['easements']) for row in lots.values()),
                        'driveways_with_crossings': sum(any(h.get('driveway_m2', 0) for h in row['easements']) for row in lots.values()),
                        'sewer_services': len(sewer_services), 'water_services': len(water_services),
                        'mapped_hydrants': len(water_display['hydrants'])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check the reviewed record against its sources')
    args = parser.parse_args()
    save_or_check(build(), ROOT, RECORD, .000001, args.check)


if __name__ == '__main__':
    main()
