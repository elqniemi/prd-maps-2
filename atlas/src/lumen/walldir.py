"""walldir.py: one common direction for the walls of a building. The triangles of a measured model that form one flat wall differ by up to 1 degree;
a window grid that follows every single triangle jumps at each edge (torn, triangular windows). Per building (connected by vertices) the directions are
taken by wall area, largest first, and collect all walls within 2.5 degrees. code(...) returns 0 (no wall) or 1 + 8*degrees, 12 bits, per triangle."""
import os,numpy as np,numba as nb
CA='/home/user/prd-atlas/data/tmp_lumen/walldir/'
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
def bays(path,v,f,want=3.):
    """curved walls: narrow facets that lie on one upright cylinder. The arc is cut into bays of about `want` m; each bay gets one plane, so that its window is whole.
    Narrow notches that belong to no flat wall of 0.9 m or more and to no arc get bay 1: width 0, plain wall without windows.
    Returns per triangle the number of its bay (0 = none) and per bay x, y of its middle, nx, ny, width, middle of the circle, 1 = bulges outwards or -1 (0 = flat), all in the axes of the model."""
    s=os.stat(path); p=CA+'bay4_'+os.path.basename(path)[:-4]+'_%d_%d.npz'%(s.st_mtime,s.st_size)
    if os.path.exists(p): z=np.load(p); return z['b'],z['t']
    from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v=v.astype(float); v0=v.min(0); t=v[f]-v0; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); l=np.linalg.norm(nn,axis=1); k=np.nonzero((np.abs(nn[:,2])<.12*l)&(l>.02))[0]; b=np.zeros(len(f),'i4'); T=[[0.,0.,1.,0.,0.,0.,0.,0.]]
    t=t[k]; N=nn[k,:2]/np.hypot(nn[k,0],nn[k,1])[:,None]; ax=np.stack([-N[:,1],N[:,0]],1); d=np.einsum('ijk,ik->ij',t[:,:,:2],ax); r=np.arange(len(k)); G=t[r,d.argmin(1),:2]; H=t[r,d.argmax(1),:2]; w=d.max(1)-d.min(1); M=(G+H)/2; z0,z1=t[:,:,2].min(1),t[:,:,2].max(1); az=np.arctan2(N[:,1],N[:,0])
    nar=np.nonzero(w<1.9)[0]; q=np.full(len(k),0,'i4') # 0 nothing known, -1 notch, >0 bay
    # points along every footprint: what touches what
    m=np.minimum(np.ceil(w/.3).astype(int),400)+1; ow=np.repeat(r,m); u=np.concatenate([np.linspace(0,1,a) for a in m]) if len(m) else np.zeros(0); P=G[ow]+(H-G)[ow]*u[:,None]; KT=cKDTree(P); nb_=[]
    s_=np.nonzero(w<.9)[0]
    if len(s_):
        for e in(G,M,H):
            for a0 in range(0,len(s_),4000):
                a=s_[a0:a0+4000]
                for i,L in zip(a,KT.query_ball_point(e[a],.12)):
                    c=np.unique(ow[L]) if L else np.zeros(0,int); c=c[(N[c]@N[i]>.9986)&(np.abs(((M[c]-M[i])*N[c]).sum(1))<.05)&(np.minimum(z1[c],z1[i])-np.maximum(z0[c],z0[i])>.3)&(c!=i)]
                    if len(c): nb_.append(np.c_[np.full(len(c),i),c])
        nb_=np.concatenate(nb_) if nb_ else np.zeros((0,2),int); lb=connected_components(coo_matrix((np.ones(len(nb_),'i1'),(nb_[:,0],nb_[:,1])),(len(k),)*2),directed=False)[1]
        o=np.argsort(lb,kind='stable'); g=np.split(o,np.nonzero(np.diff(lb[o]))[0]+1)
        for c in g: # extent of the flat piece
            if w[c].max()<.9:
                a=ax[c[w[c].argmax()]]; e=np.r_[G[c]@a,H[c]@a]; q[c]=-1 if np.ptp(e)<.9 else 0
    # arcs: groups of touching narrow facets, circles by random triples
    rn=np.random.default_rng(5); C=cKDTree(np.r_[G[nar],H[nar]]); n=len(nar); pr=C.query_pairs(.12,output_type='ndarray')%max(n,1); lb=connected_components(coo_matrix((np.ones(len(pr),'i1'),(pr[:,0],pr[:,1])),(n,n)),directed=False)[1] if n else np.zeros(0,int)
    o=np.argsort(lb,kind='stable'); g=np.split(nar[o],np.nonzero(np.diff(lb[o]))[0]+1) if n else []
    for c in g:
        while len(c)>=5:
            best=None; sg=None
            for _ in range(80 if len(c)<400 else 160):
                i,j=c[rn.integers(len(c),size=2)]; x=N[i][0]*N[j][1]-N[i][1]*N[j][0]
                if abs(x)<.17: continue
                e=M[j]-M[i]; R=(e[0]*N[j][1]-e[1]*N[j][0])/x; ce=M[i]+N[i]*R; aR=abs(R)
                if not .5<aR<45: continue
                h=c[(np.abs(np.hypot(*(M[c]-ce).T)-aR)<.03+.02*min(aR,3))&(((M[c]-ce)*N[c]).sum(1)*-np.sign(R)>.955*np.hypot(*(M[c]-ce).T))]
                W=np.unique(np.round((az[h]%(2*np.pi))/.035)).size
                if len(h)>=5 and (best is None or W>best[0]): best=(W,h,ce,aR,-np.sign(R))
            if best is None or best[0]<5: break
            _,h,ce,R,si=best; aa=np.arctan2(*((M[h]-ce).T[::-1])); s2=np.sort(aa%(2*np.pi)); gp=np.diff(np.r_[s2,s2[0]+2*np.pi]); a0=s2[(gp.argmax()+1)%len(s2)]; al=(aa-a0)%(2*np.pi); hw=w[h].max()/R/2; sp=min(al.max()+2*hw,2*np.pi); L=sp*R; c=np.setdiff1d(c,h)
            if np.degrees(sp)<18: continue
            nb2=max(1,int(round(L/want)),int(np.ceil(sp/1.75))) if L>=2.2 else 0
            if not nb2: am=a0-hw+sp/2; e=np.array([np.cos(am),np.sin(am)]); T.append([*(ce+e*R+v0[:2]),*(e*si),0.,*(ce+v0[:2]),si]); q[h]=len(T); continue   # small round corner: plain, but shaded as round
            j=np.clip(((al+hw)/sp*nb2).astype(int),0,nb2-1)
            for u_ in np.unique(j):
                am=a0-hw+(u_+.5)*sp/nb2; e=np.array([np.cos(am),np.sin(am)]); T.append([*(ce+e*R*np.cos(sp/nb2/2)+v0[:2]),*(e*si),2*R*np.sin(sp/nb2/2),*(ce+v0[:2]),si]); q[h[j==u_]]=len(T)
    b[k]=np.where(q<0,1,q); T=np.array(T,'f8').reshape(-1,8); os.makedirs(CA,exist_ok=True); np.savez(p+'.%d.npz'%os.getpid(),b=b,t=T); os.replace(p+'.%d.npz'%os.getpid(),p); return b,T
