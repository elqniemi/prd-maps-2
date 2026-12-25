"""label placement: candidates scored against an occupancy raster + pairwise overlaps, annealed"""
import numpy as np
from numba import njit
from PIL import ImageFont
import functools
F=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../fonts/'
CJK='/usr/share/fonts/opentype/noto/'
@functools.lru_cache(None)
def font(name): 
    if name=='zh': return ImageFont.truetype(CJK+'NotoSansCJK-Medium.ttc',200,index=2)
    if name=='zhB': return ImageFont.truetype(CJK+'NotoSansCJK-Bold.ttc',200,index=2)
    return ImageFont.truetype(F+name+'.ttf',200)
@functools.lru_cache(None)
def width(t,name): return font(name).getlength(t)/200.
def wraps(en,maxl=3):
    """break variants of the English name: list of line lists"""
    w=en.replace('–','– ').replace('/','/ ').split(' '); w=[x for x in w if x]; n=len(w); out=[[en]]
    L=len(en)
    def best(k):
        import itertools
        b=None
        for c in itertools.combinations(range(1,n),k-1):
            c=(0,)+c+(n,); ls=[' '.join(w[c[i]:c[i+1]]) for i in range(k)]; m=max(len(l) for l in ls)
            if b is None or m<b[0]: b=(m,ls)
        return b
    if n>=2 and L>9: out.append(best(2)[1])
    if n>=3 and L>20: out.append(best(3)[1])
    return out
@njit(cache=True)
def anneal(ptr,cost,adj_ptr,adj_idx,adj_w,cur,n_it,seed,T0,T1):
    """adj over candidates: adj_ptr[c]..: (other candidate, weight)"""
    np.random.seed(seed); n=len(ptr)-1; act=np.zeros(ptr[-1],np.uint8)
    for i in range(n): act[cur[i]]=1
    for it in range(n_it):
        T=T0*(T1/T0)**(it/n_it); i=np.random.randint(n); k=ptr[i+1]-ptr[i]
        if k<2: continue
        c=ptr[i]+np.random.randint(k); o=cur[i]
        if c==o: continue
        dE=cost[c]-cost[o]
        for q in range(adj_ptr[c],adj_ptr[c+1]):
            if act[adj_idx[q]]: dE+=adj_w[q]
        for q in range(adj_ptr[o],adj_ptr[o+1]):
            if act[adj_idx[q]]: dE-=adj_w[q]
        if dE<=0 or np.random.random()<np.exp(-dE/T): act[o]=0;act[c]=1;cur[i]=c
    return cur
