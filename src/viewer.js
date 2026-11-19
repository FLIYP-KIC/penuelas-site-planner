
const META=@@FILE:src/data/meta.json@@, MARKERS=[{"name": "PIN - Lot 200 front-left corner", "lat": 18.068146, "lon": -66.729768, "color": "#ff3b30", "elev": 89.81, "xz": [289.1, -182.2]}, {"name": "PIN - Lot 200 front-right corner", "lat": 18.068131, "lon": -66.729671, "color": "#ff3b30", "elev": 90.06, "xz": [299.4, -180.5]}, {"name": "PIN 1 - Brent pin, street end", "lat": 18.068161, "lon": -66.730698, "color": "#ff9500", "elev": 91.45, "xz": [190.7, -183.8]}, {"name": "PIN 2 - Calle No. 12 cul-de-sac (est.)", "lat": 18.068673, "lon": -66.729991, "color": "#ff9500", "elev": 90.21, "xz": [265.5, -240.5]}, {"name": "Escuela Josefa Velez Bauza (survey parcel)", "lat": 18.066152, "lon": -66.732205, "color": "#0a84ff", "elev": 94.08, "xz": [31.2, 38.5]}, {"name": "STA.139 (survey control)", "lat": 18.064592, "lon": -66.730977, "color": "#ffd60a", "elev": 86.14, "xz": [161.2, 211.2]}, {"name": "STA.101 (survey control)", "lat": 18.064954, "lon": -66.733269, "color": "#ffd60a", "elev": 90.01, "xz": [-81.4, 171.1]}, {"name": "STA.100 (survey control)", "lat": 18.065091, "lon": -66.734111, "color": "#ffd60a", "elev": 91.4, "xz": [-170.5, 155.9]}];
const hb=atob("@@BASE64:052b7f50221711fda6115640098be65eed77d7f1fc96d999be821316de14d029@@"); const u16=new Uint16Array(hb.length/2);
for(let i=0;i<u16.length;i++) u16[i]=hb.charCodeAt(i*2)|(hb.charCodeAt(i*2+1)<<8);
const COLS=META.cols, ROWS=META.rows, EMIN=META.emin, ESPAN=META.emax-META.emin;
const elev=new Float32Array(u16.length);
for(let i=0;i<u16.length;i++) elev[i]=EMIN+u16[i]/65535*ESPAN;
const W=META.W, D=META.D, dx=W/(COLS-1), dz=D/(ROWS-1);
const scene=new THREE.Scene(); scene.background=new THREE.Color(0x0b0e11);
const camera=new THREE.PerspectiveCamera(55, innerWidth/innerHeight, 1, 8000);
const renderer=new THREE.WebGLRenderer({antialias:true});
const MAX_PIXEL_RATIO=2; // sharp on Retina screens without quadrupling the work on 3x phones
renderer.setPixelRatio(Math.min(window.devicePixelRatio||1, MAX_PIXEL_RATIO));
renderer.setSize(innerWidth, innerHeight); document.getElementById('app').appendChild(renderer.domElement);
const controls=new THREE.OrbitControls(camera, renderer.domElement);
/* North-up plan view (step 5). An orthographic camera follows the orbit controls' target and distance, so
   panning, zooming, lot picking and lot-number distances work as in the 3D views, but nothing can tilt or
   turn the map: screen-up stays north and the scale bar stays true. Helpers are in src/plan-view.js. */
