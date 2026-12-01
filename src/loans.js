/* Loan figures from the reconciled monthly workbooks. No DOM or THREE access, so tests/loans.test.cjs can run them in Node.
   The record is scripts/data/financing-workbooks.json, written by scripts/financing_workbooks.py. */

const MONTH_NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2027-06" → "Jun 2027". */
function monthLabel(yearMonth) {
  const parts = yearMonth.split('-');
  return MONTH_NAMES[parseInt(parts[1], 10) - 1] + ' ' + parts[0];
}

/** "2026-11-19" → "Nov 19, 2026". */
function dateLabel(isoDate) {
  const parts = isoDate.split('-');
  return MONTH_NAMES[parseInt(parts[1], 10) - 1] + ' ' + parseInt(parts[2], 10) + ', ' + parts[0];
}

/** Whole dollars with thousands separators, e.g. "$9,643,087". */
function dollars(amount) {
  return '$' + Math.round(amount).toLocaleString('en-US');
}

/** Millions to two decimals for tight spaces, e.g. "$9.64M". */
function millions(amount) {
  return '$' + (amount / 1e6).toFixed(2) + 'M';
}

/**
 * The adopted loan figures for the Money tab.
 * Each phase's peak uses its adopted model; "both" is the most owed on the two separate loans at once.
 * @param {object} record parsed financing-workbooks.json
 */
function loanSummary(record) {
  const phases = ['phase1', 'phase2'].map(function (key, i) {
    const book = record.workbooks[key];
    const adopted = book.scenarios.find(function (s) { return s.id === 'adopted'; });
    return { phase: i + 1, homes: book.units, peak: adopted.peak.amount, month: adopted.peak.month,
             firstClosing: book.first_closing };
  });
  const both = record.combined.loans_outstanding_peak_adopted;
  const decided = [record.combined.decisions].concat(['phase1', 'phase2'].map(function (key) {
    return record.workbooks[key].decisions;
  })).reduce(function (all, list) { return all.concat(list); }, []).map(function (d) { return d.date; }).sort();
  return {
    phases: phases,
    both: { amount: both.amount, month: both.month,
            beforeAnyClosing: phases.every(function (p) { return both.month < p.firstClosing; }) },
    equity: record.combined.equity,
    decidedThrough: decided[decided.length - 1],
  };
}

/** The Money tab's loan block. */
function loanPanelHtml(summary) {
  const rows = summary.phases.map(function (p) {
    return 'Phase ' + p.phase + ' · ' + p.homes + ' homes: <b>' + dollars(p.peak) + '</b> in ' + monthLabel(p.month) + '<br>';
  }).join('');
  return '<b>Loan peaks · monthly workbooks</b><br>' + rows
    + 'Both loans at once: <b>' + dollars(summary.both.amount) + '</b> in ' + monthLabel(summary.both.month)
    + (summary.both.beforeAnyClosing ? ', before any home closes' : '') + '<br>'
    + 'Equity, existing site work counted once: ' + dollars(summary.equity) + '<br>'
    + '<span class="noteText">Rebuilt month by month from the Phase 1 and Phase 2 loan workbooks, with decisions through '
    + dateLabel(summary.decidedThrough) + '. The inputs above do not change these figures.</span>';
}

/** The same line as plain text, for reports that escape their values. */
function loanSummaryText(summary) {
  return 'Loan peaks from the monthly workbooks: '
    + summary.phases.map(function (p) {
      return 'Phase ' + p.phase + ' ' + dollars(p.peak) + ' (' + monthLabel(p.month) + ')';
    }).join(' · ')
    + ' · both loans at once ' + dollars(summary.both.amount) + ' (' + monthLabel(summary.both.month) + ').';
}

/** One line for the printed summary. */
function loanSummaryLine(summary) {
  return '<b>Loan peaks (monthly workbooks):</b> '
    + summary.phases.map(function (p) {
      return 'Phase ' + p.phase + ' ' + dollars(p.peak) + ' (' + monthLabel(p.month) + ')';
    }).join(' · ')
    + ' · both loans at once ' + dollars(summary.both.amount) + ' (' + monthLabel(summary.both.month) + ').';
}

/** Hover text for the bottom bar's loan figure. */
function loanBarTitle(summary) {
  return 'Most owed on the two phase loans at once, ' + monthLabel(summary.both.month)
    + ', from the monthly loan workbooks.'
    + (summary.both.beforeAnyClosing ? ' It comes before any home closes, so price scenarios do not change it.' : '');
}

/* --- Cost, sale and profit per home, for the lot card. The record is scripts/data/home-economics.json,
   written by scripts/home_economics.py from the same adopted models. */

/** A share as a percentage, e.g. 0.0125 → "1.25%" and 0.134462 → "13.4%". */
function percent(share, digits) {
  return (100 * share).toFixed(digits === undefined ? 1 : digits).replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, '') + '%';
}

/**
 * One phase's per-home figures, grouped as the lot card shows them. Lines the model doesn't spend on are left out.
 * @param {object} record parsed home-economics.json
 * @param {number} phase 1 or 2
 */
