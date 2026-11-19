"""Estimate Phase 2 site development cost from the Phase 1 site workbook and measured quantities.

The 27-home site workbook (scripts/data/site-cost-source.json) supplies every rate. Each line's
Phase 2 quantity comes from the basis recorded in BASIS: one per home, lot frontage or street
length measured on the recovered plan (src/data/registered_candidates.json), lot earthwork
volumes from step 2 (src/data/aligned_earthwork.json), the utility takeoffs from sheets 17 and 18,
or the Phase 1 amount carried as a benchmark. Lines with no usable price or no Phase 2 scope
are listed separately. The result is written to scripts/data/site-estimate.json.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_sheet_lots as register
from financing_workbooks import MODELS, find_line, read_model
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'scripts/data/site-cost-source.json'
CANDIDATES = 'src/data/registered_candidates.json'
EARTHWORK = 'src/data/aligned_earthwork.json'
SEWER = 'scripts/data/sewer-network.json'
WATER = 'scripts/data/water-network.json'
RECORD = 'scripts/data/site-estimate.json'
HOMES = {1: 27, 2: 151}
STREET_REACH_M = 15.0  # centreline within this distance of a phase's lots serves that phase
FRONTAGE_REACH_M = 8.0  # lot boundary within this distance of a centreline is frontage (half an 11-13 m right-of-way, plus margin)
SEWER_REACH_M = 20.0
SEWER_SERVES_SHARE = 0.25  # a run serves a phase when its lots lie within SEWER_REACH_M of this share of it
UNPRICED = 0.01  # the workbook carries some prices of about $0.000000001

# How each workbook row's Phase 2 quantity is found.
BASIS = {
    2: 'per home', 3: 'unpriced', 4: 'one per contract', 5: 'unpriced',
    8: 'one per contract', 9: 'per home', 10: 'earthwork volume', 11: 'per home',
    12: 'per home, no volume basis', 13: 'not estimated',
    16: 'per home', 17: 'lot frontage', 18: 'lot frontage', 19: 'street length, scaled lump sum', 20: 'street length',
    23: 'unpriced', 24: 'water main', 25: 'water hydrants', 26: 'water main ratio', 27: 'water main ratio',
    28: 'water main ratio', 29: 'water main',
    32: 'sewer network', 33: 'sewer network', 34: 'sewer network', 35: 'sewer network', 36: 'sewer network',
    37: 'sewer network',
    40: 'not estimated', 41: 'unpriced', 42: 'unpriced',
    45: 'street length', 46: 'per home', 47: 'street length', 48: 'per home', 49: 'per home', 50: 'per home',
    51: 'homes ratio', 52: 'street length',
}
SECTIONS = [(2, 5), (8, 13), (16, 20), (23, 29), (32, 37), (40, 42), (45, 52)]
# Grouping for the totals: how much of the estimate rests on measurement, counts or benchmarks.
CONFIDENCE = {
    'lot frontage': 'measured', 'street length': 'measured', 'earthwork volume': 'measured', 'sewer network': 'measured',
    'per home': 'per home', 'homes ratio': 'per home',
    'per home, no volume basis': 'benchmark', 'street length, scaled lump sum': 'benchmark',
    'one per contract': 'benchmark', 'water main ratio': 'benchmark',
    'water main': 'measured', 'water hydrants': 'measured',
}
COUNTED_UNITS = {'ea', 'house'}
RANGE_NOTE = ('Cut and fill is priced two ways: per home, as the Phase 1 workbook prices it (low), and by the earth '
              "the lots move at Phase 1's cost per m³ (high). Phase 1's lots are mostly fill and Phase 2's mostly cut, "
              'and no source prices cut and fill apart, so neither price is confirmed for Phase 2. The range lies '
              'between those two prices; it is not a bound on the cost, and hauling the surplus cut is outside both. '
              'Not a contractor quote.')
NOT_ESTIMATED_REASON = {
    13: 'The one retention basin drawn on the plan lies beside Phase 1 (18 m from its lots, 188 m from Phase 2). '
        'The stormwater sheet (12) drains Phase 2 to two outfalls of its own, not to this basin, and draws no second '
        'pond. Whether those outfalls need detention is for the engineer.',
    40: 'Phase 1 prices one inlet and carries the storm pipe and excavation at about $0, '
        "so there is no storm drainage rate to price sheet 12's quantities with.",
}


def money(value):
    return round(value + 0.0, 2)


def measure(root=ROOT):
    """Street, frontage and sewer-trace lengths serving each phase, in metres (EPSG:32161)."""
    plan = json.loads((root / CANDIDATES).read_text(encoding='utf-8'))
    project = lambda pts: [register.FROM_GEOGRAPHIC.transform(lon, lat) for lat, lon in pts]
    lots = [(lot['phase'], Polygon(project(lot['poly']))) for lot in plan['lots']]
    by_phase = {ph: unary_union([p for q, p in lots if q == ph]) for ph in HOMES}
    streets = [(f['name'], LineString(project(f['coordinates']))) for f in plan['features'] if f['kind'] == 'street']
    sewers = [LineString(project(f['coordinates'])) for f in plan['features'] if f['kind'] == 'sewer']
    centrelines = unary_union([line for _, line in streets])
    result = {}
    for ph, area in by_phase.items():
        reach = area.buffer(STREET_REACH_M)
        per_street = {name: round(line.intersection(reach).length, 1) for name, line in streets}
        result[ph] = {
            'lots': sum(1 for q, _ in lots if q == ph),
            'streets_m': {name: length for name, length in per_street.items() if length},
            'street_m': round(sum(per_street.values()), 1),
            'frontage_m': round(sum(p.exterior.intersection(centrelines.buffer(FRONTAGE_REACH_M)).length
                                    for q, p in lots if q == ph), 1),
            'sewer_trace_m': round(sum(s.intersection(area.buffer(SEWER_REACH_M)).length for s in sewers), 1),
        }
    return result


def sewer_network(root=ROOT):
    """The sewer runs and manholes read from sheet 17 that serve each phase.

    A run serves the phase whose lots lie within SEWER_REACH_M of most of it, if that is at least
    SEWER_SERVES_SHARE of its length. Runs past neither phase's lots join Phase 2 only when they connect to
    Phase 2's runs alone, as its outlet run toward PR-132 does. The east trunk to PR-132 connects to Phase 1's
    runs, but it also carries the east section's 37 lots outside the deal, so it is kept apart. A manhole
    belongs to the phase whose runs meet it."""
    plan = json.loads((root / CANDIDATES).read_text(encoding='utf-8'))
    network = json.loads((root / SEWER).read_text(encoding='utf-8'))
    project = lambda pts: [register.FROM_GEOGRAPHIC.transform(lon, lat) for lat, lon in pts]
    reach = {ph: unary_union([Polygon(project(lot['poly'])) for lot in plan['lots'] if lot['phase'] == ph]).buffer(SEWER_REACH_M)
             for ph in HOMES}
    manholes, runs = network['manholes'], network['runs']
    phase = {}
    for k, run in enumerate(runs):
        a, b = manholes[run['from']], manholes[run['to']]
        line = LineString([(a['easting'], a['northing']), (b['easting'], b['northing'])])
        share = {ph: line.intersection(area).length / line.length for ph, area in reach.items()}
        best = max(share, key=share.get)
        phase[k] = best if share[best] >= SEWER_SERVES_SHARE else None
    meets = {}
    for k, run in enumerate(runs):
        for m in (run['from'], run['to']):
            meets.setdefault(m, set()).add(k)
    apart, placed = [], set()
    for start in [k for k in phase if phase[k] is None]:
        if start in placed:
            continue
        group, stack = set(), [start]
        while stack:
            k = stack.pop()
            if k not in group:
                group.add(k)
                stack += [j for m in (runs[k]['from'], runs[k]['to']) for j in meets[m] if phase[j] is None]
        placed |= group
        joined = {phase[j] for k in group for m in (runs[k]['from'], runs[k]['to']) for j in meets[m] if phase[j] is not None}
        apart.append((group, joined))
    for group, joined in apart:
        if joined == {2}:
            for k in group:
                phase[k] = 2
    result = {}
    for ph in HOMES:
        own = sorted(k for k in phase if phase[k] == ph)
        result[str(ph)] = {
            'runs': len(own),
            'pipe_m': round(sum(runs[k]['measured_m'] for k in own), 1),
            'manholes': len({m for k in own for m in (runs[k]['from'], runs[k]['to'])}),
            'unlabelled_m': round(sum(runs[k]['measured_m'] for k in own if 'length' not in runs[k]), 1),
        }
    return {'file': SEWER, 'sha256': hashlib.sha256((root / SEWER).read_bytes()).hexdigest(), **result,
            'east_trunk_m': round(sum(runs[k]['measured_m'] for group, joined in apart if joined != {2} for k in group), 1),
            'rule': 'A run serves the phase whose lots lie within 20 m of most of it, and of at least a quarter of it. '
                    "Runs past neither phase join Phase 2 only when they connect to Phase 2's runs alone, as its outlet "
                    'run toward PR-132 does. The east trunk to PR-132 also carries the 37 east-section lots outside the '
                    'deal and is kept apart. The 12.7 m unlabelled link is counted, to stay on the cautious side.'}


def water_network(root=ROOT):
    """Phase 2's dedicated main and hydrants from sheet 18, with the shared approach recorded separately."""
    data = (root / WATER).read_bytes()
    takeoff = json.loads(data)
    west = takeoff['phase2']
    return {
        'file': WATER, 'sha256': hashlib.sha256(data).hexdigest(), 'page': takeoff['page'], 'sheet': takeoff['sheet'],
        'main_m': west['main_m'], 'hydrants': west['hydrant_count'], 'shared_feed_m': takeoff['shared_feed']['main_m'],
    }


