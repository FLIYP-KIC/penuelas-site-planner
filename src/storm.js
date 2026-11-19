/* Storm drainage network read from sheet 12 (scripts/read_storm_sheet.py) as map features and table rows.
   No DOM or THREE access, so tests/storm.test.cjs can run them in Node. */

const STORM_COLOR = { run: 0x38bdf8, review: 0xfbbf24, structure: 0xffffff, unlabelled: 0x9ca3af, outfall: 0x38bdf8, basinOutfall: 0x78dac6 };
const STORM_LENGTH_MATCH_M = 0.5;
const STORM_STRUCTURE_RADIUS_M = 1.6, STORM_OUTFALL_RADIUS_M = 2.6;

/** The run's ends in the direction of flow; the drawn ends where no flow was traced. */
function stormRunEnds(run) {
  return run.upstream === undefined ? [run.from, run.to] : [run.upstream, run.downstream];
}

/** Ribbons widen with the printed pipe size so 18- to 36-inch pipes can be told apart. Not to scale. */
function stormRunWidth(run) {
  return run.diameter_in === undefined ? 1.2 : (18 + run.diameter_in) / 30;  // 18 in: 1.2 m, 36 in: 1.8 m
}

/** "Poceto 7A", "Registro A", "Outfall below Poceto 13", or "unread". */
function stormStructureName(network, id) {
  const s = network.structures[id];
  if (s.kind === 'headwall') {
    const last = network.runs.find(function (r) { return r.downstream === id; });
    return 'Outfall below ' + (last ? stormStructureName(network, last.upstream) : 'an unread structure');
  }
  if (s.name === undefined) return 'unread';
  return s.kind === 'inlet' ? 'Poceto ' + s.name : s.name;
}

/** The short form for the Data tab table: "P7A", "Reg. A", "Outfall". */
function stormShortName(network, id) {
  const s = network.structures[id];
  if (s.kind === 'headwall') return 'Outfall';
  if (s.name === undefined) return 'unread';
  return s.kind === 'inlet' ? 'P' + s.name : s.name.replace('Registro', 'Reg.');
}

/** Why a run needs the engineer's review, or '' when nothing stands out. */
function stormRunReviewReason(run) {
  const check = run.invert_check;
  if (check && check.result !== 'falls toward the outfall') return check.result.charAt(0).toUpperCase() + check.result.slice(1);
  if (run.diameter_check === 'smaller than a pipe flowing into it') return 'Smaller than a pipe flowing into it';
  if (run.length === undefined) return 'No length label read';
  if (Math.abs(run.length_minus_measured_m) > STORM_LENGTH_MATCH_M) return 'Printed length differs from the drawn run';
  if (run.diameter_in === undefined) return 'No size label read';
  return '';
}

/** A short form of the review reason for the Data tab table. */
const STORM_REVIEW_SHORT = {
  'Rises toward the outfall': 'Rises',
  'Level': 'Level',
  'Smaller than a pipe flowing into it': 'Size',
  'No length label read': 'No length',
  'Printed length differs from the drawn run': 'Length',
  'No size label read': 'No size',
};

/** Lines for the runs and points for the structures, in the [lat, lon] form the review layer draws. */
function stormFeatures(network) {
  const structures = network.structures;
  const runs = network.runs.map(function (run) {
    const ends = stormRunEnds(run), a = structures[ends[0]], b = structures[ends[1]];
    return { kind: 'storm', name: stormStructureName(network, ends[0]) + ' – ' + stormStructureName(network, ends[1]),
             source_page: network.page, coordinates: [[a.lat, a.lon], [b.lat, b.lon]],
             color: stormRunReviewReason(run) ? STORM_COLOR.review : STORM_COLOR.run, width: stormRunWidth(run) };
  });
  const points = structures.map(function (s) {
    const outfall = s.kind === 'headwall';
    const color = outfall ? (s.receives === 'retention basin' ? STORM_COLOR.basinOutfall : STORM_COLOR.outfall)
      : (s.top !== undefined || s.invert !== undefined ? STORM_COLOR.structure : STORM_COLOR.unlabelled);
    return { kind: 'storm', point: true, name: stormStructureName(network, s.id), source_page: network.page,
             coordinates: [[s.lat, s.lon]], color: color, radius: outfall ? STORM_OUTFALL_RADIUS_M : STORM_STRUCTURE_RADIUS_M };
  });
  return runs.concat(points);
}

function stormFixed(value, digits) {
  return value === undefined ? '—' : value.toFixed(digits);
}

