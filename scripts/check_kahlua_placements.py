"""Recheck the drawing exterior at the saved positions/yaws without moving any lot.

The original massing placement record remains reproducible. This derived record is
used by the detailed viewer, earthwork, utility screening and house-to-street profiles.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from data_tolerance import differences
from driveway_access import check_driveway, corridor, is_blocked, summarise_access, APRON_M
from place_aligned_homes import to_xy, front_direction, FRONTAGE_REACH_M

ROOT=Path(__file__).resolve().parents[1]
OUTPUT='src/data/kahlua_homes.json'
MODEL='models/kahlua/model.json'


def transformed(point,home):
    x,z=point;c,s=math.cos(home['angle']),math.sin(home['angle'])
    return [home['x']+c*x+s*z,home['z']-s*x+c*z]


def local_outline(model,key):
    return Polygon([(model['origin']['drawing_x_sign']*(x-model['origin']['drawing_x_ft'])*.3048,
                     (54.5-d)*.3048+model['origin']['front_z_m']) for x,d in model[key]])


def build(root=ROOT):
    read=lambda p:json.loads((root/p).read_text())
    model=read(MODEL);baseline=read('src/data/aligned_homes.json');plan=read('src/data/registered_candidates.json');meta=read('src/data/meta.json')
    roof=local_outline(model,'roof_outline_ft');blade=local_outline(model,'entrance_blade_ft')
    outline=roof.union(blade).union(local_outline(model,'entrance_wing_ft'))
    enclosed=local_outline(model,'enclosed_outline_ft')
    porch=box((model['origin']['drawing_x_ft']-(12+5/12))*.3048,(54.5-51)*.3048-8.51,
              model['origin']['drawing_x_ft']*.3048,(54.5-45)*.3048-8.51)
    # Sweep the actual outline 3.5 m toward its front, preserving notches and the entry projection.
    allowance=unary_union([outline,translate(outline,yoff=-3.5),*[Polygon([(x,z),(xx,zz),(xx,zz-3.5),(x,z-3.5)])
                          for (x,z),(xx,zz) in zip(outline.exterior.coords,list(outline.exterior.coords)[1:])]])
    polygons={l['lot']:Polygon([to_xy(*p,meta) for p in l['poly']]) for l in plan['lots']}
    streets={f['name']:LineString([to_xy(*p,meta) for p in f['coordinates']]) for f in plan['features'] if f['kind']=='street'}
    homes=[];shapes={};outside=[];allowance_review=[]
    for saved in baseline['homes']:
        h=copy.deepcopy(saved);lot=polygons[h['lot']]
        pose=lambda p:translate(rotate(p,-math.degrees(h['angle']),origin=(0,0)),h['x'],h['z'])
        shape=pose(outline);shapes[h['lot']]=shape
        h['envelope']=[list(p) for p in list(shape.exterior.coords)[:-1]]
        h['outside_lot_m2']=round(shape.difference(lot).area,6)
        h['outline_clearance_m']=round(shape.distance(lot.exterior),3)
        # Do not mislabel the old envelope's 1 m side preference as a measured clearance for the new model.
        h['baseline_side_clearance_m']=h.pop('side_clearance_m')
        h['front_allowance_outside_m2']=round(pose(allowance).difference(lot).area,6)
        if h['outside_lot_m2']>.01:outside.append(h['lot'])
        if h['front_allowance_outside_m2']>.01:allowance_review.append(h['lot'])
        x,_,z=model['carport_front_local_m'];start=transformed((x,z),h)
        h['carport_front']=start
        direction=front_direction(h['angle'])
        neighbours=[s for n,s in polygons.items() if n!=h['lot'] and s.distance(lot)<FRONTAGE_REACH_M]
        h['access']=check_driveway(start,direction,lot,neighbours,h['street'],streets[h['street']])
        full=not is_blocked(corridor(start,direction,h['access']['on_lot_m']+APRON_M,model['carport_outer_width_m']),neighbours)
        h['access']['full_carport_width_clear']=full
        h['access']['notes']=[n for n in h['access']['notes'] if n!='full_width_conflict']+([] if full else ['full_width_conflict'])
        h['model_review']=h['outside_lot_m2']>.01 or h['front_allowance_outside_m2']>.01 or h['access']['status']!='clear'
        homes.append(h)
    overlaps=[{'lots':[a,b],'area_m2':round(shapes[a].intersection(shapes[b]).area,4)} for a in shapes for b in shapes if a<b and shapes[a].intersection(shapes[b]).area>.01]
    files=[MODEL,'models/kahlua/kahlua.glb','scripts/build_kahlua_model.py','scripts/kahlua_roof.py','scripts/check_kahlua_placements.py',
           'src/data/aligned_homes.json','src/data/registered_candidates.json','src/data/meta.json','scripts/driveway_access.py',
           'inputs/Plano_-_Casa_Modelo_Kahlua.pdf','source-docs/originals/Penuelas_plans/PLANO - 2023.02.08 MODELO KAHLUA ACTUALIZADO.pdf','source-docs/kahlua-approval.pdf']
    return {'source_sha256':{p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in files},
            'assumptions':{**baseline['assumptions'],'envelope_width_m':model['total_envelope_m'][0],
                           'envelope_depth_m':model['total_envelope_m'][1],
                           'status':'Drawing exterior at saved positions and yaw. No automatic relocation. Confirm flagged approaches, front allowances and drawing dimensions.'},
            'areas_m2':{'enclosed_outer_wall_estimate':round(enclosed.area,4),'covered_carport_estimate':round(roof.difference(enclosed.union(porch)).area,4),
                        'covered_entry_estimate':round(porch.area,4),'roof_projection_excluding_blade':round(roof.area,4),
                        'roof_projection_including_blade':round(roof.union(blade).area,4),
                        'total_projection_including_wing':round(outline.area,4),'approval_gross':1462*.09290304},
            'summary':{'placed':len(homes),'unplaced':[],'outside_lot':outside,'front_allowance_review':allowance_review,
                       'orientation_review':baseline['summary']['orientation_review'],'overlapping_pairs':len(overlaps),
                       'outline_clearance_under_1m':[h['lot'] for h in homes if h['outline_clearance_m']<1],
                       'access':summarise_access(homes)},'overlaps':overlaps,'homes':homes}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    result=build()
    if args.check:
        changed=differences(json.loads((ROOT/OUTPUT).read_text()),result,1e-8)
        if changed:raise SystemExit('Kahlua review is stale: '+str(changed[:5]))
    else:(ROOT/OUTPUT).write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(json.dumps({'summary':result['summary'],'areas':result['areas_m2']}))
