"""Read circled lot numbers from sheet 3 and associate them with recovered candidate faces.

Analysis only: every coordinate remains in unrotated PDF points (y down), never longitude/latitude.
The inherited viewer geometry, home positions and earthwork are not modified.
"""
import argparse
import base64
import csv
import hashlib
import html
import json
from collections import Counter
from pathlib import Path

from shapely import set_precision
from shapely.affinity import scale, translate
from shapely.geometry import MultiLineString, Point, mapping

import extract_sheet_lots as sheet

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_FILE = 'scripts/data/sheet3-digit-templates.json'
MAX_GLYPH_DISTANCE = 0.07  # outline distance as a fraction of glyph height
MIN_GLYPH_MARGIN = 0.06  # separation from the second-best digit, in the same units
COORDINATE_SPACE = {'name': 'sheet3_pdf_points', 'units': 'pt', 'origin': 'top-left',
                    'y_direction': 'down', 'georeferenced': False,
                    'warning': 'Local sheet coordinates, not RFC 7946 geographic GeoJSON.'}


def glyph_outline(path):
    """Normalize the digit's vector outline by its height, keeping its aspect ratio and holes."""
    runs = []
    for item in path['items']:
        if item[0] == 'l':
            runs.append([tuple(item[1]), tuple(item[2])])
        elif item[0] == 'c':
            runs.append(sheet.flatten_curve(*[tuple(p) for p in item[1:5]], steps=8))
        else:
            raise ValueError(f'Unsupported glyph primitive: {item[0]}')
    shape = MultiLineString(sheet.split_subpaths(runs))
    x0, y0, x1, y1 = shape.bounds
    if shape.is_empty or not shape.is_valid or y1 <= y0:
        raise ValueError('Empty or degenerate digit outline')
    centered = translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return scale(centered, xfact=1 / (y1 - y0), yfact=1 / (y1 - y0), origin=(0, 0))


def classify_glyph(shape, templates):
    """Return a digit only if both its outline fit and its separation from alternatives pass."""
    ranked = sorted((shape.hausdorff_distance(template), digit) for digit, template in templates.items())
    distance, digit = ranked[0]
    margin = ranked[1][0] - distance
    accepted = distance <= MAX_GLYPH_DISTANCE and margin >= MIN_GLYPH_MARGIN
    return {'digit': digit if accepted else None, 'best_candidate': digit,
            'distance': round(distance, 6), 'margin': round(margin, 6), 'accepted': accepted}


def label_circles(drawings):
    """The sheet's 16.8 pt lot-label circles: closed stroked paths with four cubic arcs."""
    circles = []
    for path in drawings:
        x0, y0, x1, y1 = path['rect']
        width, height = x1 - x0, y1 - y0
        items = path['items']
        if (path['type'] == 's' and 15.8 < width < 17.5 and 15.8 < height < 17.5
                and abs(width - height) < 0.3 and len(items) == 4
                and all(item[0] == 'c' for item in items)
                and all(Point(items[i][-1]).distance(Point(items[(i + 1) % 4][1])) < .001
                        for i in range(4))):
            circles.append(path)
    return circles


def decode_labels(drawings, template_config):
    """Read only filled glyph paths wholly inside the circle, left to right; never infer from area."""
    paths = {p['seqno']: p for p in drawings}
    templates = {}
    for digit, sample in template_config['templates'].items():
        path = paths[sample['seqno']]
        if any(abs(a - b) > .01 for a, b in zip(path['rect'], sample['bounds_pt'])):
            raise ValueError('Digit template moved: review the PDF/library version before decoding')
        templates[digit] = glyph_outline(path)
    labels = []
    for circle in label_circles(drawings):
        x0, y0, x1, y1 = circle['rect']
        glyphs = [p for p in drawings if p['type'] == 'f'
                  and x0 + .3 < p['rect'][0] and y0 + .3 < p['rect'][1]
                  and x1 - .3 > p['rect'][2] and y1 - .3 > p['rect'][3]]
        glyphs.sort(key=lambda p: p['rect'][0])
        digits = []
        for glyph in glyphs:
            try:
                result = classify_glyph(glyph_outline(glyph), templates)
            except ValueError:
                result = {'digit': None, 'accepted': False, 'distance': None, 'margin': None}
            digits.append({'path_seqno': glyph['seqno'], **result})
        readable = 1 <= len(digits) <= 3 and all(d['accepted'] for d in digits)
        text = ''.join(d['digit'] for d in digits) if readable else None
        number = int(text) if text and not text.startswith('0') else None
        labels.append({'lot': number, 'circle_seqno': circle['seqno'],
                       'bounds_pt': list(circle['rect']), 'center_pt': [(x0 + x1) / 2, (y0 + y1) / 2],
                       'digits': digits})
    return labels


