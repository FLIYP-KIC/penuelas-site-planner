"""Build the private Phase 2 contractor bid sheet and its side-by-side comparison with the site estimate.

The published Phase 2 site estimate (scripts/data/site-estimate.json, written by scripts/site_estimate.py)
is reproduced line by line at its own quantities and rates. Prices that Anita designates in
scripts/data/bid-prices.json are then applied to the same quantities. Work the estimate left out is added
as its own lines with quantities from the drawings: storm drainage from sheet 12, hauling and disposal of
Phase 2's surplus earth, and the 112.7 m water approach from sheet 18 that both phases share. A line with
no designated price is "unpriced" and stays listed beside the total. Changes are reported in two parts:
price changes (a new rate on the published quantity) and quantity changes (work added to the estimate, or
a revised quantity).

Writes four private files:
  scripts/data/bid-sheet.json  the record
  scripts/data/bid-sheet.csv   every line with its previous and selected rate, and blank contractor columns
  scripts/data/bid-form.csv    the pricing form for the contractor (the owner's own team), without the rates
  docs/bid-plan.svg            Phase 2 storm drainage with its two outfalls
None of them belongs in the public build.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
import textwrap
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_tolerance import differences

ROOT = Path(__file__).resolve().parents[1]
ESTIMATE = 'scripts/data/site-estimate.json'
WORKBOOK = 'scripts/data/site-cost-source.json'
STORM = 'scripts/data/storm-network.json'
WATER = 'scripts/data/water-network.json'
PLAN = 'src/data/registered_candidates.json'
PRICES = 'scripts/data/bid-prices.json'
RECORD = 'scripts/data/bid-sheet.json'
SHEET = 'scripts/data/bid-sheet.csv'
FORM = 'scripts/data/bid-form.csv'
BID_PLAN = 'docs/bid-plan.svg'
HOMES = 151
TOLERANCE = 1e-6  # the record is plain arithmetic on saved records, so a rebuild should agree exactly
PLAN_TOLERANCE_PX = 0.15  # the plan projects lot corners with pyproj, rounded to 0.1 px

# The estimate's sections, by workbook row (scripts/site_estimate.py SECTIONS).
SECTIONS = [('Insurance and mobilization', 2, 5), ('Earthwork', 8, 13), ('Streets, sidewalks and curbs', 16, 20),
            ('Water', 23, 29), ('Sanitary sewer', 32, 37), ('Storm drainage', 40, 42),
            ('Electrical and communications', 45, 52)]
SHARED_SECTION = 'Water: shared approach'
SHARED_SCOPE = 'Shared by both phases, allocation open'
WORKBOOK_NAME = '27-home site workbook'
WORKBOOK_DATE = 'unknown (the workbook is undated; received November 17, 2026)'
UNITS = {'ea': 'each', 'ls': 'lump sum', 'l/s': 'lump sum', 'house': 'per home', 'ml': 'linear metre (metro lineal)',
         'pl': 'linear foot (pie lineal)', 'm3': 'cubic metre', 'm': 'metre'}
DESCRIPTION = {
    2: "Insurance, bonds and workers' compensation, per home", 3: 'Materials not priced in other lines',
    4: 'Mobilization, once per contract', 5: 'Demobilization',
    8: 'Erosion and sedimentation control plan (Plan CES)', 9: 'Clearing and grubbing, per lot',
    10: 'Lot cut and fill to the sheet 4 grades', 11: 'House pads', 12: 'Additional fill, per home',
    13: 'Retention or detention pond', 16: 'Driveways and ramps, per home',
    17: 'Sidewalks along lot frontage', 18: 'Curbs and gutters along lot frontage',
    19: 'Asphalt paving, lump sum scaled by street length', 20: 'Accessible (ADA) curb ramps',
    23: '4-inch tap at the connection to the existing main at PR-132',
    24: '4-inch SDR-14 water main, with 1/2-inch type K copper service pipe',
    25: '4-inch fire hydrant and valve assembly', 26: 'Mechanical-joint fittings (unit "ml" unconfirmed)',
    27: 'Thrust blocks and restraints', 28: 'Water trench excavation', 29: 'Detectable tape over the water main',
    32: 'Sanitary manholes', 33: '8-inch SDR-35 sewer pipe', 34: 'Detectable tape over the sewer',
    35: 'Sewer trench excavation', 36: 'Miscellaneous sewer parts', 37: 'Sewer air vents',
    40: 'Storm inlets (pocetos)', 41: 'Corrugated storm pipe, ADS N-12 or equal (sheet 14 notes)',
    42: 'Storm trench excavation (workbook unit "ml")',
    45: 'Communications trenching, lump sum scaled by street length', 46: 'Communications rough-in, per home',
    47: 'Electrical trenching, lump sum scaled by street length', 48: 'Electrical rough-in, per home',
    49: 'House connection and wiring, per home', 50: 'Pole wiring, pedestals and similar, per home',
    51: 'Transformers', 52: 'Street light poles',
}
INCLUSIONS = {
    10: 'Not stated. The workbook prices cut and fill per home with no volumes, and does not mention hauling.',
    24: "Pipe plus 1/2-inch copper service pipe, per the item's wording. Nothing else stated.",
    41: 'To be stated by the contractor: supply, laying, bedding, backfill, joints.',
}
NOT_STATED = 'Not stated in the workbook.'
BLANK = 'To be stated by the contractor.'
# Lot cut and fill can be priced three ways, and the work is counted once whichever is used.
CUT_AND_FILL = {'low': 'W10-home', 'high': 'W10-m3', 'itemized': ('EW-1', 'EW-2')}
# Catchment areas that sheet 11 draws for each outfall, read by eye (docs/utility-layers.md, section 6).
CATCHMENT_ACRES = {22: 9.40, 23: 10.15, 24: 11.26}
OUTFALL_NAMES = {23: ('West outfall', 'a headwall at PR-132, south-west of block A'),
                 24: ('Centre outfall', 'a headwall east of the entrance road')}
ENGINEER_QUESTIONS = [
    "Do Phase 2's two outfalls need detention? Their catchments total 21.4 acres on sheet 11 (read by eye), against "
    "9.40 acres for the retention basin, and no second pond is drawn. Sheet 12 routes only Phase 1's line to the basin.",
    'Confirm the pipe size of the two links whose diameter label is unread on sheet 12 (about 12 m).',
    'Confirm the Registro "A" inverts. They rise 0.90 m toward the outfall on sheet 12, and sheet 13 prints different ones.',
    'Confirm the run from Poceto 18 to 19: printed 31.58 m, drawn 27.45 m.',
    "Say where the centre outfall's water goes. Sheet 12 does not show it.",
]


def sha256(root, name):
    return hashlib.sha256((root / name).read_bytes()).hexdigest()


def load(root, name):
    return json.loads((root / name).read_text(encoding='utf-8'))


def money(value):
    return round(value + 0.0, 2)


def whole_dollars(amount):
    """Whole dollars rounded half up, as the viewer's dollars() does with Math.round."""
    return int(math.floor(Decimal(repr(float(amount))) + Decimal('0.5')))


