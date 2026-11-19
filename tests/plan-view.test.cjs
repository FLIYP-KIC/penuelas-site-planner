const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// The viewer ships as classic scripts, so load three.js and the helper file the way the browser does.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../vendor/three.min.js'), 'utf8'), context);
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/plan-view.js'), 'utf8'), context);
const { THREE, planScaleBar, planHalfHeight, planMetresPerPixel, planFitDistance, aimPlanCamera, drawPlanKey, topDownPosition, planViewScale, summaryPlanFraming } = context;
const constant = (name) => vm.runInContext(name, context);

const VIEWPORT = { width: 1440, height: 900 };
const ASPECT = VIEWPORT.width / VIEWPORT.height;

/** Screen position in CSS pixels, origin at the view centre, y up. */
function screenOffset(camera, x, y, z) {
  const ndc = new THREE.Vector3(x, y, z).project(camera);
  return { x: (ndc.x * VIEWPORT.width) / 2, y: (ndc.y * VIEWPORT.height) / 2, depth: ndc.z };
}

function planCameraAt(target, halfHeight) {
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2);
  aimPlanCamera(camera, target, halfHeight, ASPECT);
  return camera;
}

test('the scale bar takes the longest 1-2-5 length that fits', () => {
  const bar = planScaleBar(1, 140);
  assert.equal(bar.metres, 100);
  assert.equal(bar.px, 100);
});

test('the scale bar steps down to 50 m and 200 m as the zoom changes', () => {
  assert.equal(planScaleBar(0.5, 140).metres, 50);
  const coarse = planScaleBar(3, 120);
  assert.equal(coarse.metres, 200);
  assert.ok(Math.abs(coarse.px - 200 / 3) < 1e-9);
});

test('a length that exactly fills the space is used', () => {
  assert.equal(planScaleBar(1, 200).metres, 200);
  assert.equal(planScaleBar(0.1, 1000).metres, 100);
});

test('the scale label gives metres and feet', () => {
  assert.equal(planScaleBar(1, 140).label, '100 m · 328 ft');
});

test('lengths of a kilometre or more are labelled in km', () => {
  const bar = planScaleBar(10, 150);
  assert.equal(bar.metres, 1000);
  assert.equal(bar.label, '1 km · 3,281 ft');
});

test('short lengths have no floating-point residue', () => {
  const bar = planScaleBar(0.004, 100);
  assert.equal(bar.metres, 0.2);
  assert.equal(bar.label, '0.2 m · 0.7 ft');
});

test('no scale bar is offered for an unusable view', () => {
  assert.equal(planScaleBar(0, 140), null);
  assert.equal(planScaleBar(Number.NaN, 140), null);
  assert.equal(planScaleBar(1, 0), null);
});

test('the plan view shows what a perspective camera at the same distance shows at its target', () => {
  assert.ok(Math.abs(planHalfHeight(1000, 55) - 1000 * Math.tan((27.5 * Math.PI) / 180)) < 1e-9);
});

test('metres per pixel is the visible height over the view height', () => {
  assert.equal(planMetresPerPixel(450, 900), 1);
});

test('north is at the top of the screen and east to the right', () => {
  const camera = planCameraAt({ x: 80, y: 0, z: -60 }, 300);
  const north = screenOffset(camera, 80, 0, -60 - 100);
  const east = screenOffset(camera, 80 + 100, 0, -60);
  assert.ok(north.y > 0, `north should be up, got y=${north.y}`);
  assert.ok(Math.abs(north.x) < 1e-6, `north should not drift sideways, got x=${north.x}`);
  assert.ok(east.x > 0, `east should be right, got x=${east.x}`);
  assert.ok(Math.abs(east.y) < 1e-6, `east should not drift vertically, got y=${east.y}`);
});

test('the scale bar is true in both directions on screen', () => {
  const halfHeight = 300;
  const camera = planCameraAt({ x: 0, y: 0, z: 0 }, halfHeight);
  const metresPerPixel = planMetresPerPixel(halfHeight, VIEWPORT.height);
  const east = screenOffset(camera, 100, 0, 0);
  const north = screenOffset(camera, 0, 0, -100);
  assert.ok(Math.abs(east.x - 100 / metresPerPixel) < 1e-6, `100 m east drew ${east.x} px`);
  assert.ok(Math.abs(north.y - 100 / metresPerPixel) < 1e-6, `100 m north drew ${north.y} px`);
});

test('height does not move a point in plan, so vertical exaggeration cannot change the scale', () => {
  const camera = planCameraAt({ x: 0, y: 0, z: 0 }, 300);
  const ground = screenOffset(camera, 120, 0, -40);
  const raised = screenOffset(camera, 120, 600, -40);
  assert.ok(Math.abs(ground.x - raised.x) < 1e-6 && Math.abs(ground.y - raised.y) < 1e-6);
});

test('the 3D camera held over the target keeps north up, so drags pan the way the plan is drawn', () => {
  // The orbit controls take their pan directions from this camera, so it must face the same way as the plan.
  const target = new THREE.Vector3(80, 12, -60);
  const camera = new THREE.PerspectiveCamera(55, ASPECT, 1, 8000);
  const p = topDownPosition(target, 500);
  camera.position.set(p.x, p.y, p.z);
  camera.lookAt(target);
  camera.updateMatrixWorld();
  const e = camera.matrixWorld.elements;
  assert.ok(Math.abs(camera.position.distanceTo(target) - 500) < 1e-6, 'distance must be kept');
  assert.ok(e[0] > 0.999 && Math.abs(e[2]) < 1e-3, `screen right should be east, got (${e[0]}, ${e[1]}, ${e[2]})`);
  assert.ok(e[6] < -0.999 && Math.abs(e[4]) < 1e-3, `screen up should be north, got (${e[4]}, ${e[5]}, ${e[6]})`);
});

