"""Read the sanitary sewer plan (sheet 17, PS101 Plano de Distribución Sanitaria) into a checked network.

Sheet 17 has no text layer. Its labels are stroked vector characters, read against character
templates averaged from the same sheet (scripts/data/sheet17-character-templates.json). Manholes are
filled rings; a run is a straight line between two manholes that the heavy main linework covers.
Printed lengths and slopes are paired with runs, and each manhole's label block (number, top T and
invert I) with its manhole, using the grading sheet's elevations to tell close candidates apart.
Every run's printed length is checked against its measured length, and where both inverts are read,
its printed slope against the fall between them.

Writes scripts/data/sewer-network.json. Reports only: nothing in the plan or the viewer changes.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_sheet_lots as register
from data_tolerance import differences
from extract_sheet_lots import PLAN_PDF
from register_utility_sheets import MANHOLE_RING_PT, RECORD as REGISTRATION

ROOT = Path(__file__).resolve().parents[1]
RECORD = 'scripts/data/sewer-network.json'
TEMPLATES_FILE = 'scripts/data/sheet17-character-templates.json'
CANDIDATES = 'src/data/registered_candidates.json'
GRADES = 'scripts/data/sheet4-grades.json'
SHEET3_PAGE, SEWER_PAGE = 3, 17
REBUILD_TOLERANCE = 0.02

PLAN_X_PT = (380, 2380)  # the general notes column lies left of this, the title block right
GLYPH_PT = (0.2, 6.0)
GROUP_GAP_PT = 5.2  # characters of one label sit 4.3-4.8 pt apart; stacked lines 5.5-7 pt
ROW_GAP_PT = 2.6
NEIGHBOUR_PT = (2.5, 6.5)  # the next character on a line; closer pairs are strokes of one character
JOIN_GAP_PT, JOIN_OFFSET_PT = 12.0, 2.0  # words of one line, such as 'MH. NO.' and its number
TALL_PT = 1.5
PICTURE_PX = (24, 32)
TEXT_HEIGHT_PT = 4.8
STROKE_PT = 0.45
UPRIGHT_PREFERENCE = 0.02

RUN_COVER = 0.85  # share of a manhole-to-manhole line the heavy main linework must cover
RUN_PT = (15, 450)
MANHOLE_END_PT = 5
LABEL_REACH_PT, LABEL_ANGLE_DEG = 16, 12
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


# --- characters -----------------------------------------------------------------------------

def page_key(rect, dx=0.0, dy=0.0):
    return (round((rect.x0+dx)*2), round((rect.y0+dy)*2), round((rect.x1+dx)*2), round((rect.y1+dy)*2))


def glyphs(sheet3, sewer, shift):
    """Small stroked shapes drawn only on the sewer sheet, inside the plan area."""
    on_sheet3 = {page_key(path['rect']) for path in sheet3}
    found = []
    for path in sewer:
        rect = path['rect']
        size = max(rect.width, rect.height)
        if path['type'] != 's' or not GLYPH_PT[0] <= size <= GLYPH_PT[1] or not PLAN_X_PT[0] <= rect.x0 <= PLAN_X_PT[1]:
            continue
        if page_key(rect, *shift) in on_sheet3 or not all(item[0] == 'l' for item in path['items']):
            continue
        segments = [((item[1].x, item[1].y), (item[2].x, item[2].y)) for item in path['items']]
        points = np.array([point for segment in segments for point in segment])
        found.append({'seqno': path['seqno'], 'center': points.mean(0), 'points': points, 'size': size, 'segments': segments})
    return found


def _union_groups(centers, linked):
    parent = list(range(len(centers)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in linked:
        parent[root(i)] = root(j)
    groups = defaultdict(list)
    for i in range(len(centers)):
        groups[root(i)].append(i)
    return list(groups.values())


def proximity_groups(found):
    centers = np.array([g['center'] for g in found])
    pairs = [(i, int(j)+i+1) for i in range(len(found)-1)
             for j in np.nonzero(np.hypot(*(centers[i+1:]-centers[i]).T) < GROUP_GAP_PT)[0]]
    return [[found[i] for i in group] for group in _union_groups(centers, pairs)]


def text_direction(centers):
    """Writing direction from each character to its nearest neighbour 2.5-6.5 pt away.

    Votes more than 20 degrees from the consensus are dropped, so a few neighbours on the next line do not tilt it."""
    angles = []
    for i in range(len(centers)):
        distance = np.hypot(*(centers-centers[i]).T)
        distance[(distance < NEIGHBOUR_PT[0]) | (np.arange(len(centers)) == i)] = np.inf
        j = int(distance.argmin())
        if distance[j] <= NEIGHBOUR_PT[1]:
            vector = centers[j]-centers[i]
            angles.append(math.atan2(vector[1], vector[0]))
    if len(angles) < 2:
        return np.linalg.svd(centers-centers.mean(0))[2][0]
    doubled = np.array(angles)*2
    mean = math.atan2(np.sin(doubled).sum(), np.cos(doubled).sum())
    keep = np.abs(np.angle(np.exp(1j*(doubled-mean)))) < math.radians(40)
    if keep.sum() >= 2:
        mean = math.atan2(np.sin(doubled[keep]).sum(), np.cos(doubled[keep]).sum())
    return np.array([math.cos(mean/2), math.sin(mean/2)])


def split_rows(group):
    """Split a group into the text lines stacked across its writing direction."""
    tall = [g for g in group if g['size'] > TALL_PT] or group
    if len(tall) < 3:
        return [group]
    direction = text_direction(np.array([g['center'] for g in tall]))
    normal = np.array([-direction[1], direction[0]])
    across = np.array([g['center']@normal for g in group])
    order = np.argsort(across)
    rows, current = [], [group[order[0]]]
    for a, b in zip(order[:-1], order[1:]):
        if across[b]-across[a] > ROW_GAP_PT:
            rows.append(current)
            current = []
        current.append(group[b])
    rows.append(current)
    return rows


def axes(rotation_deg):
    angle = math.radians(-rotation_deg)
    return np.array([math.cos(angle), math.sin(angle)]), np.array([-math.sin(angle), math.cos(angle)])


def characters(row):
    """A row's strokes gathered into characters in reading order, with the rotation that stands them upright."""
    tall = [g for g in row if g['size'] > TALL_PT] or row
    centers = np.array([g['center'] for g in tall])
    direction = np.linalg.svd(centers-centers.mean(0))[2][0] if len(tall) >= 2 else np.array([1.0, 0.0])
    if direction[0] < -0.05 or (abs(direction[0]) <= 0.05 and direction[1] > 0):
        direction = -direction
    rotation = -math.degrees(math.atan2(direction[1], direction[0]))
    along, _ = axes(rotation)
    spans = sorted(([float((g['points']@along).min()), float((g['points']@along).max()), [g]] for g in row),
                   key=lambda span: span[0])
    merged = []
    for low, high, strokes in spans:
        if merged:
            last = merged[-1]
            shared = min(high, last[1])-max(low, last[0])
            narrow = min(high-low, last[1]-last[0])
            # strokes of one character overlap along the line ('=', 'T', 'H'); a bar inside a span joins it ('4')
            if shared > 0.35*max(0.05, narrow) or (narrow < 0.3 and shared > -0.15 and max(high-low, last[1]-last[0]) > 0.3):
                merged[-1] = [min(low, last[0]), max(high, last[1]), last[2]+strokes]
                continue
        merged.append([low, high, strokes])
    return rotation, [span[2] for span in merged]


