"""Read the sanitary sewer plan (sheet 17, PS101 Plano de Distribución Sanitaria) into a checked network.

Sheet 17 has no text layer. Its labels are stroked vector characters, read against character
templates averaged from the same sheet (scripts/data/sheet17-character-templates.json). Manholes are
filled rings; a run is a straight line between two manholes that the heavy main linework covers.
Printed lengths and slopes are paired with runs, and each manhole's label block (number, top T and
invert I) with its manhole, using the grading sheet's elevations to tell close candidates apart.
Every run's printed length is checked against its measured length, and where both inverts are read,
its printed slope against the fall between them. The reading code shared with the other utility
sheets is in utility_sheet_reader.py.

Writes scripts/data/sewer-network.json. Reports only: nothing in the plan or the viewer changes.
"""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPoint, Point

sys.path.insert(0, str(Path(__file__).resolve().parent))
import utility_sheet_reader as reader
from register_utility_sheets import MANHOLE_RING_PT
from utility_sheet_reader import RUN_COVER

ROOT = reader.ROOT
RECORD = 'scripts/data/sewer-network.json'
TEMPLATES_FILE = 'scripts/data/sheet17-character-templates.json'
SEWER_PAGE = 17
REBUILD_TOLERANCE = 0.02

BLOCK_REACH_PT = 60
GRADE_REACH_M, GRADE_SLACK_M = 12.0, 0.3
LENGTH_MATCH_M, SLOPE_MATCH_M = 0.5, 0.05
PLAUSIBLE_SLOPE = 0.10

PATTERNS = {
    'length_and_slope': r'^D=(\d{1,3}\.\d{2})S=0?\.(\d{3,5})$',
    'length': r'^D=(\d{1,3}\.\d{2})$',
    'slope': r'^S=0?\.(\d{3,5})$',
    'bare_length': r'^(\d{2,3}\.\d{2})$',
    'number': r'^(?:MH\.?)?N[O0]\.?(\d{1,2})$',
    'no_number': r'^(?:MH\.?)?N[O0]\.?$',
    'top': r'^T=(\d{2,3}\.\d{2})$',
    'invert': r'^I=(\d{2,3}\.\d{2,3})$',
}


def parse(text):
    return reader.parse(text, PATTERNS)


def sheet17_templates(found, root=ROOT):
    """The sheet 17 character templates, built from that sheet's pen-lettering shapes."""
    config = json.loads((root/TEMPLATES_FILE).read_text(encoding='utf-8'))
    return reader.load_templates(config['templates'], found)


def manhole_rings(sewer):
    rings = []
    for path in sewer:
        r = path['rect']
        if (path['type'] == 'f' and MANHOLE_RING_PT[0] <= r.width <= MANHOLE_RING_PT[1] and abs(r.width-r.height) <= 0.5
                and sum(1 for item in path['items'] if item[0] == 'c') >= 8):
            rings.append(((r.x0+r.x1)/2, (r.y0+r.y1)/2))
    return sorted(rings, key=lambda p: (round(p[1]), p[0]))


def run_label(text):
    """How a printed length or slope is recorded on its run, or None for other text."""
    kind, values = parse(text)
    if kind not in ('length_and_slope', 'length', 'slope', 'bare_length'):
        return None

    def record(run):
        if kind in ('length_and_slope', 'length'):
            run['length'], run['length_source'] = float(values[0]), 'D='
        if kind in ('length_and_slope', 'slope'):
            run['slope'] = float('0.'+values[-1])
        if kind == 'bare_length' and 'length' not in run:
            run['length'], run['length_source'] = float(values[0]), 'number without D='
    return record


BLOCK_LINES = (  # the I= line printed just below each T= line, and the manhole number just above
    ('invert', 4, 10, lambda block, values: block.update(invert=float(values[0]))),
    ('number', -10, -4, lambda block, values: block.update(number=int(values[0]))),
    ('no_number', -10, -4, lambda block, values: None),
)


def label_blocks(lines):
    return reader.label_blocks(lines, parse, BLOCK_LINES)


def assign_blocks(blocks, rings, ground, grades):
    """Pair label blocks with manholes by distance and by how well T matches the grading sheet nearby."""
    points = np.array(rings)
    grade_gap = [reader.grade_range_gap(grades, ground[i], GRADE_REACH_M, GRADE_SLACK_M) for i in range(len(points))]
    candidates = []
    for n, block in enumerate(blocks):
        footprint = MultiPoint([tuple(c) for c in block['centers']]).convex_hull.buffer(12)
        for i in range(len(points)):
            distance = footprint.distance(Point(points[i]))
            if distance <= BLOCK_REACH_PT:
                gap = grade_gap[i](block['top'])
                candidates.append((distance/30+2*(0.6 if gap is None else gap), n, i, distance, gap))
    assigned, used = {}, set()
    for _, n, i, distance, gap in sorted(candidates):
        if n in used or i in assigned:
            continue
        used.add(n)
        assigned[i] = {**{k: v for k, v in blocks[n].items() if k not in ('centers', 'lines')},
                       'label_distance_pt': round(distance, 1), 'grade_gap_m': None if gap is None else round(gap, 2)}
    return assigned


