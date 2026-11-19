const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/sewer.js'), 'utf8'), context);
const { manholeName, runReviewReason, sewerFeatures, sewerRunRows, sewerSummaryText, sewerDataHtml } = context;
const SEWER_COLOR = vm.runInContext('SEWER_COLOR', context);
const network = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../scripts/data/sewer-network.json'), 'utf8'));

test('manholes are named by number, then invert, then as unread', () => {
  assert.equal(manholeName({ number: 6, invert: 97.23 }), 'MH 6');
  assert.equal(manholeName({ invert: 92.5 }), 'I=92.50');
  assert.equal(manholeName({}), 'unread');
});

test('runs needing review say why', () => {
  assert.equal(runReviewReason({ measured_m: 12.7 }), 'No length label');
  assert.equal(runReviewReason({ length: 57, length_minus_measured_m: -2.01 }), 'Printed length differs from the drawn run');
  assert.equal(runReviewReason({ length: 72.5, length_minus_measured_m: 0, slope_check: { result: 'printed slope implausible' } }),
    'Printed slope implausible');
  assert.equal(runReviewReason({ length: 58, length_minus_measured_m: 0.1, slope_check: { result: 'consistent' } }), '');
});

test('every run is a line between its two manholes, and every manhole a point', () => {
  const features = sewerFeatures(network);
  const lines = features.filter((f) => !f.point), points = features.filter((f) => f.point);
  assert.equal(lines.length, network.runs.length);
  assert.equal(points.length, network.manholes.length);
  for (const f of features) {
    assert.equal(f.kind, 'sewer');
    for (const [lat, lon] of f.coordinates) {
      assert.ok(lat > 18.05 && lat < 18.08 && lon > -66.74 && lon < -66.72, f.name);
    }
  }
  const flagged = lines.filter((f) => f.color === SEWER_COLOR.review).length;
  assert.equal(flagged, network.runs.filter((r) => runReviewReason(r)).length);
  assert.ok(flagged >= 10 && flagged < lines.length / 2);
});

test('the table lists every run with flagged runs first', () => {
  const rows = sewerRunRows(network);
  assert.equal(rows.length, network.runs.length);
  const firstClear = rows.findIndex((row) => !row.review);
  assert.ok(rows.slice(firstClear).every((row) => !row.review));
  assert.ok(rows.some((row) => row.review === 'Printed slope implausible' && row.slope === '19.24%'));
});

test('the summary repeats the recorded counts', () => {
  assert.match(sewerSummaryText(network), /^48 manholes and 48 runs \(2,527 m\) read from sheet 17\. 45 of 47 printed lengths/);
});

test('the Data tab section lists every run and keeps the source limits', () => {
  const html = sewerDataHtml(network);
  assert.equal((html.match(/<tr/g) || []).length, network.runs.length + 1);
  assert.match(html, /Not field verified/);
  assert.match(html, /Pipe sizes are not printed on this sheet/);
  // every review reason has a short form for the table
  for (const row of sewerRunRows(network)) assert.equal(Boolean(row.review), Boolean(row.short), row.review);
});
