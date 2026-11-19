/* Sewer network read from sheet 17 (scripts/read_sewer_sheet.py) as map features and table rows.
   No DOM or THREE access, so tests/sewer.test.cjs can run them in Node. */

const SEWER_COLOR = { run: 0xf472b6, review: 0xfbbf24, manhole: 0xffffff, unlabelled: 0x9ca3af };
const SEWER_LENGTH_MATCH_M = 0.5;
const SEWER_RUN_WIDTH_M = 1.2, SEWER_MANHOLE_RADIUS_M = 1.8;  // drawn wide enough to read over the street ribbons

/** "MH 6" when the number was read, otherwise its invert, otherwise "unread". */
function manholeName(manhole) {
  if (manhole.number !== undefined) return 'MH ' + manhole.number;
  if (manhole.invert !== undefined) return 'I=' + manhole.invert.toFixed(2);
  return 'unread';
}

/** Why a run needs the engineer's review, or '' when nothing stands out. */
function runReviewReason(run) {
  if (run.length === undefined) return 'No length label';
  if (Math.abs(run.length_minus_measured_m) > SEWER_LENGTH_MATCH_M) return 'Printed length differs from the drawn run';
  const check = run.slope_check;
  if (check && check.result !== 'consistent') return check.result.charAt(0).toUpperCase() + check.result.slice(1);
  return '';
}

/** A short form of the review reason for the Data tab table. */
const SEWER_REVIEW_SHORT = {
  'No length label': 'No label',
  'Printed length differs from the drawn run': 'Length',
  'Printed slope implausible': 'Slope typo?',
  'Inverts fall less than the slope': 'Falls less',
  'Inverts fall more than the slope: possible drop at the downstream manhole': 'Drop?',
};

/** Lines for the runs and points for the manholes, in the [lat, lon] form the review layer draws. */
function sewerFeatures(network) {
  const manholes = network.manholes;
  const runs = network.runs.map(function (run) {
    const a = manholes[run.from], b = manholes[run.to];
    return { kind: 'sewer', name: manholeName(a) + ' – ' + manholeName(b), source_page: network.page,
             coordinates: [[a.lat, a.lon], [b.lat, b.lon]],
             color: runReviewReason(run) ? SEWER_COLOR.review : SEWER_COLOR.run, width: SEWER_RUN_WIDTH_M };
  });
  const points = manholes.map(function (m) {
    const read = m.number !== undefined || m.invert !== undefined;
    return { kind: 'sewer', point: true, name: manholeName(m), source_page: network.page,
             coordinates: [[m.lat, m.lon]], color: read ? SEWER_COLOR.manhole : SEWER_COLOR.unlabelled, radius: SEWER_MANHOLE_RADIUS_M };
  });
  return runs.concat(points);
}

function fixed(value, digits) {
  return value === undefined ? '—' : value.toFixed(digits);
}

/** One row per run for the Data tab: flagged runs first, then upstream to downstream where known. */
function sewerRunRows(network) {
  const manholes = network.manholes;
  return network.runs.map(function (run) {
    const check = run.slope_check;
    const from = check ? check.upstream : run.from, to = check ? check.downstream : run.to;
    return {
      from: manholeName(manholes[from]), to: manholeName(manholes[to]),
      printed: fixed(run.length, 2), measured: run.measured_m.toFixed(2),
      slope: run.slope === undefined ? '—' : (100 * run.slope).toFixed(2),
      review: runReviewReason(run), short: SEWER_REVIEW_SHORT[runReviewReason(run)] || '',
    };
  }).sort(function (a, b) { return (b.review ? 1 : 0) - (a.review ? 1 : 0); });
}

/** A one-paragraph summary of what was read and checked. */
function sewerSummaryText(network) {
  const s = network.summary;
  const checks = s.slope_checks;
  const checked = Object.keys(checks).reduce(function (sum, key) { return sum + checks[key]; }, 0);
  return s.manholes + ' manholes and ' + s.runs + ' runs (' + Math.round(s.drawn_main_m).toLocaleString('en-US') + ' m) read from sheet 17. '
    + s.lengths_within_0_5_m + ' of ' + s.runs_with_length + ' printed lengths match the drawn runs within 0.5 m. '
    + 'Of ' + checked + ' runs with a slope and both inverts, ' + (checks.consistent || 0) + ' are consistent.';
}

/** The Data tab section: summary, one row per run (flagged rows in amber) and the source note. */
function sewerDataHtml(network) {
  const rows = sewerRunRows(network).map(function (r) {
    return '<tr' + (r.review ? ' style="color:#fbbf24" title="' + r.review + '"' : '') + '><td>' + r.from + '</td><td>' + r.to
      + '</td><td>' + r.printed + ' / ' + r.measured + '</td><td>' + r.slope + '</td><td>' + (r.short || '—') + '</td></tr>';
  }).join('');
  return '<details><summary>Sanitary sewer · sheet 17</summary><p class="noteText">' + sewerSummaryText(network) + '</p>'
    + '<p class="noteText" hidden>Scroll sideways to see all columns.</p><div class="auditScroll" role="region" aria-label="Sanitary sewer runs" tabindex="0"><table class="sewerRuns" style="font-size:10px;width:100%;table-layout:fixed"><colgroup><col style="width:22%">'
    + '<col style="width:22%"><col style="width:22%"><col style="width:16%"><col style="width:18%"></colgroup>'
    + '<thead><tr><th>From</th><th>To</th><th>Length m</th><th>Slope %</th><th>Review</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
    + '<p class="noteText">Length: printed / drawn. Review: <b>Drop?</b> the inverts fall more than the slope, possibly a drop manhole. <b>Falls less</b> the inverts '
    + 'fall less than the slope. <b>Slope typo?</b> the printed slope is implausible. <b>Length</b> the printed length differs from the drawn run. '
    + '<b>No label</b> no printed length.</p>'
    + '<p class="noteText">The planned network as drawn in February 2014, with lengths, slopes and elevations as printed. '
    + 'Amber runs on the map need the engineer’s review. Not field verified. Pipe sizes are not printed on this sheet.</p></details>';
}
