/* Drawing exterior, loaded once from the self-contained offline build. */
const KAHLUA_MODEL=@@FILE:models/kahlua/model.json@@;
const KAHLUA_GLB='@@BASE64:kahlua-glb@@';
const KAHLUA_CUTAWAY='data:image/jpeg;base64,@@BASE64:kahlua-cutaway@@';
const KAHLUA_FLOOR='data:image/png;base64,@@BASE64:kahlua-floor@@';
const kahluaInstances=new THREE.Group();scene.add(kahluaInstances);
const kahluaBatches=[];
let kahluaCheckLocal=null;
const kahluaStatus=document.createElement('p');kahluaStatus.id='kahluaStatus';kahluaStatus.className='noteText';
kahluaStatus.textContent='Loading drawing-based Kahlua exterior…';
document.getElementById('overviewLayerStatus').after(kahluaStatus);
window.kahluaReady=false;
function syncKahluaVisibility(){
 kahluaInstances.visible=previewEnabled()&&layerHomes&&stage>=2;
 for(const batch of kahluaBatches)batch.mesh.visible=!phaseMode||phaseMode===batch.phase;
}
function seatKahluaInstances(){
 for(const batch of kahluaBatches){
  batch.homes.forEach((home,index)=>{
   const anchor=alignedHomeGroup.children.find(g=>g.userData.lot===home.lot);
   anchor.updateMatrix();batch.mesh.setMatrixAt(index,anchor.matrix);
  });
  batch.mesh.instanceMatrix.needsUpdate=true;
 }
}
const syncHomesBeforeKahlua=syncAlignedHomes;
syncAlignedHomes=function(){syncHomesBeforeKahlua();syncKahluaVisibility();};
exEl.addEventListener('input',()=>{seatKahluaInstances();syncKahluaReviewOverlays();if(kahluaSelectedLot)drawKahluaCheck(kahluaSelectedLot);});
const bytes=Uint8Array.from(atob(KAHLUA_GLB),ch=>ch.charCodeAt(0));
new THREE.GLTFLoader().parse(bytes.buffer,'',gltf=>{
 gltf.scene.updateMatrixWorld(true);
 gltf.scene.traverse(part=>{
  if(!part.isMesh)return;
  const geometry=part.geometry.clone().applyMatrix4(part.matrixWorld);
  if(part.name==='Kahlua_Concrete'){
   const vertices=geometry.getAttribute('position');
   const nearest=expected=>{
    const target=new THREE.Vector3(...expected),point=new THREE.Vector3();let best=null,distance=Infinity;
    for(let i=0;i<vertices.count;i++){point.fromBufferAttribute(vertices,i);const d=point.distanceTo(target);if(d<distance){distance=d;best=point.clone();}}
    if(distance>0.001)throw new Error('GLB floor check point differs from drawing by '+distance+' m');
    return best.toArray();
   };
   kahluaCheckLocal={a:nearest(KAHLUA_MODEL.check_dimension.a),b:nearest(KAHLUA_MODEL.check_dimension.b)};
  }
  for(const phase of [1,2]){
   const homes=ALIGNED_HOMES.homes.filter(h=>h.phase===phase);
   const instances=new THREE.InstancedMesh(geometry,part.material,homes.length);
   instances.name=part.name+' phase '+phase;instances.frustumCulled=false;
   homes.forEach((h,i)=>instances.setColorAt(i,new THREE.Color(h.model_review||h.frontage_review||LOT_UTILITIES.lots[h.lot].easements.some(e=>e.home_m2>0)?'#f4ca85':'#ffffff')));
   kahluaInstances.add(instances);kahluaBatches.push({mesh:instances,phase,homes});
  }
 });
 // Keep the existing anchors, including their saved yaw and independent visual seating.
 for(const group of alignedHomeGroup.children)group.clear();
 seatKahluaInstances();syncKahluaVisibility();
 window.kahluaReady=true;
 kahluaStatus.textContent=`Kahlua · A101/A102 · concrete and block. 178 outlines fit. Front allowance review: ${ALIGNED_HOMES.summary.front_allowance_review.join(', ')}. Driveway review: ${ALIGNED_HOMES.summary.access.review.join(', ')}. ${LOT_UTILITIES.summary.homes_with_crossings} mapped easement crossings. Amber marks review.`;
 requestAnimationFrame(()=>requestAnimationFrame(()=>performance.mark('kahlua-usable')));
},error=>{
 console.error('Kahlua GLB could not load',error);
 kahluaStatus.textContent='Detailed Kahlua could not load. Earlier massing is shown; reload to retry.';
});

