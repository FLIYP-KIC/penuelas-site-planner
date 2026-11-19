"""Record the monthly loan models in the two phase workbooks and rebuild them independently.

Each workbook draws its costs month by month, charges interest on the previous
month's loan balance and repays the loan from home closings. This script reads
the saved values, rebuilds every month's interest and balance from the draws and
closings alone, and fails if any month differs from the workbook by more than a
cent. It then records the loan peaks, budget variances and the open scenarios in
scripts/data/financing-workbooks.json.

The workbooks are never modified. Values are the results Excel saved with them.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from xlsx_reader import column_letters, column_number, excel_date, is_typed, read_workbook, split_ref

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'scripts/data/financing-workbooks.json'
CENT = 0.01

# Row and cell layout of each workbook's monthly sheet. Column F is the land
# closing ("AT CLOSING"); each later column is one month.
MODELS = {
    'phase1': {
        'name': 'Phase 1, 27 remaining homes (lots 181-207)',
        'file': 'inputs/Proposed_Structure_-_27_Units__Dec_2026_land__Dec_2027_close_out.xlsx',
        'sheet': 'CASH FLOW',
        'units': 'B3', 'first_month': 'F', 'last_month': 'R', 'totals_column': 'U',
        'cost_rows': (7, 24), 'total_row': 25, 'interest_row': 24,
        'closings_row': 27, 'sales_row': 29, 'withheld_row': 30, 'repayment_row': 31, 'balance_row': 32,
        'rate': 'E39', 'price': 'E40', 'price_deduction': 'E41', 'withheld_share': 'E43',
        'cost': 'C25', 'loan': 'D25', 'equity': 'E25', 'peak': 'I36', 'profit': 'M40',
        'withheld_label': 'Retainage released after closing', 'peak_fee_row': 23,
    },
    'phase2': {
        'name': 'Phase 2, 151 homes (lots 1-151)',
        'file': 'inputs/Cash_Flow_Projection_-_Phase_2_151_units__Dec_2026_start.xlsx',
        'sheet': 'Loan & Cash Flow',
        'units': 'B3', 'first_month': 'F', 'last_month': 'AJ', 'totals_column': 'AL',
        'cost_rows': (7, 27), 'total_row': 28, 'interest_row': 27,
        'closings_row': 30, 'sales_row': 32, 'withheld_row': 33, 'repayment_row': 34, 'balance_row': 35,
        'rate': 'E42', 'price': 'E43', 'price_deduction': None, 'withheld_share': 'E44',
        'cost': 'C28', 'loan': 'D28', 'equity': 'E28', 'peak': 'I39', 'profit': 'M43',
        'withheld_label': 'Sales commissions added back to profit', 'peak_fee_row': 26,
    },
}

SITE_IN_PLACE = 'SITE (INFRASTUCTURE IN PLACE)'
PEAK_FEE_SHARE = 0.015  # both fee rows are labelled "Loan/Line Peak x 1.5%"
APPROVED_PHASE_1_PRICE = 250000  # one-pager basis confirmed by the owner on 2026-11-12 (project.json)

# Decisions that define each phase's "adopted" model. See docs/financing-reconciliation.md.
DECISIONS = {
    'phase1': [
        {'date': '2026-11-12', 'by': 'owner, recorded in project.json',
         'decision': f'Sell at the one-pager price of ${APPROVED_PHASE_1_PRICE:,}, not the workbook\'s $235,000.'},
        {'date': '2026-11-19', 'by': '@anita6483',
         'decision': 'The financing fee stays as typed in the workbook ($48,450), not 1.5% of the modelled peak.'},
    ],
    'phase2': [
        {'date': '2026-11-19', 'by': '@anita6483',
         'decision': 'The typed April-June 2027 site draws are intentional. The site line keeps its $2,785,950 '
                     'loan total, so later months draw less.'},
        {'date': '2026-11-19', 'by': '@anita6483',
         'decision': 'Consultant fees stay at the $75,000 budget.'},
        {'date': '2026-11-19', 'by': '@anita6483',
         'decision': 'Land stays at the workbook\'s $3,246,500; the one-pager\'s $3,000,000 is superseded.'},
        {'date': '2026-11-19', 'by': '@anita6483',
         'decision': 'The bank commission stays as typed in the workbook ($110,250), not 1.5% of the modelled peak.'},
    ],
}
COMBINED_DECISIONS = [
    {'date': '2026-11-19', 'by': '@anita6483',
     'decision': 'The $350,695 of existing site work is intentional equity, and it is the same work in both '
                 'workbooks, so a combined total counts it once.'},
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def money(value):
    return round(value + 0.0, 2)


def read_model(spec, root=ROOT):
    """Monthly draws, closings and saved results for one workbook."""
    cells = read_workbook(root / spec['file'])[spec['sheet']]
    value = lambda ref: (cells.get(ref) or {}).get('value')
    columns = [column_letters(i) for i in range(column_number(spec['first_month']), column_number(spec['last_month']) + 1)]
    first, last = spec['cost_rows']
    lines = []
    for row in range(first, last + 1):
        draws = [value(f'{col}{row}') or 0 for col in columns]
        lines.append({
            'row': row, 'label': value(f'B{row}').strip(),
            'cost': value(f'C{row}') or 0, 'loan': value(f'D{row}') or 0, 'equity': value(f'E{row}') or 0,
            'draws': draws,
            'typed_draws': [f'{col}{row}' for col in columns[1:]
                            if f'{col}{row}' in cells and is_typed(cells[f'{col}{row}']) and value(f'{col}{row}')],
        })
    sale_price = value(spec['price'])
    release_price = sale_price * (1 - value(spec['price_deduction'])) if spec['price_deduction'] else sale_price
    return {
        'columns': columns,
        'months': [excel_date(value(f'{col}5')).isoformat()[:7] for col in columns],
        'units': value(spec['units']),
        'rate': value(spec['rate']),
        'sale_price': sale_price,
        'release_price': release_price,
        'withheld_share': value(spec['withheld_share']),
        'closings': [value(f'{col}{spec["closings_row"]}') or 0 for col in columns],
        'lines': lines,
        'saved': {
            'draws': [value(f'{col}{spec["total_row"]}') for col in columns],
            'repayment': [value(f'{col}{spec["repayment_row"]}') or 0 for col in columns],
            'balance': [value(f'{col}{spec["balance_row"]}') for col in columns],
            'cost': value(spec['cost']), 'loan': value(spec['loan']), 'equity': value(spec['equity']),
            'peak': value(spec['peak']), 'profit': value(spec['profit']),
            'withheld_total': value(f'{spec["totals_column"]}{spec["withheld_row"]}'),
        },
    }


def roll_forward(model, spec, replace=None):
    """Rebuild interest and the loan balance month by month.

    ``replace`` maps a cost row to replacement monthly draws for a scenario.
    Interest is charged on the previous month's balance while it is positive,
    as in both workbooks; the interest row's own saved draws are ignored.
    """
    replace = replace or {}
    sales = [n * model['release_price'] for n in model['closings']]
    repayment = [s * (1 - model['withheld_share']) for s in sales]
    balance, balances, draws_by_month, interest_by_month = 0.0, [], [], []
    for month in range(len(model['columns'])):
        interest = balance * model['rate'] / 12 if month and balance > 0 else 0.0
        drawn = interest + sum(replace.get(line['row'], line['draws'])[month]
                               for line in model['lines'] if line['row'] != spec['interest_row'])
        balance += drawn - repayment[month]
        balances.append(balance)
        draws_by_month.append(drawn)
        interest_by_month.append(interest)
    withheld = sum(sales) - sum(repayment)
    return {'balance': balances, 'draws': draws_by_month, 'interest': interest_by_month,
            'repayment': repayment, 'withheld': withheld}


def peak_of(model, rebuilt):
    month = max(range(len(rebuilt['balance'])), key=rebuilt['balance'].__getitem__)
    return {'amount': money(rebuilt['balance'][month]), 'month': model['months'][month],
            'cell': f"{model['columns'][month]}"}


def profit_of(model, rebuilt):
    """The workbook's own profit: final surplus, less equity, plus amounts withheld from repayment."""
    surplus = -rebuilt['balance'][-1]
    equity = model['saved']['equity']
    return {'workbook_profit': money(surplus - equity + rebuilt['withheld']),
            'excluding_withheld': money(surplus - equity)}


