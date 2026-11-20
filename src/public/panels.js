'use strict';

for(const button of document.querySelectorAll('.ptabs button')){
  button.onclick=()=>{
    for(const peer of document.querySelectorAll('.ptabs button')){
      const on=peer===button;peer.classList.toggle('on',on);
      peer.setAttribute('aria-pressed',String(on));byId(peer.dataset.panel).hidden=!on;
    }
    document.body.classList.toggle('dataOpen',button.dataset.panel==='data');
    byId('panel').scrollTop=0;
  };
}
byId('togglePanel').onclick=function(){
  const closed=document.body.classList.toggle('panelClosed');
  this.textContent=closed?'Show panel':'Hide panel';this.setAttribute('aria-expanded',String(!closed));
};
byId('toggleLayers').onclick=function(){
  const closed=byId('layers').classList.toggle('layersClosed');
  this.textContent=closed?'Show layers':'Hide layers';this.setAttribute('aria-expanded',String(!closed));
};
if(matchMedia('(max-width: 550px)').matches) {
  byId('togglePanel').click();byId('toggleLayers').click();
}
const elevationButton=document.querySelector('[data-v="utilities"]');
function changeSurface(action){
  terrainState=nextTerrainState(terrainState,action);
  const pressed=terrainPressed(terrainState);
  byId('tex').setAttribute('aria-pressed',String(pressed.satellite));
  byId('ovl').setAttribute('aria-pressed',String(pressed.overlay));
  elevationButton.setAttribute('aria-pressed',String(pressed.elevation));
  byId('layer-elevation').checked=pressed.elevation;
  byId('elevKey').hidden=!pressed.elevation;byId('alignedPlanControls').hidden=!pressed.overlay;
  display.draw();
}
byId('tex').onclick=()=>changeSurface('satellite');byId('ovl').onclick=()=>changeSurface('overlay');
elevationButton.onclick=()=>changeSurface('elevation');byId('alignedPlanOpacity').oninput=display.draw;
byId('ex').oninput=()=>{byId('exv').textContent=byId('ex').value;display.draw();};
byId('msr').onclick=function(){
  measuring=!measuring;measurePoints=[];this.setAttribute('aria-pressed',String(measuring));
  byId('gesture').textContent=measuring?'Select the first measurement point.':'Drawing-aligned review · click a lot to inspect its recovered shape.';
  display.draw();
};
byId('shot').onclick=()=>{
  display.draw();
  const rendered=map.querySelector('canvas'), output=document.createElement('canvas');
  output.width=rendered.width;output.height=rendered.height;
  const ctx=output.getContext('2d');ctx.drawImage(rendered,0,0);
  if(!byId('planKey').hidden){
    drawPlanKey(ctx,{px:parseFloat(byId('planScaleBar').style.width),label:byId('planScaleLabel').textContent},
      {width:output.width,height:output.height,pixelRatio:output.width/map.clientWidth});
  }
  output.toBlob(blob=>{
    if(!blob)return;
    const link=document.createElement('a'), url=URL.createObjectURL(blob);
    link.href=url;link.download='sagrado-corazon-site-plan.png';link.click();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  },'image/png');
};

const layerChoices=byId('layerChoices');
const legends={
  lots:'Phase 1 · blue outline. Phase 2 · gold outline.',
  audit:'Green is within 1% of the drawing reference. Amber is outside that range.',
  streets:'Traced route ribbons show the planned centreline.',
  sewer:'Sheet 17 (2014). Sanitary runs and manholes are drawn at the surface.',
  storm:'Sheet 12 (revised 2016). Larger dots mark outfalls. Phase 2 drains outside the retention basin.'
};
function layerInput(field,id,name,initial,colour,legend,onchange){
  const label=document.createElement('label'), input=document.createElement('input');
  input.type='checkbox';input.id='layer-'+id;input.checked=initial;input.onchange=onchange;
  label.append(input,' ');
  if(colour){const key=document.createElement('span');key.textContent='━ ';key.style.color=colour;label.append(key);}
  label.append(name);field.append(label);
  if(legend){const note=document.createElement('div');note.className='noteText layerLegend';note.textContent=legend;field.append(note);}
}
for(const title of new Set(layers.map(([group])=>group))){
  const collapsible=['Buildings & context','Open space'].includes(title);
  const group=document.createElement(collapsible?'details':'div');
  group.className='layerGroup';
  const heading=document.createElement(collapsible?'summary':'div');heading.className='layerGroupTitle';
  heading.textContent=title;group.append(heading);
  for(const [category,id,name,colour,initial] of layers){
    if(category!==title)continue;
    layerInput(group,id,name,initial,category==='Streets & utilities'?colour:null,legends[id],function(){
      visible[id]=this.checked;
      if(['park','play','basin'].includes(id)){
        const states=['park','play','basin'].map(key=>visible[key]), master=byId('layer-areas');
        master.checked=states.every(Boolean);master.indeterminate=!master.checked&&states.some(Boolean);
      }
      if(id==='homes')byId('hme').setAttribute('aria-pressed',String(this.checked));
      display.draw();
    });
  }
  if(title==='Buildings & context')layerInput(group,'elevation','Terrain elevation',false,null,null,()=>changeSurface('elevation'));
  if(title==='Streets & utilities'){
    layerInput(group,'areas','Park / retention',false,'#78dac6','Park, play area and retention basin outlines from sheet 3.',function(){
      for(const id of ['park','play','basin']) {visible[id]=this.checked;byId('layer-'+id).checked=this.checked;}
      display.draw();
    });
  }
  layerChoices.append(group);
}
byId('hme').onclick=()=>byId('layer-homes').click();
initSheets();

