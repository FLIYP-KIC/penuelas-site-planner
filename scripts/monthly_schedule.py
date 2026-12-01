"""Build the private monthly schedule: loan draws and closings, permit milestones, delays and the draft JV.

For each phase this lists every month of the adopted loan model in scripts/financing_workbooks.py: draws by
cost group, interest, the workbook's closing counts, closing receipts and the month-end balance. It fails
unless every balance matches the adopted balances in scripts/data/financing-workbooks.json to the cent.

It then adds:

- one milestone per item in scripts/data/permit-register.json, with its phase, planned month, prerequisite,
  follow-ups and source document, and two timing checks against the adopted schedule;
- delay scenarios that move one batch (a month's closings and that batch's share of the construction
  draws) later by 1 to 6 months, and recalculate draws, receipts, interest, balances and the loan peak;
- the draft 27-home joint venture from its own workbook, as a separate developer-funded scenario.

Inputs are read, never changed. The output, scripts/data/monthly-schedule.json, is private: it holds loan,
funding and JV figures and must stay out of the public build. Run with --check to fail if it is out of date.
"""
import argparse
import datetime
import hashlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import financing_workbooks as financing
from xlsx_reader import column_letters, column_number, excel_date, read_workbook

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'scripts/data/monthly-schedule.json'
FINANCING_RECORD = 'scripts/data/financing-workbooks.json'
REGISTER = 'scripts/data/permit-register.json'
JV_SOURCES = 'scripts/data/jv-proposal-sources.json'
JV_WORKBOOK = 'source-docs/originals/More_Penuelas_Investment_model_and_permits/Penuelas_27_Homes_JV_Model.xlsx'
JV_PROPOSAL = 'source-docs/originals/More_Penuelas_Investment_model_and_permits/Updated_Penuelas_27_Homes_JV_Proposal.docx'
# The proposal says "Each home takes four months to build"; its workbook is saved with Inputs!B27 = 3.
JV_PROPOSAL_BUILD_MONTHS = 4
# Owner decisions of November 30, 2026: build each JV home in 3 months, as the workbook is saved, and keep the JV
# as a separate scenario beside the bank loan model.
JV_CHOSEN_BUILD = {'build_months': 3, 'date': '2026-11-30', 'label': 'chosen Nov 30, 2026',
                   'note': 'The owner chose the 3-month build on November 30, 2026, as the JV workbook is saved. '
                           'The proposal\'s text still says four months.'}
DELAYS = range(1, 7)  # months a batch can be moved later, in the record and in the viewer
CENT = 0.005  # half a cent: values must round to the same cent

# Cost groups for display. The fee row and the interest row are found from financing.MODELS; every other line
# not named here is a soft cost.
GROUPS = [
    {'id': 'land', 'label': 'Land'},
    {'id': 'site', 'label': 'Site work'},
    {'id': 'homes', 'label': 'Home construction'},
    {'id': 'soft', 'label': 'Soft costs'},
    {'id': 'fee', 'label': 'Bank fee'},
]
GROUP_OF_LABEL = {
    'LAND': 'land', 'SELLER': 'land',
    'SITE (INFRASTUCTURE IN PLACE)': 'site', 'NEW SITE IMPROVEMENTS': 'site',
    'UNITS CONSTRUCTION': 'homes',
}
# A batch's construction draws come from this line. The workbooks draw it for the whole phase by a monthly
# completion percentage (row 3), so a batch is taken to draw its share of homes in every month.
BATCH_LINE = 'UNITS CONSTRUCTION'

# Register schedule keys: the workbook event each one names, and how it reads in a sentence.
SCHEDULE_EVENTS = {
    'phase1_work_starts': ('phase1', 'work_starts', 'Phase 1 work starts'),
    'phase2_work_starts': ('phase2', 'work_starts', 'Phase 2 work starts'),
    'phase2_site_and_construction_start': ('phase2', 'work_starts', 'Phase 2 site work and home construction start'),
    'phase2_cfse_first_draw': ('phase2', 'cfse_first_draw', 'Phase 2 draws its first CFSE payment'),
    'phase2_clearing_starts': ('phase2', 'work_starts', 'Phase 2 clearing starts'),
    'phase1_last_site_draw': ('phase1', 'last_site_draw', 'Phase 1 site work ends'),
    'phase1_last_construction_draw': ('phase1', 'last_construction_draw', 'Phase 1 home construction ends'),
    'phase1_closings': ('phase1', 'closings', 'Phase 1 homes close'),
    'first_closings': ('both', 'first_closing', 'the first homes close'),
}