def unit_key(unit):
    return unit.strip().lower()


def storm_takeoff(root):
    """Phase 2's storm drainage from sheet 12: everything that drains to the outfalls nearest its lots."""
    net = load(root, STORM)
    structures = {s['id']: s for s in net['structures']}
    phase2_outfalls = sorted(int(k) for k in net['phases']['2']['lots_by_outfall_of_nearest_inlet'])
    runs = [r for r in net['runs'] if structures[r['downstream']]['outfall'] in phase2_outfalls]
    own = [s for s in net['structures'] if s['outfall'] in phase2_outfalls]
    by_size = {}
    for r in runs:
        size = r.get('diameter_in')
        entry = by_size.setdefault('unread' if size is None else str(size), {'runs': 0, 'drawn_m': 0.0, 'printed_m': 0.0,
                                                                            'drawn_where_printed_m': 0.0})
        entry['runs'] += 1
        entry['drawn_m'] += r['measured_m']
        if 'length' in r:
            entry['printed_m'] += r['length']
            entry['drawn_where_printed_m'] += r['measured_m']
    order = sorted((k for k in by_size if k != 'unread'), key=int) + (['unread'] if 'unread' in by_size else [])
    name = lambda k: 'Poceto ' + structures[k]['name'] if structures[k]['kind'] == 'inlet' else structures[k]['name']
    outfalls = []
    for k in phase2_outfalls:
        feeding = next(r for r in runs if r['downstream'] == k)
        drained = [r for r in runs if structures[r['downstream']]['outfall'] == k]
        label, where = OUTFALL_NAMES[k]
        outfalls.append({
            'id': k, 'name': label, 'below': name(feeding['upstream']), 'location': where,
            'easting': structures[k]['easting'], 'northing': structures[k]['northing'],
            'lat': structures[k]['lat'], 'lon': structures[k]['lon'],
            'inlets': sum(1 for s in own if s['outfall'] == k and s['kind'] == 'inlet'),
            'junction_boxes': sum(1 for s in own if s['outfall'] == k and s['kind'] == 'junction box'),
            'pipe_m': round(sum(r['measured_m'] for r in drained), 2),
            'lots_nearest': net['phases']['2']['lots_by_outfall_of_nearest_inlet'][str(k)],
            'catchment_acres_sheet11_by_eye': CATCHMENT_ACRES[k],
            'retention_basin_distance_m': structures[k]['retention_basin_distance_m'],
        })
    return {
        'file': STORM, 'sha256': sha256(root, STORM), 'sheet': net['sheet'], 'crs': net['crs'],
        'outfall_ids': phase2_outfalls,
        'inlets': sum(1 for s in own if s['kind'] == 'inlet'),
        'junction_boxes': sum(1 for s in own if s['kind'] == 'junction box'),
        'headwalls': sum(1 for s in own if s['kind'] == 'headwall'),
        'runs': len(runs),
        'pipe_m': round(sum(r['measured_m'] for r in runs), 2),
        'pipe_by_diameter_in': {k: {key: round(v, 2) if isinstance(v, float) else v for key, v in by_size[k].items()}
                                for k in order},
        'unread_diameter_runs': [f"{name(r['upstream'])} to {name(r['downstream'])} ({r['measured_m']:.2f} m)"
                                 for r in runs if r.get('diameter_in') is None],
        'printed_differs_over_0_5_m': [
            f"{name(r['upstream'])} to {name(r['downstream'])}: printed {r['length']:.2f} m, drawn {r['measured_m']:.2f} m"
            for r in runs if 'length' in r and abs(r['length'] - r['measured_m']) > 0.5],
        'structures': [{'name': name(s['id']) if s['kind'] != 'headwall' else OUTFALL_NAMES[s['id']][0],
                        'kind': s['kind'], 'outfall': s['outfall'], 'top': s.get('top'), 'invert': s.get('invert'),
                        'top_minus_invert_m': round(s['top'] - s['invert'], 2) if 'top' in s and 'invert' in s else None}
                       for s in own],
        'outfalls': outfalls,
    }


def workbook_rate(cells, row):
    """The workbook's rate for a row, or None where it carries about $0 (the $0.000000001 placeholders)."""
    rate = cells[f'F{row}']['value']
    return rate if rate >= 0.01 else None


def previous(cells, row, rate=None, unit=None, used=True, note=None, source=None):
    rate = workbook_rate(cells, row) if rate is None else rate
    if rate is None:
        return None
    entry = {'rate': rate, 'unit': unit or cells[f'E{row}']['value'].strip(),
             'source': source or f"{WORKBOOK_NAME}, row {row} (cell F{row})", 'source_date': WORKBOOK_DATE,
             'phase': 'Phase 1 (27 homes)', 'used_in_published_estimate': used}
    if note:
        entry['note'] = note
    return entry


def quantity_source(row, estimate):
    measured, earth = estimate['measured'], estimate['earthwork']
    sewer, water = estimate['sewer_network'], estimate['water_network']
    basis = row['basis']
    rounded = ', rounded up' if unit_key(row['unit']) in ('ea', 'house') else ''
    if basis in ('per home', 'per home, no volume basis'):
        return f'One per Phase 2 home ({HOMES})' + (', with no fill volume behind it' if 'no volume' in basis else '')
    if basis == 'one per contract':
        return 'Once for the Phase 2 contract, as in Phase 1'
    if basis == 'lot frontage':
        return (f"Workbook {row['phase1_quantity']:,.0f} ft × measured lot frontage ratio "
                f"({measured['2']['frontage_m']:,.1f} m / {measured['1']['frontage_m']:,.1f} m)")
    if basis.startswith('street length'):
        return (f"Workbook {row['phase1_quantity']:g} × street length ratio "
                f"({measured['2']['street_m']:,.1f} m / {measured['1']['street_m']:,.1f} m){rounded}")
    if basis == 'homes ratio':
        return f"Workbook {row['phase1_quantity']:g} per 27 homes × {HOMES}, rounded up"
    if basis == 'water main':
        return f"Sheet {water['page']} ({water['sheet']}) 4-inch main serving lots 1–151: {water['main_m']:,.1f} m"
    if basis == 'water hydrants':
        return f"Sheet {water['page']} ({water['sheet']}) west-side hydrant assemblies: {water['hydrants']}"
    if basis == 'water main ratio':
        return f"Workbook {row['phase1_quantity']:g} per its 262 m of main × {water['main_m']:,.1f} m{rounded}"
    if basis == 'sewer network':
        if row['row'] == 32:
            return f"Sheet 17 manholes on Phase 2's runs: {sewer['2']['manholes']}"
        if unit_key(row['unit']) == 'ml':
            return f"Sheet 17 runs serving Phase 2: {sewer['2']['pipe_m']:,.1f} m"
        return f"Workbook {row['phase1_quantity']:g} per its 262 m of pipe × {sewer['2']['pipe_m']:,.1f} m{rounded}"
    if basis == 'earthwork volume':
        return (f"Cut plus fill on the {HOMES} Phase 2 lots to the sheet 4 grades (step 2): "
                f"{earth['2']['cut']:,.1f} + {earth['2']['fill']:,.1f} m³")
    return None


