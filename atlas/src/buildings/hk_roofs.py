"""OSM roof tags conflated to the official Hong Kong outlines (pack roofs.hk of the user's project, see docs/hktwin.md) -> roof, roofh, rdir of bld_items / bld_attr. Idempotent; run after build.py merge."""
import sys,os,numpy as np,shapely
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/ground',A+'/src/common']; from hktwin_dec import *; from hkstreet import xy,turnxy; D=A+'/data/derived/'
def save(n,v):
    with open(D+n+'.tmp','wb') as f: np.save(f,v)
    os.replace(D+n+'.tmp',D+n)
I=np.load(D+'bld_items.npy'); T=np.load(D+'bld_attr.npy'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); V=np.load(D+'bld_verts.npy',mmap_mode='r')
Q=[(r[2],r[5],r[8]) for r in features('roofs') if r[1]==80 and r[2]>0]; c=xy(np.array([q[2][1][[0,2]] for q in Q])); ax=np.array([np.arctan2(-q[2][2][2],q[2][2][0]) for q in Q]); az=(90-turnxy(np.array([q[2][1][[0,2]] for q in Q]),ax))%180; ar=np.array([q[2][1][1]*q[2][2][1] for q in Q])
k=np.nonzero((I['x1']>c[:,0].min())&(I['x0']<c[:,0].max())&(I['y1']>c[:,1].min())&(I['y0']<c[:,1].max())&(I['lm']==0))[0]; bx=shapely.STRtree(shapely.box(I['x0'][k],I['y0'][k],I['x1'][k],I['y1'][k])); a,b=bx.query(shapely.points(c),predicate='intersects'); best={}
for i,j in zip(a,k[b]):
    s,n=R[I['ring0'][j]]; g=shapely.Polygon(V[s:s+n]); r=shapely.minimum_rotated_rectangle(g).area/max(ar[i],1)
    if g.distance(shapely.Point(c[i]))<1 and .7<r<1.43 and (i not in best or abs(np.log(r))<best[i][0]): best[i]=(abs(np.log(r)),j)
M={1:0,2:1,5:2,6:3,7:4}; n=dict.fromkeys(range(5),0); ch=0
for i,(_,j) in best.items():
    s,rise,_p=Q[i]
    if s not in M: continue
    m=M[s]; ch+=int(I['roof'][j]!=m); I['roof'][j]=m; I['roofh'][j]=min(rise,I['h'][j]*.6) if m else 0; n[m]+=1
    if m: T['rdir'][j]=int(round(az[i]))%360
save('bld_items.npy',I); save('bld_attr.npy',T); print('tagged roofs',len(Q),'matched',len(best),'set by kind flat gable hip pyramid dome',list(n.values()),'changed',ch)