/** One row per run for the Data tab, upstream to downstream, flagged runs first. */
function stormRunRows(network) {
  return network.runs.map(function (run) {
    const reason = stormRunReviewReason(run), check = run.invert_check, ends = stormRunEnds(run);
    return {
      from: stormShortName(network, ends[0]), to: stormShortName(network, ends[1]),
      printed: stormFixed(run.length, 2), measured: run.measured_m.toFixed(2),
      size: run.diameter_in === undefined ? '—' : run.diameter_in + '″',
      slope: check ? (100 * check.slope).toFixed(2) : '—',
      review: reason, short: STORM_REVIEW_SHORT[reason] || '',
    };
  }).sort(function (a, b) { return (b.review ? 1 : 0) - (a.review ? 1 : 0); });
}

/** Each outfall with the structures that drain to it, the basin's first. */
function stormOutfalls(network) {
  return network.structures.filter(function (s) { return s.kind === 'headwall'; }).map(function (s) {
    return { id: s.id, name: stormStructureName(network, s.id), toBasin: s.receives === 'retention basin',
             basinDistance: s.retention_basin_distance_m,
             inlets: s.serves.map(function (k) { return network.structures[k]; }).filter(function (k) { return k.kind === 'inlet'; }).length,
             structures: s.serves.length };
  }).sort(function (a, b) { return (b.toBasin ? 1 : 0) - (a.toBasin ? 1 : 0); });
}

/** A one-paragraph summary of what was read and checked. */
function stormSummaryText(network) {
  const s = network.summary, sizes = Object.keys(s.pipe_m_by_diameter_in).map(Number).sort(function (a, b) { return a - b; });
  return s.structures.inlet + ' inlets, ' + s.structures['junction box'] + ' junction box and ' + s.structures.headwall + ' outfalls, with '
    + s.runs + ' runs (' + Math.round(s.drawn_pipe_m).toLocaleString('en-US') + ' m), read from sheet 12. '
    + s.lengths_within_0_5_m + ' of ' + s.runs_with_length + ' printed lengths match the drawn runs within 0.5 m. '
    + 'Pipes are ' + sizes[0] + ' to ' + sizes[sizes.length - 1] + ' inches.';
}

/** Where each phase drains, from the outfalls and the inlet nearest each lot. */
function stormDrainageText(network) {
  const outfalls = stormOutfalls(network), basin = outfalls.find(function (o) { return o.toBasin; });
  const others = outfalls.filter(function (o) { return !o.toBasin; });
  const phase = function (p) { return network.phases[p]; };
  const lotsTo = function (p, o) { return phase(p).lots_by_outfall_of_nearest_inlet[String(o.id)] || 0; };
  const phase2 = others.map(function (o) {
    return o.name.replace('Outfall below ', '') + ' (' + lotsTo('2', o) + ' lots, ' + Math.round(o.basinDistance) + ' m from the basin)';
  }).join(' and ');
  return 'Only the ' + basin.name.charAt(0).toLowerCase() + basin.name.slice(1) + ' reaches the retention basin. '
    + 'All ' + phase('1').lots + ' Phase 1 lots are nearest to inlets that drain to it. '
    + 'Phase 2’s ' + phase('2').lots + ' lots are nearest to inlets that drain to the outfalls below ' + phase2 + '. '
    + 'No pond is drawn for these two outfalls.';
}

/** The Data tab section: summary, where each phase drains, one row per run (flagged rows in amber) and the source note. */
function stormDataHtml(network) {
  const rows = stormRunRows(network).map(function (r) {
    return '<tr' + (r.review ? ' style="color:#fbbf24" title="' + r.review + '"' : '') + '><td>' + r.from + ' → ' + r.to
      + '</td><td>' + r.printed + ' / ' + r.measured + '</td><td>' + r.size + '</td><td>' + r.slope + '</td><td>' + (r.short || '—') + '</td></tr>';
  }).join('');
  return '<details><summary>Storm drainage · sheet 12</summary><p class="noteText">' + stormSummaryText(network) + '</p>'
    + '<p class="noteText">' + stormDrainageText(network) + '</p>'
    + '<p class="noteText" hidden>Scroll sideways to see all columns.</p><div class="auditScroll" role="region" aria-label="Storm drainage runs" tabindex="0"><table class="stormRuns" style="font-size:10px;width:100%;table-layout:fixed"><colgroup><col style="width:25%">'
    + '<col style="width:22%"><col style="width:15%"><col style="width:18%"><col style="width:20%"></colgroup>'
    + '<thead><tr><th>Run</th><th>Length m</th><th>Size</th><th>Slope %</th><th>Review</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
    + '<p class="noteText">Run: upstream → downstream. P: poceto (inlet). Reg.: registro (junction box). Length: printed / drawn. Slope: the fall between the printed inverts. '
    + 'Review: <b>Rises</b> the inverts rise toward the outfall. <b>Length</b> the printed length differs from the drawn run. '
    + '<b>No length</b>, <b>No size</b> no label read for the run.</p>'
    + '<p class="noteText">The planned network as drawn in February 2014 and revised for Phase I in February 2016, with lengths, sizes and '
    + 'elevations as printed. Amber runs on the map need the engineer’s review. Not field verified.</p></details>';
}