def line(id_, section, item, description, unit, quantity, quantity_source_, inclusions, previous_rate=None,
         baseline=None, scope='Phase 2', added=True, counts='both', note=None, not_estimated=False):
    return {
        'id': id_, 'section': section, 'item': item, 'description': description, 'scope': scope,
        'unit': unit, 'unit_meaning': UNITS.get(unit_key(unit), unit), 'takeoff_quantity': quantity,
        'quantity': quantity, 'quantity_source': quantity_source_, 'inclusions': inclusions,
        'previous_rate': previous_rate, 'baseline': baseline, 'added': added, 'counts': counts,
        'not_estimated': not_estimated, 'note': note,
    }


def published_lines(estimate, cells, storm):
    """The estimate's lines at its own quantities and rates, with lot cut and fill as its two published prices."""
    rows = {r['row']: r for r in estimate['rows']}
    moved_phase1 = estimate['earthwork']['1']['moved']
    lines = []
    for section, first, last in SECTIONS:
        for n in range(first, last + 1):
            if n not in rows:
                continue
            row = rows[n]
            item, unit = row['item'], row['unit']
            if n == 10:
                per_home = row['rate']
                per_m3 = per_home * row['phase1_quantity'] / moved_phase1
                low, high = row['phase2_cost_range']['per_home'], row['phase2_cost_range']['by_volume']
                lines.append(line('W10-home', section, item, DESCRIPTION[n] + ', priced per home (low end of the range)',
                                  unit, HOMES, f'One per Phase 2 home ({HOMES})', INCLUSIONS[n],
                                  previous(cells, n), {'quantity': HOMES, 'rate': per_home, 'amount': low}, added=False,
                                  counts='low'))
                lines.append(line('W10-m3', section, item, DESCRIPTION[n] + ', priced by the earth moved (high end of the range)',
                                  'm3', row['phase2_quantity'], quantity_source(row, estimate), INCLUSIONS[n],
                                  previous(cells, n, rate=per_m3, unit='m3',
                                           source=f'{WORKBOOK_NAME}, row 10 (cells D10 and F10), per m³ of Phase 1 '
                                                  'lot earthwork',
                                           note=f"Row 10's $4,200 × 27 homes spread over the {moved_phase1:,.1f} m³ "
                                                "Phase 1's lots move (step 2)"),
                                  {'quantity': row['phase2_quantity'], 'rate': per_m3, 'amount': high}, added=False,
                                  counts='high'))
                lines += earthwork_alternates(estimate, section)
                continue
            if n == 23:
                continue  # the tap at PR-132 serves both phases; it is listed once with the shared approach
            if n == 41:
                lines += storm_pipe_lines(storm, section, item, cells)
                continue
            if n == 40:
                lines.append(line('W40', section, item, DESCRIPTION[n], unit, storm['inlets'],
                                  f"Sheet 12 inlets draining to Phase 2's two outfalls: {storm['inlets']}", BLANK,
                                  previous(cells, n, used=False, note='One 4.5 (H) inlet in Phase 1. The published '
                                           'estimate did not use it for Phase 2.'),
                                  note='Top minus printed invert ranges from {:.2f} to {:.2f} m across these inlets.'.format(
                                      *minmax(s['top_minus_invert_m'] for s in storm['structures'] if s['kind'] == 'inlet'))))
                for id_, kind, desc in (('ST-1', 'junction box', 'Junction box (Registro "A")'),
                                        ('ST-2', 'headwall', 'Outfall headwalls')):
                    count = storm['junction_boxes'] if kind == 'junction box' else storm['headwalls']
                    lines.append(line(id_, section, desc, desc + ' on sheet 12', 'ea', count,
                                      f'Sheet 12 {kind}{"s" if count != 1 else ""} on the Phase 2 lines: {count}', BLANK,
                                      note=('Inverts rise 0.90 m toward the outfall; the engineer should confirm.'
                                            if kind == 'junction box' else
                                            'One below Poceto 13 at PR-132 and one below Poceto 19 east of the entrance '
                                            'road. See docs/bid-plan.svg.')))
                continue
            if n == 42:
                lines.append(line('W42', section, item, DESCRIPTION[n], unit.strip(), storm['pipe_m'],
                                  f"Sheet 12 Phase 2 pipe length: {storm['pipe_m']:,.2f} m", BLANK, previous(cells, n),
                                  note='Count once. If a pipe price includes trenching and backfill, record it with '
                                       '"includes": ["W42"].'))
                continue
            if n == 13:
                lines.append(line('W13', section, item, DESCRIPTION[n], unit, None,
                                  'None drawn for Phase 2. The engineer decides whether its outfalls need detention.',
                                  BLANK, previous(cells, n, used=False, note="Phase 1's retention pond, a lump sum."),
                                  not_estimated=True, note=row['reason']))
                continue
            priced = row['phase2_cost'] is not None
            lines.append(line(
                f'W{n:02d}', section, item, DESCRIPTION[n], unit, row['phase2_quantity'] if priced else row['phase1_quantity'],
                quantity_source(row, estimate) if priced else f"As in the workbook ({row['phase1_quantity']:g})",
                INCLUSIONS.get(n, NOT_STATED), previous(cells, n),
                {'quantity': row['phase2_quantity'], 'rate': row['rate'], 'amount': row['phase2_cost']} if priced else None,
                added=not priced, note=None if priced else 'The workbook prices this at about $0. Confirm whether it is '
                                                         'included elsewhere or needs a price.'))
    return lines


def minmax(values):
    values = list(values)
    return min(values), max(values)