const tables = document.getElementById('tables');
const fmt = (value, digits=1) => value == null ? '—' : value.toLocaleString('en-US',{maximumFractionDigits:digits});
function section(title, text) {
  const details = document.createElement('details'), summary = document.createElement('summary');
  const note = document.createElement('p');
  summary.textContent = title; note.textContent = text;
  details.append(summary,note); tables.append(details);
  return details;
}
function table(details, title, headings, rows) {
  const wrap = document.createElement('div'), t = document.createElement('table');
  const hint = document.createElement('small');
  hint.className='noteText';
  hint.textContent = 'Scroll within the table for more rows or columns.';
  wrap.className='auditScroll'; wrap.tabIndex=0; wrap.setAttribute('role','region'); wrap.setAttribute('aria-label',title);
  t.setAttribute('aria-label',title);
  const heading = t.createTHead().insertRow(), body = t.createTBody();
  for (const h of headings) {
    const th=document.createElement('th'); th.scope='col'; th.textContent=h; heading.append(th);
  }
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().textContent = value;
  }
  wrap.append(t); details.append(hint,wrap);
}
for (const [id,title,sheet,noun] of [['storm','Storm drainage',12,'structures'],['sewer','Sanitary sewer',17,'manholes']]) {
  const {runs,nodes} = model[id];
  const metres = runs.reduce((sum,r)=>sum+r.drawn,0);
  const panel = section(title, 'Sheet ' + sheet + ' · ' + runs.length + ' pipe runs · ' + nodes.length + ' ' + noun + ' · ' + fmt(metres) + ' m measured along the drawing. Blank measurements are shown as a dash.');
  table(panel,title+' runs',['From ID','To ID','Drawn (m)','Printed (m)',id==='storm'?'Size (in)':'Slope (%)'],
    runs.map(r=>[r.start,r.end,fmt(r.drawn,2),fmt(r.printed,2),id==='storm'?fmt(r.diameter):fmt(r.slope==null?null:100*r.slope,3)]));
  table(panel,title+' structures',['Map ID','Structure','Top (m)','Invert (m)'],
    nodes.map(n=>[n.id,id==='storm'?['Inlet','Junction box','Outfall'][n.kind]:'Manhole',fmt(n.top,2),fmt(n.invert,2)]));
}
const water = model.water;
section('Potable water', 'Sheet 18 · The measured western Phase 2 routes contain ' + fmt(water.main) + ' m of ' + water.diameter + '-inch main and ' + water.hydrants + ' hydrants. The shared approach adds ' + fmt(water.shared) + ' m. Only part of the west drawing aligns with the survey, so the map omits the water route.');
const lots = section('Lots and concept homes', 'Sheet 3 registered to the 2013 survey. Compare traced lot areas with the drawing reference. Frontage and side clearance use the concept home placement.');
table(lots,'Lots and homes',['Lot','Phase','Street','Traced (m²)','Reference (m²)','Frontage (m)','Side clearance (m)'],
  model.lots.map(l=>[l.id,l.phase,model.streetNames[l.street] ?? '—',fmt(l.area,2),fmt(l.reference,2),fmt(l.frontage,2),fmt(l.clearance,2)]));
const grade = section('Grading and earthwork','Planning estimates use design pad elevations and existing USGS terrain. Cut and fill are approximate lot quantities.');
table(grade,'Grading by lot',['Lot','Pad (m)','Ground (m)','Cut (m³)','Fill (m³)'],
  model.lots.map(l=>[l.id,fmt(l.pad,2),fmt(l.existing,2),fmt(l.cut),fmt(l.fill)]));

const survey = section('Survey alignment','Sheet 3 matches seven survey corners used for the fit and 49 independent document checks. Seven southern corners could not be located on sheet 3. Agreement between drawings measures alignment on paper.');
table(survey,'Control points',['Survey point','Role','Residual (m)'],
  model.controls.map(c=>[c.point,c.fit?'Fit':'Check',fmt(c.residual,3)]));
