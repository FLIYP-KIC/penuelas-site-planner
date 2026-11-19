const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper files the way the browser does.
const context = vm.createContext({});
['../src/sewer.js', '../src/aligned-report.js'].forEach((file) => {
  vm.runInContext(fs.readFileSync(path.resolve(__dirname, file), 'utf8'), context);
});
const { alignedSummaryHtml, siteEstimateSection, siteEstimateMoneyHtml, permitTimingRows, permitTimingSection,
  sewerSummaryModel, sewerSection } = context;

const data = (name) => JSON.parse(fs.readFileSync(path.resolve(__dirname, '../scripts/data', name), 'utf8'));
const ESTIMATE = data('site-estimate.json');
const PERMITS = data('permit-register.json');
const SEWER = data('sewer-network.json');
const BUDGET_FILE = data('financing-workbooks.json').workbooks.phase2.file;
const money = (value) => `$${Math.round(value).toLocaleString('en-US')}`;
const RANGE = ESTIMATE.phase2_range;
const BUDGET = ESTIMATE.comparison;
const ENTITIES = { '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'" };
const text = (html) => html.replace(/<[^>]+>/g, ' ').replace(/&(amp|lt|gt|quot|#39);/g, (m) => ENTITIES[m]).replace(/\s+/g, ' ');

test('the summary gives the Phase 2 site estimate as a range against the workbook budget', () => {
  const html = text(siteEstimateSection(ESTIMATE, BUDGET_FILE));
  assert.ok(html.includes(`${money(RANGE.low)} to ${money(RANGE.high)}`));
  assert.ok(html.includes(`${money(RANGE.low_per_home)} to ${money(RANGE.high_per_home)} per home`));
  assert.ok(html.includes(`${money(BUDGET.workbook_site_budget)} for site improvements (${money(BUDGET.workbook_site_budget_per_home)} per lot)`));
});

test('the range says what it leaves out right beside the figure', () => {
  const html = text(siteEstimateSection(ESTIMATE, BUDGET_FILE));
  const range = `${money(RANGE.low)} to ${money(RANGE.high)}`;
  const after = html.slice(html.indexOf(range), html.indexOf(range) + 260);
  assert.match(after, /leaves out hauling Phase 2's surplus cut/);
});

test('the budget names its workbook and is not set against the estimate as like for like', () => {
  const html = text(siteEstimateSection(ESTIMATE, BUDGET_FILE));
  assert.ok(html.includes('Cash_Flow_Projection_-_Phase_2_151_units__Dec_2026_start.xlsx'), 'budget source missing');
  assert.match(html, /not yet comparable like for like/);
  assert.doesNotMatch(html, /under budget/i);
});

test('the site estimate is labelled as a screening estimate and not a quote', () => {
  const html = text(siteEstimateSection(ESTIMATE, BUDGET_FILE));
  assert.match(html, /screening estimate/i);
  assert.match(html, /not a contractor quote/i);
  assert.match(html, /CONSTRUCTION COST - SITE \(1\)\.xlsx/);
});

test('the site estimate names what it leaves out', () => {
  const html = text(siteEstimateSection(ESTIMATE, BUDGET_FILE));
  ESTIMATE.not_estimated.forEach((item) => assert.ok(html.includes(item), `missing not-estimated item ${item}`));
  ESTIMATE.unpriced.forEach((item) => assert.ok(html.includes(item), `missing unpriced item ${item}`));
});

test('the Money tab block shows the range and its labels without any input', () => {
  const html = siteEstimateMoneyHtml(ESTIMATE, BUDGET_FILE);
  assert.doesNotMatch(html, /<input/);
  assert.ok(text(html).includes(`${money(RANGE.low)} to ${money(RANGE.high)}`));
  assert.ok(text(html).includes(money(BUDGET.workbook_site_budget)));
  assert.match(text(html), /not a contractor quote/i);
  assert.match(text(html), /leaves out hauling Phase 2's surplus cut/);
  assert.match(text(html), /not yet comparable/);
});

test('permit timing lists only dated items, earliest first', () => {
  const rows = permitTimingRows(PERMITS);
  const dated = PERMITS.items.filter((item) => Object.keys(item.schedule).length);
  assert.equal(rows.length, dated.length);
  const dates = rows.map((row) => row.date);
  assert.deepEqual(dates, [...dates].sort());
});

test('the Phase 1 PUI row says it expires before the schedule ends', () => {
  const row = permitTimingRows(PERMITS).find((r) => r.item.startsWith('Phase 1'));
  assert.equal(row.needed, 'Expires June 22, 2027, per the Permits and endorsements summary memo of April 20, 2025; Phase 1 closings run to December 2027');
});

test('the Phase 2 prerequisites row is needed when Phase 2 work starts', () => {
  const row = permitTimingRows(PERMITS).find((r) => r.item === 'Phase 2 prerequisites');
  assert.equal(row.needed, 'January 2027, when Phase 2 site work starts');
  assert.deepEqual(row.missing, PERMITS.items.find((i) => i.id === 'phase-2-commencement').open);
});

test('every timed row reads as a sentence', () => {
  const row = permitTimingRows(PERMITS).find((r) => r.item.startsWith('Lot registration'));
  assert.equal(row.needed, 'July 2027, when the first closings are due');
});

test('nothing in the register is shown as verified unless it is', () => {
  PERMITS.items.forEach((item) => assert.equal(item.verified, null));
  permitTimingRows(PERMITS).forEach((row) => assert.equal(row.status, 'Not verified'));
  const checked = { ...PERMITS, items: [{ ...PERMITS.items[2], verified: { how: 'agency letter', date: '2027-01-10', by: 'owner' } }] };
  assert.equal(permitTimingRows(checked)[0].status, 'Verified January 10, 2027 (agency letter)');
});

test('the permit footnote follows the data once an item is verified', () => {
  assert.match(text(permitTimingSection(PERMITS)), /None of these items is independently verified/);
  const checked = { ...PERMITS, items: [{ ...PERMITS.items[2], verified: { how: 'agency letter', date: '2027-01-10', by: 'owner' } }, PERMITS.items[4]] };
  const html = text(permitTimingSection(checked));
  assert.match(html, /Rows marked Verified were independently confirmed as shown; the rest are not/);
  assert.doesNotMatch(html, /None of these items is independently verified/);
});

test('an undated schedule range is needed by its first date', () => {
  const register = { ...PERMITS, items: [{ ...PERMITS.items[0], schedule: { phase1_closings: '2027-07 to 2027-12' } }] };
  assert.equal(permitTimingRows(register)[0].needed, 'July 2027, when Phase 1 closings begin');
});

test('a month-only date in the expiry month still counts as running past the expiry', () => {
  const pui = PERMITS.items.find((i) => i.id === 'phase-1-pui');
  const register = { ...PERMITS, items: [{ ...pui, schedule: { expires: '2027-06-22', phase1_last_site_draw: '2027-06' } }] };
  assert.match(permitTimingRows(register)[0].needed, /; Phase 1 site work runs to June 2027$/);
  const earlier = { ...PERMITS, items: [{ ...pui, schedule: { expires: '2027-06-22', phase1_last_site_draw: '2027-05' } }] };
  assert.doesNotMatch(permitTimingRows(earlier)[0].needed, /runs to/);
});

test('register text cannot inject markup into the summary', () => {
  const hostile = { ...PERMITS, items: [{ ...PERMITS.items[0], item: '<img src=x onerror=alert(1)>', open: ['<b>x</b>'] }] };
  const html = permitTimingSection(hostile);
  assert.doesNotMatch(html, /<img src=x/);
  assert.match(html, /&lt;img src=x/);
});

test('the permit section keeps its document-review label and lists undated open items', () => {
  const html = text(permitTimingSection(PERMITS));
  assert.match(html, /document review of November 19, 2026/i);
  assert.match(html, /None of these items is independently verified/);
  PERMITS.items.filter((item) => !Object.keys(item.schedule).length)
    .forEach((item) => assert.ok(html.includes(item.item), `missing undated item ${item.item}`));
});

test('the sewer section gives sheet 17 counts, its date and that it is not field verified', () => {
  const model = sewerSummaryModel(SEWER);
  const html = text(sewerSection(model));
  assert.match(html, /48 manholes and 48 runs/);
  assert.match(html, /13 runs are marked for the engineer's review/);
  assert.match(html, /February 2014/);
  assert.match(html, /not field verified/i);
});

test('the summary shows the whole north-up plan instead of cropping it', () => {
  const html = alignedSummaryHtml(minimalModel());
  assert.match(html, /alt="North-up plan of the site with the layers shown in the viewer/);
  assert.match(text(html), /Layers as shown in the viewer when this summary was made/);
  assert.doesNotMatch(html, /object-fit:cover/);
});

test('the summary includes the new sections when their data is given', () => {
  const html = text(alignedSummaryHtml(minimalModel({ siteEstimate: ESTIMATE, siteBudgetFile: BUDGET_FILE, permits: PERMITS, sewer: sewerSummaryModel(SEWER) })));
  assert.match(html, /Phase 2 site estimate/);
  assert.ok(html.includes(BUDGET_FILE.split('/').pop()), 'the summary passes the budget source through');
  assert.match(html, /Permit timing/);
  assert.match(html, /Sanitary sewer/);
});

test('the accuracy section says how far the plan image can be trusted', () => {
  const html = text(alignedSummaryHtml(minimalModel()));
  assert.match(html, /The plan is north-up: up is true north/);
  assert.match(html, /within 0\.04%/);
});

test('the printed money table names its editable inputs and the source of each phase', () => {
  const html = alignedSummaryHtml(minimalModel());
  const source = text(html.slice(html.indexOf('<h2>Money</h2>'), html.indexOf('<table>', html.indexOf('<h2>Money</h2>'))));
  assert.match(source, /current inputs in the Money tab/);
  assert.match(source, /Phase 1 defaults come from the October 2025 one-pager and the owner's TIPS build estimate/);
  assert.match(source, /Phase 2 defaults come from the 151-home cash-flow workbook/);
});

test('the summary still never calls the phase-block figure a loan requirement', () => {
  const html = text(alignedSummaryHtml(minimalModel({ siteEstimate: ESTIMATE, permits: PERMITS, sewer: sewerSummaryModel(SEWER) })));
  assert.match(html, /not a loan or equity requirement/);
});

function minimalModel(overrides = {}) {
  return {
    generatedOn: 'November 19, 2026',
    image: 'data:image/jpeg;base64,AAAA',
    parcelAreaM2: 152470,
    phases: [{ phase: 1, lots: 27, recoveredM2: 11338.21 }, { phase: 2, lots: 151, recoveredM2: 56103.72 }],
    registration: { checkRmsCm: 4.6, checkPoints: 49 },
    homes: { placed: 178, orientationReview: [], frontAllowanceM: 3.5, laneWidthM: 3, sideClearanceUnder1m: [],
      access: { clear: 178, review: [], full_width_conflict: [], skewed_at_lot_line: [] } },
    engineerConfirm: [],
    earthwork: { status: 'pending', lots: [], totals_m3: null },
    money: { rows: [], total: { sales: '$0', costs: '$0', profit: '$0' }, peak: '$24.7M' },
    lots: [],
    ...overrides,
  };
}