def check_reproduction(key, spec, model, rebuilt):
    saved = model['saved']
    problems = []
    for name in ('draws', 'repayment', 'balance'):
        for month, (a, b) in enumerate(zip(saved[name], rebuilt[name])):
            if abs(a - b) > CENT:
                problems.append(f'{key} {name} {model["months"][month]}: workbook {a:,.2f}, rebuilt {b:,.2f}')
    interest_line = next(line for line in model['lines'] if line['row'] == spec['interest_row'])
    for month, (a, b) in enumerate(zip(interest_line['draws'], rebuilt['interest'])):
        if abs(a - b) > CENT:
            problems.append(f'{key} interest {model["months"][month]}: workbook {a:,.2f}, rebuilt {b:,.2f}')
    if abs(max(rebuilt['balance']) - saved['peak']) > CENT:
        problems.append(f'{key} peak: workbook {saved["peak"]:,.2f}, rebuilt {max(rebuilt["balance"]):,.2f}')
    if abs(sum(model['closings']) - model['units']) > 0:
        problems.append(f'{key} closings total {sum(model["closings"])} against {model["units"]} units')
    if problems:
        raise ValueError('Workbook does not reproduce:\n' + '\n'.join(problems[:20]))


def line_summary(line):
    drawn = sum(line['draws'])
    return {'row': line['row'], 'label': line['label'], 'cost': money(line['cost']),
            'loan': money(line['loan']), 'equity': money(line['equity']), 'drawn': money(drawn),
            'drawn_minus_loan': money(drawn - line['loan']), 'typed_draws': line['typed_draws']}