# What must be in hand for each register item, restated from the register's own entries.
PREREQUISITES = {
    'development-permit': 'Pay the permit portion for the 151 Phase 2 lots before applying for the Phase 2 PUI, '
                          'and keep work from pausing for 2 years and a day.',
    'phase-1-pui': 'A renewed PUI, or written confirmation that Phase 1 work begun before June 22, 2027 may continue.',
    'phase-2-commencement': 'The CFSE policy and the 151-lot permit portion paid, then the Phase 2 PUI applied for and issued.',
    'phase-2-trees': 'A Phase 2 tree inventory current at clearing, and DRNA mitigation approval.',
    'traffic-study': 'A written DTOP waiver or a completed traffic study.',
    'endorsements': 'Copies of the AAA, PREPA (now LUMA), telecom and municipal endorsements, and current '
                    'service capacity from AAA and LUMA.',
    'kahlua-model': 'An approval of the Kahlua model in TIPS panels before building in TIPS.',
    'lot-registration': 'OGPe approval of the lot registration plan, without which no use permit is issued.',
    'lot-count': 'The approval record that reconciles 248 approved lots with the 215 on the plan.',
}

# The second timing check: what the Phase 2 start in January 2027 still waits for. Each entry names the
# register item and a phrase from its open list. A phrase missing from the register means the item was closed.
PHASE2_START_ITEMS = [
    ('phase-2-commencement', '151-lot permit payment', '151-unit permit payment'),
    ('phase-2-commencement', "CFSE workers' compensation policy", 'CFSE'),
    ('phase-2-commencement', 'Phase 2 PUI', 'PUI'),
    ('phase-2-trees', 'Tree inventory and mitigation', 'inventory'),
    ('traffic-study', 'Traffic study or written waiver', 'waiver'),
]


def money(value):
    return round(value + 0.0, 2)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def add_months(month, count):
    year, number = map(int, month.split('-'))
    total = year * 12 + number - 1 + count
    return f'{total // 12:04d}-{total % 12 + 1:02d}'


def month_text(month):
    return datetime.date(*map(int, month.split('-')), 1).strftime('%b %Y')


def dollars(value):
    """Whole dollars rounded half up, as dollars() in src/loans.js shows them."""
    return f'${math.floor(value + 0.5):,}'


def date_text(iso):
    """'2027-06-22' as 'Jun 22, 2027', as dateLabel in src/loans.js."""
    day = datetime.date.fromisoformat(iso)
    return f'{day:%b} {day.day}, {day.year}'


def last_index(values, floor=CENT):
    found = [i for i, v in enumerate(values) if v > floor]
    return found[-1] if found else None


# --- Bank loan schedule -------------------------------------------------------------------------------------

def group_of(line, spec):
    if line['row'] == spec['peak_fee_row']:
        return 'fee'
    return GROUP_OF_LABEL.get(line['label'], 'soft')


def adopted_phase(key):
    """The adopted model's monthly draws per line, with the interest row left out."""
    spec = financing.MODELS[key]
    model = financing.read_model(spec)
    _, adopted = financing.scenarios(key, spec, model)
    used, rebuilt, _ = financing.run(model, spec, **adopted)
    replace = adopted.get('replace', {})
    lines = [{'row': line['row'], 'label': line['label'], 'group': group_of(line, spec),
              'draws': list(replace.get(line['row'], line['draws']))}
             for line in used['lines'] if line['row'] != spec['interest_row']]
    return spec, used, lines, rebuilt


def roll(other, construction, closings, rate, release_price, withheld_share):
    """Month-end loan balances. The viewer's scheduleRoll in src/loans.js repeats these steps in this order.

    Interest is charged on the previous month's balance while it is positive, as in both workbooks.
    """
    balance, months = 0.0, []
    for m in range(len(other)):
        interest = balance * rate / 12 if m and balance > 0 else 0.0
        drawn = interest + other[m] + construction[m]
        receipts = closings[m] * release_price
        repaid = receipts * (1 - withheld_share)
        balance += drawn - repaid
        months.append({'interest': interest, 'drawn': drawn, 'receipts': receipts, 'repaid': repaid, 'balance': balance})
    return months


def events(months, construction, closings, rolled):
    """The schedule dates a delay can move."""
    closed = [i for i, n in enumerate(closings) if n]
    balances = [r['balance'] for r in rolled]
    peak = max(range(len(balances)), key=balances.__getitem__)
    repaid = next((i for i, b in enumerate(balances) if i and b <= 0), None)
    return {
        'last_construction_draw': months[last_index(construction)],
        'first_closing': months[closed[0]], 'last_closing': months[closed[-1]],
        'loan_repaid': months[repaid] if repaid is not None else None,
        'peak': {'amount': money(balances[peak]), 'month': months[peak]},
        'interest': money(sum(r['interest'] for r in rolled)),
        'end_position': money(-balances[-1]),
    }