def earthwork(root=ROOT):
    """Lot cut and fill per phase from step 2, and the earth each phase moves (cut plus fill), in m³."""
    path = root / EARTHWORK
    totals = json.loads(path.read_text(encoding='utf-8'))['totals_m3']
    phases = {ph: totals[f'phase_{ph}'] for ph in HOMES}
    return {'file': EARTHWORK, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            **{str(ph): {**v, 'moved': round(v['cut'] + v['fill'], 1), 'fill_minus_cut': round(v['fill'] - v['cut'], 1)}
               for ph, v in phases.items()}}


def build(root=ROOT):
    source = json.loads((root / SOURCE).read_text(encoding='utf-8'))
    cells = source['cells']
    value = lambda ref: (cells.get(ref) or {}).get('value')
    lengths = measure(root)
    earth = earthwork(root)
    sewer = sewer_network(root)
    water = water_network(root)
    water_quantities = {'water main': water['main_m'], 'water hydrants': water['hydrants']}
    workbook_pipe_m = value('D33')  # the workbook's Phase 1 sewer pipe, the base for its per-metre items
    # Phase 1 prices cut and fill per home with no volumes; spread its total over the earth its lots move.
    rate_per_m3 = value('D10') * value('F10') / earth['1']['moved']
    ratio = {
        'homes ratio': HOMES[2] / HOMES[1],
        'lot frontage': lengths[2]['frontage_m'] / lengths[1]['frontage_m'],
        'street length': lengths[2]['street_m'] / lengths[1]['street_m'],
        'water main ratio': water['main_m'] / value('D24'),  # fittings, restraints and excavation per metre of main
    }
    rows, totals = [], {}
    for first, last in SECTIONS:
        for row in range(first, last + 1):
            basis = BASIS[row]
            quantity, unit, price = value(f'D{row}'), value(f'E{row}'), value(f'F{row}')
            phase1 = quantity * price
            phase2_unit, phase2_price = unit.strip(), price
            if basis in ('unpriced', 'not estimated') or price < UNPRICED:
                phase2_quantity = None
            elif basis == 'one per contract':
                phase2_quantity = quantity
            elif basis.startswith('per home'):
                phase2_quantity = HOMES[2]  # one per home, whatever count Phase 1 priced
            elif basis == 'earthwork volume':
                phase2_quantity, phase2_unit, phase2_price = earth['2']['moved'], 'm3', rate_per_m3
            elif basis in water_quantities:
                phase2_quantity = water_quantities[basis]
            elif basis == 'sewer network':
                if row == 32:
                    phase2_quantity = sewer['2']['manholes']
                elif unit.strip() == 'ml':
                    phase2_quantity = sewer['2']['pipe_m']
                else:  # excavation, misc parts and air vents at the workbook's amount per metre of its pipe
                    phase2_quantity = quantity * sewer['2']['pipe_m'] / workbook_pipe_m
                    if unit.strip().lower() in COUNTED_UNITS:
                        phase2_quantity = math.ceil(phase2_quantity - 1e-9)
            else:
                key = 'street length' if basis.startswith('street') else basis
                phase2_quantity = quantity * ratio[key]
                if unit.strip().lower() in COUNTED_UNITS:
                    phase2_quantity = math.ceil(phase2_quantity - 1e-9)
            entry = {'row': row, 'item': value(f'A{row}').strip(), 'unit': unit.strip(), 'rate': price if price >= UNPRICED else 0,
                     'phase1_quantity': quantity, 'phase1_cost': money(phase1), 'basis': basis,
                     'phase2_quantity': None if phase2_quantity is None else round(phase2_quantity, 2),
                     'phase2_cost': None if phase2_quantity is None else money(phase2_quantity * phase2_price)}
            if phase2_unit != unit.strip():
                entry.update(phase2_unit=phase2_unit, phase2_rate=round(phase2_price, 4))
            if basis == 'earthwork volume':
                entry['phase2_cost_range'] = {'per_home': money(HOMES[2] * price), 'by_volume': entry['phase2_cost']}
            if basis == 'not estimated':
                entry['reason'] = NOT_ESTIMATED_REASON[row]
            rows.append(entry)
            if entry['phase2_cost'] is not None:
                group = CONFIDENCE[basis]
                totals[group] = money(totals.get(group, 0) + entry['phase2_cost'])
    phase1_total = money(sum(r['phase1_cost'] for r in rows))
    phase2_total = money(sum(totals.values()))
    spread = sum(r['phase2_cost_range']['by_volume'] - r['phase2_cost_range']['per_home'] for r in rows if 'phase2_cost_range' in r)
    phase2_low = money(phase2_total - spread)
    workbook = read_model(MODELS['phase2'], root)
    budget = find_line(workbook, 'NEW SITE IMPROVEMENTS')
    return {
        'note': 'Generated by scripts/site_estimate.py. Rates from the 27-home site workbook; Phase 2 quantities '
                'from the bases recorded per row. Not a contractor quote.',
        'source': {'file': source['file'], 'sha256': source['sha256']},
        'homes': {'phase1': HOMES[1], 'phase2': HOMES[2]},
        'measured': {str(k): v for k, v in lengths.items()},
        'ratios': {k: round(v, 4) for k, v in ratio.items()},
        'sewer_network': sewer,
        'water_network': water,
        'earthwork': {**earth, 'phase1_rate_per_m3': round(rate_per_m3, 4),
                      'phase2_surplus_cut_m3': round(-earth['2']['fill_minus_cut'], 1),
                      'covers': 'Lots only. Streets, the pond, common areas, walls, slopes, topsoil and rock are excluded.'},
        'checks': {
            'phase1_frontage_ft': round(lengths[1]['frontage_m'] * 3.28084),
            'phase1_workbook_sidewalk_ft': value('D17'),
            'sewer_trace_ratio': round(lengths[2]['sewer_trace_m'] / lengths[1]['sewer_trace_m'], 4),
            'phase1_drawn_sewer_m': sewer['1']['pipe_m'], 'phase1_workbook_sewer_m': workbook_pipe_m,
            'phase1_drawn_manholes': sewer['1']['manholes'], 'phase1_workbook_manholes': value('D32'),
        },
        'rows': rows,
        'phase1_total': phase1_total,
        'phase1_total_in_workbook': value('D54'),
        'phase2_total': phase2_total,
        'phase2_per_home': money(phase2_total / HOMES[2]),
        'phase2_range': {'low': phase2_low, 'high': phase2_total,
                         'low_per_home': money(phase2_low / HOMES[2]), 'high_per_home': money(phase2_total / HOMES[2]),
                         'note': RANGE_NOTE},
        'phase2_by_confidence': totals,
        'not_estimated': [r['item'] for r in rows if r['basis'] == 'not estimated'],
        'unpriced': [r['item'] for r in rows if r['basis'] == 'unpriced' or (r['phase2_cost'] is None and r['basis'] != 'not estimated')]
                    + [f"Shared potable water approach ({water['shared_feed_m']:.1f} m from sheet 18, phase allocation open)",
                       f"Hauling Phase 2's surplus cut ({-earth['2']['fill_minus_cut']:,.0f} m³ more cut than fill on its lots)"],
        'comparison': {
            'workbook_site_budget': money(budget['cost']),
            'workbook_site_budget_per_home': money(budget['cost'] / HOMES[2]),
            'estimate_minus_budget': money(phase2_total - budget['cost']),
            'low_minus_budget': money(phase2_low - budget['cost']),
            'phase1_scaled_by_homes': money(value('D54') * HOMES[2] / HOMES[1]),
        },
    }


