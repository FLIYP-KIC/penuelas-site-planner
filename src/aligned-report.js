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
  if ('outline_clearance_m' in home) {
    const position = `Drawing-based home faces ${escapeHtml(home.street)}. Roof/entry clearance to the nearest lot boundary: ${home.outline_clearance_m.toFixed(2)} m. ${home.front_allowance_outside_m2 > .01 ? 'The 3.5 m front allowance needs review.' : 'The 3.5 m planning allowance fits.'}`;
    return position + (home.frontage_review ? ` Saved turn from frontage: ${Math.abs(home.orientation_offset_deg)}°. Engineer review remains open.` : '');
  }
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
.lead{display:grid;gap:8px}
.lead img{display:block;width:100%;height:auto;border:1px solid #9fb3ac}
.figures{display:grid;grid-template-columns:repeat(3,1fr);gap:6px;align-content:start}
.note{color:#50625c;font-size:9px}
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
  const oneLane = homes.access.full_width_conflict.filter(lot => !homes.access.review.includes(lot));
  const review = homes.access.review;
  const tight = homes.sideClearanceUnder1m;
  const clearance = tight.length
    ? `. Homes ${homes.drawingBased ? 'with outline clearance under 1 m' : 'under 1 m from a side lot line'}: ${tight.map(escapeHtml).join(', ')}.`
    : ' and keeps at least 1 m from its side lot lines.';
  return `<h2>Home placement and driveway access</h2><ul>
<li>Each home outline stays inside its lot${clearance}</li>
${homes.frontAllowanceReview?.length ? `<li>The 3.5 m front allowance needs review on lots ${homes.frontAllowanceReview.join(', ')}.</li>` : ''}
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
  return `<h2>Money</h2><p>These totals use the current inputs in the Money tab. Phase 1 defaults come from the October 2025 one-pager and the owner's TIPS build estimate. Phase 2 defaults come from the 151-home cash-flow workbook.</p>
<table><thead><tr><th>Phase</th><th>Homes</th><th>Price</th><th>Sales</th><th>Costs</th><th>Profit</th><th>Margin</th></tr></thead><tbody>${rows}<tr><td><b>Total</b></td><td></td><td></td><td><b>${escapeHtml(total.sales)}</b></td><td><b>${escapeHtml(total.costs)}</b></td><td><b>${escapeHtml(total.profit)}</b></td><td></td></tr></tbody></table>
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
    return `<tr><td>${escapeHtml(lot.lot)}${lot.review ? ' *' : ''}</td><td>${escapeHtml(lot.phase)}</td><td>${escapeHtml(lot.block)}</td><td>${twoDecimals(lot.printedM2)}</td><td>${twoDecimals(lot.recoveredM2)}</td><td class="text">${escapeHtml(lot.street ?? 'None')}</td><td>${(lot.outlineClearanceM??lot.sideClearanceM)?.toFixed(2) ?? 'n/a'}</td><td${label === 'Clear' ? '' : ' class="review"'}>${label}</td>${cells}</tr>`;
  }).join('');
}

function accuracySection(model) {
  const confirm = model.engineerConfirm.map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  return `<h2>Accuracy and limits</h2><ul>
<li>All positions come from the engineer's drawings and are not field verified. Sheet 3 agrees with the survey coordinates to ${model.registration.checkRmsCm.toFixed(1)} cm RMS at ${model.registration.checkPoints} check corners. That measures agreement between documents, not accuracy on the ground.</li>
<li>The ${model.homes.frontAllowanceM} m front allowance is the owner's planning assumption and not a verified legal setback. Side and rear setbacks and building coverage have not been checked against a source rule.</li>
<li>The driveway check is geometric. It uses an assumed ${model.homes.laneWidthM.toFixed(1)} m lane and traced street centerlines, because the supplied drawings give no driveway rule. Driveway slopes are not checked.</li>
<li>Homes are a drawing-based exterior study of Casa Modelo Kahlua in concrete and block. Any TIPS variant is proposed. This summary is not a construction or staking document.</li>
<li>The plan is north-up: up is true north, about 0.09° from the grid north of EPSG:32161. Its scale bar is true for horizontal distances to within 0.04%. Satellite imagery is about 1 m per pixel.</li>
${confirm}</ul>`;
}

const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

/** "2027-01" → "January 2027"; "2027-06-22" → "June 22, 2027". Other text, such as "undated", is returned as is. */
function scheduleDateText(value) {
  if (!/^\d{4}-\d{2}(-\d{2})?$/.test(String(value))) return String(value);
  const [year, month, day] = String(value).split('-');
  const name = MONTHS[Number(month) - 1];
  return day ? `${name} ${Number(day)}, ${year}` : `${name} ${year}`;
}

function wholeDollars(value) {
  return `$${Math.round(value).toLocaleString('en-US')}`;
}

function fileName(file) {
  const parts = String(file).split('/');
  return parts[parts.length - 1];
}

/** "This leaves out hauling … and N other items": what the estimate does not cover, in one clause. */
function siteEstimateGap(estimate) {
  const others = estimate.not_estimated.length + estimate.unpriced.length - 1;
  return `This leaves out hauling Phase 2's surplus cut and ${others} other items listed below`;
}