def delayed(phase, batch_month, count):
    """Move one batch's closings, and its share of each month's construction draw, `count` months later."""
    months, closings = phase['calc']['months'], phase['calc']['closings']
    other, construction = phase['calc']['other'], phase['calc']['construction']
    i = months.index(batch_month)
    homes, units = closings[i], phase['homes']
    length = max(len(months), i + count + 1, last_index(construction) + count + 1)
    extra = length - len(months)
    months = months + [add_months(months[-1], k + 1) for k in range(extra)]
    other = other + [0.0] * extra
    base = construction + [0.0] * extra
    part = [c * homes / units for c in base]
    moved = [base[m] - part[m] + (part[m - count] if m >= count else 0.0) for m in range(length)]
    closed = closings + [0] * extra
    closed[i] -= homes
    closed[i + count] += homes
    rolled = roll(other, moved, closed, phase['calc']['rate'], phase['calc']['release_price'], phase['calc']['withheld_share'])
    return months, moved, closed, rolled


def phase_schedule(key, recorded):
    spec, used, lines, rebuilt = adopted_phase(key)
    months = used['months']
    batch = [line for line in lines if line['label'] == BATCH_LINE]
    if len(batch) != 1:
        raise ValueError(f'{key}: expected one {BATCH_LINE} line')
    construction = batch[0]['draws']
    # These unrounded inputs are serialized for the viewer. Keep the sum reproducible across Python versions.
    other = [math.fsum(line['draws'][m] for line in lines if line['label'] != BATCH_LINE) for m in range(len(months))]
    rolled = roll(other, construction, used['closings'], used['rate'], used['release_price'], used['withheld_share'])

    # The adopted record, the workbook script's own rebuild and this schedule must agree to the cent.
    problems = []
    for m, row in enumerate(recorded['monthly']):
        if row['month'] != months[m]:
            problems.append(f'{key}: month {m} is {months[m]}, recorded {row["month"]}')
        if money(rolled[m]['balance']) != row['adopted_balance']:
            problems.append(f'{key} {months[m]}: schedule {rolled[m]["balance"]:,.4f}, recorded {row["adopted_balance"]:,.2f}')
        if abs(rolled[m]['balance'] - rebuilt['balance'][m]) > CENT:
            problems.append(f'{key} {months[m]}: schedule and workbook rebuild differ')
    if len(recorded['monthly']) != len(months):
        problems.append(f'{key}: {len(months)} months, recorded {len(recorded["monthly"])}')
    if problems:
        raise ValueError('Schedule does not reproduce the adopted balances:\n' + '\n'.join(problems[:20]))

    def first_draw_after_closing(label):
        draws = next(line['draws'] for line in lines if line['label'] == label)
        return months[next(i for i, d in enumerate(draws) if i and d)]

    site = [sum(line['draws'][m] for line in lines if line['group'] == 'site') for m in range(len(months))]
    work = [site[m] + construction[m] for m in range(len(months))]
    found = events(months, construction, used['closings'], rolled)
    found.update({
        'work_starts': months[next(i for i, d in enumerate(work) if i and d)],
        'last_site_draw': months[last_index(site)],
        'closings': f"{found['first_closing']} to {found['last_closing']}",
    })
    cfse = [line for line in lines if line['label'].startswith('CFSE')]
    if cfse:
        found['cfse_first_draw'] = first_draw_after_closing(cfse[0]['label'])

    rows = []
    for m, month in enumerate(months):
        rows.append({
            'month': month,
            'draws': {g['id']: money(sum(line['draws'][m] for line in lines if line['group'] == g['id'])) for g in GROUPS},
            'interest': money(rolled[m]['interest']),
            'drawn': money(rolled[m]['drawn']),
            'closings': used['closings'][m],
            'receipts': money(rolled[m]['receipts']),
            'repaid': money(rolled[m]['repaid']),
            'balance': money(rolled[m]['balance']),
        })
    batches = [{'month': month, 'homes': n} for month, n in zip(months, used['closings']) if n]
    return {
        'name': spec['name'],
        'homes': used['units'],
        'workbook': spec['file'],
        'adopted': [d['decision'] for d in financing.DECISIONS[key]],
        'interest_rate': used['rate'],
        'release_price': money(used['release_price']),
        'withheld_share': used['withheld_share'],
        'withheld_label': spec['withheld_label'],
        'batch_line': BATCH_LINE,
        'construction_per_home': money(sum(construction) / used['units']),
        'months': rows,
        'batches': batches,
        'events': found,
        # Unrounded inputs for the delay calculation, so src/loans.js repeats it exactly.
        'calc': {'months': months, 'other': other, 'construction': construction, 'closings': used['closings'],
                 'rate': used['rate'], 'release_price': used['release_price'], 'withheld_share': used['withheld_share']},
    }


