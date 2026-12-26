"""walldir.py: one common direction for the walls of a building. The triangles of a measured model that form one flat wall differ by up to 1 degree;
a window grid that follows every single triangle jumps at each edge (torn, triangular windows). Per building (connected by vertices) the directions are
taken by wall area, largest first, and collect all walls within 2.5 degrees. code(...) returns 0 (no wall) or 1 + 8*degrees, 12 bits, per triangle.
Same method as src/lumen/walldir.py, with its own cache."""
import os,numpy as np,numba as nb
CA='/home/user/prd-atlas/data/stations/walldir/'
@nb.njit(cache=False)
def cluster(st,a,w,tol):
    o=np.zeros(len(a))
    for g in range(len(st)-1):
        i,j=st[g],st[g+1]; free=np.ones(j-i,np.bool_); H=np.zeros(720)
        for k in range(i,j): H[int(a[k]*2)%720]+=w[k]
        while True:
            best=-1.;b=0
            for q in range(720):
                s=0.
                for d in range(-2,3): s+=H[(q+d)%720]
                if s>best: best=s;b=q
            if best<=1e-9: break
            c=b*.5+.25; sx=0.;sw=0.
            for k in range(i,j):
                if free[k-i]:
                    d=(a[k]-c+180.)%360.-180.
                    if abs(d)<=1.25: sx+=d*w[k]; sw+=w[k]
            m=c+(sx/sw if sw>0 else 0.); n=0
            for k in range(i,j):
                if free[k-i] and abs((a[k]-m+180.)%360.-180.)<=tol: free[k-i]=False; o[k]=m%360.; H[int(a[k]*2)%720]-=w[k]; n+=1
            if n==0:
                for d in range(-2,3): H[(b+d)%720]=0.
            for q in range(720):
                if H[q]<1e-9: H[q]=0.
        for k in range(i,j):
            if free[k-i]: o[k]=a[k]
    return o
def code(path,v,f):
    s=os.stat(path); p=CA+os.path.basename(path)[:-4]+'_%d_%d.npy'%(s.st_mtime,s.st_size)
    if os.path.exists(p): return np.load(p)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v=v.astype(float); q=np.round((v-v.min(0))/.05).astype(np.int64); r=np.unique(q[:,0]*(1<<42)+q[:,1]*(1<<20)+q[:,2],return_inverse=True)[1].ravel(); F=r[f]; n=int(r.max())+1
    lb=connected_components(coo_matrix((np.ones(2*len(F),'i1'),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(n,n)),directed=False)[1][F[:,0]]
    t=v[f]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); l=np.linalg.norm(nn,axis=1); k=np.nonzero((np.abs(nn[:,2])<.3*l)&(l>1e-6))[0]; a=np.degrees(np.arctan2(nn[k,1],nn[k,0]))%360.; o=np.argsort(lb[k],kind='stable'); L=lb[k][o]; st=np.r_[0,np.nonzero(np.diff(L))[0]+1,len(L)]
    c=np.zeros(len(f),'u2'); c[k[o]]=1+(np.round(cluster(st,a[o],l[k][o]/2,2.5)*8).astype(int)%2880); os.makedirs(CA,exist_ok=True)
    np.save(p+'.%d.npy'%os.getpid(),c); os.replace(p+'.%d.npy'%os.getpid(),p); return c
