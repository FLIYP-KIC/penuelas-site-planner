"""Shared reading code for the utility plan sheets, which have no text layer.

Labels are drawn as pen strokes or, for bold lettering, as filled outlines. A label's pieces are grouped
into text lines, stood upright and matched against character templates averaged from the drawings
themselves. A network is found as straight structure-to-structure lines that the heavy linework covers,
and a printed run label is paired with a run only when that run is clearly the nearest parallel one.

Used by read_sewer_sheet.py (sheet 17) and read_storm_sheet.py (sheet 12).
"""
import hashlib
import json
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register_sheet_lots as register
from data_tolerance import differences
from extract_sheet_lots import PLAN_PDF
from register_utility_sheets import RECORD as REGISTRATION

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = 'src/data/registered_candidates.json'
GRADES = 'scripts/data/sheet4-grades.json'
SHEET3_PAGE = 3

PLAN_X_PT = (380, 2380)  # the general notes column lies left of this, the title block right
PICTURE_PX = (24, 32)
UPRIGHT_PREFERENCE = 0.02
CURVE_STEPS = 4  # straight pieces per Bézier curve in a filled outline
PROFILE_SAMPLE_PT, PROFILE_BIN_PT, PROFILE_SEARCH_DEG = 0.25, 0.3, 8

RUN_COVER = 0.85  # share of a structure-to-structure line the heavy linework must cover
RUN_PT = (15, 450)
STRUCTURE_END_PT = 5
LABEL_REACH_PT, LABEL_ANGLE_DEG = 16, 12


@dataclass(frozen=True)
class TextStyle:
    """One lettering style on a sheet, in page points."""
    filled: bool = False  # bold lettering drawn as filled outlines rather than pen strokes
    refine_direction: bool = False  # settle each finished line's reading direction on its sharpest outline profile
    glyph_pt: tuple = (0.2, 6.0)
    group_gap_pt: float = 5.2  # characters of one label sit 4.3-4.8 pt apart; stacked lines 5.5-7 pt
    row_gap_pt: float = 2.6  # between piece centres for pen lettering; between piece extents for bold lettering
    neighbour_pt: tuple = (2.5, 6.5)  # the next character on a line; closer pairs are strokes of one character
    join_gap_pt: float = 12.0  # words of one line, such as 'MH. NO.' and its number
    join_offset_pt: float = 2.0
    steady_chars: int = 2  # a fragment needs this many full-size characters before its own direction can block a join
    tall_pt: float = 1.5
    text_height_pt: float = 4.8
    stroke_pt: float = 0.45


STROKED = TextStyle()  # the light pen lettering of the sewer and storm sheets


# --- sheets ---------------------------------------------------------------------------------

def load_drawings(root, pages):
    """Each page's vector drawings, unrotated, keyed by page number."""
    with pymupdf.open(root/PLAN_PDF) as document:
        found = {}
        for page in pages:
            document[page-1].remove_rotation()
            found[page] = document[page-1].get_drawings()
    return found


def source_fields(root):
    pdf = root/PLAN_PDF
    return {'source_pdf': PLAN_PDF, 'source_sha256': hashlib.sha256(pdf.read_bytes()).hexdigest()}


def sheet_to_ground(root, page):
    """A function taking a page point on a registered sheet to EPSG:32161, and the sheet's shift to sheet 3."""
    a, b, c, d = json.loads((root/REGISTRATION).read_text(encoding='utf-8'))['sheets'][str(page)]['coefficients']
    coefficients = json.loads((root/CANDIDATES).read_text(encoding='utf-8'))['registration']['coefficients']
    return (lambda p: register.project_point((a*p[0]-b*p[1]+c, b*p[0]+a*p[1]+d), coefficients)), (c, d)


def geographic(easting, northing):
    lon, lat = register.TO_GEOGRAPHIC.transform(easting, northing)
    return round(lat, 8), round(lon, 8)


def grade_labels(root):
    return json.loads((root/GRADES).read_text(encoding='utf-8'))['labels']


