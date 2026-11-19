"""Fit conceptual Kahlua envelopes to the recovered lots in viewer metre coordinates.

Each home faces the lot's own street frontage. The viewer frame has x east and z south.
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points

from driveway_access import DRIVEWAY_WIDTH_M, check_driveway, summarise_access

ROOT = Path(__file__).resolve().parents[1]
FRONT_ALLOWANCE = 3.5  # inherited handoff assumption, pending plan-rule verification
WIDTH, FRONT, REAR = 8.14, 8.51, 8.53  # roof + carport bounding envelope

FRONTAGE_STEP_M = 1.0  # spacing of the samples taken around each lot boundary
TANGENT_WINDOW_M = 0.25  # short, so a sample beside a corner keeps the direction of its own edge
FRONTAGE_REACH_M = 16.0  # half a right-of-way plus the uncertainty of the manual street traces
MIN_FACING = 0.5  # the street must lie within 60 degrees of the edge's outward direction
MAX_SIGHT_OVERLAP_M = 0.5  # the view to the street may clip a lot corner by this much
FRONTAGE_TURN_DEG = 40  # a sharper turn starts a new frontage, as at a street corner
MIN_FRONTAGE_M = 4.0  # shorter pieces are corner arcs
SQUARE_LOT_ASPECT = 1.15  # below this a lot has no meaningful long side
SAME_ROW_DEG = 30  # neighbours facing within this angle are treated as one row
MIN_SHARED_EDGE_M = 6.0  # lots sharing at least this much boundary are neighbours
NEIGHBOUR_GAP_M = 0.5
ROTATION_SEARCH_DEG = (0, -5, 5, -10, 10, -15, 15, -25, 25, -30, 30)
WEDGE_SEARCH_DEG = (0, -5, 5, -10, 10, -15, 15)  # around the line from the lot's centre to its frontage
ORIENTATION_REVIEW_DEG = 15  # turned further than this from the frontage, the placement needs review
GRID_M = 0.25
# Layout preferences for a tidy concept plan. They are not setback rules.
TARGET_SIDE_CLEARANCE_M = 1.5  # keep this far off the side lot lines when the lot allows
MIN_SIDE_CLEARANCE_M = 1.0  # below this, shift or turn the home if that opens up more room
MAX_SETBACK_SHIFT_M = 5.0  # how far behind the most forward position a home may move to do so
EDGE_MARGIN_M = 0.05


def to_xy(lat, lon, meta):
    return ((lon-meta['minlon'])/(meta['maxlon']-meta['minlon'])*meta['W']-meta['W']/2,
            (meta['maxlat']-lat)/(meta['maxlat']-meta['minlat'])*meta['D']-meta['D']/2)


def to_ll(x, z, meta):
    return [meta['maxlat']-(z+meta['D']/2)/meta['D']*(meta['maxlat']-meta['minlat']),
            meta['minlon']+(x+meta['W']/2)/meta['W']*(meta['maxlon']-meta['minlon'])]


def front_direction(angle):
    """World direction of the home's carport side for a viewer rotation about the vertical axis."""
    return -math.sin(angle), -math.cos(angle)


def angle_facing(normal):
    return math.atan2(-normal[0], -normal[1])


def unit(x, z):
    size = math.hypot(x, z)
    return (x/size, z/size) if size else (0.0, 0.0)


def boundary_samples(polygon):
    """Evenly spaced boundary points, each with the direction pointing out of the lot."""
    ring = polygon.exterior
    count = max(8, math.ceil(ring.length/FRONTAGE_STEP_M))
    spacing = ring.length/count
    outward = 1 if ring.is_ccw else -1
    samples = []
    for i in range(count):
        at = i*spacing
        a = ring.interpolate((at-TANGENT_WINDOW_M) % ring.length)
        b = ring.interpolate((at+TANGENT_WINDOW_M) % ring.length)
        tangent = unit(b.x-a.x, b.y-a.y)
        samples.append((ring.interpolate(at), (tangent[1]*outward, -tangent[0]*outward)))
    return samples, spacing


