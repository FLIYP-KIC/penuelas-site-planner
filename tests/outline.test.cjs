const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/outline.js'), 'utf8'), context);
const { densifyRing, ringMiterOffsets } = context;

// vm results come from another realm, so compare plain copies.
const plain = (value) => JSON.parse(JSON.stringify(value));
const length = ([x, y]) => Math.hypot(x, y);
const near = (actual, expected, message) => assert.ok(Math.abs(actual - expected) < 1e-9, `${message}: ${actual} vs ${expected}`);
const SQUARE = [[0, 0], [10, 0], [10, 10], [0, 10]];

test('densifying splits long edges so the outline can follow the terrain', () => {
  const ring = plain(densifyRing(SQUARE, 4));
  assert.equal(ring.length, 12);
  ring.forEach((point, i) => {
    const next = ring[(i + 1) % ring.length];
    assert.ok(Math.hypot(next[0] - point[0], next[1] - point[1]) <= 4 + 1e-9);
  });
});

test('densifying keeps every original corner', () => {
  const ring = plain(densifyRing(SQUARE, 4));
  SQUARE.forEach((corner) => assert.ok(ring.some((p) => p[0] === corner[0] && p[1] === corner[1]), `missing ${corner}`));
});

test('densifying leaves short edges alone', () => {
  assert.deepEqual(plain(densifyRing(SQUARE, 25)), SQUARE);
});

test('densifying interpolates values carried with each point', () => {
  const ring = plain(densifyRing([[0, 0, 100], [10, 0, 200], [10, 10, 300]], 5));
  assert.deepEqual(ring[1], [5, 0, 150]);
});

test('densifying drops repeated points that would give an edge no direction', () => {
  const ring = plain(densifyRing([[0, 0], [0, 0], [10, 0], [10, 10], [0, 10], [0, 0]], 25));
  assert.deepEqual(ring, SQUARE);
});

test('a point on a straight edge is offset one unit, square to the edge', () => {
  const ring = [[0, 0], [5, 0], [10, 0], [10, 10], [0, 10]];
  const offset = plain(ringMiterOffsets(ring))[1];
  near(length(offset), 1, 'offset length');
  near(offset[0], 0, 'offset must not slide along the edge');
});

test('a right-angle corner is mitred so the outline keeps its width', () => {
  const offset = plain(ringMiterOffsets(SQUARE))[0];
  near(length(offset), Math.SQRT2, 'mitre length');
  near(Math.abs(offset[0]), Math.abs(offset[1]), 'mitre must bisect the corner');
});

test('offsets stay on one side all the way round the ring', () => {
  const offsets = plain(ringMiterOffsets(SQUARE));
  const centre = [5, 5];
  const outward = offsets.map(([ox, oy], i) => ox * (SQUARE[i][0] - centre[0]) + oy * (SQUARE[i][1] - centre[1]));
  assert.ok(outward.every((v) => v > 0) || outward.every((v) => v < 0), `mixed sides: ${outward}`);
});

test('a needle-sharp corner is capped instead of spiking across neighbours', () => {
  const needle = [[0, 0], [100, 1], [0, 2]];
  const offsets = plain(ringMiterOffsets(needle));
  offsets.forEach((offset) => assert.ok(length(offset) <= 2.5 + 1e-9, `spike of ${length(offset)}`));
});

test('a repeated point passed in directly does not produce a spike', () => {
  const offsets = plain(ringMiterOffsets([[0, 0], [0, 0], [10, 0], [10, 10], [0, 10]]));
  offsets.forEach((offset) => assert.ok(length(offset) <= Math.SQRT2 + 1e-9, `spike of ${length(offset)}`));
});

test('a ring that doubles back still gets a finite sideways offset', () => {
  const offsets = plain(ringMiterOffsets([[0, 0], [10, 0], [0, 0], [10, 0]]));
  offsets.forEach((offset) => near(length(offset), 1, 'offset length'));
});

test('rings too small to enclose anything return finite offsets instead of throwing', () => {
  [[], [[1, 1]], [[0, 0], [5, 0]]].forEach((ring) => {
    plain(ringMiterOffsets(densifyRing(ring, 4))).forEach((offset) => assert.ok(offset.every(Number.isFinite)));
  });
});
