"""Remove dimension marks that were captured as part of a recovered lot outline.

Tick marks, arrowheads and leader lines cross the lot lines on sheet 3, so a closed shape built from
the drawing can follow them for a short distance. These functions restore the drawn edges. They never
scale a lot to a target area or clip it to the parcel.
"""
import math

from shapely import set_precision
from shapely.geometry import MultiPoint, Polygon

THIN_MARK_M = 0.5  # cuts and spikes narrower than twice this are marks, not boundaries
MITRE_LIMIT = 10
SIMPLIFY_M = 0.106  # about the drawing's own line precision
MIN_EDGE_M = 2.47  # shorter pieces between long edges may be marks or arcs
COLLINEAR_DEG = 8  # two edges turning less than this are one straight line
CORNER_REACH_M = 4.0  # a repaired corner must lie this close to both edges
ON_CORNER_M = 0.5  # the outline already reaches the corner, so no arc was drawn there
CUT_CORNER_M = 1.3  # a lopsided outline this close to the corner was cut by a tick mark
LOPSIDED_RATIO = 0.4
TICK_CUT_LEG_M = 2.0  # a single even cut this close to a square corner is a tick mark, not a drawn edge
TICK_CUT_EVENNESS = 0.6
TICK_CUT_TURN_DEG = (60, 120)
MAX_ARC_TURN_DEG = 32  # a drawn arc never turns more sharply than this at one vertex
GRID = 1e-6  # keeps results identical across platforms; far finer than the drawing


def _direction(a, b):
    length = math.dist(a, b)
    return (b[0]-a[0])/length, (b[1]-a[1])/length


def _turn_deg(u, v):
    return math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0], u[0]*v[0]+u[1]*v[1]))


def _crossing(p, u, q, v):
    denominator = u[0]*v[1]-u[1]*v[0]
    if abs(denominator) < 1e-9:
        return None
    t = ((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/denominator
    return p[0]+u[0]*t, p[1]+u[1]*t


def _largest_polygon(shape):
    if shape.geom_type != 'Polygon':
        shape = max(shape.geoms, key=lambda part: part.area)
    return Polygon(shape.exterior)


def remove_thin_marks(polygon, metres_per_unit):
    """Fill narrow cuts and remove narrow spikes while keeping square corners square."""
    reach = THIN_MARK_M/metres_per_unit
    options = {'join_style': 'mitre', 'mitre_limit': MITRE_LIMIT}
    return _largest_polygon(polygon.buffer(reach, **options).buffer(-2*reach, **options).buffer(reach, **options))


def _is_drawn_arc(chain):
    """True when the points turn steadily one way, as a drawn arc does."""
    if len(chain) < 4:
        return False
    turns = [_turn_deg(_direction(chain[i-1], chain[i]), _direction(chain[i], chain[i+1]))
             for i in range(1, len(chain)-1)]
    bends = [turn for turn in turns if abs(turn) > .5]
    return bool(bends) and all(turn*bends[0] > 0 for turn in bends) and max(map(abs, bends)) <= MAX_ARC_TURN_DEG


def _without_inward_marks(chain, counterclockwise):
    """Walk the convex hull of a corner from its first point to its last."""
    hull = MultiPoint(chain).convex_hull
    if hull.geom_type != 'Polygon':
        return chain
    ring = list(hull.exterior.coords)[:-1]
    if hull.exterior.is_ccw != counterclockwise:
        ring = ring[::-1]
    if chain[0] not in ring or chain[-1] not in ring:
        return chain
    start = ring.index(chain[0])
    ring = ring[start:]+ring[:start]
    return ring[:ring.index(chain[-1])+1]


def _points_between(points, first, last):
    positions = {point: i for i, point in enumerate(points)}
    if first not in positions or last not in positions:
        return []
    chain, at = [], positions[first]
    while True:
        chain.append(points[at])
        if at == positions[last]:
            return chain
        at = (at+1) % len(points)


def _join(end, start, before, after, chain, counterclockwise, metres_per_unit):
    """The points joining two long edges, and whether a mark had to be removed."""
    if end == start:
        return [end], False
    if _is_drawn_arc(chain):
        return chain, False
    u, v = _direction(before, end), _direction(start, after)
    turn = _turn_deg(u, v)
    if abs(turn) < COLLINEAR_DEG:
        return [end, start], bool(chain) and chain != [end, start]
    corner = _crossing(end, u, start, v)
    reach = CORNER_REACH_M/metres_per_unit
    if corner is None or math.dist(corner, end) > reach or math.dist(corner, start) > reach:
        return chain or [end, start], False
    nearest = min(math.dist(corner, point) for point in (chain or [end, start]))
    legs = sorted((math.dist(corner, end), math.dist(corner, start)))
    lopsided = legs[0] < LOPSIDED_RATIO*legs[1]
    straight_cut = (len(chain) <= 3 and legs[1] <= TICK_CUT_LEG_M/metres_per_unit and legs[0] >= TICK_CUT_EVENNESS*legs[1]
                    and TICK_CUT_TURN_DEG[0] <= abs(turn) <= TICK_CUT_TURN_DEG[1])
    if nearest <= ON_CORNER_M/metres_per_unit or straight_cut or (nearest <= CUT_CORNER_M/metres_per_unit and lopsided):
        return [corner], True
    if chain and (turn > 0) == counterclockwise:
        path = _without_inward_marks(chain, counterclockwise)
        return path, path != chain
    return chain or [end, start], False


def repair_corners(polygon, metres_per_unit):
    """Rebuild each corner between long edges. Returns the polygon and the number of repairs."""
    points = list(polygon.exterior.coords)[:-1]
    outline = list(polygon.simplify(SIMPLIFY_M/metres_per_unit).exterior.coords)[:-1]
    count = len(outline)
    minimum = MIN_EDGE_M/metres_per_unit
    edges = [i for i in range(count) if math.dist(outline[i], outline[(i+1) % count]) >= minimum]
    if len(edges) < 3:
        return polygon, 0
    counterclockwise = polygon.exterior.is_ccw

    def rebuild(left_alone):
        rebuilt, repaired_at = [], []
        for position, edge in enumerate(edges):
            following = edges[(position+1) % len(edges)]
            before, end = outline[edge], outline[(edge+1) % count]
            start, after = outline[following], outline[(following+1) % count]
            rebuilt += _points_between(points, before, end)  # the drawn edge itself stays exactly as recovered
            chain = _points_between(points, end, start) if end != start else []
            joined, repaired = _join(end, start, before, after, chain, counterclockwise, metres_per_unit)
            if repaired and position == left_alone:
                joined, repaired = chain, False
            rebuilt += joined
            if repaired:
                repaired_at.append(position)
        rebuilt = [point for i, point in enumerate(rebuilt) if point != rebuilt[i-1]]
        return Polygon(rebuilt), repaired_at

    result, repaired_at = rebuild(None)
    if result.is_valid:
        return result, len(repaired_at)
    # One repair can cross a neighbouring edge. Keep the others rather than losing them all.
    for position in repaired_at:
        result, kept = rebuild(position)
        if result.is_valid:
            return result, len(kept)
    return polygon, 0


def clean_outline(polygon, metres_per_unit):
    """Remove thin marks, then repair corners. Returns the outline and the number of corner repairs."""
    repaired, repairs = repair_corners(remove_thin_marks(polygon.normalize(), metres_per_unit), metres_per_unit)
    return _largest_polygon(set_precision(repaired, GRID)).normalize(), repairs