const planCam=new THREE.OrthographicCamera(-1,1,1,-1,1,2);
let planMode=false;
function viewCamera(){ return planMode?planCam:camera; }
scene.add(new THREE.HemisphereLight(0xffffff,0x334433,0.9));
const sun=new THREE.DirectionalLight(0xffffff,0.7); sun.position.set(-600,900,300); scene.add(sun);
const pos=new Float32Array(COLS*ROWS*3), uv=new Float32Array(COLS*ROWS*2), idx=[];
for(let r=0;r<ROWS;r++) for(let c=0;c<COLS;c++){
  const i=r*COLS+c; pos[i*3]=-W/2+c*dx; pos[i*3+1]=elev[i]-EMIN; pos[i*3+2]=-D/2+r*dz;
  uv[i*2]=c/(COLS-1); uv[i*2+1]=1-r/(ROWS-1);
  if(r<ROWS-1&&c<COLS-1){const a=i,b=i+1,d=i+COLS,e=i+COLS+1; idx.push(a,d,b,b,d,e);}
}
const geo=new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(pos,3));
geo.setAttribute('uv', new THREE.BufferAttribute(uv,2));
geo.setIndex(idx); geo.computeVertexNormals();
const BND=@@FILE:src/data/bnd.json@@, SCH=[{"lat": 18.065105, "lon": -66.733319}, {"lat": 18.066218, "lon": -66.733121}, {"lat": 18.066176, "lon": -66.73281}, {"lat": 18.066338, "lon": -66.73242}, {"lat": 18.06622, "lon": -66.731674}, {"lat": 18.065997, "lon": -66.731713}, {"lat": 18.065961, "lon": -66.73149}, {"lat": 18.06484, "lon": -66.731689}];
const tex=new THREE.TextureLoader().load("data:image/jpeg;base64,@@BASE64:4390acc1b9a3e07815a341552d0e493db6e368e38396165f1f7632973f37a319@@");
const texOvl=new THREE.TextureLoader().load("data:image/jpeg;base64,@@BASE64:002d5073b5f5718916a66308359c7b0413b7af64da375ab9b72eeddf2ba53ea3@@");
const mat=new THREE.MeshStandardMaterial({map:tex, roughness:1, metalness:0});
const groundMat=new THREE.MeshStandardMaterial({color:0x51683f, roughness:1, metalness:0});
const mesh=new THREE.Mesh(geo, mat); mesh.scale.y=1.5; scene.add(mesh);
const pinGroup=new THREE.Group(); scene.add(pinGroup);
function labelSprite(text,color){
  const cv=document.createElement('canvas'); cv.width=512; cv.height=80; const g=cv.getContext('2d');
  g.font='bold 34px system-ui'; g.fillStyle='rgba(0,0,0,.65)';
  const w=Math.min(512,g.measureText(text).width+28); g.fillRect(0,8,w,58);
  g.fillStyle=color; g.fillText(text,14,52);
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(cv), depthTest:false}));
  sp.scale.set(180,28,1); return sp;
}
const mlist=document.getElementById('markers');
MARKERS.forEach(m=>{
  const s=new THREE.Mesh(new THREE.SphereGeometry(7,16,16), new THREE.MeshBasicMaterial({color:m.color}));
  s.position.set(m.xz[0], (m.elev-EMIN)*1.5+10, m.xz[1]); s.userData.baseY=(m.elev-EMIN);
  pinGroup.add(s);
  if(m.name.startsWith('PIN')||m.name.startsWith('Escuela')){
    const lb=labelSprite(m.name.split('(')[0].trim(), '#ffffff');
    lb.position.set(m.xz[0], (m.elev-EMIN)*1.5+34, m.xz[1]); lb.userData.baseY=(m.elev-EMIN)+26; pinGroup.add(lb);
  }
  const d=document.createElement('div');
  d.innerHTML='<span class="dot" style="background:'+m.color+'"></span>'+m.name+' — '+m.elev.toFixed(1)+' m';
  mlist.appendChild(d);
});
const site={x:80, z:-60};
function view(name){
  if(planMode) setPlanMode(false);
  controls.autoRotate=false;
  if(name==='aerial'){ camera.position.set(site.x, 950, site.z+420); controls.target.set(site.x,0,site.z); }
  if(name==='entrance'){ camera.position.set(240, 40, 760); controls.target.set(60,30,-260); }
  if(name==='street'){ camera.position.set(190.7+26, (91.45-EMIN)*1.5+4, -183.8+150); controls.target.set(190.7,(91.45-EMIN)*1.5+7,-183.8-260); }
  controls.update();
}
document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>{ 
  if(b.dataset.v==='orbit'){ if(planMode) view('aerial'); controls.autoRotate=!controls.autoRotate; controls.autoRotateSpeed=0.7; return; }
  if(b.dataset.v==='utilities'){ pressTerrainButton('elevation'); if(terrain.elevation&&!planMode) view('aerial'); return; }
  view(b.dataset.v);
});
const PLAN_FIT_MARGIN=0.06;
const planOffset=new THREE.Vector3();
let planKeyState='';
function parcelBounds(){
  return BND.reduce(function(b,p){ const xz=lonLatToXZ(p.lon,p.lat); return {minX:Math.min(b.minX,xz[0]), maxX:Math.max(b.maxX,xz[0]), minZ:Math.min(b.minZ,xz[1]), maxZ:Math.max(b.maxZ,xz[1])}; },
    {minX:Infinity, maxX:-Infinity, minZ:Infinity, maxZ:-Infinity});
}
/* The perspective camera is kept straight above the target, so the controls pan north-south and east-west. */
function holdTopDown(distance){ const p=topDownPosition(controls.target, distance); camera.position.set(p.x, p.y, p.z); controls.update(); }
function setPlanMode(on){
  planMode=on; controls.autoRotate=false; controls.enableRotate=!on;
  controls.mouseButtons.LEFT=on?THREE.MOUSE.PAN:THREE.MOUSE.ROTATE;
  controls.touches.ONE=on?THREE.TOUCH.PAN:THREE.TOUCH.ROTATE;
  document.body.classList.toggle('planMode',on);
  document.getElementById('planCamera').setAttribute('aria-pressed',String(on));
  document.getElementById('planKey').hidden=!on;
  if(!on) return;
  const b=parcelBounds();
  controls.target.set((b.minX+b.maxX)/2, 0, (b.minZ+b.maxZ)/2);
  holdTopDown(planFitDistance(b, innerWidth/innerHeight, camera.fov, PLAN_FIT_MARGIN));
  syncPlanView();
}
function planKeyMaxPx(){ return innerWidth<=550?80:120; }
function planScaleNow(){ return planViewScale(camera.position.distanceTo(controls.target), camera.fov, innerHeight); }
function updatePlanKey(){
  const mpp=planScaleNow().metresPerPixel, maxPx=planKeyMaxPx(), state=mpp.toPrecision(8)+'|'+maxPx;
  if(state===planKeyState) return;
  planKeyState=state;
  const bar=planScaleBar(mpp, maxPx); if(!bar) return;
  document.getElementById('planScaleLabel').textContent=bar.label;
  document.getElementById('planScaleBar').style.width=bar.px+'px';
  document.getElementById('planKey').setAttribute('aria-label','North arrow: up is north. Scale bar: '+bar.label+'.');
}
/* Each frame: return the camera to vertical if a lot pick moved it, then aim the plan camera to match. */
function syncPlanView(){
  const distance=camera.position.distanceTo(controls.target);
  planOffset.copy(camera.position).sub(controls.target);
  if(Math.abs(planOffset.x)>distance*1e-3 || Math.abs(planOffset.z)>distance*1e-3) holdTopDown(distance);
  aimPlanCamera(planCam, controls.target, planScaleNow().halfHeight, innerWidth/innerHeight);
  updatePlanKey();
}
/* Render the current view for saving. In plan view the north arrow, scale bar and accuracy note are drawn into the image. */
function captureViewCanvas(){
  if(planMode) syncPlanView();
  renderer.render(scene,viewCamera());
  const src=renderer.domElement; if(!planMode) return src;
  const out=document.createElement('canvas'); out.width=src.width; out.height=src.height;
  const ctx=out.getContext('2d'); ctx.drawImage(src,0,0);
  drawPlanKey(ctx, planScaleBar(planScaleNow().metresPerPixel, planKeyMaxPx()), {width:out.width, height:out.height, pixelRatio:src.width/innerWidth});
  return out;
}
window.captureViewImage=function(type,quality){ return captureViewCanvas().toDataURL(type,quality); };
document.getElementById('planCamera').onclick=function(){ if(planMode) view('aerial'); else setPlanMode(true); };
/* The Money tab's bottom bar changes height with the window; the plan key sits above it. */
new ResizeObserver(function(){ document.documentElement.style.setProperty('--bottombar-height', document.getElementById('bottombar').offsetHeight+'px'); }).observe(document.getElementById('bottombar'));
let terrain={satellite:true, overlay:false, elevation:false};
const LOTS=@@FILE:src/data/lots.json@@;
const LOTSP=LOTS.map(function(L){ return L.poly.map(function(pr){ return {lat:pr[0], lon:pr[1]}; }); });
const lotGroup=new THREE.Group(); scene.add(lotGroup);
const exEl=document.getElementById('ex');
function seatLotObj(o,v){ const pa=o.geometry.getAttribute('position'); const ll=o.userData.ll; for(let k=0;k<pa.count;k++){ pa.setY(k,(elevAt(ll[k][0],ll[k][1])-EMIN)*v+3); } pa.needsUpdate=true; o.geometry.computeBoundingSphere(); }
/* Lot outlines are flat ribbons held at a fixed width in screen pixels. WebGL lines are always one
   device pixel wide, which all but disappears on a high-density screen. A darker casing under each
   outline keeps it readable over both vegetation and pale roofs. */
