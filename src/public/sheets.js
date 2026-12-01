'use strict';

// Draw only the registered vectors included in the public model. The same linework
// is used for the map overlay, the public sheet drawer and the printable overview.
function planDrawing(kind, overlay = false, selectedLot = null) {
  const canvas = document.createElement('canvas');
  const terrain = model.terrain;
  const extent = overlay ? {minX:-terrain.width/2,maxX:terrain.width/2,minZ:-terrain.depth/2,maxZ:terrain.depth/2} : selectedLot ? regionFor(selectedLot.ring,32) : bounds;
  const width = extent.maxX-extent.minX, depth = extent.maxZ-extent.minZ;
  const pad = overlay ? 0 : 24;
  const scale = Math.min(1200/width,1150/depth);
  canvas.width = Math.ceil(width*scale)+2*pad; canvas.height = Math.ceil(depth*scale)+2*pad;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#f9f7ed'; ctx.fillRect(0,0,canvas.width,canvas.height);
  const project = ([x,z])=>[(x-extent.minX)*scale+pad,(z-extent.minZ)*scale+pad];
  function path(ring, colour, closed, weight=1, fill) {
    if(!ring.length) return;
    ctx.beginPath();
    ring.map(project).forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
    if(closed) ctx.closePath();
    if(fill){ctx.fillStyle=fill;ctx.fill();}
    ctx.strokeStyle=colour;ctx.lineWidth=weight;ctx.stroke();
  }
  function dot(at,r,colour) {
    const [x,y]=project(at);ctx.beginPath();ctx.arc(x,y,r,0,2*Math.PI);ctx.fillStyle=colour;ctx.fill();
  }
  for(const lot of model.lots) {
    const a=lot.id===selectedLot?.id ? '#f2cd83' : kind==='grade' ? (lot.cut>lot.fill?'#f0d2aa':'#c4e5e8') : null;
    path(lot.ring,'#74837d',true,.8,a);
  }
  for(const road of model.streets) path(road,kind==='streets'?'#875923':'#aaa18d',false,kind==='streets'?4:1.5);
  if(['lots','summary','grade','lot'].includes(kind)) {
    for(const lot of model.lots){
      if(kind!=='grade') path(lot.home,'#96a099',true,.65,'#d4dad2');
      const [x,y]=project(lot.label);ctx.fillStyle='#23362e';ctx.font='10px sans-serif';ctx.textAlign='center';ctx.fillText(lot.id,x,y);
    }
  }
  for(const network of networks.filter(n=>n.id===kind)) {
    for(const route of network.paths) path(route,kind==='storm'?'#087eb8':'#ac3880',false,2.7);
    for(const node of network.nodes) dot(node.at,node.kind===2?5:3,kind==='storm'?'#095979':'#712554');
  }
  if(kind==='survey') for(const c of model.controls) dot(model.boundary[c.index],3,c.fit?'#bb662c':'#206848');
  for(const [key,ring] of Object.entries(model.areas)) path(ring,key==='basin'?'#267d80':'#66935f',true,1.6);
  path(model.boundary,'#2c4c3e',true,2);
  if (selectedLot) {
    const keyX=pad+25, keyY=pad+25;
    const scaleBar=planScaleBar(1/scale,155);
    ctx.fillStyle='#23362e';
    ctx.font='bold 27px sans-serif';ctx.textAlign='center';ctx.fillText('N',keyX,keyY);
    ctx.beginPath();ctx.moveTo(keyX,keyY+8);ctx.lineTo(keyX-11,keyY+40);
    ctx.lineTo(keyX,keyY+34);ctx.lineTo(keyX+11,keyY+40);ctx.fill();
    ctx.fillRect(keyX-14,keyY+74,scaleBar.px,4);
    ctx.textAlign='left';ctx.font='22px sans-serif';ctx.fillText(scaleBar.label,keyX-14,keyY+67);
  }
  canvas.setAttribute('aria-label',t('North-up drawing-aligned plan'));canvas.setAttribute('role','img');
  return canvas;
}

const sheets = {
  lots: ['Lotification', 'Sheet 3 · 178 proposed lots aligned to the 2013 survey. Numbers identify lots in the two phases.'],
  streets: ['Street plan', 'Sheets 3 and 5 · Planned street centrelines follow the lot frontages. Widths are symbolic.'],
  sewer: ['Sewer plan', 'Sheet 17 · Planned sanitary pipe runs and manholes.'],
  storm: ['Stormwater', 'Sheet 12 · Planned storm pipes and structures. The larger dots mark outfalls. Phase 2 drains outside the retention basin.'],
  grade: ['Grading', 'Design grades and USGS terrain · Tan lots have more estimated cut than fill. Blue lots have more estimated fill than cut.'],
  water: ['Potable water', 'Sheet 18 · The western routes fit only part of the site. Measurements are shown for the verified scope.'],
  survey: ['Survey alignment', 'Sheets 2 and 3 · Orange points were used for the fit. Green points are independent document checks.'],
  permits: ['Permits & readiness', 'Document review · November 19, 2026'],
  summary: ['Site plan summary', 'Urb. Sagrado Corazón II · Peñuelas, Puerto Rico · Document-aligned planning review'],
};

