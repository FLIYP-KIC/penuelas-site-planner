"""Read the design elevations printed on the grading sheet (page 4, SI101 Plano de Nivelación).

Printed numbers are vector shapes, so each digit is matched against templates taken from this sheet.
Anything doubtful is set aside with a reason. This module only reports and never changes a lot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pymupdf
import read_sheet_dimensions as reader
from data_tolerance import differences
from extract_sheet_lots import PLAN_PDF
from register_sheet_lots import project_point

ROOT = Path(__file__).resolve().parents[1]
REBUILD_TOLERANCE = 0.02  # positions are rounded to the centimetre
TEMPLATES_FILE = 'scripts/data/sheet4-digit-templates.json'
GRADES_FILE = 'scripts/data/sheet4-grades.json'
SHEET3_PAGE, SHEET4_PAGE = 3, 4
LABEL_GAP_PT = 4.6  # tighter than sheet 3, because elevations are printed in stacked pairs
MIN_DIGITS, MAX_DIGITS = 4, 5  # 96.83 and 100.34
MAX_LABEL_STROKES = 8
DECIMALS = 2
MIN_GRADE_M, MAX_GRADE_M = 80.0, 110.0  # the site's range. Anything else is a misread or a misprint
MIN_CONFIDENCE, MIN_MARGIN = 0.85, 0.03
MIN_LINE_PT = 12  # shorter strokes are ticks and hatching, which do not help line the sheets up
VOTE_REACH_PT, VOTE_BIN_PT = 400.0, 0.5
MATCH_RADIUS_PT = 0.4
WALL_DETAIL_PT = (1930.0, 800.0, 2250.0, 1400.0)  # the retaining wall detail prints bar sizes, not elevations


def load_templates(drawings: list[dict], root: Path = ROOT) -> tuple[list[str], np.ndarray]:
    config = json.loads((root/TEMPLATES_FILE).read_text())
    paths = {path['seqno']: path for path in drawings}
    names, pictures = [], []
    for entry in config['templates']:
        samples = [reader.digit_image([paths[number] for number in sample['paths']], sample['rotation_deg'])
                   for sample in entry['samples']]
        mean = np.mean(samples, axis=0)
        mean -= mean.mean()
        names.append(entry['digit'])
        pictures.append(mean/np.linalg.norm(mean))
    return names, np.array(pictures)


def label_groups(drawings: list[dict]) -> list[list[dict]]:
    """Small filled shapes gathered into labels. Stacked pairs need a tighter gap than sheet 3."""
    glyphs = []
    for path in drawings:
        rect = path['rect']
        size = max(rect.width, rect.height)
        if path['type'] == 'f' and reader.MIN_GLYPH_PT <= size <= reader.MAX_GLYPH_PT \
                and all(item[0] in 'lc' for item in path['items']):
            glyphs.append({'path': path, 'center': ((rect.x0+rect.x1)/2, (rect.y0+rect.y1)/2), 'size': size})
    centers = np.array([glyph['center'] for glyph in glyphs])
    parent = list(range(len(glyphs)))

    def root_of(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for index in range(len(glyphs)-1):
        gaps = np.hypot(*(centers[index+1:]-centers[index]).T)
        for other in np.nonzero(gaps < LABEL_GAP_PT)[0]:
            parent[root_of(index)] = root_of(int(other)+index+1)
    groups: dict[int, list[dict]] = {}
    for index, glyph in enumerate(glyphs):
        groups.setdefault(root_of(index), []).append(glyph)
    return [group for group in groups.values() if len(group) <= reader.MAX_LABEL_PARTS]


def digit_runs(parts: list[dict], rotation_deg: float) -> list[list[dict]] | None:
    """Strokes grouped into digits, left to right along the label's baseline."""
    angle = math.radians(rotation_deg)
    cosine, sine = math.cos(angle), math.sin(angle)
    spans = []
    for glyph in parts:
        along = [reader._turned(point, cosine, sine)[0] for ring in reader._rings(glyph['path']) for point in ring]
        if not along:
            return None
        spans.append((min(along), max(along), glyph['path']))
    digits: list[list] = []
    for low, high, path in sorted(spans, key=lambda span: span[0]):
        if digits:
            shared = min(high, digits[-1][1])-max(low, digits[-1][0])
            if shared > reader.PART_OVERLAP*min(high-low, digits[-1][1]-digits[-1][0]):
                digits[-1] = [min(low, digits[-1][0]), max(high, digits[-1][1]), digits[-1][2]+[path]]
                continue
        digits.append([low, high, [path]])
    return digits


