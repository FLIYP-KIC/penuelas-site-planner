"""Read the dimensions printed on sheet 3 and compare them with the recovered lot edges.

Printed numbers on the sheet are vector shapes, not text. Each label is matched digit by digit against
templates averaged from the same drawing. Reports only: this module never changes a lot.
"""
import json
import math
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from shapely.geometry import LineString, Point

import extract_sheet_lots as sheet

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_FILE = 'scripts/data/sheet3-dimension-templates.json'

MIN_GLYPH_PT, MAX_GLYPH_PT = 0.25, 8.5
GLYPH_GAP_PT = 6.2  # characters of one label sit closer together than this
MAX_LABEL_PARTS = 9
DOT_SHARE = 0.34  # a decimal point is much smaller than the digits beside it
BASELINE_TOLERANCE_PT = 1.6
PART_OVERLAP = 0.35  # strokes overlapping this much along the baseline form one digit
DECIMALS = 2
IMAGE_WIDTH, IMAGE_HEIGHT = 40, 60
IMAGE_MARGIN = 10
OVERSAMPLE = 3
BLUR = 1.6
MIN_CONFIDENCE, MIN_MARGIN = 0.85, 0.04
UPRIGHT_PREFERENCE = 0.02  # drafting text reads upright unless the digits clearly say otherwise

SIMPLIFY_M = 0.106
MIN_STRAIGHT_M = 2.47
MAX_ARC_CHORD_M = 5.5
ARC_TURN_DEG = (2, 32)
MIN_CURVE_TURN_DEG = 15
CORNER_DEG = 30
EDGE_JOIN_DEG = 8
PARALLEL = 0.96
LABEL_REACH_PT = 11  # labels are printed beside the line they measure
CURVE_LABEL_REACH_PT = 13
LABEL_OVERHANG_PT = 3
MAX_PIECES = 3
TOLERANCE_M = {'corner': 0.15, 'tangent': 1.0, 'curve': 0.5}


def _runs(path):
    runs = []
    for item in path['items']:
        if item[0] == 'l':
            runs.append([tuple(item[1]), tuple(item[2])])
        elif item[0] == 'c':
            runs.append(sheet.flatten_curve(*[tuple(point) for point in item[1:5]], steps=8))
    return runs


def _rings(path):
    return [ring for ring in sheet.split_subpaths(_runs(path)) if len(ring) >= 3]


def _turned(point, cosine, sine):
    return point[0]*cosine-point[1]*sine, point[0]*sine+point[1]*cosine


def digit_image(paths, rotation_deg):
    """A blurred, normalized picture of one digit, stood upright."""
    angle = math.radians(rotation_deg)
    cosine, sine = math.cos(angle), math.sin(angle)
    rings = [[_turned(point, cosine, sine) for point in ring] for path in paths for ring in _rings(path)]
    if not rings:
        return None
    xs, ys = [p[0] for ring in rings for p in ring], [p[1] for ring in rings for p in ring]
    height = max(ys)-min(ys)
    if height <= 0:
        return None
    zoom = (IMAGE_HEIGHT-IMAGE_MARGIN)/height
    left, top = IMAGE_WIDTH/2-zoom*(min(xs)+max(xs))/2, IMAGE_HEIGHT/2-zoom*(min(ys)+max(ys))/2
    size = (IMAGE_WIDTH*OVERSAMPLE, IMAGE_HEIGHT*OVERSAMPLE)
    canvas = Image.new('1', size, 0)
    for ring in rings:
        mask = Image.new('1', size, 0)
        ImageDraw.Draw(mask).polygon([(OVERSAMPLE*(left+zoom*x), OVERSAMPLE*(top+zoom*y)) for x, y in ring], fill=1)
        canvas = ImageChops.logical_xor(canvas, mask)
    small = canvas.convert('L').resize((IMAGE_WIDTH, IMAGE_HEIGHT), Image.BOX).filter(ImageFilter.GaussianBlur(BLUR))
    picture = np.asarray(small, dtype=float).ravel()
    picture -= picture.mean()
    size_of = np.linalg.norm(picture)
    return picture/size_of if size_of else None


