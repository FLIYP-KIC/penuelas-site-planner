
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const root=path.resolve(__dirname,'..');
const html=fs.readFileSync(path.join(root,'dist/index.html'),'utf8');
const scripts=[...html.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
assert.equal(scripts.length,15);
scripts.forEach((s,i)=>{try{new vm.Script(s);}catch(e){throw new Error(`Script ${i}: ${e.message}`);}});
const context={};vm.createContext(context);vm.runInContext(scripts[0],context);
const T=context.THREE;
const lots=JSON.parse(fs.readFileSync(path.join(root,'src/data/lots.json'),'utf8'));
const source=[...JSON.parse(fs.readFileSync(path.join(root,'lots-181-207.json'))),...JSON.parse(fs.readFileSync(path.join(root,'lots-1-151.json')))];
assert.equal(lots.length,178);assert.equal(new Set(lots.map(l=>l.lot)).size,178);
let irregular=0;
for(const l of lots){
 const original=source.find(s=>s.lot===l.lot);
 assert.deepEqual(l.poly,original.poly,`Source/viewer geometry mismatch for ${l.lot}`);
 assert.equal(l.area_table_m2,original.area_table_m2);
 const [lat,lon]=l.poly[0];const q=l.poly.map(p=>new T.Vector2((p[1]-lon)*105900,(p[0]-lat)*110700));
 const triangles=T.ShapeUtils.triangulateShape(q,[]);
 const sum=triangles.reduce((sum,face)=>sum+Math.abs(T.ShapeUtils.area(face.map(i=>q[i]))),0);
 assert(Math.abs(sum-Math.abs(T.ShapeUtils.area(q)))<1e-5,`Lot ${l.lot}: triangulation area mismatch`);
 if(q.length!==4)irregular++;
}
const boundary=JSON.parse(fs.readFileSync(path.join(root,'survey-boundary.json'),'utf8'));
assert.deepEqual(JSON.parse(fs.readFileSync(path.join(root,'src/data/bnd.json'),'utf8')),boundary.map(({lat,lon})=>({lat,lon})));
assert.deepEqual(JSON.parse(fs.readFileSync(path.join(root,'src/data/planinfra.json'),'utf8')),JSON.parse(fs.readFileSync(path.join(root,'infrastructure-review.json'),'utf8')));
const sheets=JSON.parse(fs.readFileSync(path.join(root,'src/data/plan_sheets.json'),'utf8'));
assert.equal(sheets.length,30);assert.deepEqual(sheets.map(s=>s.page),Array.from({length:30},(_,i)=>i+1));
console.log(`PASS: ${scripts.length} compiled scripts, 178 synchronized lots, ${irregular} irregular triangulations, 30 ordered source sheets`);

const candidates=JSON.parse(fs.readFileSync(path.join(root,'src/data/registered_candidates.json'),'utf8')).lots;
assert.equal(candidates.length,178);
for(const l of candidates){
 const [lat,lon]=l.poly[0],q=l.poly.map(p=>new T.Vector2((p[1]-lon)*105900,(p[0]-lat)*110700));
 const triangles=T.ShapeUtils.triangulateShape(q,[]);
 const sum=triangles.reduce((s,f)=>s+Math.abs(T.ShapeUtils.area(f.map(i=>q[i]))),0);
 assert(Math.abs(sum-Math.abs(T.ShapeUtils.area(q)))<1e-5,`Candidate ${l.lot}: triangulation area mismatch`);
}
console.log('PASS: all 178 recovered candidates triangulate without lost area');
