/* Drawing evidence and plan overlays for the survey-aligned utility review. */
function waterFeatures(water) {
  const color = 0x55ead0;
  const mains = water.mains.flatMap(main => main.parts.map(coordinates => ({kind:'water', color, coordinates, width:.9})));
  const hydrants = water.hydrants.map(({point}) => ({kind:'water', color, coordinates:[point], point:true, radius:1.3}));
  return mains.concat(hydrants);
}

function utilitySheetButton(page, label) {
  return `<button type="button" data-sheet="${page}" aria-label="Open sheet ${page}, ${label}">Sheet ${page}</button>`;
}

function nearbyUtility(nearby, system, limit) {
  if (!nearby) return `<p>Coverage gap · no mapped ${system} within ${limit} m of the lot.</p>`;
  const location = nearby.distance_m < .05
    ? 'at or inside the lot boundary'
    : `${nearby.distance_m.toFixed(1)} m from the lot boundary`;
  return `<p><b>Nearby drawing feature</b> · ${escapeHtml(nearby.feature)}, ${location}.</p>`;
}

function lotEasementDescription(hit, feature) {
  const title = `<b>${feature.id} · ${feature.name}</b> (${feature.plan_status})`;
  const recorded = feature.recorded_reference
    ? `Recorded reference · ${escapeHtml(feature.recorded_reference)}.`
    : 'Recorded easement reference unavailable.';
  if (hit.alignment_hits) {
    return `<p>${title}. Alignment intersects the ${hit.alignment_hits.join(', ')}. Width and full limits need confirmation. ${recorded}</p>`;
  }
  const overlap = hit.lot_m2 ? `Mapped lot overlap ${hit.lot_m2.toFixed(2)} m².` : '';
  const crossings = [hit.home_m2 && `concept home ${hit.home_m2.toFixed(2)} m²`,
                     hit.driveway_m2 && `driveway lane ${hit.driveway_m2.toFixed(2)} m²`].filter(Boolean);
  const crossing = crossings.length
    ? `<b class="flag">Possible crossing · ${crossings.join(' and ')}.</b>`
    : 'Concept home and driveway clear of this outline.';
  return `<p>${title}. ${feature.width_basis} ${overlap} ${crossing} ${recorded}</p>`;
}

function utilityLotHtml(record, lot) {
  const row = record.lots[lot];
  const {power, sewer, storm, water} = row;
  const pages = record.source_pages;
  const limit = record.nearby_limit_m;
  const easements = row.easements.length
    ? row.easements.map(hit => lotEasementDescription(hit, record.easements.find(feature => feature.id === hit.id))).join('')
    : '<p>Sheet 30 review · no mapped easement intersects the lot, concept home or driveway.</p>';
  const powerService = power.secondary.status === 'drawn'
    ? 'Drawn connection · secondary service traced to a pedestal.'
    : 'Partial drawing trace · service arrow mapped, supply endpoint unconfirmed.';
  const sewerService = sewer.service
    ? `<p><b>Drawn connection</b> · service lateral joins ${escapeHtml(sewer.service.main)}.</p>`
    : '<p>Lot service lateral unconfirmed in this drawing review.</p>';
  const basin = storm.catchment;
  const stormEvidence = basin
    ? `<p><b>Drawn catchment ${escapeHtml(basin.id)}</b> drains to inlet ${escapeHtml(basin.inlet)}, then inlet ${escapeHtml(basin.next_inlet)} and the ${escapeHtml(basin.outfall)}. The design street centerline falls ${basin.street_grade_pct}% toward ${escapeHtml(basin.downhill_toward)}. The exact path from the driveway along the curb needs field elevations.</p>
${utilitySheetButton(pages.catchments, 'Drainage catchments')}${utilitySheetButton(pages.street_profile, 'Calle 4 street profile')}`
    : '<p>Individual lot drainage path unconfirmed.</p>';
  const waterService = water.service?.status === 'drawn'
    ? `<p><b>Drawn connection</b> · service stroke joins the 4-inch main at ${escapeHtml(water.service.main)}.</p>`
    : water.service?.status === 'partial'
      ? `<p><b>Partial drawing trace</b> · service stroke reaches the ${escapeHtml(water.service.fitting || water.service.main)}. ${water.service.fitting ? 'A planned takeoff for this lot is likely. ' : ''}Supply through the fitting is unconfirmed.</p>`
      : '<p>Lot service connection unconfirmed in this drawing review.</p>';
  const waterCoverage = {
    matched: 'West section · frontage inside the matched area.',
    partial: 'Partial coverage · frontage crosses the western fit limit.',
    outside: 'Map coverage gap · frontage beyond the matched western area.',
    outside_east: 'Map coverage gap · east section beyond sheet 18’s matched area.',
  }[water.coverage];
  const field = row.field_observations.length
    ? row.field_observations.map(o => `<p>${escapeHtml(o.date)} · ${escapeHtml(o.finding)} · ${escapeHtml(o.source)}</p>`).join('')
    : '<p>No dated lot-level field evidence supplied.</p>';
  return `<details class="utilityLot"><summary>Utility service &amp; easements</summary>
<p class="noteText">${escapeHtml(row.street)} · drawing-based review</p>
<button type="button" data-utility-map>Show easements &amp; driveway</button>
<h4>Electrical easements</h4>${easements}${utilitySheetButton(pages.easements, 'Electrical easements')}
<h4>Power</h4><p><b>Secondary</b> · ${powerService}</p>
${power.secondary_feeder_nearby ? nearbyUtility(power.secondary_feeder_nearby, 'feeder', limit) : ''}
${utilitySheetButton(pages.secondary, 'Secondary electrical')}
<p><b>Primary overhead</b></p>${nearbyUtility(power.primary_nearby, 'primary line', limit)}${utilitySheetButton(pages.primary, 'Primary electrical')}
<h4>Sanitary sewer</h4>${sewerService}${nearbyUtility(sewer.nearby, 'sewer main', limit)}${utilitySheetButton(pages.sewer, 'Sanitary sewer')}
<h4>Storm drainage</h4>${nearbyUtility(storm.nearby, 'storm pipe or structure', limit)}${stormEvidence}${utilitySheetButton(pages.storm, 'Storm drainage')}
<h4>Potable water</h4>${waterService}<p>${waterCoverage}</p>
${['matched', 'partial'].includes(water.coverage) ? nearbyUtility(water.nearby, 'registered water main', limit) : ''}
${utilitySheetButton(pages.water, 'Potable water')}
<h4>Field evidence</h4>${field}</details>`;
}

