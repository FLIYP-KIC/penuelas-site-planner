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
