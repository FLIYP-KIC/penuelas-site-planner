/* Home placement, lot card text and the printable summary for the survey-aligned view.
   No DOM or THREE global access, so the tests can run these in Node. */

/**
 * Put a cloned home model at its saved placement. A clone can carry half-turns about the other two axes
 * from the rotation it was copied from, so all three axes must be set together.
 * @param {{position: {set: Function}, rotation: {set: Function}}} model
 * @param {{x: number, z: number, angle: number}} home
 */
function poseAlignedHome(model, home) {
  model.position.set(home.x, 0, home.z);
  model.rotation.set(0, home.angle, 0);
}

/** The status of an earthwork file whose figures the viewer may show. */
const EARTHWORK_READY_STATUS = 'screening_estimate';
const EARTHWORK_PENDING_TEXT = 'Pad elevation and cut/fill have not been calculated for the recovered lots yet.';

/** @param {unknown} value @returns {string} text that is safe inside HTML */
function escapeHtml(value) {
  const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  return String(value).replace(/[&<>"']/g, (character) => entities[character]);
}

/** @param {number} value @returns {string} */
function wholeNumber(value) {
  return Math.round(value).toLocaleString('en-US');
}

/** @param {number} value @returns {string} */
function twoDecimals(value) {
  return value.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

/**
 * @param {{status?: string, lots?: Array<{lot: number}>} | undefined} earthwork
 * @param {number} lot
 * @returns {{lot: number, pad_elevation_m: number, cut_m3: number, fill_m3: number} | null} null until calculated
 */
function lotEarthwork(earthwork, lot) {
  if (earthwork?.status !== EARTHWORK_READY_STATUS) return null;
  return earthwork.lots.find((record) => record.lot === lot) ?? null;
}

/** @returns {string} HTML for the lot card */
function lotEarthworkCard(earthwork, lot) {
  const record = lotEarthwork(earthwork, lot);
  if (!record) return `<p class="noteText">${EARTHWORK_PENDING_TEXT}</p>`;
  return `<div class="lotStats"><div>Engineer's pad<strong>${twoDecimals(record.pad_elevation_m)} m</strong></div>`
    + `<div>Existing ground<strong>${twoDecimals(record.existing_ground_m)} m</strong></div></div>`
    + `<div class="lotStats"><div>Cut<strong>${wholeNumber(record.cut_m3)} m³</strong></div>`
    + `<div>Fill<strong>${wholeNumber(record.fill_m3)} m³</strong></div></div>`
    + '<p class="noteText">Estimate from sheet 4 and lidar terrain. The engineer has not reviewed it.</p>';
}

/** @returns {string} one sentence on where the pad and cut/fill work stands */
function earthworkStatusSentence(earthwork) {
  return earthwork?.status === EARTHWORK_READY_STATUS
    ? "Pads and cut/fill follow the engineer's grades on sheet 4."
    : EARTHWORK_PENDING_TEXT;
}

/** @returns {string} how far existing ground must move to reach the engineer's pad */
function lotSheet4Note(comparison, lot) {
  const record = comparison?.lots?.find((item) => item.lot === lot);
  if (!record) return 'This lot could not be compared with grading sheet 4.';
  const distance = twoDecimals(Math.abs(record.change_m));
  const outcome = {
    near_design: `Existing ground under this home is within ${comparison.agreement_limit_m} m of the engineer's pad.`,
    lower_ground: `Existing ground under this home must be lowered about ${distance} m to reach the engineer's pad.`,
    raise_ground: `Existing ground under this home must be raised about ${distance} m to reach the engineer's pad.`,
  }[record.status];
  const coverage = record.surrounds_home ? '' : ' Printed elevations lie on one side of the home only.';
  return `${outcome}${coverage}`;
}

/** @returns {string} site totals for the data panel */
function earthworkPanelHtml(earthwork, comparison) {
  if (earthwork?.status !== EARTHWORK_READY_STATUS) return `<p>${EARTHWORK_PENDING_TEXT}</p>`;
  const { site } = earthwork.totals_m3;
  const volumes = `<p><b>Earthwork to the engineer's grades:</b> cut ≈ ${wholeNumber(site.cut)} m³ and fill ≈ ${wholeNumber(site.fill)} m³ across the lots, measured from ${escapeHtml(earthwork.dem.resolution_m)} m lidar ground to sheet 4.</p>`;
  if (!comparison) return volumes;
  const { counts } = comparison.summary;
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0);
  return `${volumes}<p><b>Existing ground:</b> ${counts.near_design} of ${total} homes are within ${comparison.agreement_limit_m} m of the engineer's pad. ${counts.lower_ground} need the ground lowered and ${counts.raise_ground} need it raised.</p>`;
}

/** @returns {string} text appended to the map readout */
function lotEarthworkReadout(earthwork, lot) {
  const record = lotEarthwork(earthwork, lot);
  if (!record) return ' · Concept home placement · Pad and cut/fill not calculated';
  return ` · Engineer's pad ${twoDecimals(record.pad_elevation_m)} m · Cut ≈ ${wholeNumber(record.cut_m3)} m³ · Fill ≈ ${wholeNumber(record.fill_m3)} m³`;
}

/** @returns {string} one or two sentences describing the home's position on its lot */
function homePlacementNote(home) {
  if (home.status !== 'placed') return 'Home placement needs review. No fitting envelope was found.';
  const allowance = home.front_allowance_m ? `a ${home.front_allowance_m} m front allowance` : 'no front allowance';
  const position = `Concept home faces ${escapeHtml(home.street)} with ${allowance}, ${home.side_clearance_m.toFixed(2)} m from its nearest side lot line.`;
  if (!home.frontage_review) return position;
  return `${position} This wedge lot has the home turned ${Math.abs(home.orientation_offset_deg)}° from its frontage, so the engineer should confirm the orientation.`;
}

/** @returns {string} the driveway screening result for one home */
function drivewayNote(home) {
  const { access } = home;
  if (!access) return 'Driveway access has not been checked.';
  if (access.status !== 'clear') return `Driveway to ${escapeHtml(access.street)} needs review.`;
  const lane = `Driveway reaches ${escapeHtml(access.street)} with a ${access.lane_width_m.toFixed(1)} m lane, ${access.on_lot_m.toFixed(1)} m long on the lot.`;
  return access.full_carport_width_clear ? lane : `${lane} A carport-wide driveway would cross a neighboring lot near the street.`;
}

/** @returns {string} the short driveway label used in the lot table */
function drivewayLabel(access) {
  if (access?.status !== 'clear') return 'Review';
  return access.full_carport_width_clear ? 'Clear' : 'One lane';
}

function summaryStyles() {
  return `@page{size:Letter;margin:12mm}
*{box-sizing:border-box}
body{margin:0;color:#17211e;font:10.5px/1.45 Georgia,'Times New Roman',serif}
h1,h2,th,.kicker,.figure span{font-family:'Helvetica Neue',Arial,sans-serif}
header{border-bottom:3px solid #245c50;padding-bottom:7px;margin-bottom:10px}
.kicker{color:#245c50;font-size:9px;font-weight:700;letter-spacing:.09em;text-transform:uppercase}
h1{font-size:23px;line-height:1.1;margin:2px 0}
h2{color:#245c50;font-size:12px;margin:15px 0 5px;break-after:avoid}
.lead{display:grid;grid-template-columns:1.25fr 1fr;gap:12px}
.lead img{display:block;width:100%;height:205px;object-fit:cover;border:1px solid #9fb3ac}
.figures{display:grid;grid-template-columns:1fr 1fr;gap:6px;align-content:start}
.figure{border-left:3px solid #245c50;background:#eef3f0;padding:5px 7px}
.figure span{display:block;color:#50625c;font-size:8.5px}
.figure strong{font-size:15px}
.pending{border-left:3px solid #b7791f;background:#fbf3e4;padding:6px 8px}
table{border-collapse:collapse;width:100%;font-size:9px}
thead{display:table-header-group}
th{background:#245c50;color:#fff;font-size:8px;text-align:right;padding:3px 4px}
td{border-bottom:1px solid #d5ddd9;text-align:right;padding:2px 4px}
tr{break-inside:avoid}
th:first-child,td:first-child,.text{text-align:left}
.review{color:#8a5a00;font-weight:700}
ul{margin:4px 0;padding-left:15px}
@media print{img{print-color-adjust:exact;-webkit-print-color-adjust:exact}th,.figure,.pending{print-color-adjust:exact;-webkit-print-color-adjust:exact}}`;
}

function summaryFigures(model) {
  const { access, placed } = model.homes;
  const figure = (label, value) => `<div class="figure"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value)}</strong></div>`;
  const { earthwork } = model;
  const earthworkValue = earthwork?.status === EARTHWORK_READY_STATUS
    ? `${wholeNumber(earthwork.totals_m3.site.cut)} / ${wholeNumber(earthwork.totals_m3.site.fill)} m³`
    : 'Not calculated';
  return figure('Recovered lots and concept homes', placed)
    + model.phases.map((phase) => figure(`Phase ${phase.phase} recovered area`, `${wholeNumber(phase.recoveredM2)} m²`)).join('')
    + figure('Parcel, survey of record', `${wholeNumber(model.parcelAreaM2)} m²`)
    + figure('Driveways reaching a street', `${access.clear} of ${placed}`)
    + figure("Cut / fill to the engineer's grades", earthworkValue);
}

function placementSection(model) {
  const { homes } = model;
  const oneLane = homes.access.full_width_conflict;
  const review = homes.access.review;
  const tight = homes.sideClearanceUnder1m;
  const clearance = tight.length
    ? `. Homes under 1 m from a side lot line: ${tight.map(escapeHtml).join(', ')}.`
    : ' and keeps at least 1 m from its side lot lines.';
  return `<h2>Home placement and driveway access</h2><ul>
<li>Each concept home faces its street frontage, stays inside its lot${clearance}</li>
<li>${homes.access.clear} of ${homes.placed} driveways reach their street in a geometric screening with a ${homes.laneWidthM.toFixed(1)} m lane. ${review.length ? `Lots needing review: ${review.map(escapeHtml).join(', ')}.` : 'None needs review.'}</li>
${oneLane.length ? `<li>Lots ${oneLane.map(escapeHtml).join(' and ')} fit one lane. A driveway as wide as the carport would cross a neighboring lot near the street.</li>` : ''}
${homes.orientationReview.length ? `<li>Lot ${homes.orientationReview.map(escapeHtml).join(', ')} is a wedge lot whose home is turned from its frontage. The engineer should confirm the orientation.</li>` : ''}</ul>`;
}

function earthworkSection(earthwork) {
  if (earthwork?.status !== EARTHWORK_READY_STATUS) {
    return `<h2>Pads and earthwork</h2><p class="pending">${EARTHWORK_PENDING_TEXT} The earlier figures belonged to the old lot traces, so they are not shown here.</p>`;
  }
  const row = (label, totals) => `<tr><td>${label}</td><td>${wholeNumber(totals.cut)}</td><td>${wholeNumber(totals.fill)}</td><td>${wholeNumber(totals.fill - totals.cut)}</td></tr>`;
  const list = (items) => items.map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  const { totals_m3: totals, dem } = earthwork;
  const gaps = (dem.control_checks ?? []).map((check) => Math.abs(check.difference_m));
  const stations = gaps.length
    ? ` At ${gaps.length} survey stations the lidar differs from the surveyed elevation by ${twoDecimals(Math.min(...gaps))} to ${twoDecimals(Math.max(...gaps))} m.`
    : '';
  const acquired = dem.acquired ? `, acquired ${escapeHtml(dem.acquired)}` : '';
  return `<h2>Earthwork to the engineer's grades (estimate)</h2><table><thead><tr><th>Area</th><th>Cut m³</th><th>Fill m³</th><th>Fill minus cut m³</th></tr></thead><tbody>${row('Phase 1', totals.phase_1)}${row('Phase 2', totals.phase_2)}${row('<b>Site</b>', totals.site)}</tbody></table>
<p>${escapeHtml(earthwork.method)} Terrain: ${escapeHtml(dem.source)}, ${escapeHtml(dem.resolution_m)} m grid${acquired}.${stations}</p>
<ul>${list(earthwork.assumptions)}${list(earthwork.exclusions)}</ul>`;
}

function sheet4Section(comparison) {
  if (!comparison) return '';
  const { summary, agreement_limit_m: limit } = comparison;
  const { counts } = summary;
  const total = Object.values(counts).reduce((sum, count) => sum + count, 0);
  const largest = summary.largest.slice(0, 5).map((item) => `lot ${escapeHtml(item.lot)} (${item.change_m > 0 ? '+' : ''}${twoDecimals(item.change_m)} m)`).join(', ');
  const setAside = summary.labels_set_aside.map((label) => `<li>Printed label read as ${escapeHtml(label.printed_as_read)} was not used${label.lots.length ? ` (beside lots ${label.lots.map(escapeHtml).join(', ')})` : ''}. ${escapeHtml(label.reason)}</li>`).join('');
  const limits = comparison.limits.map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  const median = `${twoDecimals(Math.abs(summary.median_change_m))} m ${summary.median_change_m < 0 ? 'down' : 'up'}`;
  return `<h2>Existing ground against the engineer's pads</h2><p><b>${counts.near_design} of ${total}</b> homes are within ${limit} m of the engineer's pad. ${counts.lower_ground} need the ground lowered and ${counts.raise_ground} need it raised. The median change under a home is ${median}. Largest changes: ${largest}.</p>
<p>${escapeHtml(comparison.method)} ${summary.labels_read} printed elevations were read from sheet 4. On ${summary.home_not_surrounded_by_labels.length} lots they lie on one side of the home only.</p>
<ul>${setAside}${limits}</ul>`;
}

function moneySection(money) {
  const rows = money.rows.map((row) => `<tr><td>${escapeHtml(row.label)}</td><td>${escapeHtml(row.homes)}</td><td>${escapeHtml(row.price)}</td><td>${escapeHtml(row.sales)}</td><td>${escapeHtml(row.costs)}</td><td>${escapeHtml(row.profit)}</td><td>${escapeHtml(row.margin)}</td></tr>`).join('');
  const { total } = money;
  return `<h2>Money</h2><table><thead><tr><th>Phase</th><th>Homes</th><th>Price</th><th>Sales</th><th>Costs</th><th>Profit</th><th>Margin</th></tr></thead><tbody>${rows}<tr><td><b>Total</b></td><td></td><td></td><td><b>${escapeHtml(total.sales)}</b></td><td><b>${escapeHtml(total.costs)}</b></td><td><b>${escapeHtml(total.profit)}</b></td><td></td></tr></tbody></table>
${money.loans ? `<p><b>${escapeHtml(money.loans)}</b></p>` : ''}
<p>Phase-block peak cash: ${escapeHtml(money.peak)}. This comes from the phase-block model and is not a loan or equity requirement.</p>`;
}

function lotRows(model) {
  return model.lots.map((lot) => {
    const record = lotEarthwork(model.earthwork, lot.lot);
    const cells = record
      ? `<td>${twoDecimals(record.pad_elevation_m)}</td><td>${twoDecimals(record.existing_ground_m)}</td><td>${twoDecimals(record.pad_elevation_m - record.existing_ground_m)}</td><td>${wholeNumber(record.cut_m3)}</td><td>${wholeNumber(record.fill_m3)}</td>`
      : '<td>n/c</td><td>n/c</td><td>n/c</td><td>n/c</td><td>n/c</td>';
    const label = drivewayLabel(lot.access);
    return `<tr><td>${escapeHtml(lot.lot)}${lot.review ? ' *' : ''}</td><td>${escapeHtml(lot.phase)}</td><td>${escapeHtml(lot.block)}</td><td>${twoDecimals(lot.printedM2)}</td><td>${twoDecimals(lot.recoveredM2)}</td><td class="text">${escapeHtml(lot.street ?? 'None')}</td><td>${lot.sideClearanceM?.toFixed(2) ?? 'n/a'}</td><td${label === 'Clear' ? '' : ' class="review"'}>${label}</td>${cells}</tr>`;
  }).join('');
}

function accuracySection(model) {
  const confirm = model.engineerConfirm.map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  return `<h2>Accuracy and limits</h2><ul>
<li>All positions come from the engineer's drawings and are not field verified. Sheet 3 agrees with the survey coordinates to ${model.registration.checkRmsCm.toFixed(1)} cm RMS at ${model.registration.checkPoints} check corners. That measures agreement between documents, not accuracy on the ground.</li>
<li>The ${model.homes.frontAllowanceM} m front allowance is the owner's planning assumption and not a verified legal setback. Side and rear setbacks and building coverage have not been checked against a source rule.</li>
<li>The driveway check is geometric. It uses an assumed ${model.homes.laneWidthM.toFixed(1)} m lane and traced street centerlines, because the supplied drawings give no driveway rule. Driveway slopes are not checked.</li>
<li>Homes are concept massing of the Casa Modelo Kahlua. This summary is not a construction or staking document.</li>
${confirm}</ul>`;
}

/**
 * The printable summary for the recovered lots.
 * @param {object} model figures gathered by the viewer; see tests/aligned-report.test.cjs for the shape
 * @returns {string} a complete HTML document
 */
function alignedSummaryHtml(model) {
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Sagrado Corazón II: recovered lot summary</title><style>${summaryStyles()}</style></head><body>
<header><div class="kicker">Site planning summary · ${escapeHtml(model.generatedOn)}</div><h1>Urb. Sagrado Corazón II</h1><div>Peñuelas, Puerto Rico · 178 proposed homes on the lots recovered from the engineer's sheet 3</div></header>
<section class="lead"><img src="${escapeHtml(model.image)}" alt="Current 3D view of the recovered lots"><div class="figures">${summaryFigures(model)}</div></section>
${placementSection(model)}${earthworkSection(model.earthwork)}${sheet4Section(model.sheet4)}${moneySection(model.money)}${accuracySection(model)}
<h2>All lots</h2><table><thead><tr><th>Lot</th><th>Ph</th><th>Block</th><th>Printed m²</th><th>Recovered m²</th><th class="text">Street</th><th>Side m</th><th>Driveway</th><th>Pad m</th><th>Existing m</th><th>Change m</th><th>Cut m³</th><th>Fill m³</th></tr></thead><tbody>${lotRows(model)}</tbody></table>
<p>* Geometry or orientation review. n/c: not calculated.</p></body></html>`;
}
