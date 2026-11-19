const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/interaction.js'), 'utf8'), context);
const { isClickGesture, lotLabelState } = context;
const constant = (name) => vm.runInContext(name, context);

test('a press and release at the same point is a click', () => {
  assert.equal(isClickGesture({ x: 400, y: 300 }, { x: 400, y: 300 }), true);
});

test('a few pixels of hand jitter still counts as a click', () => {
  assert.equal(isClickGesture({ x: 400, y: 300 }, { x: 403, y: 302 }), true);
});

test('dragging to rotate the map is not a click', () => {
  assert.equal(isClickGesture({ x: 330, y: 300 }, { x: 430, y: 340 }), false);
});

test('drag distance is measured diagonally, not per axis', () => {
  assert.equal(isClickGesture({ x: 0, y: 0 }, { x: 4, y: 4 }), false);
});

test('a click with no recorded press is accepted', () => {
  assert.equal(isClickGesture(null, { x: 10, y: 10 }), true);
});

test('lot numbers stay hidden when the layer is off', () => {
  assert.equal(lotLabelState(150, { numbersOn: false, selected: false }).visible, false);
});

test('lot numbers show at lot size when the camera is close', () => {
  const state = lotLabelState(200, { numbersOn: true, selected: false });
  assert.equal(state.visible, true);
  assert.equal(state.width, constant('LOT_LABEL_BASE_WIDTH_M'));
});

test('lot numbers hide when zoomed out so 178 labels cannot collide', () => {
  assert.equal(lotLabelState(1000, { numbersOn: true, selected: false }).visible, false);
});

test('lot numbers remain visible exactly at the distance limit', () => {
  const limit = constant('LOT_LABEL_MAX_DISTANCE_M');
  assert.equal(lotLabelState(limit, { numbersOn: true, selected: false }).visible, true);
});

test('the selected lot keeps its number at any distance', () => {
  assert.equal(lotLabelState(1000, { numbersOn: false, selected: true }).visible, true);
});

test('the selected lot number grows with distance to stay readable', () => {
  const near = lotLabelState(200, { numbersOn: false, selected: true });
  const far = lotLabelState(1000, { numbersOn: false, selected: true });
  assert.equal(near.width, constant('LOT_LABEL_BASE_WIDTH_M'));
  assert.ok(far.width > near.width * 2, `expected a much wider label, got ${far.width}`);
});

// --- terrain surface: satellite imagery, plan overlay (drawn on the imagery) and elevation colours ---
const { nextTerrainState, terrainSurface, terrainPressed } = context;
const START = { satellite: true, overlay: false, elevation: false };
const press = (state, ...buttons) => buttons.reduce((s, b) => plainCopy(nextTerrainState(s, b)), state);
const plainCopy = (value) => JSON.parse(JSON.stringify(value));

test('the map starts on satellite imagery', () => {
  assert.equal(terrainSurface(START), 'satellite');
});

test('switching satellite off shows plain ground', () => {
  assert.equal(terrainSurface(press(START, 'satellite')), 'ground');
});

test('switching the plan overlay on shows it', () => {
  assert.equal(terrainSurface(press(START, 'overlay')), 'overlay');
});

test('the overlay cannot stay on once its imagery is switched off', () => {
  const state = press(START, 'overlay', 'satellite');
  assert.equal(terrainSurface(state), 'ground');
  assert.equal(terrainPressed(state).overlay, false);
});

test('switching the overlay on brings the imagery back', () => {
  const state = press(START, 'satellite', 'overlay');
  assert.equal(terrainSurface(state), 'overlay');
  assert.equal(terrainPressed(state).satellite, true);
});

test('elevation colours replace whatever was showing', () => {
  assert.equal(terrainSurface(press(START, 'overlay', 'elevation')), 'elevation');
});

test('switching elevation off returns to what was showing before', () => {
  assert.equal(terrainSurface(press(START, 'overlay', 'elevation', 'elevation')), 'overlay');
});

test('while elevation shows, the imagery buttons do not claim to be on', () => {
  const pressed = plainCopy(terrainPressed(press(START, 'overlay', 'elevation')));
  assert.deepEqual(pressed, { satellite: false, overlay: false, elevation: true });
});

test('pressing satellite while elevation shows goes straight to the imagery', () => {
  const state = press(START, 'satellite', 'elevation', 'satellite');
  assert.equal(terrainSurface(state), 'satellite');
});

test('pressing the overlay while elevation shows goes straight to the overlay', () => {
  assert.equal(terrainSurface(press(START, 'elevation', 'overlay')), 'overlay');
});

test('a button press returns a new state and leaves the old one untouched', () => {
  const before = { ...START };
  nextTerrainState(before, 'overlay');
  assert.deepEqual(before, START);
});

// Picking must preserve the actual terrain hit, rather than snapping to the ~4 m DEM cells.
test('nearby terrain hits retain distinct geographic positions', () => {
  const meta={W:1000,D:2000,minlon:-67,maxlon:-66,minlat:18,maxlat:20};
  const a=context.terrainHitCoordinates(0,0,meta), b=context.terrainHitCoordinates(1,1,meta);
  assert.equal(a.lon,-66.5);assert.equal(a.lat,19);
  assert.ok(b.lon>a.lon);assert.ok(b.lat<a.lat);
  assert.ok(Math.abs(b.lon-a.lon-.001)<1e-10);
  assert.ok(Math.abs(a.lat-b.lat-.001)<1e-10);
});
