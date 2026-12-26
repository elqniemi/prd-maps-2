"""model_light_check.py slug…: do the light parts of a landmark model hang on it? Faces that touch (corners closer than 5 cm) form a part; reported are lit parts whose points
(every ~1 m) are more than 1 m away from every other part of the model. Lit walls and lattices that carry themselves belong to the largest part."""
import sys,os,numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A='/home/user/prd-atlas/data/'; rn=np.random.default_rng(1)
def pts(t,step,cap):
    a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; k=min(1.,cap/max(a.sum()/step**2,1)); n=rn.poisson(a/step**2*k)+1; i=np.repeat(np.arange(len(t)),n); u=rn.random((len(i),2)); f=u.sum(1)>1; u[f]=1-u[f]; return np.r_[t[i,0]+(t[i,1]-t[i,0])*u[:,:1]+(t[i,2]-t[i,0])*u[:,1:],t.reshape(-1,3)],np.r_[i,np.repeat(np.arange(len(t)),3)]
for s in sys.argv[1:]:
    p=A+'derived/views_models/'+s+'.npz'; p=p if os.path.exists(p) else A+'models/'+s+'.npz'
    if not os.path.exists(p): print(s,'no model'); continue
    z=np.load(p); t=z['v'].astype('f8')[z['f']]; e=z['e'] if 'e' in z.files and len(z['e'])==len(t) else np.zeros((len(t),3)); l=e.max(1)>0; _,iv=np.unique(np.round(t.reshape(-1,3)/.05).astype(np.int64),axis=0,return_inverse=True); iv=iv.ravel().reshape(-1,3); n=iv.max()+1
    lb=connected_components(coo_matrix((np.ones(2*len(iv)),(np.r_[iv[:,0],iv[:,1]],np.r_[iv[:,1],iv[:,2]])),(n,n)),directed=False)[1][iv[:,0]]; P,i=pts(t,.8,1200000); L=lb[i]; T=cKDTree(P); bad=[]; far=0.; lit=np.unique(lb[l])
    big=np.bincount(lb,np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2).argmax()
    for c in lit:
        if c==big: continue
        q=P[L==c]; q=q[rn.permutation(len(q))[:60]]; r=1.; near=T.query_ball_point(q,r); ok=any((L[h]!=c).any() for h in near)
        if not ok: d,j=T.query(q[:1],k=min(4000,len(P))); o=L[j[0]]!=c; g=float(d[0][o].min()) if o.any() else 99.; bad.append((g,q.mean(0).round(1).tolist(),int((lb==c).sum())))
    print('%-22s light parts %5d, hanging in the air %d'%(s,len(lit),len(bad)),sorted(bad,reverse=True)[:4])
