import os,sys; sys.path.insert(0,os.environ['SP'])
from dims import *
from PIL import Image, ImageDraw, ImageChops, ImageFilter
W,H=40,60
def rings_of(p):
    return [r for r in sheet.split_subpaths(runs_of(p)) if len(r)>=3]
def turn(pt,c,s): return (pt[0]*c-pt[1]*s, pt[0]*s+pt[1]*c)
def raster(parts,rot):
    th=math.radians(rot); c,s=math.cos(th),math.sin(th)
    rings=[[turn(q,c,s) for q in r] for p in parts for r in rings_of(p)]
    if not rings: return None
    xs=[q[0] for r in rings for q in r]; ys=[q[1] for r in rings for q in r]
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys); h=y1-y0
    if h<=0: return None
    k=(H-10)/h; ox=W/2-k*(x0+x1)/2; oy=H/2-k*(y0+y1)/2
    im=Image.new('1',(W*3,H*3),0)
    for r in rings:
        m=Image.new('1',(W*3,H*3),0); ImageDraw.Draw(m).polygon([(3*(ox+k*a),3*(oy+k*b)) for a,b in r],fill=1); im=ImageChops.logical_xor(im,m)
    a=np.asarray(im.convert('L').resize((W,H),Image.BOX).filter(ImageFilter.GaussianBlur(1.6)),dtype=float); a=a-a.mean(); n=np.linalg.norm(a)
    return a/n if n else None
def layout(group):
    big=max(g['size'] for g in group)
    dots=[g for g in group if g['size']<0.34*big]; parts=[g for g in group if g['size']>=0.34*big]
    if len(dots)!=1 or not 3<=len(parts)<=8: return None
    C=np.array([g['c'] for g in parts]); C0=C-C.mean(0); u=np.linalg.svd(C0)[2][0]
    if np.abs(C0@np.array([-u[1],u[0]])).max()>1.6: return None
    if u[0]<-0.05 or (abs(u[0])<=0.05 and u[1]>0): u=-u
    rot=-math.degrees(math.atan2(u[1],u[0])); th=math.radians(rot); c,s=math.cos(th),math.sin(th)
    span=[]
    for g in parts:
        xs=[turn(q,c,s)[0] for r in rings_of(g['p']) for q in r]; span.append((min(xs),max(xs),g))
    span.sort(key=lambda t:t[0]); chars=[]
    for lo,hi,g in span:
        if chars and min(hi,chars[-1][1])-max(lo,chars[-1][0])>0.35*min(hi-lo,chars[-1][1]-chars[-1][0]): chars[-1]=[min(lo,chars[-1][0]),max(hi,chars[-1][1]),chars[-1][2]+[g]]
        else: chars.append([lo,hi,[g]])
    dx=np.mean([turn(q,c,s)[0] for r in rings_of(dots[0]['p']) for q in r]) if rings_of(dots[0]['p']) else None
    if dx is None: return None
    after=sum(ch[0]>dx for ch in chars)
    return dict(chars=[[g['p'] for g in ch[2]] for ch in chars],rot=rot,after=after,u=u,center=C.mean(0),n=len(chars))
items=[]
for v in groups.values():
    if len(v)>9: continue
    L=layout(v)
    if L and L['after']==2 and 3<=L['n']<=4:
        L['img']=[raster(ch,L['rot']) for ch in L['chars']]
        if all(i is not None for i in L['img']): items.append(L)
seed={d:raster([paths[t['seqno']]],0) for d,t in templates['templates'].items()}
all_img=[i for L in items for i in L['img']]; X=np.array([i.ravel() for i in all_img])
keys=sorted(seed); T=np.array([seed[k].ravel() for k in keys])
for it in range(8):
    a=(X@T.T).argmax(1); T=np.array([X[a==i].mean(0) if (a==i).any() else T[i] for i in range(10)]); T=(T-T.mean(1,keepdims=True)); T/=np.linalg.norm(T,axis=1,keepdims=True)
learned=T
def read(L):
    txt='';lo=1;mg=1
    for im in L['img']:
        s=learned@im.ravel(); o=np.argsort(s)[::-1]; txt+=keys[o[0]]; lo=min(lo,s[o[0]]); mg=min(mg,s[o[0]]-s[o[1]])
    return txt,lo,mg