const PHASE_COLOR={1:'#7dd3fc', 2:'#e9bd78'};
const LOT_LINE_STEP_M=4, LOT_LINE_WIDTH_PX=1.8, LOT_CASING_WIDTH_PX=4.2, LOT_CASING_COLOR=0x07120e, LOT_CASING_OPACITY=0.55;
/* A ribbon on the ground narrows on screen when seen nearly edge-on. It is widened to compensate, up to this
   factor, so low views such as Entrance keep visible outlines without ribbons swallowing whole lots. */
const LOT_LINE_MAX_WIDEN=6;
const lotLineViewport={value:innerHeight};
const LOT_LINE_VERTEX=[
  'attribute vec2 offsetDir; uniform float widthPx; uniform float viewportHeight; uniform float maxWiden;',
  'void main(){',
  '  vec4 world=modelMatrix*vec4(position,1.0);',
  '  vec4 clip=projectionMatrix*viewMatrix*world;',
  '  float metresPerPixel=2.0*max(clip.w,0.0)/(projectionMatrix[1][1]*viewportHeight);',
  '  vec3 across=vec3(offsetDir.x,0.0,offsetDir.y);',
  '  float alongView=dot(normalize(across),normalize(world.xyz-cameraPosition));',
  '  float widen=min(1.0/max(sqrt(max(1.0-alongView*alongView,0.0)),0.0001),maxWiden);',
  '  gl_Position=projectionMatrix*viewMatrix*vec4(world.xyz+across*(0.5*widthPx*metresPerPixel*widen),1.0);',
  '}'].join('\n');
