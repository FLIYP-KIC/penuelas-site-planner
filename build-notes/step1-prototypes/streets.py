import os,sys,pickle,io,math,json,collections,statistics as st; sys.path.insert(0,'scripts'); sys.path.insert(0,os.environ['SP'])
import register_sheet_lots as R, extract_sheet_lots as sheet, pymupdf
from shapely.geometry import LineString, Point, Polygon, MultiLineString
from shapely.ops import unary_union, nearest_points
from pyproj import Transformer
data=json.load(open('src/data/registered_candidates.json')); co=data['registration']['coefficients']; tx,ty,a,b=co; det=a*a+b*b; scale=math.hypot(a,b)
T=Transformer.from_crs('EPSG:4326','EPSG:32161',always_xy=True)
def to_sheet(lat,lon):
    E,N=T.transform(lon,lat); dE,dN=E-tx,N-ty; return ((a*dE+b*dN)/det,(b*dE-a*dN)/det)
polys=pickle.load(open(os.environ['SP']+'/polys.pkl','rb')); lots_u=unary_union(list(polys.values()))
dashes=pickle.load(open(os.environ['SP']+'/dashes.pkl','rb'))
guides={f['name']:LineString([to_sheet(*p) for p in f['coordinates']]) for f in data['features'] if f['kind']=='street'}
M=1/scale   # points per metre
def direction(line,at):
    p=line.interpolate(max(0,at-3)); q=line.interpolate(min(line.length,at+3)); d=math.hypot(q.x-p.x,q.y-p.y) or 1; return ((q.x-p.x)/d,(q.y-p.y)/d)
def trace(name,guide):
    rows=[]
    for s,g in dashes:
        if g.length<5: continue
        m=g.interpolate(.5,normalized=True); d=guide.distance(m)
        if d>9*M: continue
        at=guide.project(m); u=direction(guide,at); c=list(g.coords); v=(c[-1][0]-c[0][0],c[-1][1]-c[0][1]); L=math.hypot(*v) or 1; dot=(v[0]*u[0]+v[1]*u[1])/L
        if abs(dot)<math.cos(math.radians(40)): continue
        n=(-u[1],u[0]); side=(m.x-guide.interpolate(at).x)*n[0]+(m.y-guide.interpolate(at).y)*n[1]
        rows.append(dict(s=s,g=g,at=at,off=side,c=c if dot>0 else c[::-1]))
    rows.sort(key=lambda r:r['at'])
    keep=[]
    for r in rows:
        near=[q['off'] for q in rows if abs(q['at']-r['at'])<=35*M]
        if abs(r['off']-st.median(near))<=2.2*M: keep.append(r)
    pts=[]
    for r in keep:
        for q in r['c']:
            if not pts or guide.project(Point(q))>=guide.project(Point(pts[-1]))-.5: pts.append(q)
    return keep,pts