def char_center(strokes):
    return np.mean([g['center'] for g in strokes], axis=0)


def is_tall(strokes):
    return max(g['size'] for g in strokes) > TALL_PT


def text_lines(found):
    """Characters joined into text lines: proximity groups split into rows, then rows on one baseline joined."""
    fragments = []
    for group in proximity_groups(found):
        for row in split_rows(group):
            rotation, chars = characters(row)
            fragments.append({'rotation': rotation, 'chars': chars,
                              'centers': np.array([char_center(c) for c in chars]),
                              'tall': np.array([is_tall(c) for c in chars])})
    pairs = []
    for i, base in enumerate(fragments):
        if base['tall'].sum() < 2:
            continue
        along, across = axes(base['rotation'])
        base_along = base['centers']@along
        middle = (base['centers'][base['tall']]@across).mean()
        for j, other in enumerate(fragments):
            if j == i or not other['tall'].any():
                continue
            if other['tall'].sum() >= 2 and abs((other['rotation']-base['rotation']+90) % 180-90) > 4:
                continue
            other_along = other['centers']@along
            offset = np.abs(other['centers'][other['tall']]@across-middle).max()
            gap = max(other_along.min()-base_along.max(), base_along.min()-other_along.max())
            if offset < JOIN_OFFSET_PT and gap < JOIN_GAP_PT:
                pairs.append((i, j))
    lines = []
    for group in _union_groups(fragments, pairs):
        parts = [fragments[i] for i in group]
        rotation = max(parts, key=lambda part: part['tall'].sum())['rotation']
        along, _ = axes(rotation)
        chars = sorted((c for part in parts for c in part['chars']), key=lambda c: char_center(c)@along)
        lines.append({'rotation': rotation, 'chars': chars, 'center': np.mean([char_center(c) for c in chars], axis=0)})
    return lines


