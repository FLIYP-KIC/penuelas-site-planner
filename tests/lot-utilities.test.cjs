const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const context = vm.createContext({});
for (const script of ['src/aligned-report.js', 'src/lot-utilities.js']) vm.runInContext(read(script), context);
const record = JSON.parse(read('scripts/data/lot-utilities.json'));

test('all 178 lot cards show the five topics, source buttons and field evidence', () => {
  for (const lot of Object.keys(record.lots)) {
    const html = context.utilityLotHtml(record, lot);
    for (const section of ['Electrical easements', 'Power', 'Sanitary sewer', 'Storm drainage', 'Potable water', 'Field evidence']) {
      assert.ok(html.includes(`<h4>${section}</h4>`), `Lot ${lot} is missing ${section}`);
    }
    for (const page of [12, 17, 18, 26, 27, 30]) assert.ok(html.includes(`data-sheet="${page}"`));
    assert.match(html, /No dated lot-level field evidence supplied/);
  }
});

test('the lot cards distinguish the pilots and the two electrical endpoint cases', () => {
  const html = lot => context.utilityLotHtml(record, lot);
  assert.match(html(53), /Drawn connection<\/b> · service stroke joins the 4-inch main/);
  assert.match(html(54), /Supply through the fitting is unconfirmed/);
  assert.match(html(54), /4-inch drilled cast-iron cap/);
  for (const lot of [53, 54]) {
    assert.match(html(lot), /Calle 4 · MH 17–7/);
    assert.match(html(lot), /frontage beyond the matched western area/);
    assert.match(html(lot), /Drawn catchment 7A.*inlet 7A, then inlet 7.*western outfall at PR-132/);
    assert.match(html(lot), /2\.25% toward Calle 1/);
    for (const page of [7, 11]) assert.ok(html(lot).includes(`data-sheet="${page}"`));
  }
  assert.match(html(187), /traced to a pedestal/);
  assert.match(html(188), /supply endpoint unconfirmed/);
  for (const lot of [187, 188]) {
    assert.match(html(lot), /DG-08.*Mapped lot overlap/);
    assert.match(html(lot), /east section beyond sheet 18’s matched area/);
    assert.doesNotMatch(html(lot), /Drawn catchment 7A/);
  }
});

test('water layers use only mapped main parts and hydrants', () => {
  const features = context.waterFeatures(record.water);
  assert.ok(features.every(f => f.kind === 'water'));
  assert.deepEqual(Array.from(features.filter(f => !f.point), f => f.coordinates), record.water.mains.flatMap(r => r.parts));
  assert.deepEqual(Array.from(features.filter(f => f.point), f => f.coordinates[0]), record.water.hydrants.map(h => h.point));
  assert.match(context.utilityDataHtml(record), /112.7 m · Shared PR-132 approach/);
  assert.match(context.utilityDataHtml(record), /4-inch valve and a 4 × 4 × 4-inch tee/);
});
