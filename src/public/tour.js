'use strict';

// Site coordinates are metres from the viewer origin, X east and Z south.
function regionFor(points, padding) {
  return {
    minX:Math.min(...points.map(p=>p[0]))-padding,
    maxX:Math.max(...points.map(p=>p[0]))+padding,
    minZ:Math.min(...points.map(p=>p[1]))-padding,
    maxZ:Math.max(...points.map(p=>p[1]))+padding,
  };
}
const phaseRegion = phase => regionFor(model.lots.filter(lot=>lot.phase===phase).flatMap(lot=>lot.ring),40);
const tourStops = [
  {title:'PR-132 entrance',description:'The planned entrance on PR-132 connects the site to Avenida Valdivieso.',
    region:regionFor([model.entrance],105)},
  {title:'Phase 1',description:'The 27 Phase 1 homes sit on the east side of the development.',region:phaseRegion(1)},
  {title:'Phase 2',description:'Phase 2 includes 151 lots across the west and central sections.',region:phaseRegion(2)},
];
const drainageRegion=regionFor(drainageRoutes.flatMap(route=>route.paths.flat()),53);
let currentStop = -1, unavailable = false;
const sheetControls = initSheets();
function printLotSummary(lot){sheetControls.printLot(lot);}
const tourCard=byId('tourCard'), stopList=byId('tourStops');
for (const [index,stop] of tourStops.entries()){
  const button=document.createElement('button');
  button.type='button';
  button.dataset.copy=stop.title;
  button.onclick=()=>openTourStop(index);
  stopList.append(button);
}
const legend=document.createElement('ol');
legend.className='drainageLegend';
for(const [index,key] of ['Basin route','West outfall route','Central outfall route'].entries()){
  const item=document.createElement('li'),dot=document.createElement('span'),label=document.createElement('span');
  dot.className='routeMark';dot.style.backgroundColor=drainageColors[index];dot.textContent=String(index+1);
  label.dataset.copy=key;item.append(dot,label);legend.append(item);
}
byId('tourDrainageNote').after(legend);
const drainageNote=byId('tourDrainageNote'), drainageExplanation=drainageNote.textContent;
function syncDrainageControls(){
  const on=visible.drainage;
  byId('tourDrainage').textContent=t(on?'Hide drainage routes':'Show drainage routes');
  byId('tourDrainage').setAttribute('aria-pressed',String(on));
  drainageNote.textContent=t(drainageExplanation);
  drainageNote.hidden=!on;
  legend.hidden=!on;
}
byId('tourDrainage').onclick=()=>{
  byId('layer-drainage').click();
  display.focusRegion(visible.drainage?drainageRegion:tourStops[currentStop].region);
};

function showTour(){
  tourCard.hidden=currentStop<0;
  byId('openTour').setAttribute('aria-expanded',String(currentStop>=0));
  if(tourCard.hidden)return;
  const stop=tourStops[currentStop];
  byId('tourProgress').textContent=`${t('Stop')} ${currentStop+1} ${t('of')} ${tourStops.length}`;
  byId('tourTitle').textContent=t(stop.title);
  byId('tourDescription').textContent=t(stop.description);
  [...stopList.children].forEach((el,index)=>el.setAttribute('aria-current',index===currentStop?'step':'false'));
}
function openTourStop(index){
  if(currentStop<0){
    if(selected)navigateLot(0);
    if(!document.body.classList.contains('panelClosed'))byId('togglePanel').click();
  }
  currentStop=index;
  showTour();display.focusRegion(tourStops[index].region);
}
function closeTour(){
  currentStop=-1;
  showTour();
}
byId('openTour').onclick=()=>{
  if(currentStop>=0){closeTour();display.overview();return;}
  openTourStop(0);stopList.firstElementChild.focus();
};
byId('closeTour').onclick=()=>{closeTour();display.overview();byId('openTour').focus();};