def picture(strokes, rotation_deg):
    """An upright image of one character, scaled by the sheet's text height so a '.' stays small."""
    width, height = PICTURE_PX
    angle = math.radians(rotation_deg)
    cosine, sine = math.cos(angle), math.sin(angle)
    turn = lambda p: (p[0]*cosine-p[1]*sine, p[0]*sine+p[1]*cosine)
    segments = [(turn(a), turn(b)) for g in strokes for a, b in g['segments']]
    xs = [p[0] for s in segments for p in s]
    ys = [p[1] for s in segments for p in s]
    cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    zoom = 3*(height-6)/TEXT_HEIGHT_PT
    image = Image.new('L', (width*3, height*3), 0)
    draw = ImageDraw.Draw(image)
    place = lambda p: (3*width/2+zoom*(p[0]-cx), 3*height/2+zoom*(p[1]-cy))
    for a, b in segments:
        draw.line([place(a), place(b)], fill=255, width=max(1, round(zoom*STROKE_PT)))
    vector = np.asarray(image.resize((width, height)), dtype=float).ravel()
    vector -= vector.mean()
    size = np.linalg.norm(vector)
    return vector/size if size else None


def load_templates(found, root=ROOT):
    config = json.loads((root/TEMPLATES_FILE).read_text(encoding='utf-8'))
    by_seqno = {g['seqno']: g for g in found}
    names, pictures = [], []
    for entry in config['templates']:
        samples = [picture([by_seqno[n] for n in sample['paths']], sample['rotation_deg']) for sample in entry['samples']]
        mean = np.mean(samples, axis=0)
        mean -= mean.mean()
        names.append(entry['char'])
        pictures.append(mean/np.linalg.norm(mean))
    return names, np.array(pictures)


def read_line(line, names, templates):
    """Read a line both ways up and keep the reading the characters support best."""
    best = None
    for flipped in (False, True):
        rotation = line['rotation']+(180 if flipped else 0)
        pictures = [picture(c, rotation) for c in line['chars']]
        if any(p is None for p in pictures):
            continue
        text, confidence, margin = [], 1.0, 1.0
        for column in (templates@np.array(pictures).T).T:
            best_by_name = {}
            for name, score in zip(names, column):
                best_by_name[name] = max(best_by_name.get(name, -1.0), float(score))
            ranked = sorted(best_by_name.items(), key=lambda pair: -pair[1])
            text.append(ranked[0][0])
            confidence = min(confidence, ranked[0][1])
            margin = min(margin, ranked[0][1]-ranked[1][1])
        reading = {'text': ''.join(text[::-1] if flipped else text), 'confidence': confidence, 'margin': margin,
                   'rotation': rotation, 'score': confidence+(0 if flipped else UPRIGHT_PREFERENCE)}
        if best is None or reading['score'] > best['score']:
            best = reading
    return best


def parse(text):
    for kind, pattern in PATTERNS.items():
        match = re.match(pattern, text)
        if match:
            return kind, match.groups()
    return None, ()


# --- network --------------------------------------------------------------------------------

