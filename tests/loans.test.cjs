const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/loans.js'), 'utf8'), context);
const { loanSummary, monthLabel, dollars, millions, loanPanelHtml, loanSummaryLine, loanSummaryText, loanBarTitle } = context;
const record = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../scripts/data/financing-workbooks.json'), 'utf8'));

test('month labels read as the workbook months', () => {
  assert.equal(monthLabel('2027-06'), 'Jun 2027');
  assert.equal(monthLabel('2027-09'), 'Sep 2027');
  assert.equal(monthLabel('2026-12'), 'Dec 2026');
});

test('money formats', () => {
  assert.equal(dollars(9643087), '$9,643,087');
  assert.equal(dollars(6341620.69), '$6,341,621');
  assert.equal(millions(9643087), '$9.64M');
});

test('the summary shows each phase at its adopted loan peak', () => {
  const summary = loanSummary(record);
  assert.deepEqual(JSON.parse(JSON.stringify(summary.phases.map((p) => [p.phase, p.homes, p.peak, p.month]))),
    [[1, 27, 3698527.13, '2027-06'], [2, 151, 6341620.69, '2027-09']]);
});

test('both loans at once, with the existing site work counted once in equity', () => {
  const summary = loanSummary(record);
  assert.equal(summary.both.amount, 9643087);
  assert.equal(summary.both.month, '2027-06');
  assert.equal(summary.equity, 5947395);
  assert.equal(summary.decidedThrough, '2026-11-19');
});

test('the combined peak comes before any closing, so sale-price scenarios cannot move it', () => {
  assert.equal(loanSummary(record).both.beforeAnyClosing, true);
});

test('the panel, summary line and bar hover text carry the adopted figures', () => {
  const summary = loanSummary(record);
  const panel = loanPanelHtml(summary);
  for (const text of ['$3,698,527</b> in Jun 2027', '$6,341,621</b> in Sep 2027', '$9,643,087</b> in Jun 2027, before any home closes',
                      '$5,947,395', 'decisions through Nov 19, 2026']) {
    assert.ok(panel.includes(text), text);
  }
  assert.equal(loanSummaryLine(summary),
    '<b>Loan peaks (monthly workbooks):</b> Phase 1 $3,698,527 (Jun 2027) · Phase 2 $6,341,621 (Sep 2027) · both loans at once $9,643,087 (Jun 2027).');
  assert.equal(loanSummaryText(summary),
    'Loan peaks from the monthly workbooks: Phase 1 $3,698,527 (Jun 2027) · Phase 2 $6,341,621 (Sep 2027) · both loans at once $9,643,087 (Jun 2027).');
  assert.match(loanBarTitle(summary), /^Most owed on the two phase loans at once, Jun 2027, .* price scenarios do not change it\.$/);
});