function utilityDataHtml(record) {
  const {summary, water, source_pages:pages} = record;
  const features = record.easements.map(f => `<li><b>${f.id} · ${f.name}</b> · ${f.location}. ${f.width_basis}</li>`).join('');
  return `<details class="utilityData"><summary>Utility service by lot · ${summary.lots} lots</summary>
<p>Use <b>Overview → Inspect a lot</b> to see mapped easements, proposed services, nearby lines and field evidence. Nearby features are measured within ${record.nearby_limit_m} m of the recovered lot boundary. A service trace follows visible drawing linework.</p>
<h4>Electrical easements</h4>
<p>${record.easement_sheet}, ${record.easement_date} · ${summary.easement_areas} outlined areas and ${summary.easement_alignments} alignment with width unconfirmed. Registered through sheet 3 (${record.crs}), ${record.easement_registration_rms_pt.toFixed(3)} pt RMS drawing agreement.</p>
<p>${summary.lots_with_easements} lots overlap mapped easements. Concept screening checks the home envelope and the 3 m driveway lane from the carport to the lot line and street axis. Recorded references and field checks are pending.</p>
<div class="reviewActions">${utilitySheetButton(pages.easements, 'Electrical easements')}${utilitySheetButton(pages.electrical_legend, 'Electrical legend')}${utilitySheetButton(pages.primary, 'Pole P6 on the primary plan')}</div>
<details><summary>Sheet 30 features</summary><ul>${features}</ul></details>
<h4>Potable water coverage</h4>
<p>PS102, February 2014 · map shows ${water.mapped_main_m.toLocaleString('en-US')} m of 4-inch main and ${summary.mapped_hydrants} hydrants within the matched west area. The east section and unmatched west edges need alignment review.</p>
<p><b>${water.shared_approach.length_m.toFixed(1)} m · Shared PR-132 approach</b><br>Quantity from sheet 18 for both sections, outside the mapped fit. ${escapeHtml(water.shared_approach.connection_detail)} Tapping scope and phase allocation are open.</p>
${utilitySheetButton(pages.water, 'Potable water')}</details>`;
}