def both_loans(months, balances, other):
    """The most owed on the two separate loans at once, with the other phase on its adopted schedule.

    As combined_loans() in scripts/financing_workbooks.py, a phase that has repaid its loan adds nothing.
    """
    mine = dict(zip(months, balances))
    theirs = {row['month']: row['balance'] for row in other['months']}
    totals = [(max(mine.get(m, 0.0), 0.0) + max(theirs.get(m, 0.0), 0.0), m) for m in sorted(set(mine) | set(theirs))]
    amount, month = max(totals, key=lambda t: t[0])
    return {'amount': money(amount), 'month': month}


def delay_scenarios(phase, other):
    found = []
    for batch in phase['batches']:
        for count in DELAYS:
            months, construction, closings, rolled = delayed(phase, batch['month'], count)
            found.append({'batch': batch['month'], 'homes': batch['homes'], 'delay': count, 'months': len(months),
                          **events(months, construction, closings, rolled),
                          'both_loans': both_loans(months, [r['balance'] for r in rolled], other)})
    return found


# Dates that move with the start of work but are not recalculated by events().
SHIFTED_EVENTS = ('work_starts', 'last_site_draw', 'cfse_first_draw')


def start_delayed(phase, count):
    """Keep the land closing in its month and move every later month's draws and closings `count` months later.

    The loan carries the land closing's draws through the wait, so only interest is added for it.
    """
    calc = phase['calc']
    pad = lambda values, empty: values[:1] + [empty] * count + values[1:]
    months = calc['months'] + [add_months(calc['months'][-1], k + 1) for k in range(count)]
    other, construction, closings = pad(calc['other'], 0.0), pad(calc['construction'], 0.0), pad(calc['closings'], 0)
    rolled = roll(other, construction, closings, calc['rate'], calc['release_price'], calc['withheld_share'])
    return months, construction, closings, rolled


def start_delay_scenarios(key, phases, found_milestones):
    phase = phases[key]
    other = phases['phase2' if key == 'phase1' else 'phase1']
    adopted = {m['id']: m['planned_month'] for m in found_milestones}
    found = []
    for count in DELAYS:
        months, construction, closings, rolled = start_delayed(phase, count)
        moved = events(months, construction, closings, rolled)
        moved.update({name: add_months(phase['events'][name], count) for name in SHIFTED_EVENTS if name in phase['events']})
        planned = planned_months(found_milestones, {k: p['events'] for k, p in phases.items()} | {key: moved})
        found.append({'delay': count, 'months': len(months), 'work_starts': moved['work_starts'],
                      **{name: moved[name] for name in ('last_construction_draw', 'first_closing', 'last_closing',
                                                        'loan_repaid', 'peak', 'interest', 'end_position')},
                      'both_loans': both_loans(months, [r['balance'] for r in rolled], other),
                      'milestones_moved': {i: month for i, month in planned.items() if month != adopted[i]}})
    return found


# --- Permit milestones and timing checks --------------------------------------------------------------------

def phase_of(schedule):
    phases = {key.split('_')[0] for key in schedule if key.startswith('phase')}
    return phases.pop() if len(phases) == 1 else 'both'


def event_value(phases, phase, event):
    if phase == 'both':
        values = {phases[key]['events'][event] for key in phases}
        if len(values) != 1:
            raise ValueError(f'{event} differs between phases: {sorted(values)}')
        return values.pop()
    return phases[phase]['events'][event]


def status_of(item):
    if item['verified']:
        if not item['verified'].get('date'):
            raise ValueError(f'{item["id"]}: a verified entry needs a date')
        return 'verified', item['verified']['date']
    if item['owner']:
        return 'owner-reported', max(answer['date'] for answer in item['owner'])
    return 'historical', None


def follow_up_of(item):
    """Who follows up on a register item: a name, or blank until someone is named."""
    name = item.get('follow_up_by', '')
    if not isinstance(name, str):
        raise ValueError(f'{item["id"]}: follow_up_by must be a name or blank')
    return name.strip()


def tied_events(schedule):
    """The workbook events a milestone's planned month follows. An expiry date is fixed, so it follows none."""
    if 'expires' in schedule:
        return []
    found = []
    for key in schedule:
        phase, event, _ = SCHEDULE_EVENTS[key]
        for one in (['phase1', 'phase2'] if phase == 'both' else [phase]):
            if {'phase': one, 'event': event} not in found:
                found.append({'phase': one, 'event': event})
    return found


