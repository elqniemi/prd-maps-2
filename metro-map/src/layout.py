"""graph.json -> layout.json. nodes: id->{x,y(km)}, paths: [{line,nodes[]}]"""
import sys,json,time,numpy as np
from numba import njit
from scipy import sparse as sp
from scipy.ndimage import gaussian_filter,map_coordinates
from scipy.spatial import cKDTree
from scipy.fft import dctn,idctn
import highspy
D8=np.array([[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]],float); D8/=np.linalg.norm(D8,axis=1)[:,None]

# ---------- density-equalising cartogram (Gastner-Newman diffusion) ----------
class Warp:
    def __init__(s,P,wt,box,base=.35,sig=5.,n=(384,320),steps=60,cap=None):
        x0,x1,y0,y1=box; s.box=box; nx,ny=n; s.n=n
        s.sx=(x1-x0)/nx; s.sy=(y1-y0)/ny
        h=np.histogram2d(P[:,0],P[:,1],bins=n,range=[[x0,x1],[y0,y1]],weights=wt)[0]
        h=gaussian_filter(h,(sig/s.sx,sig/s.sy),mode='constant')
        if cap: h=cap*(1-np.exp(-h/cap))
        rho=h/h.max()+base
        kx=np.pi*np.arange(nx)/nx/s.sx; ky=np.pi*np.arange(ny)/ny/s.sy
        k2=kx[:,None]**2+ky[None]**2; R=dctn(rho,type=2,norm='ortho')
        gx,gy=np.meshgrid(np.arange(nx+1,dtype=float),np.arange(ny+1,dtype=float),indexing='ij')
        gx=x0+gx*s.sx; gy=y0+gy*s.sy; X=gx.copy();Y=gy.copy()
        ts=np.concatenate([[0],np.geomspace(.3,((x1-x0)/2)**2*.6,steps)])
        def vel(t,X,Y):
            r=idctn(R*np.exp(-k2*t),type=2,norm='ortho')
            vx=-np.gradient(r,s.sx,axis=0)/r; vy=-np.gradient(r,s.sy,axis=1)/r
            vx[0]=vx[-1]=0; vy[:,0]=vy[:,-1]=0
            c=[(X-x0)/s.sx-.5,(Y-y0)/s.sy-.5]
            return map_coordinates(vx,c,order=1,mode='nearest'),map_coordinates(vy,c,order=1,mode='nearest')
        for a,b in zip(ts[:-1],ts[1:]):
            h=b-a; v1=vel(a,X,Y); v2=vel(a+h/2,X+v1[0]*h/2,Y+v1[1]*h/2)
            X=np.clip(X+v2[0]*h,x0,x1); Y=np.clip(Y+v2[1]*h,y0,y1)
        s.X,s.Y=X,Y
    def __call__(s,x,y):
        c=[(np.asarray(x,float)-s.box[0])/s.sx,(np.asarray(y,float)-s.box[2])/s.sy]
        return map_coordinates(s.X,c,order=1,mode='nearest'),map_coordinates(s.Y,c,order=1,mode='nearest')

# ---------- octilinear direction assignment by annealing ----------
@njit(cache=True)
def anneal(ang,wt,pair_a,pair_b,sa,sb,kind,pw,inc_ptr,inc_idx,lab,n_it,seed,T0,T1):
    np.random.seed(seed); E=len(ang)
    bend=np.array([0.,1.,3.2,9.,30.])
    def dev(e,k):
        d=abs((ang[e]/45.-k+4)%8-4); return wt[e]*(d*d*2.2 if d<1 else 2.2*d*d*d)
    def pc(p,ka,kb):
        # outward dirs at the shared node
        oa=(ka+sa[p])%8; ob=(kb+sb[p])%8
        d=(oa-ob)%8; d=min(d,8-d)
        if kind[p]==0: return pw[p]*bend[4-d]          # same line passes through
        return 60. if d==0 else 0.                      # different edges must not overlap
    for it in range(n_it):
        T=T0*(T1/T0)**(it/n_it)
        e=np.random.randint(E); k0=lab[e]; k1=(k0+(1 if np.random.random()<.5 else 7))%8
        dE=dev(e,k1)-dev(e,k0)
        for q in range(inc_ptr[e],inc_ptr[e+1]):
            p=inc_idx[q]
            if pair_a[p]==e: dE+=pc(p,k1,lab[pair_b[p]])-pc(p,k0,lab[pair_b[p]])
            else: dE+=pc(p,lab[pair_a[p]],k1)-pc(p,lab[pair_a[p]],k0)
        if dE<=0 or np.random.random()<np.exp(-dE/T): lab[e]=k1
    return lab

