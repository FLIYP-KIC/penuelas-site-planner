/* Plan-backed review layer. Original geometry is retained; audit never resizes a legal parcel. */
const PLANINFRA=@@FILE:src/data/planinfra.json@@;
const PLAN_SHEETS=@@FILE:src/data/plan_sheets.json@@;
const AUDITED_LOTS=@@FILE:src/data/audited_lots.json@@;
const SEWER_NETWORK=@@FILE:scripts/data/sewer-network.json@@;
const ELECTRICAL_NETWORK=@@FILE:scripts/data/electrical-network.json@@;
const STORM_NETWORK=@@FILE:scripts/data/storm-network.json@@;
const HOME_ECONOMICS=@@FILE:scripts/data/home-economics.json@@;
const byAudit=new Map(AUDITED_LOTS.map(l=>[l.lot,l]));
const lotByNumber=new Map(LOTS.map(l=>[l.lot,l]));
/* Area-difference bands, in percent of the plan-table area. */
const AREA_FLAG_PCT=20, AREA_WATCH_PCT=10;
const isAreaFlagged=lot=>Math.abs(byAudit.get(lot).area_delta_pct)>AREA_FLAG_PCT;
const flaggedLotCount=AUDITED_LOTS.filter(l=>isAreaFlagged(l.lot)).length;
/* Fills are strong enough to read on imagery; outlines are constant-width ribbons built in viewer.js. */
const LOT_COLOR={phase1:PHASE_COLOR[1],phase2:PHASE_COLOR[2],selected:0xffffff,flagged:0xfb7185,watch:0xfbbf24,agrees:0x72d9b0};
const LOT_OPACITY={line:1,lineDimmed:.15,fill:.22,fillAudit:.45,fillSelected:.4,fillDimmed:.04};
function lotColor(L,audit,selected){
 if(selected)return LOT_COLOR.selected;
 if(!audit)return L.phase===1?LOT_COLOR.phase1:LOT_COLOR.phase2;
 const delta=Math.abs(byAudit.get(L.lot).area_delta_pct);
 return delta>AREA_FLAG_PCT?LOT_COLOR.flagged:delta>AREA_WATCH_PCT?LOT_COLOR.watch:LOT_COLOR.agrees;
}
function lotOpacity(isOutline,dim,audit,selected){
 if(isOutline)return dim?LOT_OPACITY.lineDimmed:LOT_OPACITY.line;
 if(dim)return LOT_OPACITY.fillDimmed;
 return selected?LOT_OPACITY.fillSelected:audit?LOT_OPACITY.fillAudit:LOT_OPACITY.fill;
}
const infraGroups={street:new THREE.Group(),sewer:new THREE.Group(),storm:new THREE.Group(),primaryPower:new THREE.Group(),secondaryPower:new THREE.Group(),water:new THREE.Group(),area:new THREE.Group()};
Object.values(infraGroups).forEach(g=>scene.add(g));
function terrainPoint(lat,lon,lift){const xz=lonLatToXZ(lon,lat);return new THREE.Vector3(xz[0],(elevAt(lon,lat)-EMIN)*exVal()+lift,xz[1]);}
function drawInfrastructure(){
 Object.values(infraGroups).forEach(g=>{while(g.children.length){const o=g.children.pop();o.geometry?.dispose();o.material?.dispose();}});
 (window.displayedInfrastructure ? window.displayedInfrastructure() : PLANINFRA.features).forEach(f=>{
  if(f.point){const m=new THREE.Mesh(new THREE.CylinderGeometry(f.radius||1.2,f.radius||1.2,.5,16),new THREE.MeshBasicMaterial({color:f.color,depthTest:false,transparent:true,opacity:.95}));m.position.copy(terrainPoint(...f.coordinates[0],3.6));m.renderOrder=6;infraGroups[f.kind].add(m);return;}
  const pts=[];const coords=f.kind==='area'?f.coordinates.concat([f.coordinates[0]]):f.coordinates;
  for(let i=0;i<coords.length-1;i++){
   const a=coords[i],b=coords[i+1];const steps=Math.max(2,Math.ceil(terrainPoint(...a,0).distanceTo(terrainPoint(...b,0))/3));
   for(let j=0;j<steps;j++){let t=j/steps;pts.push(terrainPoint(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,f.kind==='street'?2.1:3.3));}
  }
  pts.push(terrainPoint(...coords[coords.length-1],f.kind==='street'?2.1:3.3));
  const col=f.color??(f.kind==='street'?0xe2d3b7:f.kind==='sewer'?0xf472b6:f.kind==='storm'?0x38bdf8:0x78dac6);
  const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:col,depthTest:false,transparent:true,opacity:.9}));line.renderOrder=5;infraGroups[f.kind].add(line);
  if(f.width){
   const vs=[],w=f.width/2;
   for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],dx=b.x-a.x,dz=b.z-a.z,n=Math.hypot(dx,dz)||1,wx=-dz/n*w,wz=dx/n*w;
    vs.push(a.x+wx,a.y,a.z+wz,a.x-wx,a.y,a.z-wz,b.x+wx,b.y,b.z+wz,b.x+wx,b.y,b.z+wz,a.x-wx,a.y,a.z-wz,b.x-wx,b.y,b.z-wz);}
   const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(vs,3));
   const ribbon=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:col,depthTest:false,transparent:true,opacity:.95,side:THREE.DoubleSide}));ribbon.renderOrder=6;infraGroups[f.kind].add(ribbon);
  }
  if(f.kind==='street'){
   const vs=[];
   for(let i=0;i<pts.length-1;i++){const a=pts[i],b=pts[i+1],dx=b.x-a.x,dz=b.z-a.z,n=Math.hypot(dx,dz)||1,wx=-dz/n*2.4,wz=dx/n*2.4;
    vs.push(a.x+wx,a.y,a.z+wz,a.x-wx,a.y,a.z-wz,b.x+wx,b.y,b.z+wz,b.x+wx,b.y,b.z+wz,a.x-wx,a.y,a.z-wz,b.x-wx,b.y,b.z-wz);}
   const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(vs,3));
   infraGroups.street.add(new THREE.Mesh(geo,new THREE.MeshBasicMaterial({color:0xb7a586,transparent:true,opacity:.62,side:THREE.DoubleSide,depthWrite:false})));
  }
 });
}
drawInfrastructure();exEl.addEventListener('input',drawInfrastructure);
function syncReviewLayers(){
 infraGroups.street.visible=document.getElementById('reviewRoads').checked;
 infraGroups.sewer.visible=document.getElementById('reviewSewer').checked;
 infraGroups.storm.visible=document.getElementById('reviewStorm').checked;
 infraGroups.primaryPower.visible=document.getElementById('reviewPrimaryPower').checked;
 infraGroups.secondaryPower.visible=document.getElementById('reviewSecondaryPower').checked;
 infraGroups.water.visible=document.getElementById('reviewWater').checked;
 document.getElementById('openElectricalData').hidden=!document.getElementById('reviewRegistered').checked||!(infraGroups.primaryPower.visible||infraGroups.secondaryPower.visible);
 infraGroups.area.visible=document.getElementById('reviewAreas').checked;
 pinGroup.visible=document.getElementById('reviewPins').checked;
 const audit=document.getElementById('reviewAudit').checked;
 lotGroup.children.forEach(o=>{
  if(o.isSprite)return;
  const L=lotByNumber.get(o.userData.lot),selected=window.selectedLotForCard?.lot===L.lot;
  const dim=phaseMode!==0&&L.phase!==phaseMode;
  styleLotObject(o,lotColor(L,audit,selected),lotOpacity(o.userData.kind==='outline',dim,audit,selected));
 });
 updateLotLabels();
}
/* Lot numbers are lot-sized, so they are only drawn once the camera is close enough to read them. */
function updateLotLabels(){
 const numbersOn=document.getElementById('reviewNumbers').checked;
 lotGroup.children.forEach(o=>{
  if(!o.isSprite)return;
  const selected=window.selectedLotForCard?.lot===o.userData.lot;
  const state=lotLabelState(camera.position.distanceTo(o.position),{numbersOn,selected});
  o.visible=state.visible;o.scale.set(state.width,state.width/2,1);
 });
}
controls.addEventListener('change',updateLotLabels);
['reviewRoads','reviewSewer','reviewStorm','reviewPrimaryPower','reviewSecondaryPower','reviewWater','reviewAreas','reviewPins','reviewAudit','reviewNumbers'].forEach(id=>document.getElementById(id).onchange=syncReviewLayers);
const originalApplyVis=applyVis;applyVis=function(){originalApplyVis();syncReviewLayers();};window.__applyVis=applyVis;
const originalShowLot=showLotCard;
showLotCard=function(L){
 window.selectedLotForCard=L;const a=byAudit.get(L.lot),delta=a.area_delta_pct;
 const card=document.getElementById('lotcard');card.innerHTML=`<button class="x" id="closeLot" aria-label="Close lot">×</button><div class="eyebrow">LOT REVIEW · PHASE ${L.phase}</div><h3>Lot ${L.lot} / Block ${L.block}</h3><div class="lotStats"><div>Plan table<strong>${L.area_table_m2.toLocaleString()} m²</strong></div><div>Drawn polygon<strong>${a.computed_area_m2.toLocaleString()} m²</strong></div></div><p class="${isAreaFlagged(L.lot)?'flag':'noteText'}">${delta>0?'+':''}${delta}% area difference. ${isAreaFlagged(L.lot)?'Boundary retrace required.':'Area agreement does not verify location.'}</p>${homeEconomicsHtml(HOME_ECONOMICS,L.lot,L.phase,mv('m_price'+L.phase))}<details><summary>Terrain screening</summary><p>Pad ${L.pad.toFixed(2)} m · cut ≈ ${L.cut} m³ · fill ≈ ${L.fill} m³. Inherited estimates for the existing trace, not design grading.</p></details><p class="noteText">Approximate traced geometry. Original lotification and field control govern.</p><button id="lotSource">Open lotification sheet</button>`;
 card.style.display='block';document.getElementById('closeLot').onclick=()=>{card.style.display='none';window.selectedLotForCard=null;syncReviewLayers();};document.getElementById('lotSource').onclick=()=>openSheet(3);syncReviewLayers();
};
const select=document.getElementById('lotSelect');
LOTS.slice().sort((a,b)=>a.lot-b.lot).forEach(L=>{const o=document.createElement('option');o.value=L.lot;o.textContent=`Lot ${L.lot} · ${L.block}${isAreaFlagged(L.lot)?' · review area':''}`;select.appendChild(o);});
select.onchange=()=>{const L=LOTS.find(l=>String(l.lot)===select.value);if(!L)return;showLotCard(L);const lat=L.poly.reduce((s,p)=>s+p[0],0)/L.poly.length,lon=L.poly.reduce((s,p)=>s+p[1],0)/L.poly.length;const p=terrainPoint(lat,lon,0);controls.autoRotate=false;controls.target.copy(p);camera.position.set(p.x,p.y+250,p.z+130);controls.update();};
const picker=document.getElementById('sheetSelect');PLAN_SHEETS.forEach(s=>{const o=document.createElement('option');o.value=s.page;o.textContent=`${String(s.page).padStart(2,'0')} · ${s.title}`;picker.appendChild(o);});
function openSheet(page){document.getElementById('planDrawer').hidden=false;picker.value=page;showSheet();}
function showSheet(){const s=PLAN_SHEETS[Number(picker.value)-1];document.getElementById('sheetImage').src=s.src;document.getElementById('sheetImage').alt=`Sheet ${s.page}: ${s.title}`;document.getElementById('sheetCaption').textContent=`Sheet ${s.page} of 30 · ${s.title} · Original drawing proportions. Drawing sheet; not a georeferenced overlay.`;}
picker.onchange=showSheet;document.getElementById('closeSheet').onclick=()=>document.getElementById('planDrawer').hidden=true;
document.getElementById('sheetZoom').onchange=function(){document.getElementById('sheetImage').style.width=this.value==='fit'?'100%':this.value+'px';};
document.querySelectorAll('[data-sheet]').forEach(b=>b.onclick=()=>openSheet(Number(b.dataset.sheet)));
document.getElementById('openPermits').onclick=()=>document.getElementById('permitDrawer').hidden=false;
document.getElementById('closePermits').onclick=()=>document.getElementById('permitDrawer').hidden=true;
addEventListener('keydown',e=>{if(e.key==='Escape'){document.getElementById('planDrawer').hidden=true;document.getElementById('permitDrawer').hidden=true;}});
const auditRows=LOTS.map(L=>({...L,...byAudit.get(L.lot)})).sort((a,b)=>Math.abs(b.area_delta_pct)-Math.abs(a.area_delta_pct));
document.getElementById('auditBody').innerHTML=auditRows.map(l=>`<tr><td>${l.lot}</td><td>${l.area_table_m2.toFixed(1)}</td><td>${l.computed_area_m2.toFixed(1)}</td><td>${l.area_delta_pct}%</td></tr>`).join('');
document.getElementById('auditCount').textContent=flaggedLotCount;
['tabSite','tabMoney','tabData'].forEach(id=>document.getElementById(id).addEventListener('click',()=>{document.body.classList.toggle('moneyMode',id==='tabMoney');}));
// Clean defaults: geometry and planned routes, without decorative objects obscuring the evidence.
layerCars=false;layerTrees=false;layerStk=false;layerHomes=false;
['layCars','layTrees','layStickers','layHomes'].forEach(id=>document.getElementById(id).checked=false);
document.getElementById('ex').value='1';document.getElementById('ex').dispatchEvent(new Event('input'));
syncReviewLayers();applyVis();