def earthwork_alternates(estimate, section):
    """Itemized cut and fill (an alternative to row 10), and hauling and disposal, which no price on hand covers."""
    earth = estimate['earthwork']
    surplus, phase1_need = earth['phase2_surplus_cut_m3'], earth['1']['fill_minus_cut']
    open_note = (f"Quantity open. Phase 2's lots have {surplus:,.1f} m³ more cut than fill, in place, from the lots "
                 f'only. That is not a haul quantity: it leaves out streets and common areas, swell and compaction, and '
                 f"any reuse. Phase 1's lots need about {phase1_need:,.1f} m³ more fill than cut, if timing and material suit.")
    return [
        line('EW-1', section, 'Excavate lot cut', 'Excavate the Phase 2 lots to the sheet 4 grades (bank volume)', 'm3',
             earth['2']['cut'], f"Step 2 lot earthwork: cut on the {HOMES} Phase 2 lots", BLANK, added=False,
             counts='alternate', note='Itemized alternative to W10. Counted only when EW-1 and EW-2 are both priced, '
                                      'and then in place of W10.'),
        line('EW-2', section, 'Place and compact lot fill', 'Place and compact fill on the Phase 2 lots to the sheet 4 grades',
             'm3', earth['2']['fill'], f"Step 2 lot earthwork: fill on the {HOMES} Phase 2 lots", BLANK, added=False,
             counts='alternate', note='Itemized alternative to W10, with EW-1.'),
        line('EW-3', section, 'Haul surplus cut for reuse on site', 'Load and haul suitable cut to fill elsewhere on the site',
             'm3', None, 'Contractor to state, with the haul distance and whether the volume is bank or loose', BLANK,
             note=open_note),
        line('EW-4', section, 'Haul surplus cut off site', 'Load and haul surplus cut off the site', 'm3', None,
             'Contractor to state, with the haul distance and whether the volume is bank or loose', BLANK, note=open_note),
        line('EW-5', section, 'Dispose of surplus cut', 'Disposal or tipping charge for surplus cut taken off site', 'm3',
             None, 'Contractor to state', BLANK, note='Quantity open, as for EW-4.'),
    ]


def storm_pipe_lines(storm, section, item, cells):
    lines = []
    for size, entry in storm['pipe_by_diameter_in'].items():
        unread = size == 'unread'
        lines.append(line(
            'W41-unread' if unread else f'W41-{size}in', section, item,
            ('Storm pipe, diameter unread on sheet 12' if unread else f'{size}-inch storm pipe, ADS N-12 or equal'), 'ml',
            entry['drawn_m'],
            f"Sheet 12 drawn length, {entry['runs']} run{'s' if entry['runs'] != 1 else ''}"
            + (f"; where a length is printed, {entry['printed_m']:,.2f} m printed against "
               f"{entry['drawn_where_printed_m']:,.2f} m drawn" if entry['printed_m'] else ''),
            INCLUSIONS[41], previous(cells, 41),
            note=('Diameter unread: ' + '; '.join(storm['unread_diameter_runs']) + '. The engineer should confirm.')
            if unread else None))
    return lines


def shared_lines(estimate, cells, water):
    """The 112.7 m approach from the PR-132 connection to the west/east tee, listed once for both phases."""
    feed = water['shared_feed_m']
    per_m = cells['D28']['value'] / cells['D24']['value']
    source = f"Sheet 18 ({water['sheet']}): main from the west/east tee to the PR-132 connection, {feed:,.2f} m"
    shared = dict(scope=SHARED_SCOPE, counts='shared')
    return [
        line('W23', SHARED_SECTION, cells['A23']['value'].strip(), DESCRIPTION[23], 'ea', 1,
             'One connection, at PR-132', BLANK, previous(cells, 23),
             note="The tapping scope is open. Phase 1's workbook also lists a 4-inch tap at about $0, so make sure the "
                  'tap is priced once.', **shared),
        line('WS-1', SHARED_SECTION, '4" shared approach main', '4-inch main on the shared approach', 'ml', feed, source,
             BLANK, previous(cells, 24, used=False), **shared),
        line('WS-2', SHARED_SECTION, 'Cinta Detectable', 'Detectable tape over the shared approach', 'ml', feed, source,
             BLANK, previous(cells, 29, used=False), **shared),
        line('WS-3', SHARED_SECTION, 'Excavations', 'Trench excavation for the shared approach', 'm3',
             round(feed * per_m, 2), f"Workbook {cells['D28']['value']:g} m³ per its {cells['D24']['value']:g} m of main "
                                     f'× {feed:,.2f} m (benchmark)', BLANK, previous(cells, 28, used=False), **shared),
    ]


def designations(doc, lines):
    """Check Anita's prices and quantity revisions against the sheet; every price needs its source."""
    ids = {l['id']: l for l in lines}
    family = ('Site work lines are ' + ', '.join(sorted({re.sub(r'\d.*', '', i) + '…' for i in ids}))
              + '. House construction belongs in the per-home model (scripts/home_economics.py), not the site bid sheet.')
    prices, revisions = {}, {}
    for kind, entries, store, fields in (('price', doc.get('prices', []), prices,
                                          ('line', 'rate', 'unit', 'source', 'source_date', 'phase', 'inclusions')),
                                         ('quantity revision', doc.get('quantity_revisions', []), revisions,
                                          ('line', 'quantity', 'unit', 'source', 'source_date'))):
        for entry in entries:
            missing = [f for f in fields if entry.get(f) in (None, '')]
            if missing:
                raise ValueError(f"A {kind} for {entry.get('line', '?')} has no {', '.join(missing)}. Use \"unknown\" for an "
                                 'unknown source date, never an invented value.')
            if entry['line'] not in ids:
                raise ValueError(f"{entry['line']} is not a line on the bid sheet. {family}")
            if entry['line'] in store:
                raise ValueError(f"{entry['line']} has two {kind}s. Record one.")
            if unit_key(entry['unit']) != unit_key(ids[entry['line']]['unit']):
                raise ValueError(f"The {kind} for {entry['line']} is per {entry['unit']}, but the line is measured in "
                                 f"{ids[entry['line']]['unit']}. Convert it, and say how in the source.")
            date = entry['source_date']
            if date != 'unknown' and not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
                raise ValueError(f"The {kind} for {entry['line']} has source date {date!r}. Use YYYY-MM-DD or \"unknown\".")
            value = entry['rate'] if kind == 'price' else entry['quantity']
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0 or (kind == 'price' and value == 0):
                raise ValueError(f"The {kind} for {entry['line']} must be a positive number. Record work priced inside "
                                 'another line with that line\'s "includes".')
            store[entry['line']] = entry
    bundled = {}
    for line_id, price in prices.items():
        for other in price.get('includes', []):
            if other not in ids:
                raise ValueError(f'{line_id} includes {other}, which is not on the bid sheet.')
            if other in prices or other in bundled:
                raise ValueError(f'{other} would be counted twice: it has its own price or is included in another line.')
            bundled[other] = line_id
    if {CUT_AND_FILL['low'], CUT_AND_FILL['high']} <= set(prices):
        raise ValueError('Lot cut and fill is priced both per home (W10-home) and by volume (W10-m3). Keep one.')
    return prices, revisions, bundled


