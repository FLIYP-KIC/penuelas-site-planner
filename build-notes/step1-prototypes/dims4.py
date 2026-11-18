import os,sys,pickle; sys.path.insert(0,os.environ['SP'])
from dims3 import *
C,_=pickle.load(open(os.environ['SP']+'/clusters.pkl','rb'))
named={'0':[5,13],'1':[6,2],'2':[0],'3':[15,9],'4':[1],'5':[10],'7':[8],'9':[11]}
# split the mixed 6/8 cluster in two
a=(X@C.T).argmax(1); M=X[a==14]; c1=M[(M@M.mean(0)).argmin()]; c2=M[(M@c1).argmin()]; pair=np.array([c1,c2])
for _ in range(15):
    b=(M@pair.T).argmax(1); pair=np.array([M[b==i].mean(0) for i in range(2)]); pair=pair-pair.mean(1,keepdims=True); pair/=np.linalg.norm(pair,axis=1,keepdims=True)
# the 6 has its open area top-right; 8 is symmetric top to bottom
sym=[float(p.reshape(H,W).ravel()@p.reshape(H,W)[::-1,::-1].ravel()) for p in pair]
eight,six=(0,1) if sym[0]>sym[1] else (1,0)
T=[];N=[]
for d,ids in named.items():
    for i in ids: T.append(C[i]);N.append(d)
T+= [pair[six],pair[eight]]; N+=['6','8']; T=np.array(T)
def flip(L): return [raster(ch,L['rot']+180) for ch in L['chars']]
for L in items: L['img180']=flip(L)
def score(imgs,tpl):
    S=tpl@np.array([i.ravel() for i in imgs]).T; return S
def decode(L,tpl,names):
    best=None
    for flipped,imgs in ((False,L['img']),(True,L['img180'])):
        if any(i is None for i in imgs): continue
        S=score(imgs,tpl); txt='';low=1;marg=1
        chars=[] 
        for col in S.T:
            per={}
            for v,n in zip(col,names): per[n]=max(per.get(n,-1),v)
            r=sorted(per.items(),key=lambda kv:-kv[1]); chars.append(r[0][0]); low=min(low,r[0][1]); marg=min(marg,r[0][1]-r[1][1])
        seq=chars[::-1] if flipped else chars
        tot=low+0.02*(not flipped)
        if best is None or tot>best['tot']: best=dict(tot=tot,txt=''.join(seq),low=low,margin=marg,flipped=flipped)
    return best
for rnd in range(4):
    groups_img=collections.defaultdict(list)
    for L in items:
        D=decode(L,T,N)
        if D['low']<.72: continue
        imgs=L['img180'] if D['flipped'] else L['img']; chars=D['txt'][::-1] if D['flipped'] else D['txt']
        for im,ch in zip(imgs,chars): groups_img[ch].append(im.ravel())
    T2=[];N2=[]
    for ch,lst in groups_img.items():
        m=np.mean(lst,0); m-=m.mean(); T2.append(m/np.linalg.norm(m)); N2.append(ch)
    T=np.vstack([np.array(T2)]+[C[[2,13,9]]]); N=N2+['1','0','3']
for L in items:
    D=decode(L,T,N); L.update(D); L['value']=int(D['txt'])/100
