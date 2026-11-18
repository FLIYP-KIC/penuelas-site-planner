import os,sys,pickle; sys.path.insert(0,os.environ['SP'])
from cmp import *
TURN=30
def segments(poly,tol=0.3):
    """Boundary split into straight runs and curves, with whether each straight end is a true corner."""
    c=list(poly.simplify(tol).exterior.coords)[:-1]; n=len(c)
    L=[math.dist(c[i],c[(i+1)%n]) for i in range(n)]
    ang=[math.atan2(c[(i+1)%n][1]-c[i][1],c[(i+1)%n][0]-c[i][0]) for i in range(n)]
    def turn(i):
        d=abs((ang[i]-ang[i-1]+math.pi)%(2*math.pi)-math.pi); return math.degrees(d)
    straight=[L[i]>=7 for i in range(n)]
    runs=[];curves=[]
    for i in range(n):
        if straight[i]:
            s_corner=turn(i)>=TURN or (straight[i-1] and turn(i)>=8); e_corner=turn((i+1)%n)>=TURN or (straight[(i+1)%n] and turn((i+1)%n)>=8)
            runs.append(dict(a=c[i],b=c[(i+1)%n],L=L[i],corners=(s_corner and e_corner)))
    # curves: maximal chains of short chords
    i=0;seen=0
    start=next((k for k in range(n) if straight[k]),None)
    if start is not None:
        k=start+1;cur=[]
        for _ in range(n):
            j=k%n
            if straight[j]:
                if len(cur)>=2: curves.append(cur)
                cur=[]
            else: cur.append(j)
            k+=1
        if len(cur)>=2: curves.append(cur)
    cv=[]
    for chain in curves:
        pts=[c[j] for j in chain]+[c[(chain[-1]+1)%n]]; ln=sum(L[j] for j in chain)
        if ln>=8: cv.append(dict(points=pts,L=ln))
    return runs,cv
def compare3(polys,labels_):
    rows=[]
    for lot,poly in polys.items():
        runs,cvs=segments(poly)
        for r in runs:
            a,b,LL=r['a'],r['b'],r['L']; d=((b[0]-a[0])/LL,(b[1]-a[1])/LL); M=LL*scale; cand=[]
            for lb in labels_:
                c=lb['center']; v=(c[0]-a[0],c[1]-a[1]); al=v[0]*d[0]+v[1]*d[1]; pr=abs(v[0]*d[1]-v[1]*d[0])
                if -3<=al<=LL+3 and pr<=11 and abs(lb['u'][0]*d[0]+lb['u'][1]*d[1])>=.96: cand.append(lb['value'])
            p=min(cand,key=lambda v:abs(v-M)) if cand else None
            if len(cand)>1 and abs(sum(cand)-M)<abs(p-M): p=sum(cand)
            rows.append(dict(lot=lot,kind='corner' if r['corners'] else 'tangent',printed=p,measured=M,diff=None if p is None else M-p,cands=cand))
        for cv in cvs:
            M=cv['L']*scale; line=LineString(cv['points']); cand=[lb['value'] for lb in labels_ if line.distance(Point(lb['center']))<=13]
            p=min(cand,key=lambda v:abs(v-M)) if cand else None
            rows.append(dict(lot=lot,kind='curve',printed=p,measured=M,diff=None if p is None else M-p,cands=cand))
    return rows
def report(rows,tag=''):
    for k,tol in (('corner',.15),('tangent',1.0),('curve',.5)):
        R_=[r for r in rows if r['kind']==k]; M=[r for r in R_ if r['diff'] is not None]; d=sorted(abs(r['diff']) for r in M)
        print(f"{tag} {k}: {len(R_)} edges, {len(M)} with a printed label, within {tol} m: {sum(v<=tol for v in d)}, median {d[len(d)//2]:.3f}, p95 {d[int(.95*(len(d)-1))]:.2f}, max {d[-1]:.2f}")
