"""Compare the screening pads with the elevations printed on grading sheet 4.

Sheet 4 prints elevations along lot lines. It does not print a pad elevation for each home, so the
sheet value here is a distance-weighted average of the printed elevations around each lot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from calculate_earthwork import OUTPUT as EARTHWORK_FILE
from calculate_earthwork import survey_polygon
from data_tolerance import differences
from place_aligned_homes import to_ll
from read_sheet4_grades import GRADES_FILE
from shapely.geometry import MultiPoint, Point, Polygon
from validate_earthwork import HOMES_FILE

ROOT = Path(__file__).resolve().parents[1]
REBUILD_TOLERANCE = 0.02  # differences are rounded to the centimetre
OUTPUT = 'src/data/sheet4_comparison.json'
AGREEMENT_LIMIT_M = 0.5  # a reporting filter, about twice the largest lidar difference at the survey stations
LABEL_REACH_M = 1.0  # stacked labels straddle a rear line, so the far one belongs to the next lot
NEAREST_LABEL_M = 1.0  # keeps a label beside the home from outweighing all the others
LARGEST_LISTED = 10
METHOD = ('The sheet value is a distance-weighted average of the elevations printed on or within 1 m of each lot, '
          'measured from the center of the concept home.')
LIMITS = [
    'Sheet 4 prints elevations along lot lines and gives no pad elevation for each home.',
    'Pads follow existing ground, so a difference shows how far the design would move the ground.',
    'Printed elevations were read from the drawing and have not been confirmed by the engineer.',
    'The vertical datum of sheet 4 is not stated in the data used here.',
]


def labels_around(lot: Polygon, labels: list[dict]) -> list[dict]:
    return [label for label in labels if lot.distance(Point(label['easting'], label['northing'])) <= LABEL_REACH_M]


def sheet_grade(labels: list[dict], home: Point) -> float:
    distances = np.array([home.distance(Point(label['easting'], label['northing'])) for label in labels])
    weights = 1/np.maximum(distances, NEAREST_LABEL_M)**2
    return float(np.dot(weights, [label['value'] for label in labels])/weights.sum())


def classify(difference_m: float) -> str:
    if abs(difference_m) <= AGREEMENT_LIMIT_M:
        return 'agrees'
    return 'pad_higher' if difference_m > 0 else 'pad_lower'


def compare_lot(lot_number: int, lot: Polygon, home: Point, pad_m: float, labels: list[dict]) -> dict:
    around = labels_around(lot, labels)
    if not around:
        return {'lot': lot_number, 'sheet_grade_m': None, 'difference_m': None, 'status': 'not_compared',
                'label_count': 0, 'surrounds_home': False}
    grade = round(sheet_grade(around, home), 2)
    difference = round(pad_m-grade, 2)
    hull = MultiPoint([(label['easting'], label['northing']) for label in around]).convex_hull
    return {'lot': lot_number, 'sheet_grade_m': grade, 'difference_m': difference, 'status': classify(difference),
            'label_count': len(around), 'surrounds_home': bool(hull.contains(home))}


def summarise(results: list[dict], grades: dict, lots: dict[int, Polygon]) -> dict:
    compared = [result for result in results if result['difference_m'] is not None]
    differences = np.array([result['difference_m'] for result in compared])
    largest = sorted(compared, key=lambda result: (-abs(result['difference_m']), result['lot']))[:LARGEST_LISTED]
    set_aside = []
    for label in grades['set_aside']:
        point = Point(label['easting'], label['northing'])
        beside = [number for number, lot in lots.items() if lot.distance(point) <= LABEL_REACH_M]
        set_aside.append({'printed_as_read': label['printed_as_read'], 'reason': label['reason'], 'lots': sorted(beside)})
    return {'counts': {key: Counter(result['status'] for result in results).get(key, 0)
                       for key in ('agrees', 'pad_higher', 'pad_lower', 'not_compared')},
            'median_difference_m': round(float(np.median(differences)), 2),
            'middle_90_percent_m': [round(float(value), 2) for value in np.percentile(differences, [5, 95])],
            'largest': [{'lot': result['lot'], 'difference_m': result['difference_m']} for result in largest],
            'home_not_surrounded_by_labels': [result['lot'] for result in compared if not result['surrounds_home']],
            'labels_read': grades['summary']['read'], 'labels_set_aside': set_aside}


def file_hash(root: Path, name: str) -> str:
    return hashlib.sha256((root/name).read_bytes()).hexdigest()


def build(root: Path = ROOT) -> dict:
    meta = json.loads((root/'src/data/meta.json').read_text())
    lots = json.loads((root/'src/data/registered_candidates.json').read_text())['lots']
    homes = {home['lot']: home for home in json.loads((root/HOMES_FILE).read_text())['homes']}
    pads = {record['lot']: record['pad_elevation_m']
            for record in json.loads((root/EARTHWORK_FILE).read_text())['lots']}
    grades = json.loads((root/GRADES_FILE).read_text())
    shapes = {lot['lot']: survey_polygon(lot['poly']) for lot in lots}
    results = []
    for number in sorted(shapes):
        envelope = survey_polygon([to_ll(x, z, meta) for x, z in homes[number]['envelope']])
        results.append(compare_lot(number, shapes[number], envelope.centroid, pads[number], grades['labels']))
    sources = [EARTHWORK_FILE, GRADES_FILE, 'scripts/compare_grading_sheet.py']
    return {'status': 'document_comparison', 'source': 'Sheet 4, SI101 Plano de Nivelación, February 2014',
            'method': METHOD, 'limits': LIMITS, 'agreement_limit_m': AGREEMENT_LIMIT_M,
            'source_sha256': {name: file_hash(root, name) for name in sources},
            'summary': summarise(results, grades, shapes), 'lots': results}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the saved comparison is out of date.')
    args = parser.parse_args()
    result = build()
    target = ROOT/OUTPUT
    if args.check:
        changed = differences(json.loads(target.read_text()), result, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit('The grading sheet comparison changed. Review and regenerate.')
    else:
        target.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n')
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
