const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const root=path.resolve(__dirname,'..'),context={};vm.createContext(context);
vm.runInContext(fs.readFileSync(path.join(root,'src/lot-profiles.js'),'utf8'),context);
const data=JSON.parse(fs.readFileSync(path.join(root,'src/data/lot_profiles.json')));
for(const record of data.lots){
 test(`Lot ${record.lot} retains A/B/C section and explicit missing curb in chart and print`,()=>{
  const markers=context.profileMarkers(record);
  assert.equal(markers[1].distance,record.boundary_distance_m);assert.equal(markers[2].distance,record.length_m);
  assert.equal(context.profileSlopeText(record),'Street elevation needed');
  const chart=context.lotProfileSvg(record),map=context.lotProfileMapSvg(record,data.map_geometry),html=context.lotProfilePrintHtml(data,record);
  for(const str of [chart,map,html])assert(str.includes(record.section_id));
  const profile=data.drawing.streets[record.street];
  assert(html.includes(`Sheet ${profile.profile_sheet} supplies street-axis elevations`));
  assert(html.includes(`<caption>${record.street} · bounding stations on sheet ${profile.profile_sheet}`));
  if(record.street_match.interval_review)assert(html.includes('Station under review.'));
  assert(chart.includes('Distance along section (m)'));assert(chart.includes('datum unconfirmed'));
  assert(map.includes('EPSG:32161'));assert(map.includes('5 m'));
  for(const text of ['Street elevation needed','A · carport slab','B · property line','C · curb tie-in','Date','Reviewer','A4 landscape','Drawn ground','2016','NAVD 88'])assert(html.includes(text),text);
  assert(html.includes(Math.round(record.earthwork.cut_m3).toLocaleString('en-US')));
  assert(!html.includes('Scroll chart horizontally'));
  assert(!/NaN|undefined|Infinity/.test(html));
 });
}
test('A slope value cannot bypass a missing curb level',()=>{
 const record=structuredClone(data.lots[0]);record.street_match.driveway_slope_pct=4;
 assert.equal(context.profileSlopeText(record),'Street elevation needed');
});
test('Escapes source labels inserted in HTML',()=>{
 assert.equal(context.profileEscape('<img src=x onerror="alert(1)">'),'&lt;img src=x onerror=&quot;alert(1)&quot;&gt;');
});

test('drawing profiles retain 3.5 m on failed screens and name the actual clearance',()=>{
 for(const lot of [9,52,181,183,192]){
  const record=data.lots.find(r=>r.lot===lot),html=context.lotProfilePrintHtml(data,record);
  assert.equal(record.home.front_allowance_m,3.5);
  assert(html.includes('3.5 m allowance needs review'));
  assert(html.includes('nearest lot boundary'));
  assert(!html.includes('0.0 m follows'));
  assert(!html.includes('side clearance'));
 }
});
test('failed plan access stays explicit in printable sheets',()=>{
 for(const lot of [34,53,54])assert(context.lotProfilePrintHtml(data,data.lots.find(r=>r.lot===lot)).includes('Plan access needs review'));
});