def candidate_id(shape):
    """Stable geometry signature; sub-micron rounding affects only the ID, never the shape.

    GEOS can vary in the last floating-point bits across platforms, especially on curves.
    A 1e-6 PDF-point hash grid is ~0.35 micrometres at 1:1000, below drawing precision.
    """
    signature = set_precision(shape, grid_size=1e-6, mode='pointwise').normalize()
    return 's3-' + hashlib.sha256(signature.wkb).hexdigest()[:12]


def associate_labels(shapes, labels, table):
    """Require one readable, unique label in one face. Ambiguities remain unresolved."""
    ids = [candidate_id(shape) for shape in shapes]
    label_faces = [[i for i, shape in enumerate(shapes) if shape.covers(Point(label['center_pt']))]
                   for label in labels]
    face_labels = [[j for j, matches in enumerate(label_faces) if i in matches] for i in range(len(shapes))]
    counts = Counter(label['lot'] for label in labels if label['lot'] is not None)
    rows = []
    for label, matches in zip(labels, label_faces):
        lot = label['lot']
        plan = table.get(lot)
        row = {**label, 'deal_lot': lot in table, 'candidate_ids': [ids[i] for i in matches],
               'candidate_id': None, 'sheet_area_m2': None,
               'plan_area_m2': plan, 'area_difference_pct': None}
        if lot is None:
            status = 'unreadable_label'
        elif not 1 <= lot <= 215:
            status = 'outside_expected_range'
        elif counts[lot] > 1:
            status = 'duplicate_label'
        elif not matches:
            status = 'no_closed_shape'
        elif len(matches) > 1:
            status = 'ambiguous_shape'
        elif len(face_labels[matches[0]]) > 1:
            status = 'multiple_labels_in_shape'
        else:
            index = matches[0]
            area = sheet.area_m2(shapes[index])
            difference = 100 * (area / plan - 1) if plan else None
            row.update(candidate_id=ids[index], sheet_area_m2=round(area, 2),
                       area_difference_pct=round(difference, 2) if difference is not None else None)
            status = ('area_agrees' if abs(difference) <= 100 * sheet.TABLE_TOLERANCE else 'area_review') if plan else 'outside_deal'
        row['status'] = status
        rows.append(row)
    faces = [{'candidate_id': ids[i], 'sheet_area_m2': round(sheet.area_m2(shape), 2),
              'label_lots': [labels[j]['lot'] for j in face_labels[i]],
              'label_circle_seqnos': [labels[j]['circle_seqno'] for j in face_labels[i]],
              'geometry': mapping(shape)} for i, shape in enumerate(shapes)]
    return rows, faces


def identify(root=ROOT):
    import pymupdf
    pdf = root / sheet.PLAN_PDF
    config_bytes = (root / TEMPLATES_FILE).read_bytes()
    config = json.loads(config_bytes)
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != config['source']['sha256'] or config['source']['page'] != sheet.LOTIFICATION_PAGE:
        raise ValueError('Source PDF differs from verified digit templates; review templates before running')
    with pymupdf.open(pdf) as document:
        page = document[sheet.LOTIFICATION_PAGE - 1]
        page.remove_rotation()
        drawings = page.get_drawings()
        bounds = list(page.rect)
    labels = decode_labels(drawings, config)
    shapes = sheet.lot_sized(sheet.candidate_faces(sheet.read_linework(pdf)))
    lots = [lot for name in sheet.LOT_FILES for lot in json.loads((root / name).read_text())]
    table = {lot['lot']: lot['area_table_m2'] for lot in lots}
    rows, faces = associate_labels(shapes, labels, table)
    statuses = Counter(row['status'] for row in rows)
    return {'source': {**config['source'], 'page_bounds_pt': bounds, 'pymupdf_version': pymupdf.__version__},
            'coordinate_space': COORDINATE_SPACE,
            'provenance': {'digit_templates_sha256': hashlib.sha256(config_bytes).hexdigest(),
                           'lot_table_sha256': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in sheet.LOT_FILES},
                           'max_glyph_distance': MAX_GLYPH_DISTANCE, 'min_glyph_margin': MIN_GLYPH_MARGIN,
                           'nominal_scale': f'1:{sheet.SHEET_SCALE}', 'gap_extension_pt': sheet.GAP_CLOSE_PT,
                           'script_sha256': {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                                             for name in ('scripts/identify_sheet_lots.py', 'scripts/extract_sheet_lots.py')}},
            'limitations': 'Candidate sheet geometry only. Area agreement is against inherited table values and does not validate boundaries, dimensions or location. No ground registration or viewer changes.',
            'summary': {'label_circles': len(labels), 'decoded_labels': sum(r['lot'] is not None for r in rows),
                        'unique_lot_numbers': len({r['lot'] for r in rows if r['lot'] is not None}),
                        'missing_lot_numbers': sorted(set(range(1, 216)) - {r['lot'] for r in rows}),
                        'candidate_shapes': len(shapes),
                        'unlabelled_shapes': sum(not f['label_lots'] for f in faces),
                        'multiple_label_shapes': sum(len(f['label_lots']) > 1 for f in faces),
                        'deal_lots_with_one_candidate': sum(r['deal_lot'] and r['candidate_id'] is not None for r in rows),
                        'deal_lots_area_agrees': statuses['area_agrees'], 'deal_lots_area_review': statuses['area_review'],
                        'deal_lots_without_candidate': sum(r['deal_lot'] and r['candidate_id'] is None for r in rows),
                        'label_status_counts': dict(sorted(statuses.items()))},
            'labels': sorted(rows, key=lambda r: (r['lot'] is None, r['lot'] or 0, r['circle_seqno'])),
            'candidate_shapes': faces}