const LOT_LINE_FRAGMENT='uniform vec3 color; uniform float opacity; void main(){ gl_FragColor=vec4(color,opacity); }';
function lotLineMaterial(color,opacity,widthPx){
  return new THREE.ShaderMaterial({uniforms:{color:{value:new THREE.Color(color)}, opacity:{value:opacity}, widthPx:{value:widthPx}, viewportHeight:lotLineViewport, maxWiden:{value:LOT_LINE_MAX_WIDEN}}, vertexShader:LOT_LINE_VERTEX, fragmentShader:LOT_LINE_FRAGMENT, transparent:true, depthWrite:false, side:THREE.DoubleSide});
}
function lotOutline(pts,ll){
  const ring=densifyRing(pts.map(function(p,i){ return [p.x,p.z,ll[i][0],ll[i][1]]; }), LOT_LINE_STEP_M);
  const offsets=ringMiterOffsets(ring);
  const position=[], offsetDir=[], index=[], vll=[];
  ring.forEach(function(p,i){
    [1,-1].forEach(function(side){ position.push(p[0],0,p[1]); offsetDir.push(offsets[i][0]*side,offsets[i][1]*side); vll.push([p[2],p[3]]); });
    const a=i*2, b=((i+1)%ring.length)*2; index.push(a,a+1,b,b,a+1,b+1);
  });
  const ribbon=new THREE.BufferGeometry();
  ribbon.setAttribute('position', new THREE.Float32BufferAttribute(position,3));
  ribbon.setAttribute('offsetDir', new THREE.Float32BufferAttribute(offsetDir,2));
  ribbon.setIndex(index);
  const outline=new THREE.Mesh(ribbon, lotLineMaterial(0xffffff,1,LOT_LINE_WIDTH_PX));
  const casing=new THREE.Mesh(ribbon, lotLineMaterial(LOT_CASING_COLOR,LOT_CASING_OPACITY,LOT_CASING_WIDTH_PX));
  casing.renderOrder=1; outline.renderOrder=2; outline.add(casing);
  outline.userData.ll=vll; outline.userData.kind='outline'; outline.userData.casing=casing;
  return outline;
}
function styleLotObject(o,color,opacity){
  if(o.userData.kind!=='outline'){ o.material.color.set(color); o.material.transparent=true; o.material.opacity=opacity; return; }
  o.material.uniforms.color.value.set(color); o.material.uniforms.opacity.value=opacity;
  o.userData.casing.material.uniforms.opacity.value=LOT_CASING_OPACITY*opacity;
}
LOTS.forEach(function(L){
  const ll=L.poly.map(function(pr){ return [pr[1],pr[0]]; });
  const pts=ll.map(function(q){ const xz=lonLatToXZ(q[0],q[1]); return new THREE.Vector3(xz[0],0,xz[1]); });
  const line=lotOutline(pts,ll);
  line.userData.phase=L.phase; line.userData.lot=L.lot; lotGroup.add(line);
  const clon=ll.reduce(function(s,q){return s+q[0];},0)/ll.length, clat=ll.reduce(function(s,q){return s+q[1];},0)/ll.length;
  const cxz=lonLatToXZ(clon,clat);
  const verts=[]; const vll=[];
  const triangles=THREE.ShapeUtils.triangulateShape(pts.map(p=>new THREE.Vector2(p.x,p.z)),[]);
  triangles.forEach(face=>face.forEach(k=>{verts.push(pts[k].x,0,pts[k].z);vll.push(ll[k]);}));
  const tri=new THREE.BufferGeometry(); tri.setAttribute('position', new THREE.Float32BufferAttribute(verts,3));
  const fill=new THREE.Mesh(tri, new THREE.MeshBasicMaterial({color:0x39ff6a, transparent:true, opacity:0.10, side:THREE.DoubleSide, depthWrite:false}));
  fill.userData.ll=vll; fill.userData.phase=L.phase; fill.userData.lot=L.lot; lotGroup.add(fill);
  const cv=document.createElement('canvas'); cv.width=128; cv.height=64; const c2=cv.getContext('2d'); c2.font='bold 44px sans-serif'; c2.textAlign='center'; c2.fillStyle='#ffe600'; c2.strokeStyle='rgba(0,0,0,0.85)'; c2.lineWidth=8; c2.strokeText(L.lot,64,46); c2.fillText(L.lot,64,46);
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(cv), transparent:true, depthTest:false}));
  sp.scale.set(26,13,1); sp.position.set(cxz[0],0,cxz[1]); sp.userData.lon=clon; sp.userData.lat=clat; sp.userData.phase=L.phase; sp.userData.lot=L.lot; lotGroup.add(sp);
});
function seatLots(){ const v=parseFloat(exEl.value); lotGroup.children.forEach(function(o){ if(o.isSprite){ o.position.y=(elevAt(o.userData.lon,o.userData.lat)-EMIN)*v+9; } else { seatLotObj(o,v); } }); }
seatLots();
exEl.addEventListener('input', seatLots);
const HOMES=@@FILE:src/data/homes.json@@;
const homeGroup=new THREE.Group(); scene.add(homeGroup);
const matBody=new THREE.MeshStandardMaterial({color:0xf3ede2, roughness:0.9});
const matRoof=new THREE.MeshStandardMaterial({color:0x707578, roughness:0.95});
const matSlab=new THREE.MeshStandardMaterial({color:0x8f9599, roughness:0.95});
const matPost=new THREE.MeshStandardMaterial({color:0x595d60, roughness:0.9});
const matPad=new THREE.MeshStandardMaterial({color:0xb3a58f, roughness:1});
function box(w,h,d,mat,x,y,z){ const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d), mat); m.position.set(x,y,z); return m; }
LOTS.forEach(function(L){
  const H=HOMES[L.lot]; if(!H) return;
  const g=new THREE.Group();
  const xz=lonLatToXZ(H.lon,H.lat); g.position.set(xz[0],0,xz[1]); g.rotation.y=H.ang;
  g.add(box(9.6,0.18,18.2,matPad,0,0.09,0));
  g.add(box(7.70,2.75,10.52,matBody,0,1.55,3.05));
  g.add(box(8.14,0.28,10.96,matRoof,0,3.06,3.05));
  g.add(box(5.91,0.22,6.50,matSlab,0,2.62,-5.26));
  [[-2.65,-8.21],[2.65,-8.21],[-2.65,-2.31],[2.65,-2.31]].forEach(function(p){ g.add(box(0.18,2.45,0.18,matPost,p[0],1.40,p[1])); });
  g.userData.pad=H.pad; g.userData.phase=L.phase; g.userData.lot=L.lot; homeGroup.add(g);
});
function seatHomes(){ const v=parseFloat(exEl.value); homeGroup.children.forEach(function(g){ g.position.y=(g.userData.pad-EMIN)*v+0.12; }); }
seatHomes();
exEl.addEventListener('input', seatHomes);
document.getElementById('hme').onclick=function(){ homeGroup.visible=!homeGroup.visible; };
function mv(id){ const v=parseFloat(document.getElementById(id).value); return isNaN(v)?0:v; }
function mfmt(x){ return "$"+Math.round(x).toLocaleString("en-US"); }
const FINANCING=@@FILE:scripts/data/financing-workbooks.json@@, LOANS=loanSummary(FINANCING);
document.getElementById("loanOut").innerHTML=loanPanelHtml(LOANS);
function mcalc(){
  let totS=0, totC=0, cum=0, peak=0, out="";
  [1,2].forEach(function(i){
    const h=mv("m_h"+i), s=h*mv("m_price"+i), c=mv("m_land"+i)+h*(mv("m_paper"+i)+mv("m_pad"+i)+mv("m_vert"+i))+mv("m_soft"+i);
    const p=s-c; totS+=s; totC+=c; cum-=c; peak=Math.min(peak,cum); cum+=s;
    out+="Phase "+i+": sales "+mfmt(s)+" · costs "+mfmt(c)+" · profit <b>"+mfmt(p)+"</b> ("+(s?(100*p/s).toFixed(1):"0")+"% margin)<br>";
  });
  out+="Total: sales "+mfmt(totS)+" · costs "+mfmt(totC)+" · profit <b>"+mfmt(totS-totC)+"</b><br>Phase-block cash exposure: "+mfmt(Math.abs(peak))+' <span class="noteText">(screening only, not a loan figure)</span>';
  document.getElementById("mOut").innerHTML=out;
  if(window.refreshScenarioLabels) window.refreshScenarioLabels();
  const bb=document.getElementById("barOut"); if(bb){ bb.innerHTML="Sales <b>"+mfmt(totS)+"</b> · Profit <b>"+mfmt(totS-totC)+"</b> · Loan peak <b>"+mfmt(LOANS.both.amount)+"</b>"; bb.title=loanBarTitle(LOANS); }
}
document.querySelectorAll("#money input").forEach(function(el){ el.addEventListener("input", mcalc); });
mcalc();
function setPhase(mode){
  lotGroup.children.forEach(function(ch){ const dim=(mode!==0 && ch.userData.phase && ch.userData.phase!==mode); if(ch.material){ ch.material.transparent=true; ch.material.opacity=dim?0.13:1.0; } });
  phaseMode=mode; homeGroup.children.forEach(function(g){ g.visible=(mode===0 || g.userData.phase===mode); }); if(window.__applyVis) window.__applyVis();
}
document.getElementById('ph1').onclick=function(){ setPhase(1); };
document.getElementById('ph2').onclick=function(){ setPhase(2); };
document.getElementById('phA').onclick=function(){ setPhase(0); };
let measureMode=false; const mPts=[]; const mSpheres=[]; let mLine=null;
const mGroup=new THREE.Group(); scene.add(mGroup);
const mMat=new THREE.LineBasicMaterial({color:0xffd60a});
const mSMat=new THREE.MeshBasicMaterial({color:0xffd60a});
function seatMeasure(){
  const v=parseFloat(exEl.value);
  mPts.forEach(function(p,i){ const xz=lonLatToXZ(p.lon,p.lat); const y=(elevAt(p.lon,p.lat)-EMIN)*v+2.5; p._xz=[xz[0],y,xz[1]]; if(mSpheres[i]) mSpheres[i].position.set(xz[0],y,xz[1]); });
  if(mLine && mPts.length===2){ mLine.geometry.setFromPoints(mPts.map(function(p){ return new THREE.Vector3(p._xz[0],p._xz[1],p._xz[2]); })); }
}
exEl.addEventListener('input', seatMeasure);
const SUMIMG="data:image/jpeg;base64,@@BASE64:c43a970387cbc48a4940f14d4898c25ec26144e93504f31d8c6bfd6538deb054@@";
document.getElementById('shot').onclick=function(){ const name=planMode?'sagrado-corazon-ii-plan.png':'sagrado-corazon-ii-view.png'; captureViewCanvas().toBlob(function(b){ if(!b) return; const a=document.createElement('a'); a.href=URL.createObjectURL(b); a.download=name; a.click(); setTimeout(function(){ URL.revokeObjectURL(a.href); }, 4000); }); };
function moneyVals(){ const r={}; [1,2].forEach(function(i){ const h=mv('m_h'+i), s=h*mv('m_price'+i), c=mv('m_land'+i)+h*(mv('m_paper'+i)+mv('m_pad'+i)+mv('m_vert'+i))+mv('m_soft'+i); r[i]={h:h, price:mv('m_price'+i), s:s, c:c, p:s-c}; }); let cum=0, peak=0; [1,2].forEach(function(i){ cum-=r[i].c; peak=Math.min(peak,cum); cum+=r[i].s; }); r.totS=r[1].s+r[2].s; r.totC=r[1].c+r[2].c; r.peak=Math.abs(peak); return r; }
document.getElementById('sum').onclick=function(){
  const M=moneyVals();
  const rows=LOTS.map(function(L){ return '<tr><td>'+L.lot+'</td><td>'+L.phase+'</td><td>'+L.block+'</td><td>'+L.area_table_m2.toFixed(2)+'</td><td>'+Math.round(L.area_table_m2*10.7639).toLocaleString()+'</td><td>'+(L.area_table_m2/3930.5).toFixed(3)+'</td><td>'+L.pad.toFixed(2)+'</td><td>'+L.cut.toLocaleString()+'</td><td>'+L.fill.toLocaleString()+'</td></tr>'; }).join('');
  const mg=function(x){ return x? (100*x).toFixed(1)+'%':'—'; };
  const html='<!DOCTYPE html><html><head><meta charset="utf-8"><title>Sagrado Corazón II — Summary</title><style>@page{size:Letter;margin:11mm}body{font-family:Arial,Helvetica,sans-serif;color:#111;font-size:11px}h1{font-size:19px;margin:0 0 2px}h2{font-size:13px;margin:12px 0 4px}.sub{color:#444;margin-bottom:8px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:2.5px 5px;text-align:right}td:first-child,th:first-child{text-align:left}.flex{display:flex;gap:12px}.flex img{width:46%}.kf{flex:1}.note{color:#555;font-size:9.5px;margin-top:8px;line-height:1.5}</style></head><body>'
  +'<h1>Urb. Sagrado Corazón II — Peñuelas, Puerto Rico</h1><div class="sub">Carr. PR-132 Km 11.0, Bo. Coto · 3D site plan &amp; pro-forma summary · '+new Date().toLocaleDateString()+'</div>'
  +'<div class="flex"><img src="'+SUMIMG+'"><div class="kf"><b>Land:</b> mother parcel 152,470 m² (38.79 cuerdas), survey of record 2013.<br><b>Phase 1:</b> finish 27 lots (181–207), 11,337.10 m² — 24 homes already built next door.<br><b>Home:</b> Casa Modelo Kahlua, 3 bd / 2 ba, TIPS panel, footprint 25 ft 3 in x 54 ft 6 in.<br><b>Phase 2:</b> 151 lots (blocks A–J, lots 1–151), 56,095.36 m², west behind Escuela Josefa Vélez Bauza — all placed on the terrain.<br><b>Earthwork (DEM est.):</b> Phase 1 — cut ≈ 1,673 m³ · fill ≈ 2,376 m³ · net import ≈ 703 m³. Phase 2 — cut ≈ 10,422 m³ · fill ≈ 9,799 m³ · net cut ≈ 623 m³.</div></div>'
  +'<h2>Money</h2><table><tr><th>Phase</th><th>Homes</th><th>Price</th><th>Sales</th><th>Costs</th><th>Profit</th><th>Margin</th></tr>'
  +[1,2].map(function(i){ const P=M[i]; return '<tr><td>Phase '+i+'</td><td>'+P.h+'</td><td>'+mfmt(P.price)+'</td><td>'+mfmt(P.s)+'</td><td>'+mfmt(P.c)+'</td><td>'+mfmt(P.p)+'</td><td>'+mg(P.s?P.p/P.s:0)+'</td></tr>'; }).join('')
  +'<tr><td><b>Total</b></td><td></td><td></td><td><b>'+mfmt(M.totS)+'</b></td><td><b>'+mfmt(M.totC)+'</b></td><td><b>'+mfmt(M.totS-M.totC)+'</b></td><td></td></tr></table>'
  +'<div style="margin-top:4px">'+loanSummaryLine(LOANS)+' Phase-block cash exposure of '+mfmt(M.peak)+' is a screening figure, not a loan or equity requirement.</div>'
  +'<h2>All lots (178)</h2><table><tr><th>Lot</th><th>Ph</th><th>Block</th><th>Area m²</th><th>Sq ft</th><th>Cuerdas</th><th>Pad EL. m</th><th>Cut m³</th><th>Fill m³</th></tr>'+rows+'</table>'
  +'<div class="note">Sources &amp; limits: terrain USGS 3DEP 1 m LiDAR DEM; parcel boundary transcribed from the 2013 survey table (sheet 2), not independently certified. Lot polygons: 200–207 placed from owner-supplied corner pins (±~2 m); 181–199 traced from the drawn plan lines (±~3 m); 1–151 (Phase 2) traced from the same plan placement (±~3–5 m, ±5–10 m far NW; a few curve-corner overlaps up to ~73 m²; wedge lots 33/47/53/67/68/75 drawn smaller than the real lots) — not survey-grade; areas shown are the plan table values. Geometry audit: '+flaggedLotCount+' of '+LOTS.length+' traced lot outlines differ from their plan-table area by more than '+AREA_FLAG_PCT+'%, so lot positions, home placement and cut/fill stay screening estimates until the boundaries are corrected. Money: Phase 1 per the Oct 2025 one-pager ($250K basis) with the $100K TIPS build estimate (November 19, 2026); Phase 2 per its cash-flow workbook. Loan peaks: both monthly loan workbooks, rebuilt month by month with decisions through '+dateLabel(LOANS.decidedThrough)+'. Cut/fill are DEM screening estimates, not a grading plan.</div>'
  +'</body></html>';
  const w=window.open('','_blank'); if(!w){ alert('Popup blocked — allow popups to open the summary.'); return; }
  w.document.write(html); w.document.close(); w.onload=function(){ w.focus(); w.print(); };
};
document.getElementById('msr').onclick=function(){ measureMode=!measureMode; this.textContent=measureMode?'Measuring… click 2 points':'Measure two points'; if(!measureMode){ mPts.length=0; mGroup.clear(); mSpheres.length=0; mLine=null; } };
const matOvl=new THREE.MeshStandardMaterial({map:texOvl, roughness:1, metalness:0});
let terrainMaterialFor = surface => ({elevation:utilMat, ground:groundMat, overlay:matOvl, satellite:mat})[surface];
function updateTerrainSurface() {
  mesh.material = terrainMaterialFor(terrainSurface(terrain));
  document.getElementById('layUtil').checked=terrain.elevation;
}
/* The three terrain buttons share one state; the rules live in nextTerrainState (src/interaction.js). */
function pressTerrainButton(button){
  terrain=nextTerrainState(terrain, button);
  updateTerrainSurface();
}
document.getElementById('tex').onclick=()=>pressTerrainButton('satellite');
document.getElementById('ovl').onclick=()=>pressTerrainButton('overlay');
const ex=document.getElementById('ex');
ex.oninput=()=>{ const v=parseFloat(ex.value); document.getElementById('exv').textContent=v;
  mesh.scale.y=v;
  pinGroup.children.forEach(o=>{ o.position.y=o.userData.baseY*v+ (o.type==='Sprite'?24:10); });
  bndGroup.children.forEach(L=>{ const pa=L.geometry.getAttribute('position'); L.userData.pts.forEach((p,i)=>{ pa.setY(i,(elevAt(p.lon,p.lat)-EMIN)*v+3); }); pa.needsUpdate=true; });
};
view('aerial');
const ray=new THREE.Raycaster(), mouse=new THREE.Vector2();
let pressedAt=null;
renderer.domElement.addEventListener('pointerdown', e=>{ pressedAt={x:e.clientX, y:e.clientY}; });
renderer.domElement.addEventListener('click', e=>{
  const pressed=pressedAt; pressedAt=null;
  if(!isClickGesture(pressed, {x:e.clientX, y:e.clientY})) return;
  mouse.x=(e.clientX/innerWidth)*2-1; mouse.y=-(e.clientY/innerHeight)*2+1;
  ray.setFromCamera(mouse, viewCamera());
  const hit=ray.intersectObject(mesh)[0]; if(!hit) return;
  const p=hit.point;
  const c=Math.max(0,Math.min(COLS-1,Math.round((p.x+W/2)/dx))), r=Math.max(0,Math.min(ROWS-1,Math.round((p.z+D/2)/dz)));
  const el=elev[r*COLS+c];
  const {lon,lat}=terrainHitCoordinates(p.x,p.z,META);
  let msg='Elevation '+el.toFixed(1)+' m ('+(el*3.28084).toFixed(0)+' ft) · '+lat.toFixed(6)+', '+lon.toFixed(6);
  const L=window.findDisplayedLot ? window.findDisplayedLot(lon,lat) : LOTS[LOTSP.findIndex(q=>inPoly(lon,lat,q))]; if(L){ msg+=' · LOT '+L.lot+' · Block '+L.block+' — '+L.area_table_m2.toFixed(2)+' m² · '+Math.round(L.area_table_m2*10.7639).toLocaleString()+' sq ft · '+(L.area_table_m2/3930.5).toFixed(3)+' cuerdas '+('· Phase '+L.phase+' · '+mfmt(mv('m_price'+L.phase)))+(window.displayedLotScreeningNote ? window.displayedLotScreeningNote(L) : ' · Pad EL. '+L.pad.toFixed(2)+' m · Cut ≈ '+L.cut.toLocaleString()+' m³ · Fill ≈ '+L.fill.toLocaleString()+' m³'); showLotCard(L); } else if(inPoly(lon,lat,SCH)) msg+=' · Escuela Josefa Vélez Bauza parcel'; else if(inPoly(lon,lat,BND)) msg+=' · inside mother parcel (Phase 2 land)';
  if(window.displayedHitReadout)msg=window.displayedHitReadout(msg,L,el);
  if(measureMode){
    if(mPts.length===2){ mPts.length=0; mGroup.clear(); mSpheres.length=0; mLine=null; }
    mPts.push({lat:lat, lon:lon});
    const sp=new THREE.Mesh(new THREE.SphereGeometry(3,12,10), mSMat); mGroup.add(sp); mSpheres.push(sp);
    if(mPts.length===2){ mLine=new THREE.Line(new THREE.BufferGeometry(), mMat); mGroup.add(mLine); }
    seatMeasure();
    if(mPts.length===2){
      const a=mPts[0]._xz, b=mPts[1]._xz, dx=b[0]-a[0], dz=b[2]-a[2];
      const dh=Math.sqrt(dx*dx+dz*dz), de=elevAt(mPts[1].lon,mPts[1].lat)-elevAt(mPts[0].lon,mPts[0].lat), d3=Math.sqrt(dh*dh+de*de);
      document.getElementById('readout').textContent='Measure: '+dh.toFixed(1)+' m ('+(dh*3.28084).toFixed(0)+' ft) horizontal · '+d3.toFixed(1)+' m slope distance · elev change '+(de>=0?'+':'')+de.toFixed(2)+' m · grade '+(dh?(Math.abs(de)/dh*100).toFixed(1):'0')+'%';
    } else {
      document.getElementById('readout').textContent='Measure: point 1 set — click a second point.';
    }
    return;
  }
  document.getElementById('readout').textContent=msg;
});
addEventListener('resize', ()=>{ camera.aspect=innerWidth/innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth,innerHeight); lotLineViewport.value=innerHeight; });