def directions(P,U,V,through,seed=1,n_it=6_000_000,bendw=1.,wt=None,init=None,ang=None,T0=3.):
    d=P[V]-P[U]; L=np.hypot(*d.T)
    if ang is None: ang=np.degrees(np.arctan2(d[:,1],d[:,0]))%360
    if wt is None: wt=np.clip(L/np.median(L),.35,3.)
    E=len(U); at={}
    for e in range(E): at.setdefault(U[e],[]).append((e,0)); at.setdefault(V[e],[]).append((e,4))
    pa,pb,sa,sb,kd,pw=[],[],[],[],[],[]
    for n,l in at.items():
        for i in range(len(l)):
            for j in range(i+1,len(l)):
                a,b=l[i],l[j]; t=through.get((min(a[0],b[0]),max(a[0],b[0])),0)
                pa.append(a[0]);pb.append(b[0]);sa.append(a[1]);sb.append(b[1]);kd.append(0 if t else 1);pw.append(bendw*(1+.3*(t-1)) if t else 1.)
                if t: pa.append(a[0]);pb.append(b[0]);sa.append(a[1]);sb.append(b[1]);kd.append(1);pw.append(1.)
    pa=np.array(pa);pb=np.array(pb); inc=[[] for _ in range(E)]
    for p in range(len(pa)): inc[pa[p]].append(p); inc[pb[p]].append(p)
    ptr=np.cumsum([0]+[len(i) for i in inc]); idx=np.array([p for i in inc for p in i],int)
    lab=np.round(ang/45).astype(int)%8 if init is None else init.copy()
    return anneal(ang,wt,pa,pb,np.array(sa),np.array(sb),np.array(kd),np.array(pw,float),ptr,idx,lab,n_it,seed,T0,.02)

# ---------- LP ----------
class LP:
    def __init__(s,n): s.n=n; s.r=[];s.c=[];s.v=[];s.lo=[];s.hi=[];s.cost=[0.]*n; s.vlo=[-1e4]*n; s.vhi=[1e4]*n
    def var(s,c,lo=0.,hi=1e30): s.cost.append(c);s.vlo.append(lo);s.vhi.append(hi); return len(s.cost)-1
    def row(s,t,lo,hi):
        i=len(s.lo)
        for c,v in t: s.r.append(i);s.c.append(c);s.v.append(v)
        s.lo.append(lo);s.hi.append(hi)
    def absdev(s,t,target,w):
        a=s.var(w);b=s.var(w); s.row(t+[(a,-1.),(b,1.)],target,target)
    def ge(s,t,lo,w):
        a=s.var(w); s.row(t+[(a,1.)],lo,1e30)
    def solve(s,tl=60):
        m=len(s.lo);N=len(s.cost); A=sp.csr_matrix((s.v,(s.r,s.c)),shape=(m,N))
        h=highspy.Highs(); h.setOptionValue('output_flag',False); h.setOptionValue('solver','ipm'); h.setOptionValue('run_crossover','off'); h.setOptionValue('time_limit',float(tl)); h.setOptionValue('ipm_optimality_tolerance',1e-5)
        lp=highspy.HighsLp(); lp.num_col_=N; lp.num_row_=m; lp.col_cost_=np.array(s.cost); lp.col_lower_=np.array(s.vlo); lp.col_upper_=np.array(s.vhi)
        lp.row_lower_=np.array(s.lo); lp.row_upper_=np.array(s.hi)
        lp.a_matrix_.format_=highspy.MatrixFormat.kRowwise; lp.a_matrix_.start_=A.indptr; lp.a_matrix_.index_=A.indices; lp.a_matrix_.value_=A.data
        h.passModel(lp); h.run(); x=np.array(h.getSolution().col_value); return x,h.getModelStatus()
