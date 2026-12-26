"""beacon_tops.py [write]: red aviation lamps (lights.npy kind 6, power 900) stand on the real top of their own building: highest point of the mesh inside the footprint for models and photo tiles,
roof height at a point inside the footprint for all others. Models lower than 100 m there: lamp off (power and colour 0, row stays, so that tiles and copies keep their order)."""
import sys,os,numpy as np,shapely; sys.path.insert(0,'/home/user/prd-atlas/src/lumen'); import sign_walls as W
from scipy.spatial import cKDTree
t=lambda x,y:((y+120000)//2000)*143+(x+150000)//2000   # tiles of lights_tiles.npy: a lamp stays in its own
L=np.load(W.D+'lights.npy'); k=np.flatnonzero((L['kind']==6)&(L['power']==900)); p=np.c_[L['x'][k],L['y'][k]].astype(float); B=W.B; big=np.flatnonzero(np.asarray(B['h'])>150)
d,i=cKDTree(np.c_[(B['x0'][big]+B['x1'][big])/2,(B['y0'][big]+B['y1'][big])/2]).query(p); b=big[i]; assert d.max()<1; lm=B['lm'][b].astype(int); q=np.full((len(k),3),np.nan); fl=np.zeros(len(k),int)
for m in np.unique(lm):
    T=W.mesh(m).reshape(-1,3) if m in W.ENT and os.path.exists(W.A+'data/models/'+W.ENT[m]['slug']+'.npz') else None
    for j in np.flatnonzero(lm==m):
        P=W.poly(b[j]); g=W.zb(b[j]); z=float(L['z'][k[j]])
        if T is not None:
            x0,y0,x1,y1=P.bounds; c=T[(T[:,0]>x0-2)&(T[:,0]<x1+2)&(T[:,1]>y0-2)&(T[:,1]<y1+2)]; c=c[shapely.contains_xy(P.buffer(2),c[:,0],c[:,1])]; c=T if not len(c) and 'tile' not in W.ENT[m]['slug'] else c
            if len(c) and c[:,2].max()-g>=100: u=c[t(c[:,0],c[:,1])==t(*p[j])]; v=u[u[:,2].argmax()] if len(u) and u[:,2].max()>c[:,2].max()-8 else c[c[:,2].argmax()]; q[j]=v+[0,0,1.]; fl[j]=2 if np.linalg.norm(q[j]-[*p[j],z])>3 else 0
            elif m>3000: q[j]=[*p[j],z]
            else: fl[j]=3; print('off',W.ENT[m]['slug'],'table',round(float(B['h'][b[j]])),'mesh',None if not len(c) else round(float(c[:,2].max()-g)))
        elif not P.buffer(.3).contains(shapely.Point(p[j])): c=shapely.get_coordinates(shapely.maximum_inscribed_circle(P))[0]; q[j]=[*c,z]; fl[j]=1
rg=W.region(p[:,0],p[:,1]); print('region: ok, moved onto the footprint, moved to the top of the mesh, off'); print(np.array([[((rg==r)&(fl==f)).sum() for f in range(4)] for r in range(3)]))
mv=(fl==1)|(fl==2); X=mv&(t(*p.T)!=t(*q[:,:2].T)); print('across a tile border',X.sum(),[(int(b[j]),W.ENT[lm[j]]['slug'] if lm[j] in W.ENT else '',np.round(q[j]-[*p[j],float(L['z'][k[j]])],1)) for j in np.flatnonzero(X)],'shift p50 p90 max',np.percentile(np.linalg.norm(q[mv,:2]-p[mv],axis=1),[50,90,100]).round(1))
if sys.argv[1:]==['write']:
    s=W.A+'data/staging_edge/lights.npy'; M=np.load(s); assert (M[:len(L)]==L).all()
    for a in(L,M):
        for c,n in enumerate('xyz'): a[n][k[mv]]=q[mv,c]
        for n in('r','g','b','power'): a[n][k[fl==3]]=0
    for f,a in((W.D+'lights.npy',L),(s,M)): np.save(f+'.new.npy',a); os.replace(f+'.new.npy',f)
    np.save(W.D+'lights_changed_walls.npy',np.array([(x,y) for x,y in zip(k[fl>0],fl[fl>0])],[('row','i4'),('action','u1')])); print('written')