def label_layout(group: list[dict]) -> dict | None:
    """The digits of a label and the direction it runs, or None if the group is not an elevation."""
    largest = max(glyph['size'] for glyph in group)
    dots = [glyph for glyph in group if glyph['size'] < reader.DOT_SHARE*largest]
    parts = [glyph for glyph in group if glyph['size'] >= reader.DOT_SHARE*largest]
    if len(dots) != 1 or not MIN_DIGITS <= len(parts) <= MAX_LABEL_STROKES:
        return None
    centers = np.array([glyph['center'] for glyph in parts])
    offsets = centers-centers.mean(axis=0)
    baseline = np.linalg.svd(offsets)[2][0]
    if np.abs(offsets@np.array([-baseline[1], baseline[0]])).max() > reader.BASELINE_TOLERANCE_PT:
        return None
    if baseline[0] < -0.05 or (abs(baseline[0]) <= 0.05 and baseline[1] > 0):
        baseline = -baseline
    rotation = -math.degrees(math.atan2(baseline[1], baseline[0]))
    digits = digit_runs(parts, rotation)
    if digits is None or not MIN_DIGITS <= len(digits) <= MAX_DIGITS:
        return None
    angle = math.radians(rotation)
    dot_along = [reader._turned(point, math.cos(angle), math.sin(angle))[0]
                 for ring in reader._rings(dots[0]['path']) for point in ring]
    if not dot_along:
        return None
    dot = sum(dot_along)/len(dot_along)
    return {'digits': [digit[2] for digit in digits], 'rotation': rotation, 'dot': dots[0]['path'],
            'after_dot': sum(digit[0] > dot for digit in digits), 'center_pt': [float(v) for v in centers.mean(axis=0)]}


def _upright_heights(paths: list[dict], rotation_deg: float) -> list[float]:
    angle = math.radians(rotation_deg)
    cosine, sine = math.cos(angle), math.sin(angle)
    return [reader._turned(point, cosine, sine)[1] for path in paths for ring in reader._rings(path) for point in ring]


def oriented_layout(group: list[dict]) -> dict | None:
    """A label's digits in reading order. The decimal point sits at the foot of the digits."""
    layout = label_layout(group)
    if layout is None:
        return None
    dot = layout['dot']
    digit_heights = _upright_heights([path for paths in layout['digits'] for path in paths], layout['rotation'])
    dot_heights = _upright_heights([dot], layout['rotation'])
    is_flipped = sum(dot_heights)/len(dot_heights) < (min(digit_heights)+max(digit_heights))/2
    count = len(layout['digits'])
    after_dot = count-layout['after_dot'] if is_flipped else layout['after_dot']
    if after_dot != DECIMALS:
        return None
    return {'digits': layout['digits'][::-1] if is_flipped else layout['digits'],
            'rotation': layout['rotation']+(180 if is_flipped else 0), 'center_pt': layout['center_pt']}


def read_label(layout: dict, names: list[str], templates: np.ndarray) -> dict:
    pictures = np.array([reader.digit_image(paths, layout['rotation']) for paths in layout['digits']])
    scores = np.sort(templates@pictures.T, axis=0)
    best = (templates@pictures.T).argmax(axis=0)
    text = ''.join(names[index] for index in best)
    return {'text': f'{text[:-DECIMALS]}.{text[-DECIMALS:]}', 'value': int(text)/10**DECIMALS,
            'confidence': float(scores[-1].min()), 'margin': float((scores[-1]-scores[-2]).min())}


def doubt(reading: dict) -> str | None:
    """Why a reading cannot be trusted, if it cannot."""
    if not MIN_GRADE_M <= reading['value'] <= MAX_GRADE_M:
        return 'Outside the elevations found on this site.'
    if reading['confidence'] < MIN_CONFIDENCE or reading['margin'] < MIN_MARGIN:
        return 'The digit shapes are not a clear match.'
    return None


def sheet_order(label: dict) -> tuple[float, float]:
    return round(label['center_pt'][0], 3), round(label['center_pt'][1], 3)


def in_wall_detail(point: list[float]) -> bool:
    west, north, east, south = WALL_DETAIL_PT
    return west <= point[0] <= east and north <= point[1] <= south