function lonLatToXZ(lon,lat){ return [ (lon-META.minlon)/(META.maxlon-META.minlon)*W - W/2, (META.maxlat-lat)/(META.maxlat-META.minlat)*D - D/2 ]; }
function elevAt(lon,lat){ const c=Math.max(0,Math.min(COLS-1,Math.round((lon-META.minlon)/(META.maxlon-META.minlon)*(COLS-1)))); const r=Math.max(0,Math.min(ROWS-1,Math.round((META.maxlat-lat)/(META.maxlat-META.minlat)*(ROWS-1)))); return elev[r*COLS+c]; }
const bndGroup=new THREE.Group(); scene.add(bndGroup);
function drawPoly(pts,color,close){
  const g=new THREE.BufferGeometry(); const arr=[];
  const seq = close? pts.concat([pts[0]]) : pts;
  seq.forEach(p=>{ const xz=lonLatToXZ(p.lon,p.lat); arr.push(xz[0], (elevAt(p.lon,p.lat)-EMIN)*1.5+3, xz[1]); });
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(arr),3));
  const line=new THREE.Line(g, new THREE.LineBasicMaterial({color:color}));
  line.userData.pts=seq; bndGroup.add(line); return line;
}
drawPoly(BND, 0xffd60a, true);
drawPoly(SCH, 0x64d2ff, true);
function inPoly(lon,lat,pts){ let inside=false; for(let i=0,j=pts.length-1;i<pts.length;j=i++){ const xi=pts[i].lon, yi=pts[i].lat, xj=pts[j].lon, yj=pts[j].lat; if(((yi>lat)!==(yj>lat)) && (lon < (xj-xi)*(lat-yi)/(yj-yi)+xi)) inside=!inside; } return inside; }