/** The budget sentence. The budget is the site improvements line of the Phase 2 cash-flow workbook. */
function siteBudgetText(estimate, budgetFile) {
  const budget = estimate.comparison;
  const source = budgetFile ? ` (${escapeHtml(fileName(budgetFile))})` : '';
  return `The Phase 2 cash-flow workbook${source} budgets ${wholeDollars(budget.workbook_site_budget)} for site improvements (${wholeDollars(budget.workbook_site_budget_per_home)} per lot). Because the estimate leaves those items out, the two are not yet comparable like for like.`;
}

/**
 * The Phase 2 site estimate from scripts/data/site-estimate.json, as the summary presents it.
 * @param {object} estimate the site estimate record
 * @param {string} [budgetFile] the Phase 2 cash-flow workbook that holds the site budget
 */
function siteEstimateSection(estimate, budgetFile) {
  if (!estimate) return '';
  const range = estimate.phase2_range;
  const list = (items) => items.map(escapeHtml).join('; ');
  return `<h2>Phase 2 site estimate (screening estimate)</h2>
<p><b>${wholeDollars(range.low)} to ${wholeDollars(range.high)}</b> for Phase 2, or ${wholeDollars(range.low_per_home)} to ${wholeDollars(range.high_per_home)} per home. <b>${siteEstimateGap(estimate)}.</b> ${siteBudgetText(estimate, budgetFile)}</p>
<p>${escapeHtml(range.note)}</p>
<ul><li>Not yet estimated: ${list(estimate.not_estimated)}.</li><li>Other unpriced items: ${list(estimate.unpriced)}.</li></ul>
<p class="note">Built by scripts/site_estimate.py from measured quantities and the rates in ${escapeHtml(fileName(estimate.source.file))}. A screening estimate, not a contractor quote, and not a loan or equity figure.</p>`;
}

/** The read-only Money tab block for the same estimate. It has no inputs and changes none. */
function siteEstimateMoneyHtml(estimate, budgetFile) {
  const range = estimate.phase2_range;
  return `<b>Phase 2 site estimate (screening)</b><br>${wholeDollars(range.low)} to ${wholeDollars(range.high)} · ${wholeDollars(range.low_per_home)} to ${wholeDollars(range.high_per_home)} per home. ${siteEstimateGap(estimate).replace(' listed below', '')}.
<div class="noteText">${siteBudgetText(estimate, budgetFile)} Measured quantities priced at the 27-home site workbook's rates. Not yet estimated: ${estimate.not_estimated.map(escapeHtml).join(', ')}. Not a contractor quote. It does not change the Pad / lot input above. Details are in the Summary/PDF.</div>`;
}

/** Schedule keys as the end of "January 2027, when …". */
const SCHEDULE_START_LABELS = {
  phase1_work_starts: 'Phase 1 work starts',
  phase2_work_starts: 'Phase 2 work starts',
  phase2_site_and_construction_start: 'Phase 2 site work starts',
  phase2_cfse_first_draw: 'the first Phase 2 CFSE draw is due',
  phase2_clearing_starts: 'Phase 2 clearing starts',
  first_closings: 'the first closings are due',
  phase1_closings: 'Phase 1 closings begin',
};
/** Schedule keys as the start of "… to December 2027". */
const SCHEDULE_SPAN_LABELS = {
  phase1_last_site_draw: 'Phase 1 site work runs',
  phase1_last_construction_draw: 'Phase 1 construction runs',
  phase1_closings: 'Phase 1 closings run',
};

function scheduleLabel(labels, key) {
  return labels[key] || key.split('_').join(' ');
}

/** The last date in a schedule value such as "2027-07" or "2027-07 to 2027-12". */
function lastScheduleDate(value) {
  const parts = String(value).split(' to ');
  return parts[parts.length - 1];
}

/** The register requires {how, date, by} on a verified entry; null means nothing has been confirmed. */
function verifiedText(verified) {
  if (!verified) return 'Not verified';
  const date = verified.date ? ` ${scheduleDateText(verified.date)}` : '';
  return `Verified${date}${verified.how ? ` (${verified.how})` : ''}`;
}

/** The first supplied document behind an item, as "the <description> of <date>". */
function historicalSourceText(register, entry) {
  const source = register.sources?.[entry.historical?.[0]?.source];
  return source ? `the ${source.description} of ${scheduleDateText(source.date)}` : 'the supplied documents';
}

/** Whether a schedule date runs past an expiry date. A month-only date covers its whole month. */
function runsPast(end, expires) {
  return end.length === 7 ? end >= expires.slice(0, 7) : end > expires;
}

/** When an expiring item runs out, which document says so, and the latest scheduled date that falls after it. */
function expiryNeeded(schedule, source) {
  const expires = schedule.expires;
  const later = Object.keys(schedule).filter((key) => key !== 'expires')
    .map((key) => ({ key, end: lastScheduleDate(schedule[key]) }))
    .filter((item) => runsPast(item.end, expires))
    .sort((a, b) => b.end.localeCompare(a.end))[0];
  return `Expires ${scheduleDateText(expires)}, per ${source}${later ? `; ${scheduleLabel(SCHEDULE_SPAN_LABELS, later.key)} to ${scheduleDateText(later.end)}` : ''}`;
}

