"""visible_signs.py VIEW WIDTH: names and boards of the scene that are really seen (not hidden), largest first, with their source."""
import os; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; KD=A+'data/tmp_views/check/'; os.makedirs(KD,exist_ok=True)
import json,numpy as np,sys
sys.path[:0]=[A+'src/common',A+'src/views']; from proj import ll2xy; import mood; from scipy.spatial import cKDTree; import pyarrow.parquet as pq
N_,W_=sys.argv[1:3]; S=A+f'data/tmp_views/{N_}_{W_}'; J=json.load(open(S+'/scene.json')); c=J['cam']; o,r,u,f=(np.array(c[k],float) for k in 'pruf'); W,H,t=c['w'],c['h'],c['t']; V=mood.cam(N_); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o[0],y-o[1]])
def P(C): d=np.asarray(C,float)-o; z=d@f; q=W/(2*t)/np.maximum(z,1); return W*c['cx']+(d@r)*q,H*c['cy']-(d@u)*q,z,q
dt=np.dtype([('c','f4',3),('u','f4',3),('v','f4',3),('n','f4',3),('r','f4',4),('be','f4',3),('fe','f4',3),('bc','f4',3),('fc','f4',3),('fl','u4'),('k','u4')]); s=np.fromfile(S+'/signs.bin',dt); X,Y,z,g=P(s['c']); w=np.linalg.norm(s['u'],axis=1)*2*g; h=np.linalg.norm(s['v'],axis=1)*2*g; l=np.maximum(s['be'],s['fe']).max(1); m=np.nonzero((z>1)&(X>-60)&(X<W+60)&(Y>-20)&(Y<H+20)&(np.maximum(w,h)>12)&(l>0)&(s['fl']&256==0))[0]; print(len(m))
T=np.memmap(S+'/tri.bin','f4','r').reshape(-1,3,3); K_=np.fromfile(S+'/tinfo.bin','u4')>>28
Q=[]; 
for i in m:
    for a in(-.7,0,.7): Q.append(s['c'][i]+a*s['u'][i]+s['n'][i]*.4)
Q=np.array(Q,float); D=Q-o; L=np.linalg.norm(D,axis=1); D/=L[:,None]; hid=np.zeros(len(Q),bool); px=np.c_[P(Q)[0],P(Q)[1]]
tr=cKDTree(px)
for k in range(0,len(T),1000000):
    q=np.asarray(T[k:k+1000000],'f8'); A=P(q.reshape(-1,3)); ax,ay,az=(v.reshape(-1,3) for v in A[:3]); ok=np.nonzero(az.min(1)>1)[0]; ce=np.c_[(ax.min(1)+ax.max(1))/2,(ay.min(1)+ay.max(1))/2]; ra=np.hypot(np.ptp(ax,axis=1),np.ptp(ay,axis=1))/2+1
    ok=ok[tr.query(ce[ok])[0]<ra[ok]]; 
    for lo,li in zip(ok,tr.query_ball_point(ce[ok],ra[ok])):
        tq=q[lo]; e1,e2=tq[1]-tq[0],tq[2]-tq[0]; n=np.cross(e1,e2)
        for j in li:
            d=D[j]; hh=np.cross(d,e2); D_=e1@hh
            if abs(D_)<1e-9: continue
            sv=o-tq[0]; a=sv@hh/D_; gg=np.cross(sv,e1); b=gg@d/D_; ll=(e2@gg)/D_
            if a>=0 and b>=0 and a+b<=1 and .5<ll<L[j]-.8: hid[j]=True
hid=hid.reshape(-1,3); face=(s['n'][m]*(s['c'][m]-o)).sum(1)<0
Dd=A+'data/derived/'; G=np.load(Dd+'signs.npy',mmap_mode='r'); txt=pq.read_table(Dd+'signs.parquet').to_pydict(); gt=cKDTree(np.c_[np.asarray(G['x'])-O[0],np.asarray(G['y'])-O[1]]); e,jj=gt.query(s['c'][:,:2])
R=[]
for a,i in enumerate(m):
    v=3-hid[a].sum()
    if v and (face[a] or s['fl'][i]&9): q=G[jj[i]]; ti=int(q['tid']) if e[i]<1.5 else -1; R.append((w[i]*h[i],i,int(X[i]),int(Y[i]),int(w[i]),int(h[i]),int(z[i]),int(v),bool(face[a]),int(s['k'][i]),int(q['bld']),(txt['zh'][ti] or txt['en'][ti]) if ti>=0 else '-',txt['src'][ti] if ti>=0 else ''))
R.sort(key=lambda v:-v[0]); print(len(R),'visible'); json.dump([[*map(str,v)] for v in R],open(KD+'visible_signs.json','w'))
for v in R[:45]: print(v[1:])
from collections import Counter; C=Counter((v[10],v[11]) for v in R if v[11]!='-'); print([k for k,n in C.items() if n>1])
