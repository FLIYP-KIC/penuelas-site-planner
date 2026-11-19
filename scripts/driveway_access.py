"""Screen whether each concept home's carport can reach its street.

This is a geometric check on document-based lots and traced street centerlines. The widths are
planning assumptions, because the supplied drawings give no driveway rule.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Sequence

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

Vector = tuple[float, float]

DRIVEWAY_WIDTH_M = 3.0  # one vehicle lane, a screening assumption
CARPORT_WIDTH_M = 5.91  # the modelled carport slab
APRON_M = 2.0  # how far past the lot line the driveway must stay clear of other lots
STREET_REACH_M = 16.0  # half a right-of-way plus the uncertainty of the street traces
SEARCH_M = 40.0  # longest driveway the check looks along
MAX_LINK_OVERLAP_M = 0.5  # the link to the centerline may clip a lot corner by this much
BLOCKED_AREA_M2 = 0.01  # overlap below this is numerical noise
SKEW_REVIEW_DEG = 30.0  # reporting filter for a driveway meeting the lot line at an angle
TANGENT_SPAN_M = 1.0  # boundary length either side of the driveway used for its direction


def corridor(start: Vector, direction: Vector, length: float, width: float) -> Polygon:
    """The rectangle a driveway of this width covers, measured forward from the carport."""
    side = (-direction[1]*width/2, direction[0]*width/2)
    tip = (start[0]+direction[0]*length, start[1]+direction[1]*length)
    return Polygon([(start[0]+side[0], start[1]+side[1]), (start[0]-side[0], start[1]-side[1]),
                    (tip[0]-side[0], tip[1]-side[1]), (tip[0]+side[0], tip[1]+side[1])])


def length_on_lot(start: Vector, direction: Vector, lot: Polygon) -> float | None:
    """Distance from the carport to the lot line, or None when the carport is not on the lot."""
    if not lot.covers(Point(start)):
        return None
    tip = (start[0]+direction[0]*SEARCH_M, start[1]+direction[1]*SEARCH_M)
    inside = LineString([start, tip]).intersection(lot)
    parts = getattr(inside, 'geoms', [inside])
    first = min(parts, key=lambda part: part.distance(Point(start)))
    return first.length


def skew_at_lot_line(gate: Point, direction: Vector, lot: Polygon) -> float:
    """Degrees between the driveway and the square-on direction at the lot line."""
    ring = lot.exterior
    at = ring.project(gate)
    a = ring.interpolate((at-TANGENT_SPAN_M) % ring.length)
    b = ring.interpolate((at+TANGENT_SPAN_M) % ring.length)
    size = math.hypot(b.x-a.x, b.y-a.y)
    along = abs((b.x-a.x)*direction[0]+(b.y-a.y)*direction[1])/size
    return math.degrees(math.asin(min(1.0, along)))


def is_blocked(shape: Polygon, neighbours: Sequence[Polygon]) -> bool:
    return any(shape.intersection(other).area > BLOCKED_AREA_M2 for other in neighbours)


def link_is_blocked(link: LineString, lot: Polygon, neighbours: Sequence[Polygon]) -> bool:
    """Whether a lane running from the lot line to the street centerline would cross a lot."""
    lane = link.buffer(DRIVEWAY_WIDTH_M/2, cap_style='flat')
    return link.intersection(lot).length > MAX_LINK_OVERLAP_M or is_blocked(lane, neighbours)


def check_driveway(start: Vector, direction: Vector, lot: Polygon, neighbours: Sequence[Polygon],
                   street_name: str, street: LineString) -> dict:
    """Report whether a driveway from the carport front reaches the named street."""
    on_lot = length_on_lot(start, direction, lot)
    if on_lot is None:
        return {'status': 'review', 'street': street_name, 'issues': ['starts_outside_lot'], 'notes': []}
    gate = Point(start[0]+direction[0]*on_lot, start[1]+direction[1]*on_lot)
    target = nearest_points(gate, street)[1]
    to_street = gate.distance(target)
    reach = on_lot+APRON_M
    lane_clear = not is_blocked(corridor(start, direction, reach, DRIVEWAY_WIDTH_M), neighbours)
    full_clear = not is_blocked(corridor(start, direction, reach, CARPORT_WIDTH_M), neighbours)
    skew = skew_at_lot_line(gate, direction, lot)
    issues = []
    if not lane_clear:
        issues.append('blocked_by_lot')
    if to_street > STREET_REACH_M:
        issues.append('street_out_of_reach')
    elif to_street > 0 and link_is_blocked(LineString([gate, target]), lot, neighbours):
        issues.append('street_link_blocked')
    notes = []
    if not full_clear:
        notes.append('full_width_conflict')
    if skew > SKEW_REVIEW_DEG:
        notes.append('skewed_at_lot_line')
    return {'status': 'review' if issues else 'clear', 'street': street_name, 'lane_width_m': DRIVEWAY_WIDTH_M,
            'on_lot_m': round(on_lot, 2), 'lot_line_to_street_m': round(to_street, 2), 'skew_deg': round(skew, 1),
            'full_carport_width_clear': full_clear, 'issues': issues, 'notes': notes}


def summarise_access(homes: Iterable[dict]) -> dict:
    """Counts and lot lists for the site-wide report."""
    saved = list(homes)
    noted = {note: [home['lot'] for home in saved if note in home['access']['notes']]
             for note in ('full_width_conflict', 'skewed_at_lot_line')}
    return {'clear': sum(home['access']['status'] == 'clear' for home in saved),
            'review': [home['lot'] for home in saved if home['access']['status'] == 'review'], **noted}
