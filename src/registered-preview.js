/* Review candidates are separate from inherited LOTS/HOMES. No stale pads or houses are shown on moved boundaries. */
const REGISTERED_PLAN=@@FILE:src/data/registered_candidates.json@@;
const LOT_REVIEW = @@FILE:scripts/data/sheet3-lot-review.json@@;
const candidateByLot=new Map(REGISTERED_PLAN.lots.map(c=>[c.lot,c]));
const candidatePolygons=REGISTERED_PLAN.lots.map(c=>({lot:c.lot,points:c.poly.map(([lat,lon])=>({lat,lon}))}));
const candidateGroup=new THREE.Group();scene.add(candidateGroup);
const previewSwitch=document.getElementById('reviewRegistered');
const overviewLayerStatus = document.getElementById('overviewLayerStatus');
const restoreAlignedPreview = document.getElementById('restoreAlignedPreview');
const legacyShowLotCard=showLotCard,legacySourcesHTML=document.getElementById('sourcesBox').innerHTML;
const legacyAuditLegend=document.getElementById('auditLegend').textContent;
const previewEnabled=()=>previewSwitch.checked;
const alignedPlanControls = document.getElementById('alignedPlanControls');
const alignedPlanOpacity = document.getElementById('alignedPlanOpacity');
let alignedPlanMesh;

function createAlignedPlanOverlay() {
 const texture = new THREE.TextureLoader().load("data:image/png;base64,@@BASE64:sheet3-aligned-ink@@");
 texture.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());
 const material = new THREE.MeshBasicMaterial({
   map: texture,
   opacity: Number(alignedPlanOpacity.value) / 100,
   transparent: true,
   depthWrite: false,
   polygonOffset: true,
   polygonOffsetFactor: -1,
   polygonOffsetUnits: -1
 });
 // Reuse terrain UVs and inherit its vertical exaggeration.
 const overlay = new THREE.Mesh(geo, material);
 mesh.add(overlay);
 return overlay;
}

const originalTerrainMaterialFor = terrainMaterialFor;
terrainMaterialFor = surface => {
 const showPlan = previewEnabled() && surface === 'overlay';
 if (showPlan && !alignedPlanMesh) alignedPlanMesh = createAlignedPlanOverlay();
 if (alignedPlanMesh) alignedPlanMesh.visible = showPlan;
 alignedPlanControls.hidden = !showPlan;
 return originalTerrainMaterialFor(showPlan ? 'satellite' : surface);
};
alignedPlanOpacity.addEventListener('input', () => {
 alignedPlanMesh.material.opacity = Number(alignedPlanOpacity.value) / 100;
});

const ALIGNED_HOMES = @@FILE:src/data/aligned_homes.json@@;
const alignedHomeByLot = new Map(ALIGNED_HOMES.homes.map(home => [home.lot, home]));
const alignedHomeGroup = new THREE.Group();
scene.add(alignedHomeGroup);
for (const home of ALIGNED_HOMES.homes) {
 if (home.status !== 'placed') continue;
 const original = homeGroup.children.find(group => group.userData.lot === home.lot);
 const group = original.clone(true);
 // Reuse the Kahlua massing. Its original pad and decorative car belong to the earlier layout.
 group.remove(group.children[0]);
 for (const child of [...group.children]) {
   if (child.userData.isCar) group.remove(child);
 }
 group.position.set(home.x, 0, home.z);
 group.rotation.y = home.angle;
 group.userData = {lot:home.lot, phase:home.phase, conceptual:true};
 const review = home.geometry_review.length || home.front_allowance_m === 0 || home.frontage_review;
 if (review) group.traverse(child => {
   if (child.isMesh) {
     child.material = child.material.clone();
     child.material.color.set('#e9ad5c');
   }
 });
 alignedHomeGroup.add(group);
}
function seatAlignedHomes() {
 for (const group of alignedHomeGroup.children) {
   const home = alignedHomeByLot.get(group.userData.lot);
   const points = home.envelope.map(([x,z]) => terrainHitCoordinates(x,z,META));
   points.push({lat:home.lat,lon:home.lon});
   const height = Math.max(...points.map(p => elevAt(p.lon,p.lat)));
   // Lift to the sampled high side for visual seating. Design pads and earthwork remain pending.
   group.position.y = (height - EMIN) * exVal() + 3.2;
 }
}
function syncAlignedHomes() {
 alignedHomeGroup.visible = previewEnabled() && layerHomes && stage >= 2;
 homeGroup.visible = !previewEnabled();
 for (const group of alignedHomeGroup.children) {
   group.visible = phaseMode === 0 || group.userData.phase === phaseMode;
 }
}
seatAlignedHomes();
exEl.addEventListener('input', seatAlignedHomes);