const kahluaCheckGroup=new THREE.Group();scene.add(kahluaCheckGroup);
let kahluaSelectedLot=null;window.kahluaReviewActiveLot=null;window.kahluaReviewMode=null;
function syncKahluaReviewOverlays(){
 // Preserve layer switches and street centre lines; only hide the elevated map fills.
 for(const part of infraGroups.street.children)if(part.isMesh)part.visible=window.kahluaReviewMode!=='street';
 syncCandidateLots();
}
function clearKahluaCheck(){
 for(const c of [...kahluaCheckGroup.children]){kahluaCheckGroup.remove(c);c.geometry?.dispose();c.material.map?.dispose();c.material.dispose();}
}
function kahluaWorld(lot,point){
 const anchor=alignedHomeGroup.children.find(g=>g.userData.lot===lot);anchor.updateMatrixWorld(true);
 return new THREE.Vector3(...point).applyMatrix4(anchor.matrixWorld);
}
function drawKahluaCheck(lot){
 clearKahluaCheck();
 if(!kahluaCheckLocal)return;
 const dimension=kahluaCheckLocal;
 const a=kahluaWorld(lot,dimension.a),b=kahluaWorld(lot,dimension.b);
 // Draw above the roof so it can be checked in overhead views without a hidden endpoint.
 a.y+=3.45;b.y+=3.45;
 const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints([a,b]),new THREE.LineBasicMaterial({color:'#f8edb0',depthTest:false}));
 line.renderOrder=30;kahluaCheckGroup.add(line);
 const home=alignedHomeByLot.get(lot),start=kahluaWorld(lot,KAHLUA_MODEL.carport_front_local_m);
 const profile=profileByLot.get(lot);
 const gate=profile.path_local[1];
 const end=new THREE.Vector3(gate[0],start.y,gate[1]);
 const approach=new THREE.Line(new THREE.BufferGeometry().setFromPoints([start,end]),new THREE.LineBasicMaterial({color:home.access.status==='clear'?'#55e6c1':'#ff8585',depthTest:false}));
 approach.renderOrder=30;kahluaCheckGroup.add(approach);
 const label=document.getElementById('kahluaMeasure');
 if(label)label.textContent=`Browser check: ${a.distanceTo(b).toFixed(4)} m · drawing 25′ 3″. ${home.access.status==='clear'?'Green':'Red'} line: saved drawing-carport approach${home.access.status==='clear'?'': ' · access needs review'}.${window.kahluaReviewMode==='street'?' Filled map overlays hidden for this view.':''}`;
}
function focusKahlua(lot,mode){
 kahluaSelectedLot=lot;window.kahluaReviewActiveLot=lot;window.kahluaReviewMode=mode;
 document.getElementById('lotcard').classList.add('kahluaFocused');
 if(!layerHomes){layerHomes=true;document.getElementById('layHomes').checked=true;applyVis();syncToggleButtons();}
 const local=(p)=>kahluaWorld(lot,p);
 controls.autoRotate=false;
 if(mode==='overhead'){
  setPlanMode(true);controls.target.copy(local([0,0,0]));holdTopDown(matchMedia(COMPACT_LAYOUT_QUERY).matches?55:38);syncPlanView();
 }else{
  setPlanMode(false);
  const street=mode==='street';
  const aim=local([0,street?1.3:1.4,-2]);
  controls.target.copy(aim);
  camera.position.copy(street?terrainPoint(...profileByLot.get(lot).path_lat_lon[2],1.65):local([0,5.0,matchMedia(COMPACT_LAYOUT_QUERY).matches?-36:-29]));
  controls.update();
 }
 syncKahluaReviewOverlays();drawKahluaCheck(lot);
 document.querySelectorAll('[data-kahlua-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.kahluaView===mode)));
}
const kahluaDialog=document.createElement('dialog');kahluaDialog.id='kahluaDialog';kahluaDialog.setAttribute('aria-labelledby','kahluaTitle');document.body.append(kahluaDialog);
function openKahluaPlan(lot){
 const home=alignedHomeByLot.get(lot),earth=ALIGNED_EARTHWORK.lots.find(r=>r.lot===lot),areas=ALIGNED_HOMES.areas_m2;
 const anchor=alignedHomeGroup.children.find(g=>g.userData.lot===lot);
 kahluaDialog.innerHTML=`<div class="kahluaHeading"><div><div class="eyebrow">DRAWING REVIEW · LOT ${lot}</div><h2 id="kahluaTitle">Kahlua floor plan</h2></div><button id="closeKahlua">Back to map</button></div><div class="kahluaPlanGrid"><figure>
 <div class="kahluaViews" role="group" aria-label="Compare drawing and model">
  <button type="button" data-kahlua-plan="drawing" aria-pressed="true">A101 drawing</button>
  <button type="button" data-kahlua-plan="cutaway" aria-pressed="false">Blender cutaway</button>
 </div>
 <img id="kahluaPlanImage"><figcaption id="kahluaPlanCaption"></figcaption></figure><div><h3>Metres, before lot rotation</h3><dl><dt>Rear outside wall · check length</dt><dd>7.6962 m = 25′ 3″</dd><dt>Roof width × length</dt><dd>9.5504 × 16.6116 m</dd><dt>Including entrance blade</dt><dd>10.3124 × 16.6116 m</dd><dt>Enclosed · outer-wall estimate</dt><dd>${areas.enclosed_outer_wall_estimate.toFixed(2)} m²</dd><dt>Covered carport · estimate</dt><dd>${areas.covered_carport_estimate.toFixed(2)} m²</dd><dt>Covered entrance · estimate</dt><dd>${areas.covered_entry_estimate.toFixed(2)} m²</dd><dt>Approval gross · historical document</dt><dd>1,462 ft² / 135.82 m²</dd></dl><p>Traced roof projection is ${areas.roof_projection_excluding_blade.toFixed(2)} m² excluding the projecting blade. It does not reconcile exactly to the approval; confirm area definitions and sheet 1.</p><h3>Origin and floor level</h3><p>Origin is the envelope centre in X, with front at Z = −8.51 m. Enclosed finished floor = 0; carport = −0.1524 m (elevation interpretation, confirm). Carport centre is X = −2.2733 m.</p><p>Saved turn from frontage: <b>${Math.abs(home.orientation_offset_deg)}°</b>, applied once. Visual seating samples high ground (${anchor.userData.displayGroundM.toFixed(2)} m) plus a 0.35 m lift. Engineering pad: <b>${earth.pad_elevation_m.toFixed(2)} m</b>. These are different values.</p><h3>Drawing basis and open measurements</h3><p>Both archived six-page PDFs match visually. September 2021 title blocks; revisions 10/JUN/22 and 22/JUN/22. February 2023 is a filename, not a visible revision entry. A101/A102, S101/S102 and P101/E101 are sheets 2–7; sheet 1 is missing.</p><p>Concrete and block per the approval. Any TIPS variant is <b>proposed</b>. Confirm the roof edge, floor/carport step, opening schedule and gross-area reconciliation. A101 puts the full-height entry wing 0.3048 m behind the A102 upper band; both projections are included in the fit check. A102 marks a 3-inch ridge and ten zero-elevation points on the roof. Heights between those marks are interpolated. Finishes and glazing are schematic.</p><button id="downloadKahlua">Download exterior GLB</button></div></div>`;
 const pictures={
  drawing:[KAHLUA_FLOOR,'A101 floor plan of the three bedrooms, two baths, kitchen, laundry and carport.','A101 · sheet 2 of 7. Rear at top, carport at bottom.'],
  cutaway:[KAHLUA_CUTAWAY,'Blender roof-off view of the Kahlua interior in the same orientation as the drawing.','Roof and overhead kitchen cabinet hidden for this view. Fixtures, appliance shapes and finishes are schematic.']
 };
 const buttons=kahluaDialog.querySelectorAll('[data-kahlua-plan]');
 function showPicture(key){
  const [source,alt,caption]=pictures[key];
  const image=kahluaDialog.querySelector('#kahluaPlanImage');
  image.src=source;image.alt=alt;
  kahluaDialog.querySelector('#kahluaPlanCaption').textContent=caption;
  for(const button of buttons)button.setAttribute('aria-pressed',String(button.dataset.kahluaPlan===key));
 }
 for(const button of buttons)button.onclick=()=>showPicture(button.dataset.kahluaPlan);
 showPicture('drawing');
 kahluaDialog.querySelector('#closeKahlua').onclick=()=>kahluaDialog.close();
 kahluaDialog.querySelector('#downloadKahlua').onclick=()=>{
  const url=URL.createObjectURL(new Blob([bytes],{type:'model/gltf-binary'})),link=document.createElement('a');link.href=url;link.download='kahlua.glb';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
 kahluaDialog.showModal();
}
const lotCardBeforeKahlua=showLotCard;
showLotCard=function(lot){
 lotCardBeforeKahlua(lot);clearKahluaCheck();kahluaSelectedLot=null;window.kahluaReviewActiveLot=null;window.kahluaReviewMode=null;syncKahluaReviewOverlays();
 document.getElementById('lotcard').classList.remove('kahluaFocused');
 if(!previewEnabled())return;
 const region=document.createElement('section');region.className='kahluaReview';
 region.innerHTML='<h4>Kahlua · drawing exterior</h4><div class="kahluaViews"><button data-kahlua-view="front">Front</button><button data-kahlua-view="overhead">Overhead</button><button data-kahlua-view="street">Street</button><button id="kahluaFloorPlan">Floor plan</button></div><p id="kahluaMeasure" class="noteText">A101/A102 · concrete and block · select a view to check 7.6962 m and the carport approach.</p>';
 const card=document.getElementById('lotcard');card.querySelector('h3').after(region);
 region.querySelectorAll('[data-kahlua-view]').forEach(b=>b.onclick=()=>focusKahlua(lot.lot,b.dataset.kahluaView));
 document.getElementById('kahluaFloorPlan').onclick=()=>openKahluaPlan(lot.lot);
 const close=document.getElementById('closeLot'),before=close.onclick;
 close.onclick=()=>{before();clearKahluaCheck();kahluaSelectedLot=null;window.kahluaReviewActiveLot=null;window.kahluaReviewMode=null;syncKahluaReviewOverlays();};
};
// Markers follow the same visibility decisions as the houses, including phase filters.
const visibilityBeforeKahlua=applyVis;
applyVis=function(){visibilityBeforeKahlua();kahluaCheckGroup.visible=previewEnabled()&&layerHomes&&stage>=2&&(!kahluaSelectedLot||!phaseMode||alignedHomeByLot.get(kahluaSelectedLot).phase===phaseMode);};window.__applyVis=applyVis;