def manhole_rings(sewer):
    rings = []
    for path in sewer:
        r = path['rect']
        if (path['type'] == 'f' and MANHOLE_RING_PT[0] <= r.width <= MANHOLE_RING_PT[1] and abs(r.width-r.height) <= 0.5
                and sum(1 for item in path['items'] if item[0] == 'c') >= 8):
            rings.append(((r.x0+r.x1)/2, (r.y0+r.y1)/2))
    return sorted(rings, key=lambda p: (round(p[1]), p[0]))


def heavy_linework(sewer):
    """Thick lines are drawn as thin filled outlines; their union is the drawn mains and house connections."""
    shapes = []
    for path in sewer:
        r = path['rect']
        if path['type'] != 'f' or not 8 <= max(r.width, r.height) <= 900:
            continue
        points = []
        for item in path['items']:
            points += [(p.x, p.y) for p in item[1:] if hasattr(p, 'x')]
        if len(points) >= 4:
            shape = Polygon(points).buffer(0)
            if not shape.is_empty and shape.area/max(shape.length, 1e-9) < 0.6:
                shapes.append(shape)
    return unary_union(shapes).buffer(0.35)


def runs_between(rings, heavy):
    points = np.array(rings)
    runs = []
    for i in range(len(points)):
        for j in range(i+1, len(points)):
            a, b = points[i], points[j]
            length = float(np.hypot(*(b-a)))
            if not RUN_PT[0] <= length <= RUN_PT[1]:
                continue
            line = LineString([a, b])
            if any(k not in (i, j) and line.distance(Point(points[k])) < 3 and MANHOLE_END_PT < np.hypot(*(points[k]-a)) < length-MANHOLE_END_PT
                   for k in range(len(points))):
                continue
            inner = LineString([a+(b-a)*MANHOLE_END_PT/length, b-(b-a)*MANHOLE_END_PT/length])
            cover = inner.intersection(heavy).length/inner.length
            if cover >= RUN_COVER:
                runs.append({'from': i, 'to': j, 'cover': round(cover, 3)})
    return runs


def pair_run_labels(lines, rings, runs):
    """Printed lengths and slopes on the run they sit beside, kept only when that run is clearly the nearest."""
    points = np.array(rings)
    segments = [LineString([points[r['from']], points[r['to']]]) for r in runs]
    angles = [math.degrees(math.atan2(*(points[r['to']]-points[r['from']])[::-1])) for r in runs]
    paired = defaultdict(dict)
    for line in lines:
        kind, values = parse(line['text'])
        if kind not in ('length_and_slope', 'length', 'slope', 'bare_length'):
            continue
        where = Point(line['center'])
        near = sorted((segments[k].distance(where), k) for k in range(len(runs))
                      if abs((-line['rotation']-angles[k]+90) % 180-90) < LABEL_ANGLE_DEG)
        if not near or near[0][0] > LABEL_REACH_PT or (len(near) > 1 and near[1][0] < 2*near[0][0]+3):
            continue
        run = paired[near[0][1]]
        if kind in ('length_and_slope', 'length'):
            run['length'], run['length_source'] = float(values[0]), 'D='
        if kind in ('length_and_slope', 'slope'):
            run['slope'] = float('0.'+values[-1])
        if kind == 'bare_length' and 'length' not in run:
            run['length'], run['length_source'] = float(values[0]), 'number without D='
    return paired


def label_blocks(lines):
    """Each T= line with the I= line printed just below it and the manhole number just above."""
    items = []
    for line in lines:
        kind, values = parse(line['text'])
        if kind in ('top', 'invert', 'number', 'no_number'):
            items.append({'kind': kind, 'value': values[0] if values else None, 'center': line['center'], 'rotation': line['rotation']})
    blocks = []
    for top in (item for item in items if item['kind'] == 'top'):
        along, across = axes(top['rotation'])
        block = {'top': float(top['value']), 'centers': [top['center']]}
        for kind, low, high in (('invert', 4, 10), ('number', -10, -4), ('no_number', -10, -4)):
            best = None
            for item in items:
                if item['kind'] != kind:
                    continue
                v = item['center']-top['center']
                a, b = v@along, v@across
                if abs(a) < 14 and low < b < high and (best is None or abs(a)+abs(b) < best[0]):
                    best = (abs(a)+abs(b), item)
            if best:
                if kind == 'invert':
                    block['invert'] = float(best[1]['value'])
                elif kind == 'number':
                    block['number'] = int(best[1]['value'])
                block['centers'].append(best[1]['center'])
        blocks.append(block)
    return blocks