const staticLabels=[];
for(const el of document.body.querySelectorAll('button, summary, h3, label, p, .eyebrow, .previewSwitch, #lot option:first-child, #data strong')){
  if(el.closest('#layerChoices, #tourCard, #detail, #linkNotice, #readout'))continue;
  for(const node of el.childNodes){
    if(node.nodeType===Node.TEXT_NODE && node.textContent.trim())staticLabels.push([node,node.textContent]);
  }
}
const staticAttributes=[];
for(const el of document.querySelectorAll('[aria-label],[title]')){
  for(const attr of ['aria-label','title'])if(el.hasAttribute(attr))staticAttributes.push([el,attr,el.getAttribute(attr)]);
}
function translatePage(){
  document.documentElement.lang=language;
  document.title=t('Sagrado Corazón II — survey-aligned plan review');
  for(const [node,text] of staticLabels)node.textContent=text.replace(text.trim(),t(text.trim()));
  for(const [el,attr,text] of staticAttributes)el.setAttribute(attr,t(text));
  for(const el of document.querySelectorAll('[data-copy]'))el.textContent=t(el.dataset.copy);
  const toggle=byId('language');
  toggle.textContent=language==='es'?'English':'Español';
  toggle.lang=language==='es'?'en':'es';
  toggle.setAttribute('aria-label',language==='es'?'Switch to English':'Cambiar a español');
  byId('togglePanel').textContent=t(document.body.classList.contains('panelClosed')?'Show panel':'Hide panel');
  byId('toggleLayers').textContent=t(byId('layers').classList.contains('layersClosed')?'Show layers':'Hide layers');
  for(const option of picker.options)option.textContent=option.value?t('Lot')+' '+option.value:t('Choose lot…');
  const low=Math.round(terrain.base+Math.min(...terrain.heightDm)/10);
  const high=Math.round(terrain.base+Math.max(...terrain.heightDm)/10);
  byId('elevKey').textContent=`${t('Low (blue)')} ${low} m · ${t('High (rust)')} ${high} m`;
  byId('gesture').textContent=t(renderer?'Drawing-aligned review · click a lot to inspect its recovered shape.':'North-up plan · select a lot to inspect.');
  renderTables();
  renderLotCard();
  showTour();syncDrainageControls();renderNotice();
  sheetControls.translate();
  display.updateLabels();
  display.draw();
}
function renderNotice(){
  const notice=byId('linkNotice');
  notice.hidden=!unavailable;
  if(unavailable)notice.textContent=t('That lot is unavailable. Choose a lot from the map or list.');
}

function lotURL(id, lang=language){
  const url=new URL(location.href), params=new URLSearchParams();
  if(id)params.set('lot',String(id));
  params.set('lang',lang);
  url.hash=params;
  return url;
}
function setHistory(id, lang=language){
  const url=lotURL(id,lang);
  if(location.href!==url.href)history.pushState(null,'',url);
}
function chooseLot(id, focus=false){
  const changed=selected!==id;
  if(id)closeTour();
  selectLot(id,{focus});
  if(id && changed && matchMedia('(max-width:550px)').matches &&
      !document.body.classList.contains('panelClosed') && !byId('overview').hidden)byId('togglePanel').click();
}
function navigateLot(id, focus=false){
  unavailable=false;renderNotice();
  chooseLot(id,focus);
  setHistory(selected);
}
function readLink(initial=false){
  const params=new URLSearchParams(location.hash.slice(1)), raw=params.get('lot');
  const id=raw && /^[1-9][0-9]*$/.test(raw) && lotById.has(Number(raw)) ? Number(raw) : 0;
  unavailable=params.has('lot')&&!id;
  const nextLanguage=params.get('lang')==='es'?'es':'en';
  const changed=nextLanguage!==language;
  language=nextLanguage;
  if(initial||changed)translatePage();
  else renderNotice();
  if(id!==selected || initial)chooseLot(id,Boolean(id));
  if(unavailable){
    closeTour();display.overview();
    byId('tabSite').click();
    if(document.body.classList.contains('panelClosed'))byId('togglePanel').click();
  } else if(!id && !initial && currentStop<0)display.overview();
}
window.addEventListener('popstate',()=>readLink());
window.addEventListener('hashchange',()=>readLink());
byId('language').onclick=()=>{
  language=language==='en'?'es':'en';
  setHistory(selected);unavailable=false;
  translatePage();
};

async function shareCurrentLot(){
  const url=lotURL(selected).href, feedback=byId('shareStatus');
  try{
    await navigator.clipboard.writeText(url);
    feedback.textContent=t('Link copied.');
  } catch {
    const label=document.createElement('label'), input=document.createElement('input');
    label.textContent=t('Select and copy this link.');
    input.value=url;input.readOnly=true;
    input.setAttribute('aria-label',t('Copy lot link'));
    label.append(input);feedback.replaceChildren(label);input.select();input.focus();
  }
}
const toolbar=byId('tabs');
new ResizeObserver(()=>{
  document.body.style.setProperty('--public-toolbar-bottom',Math.ceil(toolbar.getBoundingClientRect().bottom)+'px');
}).observe(toolbar);
readLink(true);