def read_grades(drawings: list[dict], root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """Accepted labels and set-aside labels, in sheet coordinates."""
    names, templates = load_templates(drawings, root)
    labels, unread = [], []
    for group in label_groups(drawings):
        layout = oriented_layout(group)
        if layout is None or in_wall_detail(layout['center_pt']):
            continue
        reading = {**read_label(layout, names, templates), 'center_pt': layout['center_pt']}
        reason = doubt(reading)
        if reason:
            unread.append({**reading, 'reason': reason})
        else:
            labels.append(reading)
    return sorted(labels, key=sheet_order), sorted(unread, key=sheet_order)


def line_ends(drawings: list[dict]) -> np.ndarray:
    points = [(point.x, point.y) for path in drawings if path['type'] == 's' for item in path['items']
              if item[0] == 'l' and abs(item[1]-item[2]) > MIN_LINE_PT for point in item[1:3]]
    return np.unique(np.round(np.array(points), 2), axis=0)


def sheet3_offset(sheet3: list[dict], sheet4: list[dict]) -> dict:
    """How far sheet 4 sits from sheet 3. Both show the same base plan, shifted on the page."""
    target, source = line_ends(sheet3), line_ends(sheet4)
    shifts = (target[:, None, :]-source[None, :, :]).reshape(-1, 2)
    shifts = shifts[(np.abs(shifts) < VOTE_REACH_PT).all(axis=1)]
    edges = np.arange(-VOTE_REACH_PT, VOTE_REACH_PT+VOTE_BIN_PT, VOTE_BIN_PT)
    votes, _, _ = np.histogram2d(shifts[:, 0], shifts[:, 1], bins=[edges, edges])
    column, row = np.unravel_index(votes.argmax(), votes.shape)
    offset = np.array([edges[column]+VOTE_BIN_PT/2, edges[row]+VOTE_BIN_PT/2])
    near = np.abs(shifts-offset).max(axis=1) < VOTE_BIN_PT*2
    for _ in range(4):
        near = np.hypot(*(shifts-offset).T) < MATCH_RADIUS_PT if near.any() else near
        offset = shifts[near].mean(axis=0)
    rms = float(np.sqrt(((shifts[near]-offset)**2).sum(axis=1).mean()))
    return {'x': round(float(offset[0]), 3), 'y': round(float(offset[1]), 3), 'rms_pt': round(rms, 3),
            'matched_points': int(near.sum())}


def survey_label(label: dict, offset: dict, coefficients: list[float]) -> dict:
    point = (label['center_pt'][0]+offset['x'], label['center_pt'][1]+offset['y'])
    easting, northing = project_point(point, coefficients)
    return {'value': label['value'], 'easting': round(easting, 2), 'northing': round(northing, 2)}


def build(root: Path = ROOT) -> dict:
    with pymupdf.open(root/PLAN_PDF) as document:
        for page_number in (SHEET3_PAGE, SHEET4_PAGE):
            document[page_number-1].remove_rotation()  # the sheet positions used for registration are upright
        sheet3 = document[SHEET3_PAGE-1].get_drawings()
        sheet4 = document[SHEET4_PAGE-1].get_drawings()
    labels, unread = read_grades(sheet4, root)
    offset = sheet3_offset(sheet3, sheet4)
    registered = json.loads((root/'src/data/registered_candidates.json').read_text())['registration']
    coefficients = registered['coefficients']
    return {'source_pdf': PLAN_PDF, 'source_sha256': hashlib.sha256((root/PLAN_PDF).read_bytes()).hexdigest(),
            'page': SHEET4_PAGE, 'crs': 'EPSG:32161', 'sheet3_offset_pt': offset,
            'summary': {'read': len(labels), 'set_aside': len(unread)},
            'labels': [survey_label(label, offset, coefficients) for label in labels],
            'set_aside': [{'printed_as_read': label['text'], 'reason': label['reason'],
                           **{key: value for key, value in survey_label(label, offset, coefficients).items()
                              if key != 'value'}} for label in unread]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Fail if the saved readings are out of date.')
    args = parser.parse_args()
    result = build()
    target = ROOT/GRADES_FILE
    if args.check:
        changed = differences(json.loads(target.read_text()), result, REBUILD_TOLERANCE)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit('Sheet 4 readings changed. Review and regenerate.')
    else:
        target.write_text(json.dumps(result, ensure_ascii=False, separators=(',', ':'))+'\n')
    print(json.dumps({**result['summary'], 'sheet3_offset_pt': result['sheet3_offset_pt']}))


if __name__ == '__main__':
    main()