def planned_months(found_milestones, events_by_phase):
    """Each milestone's planned month for a set of phase events: the earliest event it follows."""
    return {m['id']: min(str(events_by_phase[t['phase']][t['event']]).split(' to ')[0] for t in m['tied_to'])
            for m in found_milestones if m['tied_to']}


def milestones(register, phases):
    found = []
    for item in register['items']:
        schedule = item['schedule']
        for key, value in schedule.items():
            if key == 'expires':
                continue
            if key not in SCHEDULE_EVENTS:
                raise ValueError(f'{item["id"]}: no workbook event for schedule key {key}')
            phase, event, _ = SCHEDULE_EVENTS[key]
            expected = event_value(phases, phase, event)
            if value != expected:
                raise ValueError(f'{item["id"]}: register says {key} = {value}, the adopted schedule gives {expected}')
        if 'expires' in schedule:
            planned, needed_for = schedule['expires'][:7], f'Phase 1 work after the {date_text(schedule["expires"])} expiry'
        elif schedule:
            starts = {k: str(v).split(' to ')[0] for k, v in schedule.items()}
            planned = min(starts.values())
            needed_for = '; '.join(SCHEDULE_EVENTS[k][2] for k, v in starts.items() if v == planned)
            needed_for = needed_for[0].upper() + needed_for[1:]
        else:
            planned, needed_for = None, None
        status, status_date = status_of(item)
        sources = [register['sources'][entry['source']] | {'id': entry['source']} for entry in item['historical']]
        found.append({
            'id': item['id'],
            'item': item['item'],
            'phase': phase_of(schedule),
            'planned_month': planned,
            'needed_for': needed_for,
            'prerequisite': PREREQUISITES[item['id']],
            'follow_up_by': follow_up_of(item),
            'follow_ups': list(item['open']),
            'follow_up_needed': bool(item['open']) and not item['verified'],
            'source': {key: sources[0][key] for key in ('id', 'file', 'date', 'description')},
            'other_sources': sorted({s['id'] for s in sources[1:]} - {sources[0]['id']}),
            'status': status,
            'status_date': status_date,
            'actual': item['verified']['date'] if item['verified'] else None,
            'tied_to': tied_events(schedule),
        })
    planned = planned_months(found, {key: phase['events'] for key, phase in phases.items()})
    for m in found:
        if m['id'] in planned and planned[m['id']] != m['planned_month']:
            raise ValueError(f"{m['id']}: planned {m['planned_month']}, but its workbook events give {planned[m['id']]}")
    return found


def pui_check(register, phase1, jv):
    item = next(i for i in register['items'] if i['id'] == 'phase-1-pui')
    expires = item['schedule']['expires']
    after = [row for row in phase1['months'] if row['month'] > expires[:7]]
    construction_after = money(sum(row['draws']['homes'] for row in after))
    site_after = money(sum(row['draws']['site'] for row in after))
    closings_after = sum(row['closings'] for row in after)
    ends = phase1['events']['last_construction_draw']
    status, _ = status_of(item)
    conflict = ends > expires[:7] and not item['verified']
    return {
        'id': 'phase1-pui-expiry',
        'question': f"The April 2025 permit summary says Phase 1's PUI expires {date_text(expires)}. "
                    'Does the adopted Phase 1 schedule finish before then?',
        'register_item': item['id'],
        'source': item['historical'][0]['source'],
        'expires': expires,
        'result': 'conflict' if conflict else 'clear',
        'finding': (f"No. Home construction is drawn through {month_text(ends)} and site work through "
                    f"{month_text(phase1['events']['last_site_draw'])}. After {month_text(expires[:7])} the loan "
                    f"still draws {dollars(construction_after)} for construction and {dollars(site_after)} for site work, "
                    f"and {closings_after} of {phase1['homes']} homes close.") if conflict else
                   'The adopted Phase 1 schedule ends before the expiry, or the register records verified coverage.',
        'last_construction_draw': ends,
        'after_expiry': {'construction': construction_after, 'site': site_after, 'closings': closings_after,
                         'months': [row['month'] for row in after if row['draws']['homes'] or row['draws']['site']]},
        'jv_last_construction': {key: case['events']['last_construction_draw'] for key, case in jv['cases'].items()},
        'status': status,
        'follow_ups': list(item['open']),
        'follow_up_by': follow_up_of(item),
    }


