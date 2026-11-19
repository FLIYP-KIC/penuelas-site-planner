const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/loans.js'), 'utf8'), context);
const { loanSummary, monthLabel, dollars, millions, loanPanelHtml, loanSummaryLine, loanSummaryText, loanBarTitle,
  percent, homeEconomics, homeEconomicsHtml } = context;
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

const homes = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../scripts/data/home-economics.json'), 'utf8'));

test('percentages keep the digits they need', () => {
  assert.equal(percent(0.0125, 2), '1.25%');
  assert.equal(percent(0.134462), '13.4%');
  assert.equal(percent(0.1), '10%');
  assert.equal(percent(1, 0), '100%');
});

test('each phase per home adds up: sale less commission less cost is the profit', () => {
  for (const phase of [1, 2]) {
    const e = homeEconomics(homes, phase);
    const groups = e.groups.reduce((sum, g) => sum + g.total, 0);
    assert.equal(groups, e.cost);
    assert.equal(e.sale - e.commission.shown - e.cost, e.profit);
    assert.ok(e.groups.every((g) => g.items.every((item) => item.shown > 0)));
  }
  assert.deepEqual([homeEconomics(homes, 1).profit, homeEconomics(homes, 2).profit], [70026, 105318]);
});

test('the Phase 1 lot card leads with TIPS and shows the bank’s workbook figures', () => {
  const html = homeEconomicsHtml(homes, 190, 1, 250000);
  for (const group of homeEconomics(homes, 1).groups) {
    assert.ok(html.includes('<td>' + group.name + '</td><td>' + dollars(group.total) + '</td>'), group.name);
    for (const item of group.items) assert.ok(html.includes('<td>' + item.name + '</td>'), item.name);
  }
  assert.match(html, /Sale price<\/td><td>\$250,000/);
  assert.ok(html.includes('<span class="lotMoneyHeadline">Sells for $250,000 · profit $70,026 (28%)</span></summary>'));
  assert.match(html, /Real estate commission \(1\.25%\)<\/td><td>−\$3,125/);
  assert.match(html, /Total cost<\/td><td>\$176,849/);
  assert.match(html, /Profit<\/td><td>\$70,026 · 28%/);
  assert.match(html, /<\/table><p class="noteText">Owner's TIPS build estimate, November 19, 2026\. TIPS approval is still being sought\.<\/p>/);
  assert.ok(html.includes('At the loan workbook’s $135,000 build budget, which the bank’s loan model uses: '
    + 'cost <b>$213,259</b> and profit <b>$33,616</b> per home (13.4%).'));
  assert.match(html, /Lot 190 is one of Phase 1's 27 homes \(lots 181–207\)/);
  assert.doesNotMatch(html, /scenario price/);
});

test('Phase 2 shows no commission row, and a Money tab price change is noted, not applied', () => {
  const html = homeEconomicsHtml(homes, 12, 2, 302500);
  assert.doesNotMatch(html, /Real estate commission/);
  assert.doesNotMatch(html, /TIPS|bank’s loan model uses/);
  assert.match(html, /<\/table><p class="noteText">The Phase 2 loan workbook, adopted model\.<\/p>/);
  assert.match(html, /Profit<\/td><td>\$105,318 · 38\.3%/);
  assert.match(html, /The Money tab's scenario price is \$302,500\. This breakdown uses the sale price shown above\./);
  assert.match(html, /adds its 1\.5% sales commissions/);
});
