import os,sys,pickle; sys.path.insert(0,os.environ['SP'])
from dims4 import *
scale=math.hypot(*reg['coefficients'][2:])
def clean(ring,r_m=0.5):
    r=r_m/scale; q=Polygon(ring)
    c=q.buffer(r,join_style=2,mitre_limit=10).buffer(-2*r,join_style=2,mitre_limit=10).buffer(r,join_style=2,mitre_limit=10)
    if c.geom_type!='Polygon': c=max(c.geoms,key=lambda g:g.area)
    return Polygon(c.exterior)
def straight_runs(poly,tol=0.3,min_pt=7.0):
    c=list(poly.simplify(tol).exterior.coords)[:-1]; n=len(c); runs=[]
    for i in range(n):
        a,b=c[i],c[(i+1)%n]; L=math.dist(a,b)
        if L>=min_pt: runs.append((a,b,L))
    return runs
def compare(polys,labels_):
    rows=[]; lab_used=collections.Counter()
    for lot,poly in polys.items():
        for a,b,L in straight_runs(poly):
            d=((b[0]-a[0])/L,(b[1]-a[1])/L); best=None
            for li,lb in enumerate(labels_):
                c=lb['center']; v=(c[0]-a[0],c[1]-a[1]); along=v[0]*d[0]+v[1]*d[1]; perp=abs(v[0]*d[1]-v[1]*d[0])
                if along<-3 or along>L+3 or perp>11: continue
                if abs(lb['u'][0]*d[0]+lb['u'][1]*d[1])<0.96: continue
                if best is None or perp<best[0]: best=(perp,li)
            if best: lab_used[best[1]]+=1; rows.append(dict(lot=lot,printed=labels_[best[1]]['value'],measured=L*scale,diff=L*scale-labels_[best[1]]['value'],at=(a,b),label=best[1]))
    return rows
labs=[dict(center=tuple(L['center']),u=tuple(L['u']),value=L['value']) for L in items]