def clear_view(point, target, polygon, others):
    sight = LineString([point, target])
    return all(sight.intersection(shape).length <= MAX_SIGHT_OVERLAP_M for shape in [polygon, *others])


def street_straight_ahead(point, normal, polygon, streets, others):
    """The first street met looking straight out from this boundary point."""
    tip = (point.x+normal[0]*FRONTAGE_REACH_M, point.y+normal[1]*FRONTAGE_REACH_M)
    ray = LineString([point, tip])
    hits = []
    for name, road in streets:
        crossing = ray.intersection(road)
        if not crossing.is_empty:
            target = nearest_points(point, crossing)[1]
            hits.append((point.distance(target), name, target))
    if not hits:
        return None
    _, name, target = min(hits, key=lambda hit: hit[0])
    return name if clear_view(point, target, polygon, others) else None


def street_nearby(point, normal, polygon, streets, others):
    """The nearest street, if the point looks broadly towards it. Covers traces that stop short."""
    name, road = min(streets, key=lambda item: item[1].distance(point))
    target = nearest_points(point, road)[1]
    distance = point.distance(target)
    if not 0 < distance <= FRONTAGE_REACH_M:
        return None
    toward = unit(target.x-point.x, target.y-point.y)
    if toward[0]*normal[0]+toward[1]*normal[1] < MIN_FACING:
        return None
    return name if clear_view(point, target, polygon, others) else None


def facing_street(point, normal, polygon, streets, others):
    """The name of the street this boundary point looks onto, or None."""
    return (street_straight_ahead(point, normal, polygon, streets, others)
            or street_nearby(point, normal, polygon, streets, others))


def street_frontages(polygon, streets, others):
    """Stretches of the lot boundary that look directly onto a street."""
    samples, spacing = boundary_samples(polygon)
    names = [facing_street(point, normal, polygon, streets, others) for point, normal in samples]
    start = next((i for i, name in enumerate(names) if name is None), 0)
    order = [(i+start) % len(samples) for i in range(len(samples))]
    runs, current = [], []
    for i in order:
        if names[i] is not None and current:
            mean = unit(sum(samples[k][1][0] for k in current), sum(samples[k][1][1] for k in current))
            turn = samples[i][1][0]*mean[0]+samples[i][1][1]*mean[1]
            if turn < math.cos(math.radians(FRONTAGE_TURN_DEG)):
                runs.append(current)
                current = []
        if names[i] is None:
            if current:
                runs.append(current)
            current = []
        else:
            current.append(i)
    if current:
        runs.append(current)
    frontages = []
    for run in runs:
        length = len(run)*spacing
        if length < MIN_FRONTAGE_M:
            continue
        # The chord ignores end samples, which can sit on the far side of a lot corner.
        first, last = samples[run[1]][0], samples[run[-2]][0]
        chord = unit(last.x-first.x, last.y-first.y)
        mean = unit(sum(samples[k][1][0] for k in run), sum(samples[k][1][1] for k in run))
        normal = (chord[1], -chord[0])
        if normal[0]*mean[0]+normal[1]*mean[1] < 0:
            normal = (-normal[0], -normal[1])
        frontages.append({'normal': normal, 'length_m': length, 'ends': ((first.x, first.y), (last.x, last.y)),
                          'street': Counter(names[k] for k in run).most_common(1)[0][0]})
    return frontages


def ranked_frontages(polygon, frontages):
    """Best first: homes front a lot's short side, as the mid-block lots of each row do."""
    corners = list(polygon.minimum_rotated_rectangle.exterior.coords)
    sides = [(corners[i+1][0]-corners[i][0], corners[i+1][1]-corners[i][1]) for i in range(2)]
    lengths = [math.hypot(*side) for side in sides]
    long_side = unit(*sides[lengths.index(max(lengths))])
    has_long_side = max(lengths) >= SQUARE_LOT_ASPECT*min(lengths)

    def preference(frontage):
        along = abs(frontage['normal'][0]*long_side[0]+frontage['normal'][1]*long_side[1])
        return round(along, 1) if has_long_side else 0, frontage['length_m']
    return sorted(frontages, key=preference, reverse=True)