def slope_check(run, inverts):
    """Compare the printed slope with the fall between the two inverts."""
    a, b = run['from'], run['to']
    if 'slope' not in run or 'length' not in run or a not in inverts or b not in inverts:
        return None
    upstream, downstream = (a, b) if inverts[a] >= inverts[b] else (b, a)
    fall = run['slope']*run['length']
    drop = inverts[upstream]-inverts[downstream]
    difference = drop-fall
    if run['slope'] > PLAUSIBLE_SLOPE:
        result = 'printed slope implausible'
    elif abs(difference) <= SLOPE_MATCH_M:
        result = 'consistent'
    elif difference > 0:
        result = 'inverts fall more than the slope: possible drop at the downstream manhole'
    else:
        result = 'inverts fall less than the slope'
    return {'upstream': upstream, 'downstream': downstream, 'slope_times_length_m': round(fall, 3),
            'invert_drop_m': round(drop, 3), 'difference_m': round(difference, 3),
            'slope_from_inverts': round(drop/run['length'], 5), 'result': result}


def build(root=ROOT):
    drawings = reader.load_drawings(root, (reader.SHEET3_PAGE, SEWER_PAGE))
    sheet3, sewer = drawings[reader.SHEET3_PAGE], drawings[SEWER_PAGE]
    to_ground, shift = reader.sheet_to_ground(root, SEWER_PAGE)

    found = reader.glyphs(sheet3, sewer, shift)
    names, templates = sheet17_templates(found, root)
    lines = reader.read_lines(found, names, templates)

    rings = manhole_rings(sewer)
    ground = np.array([to_ground(p) for p in rings])
    runs = reader.runs_between(rings, reader.heavy_linework(sewer))
    labels = reader.pair_run_labels(lines, rings, runs, run_label)
    assigned = assign_blocks(label_blocks(lines), rings, ground, reader.grade_labels(root))
    inverts = {i: block['invert'] for i, block in assigned.items() if 'invert' in block}

    manholes = []
    for i, (page_point, (easting, northing)) in enumerate(zip(rings, ground)):
        lat, lon = reader.geographic(easting, northing)
        manholes.append({'id': i, 'page_pt': [round(page_point[0], 1), round(page_point[1], 1)],
                         'easting': round(float(easting), 2), 'northing': round(float(northing), 2),
                         'lat': lat, 'lon': lon, **assigned.get(i, {})})
    network_runs = []
    for k, run in enumerate(runs):
        entry = {**run, **labels.get(k, {})}
        measured = float(np.hypot(*(ground[run['to']]-ground[run['from']])))
        entry['measured_m'] = round(measured, 2)
        if 'length' in entry:
            entry['length_minus_measured_m'] = round(entry['length']-measured, 2)
        check = slope_check(entry, inverts)
        if check:
            entry['slope_check'] = check
        network_runs.append(entry)

    kinds = defaultdict(int)
    for line in lines:
        kinds[parse(line['text'])[0] or 'unread'] += 1
    with_length = [r for r in network_runs if 'length' in r]
    checks = [r['slope_check']['result'] for r in network_runs if 'slope_check' in r]
    return {
        'note': 'Generated by scripts/read_sewer_sheet.py from sheet 17 of the plan set. Labels are read from vector '
                'shapes; elevations are as printed. Not field verified.',
        **reader.source_fields(root),
        'page': SEWER_PAGE,
        'sheet': 'PS101 Plano de Distribución Sanitaria, February 2014 (OGPe 2013-210390, AAA-RS-13-57-0002)',
        'crs': 'EPSG:32161',
        'summary': {
            'manholes': len(manholes),
            'manholes_with_label_block': len(assigned),
            'manholes_with_invert': len(inverts),
            'manholes_with_number': sum(1 for m in manholes if 'number' in m),
            'runs': len(network_runs),
            'drawn_main_m': round(sum(r['measured_m'] for r in network_runs), 1),
            'runs_with_length': len(with_length),
            'lengths_within_0_5_m': sum(1 for r in with_length if abs(r['length_minus_measured_m']) <= LENGTH_MATCH_M),
            'runs_with_slope': sum(1 for r in network_runs if 'slope' in r),
            'slope_checks': {result: checks.count(result) for result in sorted(set(checks))},
            'text_lines': dict(sorted(kinds.items())),
        },
        'manholes': manholes,
        'runs': network_runs,
        'unread_lines': sorted(line['text'] for line in lines if parse(line['text'])[0] is None and len(line['text']) >= 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the recorded network is out of date')
    args = parser.parse_args()
    reader.save_or_check(build(), ROOT, RECORD, REBUILD_TOLERANCE, args.check)


if __name__ == '__main__':
    main()