/* ===== Step 10: Jarred-matching layer — stickers, trees, cars, timeline, utilities, PAD TEST ===== */
let phaseMode=0, stage=3, layerCars=true, layerTrees=true, layerHomes=true, layerStk=true;
const exVal=function(){ return parseFloat(exEl.value); };
function centOfPolys(polys){ let sx=0, sy=0, n=0; polys.forEach(function(p){ p.forEach(function(q){ sx+=q[1]; sy+=q[0]; n++; }); }); return [sx/n, sy/n]; }
/* --- stickers (Jarred-style floating labels) --- */
const stkGroup=new THREE.Group(); scene.add(stkGroup);
function stickerSprite(line1, line2, color){
  const cv=document.createElement('canvas'); cv.width=1024; cv.height=176; const g=cv.getContext('2d');
  g.fillStyle='rgba(8,10,12,.82)'; g.beginPath(); if(g.roundRect) g.roundRect(6,10,1012,156,26); else g.rect(6,10,1012,156); g.fill();
  g.strokeStyle=color; g.lineWidth=5; g.beginPath(); if(g.roundRect) g.roundRect(6,10,1012,156,26); else g.rect(6,10,1012,156); g.stroke();
  g.textAlign='center'; g.fillStyle=color; g.font='bold 58px system-ui'; g.fillText(line1,512,78);
  g.fillStyle='#ffffff'; g.font='46px system-ui'; g.fillText(line2,512,140);
  const sp=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(cv), depthTest:false, transparent:true}));
  sp.scale.set(230,40,1); return sp;
}
function addSticker(lon, lat, l1, l2, color, lift){
  const sp=stickerSprite(l1,l2,color); const xz=lonLatToXZ(lon,lat);
  sp.userData.elev=elevAt(lon,lat); sp.userData.lift=lift||46;
  sp.position.set(xz[0], (sp.userData.elev-EMIN)*exVal()+sp.userData.lift, xz[1]);
  stkGroup.add(sp); return sp;
}
(function(){
  const p1=LOTS.filter(function(L){return L.phase===1;}), p2=LOTS.filter(function(L){return L.phase===2;});
  const c1=centOfPolys(p1.map(function(L){return L.poly;})), c2=centOfPolys(p2.map(function(L){return L.poly;}));
  let bx=0, by=0; BND.forEach(function(p){ bx+=p.lon; by+=p.lat; }); bx/=BND.length; by/=BND.length;
  let sx=0, sy=0; SCH.forEach(function(p){ sx+=p.lon; sy+=p.lat; }); sx/=SCH.length; sy/=SCH.length;
  addSticker(bx, by+0.0016, 'LAND TODAY', 'Mother parcel · 152,470 m² · 38.79 cuerdas', '#ffd60a', 60);
  addSticker(c1[0], c1[1], 'PHASE 1 · 27 HOMES', '$6.75M sales · $250K each', PHASE_COLOR[1], 52);
  addSticker(c2[0], c2[1], 'PHASE 2 · 151 HOMES', '$41.5M sales · $275K avg', PHASE_COLOR[2], 52);
  addSticker(sx, sy, 'ESCUELA', 'Josefa Vélez Bauza', '#64d2ff', 40);
  addSticker(-66.7285, 18.0609, 'PR-132', 'Carr. PR-132 · Km 11.0', '#ffffff', 34);
})();
function seatStickers(){ stkGroup.children.forEach(function(sp){ sp.position.y=(sp.userData.elev-EMIN)*exVal()+sp.userData.lift; }); }
exEl.addEventListener('input', seatStickers);
/* --- trees (dressing, Jarred-style toggle; kept off lots and the school) --- */
function mulberry(seed){ return function(){ seed|=0; seed=seed+0x6D2B79F5|0; let z=Math.imul(seed^seed>>>15,1|seed); z=z+Math.imul(z^z>>>7,61|z)^z; return ((z^z>>>14)>>>0)/4294967296; }; }
const treePts=[];
(function(){
  const rnd=mulberry(20261112);
  let lons=BND.map(function(p){return p.lon;}), lats=BND.map(function(p){return p.lat;});
  const mnlo=Math.min.apply(null,lons), mxlo=Math.max.apply(null,lons), mnla=Math.min.apply(null,lats), mxla=Math.max.apply(null,lats);
  let tries=0;
  while(treePts.length<420 && tries<6000){
    tries++;
    const lon=mnlo+rnd()*(mxlo-mnlo), lat=mnla+rnd()*(mxla-mnla);
    if(!inPoly(lon,lat,BND) || inPoly(lon,lat,SCH)) continue;
    let onLot=false;
    for(let i=0;i<LOTSP.length;i++){ if(inPoly(lon,lat,LOTSP[i])){ onLot=true; break; } }
    if(onLot) continue;
    treePts.push({lon:lon, lat:lat, s:0.75+rnd()*0.9});
  }
})();
const treeGroup=new THREE.Group(); scene.add(treeGroup);
const canopyIM=new THREE.InstancedMesh(new THREE.ConeGeometry(3.4,10,7), new THREE.MeshStandardMaterial({color:0x2e5d33, roughness:1}), Math.max(treePts.length,1));
const trunkIM=new THREE.InstancedMesh(new THREE.CylinderGeometry(0.35,0.55,3.2,5), new THREE.MeshStandardMaterial({color:0x5b4632, roughness:1}), Math.max(treePts.length,1));
treeGroup.add(canopyIM); treeGroup.add(trunkIM);
const dummy=new THREE.Object3D();
function seatTrees(){
  const v=exVal();
  treePts.forEach(function(p,i){
    const xz=lonLatToXZ(p.lon,p.lat), y=(elevAt(p.lon,p.lat)-EMIN)*v;
    dummy.rotation.set(0,0,0); dummy.scale.setScalar(p.s);
    dummy.position.set(xz[0], y+1.6*p.s, xz[1]); dummy.updateMatrix(); trunkIM.setMatrixAt(i, dummy.matrix);
    dummy.position.set(xz[0], y+(3.2+5)*p.s, xz[1]); dummy.updateMatrix(); canopyIM.setMatrixAt(i, dummy.matrix);
  });
  trunkIM.instanceMatrix.needsUpdate=true; canopyIM.instanceMatrix.needsUpdate=true;
}
seatTrees();
exEl.addEventListener('input', seatTrees);
/* --- cars in the marquesinas (dressing toggle) --- */
const carColors=[0xc0c4c8,0x8a1f1f,0x1f3f8a,0x222222,0xd8d8d8,0x3f6b35];
homeGroup.children.forEach(function(g, gi){
  if(gi%3!==0) return;
  const car=new THREE.Group(); car.userData.isCar=true;
  const body=new THREE.Mesh(new THREE.BoxGeometry(1.8,0.55,4.3), new THREE.MeshStandardMaterial({color:carColors[gi%carColors.length], roughness:0.5, metalness:0.4}));
  body.position.set(0,0.62,-5.26); car.add(body);
  const cab=new THREE.Mesh(new THREE.BoxGeometry(1.6,0.5,2.1), new THREE.MeshStandardMaterial({color:0x1a2027, roughness:0.3, metalness:0.5}));
  cab.position.set(0,1.12,-5.35); car.add(cab);
  g.add(car);
});
/* --- visibility: timeline stage x phase filter x layer toggles --- */
function applyVis(){
  homeGroup.children.forEach(function(g){
    g.visible = layerHomes && stage>=2 && (phaseMode===0 || g.userData.phase===phaseMode);
    g.children.forEach(function(ch, ci){
      if(ch.userData && ch.userData.isCar){ ch.visible = layerCars && stage===3; }
      else { ch.visible = (stage===3) || (stage===2 && ci===0); }
    });
  });
  lotGroup.visible = stage>=1 && document.getElementById('layLots').checked;
  stkGroup.visible = layerStk && stage>=1;
  treeGroup.visible = layerTrees;
}
window.__applyVis=applyVis;
const STAGES=['Today','Plat recorded','Pads ready','Finished'];
document.getElementById('tl').addEventListener('input', function(){
  stage=parseInt(this.value); document.getElementById('tlStage').textContent=STAGES[stage]; applyVis();
});
document.getElementById('layStickers').addEventListener('change', function(){ layerStk=this.checked; applyVis(); });
document.getElementById('layCars').addEventListener('change', function(){ layerCars=this.checked; applyVis(); });
document.getElementById('layTrees').addEventListener('change', function(){ layerTrees=this.checked; applyVis(); });
document.getElementById('layHomes').addEventListener('change', function(){ layerHomes=this.checked; applyVis(); });
document.getElementById('layLots').addEventListener('change', function(){ applyVis(); });
/* --- Streets & utilities: LiDAR elevation-ramp terrain (Jarred's utilities view) --- */
(function(){
  const cols=new Float32Array(COLS*ROWS*3);
  const stops=[[0.0,0x31,0x36,0x95],[0.28,0x42,0x92,0xc6],[0.48,0x41,0xab,0x5d],[0.66,0xfe,0xe0,0x8b],[0.84,0xfc,0x8d,0x59],[1.0,0xff,0xff,0xff]];
  function ramp(t){
    for(let s=0;s<stops.length-1;s++){
      const a=stops[s], b=stops[s+1];
      if(t>=a[0] && t<=b[0]){ const f=(t-a[0])/((b[0]-a[0])||1); return [ (a[1]+(b[1]-a[1])*f)/255, (a[2]+(b[2]-a[2])*f)/255, (a[3]+(b[3]-a[3])*f)/255 ]; }
    }
    return [1,1,1];
  }
  for(let i=0;i<COLS*ROWS;i++){ const c=ramp(Math.max(0,Math.min(1,pos[i*3+1]/ESPAN))); cols[i*3]=c[0]; cols[i*3+1]=c[1]; cols[i*3+2]=c[2]; }
  geo.setAttribute('color', new THREE.BufferAttribute(cols,3));
})();
const utilMat=new THREE.MeshStandardMaterial({vertexColors:true, roughness:1, metalness:0});
document.getElementById('layUtil').addEventListener('change', function(){
  if(this.checked!==terrain.elevation) pressTerrainButton('elevation');
});
/* --- scenarios (Downside / Base / Upside on price, like his scenario toggle) --- */
function setScenario(f){
  document.getElementById('m_price1').value=Math.round(250000*f);
  document.getElementById('m_price2').value=Math.round(275000*f);
  mcalc();
}
document.getElementById('scD').onclick=function(){ setScenario(0.9); };
document.getElementById('scB').onclick=function(){ setScenario(1.0); };
document.getElementById('scU').onclick=function(){ setScenario(1.1); };
/* --- PAD TEST card (Jarred's lot pop-up) --- */
function showLotCard(L){
  window.selectedLotForCard=L;
  const cy=function(m3){ return Math.round(m3*1.30795).toLocaleString('en-US'); };
  const net=L.cut-L.fill;
  const netTxt = Math.abs(net)<1 ? 'Balanced — cut ≈ fill' : (net>0 ? 'Net cut ≈ '+cy(net)+' CY to haul off' : 'Net import ≈ '+cy(-net)+' CY of fill');
  const card=document.getElementById('lotcard');
  card.innerHTML='<button class="x" onclick="document.getElementById(\'lotcard\').style.display=\'none\'">×</button>'
    +'<h3>PAD TEST — Lot '+L.lot+'</h3>'
    +'Block '+L.block+' · Phase '+L.phase+' · '+mfmt(mv('m_price'+L.phase))+'<br>'
    +'Lot: '+L.area_table_m2.toFixed(2)+' m² · '+Math.round(L.area_table_m2*10.7639).toLocaleString('en-US')+' sf · '+(L.area_table_m2/4046.86).toFixed(3)+' ac<br>'
    +'Pad elev: '+L.pad.toFixed(2)+' m ('+(L.pad*3.28084).toFixed(1)+' ft)<br>'
    +'Cut: '+cy(L.cut)+' CY · Fill: '+cy(L.fill)+' CY<br>'
    +'<b>'+netTxt+'</b><br>'
    +'Home: Casa Modelo Kahlua 25′-3″ × 54′-6″ on a graded pad<br>'
    +'<span style="color:#9a9da1">Zoning / flood layers not in the supplied data — cut/fill is a 1 m DEM screen, not a grading plan.</span>';
  card.style.display='block';
}
applyVis();


