/* Survey-aligned electrical design. All geometry comes from the reviewed PDF strokes. */
function electricalFeatures(network) {
  const features = [];
  function append(parts, kind, color, width) {
    for (const coordinates of parts) features.push({kind, color, width, coordinates});
  }
  for (const route of network.primary) append(route.parts, 'primaryPower', 0xffa64d, 1.45);
  for (const run of network.feeders) append(run.parts, 'secondaryPower', 0xf0d0ff, 1.05);
  for (const service of network.services) append([service.coordinates], 'secondaryPower', 0xbb80ff, 0.85);
  return features;
}

function electricalLotHtml(network, lot) {
  const service = network.services.find(s => s.lot === lot);
  if (!service) return '';
  const status = service.pedestal_path == null
    ? 'The service arrow is mapped. The drawing trace does not confirm its supply endpoint.'
    : 'The service arrow can be traced to a secondary pedestal on sheet 27.';
  return `<details><summary>Electrical service</summary><p>${status}</p><p class="noteText">Proposed underground service · ES102, September 2013.</p><button type="button" id="lotElectricalSource">Open secondary electrical sheet</button></details>`;
}

function electricalDataHtml(network) {
  const s = network.summary;
  const primaryRows = network.primary.map(r => `<tr><td>${r.poles}</td><td>${r.drawn_m.toFixed(1)}</td></tr>`).join('');
  const lotRows = network.services.map(r => `<tr><td>${r.lot}</td><td>${r.phase}</td><td>${r.pedestal_path == null ? 'Partial trace' : 'Traced to symbol'}</td></tr>`).join('');
  return `<details id="electricalData"><summary>Electrical distribution · sheets 26–27</summary>
<p><b>Primary overhead</b> · ${s.primary_traces} drawn traces, ${s.primary_drawn_m.toLocaleString('en-US')} m along the drawing. The mapped spans run between the project poles on sheet 26.</p>
<p><b>Secondary underground</b> · ${s.project_services} project-lot service arrows on sheet 27. ${s.traced_to_pedestal} can be followed to a pedestal symbol. The other ${s.project_services-s.traced_to_pedestal} stop at the last confirmed service linework. The map also shows ${s.feeder_stretches} separately identified stretches of dashed feeder.</p>
<p class="noteText">Design sheets ES101 and ES102, September 2013. Sheet 28 supplies the symbol legend. Both maps align to the survey through sheet 3 to about 5 cm on the drawings. Actual installation, pole heights and trench depths are unverified. The lines are displayed at the surface for review.</p>
<div class="reviewActions"><button data-sheet="26">Primary plan</button><button data-sheet="27">Secondary plan</button><button data-sheet="28">Electrical legend</button><button data-sheet="29">One-line diagram</button></div>
<details><summary>Primary pole spans · sheet 26</summary><p class="noteText">Measured linework, excluding gaps at symbols. This is a plan distance.</p><p class="noteText" hidden>Scroll sideways for all columns.</p><div class="auditScroll" tabindex="0" role="region" aria-label="Primary pole spans"><table class="electricalRuns"><thead><tr><th>Pole labels</th><th>Drawn m</th></tr></thead><tbody>${primaryRows}</tbody></table></div></details>
<details><summary>Electrical service by lot · sheet 27</summary><p class="noteText" hidden>Scroll sideways for all columns.</p><div class="auditScroll" tabindex="0" role="region" aria-label="Electrical service by lot"><table class="electricalRuns"><thead><tr><th>Lot</th><th>Phase</th><th>Pedestal connection</th></tr></thead><tbody>${lotRows}</tbody></table></div></details>
<p class="noteText">Feeder stretches are partial. Street lighting, spare conduits, existing roadside lines and the transmission corridor are outside this layer. Open the design sheets for their original context.</p></details>`;
}
