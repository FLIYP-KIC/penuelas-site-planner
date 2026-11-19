const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/aligned-report.js'), 'utf8'), context);
const { alignedSummaryHtml, drivewayNote, earthworkStatusSentence, escapeHtml, homePlacementNote, lotEarthwork,
  lotEarthworkCard, lotEarthworkReadout } = context;

const PENDING = { status: 'pending', lots: [], totals_m3: null };
const READY = {
  status: 'screening_estimate',
  method: 'Grade each lot to the median existing ground under its home.',
  dem: { source: 'USGS 3DEP', resolution_m: 1, retrieved: '2026-11-20' },
  assumptions: ['Pad is flat.'],
  exclusions: ['Streets are excluded.'],
  totals_m3: { phase_1: { cut: 100, fill: 200 }, phase_2: { cut: 1300, fill: 1400 }, site: { cut: 1400, fill: 1600 } },
  lots: [{ lot: 7, pad_elevation_m: 95.2, cut_m3: 12.4, fill_m3: 30.6 }],
};
const HOME = {
  lot: 7, street: 'Calle 1', status: 'placed', front_allowance_m: 3.5, side_clearance_m: 2.26,
  orientation_offset_deg: 0, frontage_review: false,
  access: { status: 'clear', street: 'Calle 1', lane_width_m: 3, on_lot_m: 3.5, lot_line_to_street_m: 6,
    full_carport_width_clear: true, issues: [], notes: [] },
};

function summaryModel(overrides = {}) {
  return {
    generatedOn: 'November 18, 2026',
    image: 'data:image/jpeg;base64,AAAA',
    parcelAreaM2: 152470,
    phases: [{ phase: 1, lots: 27, printedM2: 11337.1, recoveredM2: 11338.21 },
      { phase: 2, lots: 151, printedM2: 56095.36, recoveredM2: 56103.72 }],
    registration: { checkRmsCm: 4.6, checkPoints: 49 },
    homes: { placed: 178, orientationReview: [53], frontAllowanceM: 3.5, laneWidthM: 3, sideClearanceUnder1m: [],
      access: { clear: 178, review: [], full_width_conflict: [53, 54], skewed_at_lot_line: [] } },
    engineerConfirm: ['Lot 33: parcel-line edge prints 30.09 m and measures 34.11 m.'],
    earthwork: PENDING,
    money: { rows: [{ label: 'Phase 1', homes: 27, price: '$250K', sales: '$6.8M', costs: '$5.0M', profit: '$1.8M', margin: '26.0%' }],
      total: { sales: '$6.8M', costs: '$5.0M', profit: '$1.8M' }, peak: '$24.7M' },
    lots: [{ lot: 7, phase: 2, block: 'B', printedM2: 312, recoveredM2: 311.5, street: 'Calle 1', sideClearanceM: 2.26,
      access: HOME.access, review: false }],
    ...overrides,
  };
}

test('a lot has no earthwork figures while the calculation is pending', () => {
  assert.equal(lotEarthwork(PENDING, 7), null);
  assert.match(lotEarthworkCard(PENDING, 7), /not been calculated/);
  assert.doesNotMatch(lotEarthworkCard(PENDING, 7), /m³/);
});

test('a missing or unrecognized earthwork file counts as pending', () => {
  assert.equal(lotEarthwork(undefined, 7), null);
  assert.equal(lotEarthwork({ status: 'draft', lots: READY.lots }, 7), null);
});

test('a calculated lot shows its pad, cut and fill as estimates', () => {
  const card = lotEarthworkCard(READY, 7);
  assert.match(card, /95\.20 m/);
  assert.match(card, /12 m³/);
  assert.match(card, /31 m³/);
  assert.match(card, /screening estimate/i);
});

test('a lot left out of a calculated file stays pending instead of showing zero', () => {
  assert.equal(lotEarthwork(READY, 8), null);
  assert.match(lotEarthworkCard(READY, 8), /not been calculated/);
});

test('the map readout matches the lot card', () => {
  assert.match(lotEarthworkReadout(READY, 7), /Pad EL\. 95\.20 m · Cut ≈ 12 m³ · Fill ≈ 31 m³/);
  assert.match(lotEarthworkReadout(PENDING, 7), /not calculated/);
});