def follow_row(frontages, neighbour_normals):
    """Put first the frontage facing the same way as the neighbouring homes, keeping order on a tie."""
    def votes(frontage):
        return sum(frontage['normal'][0]*n[0]+frontage['normal'][1]*n[1] >= math.cos(math.radians(SAME_ROW_DEG))
                   for n in neighbour_normals)
    return sorted(frontages, key=lambda f: (votes(f), f['length_m'] if votes(f) else 0), reverse=True)


def choose_frontage(polygon, frontages):
    ranked = ranked_frontages(polygon, frontages)
    return ranked[0] if ranked else None


def grid(low, high):
    count = int(math.floor((high-low)/GRID_M))
    return [low+i*GRID_M for i in range(count+1)]


def side_clearance(local, x, z):
    sides = [LineString([(x+side*WIDTH/2, z-FRONT), (x+side*WIDTH/2, z+REAR)]) for side in (-1, 1)]
    return min(side.distance(local.exterior) for side in sides)


def search_positions(local, allowance, span, use_roomiest):
    """The most forward position with comfortable side clearance, else the roomiest one nearby."""
    lo_x, lo_z, hi_x, hi_z = local.bounds
    best, first_z = None, None
    for z in grid(lo_z+FRONT+allowance+EDGE_MARGIN_M, hi_z-REAR-EDGE_MARGIN_M):
        if first_z is not None and z > first_z+MAX_SETBACK_SHIFT_M:
            break
        fits = [x for x in grid(lo_x+WIDTH/2+EDGE_MARGIN_M, hi_x-WIDTH/2-EDGE_MARGIN_M)
                if (span is None or span[0] <= x <= span[1])
                and local.covers(box(x-WIDTH/2, z-FRONT-allowance, x+WIDTH/2, z+REAR))]
        if not fits:
            continue
        first_z = z if first_z is None else first_z
        middle = (fits[0]+fits[-1])/2
        x = min(fits, key=lambda value: abs(value-middle))
        if use_roomiest:
            x = max(fits, key=lambda value: (round(side_clearance(local, value, z), 6), -abs(value-middle)))
        clearance = side_clearance(local, x, z)
        if clearance >= TARGET_SIDE_CLEARANCE_M:
            return x, z
        if best is None or clearance > best[0]+1e-9:
            best = (clearance, x, z)
    return None if best is None else best[1:]


def position_in_lot(local, allowance, span=None):
    """Centre the home between the side lines, moving off-centre only if that leaves under a metre.

    With a span, the home's centre line must meet the street frontage that lies across that range.
    """
    centred = search_positions(local, allowance, span, use_roomiest=False)
    if centred is None or side_clearance(local, *centred) >= MIN_SIDE_CLEARANCE_M:
        return centred
    return search_positions(local, allowance, span, use_roomiest=True)


def placement_attempts(polygon, frontage):
    """Rotations to try, best first, each as (angle, degrees off the frontage, must meet the frontage)."""
    facing = angle_facing(frontage['normal'])
    square_on = [(facing+math.radians(offset), offset, True) for offset in ROTATION_SEARCH_DEG]
    along_lot = []
    if 'ends' in frontage:
        (ax, az), (bx, bz) = frontage['ends']
        center = polygon.centroid
        axis = angle_facing(unit((ax+bx)/2-center.x, (az+bz)/2-center.y))
        for extra in WEDGE_SEARCH_DEG:
            turned = axis+math.radians(extra)
            offset = round(math.degrees(math.remainder(turned-facing, math.tau)))
            along_lot.append((turned, offset, True))
    anywhere = [(facing+math.radians(offset), offset, False) for offset in ROTATION_SEARCH_DEG]
    return square_on+along_lot+anywhere


