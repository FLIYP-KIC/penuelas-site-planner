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