function homeEconomics(record, phase) {
  const p = record.phases[String(phase)];
  const groups = record.groups.map(function (name) {
    const items = p.items.filter(function (item) { return item.group === name && item.shown !== 0; });
    return { name: name, items: items, total: items.reduce(function (sum, item) { return sum + item.shown; }, 0) };
  }).filter(function (group) { return group.items.length; });
  return { phase: phase, homes: p.homes, lots: p.lots, sale: p.sale_price, commission: p.commission, groups: groups,
           cost: p.cost_shown, profit: p.profit_shown, margin: p.margin_on_price, notes: p.notes,
           basis: p.basis || null, alternative: p.alternative || null };
}

/** The lot card's "Cost and profit per home" section. moneyPrice is the Money tab's current price for the phase. */
function homeEconomicsHtml(record, lot, phase, moneyPrice) {
  const e = homeEconomics(record, phase);
  const row = function (label, amount, kind) {
    return '<tr class="' + kind + '"><td>' + label + '</td><td>' + amount + '</td></tr>';
  };
  let rows = row('Sale price', dollars(e.sale), 'lotMoneySale');
  if (e.commission.shown) rows += row('Real estate commission (' + percent(e.commission.share, 2) + ')', '−' + dollars(e.commission.shown), 'lotMoneyItem');
  e.groups.forEach(function (group) {
    rows += row(group.name, dollars(group.total), 'lotMoneyGroup');
    group.items.forEach(function (item) { rows += row(item.name, dollars(item.shown), 'lotMoneyItem'); });
  });
  rows += row('Total cost', dollars(e.cost), 'lotMoneyTotal') + row('Profit', dollars(e.profit) + ' · ' + percent(e.margin), 'lotMoneyProfit');
  const { basis, alternative } = e;
  const basisNote = basis ? '<p class="noteText">' + basis.source + '</p>' : '';
  const alternativeNote = alternative ? '<p class="noteText">At ' + alternative.label
    + ': cost <b>' + dollars(alternative.cost_shown) + '</b> and profit <b>' + dollars(alternative.profit_shown)
    + '</b> per home (' + percent(alternative.margin_on_price) + ').</p>' : '';
  const scenario = moneyPrice && Math.round(moneyPrice) !== Math.round(e.sale)
    ? '<p class="noteText">The Money tab\'s scenario price is ' + dollars(moneyPrice) + '. This breakdown uses the sale price shown above.</p>' : '';
  return '<details class="lotMoney" open><summary>Cost and profit per home <span class="lotMoneyHeadline">Sells for '
    + dollars(e.sale) + ' · profit ' + dollars(e.profit) + ' (' + percent(e.margin) + ')</span></summary>'
    + '<table class="lotMoneyTable">' + rows + '</table>' + basisNote + alternativeNote + scenario
    + '<p class="noteText">Lot ' + lot + ' is one of Phase ' + e.phase + '\'s ' + e.homes + ' homes (lots ' + e.lots[0] + '–' + e.lots[1]
    + '). These planning estimates give each home an equal share of the phase\'s modeled costs.</p>'
    + '<details><summary>How this is worked out</summary>' + e.notes.map(function (note) { return '<p class="noteText">' + note + '</p>'; }).join('')
    + '</details></details>';
}

/* --- Monthly schedule for the Money tab (expansion step 4). The record is scripts/data/monthly-schedule.json,
   written by scripts/monthly_schedule.py. PRIVATE: loan, funding and JV figures, never for the public build.
   scheduleRoll, scheduleDelay, jvRoll and jvDelay repeat the script's steps in the same order, so a delay
   worked out here matches the delays the script records. */

const SCHEDULE_FLOOR = 0.005;
const SCHEDULE_COLORS = { drawn: '#56736a', adopted: '#3987e5', delayed: '#d95926' };
const SCHEDULE_DELAYS = [1, 2, 3, 4, 5, 6];

function scheduleEscape(value) {
  return String(value).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
  });
}

/** "2027-07" plus 3 → "2027-10". */
function addMonths(month, count) {
  const parts = month.split('-');
  const total = parseInt(parts[0], 10) * 12 + parseInt(parts[1], 10) - 1 + count;
  return String(Math.floor(total / 12)).padStart(4, '0') + '-' + String(total % 12 + 1).padStart(2, '0');
}

/** Signed whole dollars, e.g. "−$92,737". */
function signedDollars(amount) {
  return (Math.round(amount) < 0 ? '−' : '') + dollars(Math.abs(amount));
}

/** Compact axis dollars: "$0", "$500K", "$2M", "$2.5M". */
function axisDollars(amount) {
  if (!amount) return '$0';
  if (amount >= 1e6) return '$' + String(+(amount / 1e6).toFixed(1)) + 'M';
  return '$' + String(Math.round(amount / 1e3)) + 'K';
}

function lastAbove(values, floor) {
  for (let i = values.length - 1; i >= 0; i--) if (values[i] > floor) return i;
  return -1;
}

/** Month-end loan balances, as roll() in scripts/monthly_schedule.py. */
function scheduleRoll(other, construction, closings, rate, releasePrice, withheldShare) {
  let balance = 0;
  return other.map(function (_, m) {
    const interest = m && balance > 0 ? balance * rate / 12 : 0;
    const drawn = interest + other[m] + construction[m];
    const receipts = closings[m] * releasePrice;
    const repaid = receipts * (1 - withheldShare);
    balance += drawn - repaid;
    return { interest: interest, drawn: drawn, receipts: receipts, repaid: repaid, balance: balance };
  });
}

