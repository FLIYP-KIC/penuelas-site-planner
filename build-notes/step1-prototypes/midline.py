import math
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from shapely.strtree import STRtree
STEP_M=2.0; RAY_M=12.0; MIN_ROW_M=8.0; MAX_ROW_M=16.0; ONE_SIDE_LIMIT_M=9.0
def _hit(origin,direction,reach,tree,edges):
    ray=LineString([origin,(origin[0]+direction[0]*reach,origin[1]+direction[1]*reach)])
    best=None
    for i in tree.query(ray):
        x=ray.intersection(edges[i])
        if x.is_empty: continue
        d=Point(origin).distance(x)
        if best is None or d<best: best=d
    return best
def midline(guide,edges,half_width_m,m_per_pt,iterations=4):
    """Move a rough street trace to the middle of the right-of-way between lot frontages."""
    tree=STRtree(edges); line=guide; step=STEP_M/m_per_pt; reach=RAY_M/m_per_pt
    for _ in range(iterations):
        n=max(2,int(line.length/step)); pts=[]; solved=[]
        for i in range(n+1):
            s=line.length*i/n; p=line.interpolate(s); a=line.interpolate(max(0,s-step)); b=line.interpolate(min(line.length,s+step))
            L=math.hypot(b.x-a.x,b.y-a.y) or 1; u=(-(b.y-a.y)/L,(b.x-a.x)/L); o=(p.x,p.y)
            l=_hit(o,u,reach,tree,edges); r=_hit(o,(-u[0],-u[1]),reach,tree,edges)
            lm,rm=None if l is None else l*m_per_pt,None if r is None else r*m_per_pt
            if lm is not None and rm is not None and MIN_ROW_M<=lm+rm<=MAX_ROW_M: shift=(l-r)/2
            else:
                near=[(v,sg) for v,sg in ((lm,1),(rm,-1)) if v is not None and v<=ONE_SIDE_LIMIT_M]
                shift=None if not near else min(near)[1]*(min(near)[0]-half_width_m)/m_per_pt
            pts.append(o); solved.append(None if shift is None else (o[0]+u[0]*shift,o[1]+u[1]*shift))
        known=[i for i,v in enumerate(solved) if v is not None]
        if not known: return line,0.0
        out=[]
        for i,v in enumerate(solved):
            if v is not None: out.append(v); continue
            lo=[k for k in known if k<i]; hi=[k for k in known if k>i]
            dl=(solved[lo[-1]][0]-pts[lo[-1]][0],solved[lo[-1]][1]-pts[lo[-1]][1]) if lo else None
            dh=(solved[hi[0]][0]-pts[hi[0]][0],solved[hi[0]][1]-pts[hi[0]][1]) if hi else None
            if dl and dh: t=(i-lo[-1])/(hi[0]-lo[-1]); d=(dl[0]+(dh[0]-dl[0])*t,dl[1]+(dh[1]-dl[1])*t)
            else: d=dl or dh
            out.append((pts[i][0]+d[0],pts[i][1]+d[1]))
        w=2; smooth=[]
        for i in range(len(out)):
            lo,hi=max(0,i-w),min(len(out),i+w+1); xs=sorted(p[0] for p in out[lo:hi]); ys=sorted(p[1] for p in out[lo:hi]); smooth.append((sum(p[0] for p in out[lo:hi])/(hi-lo),sum(p[1] for p in out[lo:hi])/(hi-lo)))
        smooth[0],smooth[-1]=out[0],out[-1]
        line=LineString(smooth)
    return line,len(known)/(n+1)