def try_placement(polygon, frontage, attempt, allowance, origin):
    """The placement for one rotation, or None when the envelope does not fit at that angle."""
    trial, offset, must_meet = attempt
    local = rotate(polygon, math.degrees(trial), origin=origin)
    span = None
    if must_meet:
        if 'ends' not in frontage:
            return None
        span = sorted(rotate(Point(end), math.degrees(trial), origin=origin).x for end in frontage['ends'])
    spot = position_in_lot(local, allowance, span)
    if spot is None:
        return None
    x, z = spot
    point = rotate(Point(x, z), -math.degrees(trial), origin=origin)
    footprint = rotate(box(x-WIDTH/2, z-FRONT, x+WIDTH/2, z+REAR), -math.degrees(trial), origin=origin)
    return {'status': 'placed', 'street': frontage['street'], 'x': point.x, 'z': point.y, 'angle': trial,
            'orientation_offset_deg': offset, 'front_allowance_m': allowance,
            'frontage_m': round(frontage['length_m'], 1),
            'frontage_review': abs(offset) > ORIENTATION_REVIEW_DEG,
            'side_clearance_m': round(side_clearance(local, x, z), 2),
            'envelope': [list(corner) for corner in list(footprint.exterior.coords)[:-1]],
            'outside_lot_m2': round(footprint.difference(polygon).area, 6)}


def fit_home(polygon, frontage, front_allowance=FRONT_ALLOWANCE):
    """Place the envelope square to the frontage, turning it only as far as the lot requires.

    A turn is taken to fit the lot, or to keep a metre from the side lot lines while the home's
    centre line still meets the frontage. Without either, the squarest fit stands.
    """
    center = polygon.representative_point()
    origin = (center.x, center.y)
    for allowance in (front_allowance, 0):
        squarest = None
        for attempt in placement_attempts(polygon, frontage):
            placed = try_placement(polygon, frontage, attempt, allowance, origin)
            if placed is None:
                continue
            if attempt[2] and placed['side_clearance_m'] >= MIN_SIDE_CLEARANCE_M:
                return placed
            squarest = squarest or placed
        if squarest:
            return squarest
    return {'status': 'unplaced', 'street': frontage['street'],
            'reason': 'No envelope fits this lot within the searched rotations.'}


def place_on_lot(polygon, frontages):
    """Try the lot's frontages in order of preference and keep the first clean placement."""
    if not frontages:
        return {'status': 'unplaced', 'street': None, 'reason': 'No street frontage was found for this lot.'}
    results = [fit_home(polygon, frontage) for frontage in frontages]
    clean = [r for r in results if r['status'] == 'placed' and r['front_allowance_m'] and not r['frontage_review']]
    placed = [r for r in results if r['status'] == 'placed']
    return (clean or placed or results)[0]


def frontages_by_lot(polygons, streets):
    """Each lot's frontages, best first. Corner lots follow the lots that have only one choice."""
    ranked = {}
    for number, polygon in polygons.items():
        others = [shape for other, shape in polygons.items()
                  if other != number and shape.distance(polygon) <= FRONTAGE_REACH_M]
        ranked[number] = ranked_frontages(polygon, street_frontages(polygon, streets, others))
    settled = {number: runs[0]['normal'] for number, runs in ranked.items() if len(runs) == 1}
    for number, runs in ranked.items():
        if len(runs) > 1:
            edge = polygons[number].buffer(NEIGHBOUR_GAP_M)
            around = [normal for other, normal in settled.items()
                      if edge.intersection(polygons[other].exterior).length >= MIN_SHARED_EDGE_M]
            ranked[number] = follow_row(runs, around)
    return ranked


def lots_under_side_clearance(homes):
    return [h['lot'] for h in homes if h['status']=='placed' and h['side_clearance_m']<MIN_SIDE_CLEARANCE_M]