def phase2_start_check(register, phase2):
    items = {item['id']: item for item in register['items']}
    start = phase2['events']['work_starts']
    open_items = []
    for item_id, label, phrase in PHASE2_START_ITEMS:
        item = items[item_id]
        text = next((entry for entry in item['open'] if phrase in entry), None)
        status, status_date = status_of(item)
        open_items.append({'item': label, 'register_item': item_id, 'open': text,
                           'still_open': text is not None and not item['verified'],
                           'status': status, 'status_date': status_date, 'follow_up_by': follow_up_of(item)})
    still = [entry for entry in open_items if entry['still_open']]
    first = next(row for row in phase2['months'] if row['month'] == start)
    return {
        'id': 'phase2-start-open-items',
        'question': f'Phase 2 starts in {month_text(start)}. Which of its prerequisites are still open?',
        'start': start,
        'draws_in_start_month': {'site': first['draws']['site'], 'homes': first['draws']['homes'], 'all': first['drawn']},
        'result': 'open' if still else 'clear',
        'finding': (f"{len(still)} of {len(open_items)} are open: {', '.join(e['item'] for e in still)}. "
                    f"The adopted model draws {dollars(first['draws']['site'])} of site work and "
                    f"{dollars(first['draws']['homes'])} of home construction that month.") if still else
                   'No listed prerequisite is open in the register.',
        'items': open_items,
    }


# --- Draft joint venture ------------------------------------------------------------------------------------

def jv_inputs(root=ROOT):
    book = read_workbook(root / JV_WORKBOOK)
    inputs, flow, house = book['Inputs'], book['Cash Flow'], book['Per House']
    value = lambda sheet, ref: (sheet.get(ref) or {}).get('value')
    columns = [column_letters(i) for i in range(column_number('B'), column_number('N') + 1)]
    found = {
        'homes': value(inputs, 'B4'), 'sale_price': value(inputs, 'B5'), 'direct_cost': value(inputs, 'B6'),
        'overhead': value(inputs, 'B7'), 'lot_credit': value(inputs, 'B9'), 'guarantee_share': value(inputs, 'B10'),
        'closing_cost': value(inputs, 'B12'), 'developer_split': value(inputs, 'B13'),
        'land': value(inputs, 'B17'), 'development': value(inputs, 'B18'), 'build_months': value(inputs, 'B27'),
        'months': [excel_date(value(flow, f'{c}4')).isoformat()[:7] for c in columns],
        'starts': [value(flow, f'{c}7') or 0 for c in columns],
        'development_share': [value(flow, f'{c}12') or 0 for c in columns],
    }
    found['builder_price'] = found['direct_cost'] * (1 + found['overhead'])
    available = found['sale_price'] - found['builder_price'] - found['lot_credit'] - found['closing_cost']
    guarantee = min(found['lot_credit'] * found['guarantee_share'], max(available, 0))
    found['builder_share'] = max(available - guarantee, 0) * (1 - found['developer_split'])
    saved = {'position': [value(flow, f'{c}25') for c in columns], 'peak': value(flow, 'B27'),
             'peak_month': excel_date(value(flow, 'B28')).isoformat()[:7], 'profit': value(flow, 'B29'),
             'builder_share': value(house, 'B12')}
    return found, saved


def jv_roll(jv, build, starts=None):
    """Developer cash month by month. The viewer's jvRoll in src/loans.js repeats these steps in this order."""
    starts = list(starts or jv['starts'])
    last = max(i for i, n in enumerate(starts) if n)
    length = max(len(jv['months']), last + build + 1)
    months = jv['months'] + [add_months(jv['months'][-1], k + 1) for k in range(length - len(jv['months']))]
    starts += [0] * (length - len(starts))
    share = list(jv['development_share']) + [0] * (length - len(jv['development_share']))
    position, rows = 0.0, []
    for t in range(length):
        building = sum(starts[max(0, t - build + 1):t + 1])
        closed = starts[t - build] if t >= build else 0
        out = {'land': jv['land'] if t == 0 else 0, 'development': share[t] * jv['development'],
               'construction': building * jv['builder_price'] / build, 'closing': closed * jv['closing_cost'],
               'builder_share': closed * jv['builder_share']}
        sales = closed * jv['sale_price']
        net = sales - sum(out.values())
        position += net
        rows.append({'month': months[t], 'starts': starts[t], 'building': building, 'closings': closed,
                     'out': out, 'sales': sales, 'net': net, 'position': position})
    return rows


def jv_events(rows):
    low = min(range(len(rows)), key=lambda t: rows[t]['position'])
    closed = [r['month'] for r in rows if r['closings']]
    built = [r['month'] for r in rows if r['out']['construction'] > CENT]
    return {'peak': {'amount': money(-rows[low]['position']), 'month': rows[low]['month']},
            'last_construction_draw': built[-1], 'first_closing': closed[0], 'last_closing': closed[-1],
            'profit': money(rows[-1]['position'])}


