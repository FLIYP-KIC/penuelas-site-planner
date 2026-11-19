"""Cost, sale and profit per home in each phase, from the adopted monthly loan models.

Each phase's workbook budgets its costs for the whole phase, and scripts/financing_workbooks.py rolls
the adopted model forward month by month (see docs/financing-reconciliation.md). This script takes what
that model actually spends on each line, the equity share plus the loan draws, and the monthly interest,
and divides them equally among the phase's homes. Sale proceeds less those costs reproduce the adopted
workbook profit to the cent.

The workbooks don't price lots individually, so every home in a phase gets the same figures. Phase 1 leads
with construction at the owner's $100,000 TIPS build estimate (the owner's choice, November 19, 2026), with
interest recalculated, and keeps the workbook's $135,000 result as the alternative. The viewer shows the
figures in the lot card. Writes scripts/data/home-economics.json.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import financing_workbooks as finance
from data_tolerance import differences

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'scripts/data/home-economics.json'
REBUILD_TOLERANCE = 0.005
LOTS = {'phase1': (181, 207), 'phase2': (1, 151)}
TIPS_BUILD_PER_HOME = 100000  # the owner's TIPS build estimate for Phase 1, which the Money tab uses
TIPS_SOURCE = "Owner's TIPS build estimate, November 19, 2026. TIPS approval is still being sought."

# Each workbook line, normalised to single spaces: the group it is shown under and a plain name.
LINES = {
    'LAND': ('Land and site', 'Land'),
    'SELLER': ('Land and site', 'Seller'),
    'SITE (INFRASTUCTURE IN PLACE)': ('Land and site', 'Existing site work'),
    'NEW SITE IMPROVEMENTS': ('Land and site', 'New site improvements'),
    'UNITS CONSTRUCTION': ('Construction', 'Home construction'),
    'ARCHITECTURAL / DEV. PERMITS': ('Soft costs', 'Architecture and permits'),
    'ENGINEERING / FIELD STUDIES': ('Soft costs', 'Engineering and field studies'),
    'ADMINISTRATION & SUPERVISION': ('Soft costs', 'Administration and supervision'),
    'MARKETING': ('Soft costs', 'Marketing'),
    'APPRAISAL': ('Soft costs', 'Appraisal'),
    'LUMA & AAA (PRASA)': ('Soft costs', 'Power and water hookups (LUMA, AAA)'),
    'AGENCIES REQUIREMENT': ('Soft costs', 'Agency requirements'),
    'LEGAL': ('Soft costs', 'Legal'),
    'LEGAL AND OTHERS': ('Soft costs', 'Legal and other'),
    'CFSE (WORKERS COMP)': ('Soft costs', "Workers' compensation (CFSE)"),
    'INSURANCE': ('Soft costs', 'Insurance'),
    'MUNICIPAL TAXES & OTHERS': ('Soft costs', 'Municipal taxes and other'),
    'TAXES & OTHERS': ('Soft costs', 'Taxes and other'),
    'RESERVE FOR TAXES': ('Soft costs', 'Tax reserve'),
    'CONSULTANT FEES': ('Soft costs', 'Consultant fees'),
    'CONTINGENCIES': ('Soft costs', 'Contingency'),
    'AERIAL PHOTO': ('Soft costs', 'Aerial photo'),
    'BANK INSPECTIONS': ('Financing', 'Bank inspections'),
    'FINANCING FEE (Line Peak x 1.5%)': ('Financing', 'Financing fee'),
    'BANK COMMISSION (Loan Peak x 1.5%)': ('Financing', 'Bank commission'),
    'INTEREST RESERVE': ('Financing', 'Interest'),
}
GROUPS = ['Land and site', 'Construction', 'Soft costs', 'Financing']


def cents(value):
    return round(value + 0.0, 2)


def whole_dollars(values):
    """Round to whole dollars so the rounded parts add up to the rounded total (largest remainder)."""
    total = round(sum(values))
    floors = [math.floor(v) for v in values]
    order = sorted(range(len(values)), key=lambda i: values[i] - floors[i], reverse=True)
    for i in order[:total - sum(floors)]:
        floors[i] += 1
    return floors


def phase_economics(key, root=ROOT, build_per_home=None):
    """One phase's per-home figures from its adopted model.

    With build_per_home, the construction line is rescaled to that cost per home: its equity share and every
    monthly draw by one factor, so the timing is unchanged, and every month's interest is recalculated."""
    spec = finance.MODELS[key]
    model = finance.read_model(spec, root)
    _, adopted = finance.scenarios(key, spec, model)
    used, rebuilt, _ = finance.run(model, spec, **adopted)
    replace = dict(adopted.get('replace', {}))
    units = used['units']
    closings = sum(used['closings'])
    assert closings == units, f'{key}: {closings} closings for {units} homes'
    construction = finance.find_line(used, 'UNITS CONSTRUCTION')
    factor = 1.0
    if build_per_home is not None:
        factor = build_per_home * units / construction['cost']
        replace[construction['row']] = [d * factor for d in construction['draws']]
        rebuilt = finance.roll_forward(used, spec, replace)

    items = []
    for line in used['lines']:
        label = ' '.join(line['label'].split())
        group, name = LINES[label]
        scale = factor if line['row'] == construction['row'] else 1.0
        if line['row'] == spec['interest_row']:
            spent = sum(rebuilt['interest'])
            entry = {'loan_drawn': cents(spent), 'equity': 0.0, 'budget': cents(line['cost'])}
        else:
            drawn = sum(replace.get(line['row'], line['draws']))
            spent = line['equity'] * scale + drawn
            entry = {'loan_drawn': cents(drawn), 'equity': cents(line['equity'] * scale), 'budget': cents(line['cost'] * scale)}
        items.append({'group': group, 'name': name, 'workbook_row': line['row'], 'workbook_label': label,
                      'phase_total': cents(spent), **entry, 'per_home': spent / units})

    shown = whole_dollars([item['per_home'] for item in items])
    for item, dollars in zip(items, shown):
        item['per_home'], item['shown'] = cents(item['per_home']), dollars

    sale = used['sale_price']
    commission_share = 1 - used['release_price'] / sale
    commission = sale * commission_share
    sales = sum(n * used['release_price'] for n in used['closings'])
    cost = sum(item['phase_total'] for item in items)
    profit = sales - cost
    if build_per_home is None:
        assert abs(profit - finance.profit_of(used, rebuilt)['workbook_profit']) < 0.02, \
            f'{key}: costs do not reconcile with the workbook profit'
    cost_shown = sum(shown)
    return used, {
        'name': finance.MODELS[key]['name'],
        'lots': list(LOTS[key]),
        'homes': units,
        'workbook': {'file': spec['file'], 'sheet': spec['sheet'],
                     'sha256': hashlib.sha256((root / spec['file']).read_bytes()).hexdigest()},
        'decisions': finance.DECISIONS[key],
        'sale_price': cents(sale),
        'commission': {'share': round(commission_share, 6), 'per_home': cents(commission), 'shown': round(commission)},
        'items': items,
        'cost_per_home': cents(cost / units),
        'cost_shown': cost_shown,
        'profit_per_home': cents(profit / units),
        'profit_shown': round(sale) - round(commission) - cost_shown,
        'margin_on_price': round(profit / units / sale, 6),
        'phase_profit': cents(profit),
        'phase_sales_after_commission': cents(sales),
        'phase_cost': cents(cost),
        'loan_peak': finance.peak_of(used, rebuilt),
        'withheld': {'share': used['withheld_share'], 'label': spec['withheld_label'],
                     'per_home': cents(sale * used['withheld_share']) if key == 'phase2' else None},
    }


