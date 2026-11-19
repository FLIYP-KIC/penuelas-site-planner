"""Read the storm drainage plan (sheet 12, SI402 Plano de Facilidades Pluviales) into a checked network.

Sheet 12 has no text layer. Its run labels (D= lengths and pipe diameters) are pen lettering in the sewer
sheet's font, read with the sheet 17 templates plus a diameter sign sampled here. Its structure labels
(POCETO NO., T=, I=) are bold lettering drawn as filled outlines, read with templates averaged from this
sheet. Both are in scripts/data/sheet12-character-templates.json, and the reading code shared with the
sewer sheet is in utility_sheet_reader.py.

Inlets (pocetos) are square outlines, the junction box (registro) a filled disc, and outfalls are
headwall symbols at the end of a pipe. A run is a straight line between two of them that the heavy pipe
linework covers. Each label block is tied to its structure by the leader line drawn between them, and kept
only when the leader reaches exactly one structure. Every run's printed length is checked against its
measured length; flow is traced to the outfalls, and the printed inverts and pipe sizes are checked along it.

Writes scripts/data/storm-network.json. Reports only: nothing in the plan or the viewer changes.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_sheet_lots as register
import utility_sheet_reader as reader
from read_sewer_sheet import SEWER_PAGE, sheet17_templates

ROOT = reader.ROOT
RECORD = 'scripts/data/storm-network.json'
TEMPLATES_FILE = 'scripts/data/sheet12-character-templates.json'
STORM_PAGE = 12
REBUILD_TOLERANCE = 0.02

PEN = reader.TextStyle(refine_direction=True, steady_chars=3)
BOLD = reader.TextStyle(filled=True, refine_direction=True, text_height_pt=5.28, stroke_pt=0.3, group_gap_pt=9.5, row_gap_pt=0.5, steady_chars=3)
PIPE_HALF_WIDTH_PT = 0.8  # the pipes are drawn 1.0-1.2 pt wide
INLET_PT = (6.8, 8.4)
DISC_TRIANGLES = 12  # the junction box disc is a fan of small filled triangles around one point
HEADWALL_PT, WING_PT = (9, 16), (4.5, 8.5)

RUN_LABEL_ANGLE_DEG = 20  # some size labels are drawn up to 15 degrees off their pipe
WEAK_END_SCORE = 0.5  # a stray stroke read as a last or first character, such as a centreline dash
BLOCK_ALONG_PT = 20
LEADER_GAP_PT = 5.0  # a leader starts 3.6-3.9 pt from its label block
LEADER_REACH_PT = 5.0  # and ends this close to its structure's centre
PIPE_CORRIDOR_PT = 1.5
LEADER_EXTENT_PT = 150
GRADE_REACH_M, GRADE_SLACK_M = 12.0, 0.3
LENGTH_MATCH_M, LEVEL_M = 0.5, 0.005
BASIN_REACH_M = 10.0
BASIN_NAME = 'Retention basin'
CANDIDATES = reader.CANDIDATES

PATTERNS = {
    'length': r'^D=(\d{1,3}\.\d{2})$',
    'length_without_point': r'^D=(\d{1,3})(\d{2})$',  # every length prints two decimals
    'bare_length': r'^(\d{1,3}\.\d{2})$',
    'diameter': r'^(\d{2})ø$',  # the inch marks have a filled head that pen-lettering shapes leave out
    'inlet': r'^P[O0]CET[O0]N[O0]\.?(\d{1,2}A?)$',
    'registro': r"^REGISTR[O0]'*([A-Z])'*$",
    'top': r'^T=(\d{2,3}\.\d{2})$',
    'invert': r'^I=(\d{2,3}\.\d{2})$',
}


def parse(text):
    return reader.parse(text, PATTERNS)


# --- characters -----------------------------------------------------------------------------

def read_labels(drawings, root=ROOT):
    """Pen and bold lines on sheet 12, each read with its own templates."""
    sheet3, sheet12, sheet17 = (drawings[p] for p in (reader.SHEET3_PAGE, STORM_PAGE, SEWER_PAGE))
    config = json.loads((root/TEMPLATES_FILE).read_text(encoding='utf-8'))
    _, shift17 = reader.sheet_to_ground(root, SEWER_PAGE)
    _, shift12 = reader.sheet_to_ground(root, STORM_PAGE)
    names17, templates17 = sheet17_templates(reader.glyphs(sheet3, sheet17, shift17), root)
    pen = reader.glyphs(sheet3, sheet12, shift12, PEN)
    names, templates = reader.load_templates(config['pen']['templates'], pen, PEN)
    pen_lines = [trim_weak_ends(line) for line in reader.read_lines(pen, names17+names, np.vstack([templates17, templates]), PEN)]
    bold = reader.glyphs(sheet3, sheet12, shift12, BOLD)
    names, templates = reader.load_templates(config['bold']['templates'], bold, BOLD)
    return pen_lines, reader.read_lines(bold, names, templates, BOLD)


def trim_weak_ends(line):
    """Drop a weakly read first or last character when the rest of the line is then a label.

    Dashes of the street centreline sometimes run on from the end of a run label."""
    if parse(line['text'])[0] is not None or len(line['text']) < 4:
        return line
    for cut in (slice(None, -1), slice(1, None)):
        dropped = line['scores'][-1] if cut.stop else line['scores'][0]
        if dropped < WEAK_END_SCORE and parse(line['text'][cut])[0] is not None:
            return {**line, 'text': line['text'][cut], 'scores': line['scores'][cut], 'trimmed': line['text']}
    return line


# --- structures -----------------------------------------------------------------------------

def _kinds(path):
    return Counter(item[0] for item in path['items'])


def _outline(path):
    return Polygon([point for segment in reader.outline_segments(path['items']) for point in segment]).buffer(0)


def inlets(sheet):
    """Pocetos: square outlines with rounded corners, about 7.5 pt across."""
    found = []
    for path in sheet:
        r, kinds = path['rect'], _kinds(path)
        if (path['type'] == 'f' and INLET_PT[0] <= r.width <= INLET_PT[1] and INLET_PT[0] <= r.height <= INLET_PT[1]
                and abs(r.width-r.height) <= 0.8 and kinds['l'] >= 8 and 4 <= kinds['c'] <= 9):
            found.append({'kind': 'inlet', 'page_pt': ((r.x0+r.x1)/2, (r.y0+r.y1)/2), 'seqnos': [path['seqno']]})
    return found


def junction_boxes(sheet):
    """Registros: a filled disc, drawn as a fan of small triangles sharing their apex."""
    apexes = defaultdict(list)
    for path in sheet:
        if path['type'] == 'fs' and _kinds(path) == Counter({'l': 3}) and max(path['rect'].width, path['rect'].height) <= 4:
            for point in {(round(x, 1), round(y, 1)) for segment in reader.outline_segments(path['items']) for x, y in segment}:
                apexes[point].append(path['seqno'])
    return [{'kind': 'junction box', 'page_pt': point, 'seqnos': seqnos} for point, seqnos in apexes.items() if len(seqnos) >= DISC_TRIANGLES]


def headwalls(sheet):
    """Outfall headwalls: a bar with a flared wing, plus a second wing drawn on its own.

    The bent leader lines of some labels have the same outline as the bar, but no second wing."""
    bars = [p for p in sheet if p['type'] == 'f' and _kinds(p) == Counter({'l': 4, 'c': 5})
            and HEADWALL_PT[0] <= max(p['rect'].width, p['rect'].height) <= HEADWALL_PT[1]]
    wings = [p for p in sheet if p['type'] == 'f' and _kinds(p) == Counter({'l': 2, 'c': 4})
             and WING_PT[0] <= max(p['rect'].width, p['rect'].height) <= WING_PT[1]]
    found = []
    for bar in bars:
        shape = _outline(bar)
        touching = [w for w in wings if _outline(w).distance(shape) < 0.5]
        if touching:
            found.append({'kind': 'headwall', 'shape': shape.union(unary_union([_outline(w) for w in touching])),
                          'seqnos': [bar['seqno']]+[w['seqno'] for w in touching]})
    return found


def pipe_end_at(headwall, shapes, exclude):
    """Where a pipe meets a headwall: the end of the straight pipe line that touches it."""
    best = None
    for path, shape in shapes:
        if path['seqno'] in exclude or _kinds(path) != Counter({'l': 2, 'c': 4}):
            continue
        corners = np.array(shape.minimum_rotated_rectangle.exterior.coords)[:4]
        edges = np.hypot(*(np.roll(corners, -1, 0)-corners).T)
        long = int(edges[:2].argmax())
        width = edges[1-long]
        ends = [(corners[i]+corners[(i+1) % 4])/2 for i in (1-long, 3-long)]
        axis = (ends[1]-ends[0])/np.linalg.norm(ends[1]-ends[0])
        for end in (ends[0]+axis*width/2, ends[1]-axis*width/2):
            gap = Point(end).distance(headwall['shape'])
            if best is None or gap < best[0]:
                best = (gap, end)
    return tuple(float(v) for v in best[1]) if best and best[0] < 0.5 else None


def structures(sheet, shapes):
    found = sorted(inlets(sheet)+junction_boxes(sheet), key=lambda s: (round(s['page_pt'][1]), s['page_pt'][0]))
    used = {n for s in found for n in s['seqnos']}
    for headwall in headwalls(sheet):
        end = pipe_end_at(headwall, shapes, used | set(headwall['seqnos']))
        if end:
            found.append({'kind': 'headwall', 'page_pt': end, 'seqnos': headwall['seqnos']})
    return found


# --- labels ---------------------------------------------------------------------------------

def run_label(text):
    """How a printed length or pipe diameter is recorded on its run, or None for other text."""
    kind, values = parse(text)
    if kind not in ('length', 'length_without_point', 'bare_length', 'diameter'):
        return None

    def record(run):
        if kind == 'length':
            run['length'], run['length_source'] = float(values[0]), 'D='
        elif kind == 'length_without_point':
            run['length'], run['length_source'] = float(values[0]+'.'+values[1]), 'D= with the decimal point unread'
        elif kind == 'bare_length' and 'length' not in run:
            run['length'], run['length_source'] = float(values[0]), 'number without D='
        elif kind == 'diameter':
            run['diameter_in'] = int(values[0])
    return record


BLOCK_LINES = (  # the structure's name printed just above each T= line, and its invert just below
    ('inlet', -10, -4, lambda block, values: block.update(name=values[0])),
    ('registro', -10, -4, lambda block, values: block.update(name='Registro '+values[0] if values[0] else 'Registro')),
    ('invert', 4, 10, lambda block, values: block.update(invert=float(values[0]))),
)


def leader_lines(shapes, found, runs, exclude, base, shift):
    """Short thick lines that are not pipes, symbols or base plan, joined where they touch: the label leaders.

    The street edges are drawn thick on this sheet too, so lines that sheet 3 also draws are left out."""
    on_base = {reader.page_key(path['rect']) for path in base}
    points = np.array([s['page_pt'] for s in found])
    corridors = unary_union([LineString([points[r['from']], points[r['to']]]).buffer(PIPE_CORRIDOR_PT) for r in runs])
    pieces = []
    for path, shape in shapes:
        r = path['rect']
        if path['seqno'] in exclude or reader.page_key(r, *shift) in on_base or max(r.width, r.height) > LEADER_EXTENT_PT:
            continue
        piece = shape.difference(corridors)
        if not piece.is_empty:
            pieces.append(piece)
    merged = unary_union(pieces).buffer(0.2)
    return list(getattr(merged, 'geoms', [merged]))


def assign_blocks(blocks, found, leaders, ground, grades):
    """Tie each label block to the structure its leader reaches, when it reaches exactly one."""
    labelled = [k for k, s in enumerate(found) if s['kind'] != 'headwall']
    assigned, unpaired = {}, []
    for block in blocks:
        points = [point for line in block['lines'] for chars in line['chars'] for piece in chars for point in piece['points']]
        footprint = MultiPoint(points).convex_hull.buffer(LEADER_GAP_PT)
        reached = {k for leader in leaders if leader.intersects(footprint)
                   for k in labelled if leader.distance(Point(found[k]['page_pt'])) <= LEADER_REACH_PT}
        entry = {key: value for key, value in block.items() if key not in ('centers', 'lines')}
        if len(reached) != 1 or next(iter(reached)) in assigned:
            unpaired.append({**entry, 'structures_reached': len(reached)})
            continue
        k = reached.pop()
        gap = reader.grade_range_gap(grades, ground[k], GRADE_REACH_M, GRADE_SLACK_M)(block['top'])
        assigned[k] = {**entry, 'grade_gap_m': None if gap is None else round(gap, 2)}
    return assigned, unpaired


# --- checks ---------------------------------------------------------------------------------

def trace_flow(found, runs):
    """Direct every run toward the outfall headwall its part of the network drains to."""
    links = defaultdict(list)
    for k, run in enumerate(runs):
        links[run['from']].append(k)
        links[run['to']].append(k)
    outfall, downstream = {}, {}
    for start, structure in enumerate(found):
        if structure['kind'] != 'headwall':
            continue
        outfall[start] = start
        queue = deque([start])
        while queue:
            node = queue.popleft()
            for k in links[node]:
                other = runs[k]['to'] if runs[k]['from'] == node else runs[k]['from']
                if other in outfall:
                    continue
                outfall[other], downstream[k] = start, (other, node)
                queue.append(other)
    return outfall, downstream


def invert_check(run, upstream, downstream, inverts):
    """The fall between the printed inverts in the direction of flow."""
    if upstream not in inverts or downstream not in inverts:
        return None
    drop = inverts[upstream]-inverts[downstream]
    length = run.get('length', run['measured_m'])
    result = ('falls toward the outfall' if drop > LEVEL_M else
              'level' if drop >= -LEVEL_M else 'rises toward the outfall')
    return {'invert_drop_m': round(drop, 3), 'slope': round(drop/length, 5), 'result': result}


def diameter_check(k, runs, flow):
    """A pipe should be no smaller than any pipe flowing into its upstream end."""
    if k not in flow or 'diameter_in' not in runs[k]:
        return None
    upstream = flow[k][0]
    feeding = [runs[j]['diameter_in'] for j, (_, to) in flow.items() if to == upstream and 'diameter_in' in runs[j]]
    if not feeding:
        return None
    return 'smaller than a pipe flowing into it' if runs[k]['diameter_in'] < max(feeding) else 'no smaller than the pipes flowing in'


def to_ground_geographic(lat, lon):
    return np.array(register.FROM_GEOGRAPHIC.transform(lon, lat))


def phase_screening(root, found, ground, outfall):
    """Which outfall the inlet nearest each deal lot drains to, and how far each phase is from the basin.

    The nearest inlet is a screening proxy for where a lot's runoff is collected, not a catchment boundary."""
    candidates = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))
    basin = Polygon([to_ground_geographic(*p) for p in next(f for f in candidates['features'] if f['name'] == BASIN_NAME)['coordinates']])
    inlets_ = [k for k, s in enumerate(found) if s['kind'] != 'headwall' and k in outfall]
    phases = {}
    for phase in (1, 2):
        lots = [lot for lot in candidates['lots'] if lot['phase'] == phase]
        by_outfall = Counter()
        nearest_basin_inlet = []
        for lot in lots:
            centre = to_ground_geographic(*lot['label'])
            distance = [float(np.hypot(*(ground[k]-centre))) for k in inlets_]
            by_outfall[outfall[inlets_[int(np.argmin(distance))]]] += 1
            nearest_basin_inlet.append(min((d for d, k in zip(distance, inlets_) if basin.distance(Point(ground[outfall[k]])) <= BASIN_REACH_M),
                                           default=None))
        lot_polygons = [Polygon([to_ground_geographic(*p) for p in lot['poly']]) for lot in lots]
        phases[str(phase)] = {
            'lots': len(lots),
            'lots_by_outfall_of_nearest_inlet': {str(k): n for k, n in sorted(by_outfall.items())},
            'nearest_lot_to_retention_basin_m': round(min(basin.distance(p) for p in lot_polygons), 1),
            'nearest_basin_inlet_m': round(min(d for d in nearest_basin_inlet if d is not None), 1),
        }
    return basin, phases


