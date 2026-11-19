"""Place street centerlines midway between the lot frontages that define each right-of-way."""
import math

from shapely.geometry import LineString, Point
from shapely.ops import nearest_points, substring
from shapely.strtree import STRtree

STEP_M = 2.0
RAY_M = 12.0  # how far to look to each side for a lot frontage
MIN_WIDTH_M, MAX_WIDTH_M = 8.0, 16.0  # plausible right-of-way widths on this plan
ONE_SIDE_LIMIT_M = 9.0  # a lone frontage further away than this belongs to another street
PARALLEL_FRONTAGE_DEG = 25  # lot corners at a side street are not frontage along this street
ITERATIONS = 4
SMOOTHING_REACH = 2  # samples averaged to each side
TRIM_STEP_M = 0.5
JUNCTION_BLEND_M = 25.0  # a street bends over this distance to meet a fixed junction point
JUNCTION_MERGE_M = 0.75


def boundary_edges(polygons):
    """Every straight boundary piece of the given lots."""
    edges = []
    for polygon in polygons:
        ring = list(polygon.exterior.coords)
        edges += [LineString([ring[i], ring[i+1]]) for i in range(len(ring)-1) if ring[i] != ring[i+1]]
    return edges


def _runs_along(edge, tangent):
    (ax, ay), (bx, by) = edge.coords[0], edge.coords[-1]
    size = math.hypot(bx-ax, by-ay) or 1
    return abs((bx-ax)/size*tangent[0]+(by-ay)/size*tangent[1]) >= math.cos(math.radians(PARALLEL_FRONTAGE_DEG))


def _first_hit(origin, direction, reach, tree, edges):
    """Distance to the first frontage running along the street, seen from the centerline."""
    tangent = (direction[1], -direction[0])
    ray = LineString([origin, (origin[0]+direction[0]*reach, origin[1]+direction[1]*reach)])
    hits = [Point(origin).distance(ray.intersection(edges[i])) for i in tree.query(ray)
            if not ray.intersection(edges[i]).is_empty and _runs_along(edges[i], tangent)]
    return min(hits) if hits else None


def _sideways_shift(left, right, half_width_m, metres_per_unit):
    """How far to move towards the left side, or None when no frontage gives the answer."""
    if left is not None and right is not None:
        width = (left+right)*metres_per_unit
        if MIN_WIDTH_M <= width <= MAX_WIDTH_M:
            return (left-right)/2
    sides = [(distance*metres_per_unit, sign) for distance, sign in ((left, 1), (right, -1))
             if distance is not None and distance*metres_per_unit <= ONE_SIDE_LIMIT_M]
    if not sides:
        return None
    distance, sign = min(sides)
    return sign*(distance-half_width_m)/metres_per_unit


def _filled_gaps(points, moved):
    """Carry the neighbouring corrections across samples with no frontage, such as street openings."""
    known = [i for i, value in enumerate(moved) if value is not None]
    result = []
    for i, value in enumerate(moved):
        if value is not None:
            result.append(value)
            continue
        below = [k for k in known if k < i]
        above = [k for k in known if k > i]
        offsets = [(moved[k][0]-points[k][0], moved[k][1]-points[k][1]) for k in (below[-1:]+above[:1])]
        share = (i-below[-1])/(above[0]-below[-1]) if below and above else 0
        dx = offsets[0][0]+(offsets[-1][0]-offsets[0][0])*share
        dz = offsets[0][1]+(offsets[-1][1]-offsets[0][1])*share
        result.append((points[i][0]+dx, points[i][1]+dz))
    return result


def _smoothed(points):
    result = []
    for i in range(len(points)):
        window = points[max(0, i-SMOOTHING_REACH):i+SMOOTHING_REACH+1]
        result.append((sum(p[0] for p in window)/len(window), sum(p[1] for p in window)/len(window)))
    return [points[0], *result[1:-1], points[-1]]


def midline(guide, edges, half_width_m, metres_per_unit):
    """Move a rough trace to the middle of its right-of-way, keeping its direction of travel."""
    tree = STRtree(edges)
    step, reach = STEP_M/metres_per_unit, RAY_M/metres_per_unit
    line = guide
    for _ in range(ITERATIONS):
        count = max(2, int(line.length/step))
        points, moved = [], []
        for i in range(count+1):
            at = line.length*i/count
            here = line.interpolate(at)
            a, b = line.interpolate(max(0, at-step)), line.interpolate(min(line.length, at+step))
            size = math.hypot(b.x-a.x, b.y-a.y) or 1
            side = (-(b.y-a.y)/size, (b.x-a.x)/size)
            origin = (here.x, here.y)
            left = _first_hit(origin, side, reach, tree, edges)
            right = _first_hit(origin, (-side[0], -side[1]), reach, tree, edges)
            shift = _sideways_shift(left, right, half_width_m, metres_per_unit)
            points.append(origin)
            moved.append(None if shift is None else (origin[0]+side[0]*shift, origin[1]+side[1]*shift))
        if all(value is None for value in moved):
            return line
        line = LineString(_smoothed(_filled_gaps(points, moved)))
    return line


def trim_close_ends(line, lots, min_clearance_m, metres_per_unit):
    """Shorten a street whose end runs up against a lot, as a cul-de-sac trace can."""
    clearance, step = min_clearance_m/metres_per_unit, TRIM_STEP_M/metres_per_unit
    start, end = 0.0, line.length
    while start < end and line.interpolate(start).distance(lots) < clearance:
        start += step
    while end > start and line.interpolate(end).distance(lots) < clearance:
        end -= step
    if end <= start or (start, end) == (0.0, line.length):
        return line
    return substring(line, start, end)


def through_point(line, point, metres_per_unit):
    """Bend a line gently so it passes exactly through a fixed junction point."""
    blend, merge = JUNCTION_BLEND_M/metres_per_unit, JUNCTION_MERGE_M/metres_per_unit
    at = line.project(point)
    nearest = line.interpolate(at)
    dx, dz = point.x-nearest.x, point.y-nearest.y
    before, after = [], []
    for x, z in line.coords:
        along = line.project(Point(x, z))
        gap = abs(along-at)
        if gap < merge:
            continue
        weight = (1+math.cos(math.pi*gap/blend))/2 if gap < blend else 0
        (before if along < at else after).append((x+dx*weight, z+dz*weight))
    return LineString([*before, (point.x, point.y), *after])


def connect_ends(lines, reach_m, metres_per_unit):
    """Extend street ends onto the street they meet. Input lines are not changed."""
    reach = reach_m/metres_per_unit
    joined = {}
    for name, line in lines.items():
        others = [other for other_name, other in lines.items() if other_name != name]
        points = list(line.coords)

        def meeting_point(end):
            near = min(others, key=lambda other: other.distance(Point(end)))
            distance = near.distance(Point(end))
            if not 1e-6 < distance <= reach:
                return None
            target = nearest_points(Point(end), near)[1]
            return target.x, target.y

        first, last = meeting_point(points[0]), meeting_point(points[-1])
        joined[name] = LineString(([first] if first else [])+points+([last] if last else []))
    return joined