REGISTERED_PLAN.lots.forEach(c=>{
 const ll=c.poly.map(([lat,lon])=>[lon,lat]);
 const pts=ll.map(([lon,lat])=>{const [x,z]=lonLatToXZ(lon,lat);return new THREE.Vector3(x,0,z);});
 const outline=lotOutline(pts,ll);outline.userData.lot=c.lot;outline.userData.phase=c.phase;candidateGroup.add(outline);
 const vertices=[],coordinates=[];
 THREE.ShapeUtils.triangulateShape(pts.map(p=>new THREE.Vector2(p.x,p.z)),[]).forEach(face=>face.forEach(i=>{
  vertices.push(pts[i].x,0,pts[i].z);coordinates.push(ll[i]);
 }));
 const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));
 const fill=new THREE.Mesh(geometry,new THREE.MeshBasicMaterial({color:0xffffff,transparent:true,opacity:.22,side:THREE.DoubleSide,depthWrite:false}));
 fill.userData={ll:coordinates,lot:c.lot,phase:c.phase};candidateGroup.add(fill);
 const canvas=document.createElement('canvas');canvas.width=128;canvas.height=64;const ctx=canvas.getContext('2d');
 ctx.font='bold 44px sans-serif';ctx.textAlign='center';ctx.strokeStyle='#10231f';ctx.lineWidth=8;ctx.fillStyle='#ffffff';ctx.strokeText(c.lot,64,46);ctx.fillText(c.lot,64,46);
 const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(canvas),transparent:true,depthTest:false}));
 sprite.userData={lat:c.label[0],lon:c.label[1],lot:c.lot,phase:c.phase};candidateGroup.add(sprite);
});
function seatCandidateLots(){
 const v=exVal();candidateGroup.children.forEach(o=>{
  if(o.isSprite){const [x,z]=lonLatToXZ(o.userData.lon,o.userData.lat);o.position.set(x,(elevAt(o.userData.lon,o.userData.lat)-EMIN)*v+9,z);}
  else seatLotObj(o,v);
 });
}
function syncCandidateLots(){
 const enabled=previewEnabled(),audit=document.getElementById('reviewAudit').checked;
 candidateGroup.visible=enabled&&stage>=1&&document.getElementById('layLots').checked;
 if(enabled)lotGroup.visible=false;
 syncAlignedHomes();
 candidateGroup.children.forEach(o=>{
  const c=candidateByLot.get(o.userData.lot),selected=window.selectedLotForCard?.lot===c.lot,dim=phaseMode!==0&&phaseMode!==c.phase;
  if(o.isSprite){const state=lotLabelState(camera.position.distanceTo(o.position),{numbersOn:document.getElementById('reviewNumbers').checked&&!dim,selected});o.visible=state.visible;o.scale.set(state.width,state.width/2,1);return;}
  const color=selected?0xffffff:c.flags.length?0xfbbf24:audit?0x72d9b0:PHASE_COLOR[c.phase];
  styleLotObject(o,color,lotOpacity(o.userData.kind==='outline',dim,audit,selected));
 });
}
seatCandidateLots();exEl.addEventListener('input',()=>{seatCandidateLots();syncCandidateLots();});
controls.addEventListener('change',syncCandidateLots);
const priorApplyVis=applyVis;applyVis=function(){priorApplyVis();syncCandidateLots();};window.__applyVis=applyVis;
window.displayedInfrastructure=()=>previewEnabled()?REGISTERED_PLAN.features:PLANINFRA.features;
window.findDisplayedLot=(lon,lat)=>previewEnabled()?lotByNumber.get(candidatePolygons.find(c=>inPoly(lon,lat,c.points))?.lot):LOTS[LOTSP.findIndex(p=>inPoly(lon,lat,p))];
window.displayedLotScreeningNote=L=>previewEnabled()?' · Concept home placement; design grading pending':' · Pad EL. '+L.pad.toFixed(2)+' m · Cut ≈ '+L.cut.toLocaleString()+' m³ · Fill ≈ '+L.fill.toLocaleString()+' m³';
window.displayedHitReadout=(message,L,elevation)=>previewEnabled()&&L?`Lot ${L.lot} · Recovered ${candidateByLot.get(L.lot).registered_area_m2.toFixed(2)} m² · Elev. ${elevation.toFixed(1)} m`:message;
showLotCard=function(L){
 if(matchMedia(COMPACT_LAYOUT_QUERY).matches&&!document.body.classList.contains('dataOrMoney')&&!document.body.classList.contains('panelClosed'))document.getElementById('togglePanel').click();
 if(!previewEnabled()){legacyShowLotCard(L);return;}
 window.selectedLotForCard=L;const c=candidateByLot.get(L.lot),card=document.getElementById('lotcard');
 const home = alignedHomeByLot.get(L.lot);
 const homeNote = home.status === 'placed'
   ? `Concept home faces ${home.street} and fits this lot. ${home.front_allowance_m ? 'A 3.5 m front allowance fits in the placement search.' : 'Front allowance needs review.'} ${home.frontage_review ? `This wedge lot turns the home ${Math.abs(home.orientation_offset_deg)}° from its frontage, so orientation needs review.` : ''} Setback rules, driveway access and design grading need review.`
   : 'Home placement needs review. No fitting envelope was found.';
 const areaNote=c.flags.includes('area_review')?'Check the printed dimensions and table area.':'Area is within 1% of the inherited table value.';
 const evidence = LOT_REVIEW.lots[L.lot];
 const evidenceNote = evidence
   ? `<details><summary>Sheet 3 review</summary><p>${evidence.finding}</p><p class="noteText">${evidence.next}</p></details>`
   : '';
 const edgeNote=c.flags.includes('parcel_edge_review')?`<p class="flag">Parcel edge review: ${c.outside_parcel_m2.toFixed(2)} m² falls outside the transcribed survey boundary. No clipping applied.</p>`:'';
 card.innerHTML=`<button class="x" id="closeLot" aria-label="Close lot">×</button><div class="eyebrow">DRAWING-ALIGNED CANDIDATE · PHASE ${c.phase}</div><h3>Lot ${L.lot} / Block ${L.block}</h3><div class="lotStats"><div>Plan table<strong>${c.plan_area_m2.toLocaleString()} m²</strong></div><div>Recovered shape<strong>${c.registered_area_m2.toLocaleString()} m²</strong></div></div><p class="${c.flags.length?'flag':'noteText'}">${c.area_difference_pct>0?'+':''}${c.area_difference_pct.toFixed(2)}% area difference. ${areaNote}</p>${edgeNote}${evidenceNote}<p>Current price <b>${mfmt(mv('m_price'+L.phase))}</b></p><p class="noteText">Recovered from sheet 3 and aligned to sheet 2 survey coordinates. Field position is not independently verified.</p><p class="noteText">${homeNote}</p><button id="lotSource">Open lotification sheet</button>`;
 card.style.display='block';document.getElementById('closeLot').onclick=()=>{card.style.display='none';window.selectedLotForCard=null;syncCandidateLots();};document.getElementById('lotSource').onclick=()=>openSheet(3);syncCandidateLots();
};
select.onchange=()=>{
 const L=lotByNumber.get(Number(select.value));if(!L)return;showLotCard(L);
 const center=previewEnabled()?candidateByLot.get(L.lot).label:[L.poly.reduce((s,p)=>s+p[0],0)/L.poly.length,L.poly.reduce((s,p)=>s+p[1],0)/L.poly.length];
 const p=terrainPoint(...center,0);controls.autoRotate=false;controls.target.copy(p);camera.position.set(p.x,p.y+250,p.z+130);controls.update();
};
function previewDataPanel(){
 const metrics = REGISTERED_PLAN.registration.metrics;
 const calle2 = REGISTERED_PLAN.streets_review.calle_2;
 const evidenceRows = Object.entries(LOT_REVIEW.lots).map(([lot, note]) =>
   `<details><summary>Lot ${lot}</summary><p>${note.finding}</p><p class="noteText">${note.next}</p></details>`).join('');
 return `<div class="eyebrow">DRAWING-ALIGNED REVIEW</div><p><b>178 recovered lot shapes</b> · 175 within 1% of their table area · 6 lots flagged for geometry review.</p><p><b>${ALIGNED_HOMES.summary.placed} concept home envelopes</b> fit within the displayed lots and face their street frontage. Orientation review: lot ${ALIGNED_HOMES.summary.orientation_review.join(', ')}. The 3.5 m front allowance is inherited from the handoff. Setback compliance, access and design grading are pending.</p><p>Lots 182, 183 and 197 need area review. Lots 187, 188 and 193 have small parcel-edge overlaps. Candidate polygons have no overlaps above 1 m².</p><p><b>Calle 2</b> now follows the centerline on sheets 3 and 5. The former trace crossed lots 16–21 for ${calle2.former_centerline_inside_lots_m} m. The corrected centerline clears those lots. The Calle 1 junction now shares the marked station after checking centerline dashes on both sheets. Outer street bends remain approximate.</p><button data-sheet="5">Read street plan</button><details><summary>Six flagged lot findings</summary>${evidenceRows}</details><details><summary>Alignment evidence &amp; limits</summary><p>Seven survey corners used for alignment; 49 additional corners checked. Sheet-to-survey agreement: ${(metrics.check.rms_m*100).toFixed(1)} cm RMS. This is document agreement, not field accuracy.</p><p>Seven southern survey corners were not located on sheet 3. Concept home envelopes have been checked for containment. Setback compliance, driveway access, pad design and earthwork remain pending. Street traces retain their drawing uncertainty; sewer cross-sheet placement is still approximate.</p></details><details open><summary>Candidate areas · m²</summary><div class="auditScroll"><table><thead><tr><th>Lot</th><th>Plan</th><th>Recovered</th><th>Δ</th></tr></thead><tbody>${REGISTERED_PLAN.lots.slice().sort((a,b)=>b.flags.length-a.flags.length||Math.abs(b.area_difference_pct)-Math.abs(a.area_difference_pct)).map(c=>`<tr><td>${c.lot}${c.flags.length?' *':''}</td><td>${c.plan_area_m2.toFixed(1)}</td><td>${c.registered_area_m2.toFixed(1)}</td><td>${c.area_difference_pct.toFixed(2)}%</td></tr>`).join('')}</tbody></table></div></details><p class="noteText">* Review flag. Turn off Survey-aligned preview to compare the inherited traces and their original audit.</p><button data-sheet="2">Read original survey</button>`;
}
function changePreview(){
 const enabled=previewEnabled();
 overviewLayerStatus.textContent = enabled
   ? `Homes shows ${ALIGNED_HOMES.summary.placed} concept placements on these lots. Amber homes need geometry or frontage review. All placements use the handoff’s 3.5 m front allowance. Design grading is pending.`
   : 'Original layout shown. Home positions and grading use the earlier lot traces.';
 restoreAlignedPreview.hidden = enabled;
 for(const id of ['layCars','sum']){const el=document.getElementById(id);el.disabled=enabled;el.title=enabled?'Available with inherited traces only; placements and exports have not been updated for the candidates.':'';}
 if (enabled) {
   layerCars = false;
   document.getElementById('layCars').checked = false;
   terrain = {...terrain, overlay:false};
 } else {
   homeGroup.visible = true;
 }
 document.getElementById('previewStatus').textContent=enabled?'178 recovered lots · 6 geometry flags. Concept homes available. Design grading and setback review are pending. Turn off to compare inherited traces.':'Showing inherited traces, home placement and terrain estimates.';
 document.getElementById('auditLegend').textContent=enabled?'Amber: area or parcel-edge review. Area discrepancy colors agreeing candidates green. Document alignment is not field verification.':legacyAuditLegend;
 const sources=document.getElementById('sourcesBox');sources.innerHTML=enabled?previewDataPanel():legacySourcesHTML;sources.querySelectorAll('[data-sheet]').forEach(b=>b.onclick=()=>openSheet(Number(b.dataset.sheet)));
 select.querySelectorAll('option').forEach(o=>{const L=lotByNumber.get(Number(o.value));if(L)o.textContent=`Lot ${L.lot} · ${L.block}${(enabled?candidateByLot.get(L.lot).flags.length:isAreaFlagged(L.lot))?' · review':''}`;});
 updateTerrainSurface();
 drawInfrastructure();applyVis();syncToggleButtons();
 if(window.selectedLotForCard)showLotCard(window.selectedLotForCard);
 document.getElementById('readout').textContent=enabled?'Drawing-aligned review · click a lot to inspect its recovered shape.':'Inherited traces · click the terrain for elevation…';
}
restoreAlignedPreview.onclick = () => {
 previewSwitch.checked = true;
 changePreview();
 document.getElementById('ovl').focus();
};
previewSwitch.addEventListener('change',changePreview);
document.addEventListener('change',syncCandidateLots);
['tabSite','tabMoney','tabData'].forEach(id=>document.getElementById(id).addEventListener('click',()=>document.body.classList.toggle('dataOrMoney',id!=='tabSite')));
changePreview();
layerHomes = true;
document.getElementById('layHomes').checked = true;
applyVis();
syncToggleButtons();
const candidateCard=document.getElementById('lotcard');
new ResizeObserver(()=>document.documentElement.style.setProperty('--lotcard-height',candidateCard.offsetHeight+'px')).observe(candidateCard);
