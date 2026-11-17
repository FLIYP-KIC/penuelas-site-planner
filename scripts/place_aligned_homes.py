"""Fit conceptual Kahlua envelopes to the recovered lots in viewer metre coordinates."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points

ROOT = Path(__file__).resolve().parents[1]
FRONT_ALLOWANCE = 3.5  # inherited handoff assumption, pending plan-rule verification
WIDTH, FRONT, REAR = 8.14, 8.51, 8.53  # roof + carport bounding envelope


def to_xy(lat, lon, meta):
    return ((lon-meta['minlon'])/(meta['maxlon']-meta['minlon'])*meta['W']-meta['W']/2,
            (meta['maxlat']-lat)/(meta['maxlat']-meta['minlat'])*meta['D']-meta['D']/2)


def to_ll(x, z, meta):
    return [meta['maxlat']-(z+meta['D']/2)/meta['D']*(meta['maxlat']-meta['minlat']),
            meta['minlon']+(x+meta['W']/2)/meta['W']*(meta['maxlon']-meta['minlon'])]


def fitted_home(polygon, streets, front_allowance=FRONT_ALLOWANCE):
    center = polygon.representative_point()
    road = min(streets, key=lambda road: road[1].distance(center))
    at = road[1].project(center)
    a = road[1].interpolate(max(0, at-2))
    b = road[1].interpolate(min(road[1].length, at+2))
    dx, dz = b.x-a.x, b.y-a.y
    front = [dz, -dx]
    nearest = nearest_points(center, road[1])[1]
    if front[0]*(nearest.x-center.x)+front[1]*(nearest.y-center.y)<0:
        front = [-v for v in front]
    angle = math.atan2(-front[0], -front[1])
    best = None
    # Keep frontage orientation close to the traced street. The full rectangular
    # envelope includes roof overhang and the assumed front allowance.
    for offset in (0, -5, 5, -10, 10, -15, 15, -25, 25, -45, 45, -60, 60, -75, 75, -90, 90):
        trial = angle+math.radians(offset)
        local = rotate(polygon, math.degrees(trial), origin=(center.x,center.y))
        lo_x, lo_z, hi_x, hi_z = local.bounds
        left, right = lo_x+WIDTH/2+.15, hi_x-WIDTH/2-.15
        top, bottom = lo_z+FRONT+front_allowance, hi_z-REAR-.15
        if right<left or bottom<top:
            continue
        nx, nz = max(1,math.ceil((right-left)/.6)), max(1,math.ceil((bottom-top)/.6))
        for i in range(nx+1):
            x = left+(right-left)*i/nx
            for j in range(nz+1):
                z = top+(bottom-top)*j/nz
                envelope = box(x-WIDTH/2,z-FRONT-front_allowance,x+WIDTH/2,z+REAR)
                if not local.covers(envelope):
                    continue
                point = rotate(Point(x,z), -math.degrees(trial), origin=(center.x,center.y))
                score = point.distance(road[1]) + abs(offset)*.12 + point.distance(center)*.03
                if best is None or score<best[0]:
                    footprint = rotate(box(x-WIDTH/2,z-FRONT,x+WIDTH/2,z+REAR),-math.degrees(trial),origin=(center.x,center.y))
                    best = (score, point, trial, footprint, offset)
    if best is None:
        return {'status':'unplaced','street':road[0],'reason':'No envelope fits within the searched street orientations and front allowance.'}
    _, point, trial, footprint, offset = best
    return {'status':'placed','street':road[0],'x':point.x,'z':point.y,'angle':trial,
            'orientation_offset_deg':offset, 'front_allowance_m':front_allowance, 'envelope':[list(point) for point in list(footprint.exterior.coords)[:-1]], 'outside_lot_m2':round(footprint.difference(polygon).area,6)}


def build(root=ROOT):
    data = json.loads((root/'src/data/registered_candidates.json').read_text())
    meta = json.loads((root/'src/data/meta.json').read_text())
    streets = [(f['name'],LineString([to_xy(*p,meta) for p in f['coordinates']])) for f in data['features'] if f['kind']=='street']
    homes=[]
    shapes={}
    for lot in data['lots']:
        polygon=Polygon([to_xy(*p,meta) for p in lot['poly']])
        result=fitted_home(polygon,streets)
        if result['status'] != 'placed':
            result=fitted_home(polygon,streets,front_allowance=0)
        result.update(lot=lot['lot'],phase=lot['phase'],geometry_review=lot['flags'])
        if result['status']=='placed':
            result['lat'],result['lon']=to_ll(result['x'],result['z'],meta)
            shapes[lot['lot']]=Polygon(result['envelope'])
        homes.append(result)
    overlaps=[{'lots':[a,b],'area_m2':round(shapes[a].intersection(shapes[b]).area,4)} for a in shapes for b in shapes if a<b and shapes[a].intersection(shapes[b]).area>.01]
    if overlaps:raise ValueError(f'Home envelopes overlap: {overlaps}')
    files=['src/data/registered_candidates.json','src/data/meta.json','scripts/place_aligned_homes.py']
    return {'assumptions':{'front_allowance_m':FRONT_ALLOWANCE,'envelope_width_m':WIDTH,'envelope_depth_m':FRONT+REAR,
                          'status':'Conceptual placement using inherited 3.5 m front allowance. Setback rules, driveway access and design grading need review.'},
            'source_sha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in files},
            'summary':{'placed':len(shapes),'unplaced':[h['lot'] for h in homes if h['status']!='placed'],'front_allowance_review':[h['lot'] for h in homes if h.get('front_allowance_m')==0], 'orientation_review':[h['lot'] for h in homes if abs(h.get('orientation_offset_deg',0))>25], 'overlapping_pairs':len(overlaps)},'homes':homes}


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