def peak_fee(model, spec):
    """The fee row labelled as 1.5% of the loan peak, and where it is drawn."""
    line = next(line for line in model['lines'] if line['row'] == spec['peak_fee_row'])
    months = [i for i, d in enumerate(line['draws']) if d]
    if len(months) != 1:
        raise ValueError(f'Expected the peak fee to be drawn in one month, found {len(months)}')
    return line, months[0]


def with_fee_at_peak(model, spec, replace):
    """Set the peak fee to 1.5% of the peak it produces, iterating to a cent.

    The workbooks type this fee in because a live formula would be circular.
    """
    line, month = peak_fee(model, spec)
    fee = line['draws'][month]
    for _ in range(50):
        draws = [0.0] * len(line['draws'])
        draws[month] = fee
        rebuilt = roll_forward(model, spec, {**replace, line['row']: draws})
        target = PEAK_FEE_SHARE * max(rebuilt['balance'])
        if abs(target - fee) < CENT / 2:
            return rebuilt, {line['row']: draws}
        fee = target
    raise ValueError('Peak fee did not converge')


def find_line(model, label):
    return next(line for line in model['lines'] if line['label'] == label)


def consultant_fees_at_budget(model):
    """Spread the consultant budget evenly over the construction months."""
    line = find_line(model, 'CONSULTANT FEES')
    months = len(model['columns']) - 1
    return {line['row']: [0.0] + [line['loan'] / months] * months}


def site_draws_at_budget(model):
    """Keep the typed site draws and scale every later month by one factor so the line totals its loan.

    Returns the replacement draws and the factor applied to the later months.
    """
    line = find_line(model, 'NEW SITE IMPROVEMENTS')
    last_typed = max(model['columns'].index(split_ref(ref)[0]) for ref in line['typed_draws'])
    draws = list(line['draws'])
    factor = (line['loan'] - sum(draws[:last_typed + 1])) / sum(draws[last_typed + 1:])
    draws[last_typed + 1:] = [d * factor for d in draws[last_typed + 1:]]
    return {line['row']: draws}, factor


