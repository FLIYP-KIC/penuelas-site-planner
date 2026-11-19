const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/storm.js'), 'utf8'), context);
const { stormStructureName, stormShortName, stormRunReviewReason, stormRunWidth, stormFeatures, stormRunRows, stormOutfalls,
  stormSummaryText, stormDrainageText, stormDataHtml } = context;
const STORM_COLOR = vm.runInContext('STORM_COLOR', context);
const STORM_REVIEW_SHORT = vm.runInContext('STORM_REVIEW_SHORT', context);
const network = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../scripts/data/storm-network.json'), 'utf8'));
const byName = (name) => network.structures.find((s) => stormStructureName(network, s.id) === name);

test('structures are named as the sheet prints them, outfalls by what drains to them', () => {
  assert.equal(stormStructureName(network, byName('Poceto 7A').id), 'Poceto 7A');
  assert.equal(stormShortName(network, byName('Poceto 7A').id), 'P7A');
  assert.equal(stormShortName(network, byName('Registro A').id), 'Reg. A');
  const outfalls = network.structures.filter((s) => s.kind === 'headwall').map((s) => stormStructureName(network, s.id));
  assert.deepEqual(outfalls.sort(), ['Outfall below Poceto 13', 'Outfall below Poceto 19', 'Outfall below Poceto 5']);
  assert.equal(stormStructureName({ structures: [{ kind: 'inlet' }], runs: [] }, 0), 'unread');
});

test('runs needing review say why', () => {
  assert.equal(stormRunReviewReason({ measured_m: 6, invert_check: { result: 'rises toward the outfall' } }), 'Rises toward the outfall');
  assert.equal(stormRunReviewReason({ measured_m: 6 }), 'No length label read');
  assert.equal(stormRunReviewReason({ length: 31.58, length_minus_measured_m: 4.13, diameter_in: 36 }), 'Printed length differs from the drawn run');
  assert.equal(stormRunReviewReason({ length: 59, length_minus_measured_m: 0.04 }), 'No size label read');
  assert.equal(stormRunReviewReason({ length: 59, length_minus_measured_m: 0.04, diameter_in: 30,
    invert_check: { result: 'falls toward the outfall' } }), '');
  for (const run of network.runs) {
    const reason = stormRunReviewReason(run);
    assert.equal(Boolean(reason), Boolean(STORM_REVIEW_SHORT[reason]), reason);  // every reason has a short form
  }
});

test('every run is a ribbon from upstream to downstream, every structure a point', () => {
  const features = stormFeatures(network);
  const lines = features.filter((f) => !f.point), points = features.filter((f) => f.point);
  assert.equal(lines.length, network.runs.length);
  assert.equal(points.length, network.structures.length);
  for (const f of features) {
    assert.equal(f.kind, 'storm');
    for (const [lat, lon] of f.coordinates) assert.ok(lat > 18.05 && lat < 18.08 && lon > -66.74 && lon < -66.72, f.name);
  }
  assert.ok(lines.every((f) => f.width >= 1.2 && f.width <= 1.8));
  assert.equal(stormRunWidth({ diameter_in: 36 }), 1.8);
  const flagged = lines.filter((f) => f.color === STORM_COLOR.review).length;
  assert.equal(flagged, network.runs.filter((r) => stormRunReviewReason(r)).length);
  assert.ok(flagged >= 5 && flagged < lines.length / 2);
  assert.equal(points.filter((f) => f.color === STORM_COLOR.basinOutfall).length, 1);
  assert.ok(lines.some((f) => f.name === 'Poceto 12 – Registro A' && f.color === STORM_COLOR.review));
});

test('the table lists every run, flagged runs first', () => {
  const rows = stormRunRows(network);
  assert.equal(rows.length, network.runs.length);
  const firstClear = rows.findIndex((row) => !row.review);
  assert.ok(rows.slice(firstClear).every((row) => !row.review));
  assert.ok(rows.some((row) => row.from === 'P7' && row.to === 'P8' && row.size === '24″' && row.slope === '2.67'));
  assert.ok(rows.some((row) => row.from === 'P18' && row.to === 'P19' && row.short === 'Length'));
});

test('only Phase 1’s outfall reaches the retention basin', () => {
  const outfalls = stormOutfalls(network);
  assert.equal(outfalls[0].name, 'Outfall below Poceto 5');
  assert.ok(outfalls[0].toBasin && outfalls.slice(1).every((o) => !o.toBasin && o.basinDistance > 300));
  const text = stormDrainageText(network);
  assert.match(text, /^Only the outfall below Poceto 5 reaches the retention basin\. All 27 Phase 1 lots/);
  assert.match(text, /Phase 2’s 151 lots are nearest to inlets that drain to the outfalls below Poceto 13 \(113 lots, 572 m from the basin\)/);
  assert.match(text, /No pond is drawn for these two outfalls\.$/);
});

test('the summary repeats the recorded counts and the section keeps the source limits', () => {
  assert.match(stormSummaryText(network), /^21 inlets, 1 junction box and 3 outfalls, with 22 runs \(694 m\), read from sheet 12\. 14 of 18 printed/);
  assert.match(stormSummaryText(network), /Pipes are 18 to 36 inches\.$/);
  const html = stormDataHtml(network);
  assert.equal((html.match(/<tr/g) || []).length, network.runs.length + 1);
  assert.match(html, /Not field verified/);
  assert.match(html, /revised for Phase I in February 2016/);
});