function initSheets() {
  const drawer=document.getElementById('planDrawer'), selector=document.getElementById('sheetSelect');
  const body=document.getElementById('sheetBody'), back=document.getElementById('closeSheet');
  let opener, openKey, openLot;
  function translateOptions(){
    selector.replaceChildren(...Object.entries(sheets).map(([key,[name]])=>new Option(t(name),key)));
  }
  function show(key, lot=null) {
    if(drawer.hidden) opener=document.activeElement;
    openKey=key;openLot=lot;
    const [name,caption]=lot ? [lotHeading(lot), 'Urb. Sagrado Corazón II · Peñuelas, Puerto Rico · Document-aligned planning review'] : sheets[key];
    selector.hidden=Boolean(lot);
    if(!lot)selector.value=key;
    document.getElementById('sheetName').textContent=t(name);
    document.getElementById('sheetCaption').textContent=t(caption);
    const page=document.createElement('article');
    function paragraph(words){const p=document.createElement('p');p.textContent=t(words);page.append(p);}
    if(lot) {
      paragraph(t('Phase')+' '+lot.phase+' · '+t('Lot summary'));
      page.append(planDrawing(key,false,lot));
      const facts=document.createElement('dl');facts.className='lotPrintFacts';
      for(const [label,value,unit] of lotFields(lot)){
        const term=document.createElement('dt'), definition=document.createElement('dd');
        term.textContent=t(label);definition.textContent=value==null?'—':fmt(value,2)+' '+unit;
        facts.append(term,definition);
      }
      page.append(facts);
      paragraph('Proposed Kahlua placement. Boundaries, elevations and infrastructure require field verification.');
    } else if(key==='permits') {
      paragraph('The November 2026 document review left current verification open for the construction permit, Phase 1 PUI, Phase 2 prerequisites, agency endorsements and the approved lot count.');
      paragraph('The development shown here is the proposed 178-home layout. Final agency status and field conditions require confirmation.');
    } else if(key==='water'){
      paragraph(publicText(
        `Western Phase 2 includes ${fmt(model.water.main)} m of ${model.water.diameter}-inch main and ${model.water.hydrants} hydrants. The shared approach adds ${fmt(model.water.shared)} m.`,
        `El oeste de la Fase 2 incluye ${fmt(model.water.main)} m de tubería principal de ${model.water.diameter} pulgadas y ${model.water.hydrants} hidrantes. La entrada compartida añade ${fmt(model.water.shared)} m.`));
    } else {
      if(key==='summary') paragraph('178 proposed homes · Phase 1 has 27 lots (181–207). Phase 2 has 151 lots (1–151).');
      page.append(planDrawing(key));
      if(key==='summary'){
        paragraph(publicText(
          `Storm drainage includes ${model.storm.runs.length} pipe runs. Phase 2 uses two outfalls outside the retention basin. Sanitary sewer includes ${model.sewer.runs.length} runs and ${model.sewer.nodes.length} manholes.`,
          `El drenaje pluvial incluye ${model.storm.runs.length} tramos. La Fase 2 utiliza dos descargas fuera de la charca de retención. El alcantarillado sanitario incluye ${model.sewer.runs.length} tramos y ${model.sewer.nodes.length} registros.`));
        paragraph('Source: design sheets and the 2013 survey. Lot boundaries, home placements, and infrastructure require field verification.');
      }
    }
    body.replaceChildren(page);body.scrollTop=0;drawer.hidden=false;
    for(const el of document.querySelectorAll('body > main, #panel, #layers, #tabs, #lotcard, #tourCard')) el.inert=true;
    back.focus();
  }
  function close() {
    drawer.hidden=true;
    for(const el of document.querySelectorAll('body > [inert]')) el.inert=false;
    opener?.focus();
  }
  back.onclick=close;selector.onchange=()=>show(selector.value);
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!drawer.hidden)close();});
  for(const b of document.querySelectorAll('[data-sheet]')) b.onclick=()=>show(b.dataset.sheet);
  function print(key,lot){show(key,lot);requestAnimationFrame(()=>window.print());}
  document.getElementById('sum').onclick=()=>print('summary');
  return {
    printLot:lot=>print('lot',lot),
    translate:()=>{translateOptions();if(!drawer.hidden)show(openKey,openLot);},
  };
}