def save_or_check(record, root, target, tolerance, check):
    """Write the record, or with check, fail if the saved one differs from it."""
    path = root/target
    if check:
        changed = differences(json.loads(path.read_text(encoding='utf-8')), record, tolerance)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit(f'{target} is out of date. Review the change and regenerate.')
    else:
        path.write_text(json.dumps(record, indent=1, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')
    print(json.dumps(record['summary'], indent=1))


# --- characters -----------------------------------------------------------------------------

def page_key(rect, dx=0.0, dy=0.0):
    return (round((rect.x0+dx)*2), round((rect.y0+dy)*2), round((rect.x1+dx)*2), round((rect.y1+dy)*2))


def _bezier(p0, p1, p2, p3, steps=CURVE_STEPS):
    points = []
    for k in range(steps+1):
        t = k/steps
        u = 1-t
        points.append((u**3*p0.x+3*u*u*t*p1.x+3*u*t*t*p2.x+t**3*p3.x, u**3*p0.y+3*u*u*t*p1.y+3*u*t*t*p2.y+t**3*p3.y))
    return list(zip(points[:-1], points[1:]))


def outline_segments(items):
    """A filled outline as straight segments, with curves split into short pieces."""
    segments = []
    for item in items:
        if item[0] == 'l':
            segments.append(((item[1].x, item[1].y), (item[2].x, item[2].y)))
        elif item[0] == 'c':
            segments += _bezier(*item[1:5])
        elif item[0] == 're':
            r = item[1]
            corners = [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
            segments += list(zip(corners, corners[1:]+corners[:1]))
        elif item[0] == 'qu':
            q = item[1]
            corners = [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y), (q.lr.x, q.lr.y), (q.ll.x, q.ll.y)]
            segments += list(zip(corners, corners[1:]+corners[:1]))
    return segments


def glyphs(base, sheet, shift, style=STROKED, plan_x=PLAN_X_PT):
    """Small shapes of one lettering style drawn only on this sheet, inside the plan area.

    Pen lettering is stroked straight lines; bold lettering is filled outlines. Shapes that sheet 3 also
    draws at the same place (lot numbers, street names) are part of the base plan and left out."""
    on_base = {page_key(path['rect']) for path in base}
    found = []
    for path in sheet:
        rect = path['rect']
        size = max(rect.width, rect.height)
        if not style.glyph_pt[0] <= size <= style.glyph_pt[1] or not plan_x[0] <= rect.x0 <= plan_x[1]:
            continue
        if page_key(rect, *shift) in on_base:
            continue
        if style.filled:
            if path['type'] != 'f':
                continue
            segments = outline_segments(path['items'])
        else:
            if path['type'] != 's' or not all(item[0] == 'l' for item in path['items']):
                continue
            segments = [((item[1].x, item[1].y), (item[2].x, item[2].y)) for item in path['items']]
        if not segments:
            continue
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


def proximity_groups(found, style=STROKED):
    centers = np.array([g['center'] for g in found])
    pairs = [(i, int(j)+i+1) for i in range(len(found)-1)
             for j in np.nonzero(np.hypot(*(centers[i+1:]-centers[i]).T) < style.group_gap_pt)[0]]
    return [[found[i] for i in group] for group in _union_groups(centers, pairs)]


def text_direction(centers, style=STROKED):
    """Writing direction from each character to its nearest neighbour on the line.

    Votes more than 20 degrees from the consensus are dropped, so a few neighbours on the next line do not tilt it."""
    angles = []
    for i in range(len(centers)):
        distance = np.hypot(*(centers-centers[i]).T)
        distance[(distance < style.neighbour_pt[0]) | (np.arange(len(centers)) == i)] = np.inf
        j = int(distance.argmin())
        if distance[j] <= style.neighbour_pt[1]:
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


def split_rows(group, style=STROKED):
    """Split a group into the text lines stacked across its writing direction."""
    tall = [g for g in group if g['size'] > style.tall_pt] or group
    if len(tall) < 3:
        return [group]
    direction = text_direction(np.array([g['center'] for g in tall]), style)
    if style.filled:
        direction = profile_direction(group, direction)
        return _split_rows_by_extent(group, np.array([-direction[1], direction[0]]), style)
    normal = np.array([-direction[1], direction[0]])
    across = np.array([g['center']@normal for g in group])
    order = np.argsort(across)
    rows, current = [], [group[order[0]]]
    for a, b in zip(order[:-1], order[1:]):
        if across[b]-across[a] > style.row_gap_pt:
            rows.append(current)
            current = []
        current.append(group[b])
    rows.append(current)
    return rows


def outline_samples(pieces, spacing_pt=PROFILE_SAMPLE_PT):
    """Points every fraction of a point along the pieces' outlines, so long edges weigh as much as curves."""
    samples = []
    for g in pieces:
        for a, b in g['segments']:
            steps = max(1, int(math.ceil(math.hypot(b[0]-a[0], b[1]-a[1])/spacing_pt)))
            t = np.linspace(0, 1, steps+1)[:, None]
            samples.append(np.array(a)*(1-t)+np.array(b)*t)
    return np.vstack(samples)


def profile_direction(pieces, rough):
    """Writing direction of bold lettering, refined from a rough one to where its outlines stack into the sharpest bands.

    Along the right direction, the tops and bottoms of a line's characters fall at the same height, so the
    histogram of the outline across the line is most peaked. The search stays within PROFILE_SEARCH_DEG of the
    rough direction: on a short word such as 'NO.11' the upright strokes would otherwise win."""
    points = outline_samples(pieces)
    start = math.degrees(math.atan2(rough[1], rough[0]))

    def sharpness(degrees):
        angle = math.radians(degrees)
        across = points@np.array([-math.sin(angle), math.cos(angle)])
        counts = np.bincount(((across-across.min())/PROFILE_BIN_PT).astype(int))
        return float((counts.astype(float)**2).sum())

    coarse = max(start+np.arange(-PROFILE_SEARCH_DEG, PROFILE_SEARCH_DEG+0.01, 0.5), key=sharpness)
    best = max(coarse+np.arange(-0.5, 0.51, 0.1), key=sharpness)
    return np.array([math.cos(math.radians(best)), math.sin(math.radians(best))])


def _split_rows_by_extent(group, normal, style):
    """Bold lettering: a new line starts only where a clear gap opens between the pieces' full extents.

    Piece centres are no guide here: the bottom bar of an 'E' or a full stop sits far below the middle of its line."""
    spans = sorted(((float((g['points']@normal).min()), float((g['points']@normal).max()), g) for g in group),
                   key=lambda span: span[0])
    rows, current, reach = [], [], -np.inf
    for low, high, piece in spans:
        if current and low > reach+style.row_gap_pt:
            rows.append(current)
            current, reach = [], -np.inf
        current.append(piece)
        reach = max(reach, high)
    rows.append(current)
    return rows


def axes(rotation_deg):
    angle = math.radians(-rotation_deg)
    return np.array([math.cos(angle), math.sin(angle)]), np.array([-math.sin(angle), math.cos(angle)])


def characters(row, style=STROKED):
    """A row's strokes gathered into characters in reading order, with the rotation that stands them upright."""
    tall = [g for g in row if g['size'] > style.tall_pt] or row
    centers = np.array([g['center'] for g in tall])
    direction = np.linalg.svd(centers-centers.mean(0))[2][0] if len(tall) >= 2 else np.array([1.0, 0.0])
    if style.filled and len(tall) >= 2:
        direction = profile_direction(row, direction)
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


def is_tall(strokes, style=STROKED):
    return max(g['size'] for g in strokes) > style.tall_pt


def text_lines(found, style=STROKED):
    """Characters joined into text lines: proximity groups split into rows, then rows on one baseline joined."""
    fragments = []
    for group in proximity_groups(found, style):
        for row in split_rows(group, style):
            rotation, chars = characters(row, style)
            fragments.append({'rotation': rotation, 'chars': chars,
                              'centers': np.array([char_center(c) for c in chars]),
                              'tall': np.array([is_tall(c, style) for c in chars])})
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
            if other['tall'].sum() >= style.steady_chars and abs((other['rotation']-base['rotation']+90) % 180-90) > 4:
                continue
            other_along = other['centers']@along
            offset = np.abs(other['centers'][other['tall']]@across-middle).max()
            gap = max(other_along.min()-base_along.max(), base_along.min()-other_along.max())
            if offset < style.join_offset_pt and gap < style.join_gap_pt:
                pairs.append((i, j))
    lines = []
    for group in _union_groups(fragments, pairs):
        parts = [fragments[i] for i in group]
        rotation = max(parts, key=lambda part: part['tall'].sum())['rotation']
        along, _ = axes(rotation)
        chars = sorted((c for part in parts for c in part['chars']), key=lambda c: char_center(c)@along)
        if style.refine_direction and len(chars) >= 2:
            angle = math.radians(-rotation)
            direction = profile_direction([g for c in chars for g in c], np.array([math.cos(angle), math.sin(angle)]))
            rotation = -math.degrees(math.atan2(direction[1], direction[0]))
        lines.append({'rotation': rotation, 'chars': chars, 'center': np.mean([char_center(c) for c in chars], axis=0)})
    return lines


def picture(strokes, rotation_deg, style=STROKED):
    """An upright image of one character, scaled by the sheet's text height so a '.' stays small."""
    width, height = PICTURE_PX
    angle = math.radians(rotation_deg)
    cosine, sine = math.cos(angle), math.sin(angle)
    turn = lambda p: (p[0]*cosine-p[1]*sine, p[0]*sine+p[1]*cosine)
    segments = [(turn(a), turn(b)) for g in strokes for a, b in g['segments']]
    xs = [p[0] for s in segments for p in s]
    ys = [p[1] for s in segments for p in s]
    cx, cy = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
    zoom = 3*(height-6)/style.text_height_pt
    image = Image.new('L', (width*3, height*3), 0)
    draw = ImageDraw.Draw(image)
    place = lambda p: (3*width/2+zoom*(p[0]-cx), 3*height/2+zoom*(p[1]-cy))
    for a, b in segments:
        draw.line([place(a), place(b)], fill=255, width=max(1, round(zoom*style.stroke_pt)))
    vector = np.asarray(image.resize((width, height)), dtype=float).ravel()
    vector -= vector.mean()
    size = np.linalg.norm(vector)
    return vector/size if size else None


def load_templates(templates, found, style=STROKED):
    """Template pictures averaged from recorded samples: lists of path numbers on one sheet, each with its rotation."""
    by_seqno = {g['seqno']: g for g in found}
    names, pictures = [], []
    for entry in templates:
        samples = [picture([by_seqno[n] for n in sample['paths']], sample['rotation_deg'], style) for sample in entry['samples']]
        mean = np.mean(samples, axis=0)
        mean -= mean.mean()
        names.append(entry['char'])
        pictures.append(mean/np.linalg.norm(mean))
    return names, np.array(pictures)


def read_line(line, names, templates, style=STROKED):
    """Read a line both ways up and keep the reading the characters support best."""
    best = None
    for flipped in (False, True):
        rotation = line['rotation']+(180 if flipped else 0)
        pictures = [picture(c, rotation, style) for c in line['chars']]
        if any(p is None for p in pictures):
            continue
        text, scores, confidence, margin = [], [], 1.0, 1.0
        for column in (templates@np.array(pictures).T).T:
            best_by_name = {}
            for name, score in zip(names, column):
                best_by_name[name] = max(best_by_name.get(name, -1.0), float(score))
            ranked = sorted(best_by_name.items(), key=lambda pair: -pair[1])
            text.append(ranked[0][0])
            scores.append(round(ranked[0][1], 3))
            confidence = min(confidence, ranked[0][1])
            margin = min(margin, ranked[0][1]-ranked[1][1])
        reading = {'text': ''.join(text[::-1] if flipped else text), 'scores': scores[::-1] if flipped else scores,
                   'confidence': confidence, 'margin': margin,
                   'rotation': rotation, 'score': confidence+(0 if flipped else UPRIGHT_PREFERENCE)}
        if best is None or reading['score'] > best['score']:
            best = reading
    return best


def read_lines(found, names, templates, style=STROKED):
    lines = []
    for line in text_lines(found, style):
        reading = read_line(line, names, templates, style)
        if reading:
            lines.append({**line, **reading, 'style': 'filled' if style.filled else 'stroked'})
    return lines


def parse(text, patterns):
    for kind, pattern in patterns.items():
        match = re.match(pattern, text)
        if match:
            return kind, match.groups()
    return None, ()


# --- network --------------------------------------------------------------------------------

def heavy_shapes(drawings, half_width_pt=0.6):
    """Thick lines are drawn as thin filled outlines: each one as (path, polygon).

    A filled shape counts as a line when its area over its perimeter, about half its width, is below half_width_pt."""
    shapes = []
    for path in drawings:
        r = path['rect']
        if path['type'] != 'f' or not 8 <= max(r.width, r.height) <= 900:
            continue
        points = []
        for item in path['items']:
            points += [(p.x, p.y) for p in item[1:] if hasattr(p, 'x')]
        if len(points) >= 4:
            shape = Polygon(points).buffer(0)
            if not shape.is_empty and shape.area/max(shape.length, 1e-9) < half_width_pt:
                shapes.append((path, shape))
    return shapes


def heavy_linework(drawings, half_width_pt=0.6):
    """The union of the thick lines: the drawn pipes, connections and label leaders."""
    return unary_union([shape for _, shape in heavy_shapes(drawings, half_width_pt)]).buffer(0.35)


def runs_between(structures, heavy, run_pt=RUN_PT, end_pt=STRUCTURE_END_PT, cover_share=RUN_COVER):
    """Straight lines between two structures that the heavy linework covers, with no other structure on them."""
    points = np.array(structures)
    runs = []
    for i in range(len(points)):
        for j in range(i+1, len(points)):
            a, b = points[i], points[j]
            length = float(np.hypot(*(b-a)))
            if not run_pt[0] <= length <= run_pt[1]:
                continue
            line = LineString([a, b])
            if any(k not in (i, j) and line.distance(Point(points[k])) < 3 and end_pt < np.hypot(*(points[k]-a)) < length-end_pt
                   for k in range(len(points))):
                continue
            inner = LineString([a+(b-a)*end_pt/length, b-(b-a)*end_pt/length])
            cover = inner.intersection(heavy).length/inner.length
            if cover >= cover_share:
                runs.append({'from': i, 'to': j, 'cover': round(cover, 3)})
    return runs


def pair_run_labels(lines, structures, runs, read, reach_pt=LABEL_REACH_PT, angle_deg=LABEL_ANGLE_DEG, alongside=False):
    """Printed run labels on the run they sit beside, kept only when that run is clearly the nearest parallel one.

    read(text) gives a function that records the label on a run's entry, or None for other text. With alongside,
    only runs the label sits beside count, not runs whose end it lies beyond."""
    points = np.array(structures)
    segments = [LineString([points[r['from']], points[r['to']]]) for r in runs]
    angles = [math.degrees(math.atan2(*(points[r['to']]-points[r['from']])[::-1])) for r in runs]
    paired = defaultdict(dict)
    for line in lines:
        record = read(line['text'])
        if record is None:
            continue
        where = Point(line['center'])
        near = sorted((segments[k].distance(where), k) for k in range(len(runs))
                      if abs((-line['rotation']-angles[k]+90) % 180-90) < angle_deg
                      and (not alongside or 0 < segments[k].project(where, normalized=True) < 1))
        if not near or near[0][0] > reach_pt or (len(near) > 1 and near[1][0] < 2*near[0][0]+3):
            continue
        record(paired[near[0][1]])
    return paired


def label_blocks(lines, parse, neighbours, along_pt=14):
    """Each T= line with the lines printed just above and below it: one manhole or inlet label block.

    neighbours lists (kind, low_pt, high_pt, store): the kind of line looked for, its offset across the T= line
    (positive is below it), and store(block, values), which records it on the block."""
    kinds = {'top'} | {kind for kind, *_ in neighbours}
    items = []
    for line in lines:
        kind, values = parse(line['text'])
        if kind in kinds:
            items.append({'kind': kind, 'values': values, 'line': line})
    blocks = []
    for top in (item for item in items if item['kind'] == 'top'):
        center = top['line']['center']
        along, across = axes(top['line']['rotation'])
        block = {'top': float(top['values'][0]), 'centers': [center], 'lines': [top['line']]}
        for kind, low, high, store in neighbours:
            best = None
            for item in items:
                if item['kind'] != kind:
                    continue
                v = item['line']['center']-center
                a, b = v@along, v@across
                if abs(a) < along_pt and low < b < high and (best is None or abs(a)+abs(b) < best[0]):
                    best = (abs(a)+abs(b), item)
            if best:
                store(block, best[1]['values'])
                block['centers'].append(best[1]['line']['center'])
                block['lines'].append(best[1]['line'])
        blocks.append(block)
    return blocks


def grade_range_gap(grades, ground_point, reach_m, slack_m):
    """How far a printed top elevation lies outside the sheet 4 grades printed within reach, as a function.

    Returns None when no grade is printed nearby."""
    points = np.array([(g['easting'], g['northing']) for g in grades])
    values = np.array([g['value'] for g in grades])
    near = np.hypot(*(points-ground_point).T) < reach_m
    if not near.any():
        return lambda top: None
    low, high = values[near].min(), values[near].max()
    return lambda top: 0.0 if low-slack_m <= top <= high+slack_m else float(min(abs(top-low), abs(top-high)))