def summary(phase):
    """The figures the lot card quotes for an alternative basis."""
    construction = next(item for item in phase['items'] if item['name'] == 'Home construction')
    return {key: phase[key] for key in ('cost_per_home', 'cost_shown', 'profit_per_home', 'profit_shown',
                                        'margin_on_price', 'phase_profit', 'loan_peak')} | {
        'construction_per_home': construction['shown']}


def notes(key, phase, used):
    common = [
        f"Every home in {'Phase 1' if key == 'phase1' else 'Phase 2'} carries an equal share of the phase's costs. "
        "The workbooks don't price lots individually, so lot-to-lot differences such as earthwork aren't separated.",
        'The interest line uses the monthly model’s calculated charges.',
        "Both workbooks count the same $350,695 of existing site work. A combined total counts it once.",
    ]
    if key == 'phase1':
        return [
            "The model scales construction equity and loan draws to the TIPS build estimate and recalculates "
            "interest month by month.",
            f"Sells at the approved ${phase['sale_price']:,.0f}. The workbook itself says ${finance.read_model(finance.MODELS[key])['sale_price']:,.0f}.",
            f"The workbook deducts a {phase['commission']['share']:.2%} real estate commission at each closing.",
            '10% of each closing is retainage, held until the loan is repaid and then released. It is included in the profit.',
            "Municipal taxes and other draw $10,505 more than budgeted, as the workbook is typed.",
        ] + common
    marketing = next(item for item in phase['items'] if item['workbook_label'] == 'MARKETING')
    paid = phase['profit_per_home'] - phase['withheld']['per_home']
    return [
        f"Sells at the workbook's average price of ${phase['sale_price']:,.0f}.",
        f"The workbook adds its 1.5% sales commissions (${phase['withheld']['per_home']:,.0f} per home) back to profit. "
        f"If they are paid, profit is ${paid:,.0f} per home.",
        f"Marketing is budgeted at ${marketing['budget']:,.0f} (${marketing['budget'] / phase['homes']:,.0f} per home), "
        "but the workbook neither draws it from the loan nor funds it from equity, so it isn't in the profit or here.",
        'Site draws and consultant fees follow the adopted decisions.',
    ] + common


