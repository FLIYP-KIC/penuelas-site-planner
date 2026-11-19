const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

// Use the viewer's own copy of three.js, because the fault depends on how it copies rotations.
const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../vendor/three.min.js'), 'utf8'), context);
vm.runInContext(fs.readFileSync(path.resolve(__dirname, '../src/aligned-report.js'), 'utf8'), context);
const { THREE, poseAlignedHome } = context;

const CARPORT_Z = -5.26;

function inheritedModel(oldAngle) {
  const model = new THREE.Group();
  const carport = new THREE.Object3D();
  carport.position.set(0, 2.62, CARPORT_Z);
  model.add(carport);
  model.rotation.y = oldAngle;
  return model.clone(true);
}

function carportDirection(model) {
  model.updateMatrixWorld(true);
  const carport = new THREE.Vector3();
  model.children[0].getWorldPosition(carport);
  return [(carport.x - model.position.x) / Math.abs(CARPORT_Z), (carport.z - model.position.z) / Math.abs(CARPORT_Z)];
}

for (const oldAngle of [-0.17, 2.98, -2.9]) {
  for (const angle of [-0.16, 1.4, 2.98, -1.49, -3.13]) {
    test(`a home last turned ${oldAngle} rad faces its street when placed at ${angle} rad`, () => {
      const model = inheritedModel(oldAngle);
      poseAlignedHome(model, { x: 12, z: -30, angle });
      const [east, south] = carportDirection(model);
      assert.ok(Math.abs(east + Math.sin(angle)) < 1e-6, `east ${east}`);
      assert.ok(Math.abs(south + Math.cos(angle)) < 1e-6, `south ${south}`);
    });
  }
}

test('a placed home moves to its saved position at ground level', () => {
  const model = inheritedModel(2.98);
  poseAlignedHome(model, { x: 12, z: -30, angle: 0.5 });
  assert.deepEqual(Array.from(model.position.toArray()), [12, 0, -30]);
});
