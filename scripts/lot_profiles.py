"""Reproducible Calle 4 pilot sections; no curb or driveway grade is inferred from a street axis."""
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
SOURCE = 'scripts/data/calle4-profile-source.json'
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


def build(root=ROOT):
    read = lambda name: json.loads((root/name).read_text())
    plan = read('src/data/registered_candidates.json')
    meta = read('src/data/meta.json')
    homes = {h['lot']: h for h in read('src/data/aligned_homes.json')['homes']}
    earthwork = {lot['lot']: lot for lot in read('src/data/aligned_earthwork.json')['lots']}
    source = read(SOURCE)
    if hashlib.sha256((root/source['source_pdf']).read_bytes()).hexdigest() != source['source_sha256']:
        raise ValueError('Calle 4 transcription belongs to another drawing revision. Recheck the source controls.')
    terrain = load_terrain(root)
    labels = read(GRADES_FILE)['labels']
    dimension_notes = read('scripts/data/sheet3-lot-review.json')['dimension_notes']
    transform = read('scripts/data/utility-sheet-registration.json')['sheets']['5']['coefficients']
    a, b, c, d = transform
    project = lambda pt: project_point((a*pt[0]-b*pt[1]+c, b*pt[0]+a*pt[1]+d), plan['registration']['coefficients'])
    controls = [{**node, 'survey': list(project(node['page_pt']))} for node in source['street_controls']]
    axis = LineString([node['survey'] for node in controls])
    records = []
    for lot_id in source['pilot_lots']:
        lot = next(lot for lot in plan['lots'] if lot['lot'] == lot_id)
        home = homes[lot_id]
        shape = Polygon([to_xy(*p, meta) for p in lot['poly']])
        street = next(f for f in plan['features'] if f['kind'] == 'street' and f['name'] == home['street'])
        street_line = LineString([to_xy(*p, meta) for p in street['coordinates']])
        direction = front_direction(home['angle'])
        start = (home['x']+direction[0]*FRONT, home['z']+direction[1]*FRONT)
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
        surface = fit_surface(lot_level_labels(labels_around(survey_polygon(lot['poly']), labels)))
        distances = sorted(set([0.0, boundary_m, line.length, *np.arange(SAMPLE_STEP_M, line.length, SAMPLE_STEP_M)]))
        samples = []
        for distance in distances:
            point = line.interpolate(distance)
            design = float(surface.height_at(np.array([point.x]), np.array([point.y]))[0]) if distance <= boundary_m else None
            samples.append({'distance_m': round(float(distance), 4),
                            'ground_m': round(terrain_at(terrain, point.x, point.y), 3),
                            'design_lot_m': None if design is None else round(design, 3)})
        projected = axis.project(Point(points[-1]))
        leg_lengths = [Point(controls[i]['survey']).distance(Point(controls[i+1]['survey'])) for i in range(len(controls)-1)]
        travelled = 0
        station = 0
        for i, size in enumerate(leg_lengths):
            if projected <= travelled+size+1e-8:
                fraction = max(0, min(1, (projected-travelled)/size))
                station = controls[i]['station_m']+fraction*(controls[i+1]['station_m']-controls[i]['station_m'])
                break
            travelled += size
        closest = axis.interpolate(projected)
        context_lots = [other for other in plan['lots'] if survey_polygon(other['poly']).distance(survey_polygon(lot['poly'])) < 12]
        survey = lambda poly: [list(TO_SURVEY.transform(lon, lat)) for lat, lon in poly]
        records.append({'lot': lot_id, 'phase': lot['phase'], 'street': home['street'],
                        'section_id': f'C4-{lot_id}', 'path_local': local_points, 'path_lat_lon': lat_lon,
                        'path_survey': points, 'boundary_distance_m': round(boundary_m, 4),
                        'length_m': round(line.length, 4), 'samples': samples,
                        'earthwork': earthwork[lot_id],
                        'geometry_questions': [note['note'] for note in dimension_notes if note['lot'] == lot_id and note['status'] == 'confirm'],
                        'home': {key: home[key] for key in ['orientation_offset_deg', 'side_clearance_m', 'front_allowance_m']},
                        'street_match': {'status': 'axis_reference_only', 'nearest_station_m': round(station, 2),
                                         'offset_to_axis_m': round(Point(points[-1]).distance(closest), 2),
                                         'curb_elevation_m': None, 'driveway_slope_pct': None,
                                         'question': source['curb_question']},
                        'map': {'lot': survey(lot['poly']), 'home': survey([to_ll(*p, meta) for p in home['envelope']]),
                                'street': survey(street['coordinates']),
                                'neighbours': [{'lot': other['lot'], 'poly': survey(other['poly'])} for other in context_lots if other['lot'] != lot_id]}})
    files = [SOURCE, 'src/data/registered_candidates.json', 'src/data/aligned_homes.json',
             'src/data/aligned_earthwork.json', 'src/data/meta.json', GRADES_FILE,
             'terrain/usgs-3dep-1m-site.png', 'terrain/usgs-3dep-1m-site.json',
             'scripts/data/utility-sheet-registration.json', source['source_pdf'],
             'scripts/data/sheet3-lot-review.json',
             'scripts/lot_profiles.py', 'scripts/design_grades.py', 'scripts/driveway_access.py',
             'scripts/place_aligned_homes.py', 'scripts/calculate_earthwork.py', 'scripts/register_sheet_lots.py']
    return {'status': 'pilot_for_review', 'crs': 'EPSG:32161', 'sampling_m': SAMPLE_STEP_M,
            'terrain': read('terrain/usgs-3dep-1m-site.json'), 'drawing': source,
            'street_controls': controls, 'coverage': {'supported_lots': source['pilot_lots'],
                'other_lots': 'Profile not reviewed. Coverage currently limited to Calle 4 lots 53 and 54.'},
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
    print('Calle 4 profiles: lots 53, 54. Curb elevations and driveway slopes remain unverified.')


if __name__ == '__main__':
    main()
