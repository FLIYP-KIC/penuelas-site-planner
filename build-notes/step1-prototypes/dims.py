import os,sys,math,json,collections; sys.path.insert(0,os.environ['SP'])
from rec import *
import numpy as np
from shapely.geometry import MultiLineString
from shapely.affinity import rotate, translate, scale
used={d['path_seqno'] for l in labels for d in l['digits']}
def runs_of(p):
    out=[]
    for it in p['items']:
        if it[0]=='l': out.append([tuple(it[1]),tuple(it[2])])
        elif it[0]=='c': out.append(sheet.flatten_curve(*[tuple(q) for q in it[1:5]],steps=8))
    return out
def outline(p,deg=0):
    s=MultiLineString(sheet.split_subpaths(runs_of(p)))
    if deg: s=rotate(s,deg,origin=(0,0))
    x0,y0,x1,y1=s.bounds; h=y1-y0
    if h<=0: return None
    return scale(translate(s,-(x0+x1)/2,-(y0+y1)/2),xfact=1/h,yfact=1/h,origin=(0,0))
tmpl={d:identify.glyph_outline(paths[t['seqno']]) for d,t in templates['templates'].items()}
gl=[]
for p in drawings:
    if p['type']!='f' or p['seqno'] in used: continue
    r=p['rect']; s=max(r.width,r.height)
    if not (0.25<=s<=8.5): continue
    if any(i[0] not in 'lc' for i in p['items']): continue
    gl.append(dict(p=p,c=((r.x0+r.x1)/2,(r.y0+r.y1)/2),size=s,seq=p['seqno']))
print('glyph candidates',len(gl))
xy=np.array([g['c'] for g in gl]); parent=list(range(len(gl)))
def find(i):
    while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
    return i
for i in range(len(gl)):
    d=np.hypot(*(xy[i+1:]-xy[i]).T) if i+1<len(gl) else []
    for j in np.nonzero(np.array(d)<6.2)[0]: parent[find(i)]=find(int(j)+i+1)
groups=collections.defaultdict(list)
for i in range(len(gl)): groups[find(i)].append(gl[i])