test('a clear driveway reports its street and the lane that was checked', () => {
  const note = drivewayNote(HOME);
  assert.match(note, /reaches Calle 1/);
  assert.match(note, /3\.0 m lane/);
});

test('a driveway that only fits one lane says so', () => {
  const access = { ...HOME.access, full_carport_width_clear: false, notes: ['full_width_conflict'] };
  assert.match(drivewayNote({ ...HOME, access }), /carport-wide driveway would cross a neighboring lot/);
});

test('a driveway that fails the check asks for review', () => {
  const access = { ...HOME.access, status: 'review', issues: ['blocked_by_lot'] };
  assert.match(drivewayNote({ ...HOME, access }), /needs review/);
});

test('a turned wedge-lot home asks the engineer to confirm its orientation', () => {
  const note = homePlacementNote({ ...HOME, orientation_offset_deg: -30, frontage_review: true });
  assert.match(note, /turned 30°/);
  assert.match(note, /engineer/);
});

test('an unplaced home says that no envelope fits', () => {
  assert.match(homePlacementNote({ lot: 7, status: 'unplaced' }), /No fitting envelope/);
});

test('text from data cannot inject markup', () => {
  assert.equal(escapeHtml('<b>"A&B"</b>'), '&lt;b&gt;&quot;A&amp;B&quot;&lt;/b&gt;');
  const access = { ...HOME.access, street: '<img src=x>' };
  const html = alignedSummaryHtml(summaryModel({ lots: [{ ...summaryModel().lots[0], street: '<img src=x>', access }] }));
  assert.doesNotMatch(html, /<img src=x>/);
});

test('the pending summary states the gap and carries no inherited earthwork totals', () => {
  const html = alignedSummaryHtml(summaryModel());
  assert.match(html, /not been calculated/);
  for (const stale of ['1,673', '2,376', '10,422', '9,799']) assert.equal(html.includes(stale), false, stale);
});

test('the calculated summary reports totals, terrain resolution and exclusions', () => {
  const html = alignedSummaryHtml(summaryModel({ earthwork: READY }));
  assert.match(html, /1,400/);
  assert.match(html, /1,600/);
  assert.match(html, /1 m/);
  assert.match(html, /Streets are excluded\./);
  assert.match(html, /95\.20/);
});

test('the summary lists each lot with its driveway result', () => {
  const html = alignedSummaryHtml(summaryModel());
  assert.match(html, /<td>7<\/td>/);
  assert.match(html, /Calle 1/);
  assert.match(html, />Clear</);
});

test('the summary keeps its accuracy limits and money labels', () => {
  const html = alignedSummaryHtml(summaryModel());
  assert.match(html, /not field verified/i);
  assert.match(html, /not a verified legal setback/i);
  assert.match(html, /not a construction or staking/i);
  assert.match(html, /not a loan or equity requirement/i);
  assert.match(html, /Lot 33: parcel-line edge/);
});

test('the summary omits the wedge-lot line when no home needs orientation review', () => {
  const homes = { ...summaryModel().homes, orientationReview: [] };
  assert.doesNotMatch(alignedSummaryHtml(summaryModel({ homes })), /wedge lot/);
});

test('an unplaced home appears in the lot table as needing review', () => {
  const lots = [{ ...summaryModel().lots[0], street: null, sideClearanceM: null, access: undefined }];
  const html = alignedSummaryHtml(summaryModel({ lots }));
  assert.match(html, />Review</);
  assert.doesNotMatch(html, /null|undefined/);
});

test('the summary describes driveway access as a screening result', () => {
  assert.match(alignedSummaryHtml(summaryModel()), /reach their street in a geometric screening/);
});

test('the data panel sentence follows the earthwork status', () => {
  assert.match(earthworkStatusSentence(PENDING), /not been calculated/);
  assert.match(earthworkStatusSentence(READY), /screening estimates/);
});

test('the summary claims a metre of side clearance only when every home has it', () => {
  const clear = alignedSummaryHtml(summaryModel());
  assert.match(clear, /keeps at least 1 m from its side lot lines/);
  const homes = { ...summaryModel().homes, sideClearanceUnder1m: [187] };
  const tight = alignedSummaryHtml(summaryModel({ homes }));
  assert.doesNotMatch(tight, /keeps at least 1 m/);
  assert.match(tight, /under 1 m from a side lot line: 187/);
});