/** The dates and totals a delay can move, as events() in the script. */
function scheduleEvents(months, construction, closings, rolled) {
  let peak = 0, repaid = -1, interest = 0;
  rolled.forEach(function (r, i) {
    if (r.balance > rolled[peak].balance) peak = i;
    if (repaid < 0 && i && r.balance <= 0) repaid = i;
    interest += r.interest;
  });
  const closed = closings.map(function (n, i) { return n ? i : -1; }).filter(function (i) { return i >= 0; });
  return {
    last_construction_draw: months[lastAbove(construction, SCHEDULE_FLOOR)],
    first_closing: months[closed[0]], last_closing: months[closed[closed.length - 1]],
    loan_repaid: repaid >= 0 ? months[repaid] : null,
    peak: { amount: rolled[peak].balance, month: months[peak] },
    interest: interest, end_position: -rolled[rolled.length - 1].balance,
  };
}

/**
 * One phase with one batch of closings, and its share of every month's construction draw, moved `count`
 * months later, as delayed() in the script. A count of 0 gives the adopted model.
 */
function scheduleDelay(phase, batchMonth, count) {
  const calc = phase.calc;
  const i = calc.months.indexOf(batchMonth);
  if (i < 0 || !calc.closings[i]) throw new Error('No batch closes in ' + batchMonth);
  const homes = calc.closings[i];
  const length = Math.max(calc.months.length, i + count + 1, lastAbove(calc.construction, SCHEDULE_FLOOR) + count + 1);
  const months = calc.months.slice(), other = calc.other.slice(), base = calc.construction.slice(), closings = calc.closings.slice();
  while (months.length < length) {
    months.push(addMonths(calc.months[calc.months.length - 1], months.length - calc.months.length + 1));
    other.push(0); base.push(0); closings.push(0);
  }
  const part = base.map(function (c) { return c * homes / phase.homes; });
  const construction = base.map(function (c, m) { return c - part[m] + (m >= count ? part[m - count] : 0); });
  closings[i] -= homes;
  closings[i + count] += homes;
  const rolled = scheduleRoll(other, construction, closings, calc.rate, calc.release_price, calc.withheld_share);
  return { months: months, construction: construction, closings: closings, rolled: rolled,
           events: scheduleEvents(months, construction, closings, rolled) };
}

/** The JV Developer's cash month by month, as jv_roll() in the script. */
function jvRoll(calc, build, starts) {
  starts = (starts || calc.starts).slice();
  const length = Math.max(calc.months.length, lastAbove(starts, 0) + build + 1);
  const months = calc.months.slice();
  while (months.length < length) months.push(addMonths(calc.months[calc.months.length - 1], months.length - calc.months.length + 1));
  while (starts.length < length) starts.push(0);
  let position = 0;
  const rows = [];
  for (let t = 0; t < length; t++) {
    let building = 0;
    for (let s = Math.max(0, t - build + 1); s <= t; s++) building += starts[s];
    const closed = t >= build ? starts[t - build] : 0;
    const out = { land: t === 0 ? calc.land : 0, development: (calc.development_share[t] || 0) * calc.development,
                  construction: building * calc.builder_price / build, closing: closed * calc.closing_cost,
                  builder_share: closed * calc.builder_share };
    const spent = 0 + out.land + out.development + out.construction + out.closing + out.builder_share;
    const sales = closed * calc.sale_price;
    const net = sales - spent;
    position += net;
    rows.push({ month: months[t], starts: starts[t], building: building, closings: closed, out: out, spent: spent,
                sales: sales, net: net, position: position });
  }
  return rows;
}

/** As jv_events() in the script. */
function jvEvents(rows) {
  let low = 0;
  rows.forEach(function (r, t) { if (r.position < rows[low].position) low = t; });
  const closed = rows.filter(function (r) { return r.closings; }).map(function (r) { return r.month; });
  const built = rows.filter(function (r) { return r.out.construction > SCHEDULE_FLOOR; }).map(function (r) { return r.month; });
  return { peak: { amount: -rows[low].position, month: rows[low].month }, last_construction_draw: built[built.length - 1],
           first_closing: closed[0], last_closing: closed[closed.length - 1], profit: rows[rows.length - 1].position };
}

/** The JV with one batch's start moved `count` months later, at a build time of `build` months. */
function jvDelay(jv, build, batchMonth, count) {
  const calc = jv.calc;
  const start = calc.months.indexOf(batchMonth);
  if (start < 0 || !calc.starts[start]) throw new Error('No JV batch starts in ' + batchMonth);
  const starts = calc.starts.concat(new Array(count).fill(0));
  const homes = starts[start];
  starts[start] -= homes;
  starts[start + count] += homes;
  const rows = jvRoll(calc, build, starts);
  return { rows: rows, events: jvEvents(rows) };
}

/** Dates that move with the start of work but are not recalculated, as SHIFTED_EVENTS in the script. */
const SCHEDULE_SHIFTED = ['work_starts', 'last_site_draw', 'cfse_first_draw'];

function schedulePad(values, count) {
  return values.slice(0, 1).concat(new Array(count).fill(0), values.slice(1));
}

