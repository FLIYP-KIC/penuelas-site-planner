"""Compare existing ground under each concept home with the engineer's pad from grading sheet 4."""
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
from design_grades import GRADES_FILE, LABEL_REACH_M
from shapely.geometry import Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
REBUILD_TOLERANCE = 0.02  # differences are rounded to the centimetre
OUTPUT = 'src/data/sheet4_comparison.json'
AGREEMENT_LIMIT_M = 0.5  # a reporting filter, about twice the largest lidar difference at the survey stations
LARGEST_LISTED = 10
METHOD = "Each change is the engineer's pad elevation minus the median existing ground under the concept home."
LIMITS = [
    'Sheet 4 prints elevations along lot lines. The pad elevation is interpolated from them at the center of each home.',
    'Printed elevations were read from the drawing and have not been confirmed by the engineer.',
    'The vertical datum of sheet 4 is not stated in the data used here.',
]


def classify(change_m: float) -> str:
    if abs(change_m) <= AGREEMENT_LIMIT_M:
        return 'near_design'
    return 'raise_ground' if change_m > 0 else 'lower_ground'


def compare_lot(record: dict) -> dict:
    change = round(record['pad_elevation_m']-record['existing_ground_m'], 2)
    return {'lot': record['lot'], 'design_pad_m': record['pad_elevation_m'],
            'existing_ground_m': record['existing_ground_m'], 'change_m': change, 'status': classify(change),
            'label_count': record['label_count'], 'surrounds_home': record['surrounds_home']}


def summarise(results: list[dict], grades: dict, lots: dict[int, Polygon]) -> dict:
    changes = np.array([result['change_m'] for result in results])
    largest = sorted(results, key=lambda result: (-abs(result['change_m']), result['lot']))[:LARGEST_LISTED]
    counts = Counter(result['status'] for result in results)
    set_aside = []
    for label in grades['set_aside']:
        point = Point(label['easting'], label['northing'])
        beside = [number for number, lot in lots.items() if lot.distance(point) <= LABEL_REACH_M]
        set_aside.append({'printed_as_read': label['printed_as_read'], 'reason': label['reason'], 'lots': sorted(beside)})
    return {'counts': {key: counts.get(key, 0) for key in ('near_design', 'raise_ground', 'lower_ground')},
            'median_change_m': round(float(np.median(changes)), 2),
            'middle_90_percent_m': [round(float(value), 2) for value in np.percentile(changes, [5, 95])],
            'largest': [{'lot': result['lot'], 'change_m': result['change_m']} for result in largest],
            'home_not_surrounded_by_labels': [result['lot'] for result in results if not result['surrounds_home']],
            'labels_read': grades['summary']['read'], 'labels_set_aside': set_aside}


def file_hash(root: Path, name: str) -> str:
    return hashlib.sha256((root/name).read_bytes()).hexdigest()


def build(root: Path = ROOT) -> dict:
    lots = json.loads((root/'src/data/registered_candidates.json').read_text())['lots']
    records = json.loads((root/EARTHWORK_FILE).read_text())['lots']
    grades = json.loads((root/GRADES_FILE).read_text())
    shapes = {lot['lot']: survey_polygon(lot['poly']) for lot in lots}
    results = [compare_lot(record) for record in records]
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