def apply(lines, prices, revisions, bundled):
    """Selected rate, status and amount for each line, counting bundled and alternative work once."""
    itemized = all(i in prices for i in CUT_AND_FILL['itemized'])
    chosen = next((i for i in (CUT_AND_FILL['low'], CUT_AND_FILL['high']) if i in prices), None)
    for l in lines:
        revision = revisions.get(l['id'])
        if revision:
            l['quantity'] = revision['quantity']
            l['quantity_revision'] = {k: revision.get(k) for k in ('quantity', 'source', 'source_date', 'note')}
        price = prices.get(l['id'])
        if price:
            l['selected_rate'] = {'rate': price['rate'], 'unit': price['unit'], 'source': price['source'],
                                  'source_date': price['source_date'], 'phase': price['phase'], 'status': 'designated'}
            l['inclusions'] = price['inclusions']
            if price.get('includes'):
                l['selected_rate']['includes'] = list(price['includes'])
            if price.get('note'):
                l['selected_rate']['note'] = price['note']
        elif l['baseline']:
            l['selected_rate'] = {**{k: l['previous_rate'][k] for k in ('rate', 'unit', 'source', 'source_date', 'phase')},
                                  'rate': l['baseline']['rate'], 'status': 'published estimate'}
        else:
            l['selected_rate'] = None
        if l['id'] in (CUT_AND_FILL['low'], CUT_AND_FILL['high']):
            if itemized:
                l['counts'] = 'none'
                l['superseded_by'] = ' and '.join(CUT_AND_FILL['itemized'])
            elif chosen:
                l['counts'] = 'both' if l['id'] == chosen else 'none'
                if l['id'] != chosen:
                    l['superseded_by'] = chosen
        if l['id'] in CUT_AND_FILL['itemized'] and itemized:
            l['counts'] = 'both'
        if l['id'] in bundled:
            l['counts'] = 'none'
            l['included_in'] = bundled[l['id']]
        rate = l['selected_rate']['rate'] if l['selected_rate'] else None
        if 'included_in' in l:
            l['status'], l['amount'] = 'included in ' + l['included_in'], None
            continue
        if rate is None or l['quantity'] is None:
            l['amount'] = None
        elif l['baseline'] and rate == l['baseline']['rate'] and l['quantity'] == l['baseline']['quantity']:
            l['amount'] = l['baseline']['amount']  # the published amount, to the cent
        else:
            l['amount'] = money(l['quantity'] * rate)
        if 'superseded_by' in l:
            l['status'] = 'superseded by ' + l['superseded_by']
        elif l['counts'] == 'alternate':
            l['status'] = 'alternative, not counted'
        elif l['not_estimated']:
            l['status'] = 'not estimated'
        elif rate is None:
            l['status'] = 'unpriced'
        elif l['quantity'] is None:
            l['status'] = 'priced, quantity open'
        else:
            l['status'] = l['selected_rate']['status']
        if l['amount'] is None and l['previous_rate'] and l['quantity'] is not None and l['counts'] in ('both', 'shared'):
            l['previous_rate_amount'] = money(l['quantity'] * l['previous_rate']['rate'])


def counts_on(l, side):
    return l['counts'] == 'both' or l['counts'] == side


def in_baseline(l, side):
    if not l['baseline']:
        return False
    return l['id'] != (CUT_AND_FILL['high'] if side == 'low' else CUT_AND_FILL['low'])


def changes(lines, side):
    """Split each line's change from the published estimate into a price part and a quantity part."""
    price = quantity = 0.0
    detail = []
    for l in lines:
        before = l['baseline']['amount'] if in_baseline(l, side) else 0.0
        after = l['amount'] if counts_on(l, side) and l['amount'] is not None else 0.0
        if after == before:
            continue
        q_part = 0.0
        if l['added']:
            q_part = after - before  # work the published estimate did not price
        elif 'quantity_revision' in l and l['baseline'] and counts_on(l, side) and l['amount'] is not None:
            rate = l['selected_rate']['rate']
            q_part = money(l['quantity'] * rate) - money(l['baseline']['quantity'] * rate)
        p_part = after - before - q_part
        price, quantity = price + p_part, quantity + q_part
        detail.append({'line': l['id'], 'published': money(before), 'bid_sheet': money(after),
                       'price_change': money(p_part), 'quantity_change': money(q_part)})
    return money(price), money(quantity), detail


def summarize(lines, estimate):
    sides = {}
    for side in ('low', 'high'):
        published = money(sum(l['baseline']['amount'] for l in lines if in_baseline(l, side)))
        bid = money(sum(l['amount'] for l in lines if counts_on(l, side) and l['amount'] is not None))
        price, quantity, detail = changes(lines, side)
        if abs(published + price + quantity - bid) > 0.011:
            raise SystemExit(f'The {side} bridge does not close: {published} + {price} + {quantity} != {bid}')
        sides[side] = {'published': published, 'price_changes': price, 'quantity_changes': quantity, 'bid_sheet': bid,
                       'published_dollars': whole_dollars(published), 'bid_sheet_dollars': whole_dollars(bid),
                       'lines_changed': detail}
    expected = estimate['phase2_range']
    reproduced = {'low': sides['low']['published'] == money(expected['low']),
                  'high': sides['high']['published'] == money(expected['high'])}
    if not all(reproduced.values()):
        raise SystemExit(f"The published lines do not add up to the estimate's range {expected['low']}–{expected['high']}.")
    budget = estimate['comparison']['workbook_site_budget']
    sections = []
    for name in [s[0] for s in SECTIONS] + [SHARED_SECTION]:
        own = [l for l in lines if l['section'] == name]
        entry = {'section': name}
        for side in ('low', 'high'):
            price, quantity, _ = changes(own, side)
            entry[side] = {
                'published': money(sum(l['baseline']['amount'] for l in own if in_baseline(l, side))),
                'bid_sheet': money(sum(l['amount'] for l in own if counts_on(l, side) and l['amount'] is not None)),
                'price_changes': price, 'quantity_changes': quantity}
        if name == SHARED_SECTION:
            entry['shared'] = money(sum(l['amount'] for l in own if l['counts'] == 'shared' and l['amount'] is not None))
        entry['unpriced'] = [l['id'] for l in own if l['counts'] in ('both', 'shared') and l['amount'] is None]
        sections.append(entry)
    return {
        'published_reproduced': reproduced,
        'low': sides['low'], 'high': sides['high'],
        'per_home': {'low': money(sides['low']['bid_sheet'] / HOMES), 'high': money(sides['high']['bid_sheet'] / HOMES)},
        'workbook_site_budget': budget,
        'budget_minus_bid_sheet': {s: money(budget - sides[s]['bid_sheet']) for s in ('low', 'high')},
        'shared_outside_phase_totals': money(sum(l['amount'] for l in lines if l['counts'] == 'shared'
                                                 and l['amount'] is not None)),
        'sections': sections,
    }


def unpriced(lines, scope):
    rows = []
    for l in lines:
        if l['amount'] is not None or l['counts'] not in (('both',) if scope == 'phase 2' else ('shared',)):
            continue
        entry = {'line': l['id'], 'item': l['description'], 'quantity': l['quantity'], 'unit': l['unit'],
                 'status': l['status']}
        if 'previous_rate_amount' in l:
            entry['at_previous_rate_for_scale_only'] = l['previous_rate_amount']
        rows.append(entry)
    return rows


