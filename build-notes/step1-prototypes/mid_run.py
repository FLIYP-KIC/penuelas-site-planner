import os,sys,pickle,io; sys.path.insert(0,os.environ['SP'])
from streets import *
import rec
from midline import midline
from PIL import Image, ImageDraw
shapes=sheet.lot_sized(sheet.candidate_faces(rec.linework(lambda s:s!=2062 and s<9880)+rec.edges+rec.curves))
rows,faces=rec.identify.associate_labels(shapes,rec.labels,rec.table); byid={f['candidate_id']:f for f in faces}
others=[Polygon(byid[r['candidate_id']]['geometry']['coordinates'][0]) for r in rows if not r['deal_lot'] and r['candidate_id']]
edges=[]
for p in list(polys.values())+others:
    c=list(p.exterior.coords); edges+=[LineString([c[i],c[i+1]]) for i in range(len(c)-1) if c[i]!=c[i+1]]
HALF={'Avenida Valdivieso':6.5,'Calle 1':6.5,'Calle 8':6.5}
new={n:midline(g,edges,HALF.get(n,5.5),scale)[0] for n,g in guides.items()}
long_d=[g for s,g in dashes if g.length>=8]
for n,L in new.items():
    sam=[L.interpolate(i/scale) for i in range(0,int(L.length*scale),2)]; cl=[s.distance(lots_u)*scale for s in sam]
    off=sorted(L.distance(g.interpolate(.5,normalized=True))*scale for g in long_d if L.distance(g.interpolate(.5,normalized=True))*scale<3)
    print(f"{n:20s} length {L.length*scale:6.1f} | clearance min {min(cl):.2f} median {st.median(cl):.2f} | dashes {len(off):3d}, median offset {st.median(off) if off else float('nan'):.2f}, 95th {off[int(.95*(len(off)-1))] if off else float('nan'):.2f} m")
pg=pymupdf.open(sheet.PLAN_PDF)[2]; pg.remove_rotation(); Z=1.5
xs=[v for p in polys.values() for v in (p.bounds[0],p.bounds[2])]; ys=[v for p in polys.values() for v in (p.bounds[1],p.bounds[3])]
x0,x1,y0,y1=min(xs)-30,max(xs)+90,min(ys)-30,max(ys)+160
im=Image.open(io.BytesIO(pg.get_pixmap(matrix=pymupdf.Matrix(Z,Z),clip=pymupdf.Rect(x0,y0,x1,y1),alpha=False).tobytes('png'))).convert('RGB'); d=ImageDraw.Draw(im); Q=lambda q:((q[0]-x0)*Z,(q[1]-y0)*Z)
for n,l in new.items(): d.line([Q(q) for q in l.coords],fill=(0,70,255),width=3)
im.save(os.environ['SP']+'/streets_mid.png')