/**
 * One phase with its land closing kept in its month and every later draw and closing moved `count` months
 * later, as start_delayed() in the script. The loan carries the land through the wait.
 */
function scheduleStartDelay(phase, count) {
  const calc = phase.calc;
  const months = calc.months.slice();
  for (let k = 0; k < count; k++) months.push(addMonths(calc.months[calc.months.length - 1], k + 1));
  const construction = schedulePad(calc.construction, count), closings = schedulePad(calc.closings, count);
  const rolled = scheduleRoll(schedulePad(calc.other, count), construction, closings, calc.rate, calc.release_price, calc.withheld_share);
  const events = scheduleEvents(months, construction, closings, rolled);
  SCHEDULE_SHIFTED.forEach(function (name) { if (phase.events[name]) events[name] = addMonths(phase.events[name], count); });
  return { months: months, construction: construction, closings: closings, rolled: rolled, events: events };
}

/** The JV with the land purchase held and development and every batch start moved `count` months later. */
function jvStartDelay(jv, build, count) {
  const calc = jv.calc;
  const rows = jvRoll(Object.assign({}, calc, { development_share: schedulePad(calc.development_share, count) }), build,
                      schedulePad(calc.starts, count));
  return { rows: rows, events: jvEvents(rows) };
}

/** Each tied milestone's planned month for a set of phase events, as planned_months() in the script. */
function schedulePlanned(record, eventsByPhase) {
  const planned = {};
  record.milestones.forEach(function (m) {
    if (!m.tied_to.length) return;
    planned[m.id] = m.tied_to.map(function (t) { return String(eventsByPhase[t.phase][t.event]).split(' to ')[0]; }).sort()[0];
  });
  return planned;
}

/** Align both loans by calendar month. Cash after repayment does not reduce the other loan. */
function scheduleCombinedMonths(first, second) {
  const phases = [first, second].map(rows => new Map(rows.map(row => [row.month, row.balance])));
  const months = [...new Set(phases.flatMap(phase => [...phase.keys()]))].sort();
  return months.map(month => {
    const amounts = phases.map(phase => Math.max(phase.get(month) ?? 0, 0));
    return {month, amounts: [...amounts, amounts[0] + amounts[1]]};
  });
}

/** The most owed on both loans at once, with the other phase on its adopted schedule. */
function scheduleBothLoans(record, view, months, balances) {
  const adjusted = months.map((month,i) => ({month, balance:balances[i]}));
  const other = record.phases[view === 'phase1' ? 'phase2' : 'phase1'].months;
  const peak = scheduleCombinedMonths(adjusted,other).reduce((best,row) => row.amounts[2] > best.amounts[2] ? row : best);
  return {amount:peak.amounts[2], month:peak.month};
}

/**
 * A phase or the JV, without and with the chosen delay, as rows of {month, spent, closings, balance}.
 * For the JV, balance is the Developer's funding outstanding (minus its cash position).
 * `planned` gives each tied milestone's needed-by month under the delay.
 * @param {{view:string, batch:string, delay:number, build:number}} state batch is '', 'start' or a batch's month
 */
function scheduleSeries(record, state) {
  const delay = state.batch ? state.delay : 0, start = state.batch === 'start';
  const adoptedEvents = { phase1: record.phases.phase1.events, phase2: record.phases.phase2.events };
  if (state.view === 'jv') {
    const base = jvRoll(record.jv.calc, state.build), baseEvents = jvEvents(base);
    const moved = !delay ? { rows: base, events: baseEvents }
      : start ? jvStartDelay(record.jv, state.build, delay) : jvDelay(record.jv, state.build, state.batch, delay);
    const row = function (r) { return { month: r.month, spent: r.spent, closings: r.closings, balance: -r.position }; };
    // The JV is a separate case, so the permit milestones keep the bank schedule's months.
    return { kind: 'jv', base: base.map(row), moved: moved.rows.map(row), baseEvents: baseEvents, events: moved.events,
             delay: delay, start: start, planned: schedulePlanned(record, adoptedEvents) };
  }
  const phase = record.phases[state.view];
  const adopted = scheduleDelay(phase, phase.batches[0].month, 0);
  const moved = !delay ? adopted : start ? scheduleStartDelay(phase, delay) : scheduleDelay(phase, state.batch, delay);
  const events = Object.assign({}, phase.events, moved.events);
  const scenario = Object.assign({}, adoptedEvents);
  scenario[state.view] = events;
  // The baseline rows come straight from the record, so the adopted figures shown are the recorded ones.
  const base = phase.months.map(function (r) { return { month: r.month, spent: r.drawn, closings: r.closings, balance: r.balance }; });
  const rows = moved.months.map(function (month, m) {
    return { month: month, spent: moved.rolled[m].drawn, closings: moved.closings[m], balance: moved.rolled[m].balance };
  });
  const both = function (run) { return scheduleBothLoans(record, state.view, run.months, run.rolled.map(function (r) { return r.balance; })); };
  return { kind: 'loan', base: base, moved: delay ? rows : base, baseEvents: Object.assign({}, phase.events, adopted.events),
           events: events, delay: delay, start: start, planned: schedulePlanned(record, scenario),
           bothBase: both(adopted), both: both(moved) };
}