def code(path,v,f):
    s=os.stat(path); p=CA+os.path.basename(path)[:-4]+'_%d_%d.npy'%(s.st_mtime,s.st_size)
    if os.path.exists(p): return np.load(p)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v=v.astype(float); q=np.round((v-v.min(0))/.05).astype(np.int64); r=np.unique(q[:,0]*(1<<42)+q[:,1]*(1<<20)+q[:,2],return_inverse=True)[1].ravel(); F=r[f]; n=int(r.max())+1
    lb=connected_components(coo_matrix((np.ones(2*len(F),'i1'),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(n,n)),directed=False)[1][F[:,0]]
    t=v[f]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); l=np.linalg.norm(nn,axis=1); k=np.nonzero((np.abs(nn[:,2])<.3*l)&(l>1e-6))[0]; a=np.degrees(np.arctan2(nn[k,1],nn[k,0]))%360.; o=np.argsort(lb[k],kind='stable'); L=lb[k][o]; st=np.r_[0,np.nonzero(np.diff(L))[0]+1,len(L)]
    c=np.zeros(len(f),'u2'); c[k[o]]=1+(np.round(cluster(st,a[o],l[k][o]/2,2.5)*8).astype(int)%2880); os.makedirs(CA,exist_ok=True)
    np.save(p+'.%d.npy'%os.getpid(),c); os.replace(p+'.%d.npy'%os.getpid(),p); return c