def load_templates(drawings, root=ROOT):
    config = json.loads((root/TEMPLATES_FILE).read_text())
    paths = {path['seqno']: path for path in drawings}
    names, pictures = [], []
    for entry in config['templates']:
        samples = [digit_image([paths[number] for number in sample['paths']], sample['rotation_deg'])
                   for sample in entry['samples']]
        mean = np.mean(samples, axis=0)
        mean -= mean.mean()
        names.append(entry['digit'])
        pictures.append(mean/np.linalg.norm(mean))
    return names, np.array(pictures)


def glyph_groups(drawings):
    """Small filled shapes gathered into clusters that sit close together on the sheet."""
    glyphs = []
    for path in drawings:
        rect = path['rect']
        size = max(rect.width, rect.height)
        if path['type'] == 'f' and MIN_GLYPH_PT <= size <= MAX_GLYPH_PT and all(i[0] in 'lc' for i in path['items']):
            glyphs.append({'path': path, 'center': ((rect.x0+rect.x1)/2, (rect.y0+rect.y1)/2), 'size': size})
    centers = np.array([glyph['center'] for glyph in glyphs])
    parent = list(range(len(glyphs)))

    def root_of(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(glyphs)-1):
        gaps = np.hypot(*(centers[i+1:]-centers[i]).T)
        for j in np.nonzero(gaps < GLYPH_GAP_PT)[0]:
            parent[root_of(i)] = root_of(int(j)+i+1)
    groups = defaultdict(list)
    for i, glyph in enumerate(glyphs):
        groups[root_of(i)].append(glyph)
    return [group for group in groups.values() if len(group) <= MAX_LABEL_PARTS]


def label_layout(group):
    """The digits of a label in reading order, or None if the group is not a dimension."""
    largest = max(glyph['size'] for glyph in group)
    dots = [glyph for glyph in group if glyph['size'] < DOT_SHARE*largest]
    parts = [glyph for glyph in group if glyph['size'] >= DOT_SHARE*largest]
    if len(dots) != 1 or not 3 <= len(parts) <= 8:
        return None
    centers = np.array([glyph['center'] for glyph in parts])
    offsets = centers-centers.mean(axis=0)
    baseline = np.linalg.svd(offsets)[2][0]
    if np.abs(offsets@np.array([-baseline[1], baseline[0]])).max() > BASELINE_TOLERANCE_PT:
        return None
    if baseline[0] < -0.05 or (abs(baseline[0]) <= 0.05 and baseline[1] > 0):
        baseline = -baseline
    rotation = -math.degrees(math.atan2(baseline[1], baseline[0]))
    angle = math.radians(rotation)
    cosine, sine = math.cos(angle), math.sin(angle)
    spans = []
    for glyph in parts:
        xs = [_turned(point, cosine, sine)[0] for ring in _rings(glyph['path']) for point in ring]
        if not xs:
            return None
        spans.append((min(xs), max(xs), glyph['path']))
    digits = []
    for low, high, path in sorted(spans, key=lambda span: span[0]):
        if digits:
            shared = min(high, digits[-1][1])-max(low, digits[-1][0])
            if shared > PART_OVERLAP*min(high-low, digits[-1][1]-digits[-1][0]):
                digits[-1] = [min(low, digits[-1][0]), max(high, digits[-1][1]), digits[-1][2]+[path]]
                continue
        digits.append([low, high, [path]])
    dot_points = [_turned(point, cosine, sine)[0] for ring in _rings(dots[0]['path']) for point in ring]
    if not dot_points or not 3 <= len(digits) <= 4:
        return None
    dot = sum(dot_points)/len(dot_points)
    after = sum(digit[0] > dot for digit in digits)
    return {'digits': [digit[2] for digit in digits], 'rotation': rotation, 'after_dot': after,
            'baseline': [float(baseline[0]), float(baseline[1])],
            'center_pt': [float(v) for v in centers.mean(axis=0)]}