/** Milestones for a view. The JV builds the 27 Phase 1 homes. */
function scheduleMilestones(record, view) {
  const phase = view === 'phase2' ? 'phase2' : 'phase1';
  return record.milestones.filter(function (m) { return m.phase === phase || m.phase === 'both'; });
}

/** Planned months that still need a follow-up, for the chart's Permits row: {month: [item, …]}. `planned` moves them. */
function scheduleFlags(record, view, planned) {
  const flags = {};
  scheduleMilestones(record, view).forEach(function (m) {
    const month = planned && planned[m.id] ? planned[m.id] : m.planned_month;
    if (month && m.follow_up_needed) (flags[month] = flags[month] || []).push(m.item);
  });
  return flags;
}

function changeText(amount) {
  return Math.round(amount) ? ' (' + (amount > 0 ? '+' : '−') + dollars(Math.abs(amount)) + ')' : ' (no change)';
}

/** Plain-language lines for what a delay changes, including the milestones and timing checks it moves. */
function scheduleMoves(record, state, series) {
  if (!series.delay) return [];
  const a = series.baseEvents, b = series.events, lines = [];
  if (series.start && series.kind === 'jv') {
    const months = record.jv.calc.months;
    lines.push('Development and every batch start ' + series.delay + (series.delay === 1 ? ' month' : ' months') + ' later, from '
      + monthLabel(addMonths(months[1], series.delay)) + '. The land purchase stays in ' + monthLabel(months[0]) + '.');
  } else if (series.start) {
    lines.push('Work starts in ' + monthLabel(b.work_starts) + ' instead of ' + monthLabel(a.work_starts) + '. The land closing stays in '
      + monthLabel(record.phases[state.view].calc.months[0]) + ', so the loan carries the land through the wait.');
  }
  lines.push((series.kind === 'jv' ? 'Developer funding peak' : 'Loan peak') + ': <b>' + dollars(b.peak.amount) + '</b> in '
    + monthLabel(b.peak.month) + ', against ' + dollars(a.peak.amount) + ' in ' + monthLabel(a.peak.month)
    + changeText(b.peak.amount - a.peak.amount) + '.');
  if (series.kind === 'loan') {
    lines.push('Both loans at once: <b>' + dollars(series.both.amount) + '</b> in ' + monthLabel(series.both.month) + ', against '
      + dollars(series.bothBase.amount) + ' in ' + monthLabel(series.bothBase.month) + changeText(series.both.amount - series.bothBase.amount) + '.');
    lines.push('Interest: ' + dollars(b.interest) + ' against ' + dollars(a.interest) + changeText(b.interest - a.interest)
      + '. Extra interest comes off profit.');
  }
  const moved = function (label, from, to) {
    if (from !== to) lines.push(label + ' moves from ' + (from ? monthLabel(from) : 'none') + ' to ' + (to ? monthLabel(to) : 'none') + '.');
  };
  moved('First closing', a.first_closing, b.first_closing);
  moved('Last closing', a.last_closing, b.last_closing);
  moved('Last home-construction draw', a.last_construction_draw, b.last_construction_draw);
  if (series.kind === 'loan') moved('Loan repaid', a.loan_repaid, b.loan_repaid);
  // A milestone's needed-by month follows its workbook dates. One that both phases need stays put while the other phase still needs it.
  if (series.kind === 'loan') {
    scheduleMilestones(record, state.view).forEach(function (m) {
      if (!m.tied_to.length) return;
      const from = m.planned_month, to = series.planned[m.id];
      const follows = m.tied_to.some(function (t) { return t.phase === state.view && String(a[t.event]) !== String(b[t.event]); });
      if (to !== from) {
        lines.push(scheduleEscape(m.item) + ': now needed by ' + monthLabel(to) + ', not ' + monthLabel(from) + '.'
          + (m.follow_up_needed ? ' <span class="scheduleFlag">⚑ Still open.</span>' : ''));
      } else if (follows) {
        lines.push(scheduleEscape(m.item) + ': still needed by ' + monthLabel(from) + ', for the other phase.');
      }
    });
  }
  const pui = record.checks.find(function (c) { return c.id === 'phase1-pui-expiry'; });
  if (pui && state.view !== 'phase2' && a.last_construction_draw !== b.last_construction_draw) {
    lines.push('<span class="scheduleFlag">⚑ Phase 1 PUI:</span> construction now runs to ' + monthLabel(b.last_construction_draw)
      + ', further past the ' + dateLabel(pui.expires) + ' expiry.');
  }
  if (state.view === 'phase2' && !series.start) {
    lines.push('Phase 2\'s ' + monthLabel(record.phases.phase2.events.work_starts) + ' start and its open prerequisites do not move.');
  }
  return lines;
}

