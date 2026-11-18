import sys,json,math,collections; sys.path.insert(0,'scripts')
from pathlib import Path
import extract_sheet_lots as sheet, identify_sheet_lots as identify, register_sheet_lots as R
from shapely.geometry import LineString, Polygon, Point
ROOT=Path('.')
reg,config,drawings,boundary=R.registration(ROOT)
paths={p['seqno']:p for p in drawings}
templates=json.loads((ROOT/identify.TEMPLATES_FILE).read_text()); labels=identify.decode_labels(drawings,templates)
lots=[l for n in sheet.LOT_FILES for l in json.loads((ROOT/n).read_text())]; table={l['lot']:l['area_table_m2'] for l in lots}
points={c['survey_point']:c['sheet_pt'] for c in config['controls']}
edges=[LineString([points[a['pt']],points[b['pt']]]) for a,b in zip(boundary,boundary[1:]+boundary[:1]) if a['pt'] in points and b['pt'] in points]
curves=[R.capped_strip_centerline(paths[n]) for n in config['recovery']['curved_strip_path_seqnos']]
parcel=Polygon([(p['E'],p['N']) for p in boundary])
def linework(keep,min_pt=1.0):
    def pts(i):
        if i[0]=='l': return [(i[1].x,i[1].y),(i[2].x,i[2].y)]
        if i[0]=='c': return sheet.flatten_curve(*[(p.x,p.y) for p in i[1:5]])
    out=[]
    for p in drawings:
        if not keep(p['seqno']): continue
        runs=[q for q in map(pts,p['items']) if q]
        if p['type'] in ('s','fs'): out+=[l for l in map(LineString,runs) if l.length>=min_pt]
        elif p['type']=='f': out+=[l for l in map(sheet.centreline,sheet.split_subpaths(runs)) if l is not None]
    return out
def run(keep,tag,show=True,extra=()):
    shapes=sheet.lot_sized(sheet.candidate_faces(linework(keep)+edges+curves+list(extra)))
    rows,faces=identify.associate_labels(shapes,labels,table)
    byid={f['candidate_id']:f for f in faces}; out={}; missing=[]
    for r in rows:
        if not r['deal_lot']: continue
        if r['candidate_id'] is None: missing.append(r['lot']); continue
        ring=byid[r['candidate_id']]['geometry']['coordinates'][0]; poly=Polygon([R.project_point(p,reg['coefficients']) for p in ring])
        out[r['lot']]=dict(area=poly.area,plan=r['plan_area_m2'],delta=100*(poly.area/r['plan_area_m2']-1),v=len(ring)-1,valid=poly.is_valid,outside=poly.difference(parcel).area,poly=poly,ring=ring)
    if show:
        w1=[n for n,o in out.items() if abs(o['delta'])>1]; 
        print(f"{tag}: faces {len(shapes)} | recovered {len(out)}/178 | missing {missing} | >1% area {sorted((n,round(out[n]['delta'],2)) for n in w1)} | median verts {sorted(o['v'] for o in out.values())[len(out)//2]} max {max(o['v'] for o in out.values())} | mean |delta| {sum(abs(o['delta']) for o in out.values())/max(1,len(out)):.3f}% | outside>1m2 {[(n,round(o['outside'],2)) for n,o in out.items() if o['outside']>1]}")
    return out
