"""Build house-to-street sections and locate them against the street profile drawings."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

from calculate_earthwork import load_terrain, survey_polygon
from data_tolerance import differences
from design_grades import GRADES_FILE, fit_surface, labels_around, lot_level_labels
from driveway_access import length_on_lot
from place_aligned_homes import FRONT, front_direction, to_ll, to_xy
from register_sheet_lots import project_point

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = 'src/data/lot_profiles.json'
SOURCE = 'scripts/data/street-profile-sources.json'
TO_SURVEY = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)
SAMPLE_STEP_M = 0.5


def terrain_at(terrain, east, north):
    """Bilinear lookup at cell centres, without extrapolation or missing-cell substitution."""
    col = (east-terrain.west)/terrain.cell_m-0.5
    row = (terrain.north-north)/terrain.cell_m-0.5
    c, r = math.floor(col), math.floor(row)
    if r < 0 or c < 0 or r+1 >= terrain.heights.shape[0] or c+1 >= terrain.heights.shape[1]:
        raise ValueError('Section falls outside the lidar grid.')
    block = terrain.heights[r:r+2, c:c+2]
    if not np.isfinite(block).all() or (block <= 0).any():
        raise ValueError('Section crosses missing lidar cells.')
    dx, dy = col-c, row-r
    return float(block[0, 0]*(1-dx)*(1-dy)+block[0, 1]*dx*(1-dy)
                 +block[1, 0]*(1-dx)*dy+block[1, 1]*dx*dy)


def station_label(metres):
    return f'{int(metres // 100)}+{metres % 100:05.2f}'


def axis_leg(previous, start, end, curved):
    """Reconstruct a circular PC–PT segment through its endpoints with the incoming tangent."""
    if not curved:
        return LineString([start, end])
    start, end = np.asarray(start, dtype=float), np.asarray(end, dtype=float)
    tangent = start - np.asarray(previous)
    tangent_length = np.linalg.norm(tangent)
    if tangent_length == 0:
        raise ValueError('A street curve needs a distinct point on its incoming tangent.')
    tangent /= tangent_length
    normal = np.array([-tangent[1], tangent[0]])
    chord = end - start
    lateral = np.dot(chord, normal)
    if abs(lateral) < 1e-8:
        raise ValueError('A street curve needs an endpoint off its incoming tangent.')
    radius = np.dot(chord, chord) / (2 * lateral)
    centre = start + radius * normal
    angle = math.atan2(*(start - centre)[::-1])
    end_angle = math.atan2(*(end - centre)[::-1])
    # Follow the incoming tangent, including when the arc exceeds a half-turn.
    turn = math.copysign(((end_angle - angle) * np.sign(radius)) % (2 * math.pi), radius)
    steps = math.ceil(abs(turn * radius) / 0.25)
    angles = np.linspace(angle, angle + turn, steps + 1)
    return LineString(centre + abs(radius) * np.column_stack([np.cos(angles), np.sin(angles)]))


def station_legs(controls):
    legs = []
    for index, (start, end) in enumerate(zip(controls, controls[1:])):
        curved = start.get('curve_start', False)
        if curved and (index == 0 or controls[index - 1].get('curve_start')):
            raise ValueError('A curved PC–PT interval needs a preceding straight tangent.')
        previous = controls[index - 1]['survey'] if curved else None
        line = axis_leg(previous, start['survey'], end['survey'], curved)
        span = end['station_m'] - start['station_m']
        review = start.get('length_review')
        expected_difference = review['difference_m'] if review else 0
        if span <= 0 or abs((line.length - span) - expected_difference) > 0.30:
            raise ValueError(f"Check sheet 5 against station {end['station_m']}: {line.length:.2f} m versus {span:.2f} m.")
        legs.append((line, start['station_m'], span, review))
    return legs


def match_station(point, legs):
    line, start, span, review = min(legs, key=lambda leg: leg[0].distance(point))
    station = start + span * line.project(point, normalized=True)
    return {'interval_review': review['finding'] if review else None,
            'nearest_station_m': None if review else round(station, 2), 'offset_to_axis_m': round(line.distance(point), 2),
            'reference_interval_m': [start, round(start + span, 2)],
            'curb_elevation_m': None, 'driveway_slope_pct': None}


def build(root=ROOT):
    read = lambda name: json.loads((root/name).read_text())
    plan = read('src/data/registered_candidates.json')
    meta = read('src/data/meta.json')
    homes = {h['lot']: h for h in read('src/data/kahlua_homes.json')['homes']}
    earthwork = {lot['lot']: lot for lot in read('src/data/aligned_earthwork.json')['lots']}
    source = read(SOURCE)
    if hashlib.sha256((root/source['source_pdf']).read_bytes()).hexdigest() != source['source_sha256']:
        raise ValueError('Street profile transcription belongs to another drawing revision. Recheck the source controls.')
    terrain = load_terrain(root)
    labels = read(GRADES_FILE)['labels']
    dimension_notes = read('scripts/data/sheet3-lot-review.json')['dimension_notes']
    transform = read('scripts/data/utility-sheet-registration.json')['sheets']['5']['coefficients']
    a, b, c, d = transform
    project = lambda pt: project_point((a*pt[0]-b*pt[1]+c, b*pt[0]+a*pt[1]+d), plan['registration']['coefficients'])
    roads = {f['name']: f for f in plan['features'] if f['kind'] == 'street'}
    lots = {lot['lot']: lot for lot in plan['lots']}
    polygons = {number: survey_polygon(lot['poly']) for number, lot in lots.items()}
    survey = lambda poly: [list(TO_SURVEY.transform(lon, lat)) for lat, lon in poly]
    legs_by_street = {}
    for name, profile in source['streets'].items():
        for node in profile['controls']:
            node['survey'] = list(project(node['page_pt']))
            node['station_label'] = station_label(node['station_m'])
        legs_by_street[name] = station_legs(profile['controls'])
    map_geometry = {
        'lots': {str(number): list(map(list, shape.exterior.coords)) for number, shape in polygons.items()},
        'streets': {name: survey(roads[name]['coordinates']) for name in legs_by_street},
    }
    records = []
    for lot_id in sorted(homes):
        lot = lots[lot_id]
        home = homes[lot_id]
        shape = Polygon([to_xy(*p, meta) for p in lot['poly']])
        street = roads[home['street']]
        street_line = LineString([to_xy(*p, meta) for p in street['coordinates']])
        direction = front_direction(home['angle'])
        start = tuple(home['carport_front'])
        on_lot = length_on_lot(start, direction, shape)
        if on_lot is None:
            raise ValueError(f'Lot {lot_id}: saved approach starts outside its lot.')
        gate = Point(start[0]+direction[0]*on_lot, start[1]+direction[1]*on_lot)
        target = nearest_points(gate, street_line)[1]
        local_points = [list(start), [gate.x, gate.y], [target.x, target.y]]
        lat_lon = [to_ll(*point, meta) for point in local_points]
        points = [list(TO_SURVEY.transform(lon, lat)) for lat, lon in lat_lon]
        line = LineString(points)
        boundary_m = Point(points[0]).distance(Point(points[1]))
        surface = fit_surface(lot_level_labels(labels_around(polygons[lot_id], labels)))
        distances = sorted(set([0.0, boundary_m, line.length, *np.arange(SAMPLE_STEP_M, line.length, SAMPLE_STEP_M)]))
        samples = []
        for distance in distances:
            point = line.interpolate(distance)
            design = float(surface.height_at(np.array([point.x]), np.array([point.y]))[0]) if distance <= boundary_m else None
            samples.append({'distance_m': round(float(distance), 4),
                            'ground_m': round(terrain_at(terrain, point.x, point.y), 3),
                            'design_lot_m': None if design is None else round(design, 3)})
        name = home['street']
        neighbours = [n for n, shape in polygons.items() if n != lot_id and shape.distance(polygons[lot_id]) < 12]
        street_match = match_station(Point(points[-1]), legs_by_street[name])
        prefix = name.replace('Calle ', 'C') if name.startswith('Calle ') else 'AV'
        records.append({'lot': lot_id, 'phase': lot['phase'], 'street': home['street'],
                        'section_id': f'{prefix}-{lot_id}', 'path_local': local_points, 'path_lat_lon': lat_lon,
                        'path_survey': points, 'boundary_distance_m': round(boundary_m, 4),
                        'length_m': round(line.length, 4), 'samples': samples,
                        'earthwork': earthwork[lot_id],
                        'geometry_questions': [note['note'] for note in dimension_notes if note['lot'] == lot_id and note['status'] == 'confirm'],
                        'home': {**{key: home[key] for key in ['orientation_offset_deg', 'outline_clearance_m', 'front_allowance_m', 'front_allowance_outside_m2']},
                                 'access_status': home['access']['status']},
                        'street_match': street_match,
                        'map': {'home': survey([to_ll(*p, meta) for p in home['envelope']]), 'neighbours': neighbours}})
    files = [SOURCE, 'src/data/registered_candidates.json', 'src/data/kahlua_homes.json',
             'src/data/aligned_earthwork.json', 'src/data/meta.json', GRADES_FILE,
             'terrain/usgs-3dep-1m-site.png', 'terrain/usgs-3dep-1m-site.json',
             'scripts/data/utility-sheet-registration.json', source['source_pdf'],
             'scripts/data/sheet3-lot-review.json',
             'scripts/lot_profiles.py', 'scripts/design_grades.py', 'scripts/driveway_access.py',
             'scripts/place_aligned_homes.py', 'scripts/calculate_earthwork.py', 'scripts/register_sheet_lots.py']
    return {'status': 'document_review', 'crs': 'EPSG:32161', 'sampling_m': SAMPLE_STEP_M,
            'terrain': read('terrain/usgs-3dep-1m-site.json'), 'drawing': source,
            'map_geometry': map_geometry, 'coverage': {'supported_lots': sorted(homes)},
            'source_sha256': {name: hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files},
            'lots': records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = build()
    if args.check:
        changed = differences(json.loads((ROOT/OUTPUT).read_text()), result, 0.0001)
        if changed:
            raise SystemExit('Profiles are stale; review and regenerate.\n'+'\n'.join(changed[:5]))
    else:
        (ROOT/OUTPUT).write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n')
    print('Generated house-to-street profiles for all assigned lots.')


if __name__ == '__main__':
    main()