/** The month timeline: each month's draws as columns and the amount owed at month end as lines, on one dollar axis. */
function scheduleChartSvg(series, flags) {
  const shown = series.moved, n = Math.max(series.base.length, shown.length);
  const W = 280, left = 40, right = 4, top = 8, plotH = 104, rowsY = top + plotH;
  const slot = (W - left - right) / n, colW = Math.max(2, Math.min(14, slot * 0.6));
  const owed = function (r) { return Math.max(r.balance, 0); };
  const highest = Math.max.apply(null, series.base.concat(shown).map(function (r) { return Math.max(owed(r), r.spent); })) || 1;
  const power = Math.pow(10, Math.floor(Math.log10(highest / 3)));
  const step = [1, 2, 2.5, 5, 10].map(function (k) { return k * power; }).find(function (s) { return s >= highest / 3; });
  const max = Math.ceil(highest / step) * step;
  const y = function (v) { return top + plotH - v / max * plotH; };
  const x = function (i) { return left + slot * (i + 0.5); };
  const f = function (v) { return v.toFixed(1); };
  let svg = '';
  for (let v = 0; v <= max + step / 2; v += step) {
    svg += '<line x1="' + left + '" x2="' + (W - right) + '" y1="' + f(y(v)) + '" y2="' + f(y(v)) + '" class="scheduleGrid"/>'
      + '<text x="' + (left - 4) + '" y="' + f(y(v) + 3) + '" text-anchor="end">' + axisDollars(v) + '</text>';
  }
  shown.forEach(function (r, i) {
    if (r.spent <= SCHEDULE_FLOOR) return;
    const x0 = x(i) - colW / 2, yTop = y(r.spent), rad = Math.min(2, colW / 2, y(0) - yTop);
    svg += '<path fill="' + SCHEDULE_COLORS.drawn + '" d="M' + f(x0) + ' ' + f(y(0)) + 'V' + f(yTop + rad) + 'Q' + f(x0) + ' ' + f(yTop)
      + ' ' + f(x0 + rad) + ' ' + f(yTop) + 'H' + f(x0 + colW - rad) + 'Q' + f(x0 + colW) + ' ' + f(yTop) + ' ' + f(x0 + colW)
      + ' ' + f(yTop + rad) + 'V' + f(y(0)) + 'Z"/>';
  });
  const line = function (rows, color) {
    return '<polyline fill="none" stroke="' + color + '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" points="'
      + rows.map(function (r, i) { return f(x(i)) + ',' + f(y(owed(r))); }).join(' ') + '"/>';
  };
  svg += line(series.base, SCHEDULE_COLORS.adopted);
  if (series.delay) svg += line(shown, SCHEDULE_COLORS.delayed);
  // Month labels stay inside the plot's width: the first starts at its column, the last ends at the edge,
  // and a label that would touch the one before it is left out (the table lists every month).
  const labelW = 40, every = Math.max(1, Math.ceil((labelW + 6) / slot));
  let labelEnd = -Infinity;
  // Closing counts print as numbers where they fit their month, and otherwise as ticks scaled to the count.
  const most = Math.max.apply(null, shown.map(function (r) { return r.closings; }));
  const countsFit = shown.every(function (r) { return !r.closings || String(r.closings).length * 5.5 + 1 <= slot; });
  shown.forEach(function (r, i) {
    if (i % every === 0) {
      let anchor = 'middle', at = x(i), from = at - labelW / 2;
      if (from < left) { anchor = 'start'; at = left + slot * i; from = at; }
      else if (from + labelW > W - right) { anchor = 'end'; at = W - right; from = at - labelW; }
      if (from >= labelEnd + 2) {
        labelEnd = from + labelW;
        svg += '<text x="' + f(at) + '" y="' + (rowsY + 11) + '" text-anchor="' + anchor + '">' + monthLabel(r.month) + '</text>';
      }
    }
    if (r.closings && countsFit) {
      svg += '<text x="' + f(x(i)) + '" y="' + (rowsY + 25) + '" text-anchor="middle" class="scheduleCount">' + r.closings + '</text>';
    } else if (r.closings) {
      const h = Math.max(2, r.closings / most * 10);
      svg += '<rect class="scheduleTick" x="' + f(x(i) - colW / 2) + '" y="' + f(rowsY + 26 - h) + '" width="' + f(colW) + '" height="' + f(h) + '" rx="1"/>';
    }
    if (flags[r.month]) svg += '<text x="' + f(x(i)) + '" y="' + (rowsY + 39) + '" text-anchor="middle" class="scheduleFlagMark">⚑</text>';
  });
  svg += '<text x="' + (left - 4) + '" y="' + (rowsY + 25) + '" text-anchor="end">Close</text>'
    + '<text x="' + (left - 4) + '" y="' + (rowsY + 39) + '" text-anchor="end">Permits</text>';
  // One hover target per month, covering the plot and both rows below it.
  shown.forEach(function (r, i) {
    const base = series.base[i];
    const tip = monthLabel(r.month) + ' · ' + (series.kind === 'jv' ? 'spent ' : 'drawn ') + dollars(r.spent)
      + (r.closings ? ' · ' + r.closings + ' homes close' : '')
      + ' · ' + (series.kind === 'jv' ? 'Developer funding ' : 'owed ') + dollars(owed(r))
      + (series.delay ? ' (no delay: ' + (base ? dollars(owed(base)) : '$0') + ')' : '')
      + (flags[r.month] ? ' · permit follow-up: ' + flags[r.month].join('; ') : '');
    svg += '<rect x="' + f(left + slot * i) + '" y="' + top + '" width="' + f(slot) + '" height="' + (plotH + 44)
      + '" fill="transparent"><title>' + scheduleEscape(tip) + '</title></rect>';
  });
  const label = (series.kind === 'jv' ? 'Developer funding' : 'Amount owed') + ' by month, peaking at '
    + dollars(series.events.peak.amount) + ' in ' + monthLabel(series.events.peak.month) + '. The month-by-month table lists every value.';
  return '<svg class="scheduleChart" viewBox="0 0 ' + W + ' ' + (rowsY + 46) + '" role="img" aria-label="' + scheduleEscape(label) + '">'
    + svg + '</svg>';
}