def _read_digits(pictures, names, templates):
    scores = templates@np.array(pictures).T
    text, confidence, margin = [], 1.0, 1.0
    for column in scores.T:
        best = {}
        for name, score in zip(names, column):
            best[name] = max(best.get(name, -1.0), float(score))
        ranked = sorted(best.items(), key=lambda pair: -pair[1])
        text.append(ranked[0][0])
        confidence = min(confidence, ranked[0][1])
        margin = min(margin, ranked[0][1]-ranked[1][1])
    return text, confidence, margin


def read_label(layout, names, templates):
    """Read a label both ways up and keep the reading the digits support best."""
    count = len(layout['digits'])
    readings = []
    for flipped in (False, True):
        decimals = count-layout['after_dot'] if flipped else layout['after_dot']
        if decimals != DECIMALS:
            continue
        rotation = layout['rotation']+(180 if flipped else 0)
        pictures = [digit_image(paths, rotation) for paths in layout['digits']]
        if any(picture is None for picture in pictures):
            continue
        text, confidence, margin = _read_digits(pictures, names, templates)
        readings.append({'text': ''.join(text[::-1] if flipped else text), 'confidence': confidence, 'margin': margin,
                         'score': confidence+(0 if flipped else UPRIGHT_PREFERENCE)})
    return max(readings, key=lambda reading: reading['score']) if readings else None


def read_dimension_labels(drawings, root=ROOT):
    """Every confidently read dimension on the sheet, in sheet coordinates."""
    names, templates = load_templates(drawings, root)
    labels = []
    for group in glyph_groups(drawings):
        layout = label_layout(group)
        reading = read_label(layout, names, templates) if layout else None
        if reading and reading['confidence'] >= MIN_CONFIDENCE and reading['margin'] >= MIN_MARGIN:
            labels.append({'value': int(reading['text'])/10**DECIMALS, 'center_pt': layout['center_pt'],
                           'baseline': layout['baseline'], 'confidence': round(reading['confidence'], 4)})
    return sorted(labels, key=lambda label: (label['center_pt'][0], label['center_pt'][1], label['value']))


def _turn_deg(a, b, c):
    u = (b[0]-a[0], b[1]-a[1])
    v = (c[0]-b[0], c[1]-b[1])
    return math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1]))


def boundary_segments(polygon, metres_per_unit):
    """Split a lot boundary into straight edges and curves."""
    points = list(polygon.simplify(SIMPLIFY_M/metres_per_unit).exterior.coords)[:-1]
    count = len(points)
    lengths = [math.dist(points[i], points[(i+1) % count])*metres_per_unit for i in range(count)]
    turns = [_turn_deg(points[i-1], points[i], points[(i+1) % count]) for i in range(count)]
    smooth = [ARC_TURN_DEG[0] <= abs(turn) <= ARC_TURN_DEG[1] for turn in turns]
    in_curve = [False]*count
    curves = []
    start = next((i for i in range(count) if not (smooth[i] and lengths[i] <= MAX_ARC_CHORD_M
                                                  and lengths[i-1] <= MAX_ARC_CHORD_M)), 0)
    i = 0
    while i < count:
        at = (start+i) % count
        chain = []
        while (i+len(chain) < count and lengths[(at+len(chain)) % count] <= MAX_ARC_CHORD_M
               and (not chain or (smooth[(at+len(chain)) % count]
                                  and turns[(at+len(chain)) % count]*turns[(at+1) % count] > 0))):
            chain.append((at+len(chain)) % count)
        total = sum(abs(turns[k]) for k in chain[1:])
        if len(chain) >= 2 and total >= MIN_CURVE_TURN_DEG:
            for k in chain:
                in_curve[k] = True
            path = [points[k] for k in chain]+[points[(chain[-1]+1) % count]]
            curves.append({'kind': 'curve', 'length_m': sum(lengths[k] for k in chain), 'line': LineString(path)})
            i += len(chain)
        else:
            i += 1
    segments = list(curves)
    for i in range(count):
        if in_curve[i] or lengths[i] < MIN_STRAIGHT_M:
            continue
        previous, following = (i-1) % count, (i+1) % count

        def sharp(vertex, neighbour):
            return abs(turns[vertex]) >= CORNER_DEG or (not in_curve[neighbour] and lengths[neighbour] >= MIN_STRAIGHT_M
                                                        and abs(turns[vertex]) >= EDGE_JOIN_DEG)
        kind = 'corner' if sharp(i, previous) and sharp(following, following) else 'tangent'
        segments.append({'kind': kind, 'length_m': lengths[i], 'line': LineString([points[i], points[following]])})
    return segments