def jv_case(jv, build, label, source):
    rows = jv_roll(jv, build)
    found = jv_events(rows)
    return {'label': label, 'source': source, 'build_months': build, 'events': found,
            'profit_to_peak': round(found['profit'] / found['peak']['amount'], 4),
            'months': [{'month': r['month'], 'starts': r['starts'], 'building': r['building'], 'closings': r['closings'],
                        'out': {k: money(v) for k, v in r['out'].items()}, 'sales': money(r['sales']),
                        'net': money(r['net']), 'position': money(r['position'])} for r in rows]}


def jv_start_delayed(jv, build, count):
    """The JV with the land purchase held and development and every batch start moved `count` months later."""
    shifted = dict(jv, development_share=jv['development_share'][:1] + [0] * count + jv['development_share'][1:])
    return jv_roll(shifted, build, jv['starts'][:1] + [0] * count + jv['starts'][1:])


def jv_delays(jv, build):
    found = []
    for b, start in enumerate(i for i, n in enumerate(jv['starts']) if n):
        for count in DELAYS:
            starts = list(jv['starts']) + [0] * count
            homes = starts[start]
            starts[start] -= homes
            starts[start + count] += homes
            found.append({'batch': jv['months'][start], 'homes': homes, 'delay': count, **jv_events(jv_roll(jv, build, starts))})
    return found


def jv_scenario(root=ROOT):
    jv, saved = jv_inputs(root)
    if abs(jv['builder_share'] - saved['builder_share']) > CENT:
        raise ValueError('JV builder share does not reproduce Per House!B12')
    rows = jv_roll(jv, jv['build_months'])
    problems = [f"JV {r['month']}: rebuilt {r['position']:,.2f}, workbook {s:,.2f}"
                for r, s in zip(rows, saved['position']) if abs(r['position'] - s) > CENT]
    found = jv_events(rows)
    if found['peak'] != {'amount': money(saved['peak']), 'month': saved['peak_month']}:
        problems.append(f"JV peak {found['peak']} against the workbook's {saved['peak']} in {saved['peak_month']}")
    if abs(found['profit'] - saved['profit']) > CENT:
        problems.append('JV profit does not reproduce Cash Flow!B29')
    if problems:
        raise ValueError('JV workbook does not reproduce:\n' + '\n'.join(problems))
    sources = json.loads((root / JV_SOURCES).read_text(encoding='utf-8'))
    for entry in sources['files']:
        if sha256(root / entry['file']) != entry['sha256']:
            raise ValueError(f'{entry["file"]} has changed since it was received')
    cases = {
        'workbook': jv_case(jv, jv['build_months'], f"{jv['build_months']}-month build, as the JV workbook is saved",
                            'Penuelas_27_Homes_JV_Model.xlsx, Inputs!B27'),
        'proposal': jv_case(jv, JV_PROPOSAL_BUILD_MONTHS, f'{JV_PROPOSAL_BUILD_MONTHS}-month build, as the proposal states',
                            'Updated_Penuelas_27_Homes_JV_Proposal.docx, November 18, 2026'),
    }
    chosen = [key for key, case in cases.items() if case['build_months'] == JV_CHOSEN_BUILD['build_months']]
    if len(chosen) != 1:
        raise ValueError('The chosen JV build time matches neither the JV workbook nor the proposal')
    cases[chosen[0]]['label'] = f"{JV_CHOSEN_BUILD['build_months']}-month build, {JV_CHOSEN_BUILD['label']}"
    difference = money(cases['proposal']['events']['peak']['amount'] - cases['workbook']['events']['peak']['amount'])
    return {
        'status': sources['status'].split('.')[0] + '. Kept as a separate scenario beside the bank loan model, which '
                                                    'stays adopted (owner decision, November 30, 2026).',
        'received': sources['received'],
        'files': sources['files'],
        'homes': jv['homes'],
        'funding': 'The Developer funds land, development and construction draws; the Builder puts in no capital. '
                   'Figures come before the Developer\'s own financing cost.',
        'batches': [{'month': jv['months'][i], 'homes': n} for i, n in enumerate(jv['starts']) if n],
        'cases': cases,
        'chosen': {'case': chosen[0], **{k: JV_CHOSEN_BUILD[k] for k in ('build_months', 'date', 'note')}},
        'peak_difference': difference,
        'delays': {key: jv_delays(jv, case['build_months']) for key, case in cases.items()},
        'start_delays': {key: [{'delay': count, **jv_events(jv_start_delayed(jv, case['build_months'], count))}
                               for count in DELAYS] for key, case in cases.items()},
        'calc': {k: jv[k] for k in ('months', 'starts', 'development_share', 'land', 'development', 'builder_price',
                                    'closing_cost', 'builder_share', 'sale_price')},
    }