document.getElementById('togglePanel').onclick=function(){const closed=document.body.classList.toggle('panelClosed');this.textContent=closed?'Show panel':'Hide panel';};
document.getElementById('toggleLayers').onclick=function(){const closed=document.getElementById('layers').classList.toggle('layersClosed');this.textContent=closed?'Show layers':'Hide layers';};
/* Toggle buttons report their real state. Listening on the document runs after each button's own handler. */
function syncToggleButtons(){
 const shown=terrainPressed(terrain),pressed={tex:shown.satellite,ovl:shown.overlay,hme:layerHomes,msr:measureMode};
 Object.entries(pressed).forEach(([id,on])=>document.getElementById(id).setAttribute('aria-pressed',String(on)));
 document.querySelector('[data-v="orbit"]').setAttribute('aria-pressed',String(controls.autoRotate));
 document.querySelector('[data-v="utilities"]').setAttribute('aria-pressed',String(shown.elevation));
}
document.addEventListener('click',syncToggleButtons);document.addEventListener('change',syncToggleButtons);syncToggleButtons();
/* On a phone the two panels cover the whole map, so start with the map visible. */
const COMPACT_LAYOUT_QUERY='(max-width: 550px)'; // the stylesheet's phone breakpoint
if(matchMedia(COMPACT_LAYOUT_QUERY).matches){document.getElementById('togglePanel').click();document.getElementById('toggleLayers').click();}
