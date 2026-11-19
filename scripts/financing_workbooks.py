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
from xlsx_reader import column_letters, column_number, excel_date, is_typed, read_workbook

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


def scenario(model, spec, id, question, change, replace, fee_at_peak=False, sale_price=None):
    if sale_price is not None:
        model = {**model, 'release_price': sale_price * model['release_price'] / model['sale_price']}
    rebuilt, used = (with_fee_at_peak(model, spec, replace) if fee_at_peak
                     else (roll_forward(model, spec, replace), {}))
    fee_line, fee_month = peak_fee(model, spec)
    fee = (used.get(fee_line['row']) or fee_line['draws'])[fee_month]
    return {'id': id, 'question': question, 'change': change,
            'peak': peak_of(model, rebuilt), 'peak_fee': money(fee),
            'total_advanced': money(sum(rebuilt['draws'])), **profit_of(model, rebuilt)}


def scenarios(key, spec, model):
    """Alternatives for items that are still open, each changed on its own and then together."""
    fee_line, _ = peak_fee(model, spec)
    fee_question = (f'{fee_line["label"].title()} is typed in as ${fee_line["cost"]:,.2f}, '
                    f'not 1.5% of the modelled peak.')
    fee_change = f'Set row {fee_line["row"]} to 1.5% of the resulting peak, iterated to the cent.'
    found = [scenario(model, spec, 'peak-fee-at-1.5-percent', fee_question, fee_change, {}, fee_at_peak=True)]
    if key == 'phase1':
        found.insert(0, scenario(
            model, spec, 'approved-sale-price',
            f'The workbook sells at ${model["sale_price"]:,.0f}; the approved Phase 1 price is ${APPROVED_PHASE_1_PRICE:,.0f}.',
            f'Sell at ${APPROVED_PHASE_1_PRICE:,.0f}, keeping the workbook\'s commission and retainage.',
            {}, sale_price=APPROVED_PHASE_1_PRICE))
    if key == 'phase2':
        consultant = next(line for line in model['lines'] if line['label'] == 'CONSULTANT FEES')
        months = len(model['columns']) - 1
        budget_rate = consultant['loan'] / months
        at_budget = {consultant['row']: [0.0] + [budget_rate] * months}
        question = (f'Consultant fees are drawn at ${consultant["draws"][1]:,.0f} a month, '
                    f'${sum(consultant["draws"]):,.0f} in all, against a ${consultant["loan"]:,.0f} budget.')
        change = f'Draw ${budget_rate:,.2f} a month on row {consultant["row"]} so the total equals the budget.'
        found.insert(0, scenario(model, spec, 'consultant-fees-at-budget', question, change, at_budget))
        found.append(scenario(model, spec, 'consultant-fees-at-budget-and-peak-fee', 'Both of the above.',
                              'Both changes together.', at_budget, fee_at_peak=True))
    return found


def build(root=ROOT):
    record = {'note': 'Generated by scripts/financing_workbooks.py from the saved workbook values. Do not edit by hand.',
              'workbooks': {}}
    for key, spec in MODELS.items():
        model = read_model(spec, root)
        rebuilt = roll_forward(model, spec)
        check_reproduction(key, spec, model, rebuilt)
        lines = [line_summary(line) for line in model['lines']]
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
            'scenarios': scenarios(key, spec, model),
            'monthly': [{'month': m, 'closings': c, 'drawn': money(d), 'repaid': money(r), 'balance': money(b)}
                        for m, c, d, r, b in zip(model['months'], model['closings'], rebuilt['draws'],
                                                  rebuilt['repayment'], rebuilt['balance'])],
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