def run(model, spec, replace=None, fee_at_peak=False, sale_price=None):
    """Roll a changed model forward. Returns the model used, the rebuilt months and the peak fee."""
    replace = replace or {}
    if sale_price is not None:
        model = {**model, 'sale_price': sale_price,
                 'release_price': sale_price * model['release_price'] / model['sale_price']}
    rebuilt, used = (with_fee_at_peak(model, spec, replace) if fee_at_peak
                     else (roll_forward(model, spec, replace), {}))
    fee_line, fee_month = peak_fee(model, spec)
    return model, rebuilt, (used.get(fee_line['row']) or fee_line['draws'])[fee_month]


def scenario(model, spec, id, question, change, **changes):
    used, rebuilt, fee = run(model, spec, **changes)
    return {'id': id, 'question': question, 'change': change,
            'peak': peak_of(used, rebuilt), 'peak_fee': money(fee),
            'total_advanced': money(sum(rebuilt['draws'])), **profit_of(used, rebuilt)}


def scenarios(key, spec, model):
    """Each decided change on its own, the adopted model with all of them, and the adopted model
    with the still-open peak fee set to 1.5% of its peak."""
    fee_line, _ = peak_fee(model, spec)
    fee_question = (f'{fee_line["label"].title()} is typed in as ${fee_line["cost"]:,.2f}, '
                    f'not 1.5% of the modelled peak. Not adopted: the typed fee stands (decided 2026-11-19).')
    fee_change = f'The adopted model, with row {fee_line["row"]} at 1.5% of its own peak, iterated to the cent.'
    if key == 'phase1':
        adopted = {'sale_price': APPROVED_PHASE_1_PRICE}
        found = [scenario(
            model, spec, 'adopted',
            f'The workbook sells at ${model["sale_price"]:,.0f}; the approved Phase 1 price is ${APPROVED_PHASE_1_PRICE:,.0f}.',
            f'Sell at ${APPROVED_PHASE_1_PRICE:,.0f}, keeping the workbook\'s commission and retainage.', **adopted)]
    else:
        consultant = find_line(model, 'CONSULTANT FEES')
        consultant_change = consultant_fees_at_budget(model)
        site = find_line(model, 'NEW SITE IMPROVEMENTS')
        site_change, factor = site_draws_at_budget(model)
        adopted = {'replace': {**consultant_change, **site_change}}
        found = [
            scenario(model, spec, 'consultant-fees-at-budget',
                     f'Consultant fees are drawn at ${consultant["draws"][1]:,.0f} a month, '
                     f'${sum(consultant["draws"]):,.0f} in all, against a ${consultant["loan"]:,.0f} budget.',
                     f'Draw ${consultant_change[consultant["row"]][1]:,.2f} a month on row {consultant["row"]} '
                     'so the total equals the budget.', replace=consultant_change),
            scenario(model, spec, 'site-draws-at-budget',
                     f'The typed {", ".join(site["typed_draws"])} site draws take the line '
                     f'${sum(site["draws"]) - site["loan"]:,.2f} over its ${site["loan"]:,.0f} loan.',
                     f'Keep the typed draws and multiply every later month by {factor:.6f}, '
                     'so the line totals its loan.', replace=site_change),
            scenario(model, spec, 'adopted', 'Both decided changes.',
                     'Consultant fees at budget and site draws at budget, together.', **adopted),
        ]
    found.append(scenario(model, spec, 'adopted-with-peak-fee', fee_question, fee_change, fee_at_peak=True, **adopted))
    return found, adopted


def combined_loans(phases):
    """Both phases' loans outstanding at each month end, if they run on their workbook schedules.

    The loans are separate, so a phase that has repaid its loan contributes nothing;
    its surplus is not netted against the other phase's balance.
    """
    months = sorted({m for _, rebuilt in phases.values() for m in rebuilt})
    outstanding = [(m, {key: max(rebuilt.get(m, 0.0), 0.0) for key, (_, rebuilt) in phases.items()}) for m in months]
    month, parts = max(outstanding, key=lambda item: sum(item[1].values()))
    parts = {key: money(v) for key, v in parts.items()}
    return {'amount': money(sum(parts.values())), 'month': month, **parts}


