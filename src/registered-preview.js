/* Review candidates are separate from inherited LOTS/HOMES. No stale pads or houses are shown on moved boundaries. */
const REGISTERED_PLAN=@@FILE:src/data/registered_candidates.json@@;
const LOT_REVIEW = @@FILE:scripts/data/sheet3-lot-review.json@@;
const SURVEY_PARCEL_AREA_M2=152470; // Printed on the 2013 survey of record.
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

const ALIGNED_HOMES = @@FILE:src/data/kahlua_homes.json@@;
const ALIGNED_EARTHWORK = @@FILE:src/data/aligned_earthwork.json@@;
const ALIGNED_SHEET4 = @@FILE:src/data/sheet4_comparison.json@@;
const LOT_UTILITIES = @@FILE:scripts/data/lot-utilities.json@@;
const easementSwitch = document.getElementById('reviewEasements');
const lotUtilityOverlay = createLotUtilityOverlay(scene, LOT_UTILITIES, terrainPoint);
exEl.addEventListener('input', lotUtilityOverlay.draw);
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
 poseAlignedHome(group, home);
 group.userData = {lot:home.lot, phase:home.phase, conceptual:true};
 const review = home.geometry_review.length || home.model_review || home.frontage_review;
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
   // Lift to the sampled high side for visual seating. This height is not a pad elevation.
   group.userData.displayGroundM = height;
   group.position.y = (height - EMIN) * exVal() + 0.35;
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
 lotUtilityOverlay.sync(enabled&&easementSwitch.checked,layerHomes&&stage>=2,phaseMode,window.selectedLotForCard?.lot);
 candidateGroup.children.forEach(o=>{
  const c=candidateByLot.get(o.userData.lot),selected=window.selectedLotForCard?.lot===c.lot,dim=phaseMode!==0&&phaseMode!==c.phase;
  if(o.isSprite){const state=lotLabelState(camera.position.distanceTo(o.position),{numbersOn:document.getElementById('reviewNumbers').checked&&!dim,selected});o.visible=state.visible&&window.kahluaReviewActiveLot!==c.lot;o.scale.set(state.width,state.width/2,1);return;}
  const color=selected?0xffffff:c.flags.length?0xfbbf24:audit?0x72d9b0:PHASE_COLOR[c.phase];
  styleLotObject(o,color,lotOpacity(o.userData.kind==='outline',dim,audit,selected));
  // Filled map surfaces are raised for aerial legibility and can mask a facade at eye level.
  o.visible=window.kahluaReviewMode!=='street'||o.userData.kind==='outline';
 });
}
seatCandidateLots();exEl.addEventListener('input',()=>{seatCandidateLots();syncCandidateLots();});
controls.addEventListener('change',syncCandidateLots);
const priorApplyVis=applyVis;applyVis=function(){priorApplyVis();syncCandidateLots();};window.__applyVis=applyVis;
window.displayedInfrastructure=()=>previewEnabled()?REGISTERED_PLAN.features.filter(f=>f.kind!=='sewer').concat(sewerFeatures(SEWER_NETWORK),stormFeatures(STORM_NETWORK),electricalFeatures(ELECTRICAL_NETWORK),waterFeatures(LOT_UTILITIES.water)):PLANINFRA.features;
window.findDisplayedLot=(lon,lat)=>previewEnabled()?lotByNumber.get(candidatePolygons.find(c=>inPoly(lon,lat,c.points))?.lot):LOTS[LOTSP.findIndex(p=>inPoly(lon,lat,p))];
window.displayedLotScreeningNote=L=>previewEnabled()?lotEarthworkReadout(ALIGNED_EARTHWORK,L.lot):' · Pad EL. '+L.pad.toFixed(2)+' m · Cut ≈ '+L.cut.toLocaleString()+' m³ · Fill ≈ '+L.fill.toLocaleString()+' m³';
window.displayedHitReadout=(message,L,elevation)=>previewEnabled()&&L?`Lot ${L.lot} · Recovered ${candidateByLot.get(L.lot).registered_area_m2.toFixed(2)} m² · Elev. ${elevation.toFixed(1)} m`:message;
showLotCard=function(L){
 if(matchMedia(COMPACT_LAYOUT_QUERY).matches&&!document.body.classList.contains('dataOrMoney')&&!document.body.classList.contains('panelClosed'))document.getElementById('togglePanel').click();
 if(!previewEnabled()){legacyShowLotCard(L);return;}
 window.selectedLotForCard=L;const c=candidateByLot.get(L.lot),card=document.getElementById('lotcard');
 const home = alignedHomeByLot.get(L.lot);
 const homeNote = home.status === 'placed'
   ? `${homePlacementNote(home)} ${drivewayNote(home)} Legal setbacks and driveway rules are not verified.`
   : homePlacementNote(home);
 const printedBasis=c.area_basis==='printed_dimensions';
 const areaNote=c.flags.includes('area_review')?'Check the printed dimensions and table area.':printedBasis?`Area follows the printed dimensions. The plan table prints ${c.plan_area_m2.toLocaleString()} m².`:'Area is within 1% of the plan table.';
 const evidence = LOT_REVIEW.resolved[L.lot];
 const openEdges = LOT_REVIEW.dimension_notes.filter(note=>note.lot===L.lot&&note.status==='confirm');
 const evidenceNote = (evidence
   ? `<details><summary>Sheet 3 review</summary><p>${evidence.finding}</p><p class="noteText">${evidence.outcome}</p></details>`
   : '')+(openEdges.length
   ? `<details><summary>Printed length to confirm</summary>${openEdges.map(note=>`<p class="noteText">${note.note}</p>`).join('')}</details>`
   : '');
 const edgeNote=c.flags.includes('parcel_edge_review')?`<p class="flag">Parcel edge review: ${c.outside_parcel_m2.toFixed(2)} m² falls outside the transcribed survey boundary. No clipping applied.</p>`:'';
 card.innerHTML=`<button class="x" id="closeLot" aria-label="Close lot">×</button><div class="eyebrow">DRAWING-ALIGNED CANDIDATE · PHASE ${c.phase}</div><h3>Lot ${L.lot} / Block ${L.block}</h3>${utilityLotHtml(LOT_UTILITIES,L.lot)}<div class="lotStats"><div>${printedBasis?'Printed dimensions':'Plan table'}<strong>${c.reference_area_m2.toLocaleString()} m²</strong></div><div>Recovered shape<strong>${c.registered_area_m2.toLocaleString()} m²</strong></div></div><p class="${c.flags.length?'flag':'noteText'}">${c.area_difference_pct>0?'+':''}${c.area_difference_pct.toFixed(2)}% area difference. ${areaNote}</p>${edgeNote}${evidenceNote}${homeEconomicsHtml(HOME_ECONOMICS,L.lot,L.phase,mv('m_price'+L.phase))}<p class="noteText">Recovered from sheet 3 and aligned to sheet 2 survey coordinates. Field position is not independently verified.</p><p class="noteText">${homeNote}</p>${lotEarthworkCard(ALIGNED_EARTHWORK,L.lot)}<p class="noteText">${lotSheet4Note(ALIGNED_SHEET4,L.lot)}</p><button id="lotSource">Open lotification sheet</button>`;
 card.style.display='block';document.getElementById('closeLot').onclick=()=>{card.style.display='none';window.selectedLotForCard=null;syncCandidateLots();};document.getElementById('lotSource').onclick=()=>openSheet(3);syncCandidateLots();
 card.querySelectorAll('[data-sheet]').forEach(b=>b.onclick=()=>openSheet(Number(b.dataset.sheet)));
 card.querySelector('[data-utility-map]').onclick=()=>focusLotUtilities(c.label);
};
function focusLotUtilities(center){
 easementSwitch.checked=true;
 layerHomes=true;document.getElementById('layHomes').checked=true;
 setPlanMode(true);
 const compact=matchMedia(COMPACT_LAYOUT_QUERY).matches;
 const distance=compact?180:120;
 const target=terrainPoint(...center,0);
 if(compact) target.z+=planViewScale(distance,camera.fov,innerHeight).halfHeight*.48;
 controls.target.copy(target);holdTopDown(distance);syncPlanView();applyVis();syncToggleButtons();
}
select.onchange=()=>{
 const L=lotByNumber.get(Number(select.value));if(!L)return;showLotCard(L);
 const center=previewEnabled()?candidateByLot.get(L.lot).label:[L.poly.reduce((s,p)=>s+p[0],0)/L.poly.length,L.poly.reduce((s,p)=>s+p[1],0)/L.poly.length];
 const p=terrainPoint(...center,0);controls.autoRotate=false;controls.target.copy(p);camera.position.set(p.x,p.y+250,p.z+130);controls.update();
};
function previewDataPanel(){
 const metrics = REGISTERED_PLAN.registration.metrics;
 const summary = REGISTERED_PLAN.summary;
 const straight = REGISTERED_PLAN.dimension_review.by_edge_type.corner;
 const evidenceRows = Object.entries(LOT_REVIEW.resolved).map(([lot, note]) =>
   `<details><summary>Lot ${lot}</summary><p>${note.finding}</p><p class="noteText">${note.outcome}</p></details>`).join('');
 const confirmRows = LOT_REVIEW.dimension_notes.filter(note=>note.status==='confirm').map(note=>`<p class="noteText"><b>Lot ${note.lot}.</b> ${note.note}</p>`).join('');
 return `<div class="eyebrow">DRAWING-ALIGNED REVIEW</div><p><b>${summary.project_lots} recovered lot shapes</b> · ${summary.area_agrees_within_one_percent} within 1% of their printed area · ${summary.lots_with_review_flags} flagged for geometry review.</p><p><b>${straight.agrees} of ${straight.agrees+straight.differs+straight.label_elsewhere} labelled straight lot edges</b> match their printed length within ${Math.round(straight.tolerance_m*100)} cm.</p><p><b>${ALIGNED_HOMES.summary.placed} drawing-based home outlines</b> fit within the displayed lots and face their street frontage. ${ALIGNED_HOMES.summary.access.clear} driveways reach their street in a geometric screening with a ${ALIGNED_HOMES.assumptions.driveway_lane_width_m.toFixed(1)} m lane. Orientation review: lot ${ALIGNED_HOMES.summary.orientation_review.join(', ')}. The 3.5 m front allowance is the owner's planning assumption, not a verified legal setback.</p>${earthworkPanelHtml(ALIGNED_EARTHWORK,ALIGNED_SHEET4)}<p>Recovered lots do not overlap. Lot 197 follows its printed dimensions. The engineer should confirm its area table value.</p><p><b>Streets</b> run midway between the printed lot frontages. On the nine streets with enough drawn centerline dashes to check, they agree within 7 cm. Ribbons show position, not pavement width.</p><button data-sheet="5">Read street plan</button><details><summary>Resolved lot findings</summary>${evidenceRows}</details><details><summary>Printed lengths to confirm</summary>${confirmRows}</details><details><summary>Alignment evidence &amp; limits</summary><p>Seven survey corners used for alignment; 49 additional corners checked. Sheet-to-survey agreement: ${(metrics.check.rms_m*100).toFixed(1)} cm RMS. This is document agreement, not field accuracy.</p><p>Seven southern survey corners were not located on sheet 3. No field check has been made. Concept home envelopes and driveway reach have been checked on the documents. Legal setbacks, driveway rules and driveway slopes are not verified. ${earthworkStatusSentence(ALIGNED_EARTHWORK)} Sewer cross-sheet placement is still approximate.</p></details><details open><summary>Candidate areas · m²</summary><div class="auditScroll"><table><thead><tr><th>Lot</th><th>Printed</th><th>Recovered</th><th>Δ</th></tr></thead><tbody>${REGISTERED_PLAN.lots.slice().sort((a,b)=>b.flags.length-a.flags.length||Math.abs(b.area_difference_pct)-Math.abs(a.area_difference_pct)).map(c=>`<tr><td>${c.lot}${c.flags.length?' *':''}</td><td>${c.reference_area_m2.toFixed(1)}</td><td>${c.registered_area_m2.toFixed(1)}</td><td>${c.area_difference_pct.toFixed(2)}%</td></tr>`).join('')}</tbody></table></div></details><p class="noteText">* Review flag. Turn off Survey-aligned preview to compare the inherited traces and their original audit.</p><button data-sheet="2">Read original survey</button>`;
}
// macOS can hide scrollbars. Show the run-table hint only when columns extend past the panel.
const runTableObserver = new ResizeObserver(entries => {
  for (const { target } of entries) {
    target.previousElementSibling.hidden = target.scrollWidth <= target.clientWidth;
  }
});
function changePreview(){
 const enabled=previewEnabled();
 overviewLayerStatus.textContent = enabled
   ? `Homes shows ${ALIGNED_HOMES.summary.placed} drawing-based placements on these lots. Amber homes need geometry or frontage review. Front-allowance and driveway review flags are listed below. ${earthworkStatusSentence(ALIGNED_EARTHWORK)}`
   : 'Original layout shown. Home positions and grading use the earlier lot traces.';
 restoreAlignedPreview.hidden = enabled;
 const carsToggle=document.getElementById('layCars');carsToggle.disabled=enabled;carsToggle.title=enabled?'Cars belong to the inherited layout.':'';
 for(const id of ['reviewPrimaryPower','reviewSecondaryPower']){
   const toggle=document.getElementById(id);toggle.disabled=!enabled;
   toggle.title=enabled?'':'Electrical linework is registered to the survey-aligned view.';
 }
 easementSwitch.disabled=!enabled;
 document.getElementById('reviewWater').disabled=!enabled;
 const stormToggle=document.getElementById('reviewStorm');stormToggle.disabled=!enabled;stormToggle.title=enabled?'':'Storm drainage is read for the survey-aligned view only.';
 if (enabled) {
   layerCars = false;
   document.getElementById('layCars').checked = false;
   terrain = {...terrain, overlay:false};
 } else {
   homeGroup.visible = true;
 }
 document.getElementById('previewStatus').textContent=enabled?`${REGISTERED_PLAN.summary.project_lots} lots recovered from the engineer's sheet · ${REGISTERED_PLAN.summary.lots_with_review_flags} geometry flags. ${earthworkStatusSentence(ALIGNED_EARTHWORK)} Turn off to compare inherited traces.`:'Showing inherited traces, home placement and terrain estimates.';
 document.getElementById('auditLegend').textContent=enabled?'Amber: area or parcel-edge review. Area discrepancy colors agreeing candidates green. Document alignment is not field verification.':legacyAuditLegend;
 const sources=document.getElementById('sourcesBox');
 runTableObserver.disconnect();
 sources.innerHTML=enabled?previewDataPanel()+utilityDataHtml(LOT_UTILITIES)+sewerDataHtml(SEWER_NETWORK)+stormDataHtml(STORM_NETWORK)+electricalDataHtml(ELECTRICAL_NETWORK):legacySourcesHTML;
 sources.querySelectorAll('.sewerRuns, .stormRuns, .electricalRuns').forEach(table=>runTableObserver.observe(table.parentElement));
 sources.querySelectorAll('[data-sheet]').forEach(b=>b.onclick=()=>openSheet(Number(b.dataset.sheet)));
 select.querySelectorAll('option').forEach(o=>{const L=lotByNumber.get(Number(o.value));if(L)o.textContent=`Lot ${L.lot} · ${L.block}${(enabled?candidateByLot.get(L.lot).flags.length:isAreaFlagged(L.lot))?' · review':''}`;});
 updateTerrainSurface();
 drawInfrastructure();applyVis();syncToggleButtons();
 if(window.selectedLotForCard)showLotCard(window.selectedLotForCard);
 document.getElementById('readout').textContent=enabled?'Drawing-aligned review · click a lot to inspect its recovered shape.':'Inherited traces · click the terrain for elevation…';
}
function alignedSummaryModel() {
 const money=moneyVals(),lot197=candidateByLot.get(197);
 const moneyRow=phase=>{const P=money[phase];return {label:`Phase ${phase}`,homes:P.h,price:mfmt(P.price),sales:mfmt(P.s),costs:mfmt(P.c),profit:mfmt(P.p),margin:P.s?`${(100*P.p/P.s).toFixed(1)}%`:'n/a'};};
 const phases=[1,2].map(phase=>{const lots=REGISTERED_PLAN.lots.filter(c=>c.phase===phase);return {phase,lots:lots.length,recoveredM2:lots.reduce((sum,c)=>sum+c.registered_area_m2,0)};});
 const confirm=LOT_REVIEW.dimension_notes.filter(note=>note.status==='confirm').map(note=>`Lot ${note.lot}: ${note.note}`);
 return {
  generatedOn:new Date().toLocaleDateString('en-US',{year:'numeric',month:'long',day:'numeric'}),
  image:capturePlanImage('image/jpeg',.88),
  parcelAreaM2:SURVEY_PARCEL_AREA_M2,
  phases,
  registration:{checkRmsCm:REGISTERED_PLAN.registration.metrics.check.rms_m*100,checkPoints:REGISTERED_PLAN.registration.metrics.check.count},
  homes:{frontAllowanceReview:ALIGNED_HOMES.summary.front_allowance_review,drawingBased:true,placed:ALIGNED_HOMES.summary.placed,orientationReview:ALIGNED_HOMES.summary.orientation_review,frontAllowanceM:ALIGNED_HOMES.assumptions.front_allowance_m,laneWidthM:ALIGNED_HOMES.assumptions.driveway_lane_width_m,sideClearanceUnder1m:ALIGNED_HOMES.summary.outline_clearance_under_1m,access:ALIGNED_HOMES.summary.access},
  engineerConfirm:[...confirm,`Lot 197: the area table prints ${lot197.plan_area_m2} m² and the printed dimensions give ${lot197.reference_area_m2} m².`],
  earthwork:ALIGNED_EARTHWORK,
  sheet4:ALIGNED_SHEET4,
  money:{rows:[moneyRow(1),moneyRow(2)],total:{sales:mfmt(money.totS),costs:mfmt(money.totC),profit:mfmt(money.totS-money.totC)},peak:mfmt(money.peak),loans:loanSummaryText(LOANS)},
  siteEstimate:SITE_ESTIMATE,
  siteBudgetFile:FINANCING.workbooks.phase2.file,
  permits:PERMIT_REGISTER,
  sewer:sewerSummaryModel(SEWER_NETWORK),
  lots:REGISTERED_PLAN.lots.slice().sort((a,b)=>a.phase-b.phase||a.lot-b.lot).map(c=>{const home=alignedHomeByLot.get(c.lot);return {lot:c.lot,phase:c.phase,block:lotByNumber.get(c.lot).block,printedM2:c.reference_area_m2,recoveredM2:c.registered_area_m2,street:home.street,outlineClearanceM:home.outline_clearance_m,access:home.access,review:c.flags.length>0||home.frontage_review||home.model_review||LOT_UTILITIES.lots[c.lot].easements.some(e=>e.home_m2>0)};})
 };
}
/* Summary/PDF always reports the survey-aligned review; the inherited traces' figures can't be regenerated. */
document.getElementById('sum').onclick=function(){
 if(!previewEnabled()){previewSwitch.checked=true;changePreview();}
 // Build the page first, so a failure cannot leave an empty tab open.
 const html=alignedSummaryHtml(alignedSummaryModel());
 const report=window.open('','_blank');
 if(!report){alert('Popup blocked. Allow popups to open the summary.');return;}
 report.document.write(html);report.document.close();
 report.onload=()=>{report.focus();report.print();};
};
restoreAlignedPreview.onclick = () => {
 previewSwitch.checked = true;
 changePreview();
 document.getElementById('ovl').focus();
};
document.getElementById('openElectricalData').onclick = () => {
 if(document.body.classList.contains('panelClosed')) document.getElementById('togglePanel').click();
 const layers=document.getElementById('layers');
 if(matchMedia(COMPACT_LAYOUT_QUERY).matches&&!layers.classList.contains('layersClosed')) document.getElementById('toggleLayers').click();
 document.getElementById('tabData').click();
 const details=document.getElementById('electricalData');
 details.open=true;
 const heading=details.querySelector('summary');
 heading.focus({preventScroll:true});
 heading.scrollIntoView({block:'start'});
};
previewSwitch.addEventListener('change',changePreview);
document.addEventListener('change',syncCandidateLots);
['tabSite','tabMoney','tabData'].forEach(id=>document.getElementById(id).addEventListener('click',()=>document.body.classList.toggle('dataOrMoney',id!=='tabSite')));
// The review link opens both electrical systems in a north-up plan view.
if(location.hash==='#electrical'){
 document.getElementById('reviewPrimaryPower').checked=true;
 document.getElementById('reviewSecondaryPower').checked=true;
 setPlanMode(true);
}
if(location.hash==='#lot-utilities'){
 easementSwitch.checked=true;
 document.getElementById('reviewWater').checked=true;
 setPlanMode(true);
}
changePreview();
layerHomes = true;
document.getElementById('layHomes').checked = true;
applyVis();
syncToggleButtons();
const candidateCard=document.getElementById('lotcard');
new ResizeObserver(()=>document.documentElement.style.setProperty('--lotcard-height',candidateCard.offsetHeight+'px')).observe(candidateCard);

@@FILE:src/profile-viewer.js@@