function scheduleStatusText(m) {
  if (m.status === 'verified') return 'Verified ' + dateLabel(m.status_date);
  if (m.status === 'owner-reported') return 'Owner-reported ' + dateLabel(m.status_date) + ', not verified';
  return 'Historical document only, not verified';
}

/** One milestone. The follow-up mark sits in the summary line, so it shows even while the item is closed up. */
function scheduleMilestoneHtml(m) {
  const when = m.planned_month ? monthLabel(m.planned_month) : 'No planned month';
  return '<details class="scheduleMilestone"><summary>' + scheduleEscape(m.item) + '<span class="scheduleWhen">' + when
    + (m.needed_for ? ' · ' + scheduleEscape(m.needed_for) : '') + '</span>'
    + (m.follow_up_needed ? '<span class="scheduleFlag">⚑ Follow-up needed</span>' : '<span class="noteText">No open item</span>')
    + '</summary><p><b>Needs:</b> ' + scheduleEscape(m.prerequisite) + '</p>'
    + (m.follow_ups.length ? '<ul class="scheduleList">' + m.follow_ups.map(function (item) {
      return '<li>' + scheduleEscape(item) + '</li>'; }).join('') + '</ul>' : '')
    + '<p class="noteText">Follow-up by: ' + (m.follow_up_by ? scheduleEscape(m.follow_up_by) : 'not yet named') + '<br>'
    + scheduleStatusText(m) + ' · actual date: ' + (m.actual ? dateLabel(m.actual) : 'none recorded') + '<br>Source: '
    + scheduleEscape(m.source.description) + ', ' + scheduleEscape(m.source.date) + '</p></details>';
}

function scheduleChecksHtml(record, view, series) {
  return record.checks.filter(function (c) {
    return c.id === 'phase1-pui-expiry' ? view !== 'phase2' : view === 'phase2';
  }).map(function (c) {
    let finding = scheduleEscape(c.finding);
    if (c.id === 'phase1-pui-expiry' && view === 'jv') {
      finding = 'The JV builds the same 27 Phase 1 homes. At this build time its construction runs to '
        + monthLabel(series.events.last_construction_draw) + ', past the ' + dateLabel(c.expires) + ' expiry.';
    }
    const open = (c.items || []).filter(function (i) { return i.still_open; });
    const who = function (name) { return name ? scheduleEscape(name) : 'not yet named'; };
    return '<div class="scheduleCheck"><b><span class="scheduleFlag">⚑</span> ' + scheduleEscape(c.question) + '</b><br>' + finding
      + (open.length ? '<ul class="scheduleList">' + open.map(function (i) {
        return '<li>' + scheduleEscape(i.item) + ': ' + scheduleEscape(i.open) + ' <span class="noteText">Follow-up: ' + who(i.follow_up_by)
          + '</span></li>'; }).join('') + '</ul>' : '')
      + (c.items ? '' : '<div class="noteText">Follow-up by: ' + who(c.follow_up_by) + '</div>') + '</div>';
  }).join('');
}

function scheduleTableHtml(series, flags) {
  const jv = series.kind === 'jv', delayed = series.delay;
  const shown = function (r) { return jv ? -r.balance : r.balance; };
  const head = '<tr><th>Month</th><th>' + (jv ? 'Spent' : 'Drawn') + '</th><th>Close</th><th>' + (jv ? 'Position' : 'Balance')
    + '</th>' + (delayed ? '<th>Delayed</th>' : '') + '</tr>';
  const rows = series.moved.map(function (r, i) {
    const base = series.base[i];
    return '<tr><td>' + monthLabel(r.month) + (flags[r.month] ? ' <span class="scheduleFlag" title="Permit follow-up">⚑</span>' : '')
      + '</td><td>' + dollars(r.spent) + '</td><td>' + (r.closings || '') + '</td><td>' + (base ? signedDollars(shown(base)) : '')
      + '</td>' + (delayed ? '<td>' + signedDollars(shown(r)) + '</td>' : '') + '</tr>';
  }).join('');
  return '<p class="noteText" hidden>Scroll sideways to see all columns.</p><div class="auditScroll scheduleScroll" role="region" '
    + 'aria-label="Month by month" tabindex="0"><table class="scheduleTable' + (delayed ? ' scheduleTableWide' : '') + '"><thead>' + head + '</thead><tbody>' + rows
    + '</tbody></table></div><p class="noteText">' + (jv
      ? 'Position is the Developer\'s cumulative cash: negative while funding, positive once the homes have repaid it.'
      : 'Balance is the loan at month end. A negative balance is cash left once the loan is repaid.')
    + (delayed ? ' With a delay, Drawn and Close follow the delayed schedule.' : '') + '</p>';
}