def build(root=ROOT, prices_doc=None):
    estimate = load(root, ESTIMATE)
    cells = load(root, WORKBOOK)['cells']
    water = estimate['water_network']
    storm = storm_takeoff(root)
    lines = published_lines(estimate, cells, storm) + shared_lines(estimate, cells, water)
    for l in lines:
        if l['baseline']:
            residual = abs(money(l['baseline']['quantity'] * l['baseline']['rate']) - l['baseline']['amount'])
            if residual > 0.005 * l['baseline']['rate'] + 0.01:  # quantities are published to 0.01
                raise SystemExit(f"{l['id']}: quantity × rate does not give the published amount")
    from_file = prices_doc is None
    prices_doc = load(root, PRICES) if from_file else prices_doc
    prices, revisions, bundled = designations(prices_doc, lines)
    apply(lines, prices, revisions, bundled)
    totals = summarize(lines, estimate)
    earth = estimate['earthwork']
    return {
        'note': 'Generated by scripts/bid_sheet.py. Private: pricing for Phase 2 site work. Not for the public build. '
                "The owner's own team is the contractor; lines still unpriced wait on its prices.",
        'privacy': 'private bid sheet',
        'sources': {
            'published_estimate': {'file': ESTIMATE, 'sha256': sha256(root, ESTIMATE)},
            'site_workbook': {'file': load(root, WORKBOOK)['file'], 'record': WORKBOOK, 'sha256': sha256(root, WORKBOOK),
                              'date': WORKBOOK_DATE},
            'storm': {'file': STORM, 'sha256': storm['sha256'], 'sheet': storm['sheet']},
            'water': {'file': WATER, 'sha256': water['sha256'], 'sheet': water['sheet'], 'page': water['page']},
            'designated_prices': {'file': PRICES, 'sha256': sha256(root, PRICES)} if from_file else {'file': 'supplied by the caller'},
        },
        'pricing_handoff': {**prices_doc.get('handoff', {}), 'prices_designated': len(prices),
                            'quantities_revised': len(revisions)},
        'totals': totals,
        'unpriced_phase2': unpriced(lines, 'phase 2'),
        'unpriced_shared': unpriced(lines, 'shared'),
        'earthwork': {
            'phase2_cut_m3': earth['2']['cut'], 'phase2_fill_m3': earth['2']['fill'],
            'phase2_net_cut_m3': earth['phase2_surplus_cut_m3'], 'phase1_net_fill_m3': earth['1']['fill_minus_cut'],
            'covers': earth['covers'],
            'haul_quantity': 'Open. Net cut on the lots is not a haul quantity: streets and common areas, swell and '
                             'compaction factors, material suitability and the timing of any reuse decide it.',
        },
        'storm': {k: v for k, v in storm.items() if k not in ('file', 'sha256')},
        'engineer_questions': ENGINEER_QUESTIONS,
        'lines': [{k: v for k, v in l.items() if k not in ('added', 'not_estimated')} | {'added_to_estimate': l['added']}
                  for l in lines],
    }


def number(value, places=2):
    if value is None:
        return ''
    text = f'{value:,.{places}f}'.replace(',', '')
    return text.rstrip('0').rstrip('.') if '.' in text else text


def amount_text(value):
    return '' if value is None else f'{value:.2f}'


SHEET_COLUMNS = ['Line', 'Section', 'Item (workbook wording)', 'Description', 'Scope', 'Unit', 'Unit meaning',
                 'Quantity', 'Quantity source', 'Previous rate', 'Previous rate source', 'Selected rate',
                 'Selected rate source', 'Source date', 'Rate quoted for phase', 'Inclusions', 'Status', 'Counted in',
                 'Amount at selected rate', 'Published estimate amount', 'Note',
                 'Contractor unit rate', 'Contractor amount', 'Contractor: included in line',
                 'Contractor: omissions or exclusions', 'Contractor notes']
FORM_COLUMNS = ['Line', 'Section', 'Work', 'Scope', 'Unit', 'Unit meaning', 'Quantity', 'Quantity source', 'Note',
                'Your unit rate', 'Your amount', 'Included in line (if bundled)', 'What your rate includes',
                'Omissions or exclusions', 'Your notes']
COUNTED = {'both': 'Phase 2 total', 'low': 'Phase 2 total, low end', 'high': 'Phase 2 total, high end',
           'shared': 'Shared amount, outside both phase totals', 'alternate': 'Not counted (alternative)',
           'none': 'Not counted'}


def csv_text(columns, rows):
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(columns)
    writer.writerows(rows)
    return out.getvalue()


def sheet_csv(record):
    rows = []
    for l in record['lines']:
        prev, sel = l['previous_rate'] or {}, l['selected_rate'] or {}
        rows.append([
            l['id'], l['section'], l['item'], l['description'], l['scope'], l['unit'], l['unit_meaning'],
            number(l['quantity']) if l['quantity'] is not None else 'open', l['quantity_source'],
            number(prev.get('rate'), 4), prev.get('source', ''), number(sel.get('rate'), 4) if sel else 'unpriced',
            sel.get('source', ''), sel.get('source_date', ''), sel.get('phase', ''), l['inclusions'], l['status'],
            COUNTED[l['counts']], amount_text(l['amount']),
            amount_text(l['baseline']['amount']) if l['baseline'] else '',
            ' '.join(filter(None, [l['note'], sel.get('note') and 'Selected rate: ' + sel['note']])), '', '', '', '', ''])
    return csv_text(SHEET_COLUMNS, rows)


def form_csv(record):
    rows = []
    for l in record['lines']:
        if l['id'] == CUT_AND_FILL['low']:
            continue  # contractors price cut and fill by volume (W10-m3) or itemized (EW-1 and EW-2)
        note, work = l['note'] or '', l['description']
        if l['id'] == CUT_AND_FILL['high']:
            note = 'Price this line, or EW-1 and EW-2 instead, not both.'
            work = 'Lot cut and fill to the sheet 4 grades, per m³ of cut plus fill'
        rows.append([l['id'], l['section'], work, l['scope'], l['unit'], l['unit_meaning'],
                     number(l['quantity']) if l['quantity'] is not None else 'open', l['quantity_source'], note,
                     '', '', '', '', '', ''])
    return csv_text(FORM_COLUMNS, rows)


