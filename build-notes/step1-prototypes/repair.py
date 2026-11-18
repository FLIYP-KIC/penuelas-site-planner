import math
from shapely.geometry import Polygon
MIN_RUN=7.0  # pt, about 2.5 m
def _dir(a,b):
    L=math.dist(a,b); return ((b[0]-a[0])/L,(b[1]-a[1])/L)
def _signed(u,v): return math.degrees(math.atan2(u[0]*v[1]-u[1]*v[0],u[0]*v[0]+u[1]*v[1]))
def _intersect(p,u,q,v):
    d=u[0]*v[1]-u[1]*v[0]
    if abs(d)<1e-9: return None
    t=((q[0]-p[0])*v[1]-(q[1]-p[1])*v[0])/d
    return (p[0]+u[0]*t,p[1]+u[1]*t)
def is_smooth(chain):
    """True when a chain of points turns steadily one way, as a drawn arc does."""
    if len(chain)<4: return False
    turns=[_signed(_dir(chain[i-1],chain[i]),_dir(chain[i],chain[i+1])) for i in range(1,len(chain)-1)]
    big=[t for t in turns if abs(t)>.5]
    return bool(big) and all(t*big[0]>0 for t in big) and max(abs(t) for t in big)<=32
def hull_path(chain,ccw):
    """The chain with inward marks removed: its convex hull walked from first point to last."""
    from shapely.geometry import MultiPoint
    h=MultiPoint(chain).convex_hull
    if h.geom_type!='Polygon': return chain
    ring=list(h.exterior.coords)[:-1]
    if not h.exterior.is_ccw==ccw: ring=ring[::-1]
    if chain[0] not in ring or chain[-1] not in ring: return chain
    i=ring.index(chain[0]); ring=ring[i:]+ring[:i]; return ring[:ring.index(chain[-1])+1]
def repair(poly,m_per_pt,tol=0.3,reach_m=4.0,sharp_m=0.95):
    full=list(poly.exterior.coords)[:-1]
    orient=1 if poly.exterior.is_ccw else -1
    c=list(poly.simplify(tol).exterior.coords)[:-1]; n=len(c)
    runs=[i for i in range(n) if math.dist(c[i],c[(i+1)%n])>=MIN_RUN]
    if len(runs)<3: return poly,0
    index={pt:i for i,pt in enumerate(full)}
    out=[];fixes=0
    for k,i in enumerate(runs):
        j=runs[(k+1)%len(runs)]
        p,q=c[(i+1)%n],c[j]              # end of this run, start of the next
        a=c[i]; b=c[(j+1)%n]; u,v=_dir(a,p),_dir(q,b)
        out.append(a if not out or out[-1]!=a else None); out=[o for o in out if o is not None]
        if p==q: out.append(p); continue
        ip,iq=index.get(p),index.get(q); chain=[]
        if ip is not None and iq is not None:
            m=ip
            while True:
                chain.append(full[m])
                if m==iq: break
                m=(m+1)%len(full)
        turn=_signed(u,v); reach=reach_m/m_per_pt; sharp=sharp_m/m_per_pt
        if is_smooth(chain):
            out+=chain; continue
        if abs(turn)<8:
            out+=[p,q]; fixes+=1; continue
        x=_intersect(p,u,q,v)
        if x is None or math.dist(x,p)>reach or math.dist(x,q)>reach:
            out+=chain or [p,q]; continue
        near=min((math.dist(x,c_) for c_ in (chain or [p,q])),default=reach)
        tp,tq=math.dist(x,p),math.dist(x,q); lopsided=min(tp,tq)<0.4*max(tp,tq)
        if near<=.5/m_per_pt or (near<=sharp and lopsided):
            out.append(x); fixes+=1
        elif turn*orient>0 and chain:
            path=hull_path(chain,orient>0); out+=path; fixes+=path!=chain
        else:
            out+=chain or [p,q]
    res=Polygon(out)
    return (res,fixes) if res.is_valid else (poly,0)
