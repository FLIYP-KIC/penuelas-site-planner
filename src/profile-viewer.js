/* House-to-street sections in the survey-aligned viewer. */
const LOT_PROFILES=@@FILE:src/data/lot_profiles.json@@;
const profileByLot=new Map(LOT_PROFILES.lots.map(row=>[row.lot,row]));
const profileDialog=document.createElement('dialog');
profileDialog.id='houseProfileDialog';profileDialog.setAttribute('aria-labelledby','houseProfileTitle');
profileDialog.innerHTML='<div class="profileToolbar"><h2 id="houseProfileTitle">House to street</h2><button id="printLotProfile">Printable lot sheet</button><button id="printCurrentProfile" hidden>Print / Save PDF</button><button id="closeLotProfile" aria-label="Close house to street">Back to map</button></div><div id="houseProfileContent" class="lotProfile"></div><div class="profileToolbar"><button data-profile-sheet="4">Sheet 4 · Grading</button><button data-profile-sheet="5">Sheet 5 · Street plan</button><button data-street-profile data-profile-sheet="7">Sheet 7 · Street profile</button><span id="profilePrintStatus" role="status"></span></div>';
document.body.append(profileDialog);
const profileStyle=document.createElement('style');profileStyle.textContent=LOT_PROFILE_CSS;document.head.append(profileStyle);
const profileSectionGroup=new THREE.Group();scene.add(profileSectionGroup);
let activeProfile=null;
function clearProfileSection(){
 for(const child of [...profileSectionGroup.children]){
  profileSectionGroup.remove(child);child.geometry?.dispose();child.material.map?.dispose();child.material.dispose();
 }
}
function syncProfileSection(){
 clearProfileSection();
 if(!activeProfile||!previewEnabled()||stage<1||(phaseMode&&phaseMode!==activeProfile.phase))return;
 const points=[];
 // Densify on the displayed terrain so the section remains visible at any exaggeration.
 for(let i=0;i<activeProfile.path_lat_lon.length-1;i++){
  const a=activeProfile.path_lat_lon[i],b=activeProfile.path_lat_lon[i+1];
  for(let step=0;step<=16;step++){
   const lat=a[0]+(b[0]-a[0])*step/16,lon=a[1]+(b[1]-a[1])*step/16;
   points.push(terrainPoint(lat,lon,11));
  }
 }
 const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:'#ff55b2',depthTest:false}));
 line.renderOrder=20;profileSectionGroup.add(line);
 activeProfile.path_lat_lon.forEach((point,index)=>{
  const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;
  const context=canvas.getContext('2d');context.fillStyle='#701347';context.beginPath();context.arc(32,32,28,0,Math.PI*2);context.fill();
  context.font='bold 38px system-ui';context.textAlign='center';context.fillStyle='white';context.fillText('ABC'[index],32,46);
  const marker=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(canvas),depthTest:false}));
  marker.position.copy(terrainPoint(...point,14));marker.scale.set(4,4,1);marker.renderOrder=21;profileSectionGroup.add(marker);
 });
}
function openHouseProfile(record){
 activeProfile=record;syncProfileSection();
 document.getElementById('houseProfileContent').innerHTML=lotProfileContent(LOT_PROFILES,record);
 const page=LOT_PROFILES.drawing.streets[record.street].profile_sheet;
 const profileButton=profileDialog.querySelector('[data-street-profile]');
 profileButton.dataset.profileSheet=String(page);
 profileButton.textContent=`Sheet ${page} · Street profile`;
 document.getElementById('houseProfileTitle').textContent=`Lot ${record.lot} · House to street`;
 document.getElementById('profilePrintStatus').textContent='';
 document.getElementById('printCurrentProfile').hidden=true;
 if(!profileDialog.open)profileDialog.showModal();
}
document.getElementById('closeLotProfile').onclick=()=>profileDialog.close();
profileDialog.querySelectorAll('[data-profile-sheet]').forEach(button=>button.onclick=()=>{
 profileDialog.close();openSheet(Number(button.dataset.profileSheet));
});
document.getElementById('printLotProfile').onclick=()=>{
 if(!activeProfile)return;
 document.getElementById('houseProfileContent').innerHTML=lotProfileContent(LOT_PROFILES,activeProfile,true);
 document.getElementById('printCurrentProfile').hidden=false;
 document.getElementById('profilePrintStatus').textContent='One-page worksheet ready · Print / Save PDF · A4 landscape';
 document.getElementById('printCurrentProfile').focus();
};
document.getElementById('printCurrentProfile').onclick=()=>window.print();
const lotCardBeforeProfiles=showLotCard;
showLotCard=function(lot){
 lotCardBeforeProfiles(lot);
 activeProfile=null;syncProfileSection();
 if(!previewEnabled())return;
 const card=document.getElementById('lotcard'),record=profileByLot.get(lot.lot);
 const region=document.createElement('section');region.className='lotProfileLink';
 region.innerHTML=record?'<button id="openHouseProfile">House to street</button><p class="noteText">Compare ground and planned grades along the driveway and print the lot sheet.</p>':'<p class="noteText">House-to-street profile unavailable for this lot.</p>';
 card.insertBefore(region,card.querySelector('.lotMoney'));
 if(record)document.getElementById('openHouseProfile').onclick=()=>openHouseProfile(record);
 const close=document.getElementById('closeLot'),before=close.onclick;
 close.onclick=()=>{before();activeProfile=null;syncProfileSection();};
};
exEl.addEventListener('input',syncProfileSection);
const visibilityBeforeProfiles=applyVis;
applyVis=function(){visibilityBeforeProfiles();syncProfileSection();};window.__applyVis=applyVis;