def bid_plan(root, record):
    """A north-up SVG of Phase 2's storm drainage over the registered lots, with its two outfalls."""
    from pyproj import Transformer
    to_metres = Transformer.from_crs('EPSG:4326', 'EPSG:32161', always_xy=True)
    plan = load(root, PLAN)
    net = load(root, STORM)
    structures = {s['id']: s for s in net['structures']}
    storm = record['storm']
    project = lambda pts: [to_metres.transform(lon, lat) for lat, lon in pts]
    lots = [(lot['phase'], project(lot['poly'])) for lot in plan['lots']]
    streets = [project(f['coordinates']) for f in plan['features'] if f['kind'] == 'street']
    basin = project(next(f for f in plan['features'] if f['name'] == 'Retention basin')['coordinates'])
    points = [p for _, ring in lots for p in ring] + basin + [(s['easting'], s['northing']) for s in structures.values()]
    pad = 30.0
    min_e, max_e = min(p[0] for p in points) - pad, max(p[0] for p in points) + pad
    min_n, max_n = min(p[1] for p in points) - pad - 60, max(p[1] for p in points) + pad  # room for the outfall notes
    scale = 1.4  # px per metre
    left, top = 20.0, 96.0
    width = max((max_e - min_e) * scale + 2 * left, 980)
    map_h = (max_n - min_n) * scale
    questions = [textwrap.wrap(f'{k + 1}. {q}', 150) for k, q in enumerate(ENGINEER_QUESTIONS[:3])]
    height = top + map_h + 140 + 15 * sum(len(q) for q in questions)
    xy = lambda e, n: (left + (e - min_e) * scale, top + (max_n - n) * scale)
    fmt = lambda v: f'{v:.1f}'
    path = lambda ring, close: 'M' + ' L'.join(f'{fmt(x)} {fmt(y)}' for x, y in (xy(*p) for p in ring)) + (' Z' if close else '')
    width_px = {'18': 1.6, '24': 2.2, '30': 2.8, '36': 3.4}
    phase2 = set(storm['outfall_ids'])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(width)}" height="{fmt(height)}" '
           f'viewBox="0 0 {fmt(width)} {fmt(height)}" font-family="Arial, Helvetica, sans-serif">',
           '<title>Phase 2 storm drainage bid plan (private)</title>',
           f'<rect width="{fmt(width)}" height="{fmt(height)}" fill="#ffffff"/>',
           '<text x="20" y="30" font-size="20" font-weight="bold" fill="#1d2733">Phase 2 storm drainage: bid plan</text>',
           f'<text x="20" y="52" font-size="12" fill="#3b4652">{escape(storm["sheet"])}, read by scripts/read_storm_sheet.py, '
           'over the registered sheet 3 lots. EPSG:32161, north up.</text>',
           '<text x="20" y="70" font-size="12" fill="#3b4652">Drawn lengths at document accuracy, not field verified. '
           'Private bid document; quantities are in scripts/data/bid-sheet.csv.</text>',
           f'<rect x="{fmt(left)}" y="{fmt(top)}" width="{fmt(width - 2 * left)}" height="{fmt(map_h)}" fill="#fbfaf7" '
           'stroke="#d5d0c4"/>',
           f'<path d="{path(basin, True)}" fill="#cfe8e6" stroke="#4a9a94" stroke-width="1"/>']
    bx, by = xy(sum(p[0] for p in basin) / len(basin), sum(p[1] for p in basin) / len(basin))
    out.append(f'<text x="{fmt(bx)}" y="{fmt(by)}" font-size="10" fill="#2a6f6a" text-anchor="middle">Retention basin</text>')
    for ring in streets:
        out.append(f'<path d="{path(ring, False)}" fill="none" stroke="#d9d3c5" stroke-width="5" stroke-linecap="round"/>')
    for phase, ring in lots:
        fill, stroke = ('#f1ede3', '#9c9584') if phase == 2 else ('#e4e8ec', '#a9b1ba')
        out.append(f'<path d="{path(ring, True)}" fill="{fill}" stroke="{stroke}" stroke-width="0.6"/>')
    for r in net['runs']:
        a, b = xy(structures[r['from']]['easting'], structures[r['from']]['northing']), \
            xy(structures[r['to']]['easting'], structures[r['to']]['northing'])
        own = structures[r['downstream']]['outfall'] in phase2
        size = r.get('diameter_in')
        if not own:
            style = 'stroke="#9aa5b1" stroke-width="1.4"'
        elif size is None:
            style = 'stroke="#c77700" stroke-width="2.4" stroke-dasharray="3 2"'
        else:
            style = f'stroke="#1f5fa8" stroke-width="{width_px[str(size)]}"'
        out.append(f'<line x1="{fmt(a[0])}" y1="{fmt(a[1])}" x2="{fmt(b[0])}" y2="{fmt(b[1])}" {style} stroke-linecap="round"/>')
    for s in net['structures']:
        x, y = xy(s['easting'], s['northing'])
        own = s['outfall'] in phase2
        colour = '#1f5fa8' if own else '#8a96a3'
        if s['kind'] == 'inlet':
            out.append(f'<rect x="{fmt(x - 2.5)}" y="{fmt(y - 2.5)}" width="5" height="5" fill="#ffffff" stroke="{colour}" '
                       'stroke-width="1.2"/>')
            if own:
                out.append(f'<text x="{fmt(x + 4)}" y="{fmt(y - 3)}" font-size="8" fill="#1f3f66">{escape(s["name"])}</text>')
        elif s['kind'] == 'junction box':
            out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.5" fill="{colour}"/>')
            out.append(f'<text x="{fmt(x + 5)}" y="{fmt(y + 10)}" font-size="8" fill="#1f3f66">Registro "A"</text>')
        else:
            colour = '#1f5fa8' if own else '#2a8a84'
            out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="7" fill="{colour}" stroke="#ffffff" stroke-width="2"/>')
    callouts = {23: (14, 34, 'start'), 24: (14, 34, 'start'), 22: (-14, -26, 'end')}
    for o in storm['outfalls']:
        x, y = xy(o['easting'], o['northing'])
        dx, dy, anchor = callouts[o['id']]
        tx, ty = x + dx, y + dy
        out.append(f'<line x1="{fmt(x)}" y1="{fmt(y)}" x2="{fmt(tx)}" y2="{fmt(ty - 11)}" stroke="#1f5fa8" stroke-width="0.8"/>')
        lines_ = [(f"{o['name']}, below {o['below']}", 'bold'),
                  (f"{o['inlets']} inlets{', 1 junction box' if o['junction_boxes'] else ''}, {o['pipe_m']:.0f} m of pipe", ''),
                  (f"{o['lots_nearest']} lots nearest; {o['catchment_acres_sheet11_by_eye']:.2f} acres on sheet 11", ''),
                  ('Detention? Engineer to confirm', 'bold')]
        for k, (text, weight) in enumerate(lines_):
            colour = '#a14d00' if k == 3 else '#1d2733'
            out.append(f'<text x="{fmt(tx)}" y="{fmt(ty + 12 * k)}" font-size="10" text-anchor="{anchor}" fill="{colour}"'
                       + (' font-weight="bold"' if weight else '') + f'>{escape(text)}</text>')
    p1 = next(s for s in net['structures'] if s['kind'] == 'headwall' and s['outfall'] not in phase2)
    x, y = xy(p1['easting'], p1['northing'])
    dx, dy, anchor = callouts[p1['outfall']]
    out.append(f'<text x="{fmt(x + dx)}" y="{fmt(y + dy)}" font-size="10" text-anchor="{anchor}" fill="#2a6f6a">'
               'Phase 1 line to the retention basin (not in this bid)</text>')
    # north arrow and a 100 m scale bar
    nx, ny = width - left - 30, top + 18
    out.append(f'<path d="M{fmt(nx)} {fmt(ny - 12)} L{fmt(nx + 7)} {fmt(ny + 8)} L{fmt(nx)} {fmt(ny + 3)} '
               f'L{fmt(nx - 7)} {fmt(ny + 8)} Z" fill="#1d2733"/>')
    out.append(f'<text x="{fmt(nx)}" y="{fmt(ny + 22)}" font-size="11" text-anchor="middle" fill="#1d2733">N</text>')
    sx, sy = left + 14, top + 26
    out.append(f'<rect x="{fmt(sx)}" y="{fmt(sy)}" width="{fmt(100 * scale)}" height="4" fill="#1d2733"/>')
    out.append(f'<text x="{fmt(sx)}" y="{fmt(sy - 4)}" font-size="10" fill="#1d2733">0</text>')
    out.append(f'<text x="{fmt(sx + 100 * scale)}" y="{fmt(sy - 4)}" font-size="10" text-anchor="end" fill="#1d2733">100 m</text>')
    # legend
    ly = top + map_h + 26
    out.append(f'<text x="20" y="{fmt(ly)}" font-size="13" font-weight="bold" fill="#1d2733">'
               f"Phase 2: {storm['pipe_m']:.0f} m of pipe, {storm['inlets']} inlets, {storm['junction_boxes']} junction box, "
               f"{storm['headwalls']} outfall headwalls</text>")
    row = ly + 20
    for k, (size, entry) in enumerate(storm['pipe_by_diameter_in'].items()):
        x = 20 + 150 * k
        if size == 'unread':
            style, label = 'stroke="#c77700" stroke-width="2.4" stroke-dasharray="3 2"', f"Size unread: {entry['drawn_m']:.1f} m"
        else:
            style, label = f'stroke="#1f5fa8" stroke-width="{width_px[size]}"', f"{size}-inch: {entry['drawn_m']:.1f} m"
        out.append(f'<line x1="{x}" y1="{fmt(row - 4)}" x2="{x + 26}" y2="{fmt(row - 4)}" {style}/>')
        out.append(f'<text x="{x + 32}" y="{fmt(row)}" font-size="11" fill="#1d2733">{escape(label)}</text>')
    row += 22
    items = [('<rect x="{x}" y="{y}" width="7" height="7" fill="#ffffff" stroke="#1f5fa8" stroke-width="1.2"/>', 'Inlet (poceto)'),
             ('<circle cx="{cx}" cy="{cy}" r="3.5" fill="#1f5fa8"/>', 'Junction box'),
             ('<circle cx="{cx}" cy="{cy}" r="6" fill="#1f5fa8" stroke="#ffffff" stroke-width="2"/>', 'Phase 2 outfall headwall'),
             ('<line x1="{x}" y1="{cy}" x2="{x2}" y2="{cy}" stroke="#9aa5b1" stroke-width="1.4"/>', 'Phase 1 storm line')]
    for k, (shape, label) in enumerate(items):
        x = 20 + 190 * k
        out.append(shape.format(x=x, y=fmt(row - 8), cx=x + 4, cy=fmt(row - 4), x2=x + 22))
        out.append(f'<text x="{x + 28}" y="{fmt(row)}" font-size="11" fill="#1d2733">{escape(label)}</text>')
    row += 26
    out.append(f'<text x="20" y="{fmt(row)}" font-size="12" font-weight="bold" fill="#a14d00">For the engineer</text>')
    for question in questions:
        for k, text in enumerate(question):
            row += 15
            out.append(f'<text x="{32 if k else 20}" y="{fmt(row)}" font-size="10.5" fill="#1d2733">{escape(text)}</text>')
    out.append(f'<text x="20" y="{fmt(row + 20)}" font-size="10" fill="#5a6470">More questions and the line items are in '
               'docs/bid-sheet.md.</text>')
    out.append('</svg>')
    return '\n'.join(out) + '\n'