# --- record ---------------------------------------------------------------------------------

def build(root=ROOT):
    drawings = reader.load_drawings(root, (reader.SHEET3_PAGE, STORM_PAGE, SEWER_PAGE))
    sheet = drawings[STORM_PAGE]
    to_ground, shift = reader.sheet_to_ground(root, STORM_PAGE)
    pen_lines, bold_lines = read_labels(drawings, root)

    shapes = reader.heavy_shapes(sheet, PIPE_HALF_WIDTH_PT)
    found = structures(sheet, shapes)
    points = [s['page_pt'] for s in found]
    ground = np.array([to_ground(p) for p in points])
    heavy = unary_union([shape for _, shape in shapes]).buffer(0.35)
    runs = reader.runs_between(points, heavy)
    labels = reader.pair_run_labels(pen_lines, points, runs, run_label, angle_deg=RUN_LABEL_ANGLE_DEG, alongside=True)
    blocks = reader.label_blocks(bold_lines, parse, BLOCK_LINES, BLOCK_ALONG_PT)
    leaders = leader_lines(shapes, found, runs, {n for s in found for n in s['seqnos']}, drawings[reader.SHEET3_PAGE], shift)
    assigned, unpaired = assign_blocks(blocks, found, leaders, ground, reader.grade_labels(root))
    inverts = {k: block['invert'] for k, block in assigned.items() if 'invert' in block}
    outfall, flow = trace_flow(found, runs)
    basin, phases = phase_screening(root, found, ground, outfall)

    network_runs = []
    for k, run in enumerate(runs):
        entry = {**run, **labels.get(k, {})}
        entry['measured_m'] = round(float(np.hypot(*(ground[run['to']]-ground[run['from']]))), 2)
        if 'length' in entry:
            entry['length_minus_measured_m'] = round(entry['length']-entry['measured_m'], 2)
        if k in flow:
            entry['upstream'], entry['downstream'] = flow[k]
            check = invert_check(entry, *flow[k], inverts)
            if check:
                entry['invert_check'] = check
        network_runs.append(entry)
    for k, entry in enumerate(network_runs):
        check = diameter_check(k, network_runs, flow)
        if check:
            entry['diameter_check'] = check

    records = []
    for k, (structure, page_point, (easting, northing)) in enumerate(zip(found, points, ground)):
        lat, lon = reader.geographic(easting, northing)
        entry = {'id': k, 'kind': structure['kind'], 'page_pt': [round(page_point[0], 1), round(page_point[1], 1)],
                 'easting': round(float(easting), 2), 'northing': round(float(northing), 2), 'lat': lat, 'lon': lon,
                 **assigned.get(k, {})}
        if k in outfall:
            entry['outfall'] = outfall[k]
        if structure['kind'] == 'headwall':
            entry['retention_basin_distance_m'] = round(basin.distance(Point(ground[k])), 1)
            entry['receives'] = 'retention basin' if entry['retention_basin_distance_m'] <= BASIN_REACH_M else 'outside the retention basin'
            entry['serves'] = sorted(j for j, o in outfall.items() if o == k and j != k)
        records.append(entry)

    kinds = Counter(parse(line['text'])[0] or 'unread' for line in pen_lines+bold_lines)
    with_length = [r for r in network_runs if 'length' in r]
    checks = [r['invert_check']['result'] for r in network_runs if 'invert_check' in r]
    headwall_ids = [k for k, s in enumerate(found) if s['kind'] == 'headwall']
    return {
        'note': 'Generated by scripts/read_storm_sheet.py from sheet 12 of the plan set. Labels are read from vector '
                'shapes; elevations and sizes are as printed. Not field verified.',
        **reader.source_fields(root),
        'page': STORM_PAGE,
        'sheet': 'SI402 Plano de Facilidades Pluviales, February 2014, revision 1 of 20/02/16 (Fase I)',
        'crs': 'EPSG:32161',
        'summary': {
            'structures': dict(sorted(Counter(s['kind'] for s in found).items())),
            'structures_with_label_block': len(assigned),
            'label_blocks_unpaired': len(unpaired),
            'structures_with_invert': len(inverts),
            'runs': len(network_runs),
            'drawn_pipe_m': round(sum(r['measured_m'] for r in network_runs), 1),
            'runs_with_length': len(with_length),
            'lengths_within_0_5_m': sum(1 for r in with_length if abs(r['length_minus_measured_m']) <= LENGTH_MATCH_M),
            'runs_with_diameter': sum(1 for r in network_runs if 'diameter_in' in r),
            'pipe_m_by_diameter_in': {str(d): round(sum(r['measured_m'] for r in network_runs if r.get('diameter_in') == d), 1)
                                      for d in sorted({r['diameter_in'] for r in network_runs if 'diameter_in' in r})},
            'invert_checks': {result: checks.count(result) for result in sorted(set(checks))},
            'diameter_checks': dict(sorted(Counter(r['diameter_check'] for r in network_runs if 'diameter_check' in r).items())),
            'runs_not_draining_to_an_outfall': sum(1 for k in range(len(runs)) if k not in flow),
            'outfalls': {str(k): {'receives': records[k]['receives'], 'structures': len(records[k]['serves'])} for k in headwall_ids},
            'text_lines': dict(sorted(kinds.items())),
        },
        'phases': phases,
        'structures': records,
        'runs': network_runs,
        'unpaired_label_blocks': unpaired,
        'trimmed_lines': sorted(({'read': line['trimmed'], 'kept': line['text']} for line in pen_lines if 'trimmed' in line),
                                key=lambda line: line['read']),
        'unread_lines': sorted(line['text'] for line in pen_lines+bold_lines
                               if parse(line['text'])[0] is None and len(line['text']) >= 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded network is out of date')
    args = parser.parse_args()
    reader.save_or_check(build(), ROOT, RECORD, REBUILD_TOLERANCE, args.check)


if __name__ == '__main__':
    main()