function utilityPolygonMesh(rings, project, color, opacity, order) {
  const vertices = [];
  const distanceSquared = (a, b) => (a.x - b.x) ** 2 + (a.z - b.z) ** 2;
  function triangle(a, b, c) {
    const edge = [[a, b, c], [b, c, a], [c, a, b]].sort((u, v) => distanceSquared(v[0], v[1]) - distanceSquared(u[0], u[1]))[0];
    if (distanceSquared(edge[0], edge[1]) <= 24 ** 2) {
      for (const point of [a, b, c]) vertices.push(point.x, point.y, point.z);
      return;
    }
    const [start, end, third] = edge;
    const {lat, lon} = terrainHitCoordinates((start.x + end.x) / 2, (start.z + end.z) / 2, META);
    const mid = project(lat, lon, 3.2);
    triangle(start, mid, third);
    triangle(mid, end, third);
  }
  for (const ring of rings) {
    const points = ring.map(p => project(...p, 3.2));
    const faces = THREE.ShapeUtils.triangulateShape(points.map(p => new THREE.Vector2(p.x, p.z)), []);
    for (const [a, b, c] of faces) triangle(points[a], points[b], points[c]);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({
    color, opacity, side:THREE.DoubleSide, transparent:true, depthTest:false, depthWrite:false,
  }));
  mesh.renderOrder = order;
  return mesh;
}

function utilityEdges(paths, project, color, closed) {
  const segments = [];
  for (const path of paths) {
    const points = closed ? path.concat([path[0]]) : path;
    for (let i = 1; i < points.length; i++) {
      const [a, b] = [points[i - 1], points[i]];
      const count = Math.max(1, Math.ceil(project(...a, 0).distanceTo(project(...b, 0)) / 5));
      let from = project(...a, 3.4);
      for (let j = 1; j <= count; j++) {
        const to = project(a[0] + (b[0] - a[0]) * j / count, a[1] + (b[1] - a[1]) * j / count, 3.4);
        segments.push(from, to);
        from = to;
      }
    }
  }
  const options = {color, depthTest:false, depthWrite:false, transparent:true, opacity:.98};
  const material = closed ? new THREE.LineBasicMaterial(options)
    : new THREE.LineDashedMaterial({...options, dashSize:.85, gapSize:.6});
  const lines = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(segments), material);
  if (!closed) lines.computeLineDistances();
  lines.renderOrder = 6;
  return lines;
}

function createLotUtilityOverlay(scene, record, project) {
  const overlay = new THREE.Group();
  scene.add(overlay);
  const outlines = record.easements.filter(f => f.width_m !== null).map(f => f.coordinates);
  const axes = record.easements.filter(f => f.width_m === null).map(f => f.coordinates);
  const phases = [1, 2].map(phase => {
    const rows = Object.values(record.lots).filter(row => row.phase === phase);
    return {phase, driveways: rows.flatMap(row => row.driveway), group: new THREE.Group()};
  });
  let selectedLot, showHomes, selection;

  function clear(group) {
    for (const item of [...group.children]) {
      group.remove(item);
      item.geometry?.dispose();
      item.material?.dispose();
    }
  }
  function drawSelection() {
    clear(selection);
    const hits = record.lots[selectedLot]?.easements ?? [];
    const lots = hits.flatMap(h => h.lot_overlap ?? []);
    const crossings = hits.flatMap(h => h.crossings ?? []);
    if (lots.length) selection.add(utilityPolygonMesh(lots, project, 0xffd85c, .6, 6));
    if (showHomes && crossings.length) selection.add(utilityPolygonMesh(crossings, project, 0xff615c, .9, 7));
  }
  function draw() {
    clear(overlay);
    overlay.add(utilityPolygonMesh(outlines, project, 0xffd85c, .32, 4));
    overlay.add(utilityEdges(outlines, project, 0xffd85c, true), utilityEdges(axes, project, 0xffe7aa, false));
    for (const phase of phases) {
      clear(phase.group);
      phase.group.add(utilityPolygonMesh(phase.driveways, project, 0xe8f7ff, .62, 5));
      overlay.add(phase.group);
    }
    if (selection) clear(selection);
    selection = new THREE.Group();
    overlay.add(selection);
    drawSelection();
  }
  function sync(visible, homes, phase, lot) {
    overlay.visible = visible;
    for (const layer of phases) layer.group.visible = homes && (phase === 0 || phase === layer.phase);
    if (selectedLot !== lot || showHomes !== homes) {
      selectedLot = lot;
      showHomes = homes;
      drawSelection();
    }
  }
  draw();
  return {draw, sync};
}
