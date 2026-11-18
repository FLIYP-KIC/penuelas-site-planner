"""Recover candidate lot shapes from the vector linework of the lotification sheet.

Reports only. Shapes stay in sheet coordinates (PDF points); nothing here assigns lot numbers,
places lots on the ground or changes the inherited lot files.
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from shapely.geometry import LineString, Polygon, mapping
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
PLAN_PDF = 'inputs/PLANO_-_URBANIZACION_PH-1-2_0_wch2.pdf'
LOTIFICATION_PAGE = 3
LOT_FILES = ('lots-181-207.json', 'lots-1-151.json')

SHEET_SCALE = 1000  # the lotification sheet is drawn at 1:1000
METRES_PER_POINT = 0.0254 / 72 * SHEET_SCALE
CURVE_STEPS = 12
MIN_LINE_PT = 6  # shorter stroked pieces are label circles, arrowheads and ticks
MIN_THICK_LINE_PT = 8  # shorter filled strips are strokes of printed digits and letters
MAX_THICK_WIDTH_PT = 1.3  # wider filled shapes are symbols, not heavy lines
MIN_CENTRELINE_SHARE = 0.9  # a centreline much shorter than its strip means the strip folds back on itself
GAP_CLOSE_PT = 1.0  # side lines stop short of frontage lines by up to half a line width
LOT_AREA_RANGE_M2 = (150, 1600)  # plan-table lots run from about 300 to 1,375 m2
TABLE_TOLERANCE = 0.01

Point = tuple[float, float]


def flatten_curve(start: Point, control1: Point, control2: Point, end: Point, steps: int = CURVE_STEPS) -> list[Point]:
    """Points along a cubic Bezier curve, from its start to its end inclusive."""
    points = []
    for i in range(steps + 1):
        t = i / steps
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
        points.append((a * start[0] + b * control1[0] + c * control2[0] + d * end[0],
                       a * start[1] + b * control1[1] + c * control2[1] + d * end[1]))
    return points


def split_subpaths(runs: list[list[Point]]) -> list[list[Point]]:
    """Join consecutive runs of points into rings, starting a new ring wherever the pen jumps."""
    rings: list[list[Point]] = []
    for run in runs:
        if rings and math.dist(rings[-1][-1], run[0]) < 1e-6:
            rings[-1] = rings[-1] + run[1:]
        else:
            rings.append(list(run))
    return rings


def centreline(ring: list[Point]) -> LineString | None:
    """The line down the middle of a thin filled strip, or None if the shape is not one.

    Heavy lines on the sheet, including lot frontages, are drawn as filled outlines rather than
    strokes. The two ends of a straight or gently bent strip are its two farthest-apart corners,
    however its caps are drawn. A strip that folds back on itself breaks that rule and is ignored.
    """
    if len(ring) < 4:
        return None
    shape = Polygon(ring)
    if not shape.is_valid or shape.area == 0:
        return None
    half_perimeter = shape.length / 2
    if half_perimeter < MIN_THICK_LINE_PT or shape.area / half_perimeter > MAX_THICK_WIDTH_PT:
        return None
    corners = list(shape.exterior.coords)[:-1]
    count = len(corners)
    first, second = max(((i, j) for i in range(count) for j in range(i + 1, count)),
                        key=lambda pair: math.dist(corners[pair[0]], corners[pair[1]]))
    one_side = LineString(corners[first:second + 1])
    other_side = LineString([corners[i % count] for i in range(second, first + count + 1)][::-1])
    samples = max(second - first + 1, count - (second - first) + 1)
    middle = []
    for i in range(samples):
        p = one_side.interpolate(i / (samples - 1), normalized=True)
        q = other_side.interpolate(i / (samples - 1), normalized=True)
        middle.append(((p.x + q.x) / 2, (p.y + q.y) / 2))
    line = LineString(middle)
    if line.length < MIN_THICK_LINE_PT or line.length < MIN_CENTRELINE_SHARE * half_perimeter:
        return None
    return line


def extend(line: LineString, distance: float) -> LineString:
    """A copy of the line lengthened by `distance` at each end, along its end directions."""
    points = list(line.coords)

    def pushed(end: Point, neighbour: Point) -> Point:
        length = math.dist(end, neighbour) or 1.0
        return (end[0] + (end[0] - neighbour[0]) / length * distance,
                end[1] + (end[1] - neighbour[1]) / length * distance)

    return LineString([pushed(points[0], points[1])] + points[1:-1] + [pushed(points[-1], points[-2])])


def candidate_faces(lines: list[LineString], gap: float = GAP_CLOSE_PT) -> list[Polygon]:
    """Closed shapes formed by the linework once line ends are lengthened by `gap` to meet.

    Each shape is returned without holes, so a label circle drawn inside a lot does not reduce it.
    """
    if not lines:
        return []
    reaching = [extend(line, gap) for line in lines] if gap else lines
    return [Polygon(face.exterior) for face in polygonize(unary_union(reaching))]


def area_m2(face: Polygon) -> float:
    return face.area * METRES_PER_POINT ** 2


def lot_sized(faces: list[Polygon]) -> list[Polygon]:
    """Faces in the plan-table area range, leaving out any that merely enclose another such face."""
    low, high = LOT_AREA_RANGE_M2
    sized = [face for face in faces if low < area_m2(face) < high]
    inner_points = [(face, face.representative_point()) for face in sized]
    return [face for face in sized
            if not any(other is not face and other.area < face.area and face.contains(point)
                       for other, point in inner_points)]


def count_table_matches(areas: list[float], table: list[float], tolerance: float = TABLE_TOLERANCE) -> int:
    """The most areas that can each pair off with a distinct plan-table area within the tolerance.

    This ignores which lot is which, so it is an upper bound on lots recovered at the right size.
    Taking areas in rising order and giving each the smallest table value it fits is optimal here,
    because a larger table value always has a higher tolerance band.
    """
    remaining = Counter(round(value, 2) for value in table)
    matched = 0
    for area in sorted(areas):
        close = [value for value, left in remaining.items() if left and abs(area - value) <= tolerance * value]
        if close:
            remaining[min(close)] -= 1
            matched += 1
    return matched


def read_linework(pdf_path: Path, page_number: int = LOTIFICATION_PAGE, min_line_pt: float = MIN_LINE_PT,
                  keep=None) -> list[LineString]:
    """Stroked lines plus the centrelines of heavy filled lines, in unrotated page points.

    An optional keep(path) function leaves selected drawing paths out.
    """
    import pymupdf  # imported here so the geometry above can be used and tested without it

    def item_points(item: tuple) -> list[Point] | None:
        if item[0] == 'l':
            return [(item[1].x, item[1].y), (item[2].x, item[2].y)]
        if item[0] == 'c':
            return flatten_curve(*[(p.x, p.y) for p in item[1:5]])
        return None

    with pymupdf.open(pdf_path) as document:
        page = document[page_number - 1]
        page.remove_rotation()
        lines = []
        for path in page.get_drawings():
            if keep is not None and not keep(path):
                continue
            runs = [points for points in map(item_points, path['items']) if points]
            if path['type'] in ('s', 'fs'):
                lines += [line for line in map(LineString, runs) if line.length >= min_line_pt]
            elif path['type'] == 'f':
                lines += [line for line in map(centreline, split_subpaths(runs)) if line is not None]
    return lines


def review_sheet(root: Path = ROOT) -> dict:
    """Recover lot-sized shapes from the lotification sheet and compare their areas with the plan table."""
    shapes = lot_sized(candidate_faces(read_linework(root / PLAN_PDF)))
    table = [lot['area_table_m2'] for name in LOT_FILES for lot in json.loads((root / name).read_text())]
    areas = [round(area_m2(shape), 2) for shape in shapes]
    return {'source': {'file': PLAN_PDF, 'page': LOTIFICATION_PAGE, 'scale': f'1:{SHEET_SCALE}',
                       'sha256': hashlib.sha256((root / PLAN_PDF).read_bytes()).hexdigest()},
            'coordinates': 'PDF points on the unrotated sheet, y downwards. Not georeferenced.',
            'limitations': 'Shapes have no lot numbers and no ground position. An area match ignores which lot is which, '
                           'so it is an upper bound. The table covers the 178 deal lots; the sheet shows 215.',
            'summary': {'lot_sized_shapes': len(shapes),
                        'matching_a_deal_lot_table_area': count_table_matches(areas, table),
                        'deal_lots': len(table)},
            'shapes': [{'area_m2': area, 'geometry': mapping(shape)} for area, shape in zip(areas, shapes)]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'reports/sheet3')
    args = parser.parse_args()
    result = review_sheet()
    args.output.mkdir(parents=True, exist_ok=True)
    features = [{'type': 'Feature', 'properties': {'area_m2': shape['area_m2']}, 'geometry': shape['geometry']}
                for shape in result['shapes']]
    (args.output / 'candidate-shapes.geojson').write_text(
        json.dumps({'type': 'FeatureCollection', 'coordinate_space': 'Unrotated PDF points, y down; NOT longitude/latitude or RFC 7946 GeoJSON', 'source': result['source'], 'features': features}, indent=2) + '\n')
    report = {key: value for key, value in result.items() if key != 'shapes'}
    (args.output / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report['summary'], indent=2))


if __name__ == '__main__':
    main()