KEEP=170
def solve(items,occ,res,n_it=12_000_000,pad=.25,LD=None):
    """items: list of candidate lists [(x0,y0,x1,y1,basecost,payload)], occ: raster weight (0..1+) page mm / res"""
    I=np.zeros((occ.shape[0]+1,occ.shape[1]+1)); I[1:,1:]=occ.cumsum(0).cumsum(1)
    B=[];C=[];own=[];ptr=[0]
    for i,cs in enumerate(items):
        for c in cs: B.append(c[:4]);C.append(c[4]);own.append(i)
        ptr.append(len(B))
    B=np.array(B);C=np.array(C,float);own=np.array(own);ptr=np.array(ptr)
    ix=np.clip((B/res).round().astype(int),0,[[occ.shape[1],occ.shape[0]]*2])
    a=I[ix[:,3],ix[:,2]]-I[ix[:,1],ix[:,2]]-I[ix[:,3],ix[:,0]]+I[ix[:,1],ix[:,0]]
    a*=res*res; C=C+a*9.+(a>.25)*5
    off=(B[:,0]<4)|(B[:,1]<4)|(B[:,2]>occ.shape[1]*res-4)|(B[:,3]>occ.shape[0]*res-4); C+=off*200
    # keep only the best candidates of every label (memory)
    kp=[]; np_=[0]
    for i in range(len(items)):
        q=np.arange(ptr[i],ptr[i+1]); q=np.sort(q[np.argsort(C[q],kind='stable')[:KEEP]]); kp.append(q); np_.append(np_[-1]+len(q))
    kp=np.concatenate(kp); kp_=kp; pay_=[items[own[k]][k-ptr[own[k]]][5] for k in kp]; B=B[kp];C=C[kp];own=own[kp];ptr=np.array(np_)
    # overlaps by sweep over tiles
    from collections import defaultdict
    g=defaultdict(list); G=16.
    for k,b in enumerate(B):
        for x in range(int(b[0]//G),int(b[2]//G)+1):
            for y in range(int(b[1]//G),int(b[3]//G)+1): g[x,y].append(k)
    rows=[];cols=[];w=[]
    for (gx,gy),l in g.items():
        l=np.array(l); b=B[l]
        ox=np.minimum(b[:,None,2],b[None,:,2])-np.maximum(b[:,None,0],b[None,:,0])+pad
        oy=np.minimum(b[:,None,3],b[None,:,3])-np.maximum(b[:,None,1],b[None,:,1])+pad
        m=(ox>0)&(oy>0)&(own[l][:,None]!=own[l][None])
        i,j=np.nonzero(m)
        # count a pair only in the tile of its intersection's lower corner
        lx=np.maximum(b[i,0],b[j,0]);ly=np.maximum(b[i,1],b[j,1]); k=((lx//G).astype(int)==gx)&((ly//G).astype(int)==gy)
        i,j=i[k],j[k]; rows.append(l[i].astype('i4'));cols.append(l[j].astype('i4'));w.append((22+6*(ox*oy)[m][k]).astype('f4'))
    # leaders of far labels must not cross other labels
    if LD is not None:
        a=LD[0][kp_]; b=LD[1][kp_]; has=np.where(LD[2][kp_])[0]; pc=[];pq=[]
        for k in has:
            m_=max(2,int(np.hypot(*(b[k]-a[k]))/.6)); t=np.linspace(0,1,m_)[:,None]; pq.append(a[k]+t*(b[k]-a[k])); pc.append(np.full(m_,k,'i4'))
        pq=np.concatenate(pq);pc=np.concatenate(pc); tl=defaultdict(list)
        for k,(x,y) in enumerate(pq): tl[int(x//G),int(y//G)].append(k)
        for t,l in tl.items():
            if t not in g: continue
            l=np.array(l); q=np.array(g[t]); X=pq[l]; bb=B[q]
            m=(X[:,None,0]>bb[None,:,0]-.2)&(X[:,None,0]<bb[None,:,2]+.2)&(X[:,None,1]>bb[None,:,1]-.2)&(X[:,None,1]<bb[None,:,3]+.2)&(own[pc[l]][:,None]!=own[q][None])
            i,j=np.nonzero(m); c1=pc[l][i];c2=q[j]
            z=np.unique(c1.astype('i8')*len(B)+c2); c1=(z//len(B)).astype('i4');c2=(z%len(B)).astype('i4')
            rows+= [c1,c2];cols+=[c2,c1];w+=[np.full(len(c1),22.,'f4')]*2
    r=np.concatenate(rows);c=np.concatenate(cols);w=np.concatenate(w); o=np.argsort(r,kind='stable'); r,c,w=r[o],c[o],w[o]
    ap=np.searchsorted(r,np.arange(len(B)+1))
    cur=np.array([ptr[i]+int(np.argmin(C[ptr[i]:ptr[i+1]])) for i in range(len(items))])
    cur=anneal(ptr,C,ap,c,w,cur,n_it,1,20.,.05)
    act=np.zeros(len(B),bool);act[cur]=1
    ov=sum(1 for i in range(len(items)) if act[c[ap[cur[i]]:ap[cur[i]+1]]].any())
    return [pay_[cur[i]] for i in range(len(items))],C[cur],ov,B[cur]