def review_svg(result, image_href='sheet3-source.png'):
    """A source-aligned overlay for visual inspection; opens without a GIS coordinate assumption."""
    x0, y0, width, height = result['source']['page_bounds_pt']
    colors = {'area_agrees': '#16834b', 'area_review': '#ca6f00', 'outside_deal': '#597287'}
    assigned = {r['candidate_id']: r for r in result['labels'] if r['candidate_id'] is not None}
    pieces = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0-64} {width} {height+64}" role="img" aria-labelledby="title desc">',
              '<title id="title">Sheet 3 candidate lots — local sheet coordinates</title>',
              f'<rect x="0" y="-64" width="{width}" height="64" fill="white"/>',
              '<text x="20" y="-36" font-family="sans-serif" font-size="22" font-weight="bold" fill="#172b24">SHEET 3 — CANDIDATE LOT REVIEW · NOT GROUND-REGISTERED</text>',
              '<text x="20" y="-12" font-family="sans-serif" font-size="16" fill="#334840">Green: area within 1% · Orange: area review · Red: unresolved · Gray: outside deal · Small added numbers: decoded labels · Original drawing beneath</text>',
              '<desc id="desc">Green: identified deal lot, area within 1%. Orange: area review. Gray: outside the deal. Red circles: unresolved. Not ground-registered.</desc>',
              f'<image href="{html.escape(image_href, quote=True)}" width="{width}" height="{height}"/>']
    for face in result['candidate_shapes']:
        row = assigned.get(face['candidate_id'])
        color = colors.get(row['status'], '#c62e42') if row else '#c62e42'
        points = ' '.join(f'{x:.3f},{y:.3f}' for x, y in face['geometry']['coordinates'][0])
        label = f"Lot {row['lot']} · {row['status']}" if row else 'Unassigned candidate'
        pieces.append(f'<polygon points="{points}" fill="{color}" fill-opacity=".16" stroke="{color}" stroke-width="1"><title>{label}: {face["sheet_area_m2"]} m²</title></polygon>')
    for row in result['labels']:
        x, y = row['center_pt']
        color = colors.get(row['status'], '#c62e42')
        # The decoded value appears beside the original circled number, preserving the original for comparison.
        pieces.append(f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{color}" stroke-width=".9"/>')
        decoded = str(row['lot']) if row['lot'] is not None else '?'
        pieces.append(f'<rect x="{x+10}" y="{y-17}" width="{len(decoded)*5.5+2}" height="10" rx="1" fill="white" fill-opacity=".95"/>')
        pieces.append(f'<text x="{x+11}" y="{y-9}" font-family="sans-serif" font-size="8" font-weight="bold" fill="{color}">{decoded}<title>{row["status"]}</title></text>')
    pieces.append('</svg>')
    return '\n'.join(pieces)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/sheet3-identified')
    args = parser.parse_args()
    result = identify()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'identified-lots.sheet.json').write_text(json.dumps(result, indent=2) + '\n')
    fields = ['lot', 'deal_lot', 'status', 'candidate_id', 'sheet_area_m2', 'plan_area_m2', 'area_difference_pct', 'circle_seqno']
    with (args.output / 'lot-identification.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in result['labels']:
            writer.writerow({key: row[key] for key in fields})
    import pymupdf
    with pymupdf.open(ROOT / sheet.PLAN_PDF) as document:
        page = document[sheet.LOTIFICATION_PAGE - 1]
        page.remove_rotation()
        page.get_pixmap(matrix=pymupdf.Matrix(1, 1), alpha=False).save(args.output / 'sheet3-source.png')
    image_data = 'data:image/png;base64,' + base64.b64encode((args.output / 'sheet3-source.png').read_bytes()).decode()
    (args.output / 'lot-identification.svg').write_text(review_svg(result, image_data))
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()