def access_for(home, polygons, street_lines):
    """Check the driveway running forward from the front edge of this home's carport."""
    direction=front_direction(home['angle'])
    start=(home['x']+direction[0]*FRONT,home['z']+direction[1]*FRONT)
    lot=polygons[home['lot']]
    neighbours=[shape for number,shape in polygons.items()
                if number!=home['lot'] and shape.distance(lot)<=FRONTAGE_REACH_M]
    return check_driveway(start,direction,lot,neighbours,home['street'],street_lines[home['street']])


def build(root=ROOT):
    data = json.loads((root/'src/data/registered_candidates.json').read_text())
    meta = json.loads((root/'src/data/meta.json').read_text())
    streets = [(f['name'],LineString([to_xy(*p,meta) for p in f['coordinates']])) for f in data['features'] if f['kind']=='street']
    homes=[]
    shapes={}
    polygons={lot['lot']:Polygon([to_xy(*p,meta) for p in lot['poly']]) for lot in data['lots']}
    ranked=frontages_by_lot(polygons,streets)
    street_lines=dict(streets)
    for lot in data['lots']:
        result=place_on_lot(polygons[lot['lot']],ranked[lot['lot']])
        result.update(lot=lot['lot'],phase=lot['phase'],geometry_review=lot['flags'])
        if result['status']=='placed':
            result['lat'],result['lon']=to_ll(result['x'],result['z'],meta)
            shapes[lot['lot']]=Polygon(result['envelope'])
            result['access']=access_for(result,polygons,street_lines)
        homes.append(result)
    overlaps=[{'lots':[a,b],'area_m2':round(shapes[a].intersection(shapes[b]).area,4)} for a in shapes for b in shapes if a<b and shapes[a].intersection(shapes[b]).area>.01]
    if overlaps:raise ValueError(f'Home envelopes overlap: {overlaps}')
    files=['src/data/registered_candidates.json','src/data/meta.json','scripts/place_aligned_homes.py','scripts/driveway_access.py']
    return {'assumptions':{'front_allowance_m':FRONT_ALLOWANCE,'envelope_width_m':WIDTH,'envelope_depth_m':FRONT+REAR,
                          'orientation_review_deg':ORIENTATION_REVIEW_DEG,
                          'driveway_lane_width_m':DRIVEWAY_WIDTH_M,
                          'status':'Conceptual placement facing each lot\'s street frontage, using the 3.5 m front allowance the owner accepted as a planning assumption. Driveway access is a geometric screening. Legal setbacks, driveway rules and design grading are not verified.'},
            'source_sha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files},
            'summary':{'placed':len(shapes),'unplaced':[h['lot'] for h in homes if h['status']!='placed'],'front_allowance_review':[h['lot'] for h in homes if h.get('front_allowance_m')==0], 'orientation_review':[h['lot'] for h in homes if h.get('frontage_review')], 'overlapping_pairs':len(overlaps),'side_clearance_under_1m':lots_under_side_clearance(homes),'access':summarise_access([h for h in homes if h['status']=='placed'])},'homes':homes}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    result=build()
    target=ROOT/'src/data/aligned_homes.json'
    if args.check:
        saved=json.loads(target.read_text())
        def differences(a, b, path='homes'):
            if isinstance(a, dict) and isinstance(b, dict) and a.keys()==b.keys():
                return [d for key in a for d in differences(a[key],b[key],f'{path}.{key}')]
            if isinstance(a, list) and isinstance(b, list) and len(a)==len(b):
                return [d for i,(x,y) in enumerate(zip(a,b)) for d in differences(x,y,f'{path}[{i}]')]
            if isinstance(a, float) and isinstance(b, float):
                tolerance = 1e-11 if path.endswith(('.lat','.lon')) else 1e-8
                if math.isclose(a,b,rel_tol=0,abs_tol=tolerance):return []
            if a==b:return []
            return [f'{path}: saved={a!r}, rebuilt={b!r}']
        changed=differences(saved,result)
        if changed:
            print('\n'.join(changed[:10]))
            raise SystemExit('Aligned home placement data changed. Review and regenerate.')
    else:target.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps(result['summary']))
