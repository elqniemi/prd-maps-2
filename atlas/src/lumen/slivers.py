"""slivers.py: glass faces of the official meshes that are no real window wall. Narrow sides of recesses and fins, and low boxes on a roof, got lit rooms behind them
and showed as white shards. They become plain dark panels. The shape stays as in the model, only the surface is a rule (q 3)."""
import numpy as np
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
def find(t,q,ground,wmin=1.7,boxh=3.4,boxl=8.,above=6.):
    """t: faces (n,3,3) in scene axes; q: glass faces to look at; ground: height of the terrain under each of them -> faces of q that are slivers"""
    if not len(q): return q
    g=t[q].astype(float); n=np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0]); up=np.abs(n[:,2])<.3*np.maximum(np.linalg.norm(n,axis=1),1e-9); q,g,n,ground=q[up],g[up],n[up],np.asarray(ground)[up]
    if not len(q): return q
    az=np.degrees(np.arctan2(n[:,1],n[:,0]))%360; r=np.radians(az); al=np.einsum('ijk,ik->ij',g[:,:,:2],np.c_[-np.sin(r),np.cos(r)]); i=np.arange(len(q)); P=np.stack([g[i,al.argmin(1),:2],g[i,al.argmax(1),:2]],1)
    z0,z1=g[:,:,2].min(1),g[:,:,2].max(1); k0=np.floor(np.where(z1-z0>1.,z0+.3,(z0+z1)/2)).astype(np.int64); k1=np.maximum(np.floor(np.where(z1-z0>1.,z1-.3,(z0+z1)/2)).astype(np.int64),k0); m=np.minimum(k1-k0+1,150)
    f=np.repeat(i,m); lv=k0[f]+np.arange(len(f))-np.repeat(np.cumsum(m)-m,m); F=[];K=[]     # a face touches the next one where both share an end point and a metre of height and look nearly the same way
    for e in(0,1):
        for s in(0,.1):          # two grids of 0.2 m and two of 30 degrees, so that no pair is split by a cell border
            c=np.floor((P[:,e]+s)/.2).astype(np.int64)
            for a in(0,15): F.append(f); K.append(np.c_[c[f],lv,((az+a)//30%12).astype(np.int64)[f],np.full(len(f),int(s*10)*2+a//15)])
    F=np.concatenate(F); K=np.concatenate(K); h=(K[:,0]*73856093)^(K[:,1]*19349663)^(K[:,2]*83492791)^(K[:,3]*2654435761)^(K[:,4]*961748927); _,j=np.unique(h,return_inverse=True); j=j.ravel(); N=len(q)
    lb=connected_components(coo_matrix((np.ones(len(F),'i1'),(F,N+j)),(N+j.max()+1,)*2),directed=False)[1][:N]; _,lb=np.unique(lb,return_inverse=True); lb=lb.ravel(); M=lb.max()+1
    lo,hi=np.full((M,3),9e9),np.full((M,3),-9e9); np.minimum.at(lo,lb,g.min(1)); np.maximum.at(hi,lb,g.max(1)); gr=np.full(M,9e9); np.minimum.at(gr,lb,ground); L=np.hypot(*(hi-lo)[:,:2].T); H=hi[:,2]-lo[:,2]
    return q[((L<wmin)|(H<boxh)&(L<boxl)&(lo[:,2]>gr+above))[lb]]
