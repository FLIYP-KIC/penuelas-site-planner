"""Audit inherited lot geometry; never repair or mutate boundaries automatically."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import Polygon, mapping
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
TO_METRES = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)
EXPECTED_IDS = set(range(1, 152)) | set(range(181, 208))


def polygon(latlon):
    return Polygon([TO_METRES.transform(lon, lat) for lat, lon in latlon])


def review(lots, boundary, material_m2=1.0):
    ids = [lot['lot'] for lot in lots]
    if len(ids) != len(set(ids)) or set(ids) != EXPECTED_IDS:
        raise ValueError('Expected 178 unique lot IDs: 1–151 and 181–207')
    parcel = polygon([[p['lat'], p['lon']] for p in boundary])
    if not parcel.is_valid:
        raise ValueError(f'Invalid source parcel: {explain_validity(parcel)}')
    polygons = {l['lot']: polygon(l['poly']) for l in lots}
    rows = []
    for lot in sorted(lots, key=lambda x: x['lot']):
        q = polygons[lot['lot']]
        if lot['area_table_m2'] <= 0:
            raise ValueError(f'Non-positive plan area: lot {lot["lot"]}')
        difference = 100 * (q.area / lot['area_table_m2'] - 1)
        outside = q.difference(parcel).area if q.is_valid else None
        row = {'lot': lot['lot'], 'phase': 1 if lot['lot'] >= 181 else 2,
               'block': lot['block'], 'plan_area_m2': lot['area_table_m2'],
               'drawn_area_m2': round(q.area, 2),
               'difference_pct': round(difference, 1),
               'area_flag': abs(difference) > 20,
               'outside_parcel_flag': outside is not None and outside > material_m2,
               'valid': q.is_valid, 'validity_reason': explain_validity(q),
               'outside_parcel_m2': round(outside, 2) if outside is not None else None,
               'overlaps': []}
        rows.append(row)
    row_by_id = {r['lot']: r for r in rows}
    pairs = []
    for i, lot in enumerate(sorted(polygons)):
        a = polygons[lot]
        if not a.is_valid:
            continue
        for other in sorted(polygons)[i + 1:]:
            b = polygons[other]
            if not b.is_valid or not a.intersects(b):
                continue
            area = a.intersection(b).area
            if area > material_m2:
                pairs.append({'lots': [lot, other], 'overlap_m2': round(area, 2)})
                row_by_id[lot]['overlaps'].append(other)
                row_by_id[other]['overlaps'].append(lot)
    for row in rows:
        reasons = []
        if not row['valid']:
            reasons.append('invalid_polygon')
        if row['area_flag']:
            reasons.append('area_difference_over_20_percent')
        if row['outside_parcel_flag']:
            reasons.append('outside_parcel')
        if row['overlaps']:
            reasons.append('overlap')
        row['review_reasons'] = reasons
    return {'crs': 'EPSG:32161', 'threshold_m2': material_m2,
            'limitations': 'Plan areas and geographic outlines are inherited values, not independent survey verification. Area agreement does not validate location. No auto-repairs performed.',
            'summary': {'lots': len(rows), 'phase1': sum(r['phase'] == 1 for r in rows),
                        'phase2': sum(r['phase'] == 2 for r in rows),
                        'invalid_polygons': sum(not r['valid'] for r in rows),
                        'area_flags': sum(r['area_flag'] for r in rows),
                        'outside_parcel_flags': sum(r['outside_parcel_flag'] for r in rows),
                        'overlap_pairs': len(pairs),
                        'lots_needing_review': sum(bool(r['review_reasons']) for r in rows)},
            'lots': rows, 'overlap_pairs': pairs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/geometry')
    args = parser.parse_args()
    sources = ['lots-181-207.json', 'lots-1-151.json', 'survey-boundary.json']
    lots = json.loads((ROOT / sources[0]).read_text()) + json.loads((ROOT / sources[1]).read_text())
    boundary = json.loads((ROOT / sources[2]).read_text())
    result = review(lots, boundary)
    result['source_sha256'] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'audit.json').write_text(json.dumps(result, indent=2) + '\n')
    selected = [r for r in result['lots'] if r['review_reasons']]
    selected.sort(key=lambda r: (not r['valid'], abs(r['difference_pct'])), reverse=True)
    with (args.output / 'repair-queue.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['lot', 'phase', 'block', 'plan_area_m2', 'drawn_area_m2', 'difference_pct', 'outside_parcel_m2', 'overlaps', 'review_reasons'])
        writer.writeheader()
        for row in selected:
            writer.writerow({k: ';'.join(map(str, row[k])) if isinstance(row[k], list) else row[k] for k in writer.fieldnames})
    lookup = {l['lot']: l for l in lots}
    features = [{'type': 'Feature', 'properties': r,
                 'geometry': mapping(Polygon([(lon, lat) for lat, lon in lookup[r['lot']]['poly']]))}
                for r in result['lots']]
    (args.output / 'lots-review.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, indent=2) + '\n')
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()