/** The figures, chart, checks, milestones and table for the current choice. */
function scheduleResultHtml(record, state) {
  const series = scheduleSeries(record, state), flags = scheduleFlags(record, state.view, series.planned), e = series.baseEvents;
  let head;
  if (series.kind === 'jv') {
    const c = record.jv.cases.workbook.build_months === state.build ? record.jv.cases.workbook : record.jv.cases.proposal;
    head = '<p><b>Draft JV, ' + record.jv.homes + ' homes in ' + record.jv.batches.length + ' batches of '
      + record.jv.batches[0].homes + '.</b> Peak Developer funding <b>' + dollars(e.peak.amount) + '</b> in ' + monthLabel(e.peak.month)
      + ' with a ' + c.label + '. The 3- and 4-month builds differ by ' + dollars(record.jv.peak_difference) + '.</p>'
      + '<p class="noteText">' + scheduleEscape(record.jv.status) + ' ' + scheduleEscape(record.jv.chosen.note) + ' '
      + scheduleEscape(record.jv.funding) + '</p>';
  } else {
    const p = record.phases[state.view];
    head = '<p><b>' + scheduleEscape(p.name) + '.</b> Adopted loan peak <b>' + dollars(e.peak.amount) + '</b> in ' + monthLabel(e.peak.month)
      + '. Homes close ' + monthLabel(e.first_closing) + ' to ' + monthLabel(e.last_closing) + '; the loan is repaid in '
      + monthLabel(e.loan_repaid) + '.</p>';
  }
  const moves = scheduleMoves(record, state, series);
  const key = '<div class="scheduleKey"><span><i style="background:' + SCHEDULE_COLORS.drawn + '"></i>'
    + (series.kind === 'jv' ? 'Spent' : 'Drawn') + ' that month</span><span><i class="scheduleLineKey" style="background:'
    + SCHEDULE_COLORS.adopted + '"></i>' + (series.kind === 'jv' ? 'Developer funding' : 'Owed') + (series.delay ? ', no delay' : '')
    + '</span>' + (series.delay ? '<span><i class="scheduleLineKey" style="background:' + SCHEDULE_COLORS.delayed + '"></i>With the delay</span>' : '')
    + '</div>';
  return head
    + (moves.length ? '<ul class="scheduleMoves" aria-live="polite">' + moves.map(function (l) { return '<li>' + l + '</li>'; }).join('') + '</ul>' : '')
    + key + scheduleChartSvg(series, flags)
    + scheduleChecksHtml(record, state.view, series)
    + '<div class="scheduleSubhead">Permits and evidence</div>'
    + scheduleMilestones(record, state.view).map(scheduleMilestoneHtml).join('')
    + '<details class="scheduleMonths"><summary>Month by month</summary>' + scheduleTableHtml(series, flags) + '</details>';
}

/** The whole Schedule block: view buttons, delay controls and the result area the viewer redraws. */
function scheduleHtml(record, state) {
  const option = function (value, label, selected) {
    return '<option value="' + value + '"' + (selected ? ' selected' : '') + '>' + label + '</option>';
  };
  const jv = state.view === 'jv';
  const batches = jv ? record.jv.batches : record.phases[state.view].batches;
  let html = '<div class="eyebrow">SCHEDULE · PRIVATE</div><div class="scheduleViews" role="group" aria-label="Schedule to show">'
    + [['phase1', 'Phase 1'], ['phase2', 'Phase 2'], ['jv', 'JV draft']].map(function (v) {
      return '<button type="button" class="alt" data-schedule-view="' + v[0] + '" aria-pressed="' + (state.view === v[0]) + '">' + v[1] + '</button>';
    }).join('') + '</div>';
  if (jv) {
    html += '<label class="scheduleField">Build time <select data-schedule="build">' + ['workbook', 'proposal'].map(function (key) {
      const c = record.jv.cases[key];
      return option(c.build_months, scheduleEscape(c.label), state.build === c.build_months);
    }).join('') + '</select></label>';
  }
  const firstWork = jv ? record.jv.calc.months[1] : record.phases[state.view].events.work_starts;
  html += '<div class="scheduleDelay"><label class="scheduleField">Delay <select data-schedule="batch">'
    + option('', jv ? 'Nothing: as drafted' : 'Nothing: adopted schedule', !state.batch)
    + option('start', 'The start of work, ' + monthLabel(firstWork), state.batch === 'start')
    + '<optgroup label="One batch">' + batches.map(function (b) {
      return option(b.month, b.homes + ' homes ' + (jv ? 'starting ' : 'closing ') + monthLabel(b.month), state.batch === b.month);
    }).join('') + '</optgroup></select></label><label class="scheduleField">by <select data-schedule="delay"' + (state.batch ? '' : ' disabled') + '>'
    + SCHEDULE_DELAYS.map(function (n) { return option(n, n + (n === 1 ? ' month' : ' months'), state.delay === n); }).join('')
    + '</select></label></div>';
  return html + '<div data-schedule-result>' + scheduleResultHtml(record, state) + '</div>'
    + '<p class="noteText">' + scheduleEscape(record.method.start) + ' ' + scheduleEscape(record.method.batch) + ' ' + scheduleEscape(record.method.delay)
    + ' The loan peaks above this block do not change.</p>';
}
