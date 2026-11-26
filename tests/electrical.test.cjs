const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const context = vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname, '../src/electrical.js'), 'utf8'), context);
const network = JSON.parse(fs.readFileSync(path.join(__dirname, '../scripts/data/electrical-network.json'), 'utf8'));

test('the two layer switches get exactly the source paths for their networks', () => {
  const features = context.electricalFeatures(network);
  const primary = features.filter(f => f.kind === 'primaryPower');
  const secondary = features.filter(f => f.kind === 'secondaryPower');
  assert.equal(primary.length + secondary.length, features.length);
  assert.deepEqual(Array.from(primary, f => f.coordinates), network.primary.flatMap(r => r.parts));
  const dashes = network.feeders.flatMap(r => r.parts);
  assert.deepEqual(Array.from(secondary, f => f.coordinates), [...dashes, ...network.services.map(s => s.coordinates)]);
  assert.equal(new Set([primary[0].color, secondary[0].color, secondary.at(-1).color]).size, 3);
  for (const feature of features) {
    assert.ok(feature.width > 0 && feature.coordinates.length >= 2);
    for (const [lat, lon] of feature.coordinates) assert.ok(lat > 18.05 && lat < 18.08 && lon > -66.74 && lon < -66.72);
  }
});

test('lot cards distinguish a confirmed pedestal from an unconfirmed endpoint', () => {
  assert.match(context.electricalLotHtml(network, 187), /traced to a secondary pedestal/);
  assert.match(context.electricalLotHtml(network, 188), /does not confirm its supply endpoint/);
  assert.match(context.electricalLotHtml(network, 1), /Open secondary electrical sheet/);
  assert.equal(context.electricalLotHtml(network, 9999), '');
});

test('Data lists every span and service with its drawing and coverage', () => {
  const html = context.electricalDataHtml(network);
  assert.equal((html.match(/<tr>/g) || []).length, 38 + 178 + 2);
  assert.equal((html.match(/<td>Partial trace<\/td>/g) || []).length, 7);
  assert.match(html, /171 can be followed/);
  assert.match(html, /39 separately identified stretches/);
  assert.match(html, /Feeder stretches are partial/);
  for (const page of [26, 27, 28, 29]) assert.ok(html.includes('data-sheet="' + page + '"'));
});