/**
 * Dated items from scripts/data/permit-register.json, earliest first: when each is needed and what is still missing.
 * @returns {{item:string, date:string, needed:string, missing:string[], status:string}[]}
 */
function permitTimingRows(register) {
  return register.items.filter((entry) => Object.keys(entry.schedule || {}).length).map((entry) => {
    const schedule = entry.schedule;
    if (schedule.expires) {
      return { item: entry.item, date: schedule.expires, needed: expiryNeeded(schedule, historicalSourceText(register, entry)), missing: entry.open, status: verifiedText(entry.verified) };
    }
    const [key, value] = Object.entries(schedule).map(([k, v]) => [k, String(v).split(' to ')[0]]).sort((a, b) => a[1].localeCompare(b[1]))[0];
    return { item: entry.item, date: value, needed: `${scheduleDateText(value)}, when ${scheduleLabel(SCHEDULE_START_LABELS, key)}`, missing: entry.open, status: verifiedText(entry.verified) };
  }).sort((a, b) => a.date.localeCompare(b.date));
}

function permitTimingSection(register) {
  if (!register) return '';
  const rows = permitTimingRows(register).map((row) => `<tr><td class="text">${escapeHtml(row.item)}</td><td class="text">${escapeHtml(row.needed)}</td><td class="text">${row.missing.map(escapeHtml).join('<br>')}</td><td class="text">${escapeHtml(row.status)}</td></tr>`).join('');
  const undated = register.items.filter((entry) => !Object.keys(entry.schedule || {}).length).map((entry) => escapeHtml(entry.item));
  return `<h2>Permit timing against the loan schedule</h2>
<table><thead><tr><th class="text">Item</th><th class="text">Needed by</th><th class="text">Not yet evidenced</th><th class="text">Status</th></tr></thead><tbody>${rows}</tbody></table>
<p>Also open, with no schedule date: ${undated.join('; ')}.</p>
<p class="note">From the document review of ${escapeHtml(scheduleDateText(register.reviewed))}: what the supplied documents state, and what no supplied document shows complete. Owner answers are recorded separately. ${register.items.some((entry) => entry.verified)
    ? 'Rows marked Verified were independently confirmed as shown; the rest are not.'
    : 'None of these items is independently verified as current agency status.'} Schedule dates come from the monthly loan workbooks.</p>`;
}

/** Figures for the sewer section, taken from the sheet 17 network read in step 3. */
function sewerSummaryModel(network) {
  return { summary: sewerSummaryText(network), reviewRuns: sewerRunRows(network).filter((row) => row.review).length };
}

function sewerSection(sewer) {
  if (!sewer) return '';
  return `<h2>Sanitary sewer (sheet 17)</h2><p>${escapeHtml(sewer.summary)} ${sewer.reviewRuns} runs are marked for the engineer's review.</p>
<p class="note">The planned network as drawn on sheet 17 in February 2014, with lengths, slopes and elevations as printed. Not field verified. Pipe sizes are not printed on the sheet.</p>`;
}

/**
 * The printable summary for the recovered lots.
 * @param {object} model figures gathered by the viewer; see tests/aligned-report.test.cjs for the shape
 * @returns {string} a complete HTML document
 */
function alignedSummaryHtml(model) {
  return `<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Sagrado Corazón II: recovered lot summary</title><style>${summaryStyles()}</style></head><body>
<header><div class="kicker">Site planning summary · ${escapeHtml(model.generatedOn)}</div><h1>Urb. Sagrado Corazón II</h1><div>Peñuelas, Puerto Rico · 178 proposed homes on the lots recovered from the engineer's sheet 3</div></header>
<section class="lead"><img src="${escapeHtml(model.image)}" alt="North-up plan of the site with the layers shown in the viewer, a north arrow and scale bar"><p class="note">North-up plan of the whole parcel. Layers as shown in the viewer when this summary was made.</p><div class="figures">${summaryFigures(model)}</div></section>
${placementSection(model)}${earthworkSection(model.earthwork)}${sheet4Section(model.sheet4)}${sewerSection(model.sewer)}${moneySection(model.money)}${siteEstimateSection(model.siteEstimate, model.siteBudgetFile)}${permitTimingSection(model.permits)}${accuracySection(model)}
<h2>All lots</h2><table><thead><tr><th>Lot</th><th>Ph</th><th>Block</th><th>Printed m²</th><th>Recovered m²</th><th class="text">Street</th><th>${model.homes.drawingBased?'Nearest boundary m':'Side m'}</th><th>Driveway</th><th>Pad m</th><th>Existing m</th><th>Change m</th><th>Cut m³</th><th>Fill m³</th></tr></thead><tbody>${lotRows(model)}</tbody></table>
<p>* Geometry, orientation, allowance, access or mapped easement review. n/c: not calculated.</p></body></html>`;
}