def outputs(root=ROOT):
    record = build(root)
    return {RECORD: json.dumps(record, indent=1, ensure_ascii=False) + '\n', SHEET: sheet_csv(record),
            FORM: form_csv(record), BID_PLAN: bid_plan(root, record)}, record


NUMBER = re.compile(r'-?\d+(?:\.\d+)?')


def plan_differences(saved, rebuilt):
    """The plan agrees when its text matches and every coordinate is within PLAN_TOLERANCE_PX."""
    if NUMBER.sub('#', saved) != NUMBER.sub('#', rebuilt):
        return ['the plan text or structure changed']
    a, b = NUMBER.findall(saved), NUMBER.findall(rebuilt)
    return [f'plan coordinate {x} -> {y}' for x, y in zip(a, b) if abs(float(x) - float(y)) > PLAN_TOLERANCE_PX]


def stale(root=ROOT):
    """Every generated file that no longer matches a rebuild."""
    texts, _ = outputs(root)
    found = []
    for name, text in texts.items():
        path = root / name
        if not path.exists():
            found.append(f'{name} is missing')
            continue
        saved = path.read_text(encoding='utf-8-sig' if name.endswith('.csv') else 'utf-8')
        if name == RECORD:
            found += [f'{name}: {d}' for d in differences(json.loads(saved), json.loads(text), TOLERANCE)[:10]]
        elif name == BID_PLAN:
            found += [f'{name}: {d}' for d in plan_differences(saved, text)[:10]]
        elif saved != text:
            found.append(f'{name} changed')
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true', help='Fail if the saved bid sheet files are out of date')
    args = parser.parse_args()
    try:
        texts, record = outputs()
    except ValueError as error:
        raise SystemExit(f'{PRICES}: {error}')
    if args.check:
        found = stale()
        if found:
            print('\n'.join(found))
            raise SystemExit('The bid sheet is out of date. Review the change and run scripts/bid_sheet.py.')
    else:
        for name, text in texts.items():
            (ROOT / name).write_text(text, encoding='utf-8-sig' if name.endswith('.csv') else 'utf-8', newline='\n')
    totals = record['totals']
    print(f"Published Phase 2 estimate ${totals['low']['published_dollars']:,} to ${totals['high']['published_dollars']:,}; "
          f"bid sheet at selected prices ${totals['low']['bid_sheet_dollars']:,} to ${totals['high']['bid_sheet_dollars']:,} "
          f"with {len(record['unpriced_phase2'])} Phase 2 lines unpriced and {len(record['unpriced_shared'])} shared lines "
          f"unpriced; {record['pricing_handoff']['prices_designated']} prices designated")


if __name__ == '__main__':
    main()