def differences(saved, rebuilt, path='estimate'):
    """Changes between two records, allowing platform roundoff in the geometry measurements.

    Lengths are rounded to 0.1 m, so a value on a rounding boundary can differ by 0.1 m between
    machines; that moves costs by well under one part in 10,000. Counts, bases and text stay exact.
    """
    if isinstance(saved, dict) and isinstance(rebuilt, dict) and saved.keys() == rebuilt.keys():
        return [d for key in saved for d in differences(saved[key], rebuilt[key], f'{path}.{key}')]
    if isinstance(saved, list) and isinstance(rebuilt, list) and len(saved) == len(rebuilt):
        return [d for i, (a, b) in enumerate(zip(saved, rebuilt)) for d in differences(a, b, f'{path}[{i}]')]
    if isinstance(saved, float) and isinstance(rebuilt, float):
        if math.isclose(saved, rebuilt, rel_tol=1e-4, abs_tol=0.15):
            return []
    if saved == rebuilt:
        return []
    return [f'{path}: saved={saved!r}, rebuilt={rebuilt!r}']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded estimate is out of date')
    args = parser.parse_args()
    record = build()
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    target = ROOT / RECORD
    if args.check:
        changed = differences(json.loads(target.read_text(encoding='utf-8')), json.loads(text))
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{RECORD} is out of date. Review the change and regenerate.')
    else:
        target.write_text(text, encoding='utf-8', newline='\n')
    span = record['phase2_range']
    print(f"Phase 2 site estimate ${span['low']:,.2f} to ${span['high']:,.2f} "
          f"(${span['low_per_home']:,.2f} to ${span['high_per_home']:,.2f} per home) "
          f"against a ${record['comparison']['workbook_site_budget']:,.2f} workbook budget")


if __name__ == '__main__':
    main()