def assign_blocks(blocks, rings, ground, grades):
    """Pair label blocks with manholes by distance and by how well T matches the grading sheet nearby."""
    points = np.array(rings)
    grade_points = np.array([(g['easting'], g['northing']) for g in grades])
    grade_values = np.array([g['value'] for g in grades])

    def grade_gap(i, top):
        near = np.hypot(*(grade_points-ground[i]).T) < GRADE_REACH_M
        if not near.any():
            return None
        low, high = grade_values[near].min(), grade_values[near].max()
        return 0.0 if low-GRADE_SLACK_M <= top <= high+GRADE_SLACK_M else float(min(abs(top-low), abs(top-high)))

    candidates = []
    for n, block in enumerate(blocks):
        footprint = MultiPoint([tuple(c) for c in block['centers']]).convex_hull.buffer(12)
        for i in range(len(points)):
            distance = footprint.distance(Point(points[i]))
            if distance <= BLOCK_REACH_PT:
                gap = grade_gap(i, block['top'])
                candidates.append((distance/30+2*(0.6 if gap is None else gap), n, i, distance, gap))
    assigned, used = {}, set()
    for _, n, i, distance, gap in sorted(candidates):
        if n in used or i in assigned:
            continue
        used.add(n)
        assigned[i] = {**{k: v for k, v in blocks[n].items() if k != 'centers'},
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
    pdf = root/PLAN_PDF
    with pymupdf.open(pdf) as document:
        for page in (SHEET3_PAGE, SEWER_PAGE):
            document[page-1].remove_rotation()
        sheet3 = document[SHEET3_PAGE-1].get_drawings()
        sewer = document[SEWER_PAGE-1].get_drawings()
    registration = json.loads((root/REGISTRATION).read_text(encoding='utf-8'))['sheets'][str(SEWER_PAGE)]
    a, b, c, d = registration['coefficients']
    coefficients = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))['registration']['coefficients']
    to_ground = lambda p: register.project_point((a*p[0]-b*p[1]+c, b*p[0]+a*p[1]+d), coefficients)

    found = glyphs(sheet3, sewer, (c, d))
    names, templates = load_templates(found, root)
    lines = []
    for line in text_lines(found):
        reading = read_line(line, names, templates)
        if reading:
            lines.append({**line, **reading})

    rings = manhole_rings(sewer)
    ground = np.array([to_ground(p) for p in rings])
    runs = runs_between(rings, heavy_linework(sewer))
    labels = pair_run_labels(lines, rings, runs)
    grades = json.loads((root/GRADES).read_text(encoding='utf-8'))['labels']
    blocks = label_blocks(lines)
    assigned = assign_blocks(blocks, rings, ground, grades)
    inverts = {i: block['invert'] for i, block in assigned.items() if 'invert' in block}

    manholes = []
    for i, (page_point, (easting, northing)) in enumerate(zip(rings, ground)):
        lon, lat = register.TO_GEOGRAPHIC.transform(easting, northing)
        manholes.append({'id': i, 'page_pt': [round(page_point[0], 1), round(page_point[1], 1)],
                         'easting': round(float(easting), 2), 'northing': round(float(northing), 2),
                         'lat': round(lat, 8), 'lon': round(lon, 8), **assigned.get(i, {})})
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
        kinds[parse(line['text'])[0] or 'unread']+=1
    with_length = [r for r in network_runs if 'length' in r]
    checks = [r['slope_check']['result'] for r in network_runs if 'slope_check' in r]
    return {
        'note': 'Generated by scripts/read_sewer_sheet.py from sheet 17 of the plan set. Labels are read from vector '
                'shapes; elevations are as printed. Not field verified.',
        'source_pdf': PLAN_PDF,
        'source_sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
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
    record = build()
    target = ROOT/RECORD
    if args.check:
        changed = differences(json.loads(target.read_text(encoding='utf-8')), record, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{RECORD} is out of date. Review the change and regenerate.')
    else:
        target.write_text(json.dumps(record, indent=1, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(record['summary'], indent=1))


if __name__ == '__main__':
    main()