/* ===== Step 11: panel tabs — Overview / Money / Data, one page at a time ===== */
(function(){
  const siteEls=['introBox','toolsRow','overviewLayerMode','exBox','markersBox'].map(function(id){ return document.getElementById(id); });
  const moneyEl=document.getElementById('money');
  const dataEl=document.getElementById('sourcesBox');
  const btns={site:document.getElementById('tabSite'), money:document.getElementById('tabMoney'), data:document.getElementById('tabData')};
  function ptab(name){
    siteEls.forEach(function(el){ if(el) el.hidden = name!=='site'; });
    if(moneyEl) moneyEl.hidden = name!=='money';
    if(dataEl) dataEl.hidden = name!=='data';
    Object.keys(btns).forEach(function(k){ if(btns[k]) btns[k].classList.toggle('on', k===name); });
  }
  btns.site.onclick=function(){ ptab('site'); };
  btns.money.onclick=function(){ ptab('money'); };
  btns.data.onclick=function(){ ptab('data'); };
  ptab('site');
})();

(function loop(){ requestAnimationFrame(loop); controls.update(); if(planMode) syncPlanView(); renderer.render(scene,viewCamera()); })();

/* Step 12: keep visible prices synchronized with financial assumptions. */
window.refreshScenarioLabels=function(){
  [1,2].forEach(function(i){
    const old=stkGroup.children[i];
    const replacement=stickerSprite('PHASE '+i+' · '+mv('m_h'+i)+' HOMES',
      mfmt(mv('m_h'+i)*mv('m_price'+i))+' sales · '+mfmt(mv('m_price'+i))+' each',
      PHASE_COLOR[i]);
    old.material.map.dispose(); old.material.dispose();
    old.material=replacement.material;
  });
  const card=document.getElementById('lotcard');
  if(window.selectedLotForCard && card.style.display==='block') showLotCard(window.selectedLotForCard);
};
window.refreshScenarioLabels();
document.getElementById('hme').onclick=function(){
  const checkbox=document.getElementById('layHomes');
  checkbox.checked=!checkbox.checked; layerHomes=checkbox.checked;
  homeGroup.visible=true; applyVis();
};
