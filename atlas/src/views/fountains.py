"""fountains.py: finer copies of the Wynn models for the perspective views (data/derived/views_models/<slug>.npz); the map keeps its models.
The fountain jets of the performance lakes, solid cones in the map model, become columns of drops: a dense core that opens upwards and frays, and a thinner veil that falls back around it. Places, number and heights are those of the map model (rule, q 3)."""
import os,sys,numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/'; JET=np.array([(232,245,248),(223,240,244)])
def main(s):
    z=np.load(A+'data/models/'+s+'.npz'); f,c,m,e,v=z['f'],z['c'],z['m'],z['e'],z['v'].astype(float); k=(m==3)&(np.abs(c[:,None].astype(int)-JET[None]).max(2)<2).any(1); fj=f[k]
    _,iv=np.unique(np.round(v,2),axis=0,return_inverse=True); iv=iv.ravel(); g=iv[fj]; n=iv.max()+1; _,lb=connected_components(coo_matrix((np.ones(2*len(g)),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,2]])),shape=(n,n)),directed=False); lf=lb[g[:,0]]
    P=[]
    for l in np.unique(lf): q=v[fj[lf==l]].reshape(-1,3); a,b=q.min(0),q.max(0); P.append([*(a[:2]+b[:2])/2,a[2],b[2],(b-a)[:2].max()/2])
    P=np.array(P); u=[]  # parts of one jet (foot ring and column) stand on one another
    for p in P[np.argsort(P[:,2]-P[:,3])]:
        for q in u:
            if np.hypot(q[0]-p[0],q[1]-p[1])<.8: q[2]=min(q[2],p[2]); q[3]=max(q[3],p[3]); break
        else: u.append(p.copy())
    rng=np.random.default_rng(5); em=e[k].astype(float).max(0); T=[v[f[~k]]]; C=[c[~k]]; M=[m[~k]]; E=[e[~k]]
    for x,y,z0,z1,_ in u:
        h=z1-z0; H=h*rng.uniform(.94,1.08)
        n1,n2,n3=int(150*h),int(55*h),260
        t1=rng.power(.85,n1); r1=(.09+.42*t1**1.7)*np.abs(rng.normal(0,.62,n1)); r1[t1>.86]*=rng.uniform(1,1.7,(t1>.86).sum())      # core
        t2=1-rng.power(1.5,n2); r2=(.30+.75*(1-t2)**.6)*np.sqrt(rng.random(n2))                                                     # falling veil
        t3=np.abs(rng.normal(0,.012,n3)); r3=1.25*np.sqrt(rng.random(n3))                                                          # splash on the water
        t=np.r_[t1,t2,t3]; r=np.r_[r1,r2,r3]; w=rng.uniform(0,2*np.pi,len(t)); sway=np.r_[t1,t2,t3]**2*rng.normal(0,.18); p=np.c_[x+r*np.cos(w)+sway,y+r*np.sin(w),z0+.03+t*H]
        sz=np.r_[rng.uniform(.05,.17,n1)*(1.15-.5*t1),rng.uniform(.03,.08,n2),rng.uniform(.04,.10,n3)]
        a=rng.normal(size=(len(t),3)); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,rng.normal(size=(len(t),3))); b/=np.linalg.norm(b,axis=1)[:,None]
        T.append(np.stack([p+a*sz[:,None],p-a*sz[:,None]*.5+b*sz[:,None]*.87,p-a*sz[:,None]*.5-b*sz[:,None]*.87],1)); q=rng.uniform(.93,1,len(t)); C.append((np.array([236,243,246])[None]*q[:,None]).astype('u1')); M.append(np.zeros(len(t),m.dtype)); E.append((em[None]*(.16+.62*np.exp(-t*2.6))[:,None]*rng.uniform(.6,1.2,len(t))[:,None]).astype(e.dtype))
    T=np.concatenate(T).astype('f4'); v2,iv=np.unique(T.reshape(-1,3),axis=0,return_inverse=True); o=A+'data/derived/views_models/'+s+'.npz'; np.savez_compressed(o+'.tmp.npz',v=v2,f=iv.ravel().reshape(-1,3).astype('i4'),c=np.concatenate(C),m=np.concatenate(M),e=np.concatenate(E)); os.replace(o+'.tmp.npz',o)
    print(s,'jets',len(u),'heights',np.round(np.percentile([q[3]-q[2] for q in u],[0,50,100]),1),'light',em,'triangles',len(T))
if __name__=='__main__': [main(s) for s in (sys.argv[1:] or ['mo_wynn_macau','mo_wynn_palace'])]