def _candidates(segment, labels):
    found = []
    line = segment['line']
    if segment['kind'] == 'curve':
        return [i for i, label in enumerate(labels) if line.distance(Point(label['center_pt'])) <= CURVE_LABEL_REACH_PT]
    (ax, ay), (bx, by) = line.coords[0], line.coords[-1]
    length = line.length
    ux, uy = (bx-ax)/length, (by-ay)/length
    for i, label in enumerate(labels):
        dx, dy = label['center_pt'][0]-ax, label['center_pt'][1]-ay
        along, across = dx*ux+dy*uy, abs(dx*uy-dy*ux)
        parallel = abs(label['baseline'][0]*ux+label['baseline'][1]*uy) >= PARALLEL
        if parallel and across <= LABEL_REACH_PT and -LABEL_OVERHANG_PT <= along <= length+LABEL_OVERHANG_PT:
            found.append(i)
    return found


def _closest_reading(measured, chosen, labels):
    """The single label, or sum of labels printed along the edge, closest to the measured length."""
    options = [combo for size in range(1, min(MAX_PIECES, len(chosen))+1) for combo in combinations(chosen, size)]
    return min(options, key=lambda combo: (abs(sum(labels[i]['value'] for i in combo)-measured), len(combo)))


def compare_lots(polygons, labels, metres_per_unit):
    """Compare every lot edge with the printed labels beside it."""
    edges = []
    confirmed = set()
    for lot in sorted(polygons):
        for segment in boundary_segments(polygons[lot], metres_per_unit):
            measured = segment['length_m']
            chosen = _candidates(segment, labels)
            row = {'lot': lot, 'kind': segment['kind'], 'measured_m': round(measured, 3), 'printed_m': None,
                   'difference_m': None, 'status': 'no_label', 'labels': chosen}
            if chosen:
                combo = _closest_reading(measured, chosen, labels)
                printed = sum(labels[i]['value'] for i in combo)
                row.update(printed_m=round(printed, 2), difference_m=round(measured-printed, 3))
                row['status'] = 'agrees' if abs(measured-printed) <= TOLERANCE_M[segment['kind']] else 'differs'
                if row['status'] == 'agrees':
                    confirmed.update(combo)
            edges.append(row)
    for row in edges:
        if row['status'] == 'differs' and set(row['labels']) <= confirmed:
            row['status'] = 'label_elsewhere'
    for row in edges:
        del row['labels']
    return {'edges': edges}


def summarize(comparison):
    """Counts by edge type, with the edges that still disagree listed for review."""
    summary = {}
    for kind, tolerance in TOLERANCE_M.items():
        rows = [row for row in comparison['edges'] if row['kind'] == kind]
        statuses = defaultdict(int)
        for row in rows:
            statuses[row['status']] += 1
        summary[kind] = {'tolerance_m': tolerance, 'edges': len(rows), 'agrees': statuses['agrees'],
                         'differs': statuses['differs'], 'label_elsewhere': statuses['label_elsewhere'],
                         'no_label': statuses['no_label']}
    return {'by_edge_type': summary,
            'differences': [{key: row[key] for key in ('lot', 'kind', 'printed_m', 'measured_m', 'difference_m')}
                            for row in comparison['edges'] if row['status'] == 'differs'],
            'beside_a_neighbours_label': [{key: row[key] for key in ('lot', 'kind', 'printed_m', 'measured_m')}
                                          for row in comparison['edges'] if row['status'] == 'label_elsewhere']}