test('the key and the plan camera use one scale', () => {
  const scale = planViewScale(800, 55, VIEWPORT.height);
  assert.equal(scale.halfHeight, planHalfHeight(800, 55));
  const camera = planCameraAt({ x: 0, y: 0, z: 0 }, scale.halfHeight);
  const east = screenOffset(camera, 100, 0, 0);
  assert.ok(Math.abs(east.x - 100 / scale.metresPerPixel) < 1e-6, `100 m east drew ${east.x} px`);
});

test('the terrain at full exaggeration and the ground both lie inside the depth range', () => {
  const camera = planCameraAt({ x: 0, y: 0, z: 0 }, 300);
  [-50, 0, 750].forEach((y) => {
    const { depth } = screenOffset(camera, 10, y, 10);
    assert.ok(depth > -1 && depth < 1, `y=${y} m is clipped (depth ${depth})`);
  });
});

test('fitting the parcel keeps every corner on screen with the requested margin', () => {
  const bounds = { minX: -400, maxX: 560, minZ: -700, maxZ: 380 };
  const margin = 0.08;
  const halfHeight = planHalfHeight(planFitDistance(bounds, ASPECT, 55, margin), 55);
  const centre = { x: (bounds.minX + bounds.maxX) / 2, y: 0, z: (bounds.minZ + bounds.maxZ) / 2 };
  const camera = planCameraAt(centre, halfHeight);
  const corners = [
    [bounds.minX, bounds.minZ], [bounds.maxX, bounds.minZ], [bounds.minX, bounds.maxZ], [bounds.maxX, bounds.maxZ],
  ].map(([x, z]) => new THREE.Vector3(x, 0, z).project(camera));
  const reach = Math.max(...corners.map((p) => Math.max(Math.abs(p.x), Math.abs(p.y))));
  assert.ok(Math.abs(reach - 1 / (1 + margin)) < 1e-9, `tightest corner at ${reach}`);
});

test('a tall screen is fitted by width', () => {
  const bounds = { minX: -500, maxX: 500, minZ: -500, maxZ: 500 };
  const portrait = 375 / 812;
  const halfHeight = planHalfHeight(planFitDistance(bounds, portrait, 55, 0), 55);
  assert.ok(Math.abs(halfHeight * portrait - 500) < 1e-9, `half width ${halfHeight * portrait}`);
});

test('the summary plan frames the whole parcel at a fixed size, whatever the screen shows', () => {
  const bounds = { minX: -210, maxX: 437, minZ: -272, maxZ: 196 };
  const size = constant('SUMMARY_PLAN_SIZE');
  const framing = summaryPlanFraming(bounds, size, 0.06);
  assert.deepEqual([framing.centre.x, framing.centre.z], [(bounds.minX + bounds.maxX) / 2, (bounds.minZ + bounds.maxZ) / 2]);
  assert.equal(framing.metresPerPixel, (2 * framing.halfHeight) / size.height);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 1, 2);
  aimPlanCamera(camera, { ...framing.centre, y: 0 }, framing.halfHeight, size.width / size.height);
  const reach = Math.max(...[[bounds.minX, bounds.minZ], [bounds.maxX, bounds.maxZ]].map(([x, z]) => {
    const p = new THREE.Vector3(x, 0, z).project(camera);
    return Math.max(Math.abs(p.x), Math.abs(p.y));
  }));
  assert.ok(Math.abs(reach - 1 / 1.06) < 1e-9, `tightest corner at ${reach}`);
});

/** Records what the key draws; there is no canvas in Node. */
function recordingContext() {
  const calls = [];
  const record = (name) => (...args) => calls.push({ name, args });
  return {
    calls,
    save: record('save'), restore: record('restore'), beginPath: record('beginPath'), closePath: record('closePath'),
    moveTo: record('moveTo'), lineTo: record('lineTo'), fill: record('fill'), stroke: record('stroke'),
    fillRect: record('fillRect'), strokeRect: record('strokeRect'), fillText: record('fillText'),
    roundRect: record('roundRect'), rect: record('rect'),
    measureText: (text) => ({ width: text.length * 6 }),
  };
}

test('the image key draws the north arrow, the bar at its true length, and the accuracy note', () => {
  const ctx = recordingContext();
  const bar = planScaleBar(1, 140);
  drawPlanKey(ctx, bar, { width: 2880, height: 1800, pixelRatio: 2 });
  const texts = ctx.calls.filter((c) => c.name === 'fillText').map((c) => c.args[0]);
  assert.ok(texts.includes('N'), 'north arrow letter missing');
  assert.ok(texts.includes(bar.label), 'scale label missing');
  assert.ok(texts.includes(constant('PLAN_IMAGE_NOTE')), 'accuracy note missing');
  assert.match(constant('PLAN_IMAGE_NOTE'), /not field verified/);
  const barWidths = ctx.calls.filter((c) => c.name === 'fillRect' && c.args[3] === constant('PLAN_KEY_BAR_HEIGHT_PX') * 2).map((c) => c.args[2]);
  assert.equal(barWidths.reduce((sum, w) => sum + w, 0), bar.px * 2, 'bar segments must add up to the true length');
});