def seg_cross(a,b,c,d):
    o=lambda p,q,r:(q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return o(a,b,c)*o(a,b,d)<0 and o(c,d,a)*o(c,d,b)<0
def seg_dist(a,b,c,d):
    def pd(p,a,b):
        ab=b-a; t=np.clip(np.dot(p-a,ab)/max(np.dot(ab,ab),1e-12),0,1); return np.hypot(*(a+t*ab-p))
    if seg_cross(a,b,c,d): return 0.
    return min(pd(a,c,d),pd(b,c,d),pd(c,a,b),pd(d,a,b))
def solve_layout(P0,U,V,lab,Lmin,Ltar,tether,dsep,rounds=8,log=print,W=dict(oct=40.,min=30.,sep=25.,len=.25,pos=.02),frame=None,P_start=None,soft=None,seps=None,ref=None):
    ref=P0 if ref is None else ref
    seps={} if seps is None else seps; soft=np.zeros(len(U),bool) if soft is None else soft
    """P0: warped positions (mm). Lmin/Ltar functions of (edge,dir)."""
    n=len(P0);E=len(U); P=P0.copy() if P_start is None else P_start.copy()
    adj=[set() for _ in range(n)]
    for u,v in zip(U,V): adj[u].add(v);adj[v].add(u)
    for r in range(rounds):
        lp=LP(2*n)
        if frame is not None:
            for i in range(n): lp.vlo[2*i],lp.vhi[2*i],lp.vlo[2*i+1],lp.vhi[2*i+1]=frame
        for e in range(E):
            u,v=U[e],V[e]; dx,dy=D8[lab[e]]
            along=[(2*v,dx),(2*u,-dx),(2*v+1,dy),(2*u+1,-dy)]; across=[(2*v,-dy),(2*u,dy),(2*v+1,dx),(2*u+1,-dx)]
            along=[t for t in along if t[1]]; across=[t for t in across if t[1]]
            lp.absdev(across,0.,W['oct']); lp.ge(along,Lmin[e],W['min']); lp.absdev(along,max(Ltar[e],Lmin[e]),W['len'])
        for i in range(n):
            lp.absdev([(2*i,1.)],P0[i,0],W['pos']*tether[i]); lp.absdev([(2*i+1,1.)],P0[i,1],W['pos']*tether[i])
        for (A,B),(nrm,ds,ws) in seps.items():
            for a in A:
                for b in B:
                    if a!=b: lp.ge([t for t in [(2*a,nrm[0]),(2*b,-nrm[0]),(2*a+1,nrm[1]),(2*b+1,-nrm[1])] if t[1]],ds,ws)
        t=time.time(); x,st=lp.solve(); P=x[:2*n].reshape(-1,2)
        # find violated separations
        mid=(P[U]+P[V])/2; hl=np.hypot(*(P[V]-P[U]).T)/2; T=cKDTree(mid); new=0; cr=0
        for i,j in T.query_pairs(2*np.percentile(hl,99)+dsep,output_type='ndarray'):
            if hl[i]+hl[j]+dsep<np.hypot(*(mid[i]-mid[j])): continue
            new+=chk(P,ref,(U[i],V[i]),(U[j],V[j]),dsep if not(soft[i] or soft[j]) else 2.6,seps,adj,W['sep'] if not(soft[i] or soft[j]) else 4.)
        tn=cKDTree(P)
        for e in range(E):
            for q in tn.query_ball_point(mid[e],hl[e]+dsep):
                if q!=U[e] and q!=V[e]: new+=chk(P,ref,(U[e],V[e]),(q,),dsep if not soft[e] else 2.6,seps,adj,W['sep'] if not soft[e] else 4.)
        off=np.abs((P[V]-P[U])[:,0]*-D8[lab][:,1]+(P[V]-P[U])[:,1]*D8[lab][:,0])
        ln=((P[V]-P[U])*D8[lab]).sum(1)
        log(f'  round {r}: {time.time()-t:.1f}s {st} nonoct={int((off>.3).sum())} short={int((ln<Lmin-.3).sum())} seps={len(seps)} new={new} move={np.abs(P-P0).mean():.1f}')
        if new<8: break
    return P,off
def chk(P,P0,A,B,ds,seps,adj,ws):
    sh=set(A)&set(B)
    if sh: return 0
    if (A,B) in seps: return 0
    pa=[P[i] for i in A];pb=[P[i] for i in B]
    if len(B)==2:
        if seg_dist(*pa,*pb)>=ds*.95: return 0
        if seg_cross(*[P0[i] for i in A],*[P0[i] for i in B]): return 0
        if not seg_cross(*pa,*pb): return 0          # near-misses are caught by the node-edge test
    else:
        a,b=pa;p=pb[0];ab=b-a;t=np.clip(np.dot(p-a,ab)/max(np.dot(ab,ab),1e-12),0,1)
        if np.hypot(*(a+t*ab-p))>=ds*.95: return 0
    best=None
    for k in range(8):
        n=D8[k]; g=min(np.dot(P0[a],n) for a in A)-max(np.dot(P0[b],n) for b in B)
        gc=min(np.dot(P[a],n) for a in A)-max(np.dot(P[b],n) for b in B)
        s=g+.35*gc
        if best is None or s>best[0]: best=(s,n,g)
    seps[(A,B)]=(best[1],ds,ws); return 1
