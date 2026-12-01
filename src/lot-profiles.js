/* Source-backed section and print renderers. No model display height or inferred curb level is used. */
function profileEscape(value) {
 return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function profileSlopeText(record) {
 const match = record.street_match;
 if (match.curb_elevation_m == null || match.driveway_slope_pct == null) return 'Street elevation needed';
 return `${Number(match.driveway_slope_pct).toFixed(1)}% · endpoint levels require review`;
}
function profileMarkers(record) {
 return [{id:'A',label:'Carport approach',distance:0},
         {id:'B',label:'Property line',distance:record.boundary_distance_m},
         {id:'C',label:'Street trace',distance:record.length_m}];
}
function lotProfileSvg(record) {
 const samples=record.samples, width=720, height=290, left=62, right=24, top=35, bottom=57;
 const values=samples.flatMap(s=>[s.ground_m,s.design_lot_m]).filter(v=>v!=null);
 const low=Math.floor(Math.min(...values))-1, high=Math.ceil(Math.max(...values));
 const x=d=>left+d/record.length_m*(width-left-right), y=v=>top+(high-v)/(high-low)*(height-top-bottom);
 const path=key=>samples.filter(s=>s[key]!=null).map((s,i)=>`${i?'L':'M'}${x(s.distance_m).toFixed(2)},${y(s[key]).toFixed(2)}`).join(' ');
 let grid='';
 for(let level=low;level<=high;level++) grid+=`<path d="M${left},${y(level)}H${width-right}" stroke="#dce2de"/><text x="${left-8}" y="${y(level)+4}" text-anchor="end">${level}</text>`;
 for(let d=0;d<=record.length_m;d+=2) grid+=`<text x="${x(d)}" y="${height-bottom+20}" text-anchor="middle">${d}</text>`;
 const markers=profileMarkers(record).map(m=>`<path d="M${x(m.distance)},${top}V${height-bottom}" stroke="#596a70" stroke-dasharray="3 4"/><text x="${x(m.distance)}" y="21" text-anchor="middle" font-weight="700">${m.id}</text>`).join('');
 const b=x(record.boundary_distance_m), c=x(record.length_m);
 return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Lot ${record.lot} house-to-street section ${record.section_id}. Lidar ground and sheet 4 lot surface. Street elevation needed; no driveway slope calculated." xmlns="http://www.w3.org/2000/svg"><g font-family="system-ui,sans-serif" font-size="13" fill="#263e36"><rect x="${b}" y="${top}" width="${c-b}" height="${height-top-bottom}" fill="#fff3d9"/>${grid}${markers}<text x="17" y="${height/2}" transform="rotate(-90 17 ${height/2})" text-anchor="middle">Elevation (m) · datum unconfirmed</text><text x="${width/2}" y="${height-6}" text-anchor="middle">Distance along section (m)</text><path d="${path('ground_m')}" stroke="#9d5a28" stroke-width="3" fill="none"/><path d="${path('design_lot_m')}" stroke="#08755c" stroke-width="3" fill="none"/><text x="${(b+c)/2}" y="${height-bottom-18}" text-anchor="middle" fill="#8a5214">Street grade needed</text></g></svg>`;
}
function lotProfileMapSvg(record, geometry) {
 const map=record.map, width=480, height=290, pad=28;
 const lot=geometry.lots[record.lot], street=geometry.streets[record.street];
 const points=[...lot,...record.path_survey], xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
 const minX=Math.min(...xs)-6,maxX=Math.max(...xs)+6,minY=Math.min(...ys)-6,maxY=Math.max(...ys)+6;
 const scale=Math.min((width-2*pad)/(maxX-minX),(height-2*pad)/(maxY-minY));
 const x=v=>width/2+(v-(minX+maxX)/2)*scale,y=v=>height/2-(v-(minY+maxY)/2)*scale;
 const poly=pts=>pts.map(p=>`${x(p[0]).toFixed(2)},${y(p[1]).toFixed(2)}`).join(' ');
 const marker=record.path_survey.map((p,i)=>`<circle cx="${x(p[0])}" cy="${y(p[1])}" r="5" fill="#b43b7b"/><text x="${x(p[0])+7}" y="${y(p[1])-8}" font-weight="700" paint-order="stroke" stroke="white" stroke-width="3">${'ABC'[i]}</text>`).join('');
 return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="North-up survey-grid map of lot ${record.lot}, concept home, ${profileEscape(record.street)} and section ${record.section_id}, A carport, B property line, C street trace" xmlns="http://www.w3.org/2000/svg"><defs><clipPath id="profileMapClip${record.lot}"><rect width="480" height="290"/></clipPath></defs><g clip-path="url(#profileMapClip${record.lot})" font-family="system-ui,sans-serif" font-size="13" fill="#263e36">${map.neighbours.map(n=>`<polygon points="${poly(geometry.lots[n])}" fill="#f1f3f2" stroke="#abb9b2"/>`).join('')}<polyline points="${poly(street)}" fill="none" stroke="#a5b5bc" stroke-width="5"/><polygon points="${poly(lot)}" fill="#fff2d4" stroke="#ad7d22" stroke-width="2"/><polygon points="${poly(map.home)}" fill="#b1d9cb" stroke="#08755c" stroke-width="2"/><polyline points="${poly(record.path_survey)}" fill="none" stroke="#b43b7b" stroke-width="3"/>${marker}<rect x="4" y="4" width="100" height="49" fill="white"/><text x="12" y="23">N ↑ · grid</text><text x="12" y="44">EPSG:32161</text><rect x="${width-100}" y="${height-40}" width="100" height="40" fill="white"/><path d="M${width-90},${height-22}h${5*scale}" stroke="#263e36" stroke-width="3"/><text x="${width-90}" y="${height-6}">5 m</text></g></svg>`;
}
function profileStationTable(street, profile, match) {
 const rows = profile.controls
  .filter(control => match.reference_interval_m.includes(control.station_m))
  .map(control => `<tr><td>${profileEscape(control.station_label)}</td><td>${control.design_axis_m.toFixed(2)} m</td><td>${control.historical_ground_m.toFixed(2)} m</td></tr>`);
 return `<table class="profileTable"><caption>${profileEscape(street)} · bounding stations on sheet ${profile.profile_sheet}</caption>
  <thead><tr><th>Station</th><th>Design axis</th><th>Drawn ground</th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
}

function lotProfileContent(data, record, print=false) {
 const earthwork = record.earthwork;
 const drawing = data.drawing;
 const profile = drawing.streets[record.street];
 const page = profile.profile_sheet;
 const match = record.street_match;
 const stations = profileStationTable(record.street, profile, match);
 const axisNote = match.interval_review
  ? `Station under review. ${profileEscape(match.interval_review)}`
  : `Nearest station along the drawing axis: ${match.nearest_station_m.toFixed(2)} m. C lies ${match.offset_to_axis_m.toFixed(2)} m from that axis.`;
 const rows = profileMarkers(record).map(marker => {
  const sample = record.samples.find(point => point.distance_m === marker.distance);
  const design = sample.design_lot_m == null ? 'Needed' : sample.design_lot_m.toFixed(2);
  return `<tr><td>${marker.id} · ${marker.label}</td><td>${marker.distance.toFixed(2)}</td><td>${sample.ground_m.toFixed(2)}</td><td>${design}</td></tr>`;
 });
 const volume = value => value.toLocaleString('en-US', {maximumFractionDigits:0});
 const questions = record.geometry_questions.length
  ? `<p><b>Printed dimensions to confirm.</b> ${record.geometry_questions.map(profileEscape).join(' ')}</p>` : '';
 const readings = print ? `<div class="profileReadings"><b>Field / engineer record</b>
   <span>A · carport slab ______ m</span><span>B · property line ______ m</span><span>C · curb tie-in* ______ m</span>
   <span>Actual slab-to-curb run ______ m</span><span>Datum / benchmark __________________</span>
   <span>Date __________</span><span>Reviewer __________________</span></div>` : '';
 return `<header><div class="profileEyebrow">${print ? 'Sagrado Corazón II · ' : ''}${profileEscape(record.street)} · Section ${profileEscape(record.section_id)}</div>
  <h2>Lot ${record.lot} · House to street</h2><p>Document-based planning review · field readings pending</p></header>
  <div class="profileMetrics"><div>Whole-lot cut<strong>${volume(earthwork.cut_m3)} m³</strong></div>
   <div>Whole-lot fill<strong>${volume(earthwork.fill_m3)} m³</strong></div>
   <div>Sheet 4 model pad<strong>${earthwork.pad_elevation_m.toFixed(2)} m</strong></div>
   <div>Driveway slope<strong class="profileNeeded">${profileSlopeText(record)}</strong></div></div>
  <p class="profileNote">The section follows the saved approach for ${record.length_m.toFixed(2)} m. Cut and fill cover the whole lot.</p>
  ${record.home.access_status==='review'?'<p class="profileNeeded"><b>Plan access needs review:</b> the drawing-based carport approach does not clear the geometric driveway screen.</p>':''}
  <div class="profileFigures"><figure><div class="profileGraphic">${lotProfileMapSvg(record, data.map_geometry)}</div>
   <figcaption>Grid north up · green home · magenta section. Home turn ${Math.abs(record.home.orientation_offset_deg)}° · ${record.home.outline_clearance_m!==undefined?'nearest lot boundary':'side clearance'} ${(record.home.outline_clearance_m??record.home.side_clearance_m).toFixed(2)} m.</figcaption></figure>
   <figure><div class="profileGraphic profileChart">${lotProfileSvg(record)}</div>
   <figcaption><span class="groundKey">━━</span> Lidar ground · <span class="designKey">━━</span> Sheet 4 lot surface · <span class="gapKey">■</span> Street grade needed.</figcaption></figure></div>
  <div class="profileEvidence"><div><table class="profileTable"><caption>Section ${profileEscape(record.section_id)} · metres</caption>
   <thead><tr><th>Location</th><th>Distance</th><th>Lidar</th><th>Lot surface</th></tr></thead><tbody>${rows.join('')}</tbody></table>
   <p class="profileNote">The model pad uses the lot surface at the home centre. Sheet 4 provides ${earthwork.label_count} grade label${earthwork.label_count===1?'':'s'} for this lot. Front allowance of ${record.home.front_allowance_m.toFixed(1)} m follows the owner's planning assumption.${record.home.front_allowance_outside_m2>.01?' <b>3.5 m allowance needs review; the assumption has not been reduced.</b>':''}</p></div>
   <div>${stations}<p class="profileNote">${axisNote} Sheet ${page} supplies street-axis elevations. The driveway curb level needs a separate reading.</p></div></div>
  <div class="profileQuestion"><b>Field check.</b> ${profileEscape(drawing.curb_question)} *C marks the street trace. Record the actual curb location and horizontal run to the slab.${questions}</div>
  <p class="profileNote"><b>Sources.</b> Survey-aligned sheet 3 · sheet 4 SI101, February 2014 (Phase 1 levels revised March 2, 2016) · sheet 5 SI103 · sheet ${page} ${drawing.street_profiles[page]}, ${drawing.profile_revisions[page]}.
   Horizontal coordinates: EPSG:32161. USGS 3DEP 1 m lidar, March 20, 2025, sampled at ≤0.5 m. USGS reports NAVD 88. The drawing datum and its compatibility with the lidar still need confirmation.</p>${readings}`;
}
const LOT_PROFILE_CSS=`
 .lotProfile{font:13px/1.45 system-ui,sans-serif;color:#253c34;background:#fff;padding:20px;box-sizing:border-box}
 .lotProfile h2{margin:3px 0;font-size:24px}.lotProfile header p{margin:2px 0 12px}.profileEyebrow{font-size:10px;letter-spacing:1px;color:#606e68}
 .profileMetrics{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;border-block:1px solid #ccd5d0;padding:10px 0}.profileMetrics strong{display:block;font-size:19px}.profileMetrics .profileNeeded{font-size:14px;color:#8a5214}
 .profileFigures{display:grid;grid-template-columns:38% 62%;margin:10px 0}.profileFigures figure{margin:0;min-width:0;padding-right:12px}.profileGraphic{overflow:hidden;background:#fff}.profileGraphic svg{width:100%;display:block}.profileChart{overflow-x:auto}.profileChart svg{min-width:530px}
 .profileFigures figcaption,.profileNote{font-size:11px;color:#52635a;margin:6px 0;line-height:1.45}.groundKey{color:#9d5a28}.designKey{color:#08755c}.gapKey{color:#a26418}
 .profileEvidence{display:grid;grid-template-columns:1fr 1fr;gap:20px}.profileTable{width:100%;border-collapse:collapse;font-size:11px}.profileTable caption{text-align:left;font-weight:650;margin-bottom:5px}.profileTable th,.profileTable td{border-bottom:1px solid #dce2de;text-align:right;padding:4px}.profileTable th:first-child,.profileTable td:first-child{text-align:left}
 .profileQuestion{background:#fff3d9;padding:9px 12px;font-size:12px;margin:10px 0}.profileReadings{border-top:1px solid #ccd5d0;padding-top:10px;display:flex;flex-wrap:wrap;gap:10px 22px;font-size:12px}.profileReadings b{width:100%}
 @media(max-width:650px){.lotProfile{padding:14px}.profileFigures,.profileEvidence{grid-template-columns:1fr}.profileFigures figure{padding:0;margin-bottom:10px}.profileMetrics{grid-template-columns:1fr 1fr}.profileFigures figure:first-child svg{max-height:250px}.profileEvidence{gap:12px}}
 @media print{
  @page{size:A4 landscape;margin:8mm}
  body{margin:0}.noPrint{display:none!important}.lotProfile{padding:0;font-size:11px;line-height:1.3}
  .lotProfile h2{font-size:21px}.lotProfile header p{margin-bottom:5px}.profileMetrics{grid-template-columns:repeat(4,1fr);padding:5px 0}
  .profileFigures{grid-template-columns:35% 65%;margin:5px 0}.profileEvidence{grid-template-columns:1fr 1fr}
  .profileFigures figure{padding-right:12px;margin-bottom:0}.profileGraphic svg,.profileFigures figure:first-child svg{height:195px;max-height:none;min-width:0}
  .profileChart{overflow:visible}.profileFigures figcaption,.profileNote{margin:3px 0}.profileNote{font-size:10px}
  .profileTable th,.profileTable td{padding:3px 4px}.profileQuestion{font-size:11px;margin:5px 0;padding:5px 8px}.profileQuestion p{margin:3px 0}
  .profileReadings{display:grid;grid-template-columns:repeat(4,auto);padding-top:6px;gap:7px 12px;font-size:11px}.profileReadings b{grid-column:1/-1}.profileReadings span{white-space:nowrap}
  *{print-color-adjust:exact;-webkit-print-color-adjust:exact}
 }
`;
function lotProfilePrintHtml(data,record) {
 return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lot ${record.lot} · ${profileEscape(record.street)} review sheet</title><style>${LOT_PROFILE_CSS}body{margin:0;background:#e8eeea}.lotProfile{max-width:1100px;margin:16px auto}.noPrint{padding:8px 20px}button{padding:8px 14px}@media print{body{background:white}.lotProfile{max-width:none;margin:0}}</style></head><body><div class="noPrint"><button onclick="window.print()">Print / Save PDF</button> · A4 landscape · Private site-meeting worksheet</div><main class="lotProfile">${lotProfileContent(data,record,true)}</main></body></html>`;
}