def build(root=ROOT):
    record = json.loads((root / finance.RECORD).read_text(encoding='utf-8'))
    phases = {}
    for key in ('phase1', 'phase2'):
        used, workbook = phase_economics(key, root)
        adopted = next(s for s in record['workbooks'][key]['scenarios'] if s['id'] == 'adopted')
        assert abs(workbook['phase_profit'] - adopted['workbook_profit']) < 0.01, f'{key}: profit differs from {finance.RECORD}'
        if key == 'phase1':
            # The owner chose on November 19, 2026 to lead with the TIPS build estimate.
            _, phase = phase_economics(key, root, TIPS_BUILD_PER_HOME)
            phase['basis'] = {'construction': 'TIPS build estimate', 'construction_per_home': TIPS_BUILD_PER_HOME,
                              'source': TIPS_SOURCE}
            phase['alternative'] = {'label': "the loan workbook’s $135,000 build budget, which the bank’s loan model uses",
                                    **summary(workbook)}
        else:
            phase = workbook
            phase['basis'] = {'construction': 'loan workbook', 'source': 'The Phase 2 loan workbook, adopted model.'}
        phase['notes'] = notes(key, phase, used)
        phases[key[-1]] = phase
    return {
        'note': 'Generated by scripts/home_economics.py from the adopted monthly models in scripts/financing_workbooks.py. '
                "Each home carries an equal share of its phase's costs. A planning breakdown, not an appraisal or a sales quote.",
        'groups': GROUPS,
        'phases': phases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded breakdown is out of date')
    args = parser.parse_args()
    record = build()
    target = ROOT / RECORD
    if args.check:
        changed = differences(json.loads(target.read_text(encoding='utf-8')), record, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{RECORD} is out of date. Review the change and regenerate.')
    else:
        target.write_text(json.dumps(record, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    for key, phase in record['phases'].items():
        print(f"Phase {key}: sale ${phase['sale_price']:,.0f}, cost ${phase['cost_shown']:,} and profit ${phase['profit_shown']:,} "
              f"per home ({phase['margin_on_price']:.1%} of the price)")


if __name__ == '__main__':
    main()
