"""Audit inherited lot geometry; never repair or mutate boundaries automatically."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, mapping
from shapely.ops import unary_union
from shapely.validation import explain_validity

ROOT = Path(__file__).resolve().parents[1]
TO_METRES = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)
EXPECTED_IDS = set(range(1, 152)) | set(range(181, 208))
FIRST_PHASE_1_LOT = 181
# The home as the viewer models it: (part, width m, depth m, centre offset m along the home's long axis).
# tests/test_project.py checks these against the boxes in src/viewer.js.
HOME_PARTS = (('body', 7.70, 10.52, 3.05), ('carport', 5.91, 6.50, -5.26))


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
        row = {'lot': lot['lot'], 'phase': 1 if lot['lot'] >= FIRST_PHASE_1_LOT else 2,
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



def home_footprint(lat, lon, angle):
    """Ground outline of a modeled home in EPSG:32161, from its viewer position and rotation."""
    east, north = TO_METRES.transform(lon, lat)
    cos, sin = math.cos(angle), math.sin(angle)

    def place(x, z):
        # Viewer frame: x points east, z points south, and the angle turns about the vertical axis.
        return east + x * cos + z * sin, north + x * sin - z * cos

    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    return unary_union([Polygon([place(sx * width / 2, centre + sz * depth / 2) for sx, sz in corners])
                        for _, width, depth, centre in HOME_PARTS])


def review_homes(lots, homes, material_m2=1.0):
    """Compare each modeled home with its own lot and with the other homes. Reports only."""
    polygons = {lot['lot']: polygon(lot['poly']) for lot in lots}
    footprints, rows, missing = {}, [], []
    for number in sorted(polygons):
        home = homes.get(str(number))
        if home is None:
            missing.append(number)
            continue
        shape = home_footprint(home['lat'], home['lon'], home['ang'])
        footprints[number] = shape
        lot = polygons[number]
        outside = shape.difference(lot).area if lot.is_valid else None
        rows.append({'lot': number, 'footprint_m2': round(shape.area, 2),
                     'outside_lot_m2': round(outside, 2) if outside is not None else None,
                     'outside_lot_pct': round(100 * outside / shape.area, 1) if outside is not None else None,
                     'outside_lot_flag': outside is not None and outside > material_m2})
    numbers = sorted(footprints)
    pairs = []
    for i, number in enumerate(numbers):
        for other in numbers[i + 1:]:
            if footprints[number].intersects(footprints[other]):
                area = footprints[number].intersection(footprints[other]).area
                if area > material_m2:
                    pairs.append({'lots': [number, other], 'overlap_m2': round(area, 2)})
    return {'threshold_m2': material_m2,
            'limitations': 'Home positions and lot outlines are both inherited estimates. A home outside its traced lot shows the two disagree; it does not show which is wrong.',
            'summary': {'homes': len(rows), 'homes_outside_lot': sum(r['outside_lot_flag'] for r in rows),
                        'home_overlap_pairs': len(pairs), 'lots_without_home': missing},
            'homes': rows, 'overlap_pairs': pairs}


def review_streets(lots, features, material_m=1.0):
    """Measure how much traced street centerline runs inside lot polygons. Reports only."""
    polygons = {lot['lot']: polygon(lot['poly']) for lot in lots}
    streets = [LineString([TO_METRES.transform(lon, lat) for lat, lon in feature['coordinates']])
               for feature in features if feature['kind'] == 'street']
    total = sum(street.length for street in streets)
    valid = {number: shape for number, shape in polygons.items() if shape.is_valid}
    lot_area = unary_union(list(valid.values())) if valid else Polygon()
    inside = sum(street.intersection(lot_area).length for street in streets)
    rows = []
    for number in sorted(valid):
        length = sum(street.intersection(valid[number]).length for street in streets)
        if length > material_m:
            rows.append({'lot': number, 'street_inside_m': round(length, 2)})
    return {'threshold_m': material_m,
            'limitations': 'Street traces and lot outlines were registered separately. Overlap shows they disagree; it does not show which is wrong. Centerlines only: pavement and right-of-way widths are not modeled.',
            'summary': {'street_length_m': round(total, 1), 'inside_lots_m': round(inside, 1),
                        'inside_lots_pct': round(100 * inside / total, 1) if total else 0.0,
                        'lots_crossed': len(rows)},
            'lots': rows}


def area_by_phase(lots):
    """Total plan-table and drawn area for each phase."""
    result = {}
    for name, members in (('phase1', [l for l in lots if l['lot'] >= FIRST_PHASE_1_LOT]),
                          ('phase2', [l for l in lots if l['lot'] < FIRST_PHASE_1_LOT])):
        plan = sum(l['area_table_m2'] for l in members)
        drawn = sum(polygon(l['poly']).area for l in members)
        result[name] = {'lots': len(members), 'plan_m2': round(plan, 2), 'drawn_m2': round(drawn, 2),
                        'difference_pct': round(100 * (drawn / plan - 1), 1) if plan else None}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/geometry')
    args = parser.parse_args()
    sources = ['lots-181-207.json', 'lots-1-151.json', 'survey-boundary.json', 'src/data/homes.json', 'infrastructure-review.json']
    lots = json.loads((ROOT / sources[0]).read_text()) + json.loads((ROOT / sources[1]).read_text())
    boundary = json.loads((ROOT / sources[2]).read_text())
    result = review(lots, boundary)
    result['area_by_phase'] = area_by_phase(lots)
    result['homes_review'] = review_homes(lots, json.loads((ROOT / sources[3]).read_text()))
    result['streets_review'] = review_streets(lots, json.loads((ROOT / sources[4]).read_text())['features'])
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
    flagged_homes = [h for h in result['homes_review']['homes'] if h['outside_lot_flag']]
    flagged_homes.sort(key=lambda h: h['outside_lot_m2'], reverse=True)
    with (args.output / 'homes-outside-lot.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['lot', 'footprint_m2', 'outside_lot_m2', 'outside_lot_pct'])
        writer.writeheader()
        for home in flagged_homes:
            writer.writerow({k: home[k] for k in writer.fieldnames})
    print(json.dumps({'lots': result['summary'], 'area_by_phase': result['area_by_phase'],
                      'homes': result['homes_review']['summary'],
                      'streets': result['streets_review']['summary']}, indent=2))


if __name__ == '__main__':
    main()