# --- Record -------------------------------------------------------------------------------------------------

def build(root=ROOT):
    financing_record = json.loads((root / FINANCING_RECORD).read_text(encoding='utf-8'))
    register = json.loads((root / REGISTER).read_text(encoding='utf-8'))
    phases = {key: phase_schedule(key, financing_record['workbooks'][key]) for key in financing.MODELS}
    for key, phase in phases.items():
        adopted = next(s for s in financing_record['workbooks'][key]['scenarios'] if s['id'] == 'adopted')
        if phase['events']['peak'] != {'amount': adopted['peak']['amount'], 'month': adopted['peak']['month']}:
            raise ValueError(f'{key}: schedule peak differs from the adopted peak')
    combined = financing_record['combined']['loans_outstanding_peak_adopted']
    found_milestones = milestones(register, phases)
    for key, phase in phases.items():
        other = phases['phase2' if key == 'phase1' else 'phase1']
        found = both_loans(phase['calc']['months'], [r['balance'] for r in phase['months']], other)
        if found != {'amount': combined['amount'], 'month': combined['month']}:
            raise ValueError(f'{key}: both loans at once gives {found}, the adopted record {combined}')
        phase['delays'] = delay_scenarios(phase, other)
        phase['start_delays'] = start_delay_scenarios(key, phases, found_milestones)
    jv = jv_scenario(root)
    return {
        'note': 'Generated by scripts/monthly_schedule.py. Do not edit by hand. PRIVATE: loan, funding and JV '
                'figures. Keep out of the public build.',
        'private': True,
        'inputs': {
            'financing': {'file': FINANCING_RECORD, 'sha256': sha256(root / FINANCING_RECORD)},
            'register': {'file': REGISTER, 'sha256': sha256(root / REGISTER), 'reviewed': register['reviewed']},
            'jv_workbook': {'file': JV_WORKBOOK, 'sha256': sha256(root / JV_WORKBOOK)},
            'jv_proposal': {'file': JV_PROPOSAL, 'sha256': sha256(root / JV_PROPOSAL)},
        },
        'method': {
            'balances': 'Each phase uses its adopted loan model. Interest is 1/12 of the annual rate on the previous '
                        'month-end balance while it is positive. Closings repay the loan at the release price, less the '
                        'share the workbook withholds.',
            'batch': 'A batch is one month\'s closings in the workbook. The workbooks draw home construction for the '
                     'whole phase by a monthly completion percentage, so a batch is taken to draw its share of homes '
                     '(homes in the batch ÷ homes in the phase) of every month\'s construction draw.',
            'delay': 'Delaying a batch moves its closings and its share of the construction draws later by the same '
                     'number of months, and recalculates interest and balances. Land, site work, soft costs and the '
                     'bank fee stay in their workbook months. A delay that runs past the workbook\'s last month adds '
                     'no supervision, insurance or other monthly costs.',
            'start': 'Delaying the start of work keeps the land closing in its workbook month and moves every later '
                     'draw and closing the same number of months later. The loan carries the land through the wait, '
                     'and only interest is added for it. In the JV, the land purchase stays and development and every '
                     'batch move.',
            'follow_up': 'Who follows up on an item is its follow_up_by entry in scripts/data/permit-register.json, '
                         'blank until someone is named.',
            'dates': 'Planned months come from the adopted models. Actual dates are recorded only from a verified '
                     'register entry; none exists yet.',
        },
        'groups': GROUPS,
        'phases': phases,
        'milestones': found_milestones,
        'checks': [pui_check(register, phases['phase1'], jv), phase2_start_check(register, phases['phase2'])],
        'jv': jv,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded schedule is out of date')
    args = parser.parse_args()
    record = build()
    target = ROOT / RECORD
    text = json.dumps(record, indent=1, ensure_ascii=False) + '\n'
    if args.check:
        if not target.exists() or target.read_text(encoding='utf-8') != text:
            raise SystemExit(f'{RECORD} is out of date. Review the change and regenerate.')
    else:
        target.write_text(text, encoding='utf-8', newline='\n')
    for key, phase in record['phases'].items():
        peak = phase['events']['peak']
        print(f"{key}: adopted balances reproduced for {len(phase['months'])} months; "
              f"loan peak ${peak['amount']:,.2f} in {peak['month']}")
    for key, case in record['jv']['cases'].items():
        peak = case['events']['peak']
        print(f"JV {key}: developer peak ${peak['amount']:,.2f} in {peak['month']}")
    for check in record['checks']:
        print(f"{check['id']}: {check['result']}")


if __name__ == '__main__':
    main()
