'use strict';

for (const button of document.querySelectorAll('nav [data-panel]')) {
  button.addEventListener('click', () => {
    for (const peer of document.querySelectorAll('nav [data-panel]')) {
      const active = peer === button;
      peer.setAttribute('aria-pressed', String(active));
      document.getElementById(peer.dataset.panel).hidden = !active;
    }
  });
}
for (const radio of document.querySelectorAll('input[name="base"]')) radio.onchange = () => {
  document.getElementById('elevKey').hidden = basemap() !== 'elevation';
  display.draw();
};
const layerChoices = document.getElementById('layerChoices');
for (const title of new Set(layers.map(([group]) => group))) {
  const field = document.createElement('fieldset'), legend = document.createElement('legend');
  legend.textContent = title;
  field.append(legend);
  for (const [group,id,name,colour,initial] of layers) {
    if (group !== title) continue;
    const label = document.createElement('label'), input = document.createElement('input');
    const mark = document.createElement('i');
    mark.className = 'swatch'; mark.style.backgroundColor = colour;
    input.type = 'checkbox'; input.checked = initial; input.id = 'layer-' + id;
    input.onchange = () => {visible[id] = input.checked; display.draw();};
    label.append(input,mark,document.createTextNode(name)); field.append(label);
  }
  if (title === 'Survey') {
    const key = document.createElement('small');
    key.textContent = 'Lot area agreement compares the outline with the drawing reference. Green is within 1%, amber is outside.';
    field.append(key);
  }
  layerChoices.append(field);
}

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
  hint.textContent = 'Scroll within the table for more rows or columns.';
  wrap.className='scroll'; wrap.tabIndex=0; wrap.setAttribute('role','region'); wrap.setAttribute('aria-label',title);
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