def build(root=ROOT):
    record = {'note': 'Generated by scripts/financing_workbooks.py from the saved workbook values. Do not edit by hand.',
              'workbooks': {}}
    adopted_balances, saved_balances = {}, {}
    for key, spec in MODELS.items():
        model = read_model(spec, root)
        rebuilt = roll_forward(model, spec)
        check_reproduction(key, spec, model, rebuilt)
        lines = [line_summary(line) for line in model['lines']]
        found, adopted = scenarios(key, spec, model)
        used, adopted_rebuilt, _ = run(model, spec, **adopted)
        adopted_balances[key] = (key, dict(zip(used['months'], adopted_rebuilt['balance'])))
        saved_balances[key] = (key, dict(zip(model['months'], rebuilt['balance'])))
        record['workbooks'][key] = {
            'name': spec['name'],
            'file': spec['file'],
            'sha256': sha256(root / spec['file']),
            'sheet': spec['sheet'],
            'units': model['units'],
            'interest_rate': model['rate'],
            'sale_price': money(model['sale_price']),
            'release_price': money(model['release_price']),
            'withheld_share': model['withheld_share'],
            'withheld_label': spec['withheld_label'],
            'months': {'first': model['months'][0], 'last': model['months'][-1], 'count': len(model['months'])},
            'first_closing': model['months'][next(i for i, n in enumerate(model['closings']) if n)],
            'loan_repaid': model['months'][next(i for i, b in enumerate(rebuilt['balance']) if i and b <= 0)],
            'cost': money(model['saved']['cost']),
            'loan': money(model['saved']['loan']),
            'equity': money(model['saved']['equity']),
            'total_advanced': money(sum(rebuilt['draws'])),
            'advanced_minus_loan': money(sum(rebuilt['draws']) - model['saved']['loan']),
            'peak': peak_of(model, rebuilt),
            **profit_of(model, rebuilt),
            'site_in_place_equity': money(next((l['equity'] for l in model['lines'] if l['label'] == SITE_IN_PLACE), 0)),
            'lines_drawn_off_budget': [l for l in lines if abs(l['drawn_minus_loan']) > CENT and l['loan']],
            'decisions': DECISIONS[key],
            'scenarios': found,
            'monthly': [{'month': m, 'closings': c, 'drawn': money(d), 'repaid': money(r), 'balance': money(b),
                         'adopted_balance': money(a)}
                        for m, c, d, r, b, a in zip(model['months'], model['closings'], rebuilt['draws'],
                                                     rebuilt['repayment'], rebuilt['balance'], adopted_rebuilt['balance'])],
        }
    books = record['workbooks'].values()
    listed = sum(book['equity'] for book in books)
    shared = record['workbooks']['phase1']['site_in_place_equity']
    record['combined'] = {
        'decisions': COMBINED_DECISIONS,
        'equity_as_listed': money(listed),
        'site_in_place_counted_once': shared,
        'equity': money(listed - shared),
        'loans_outstanding_peak_as_saved': combined_loans(saved_balances),
        'loans_outstanding_peak_adopted': combined_loans(adopted_balances),
    }
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded figures no longer match the workbooks')
    args = parser.parse_args()
    record = build()
    target = ROOT / RECORD
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    if args.check:
        if target.read_text(encoding='utf-8') != text:
            raise SystemExit(f'{RECORD} is out of date. Review the workbook change and regenerate.')
    else:
        target.write_text(text, encoding='utf-8', newline='\n')
    for key, book in record['workbooks'].items():
        print(f"{key}: loan peak ${book['peak']['amount']:,.2f} in {book['peak']['month']}, "
              f"advanced ${book['total_advanced']:,.2f} against a ${book['loan']:,.2f} loan")


if __name__ == '__main__':
    main()
