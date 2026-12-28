"""bridge_detail.py [slug…]: finer versions of bridge models for the large perspective pictures. Reads data/models/<slug>.npz, writes data/derived/views_models/<slug>.npz
(used by src/lumen/build_scene.py in place of the model; the maps keep the model itself). Every suspension bridge: main cables as round tubes with 24 sides on the
same centre line and with the same radius. Tsing Ma Bridge also: saddle covers with a smooth arc, one plain
metal cladding with panel joints along the whole deck side instead of the smeared photograph, grey railings. Panel spacing is rule (4.5 m, a quarter of the hanger spacing)."""
import sys,os,numpy as np,shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A='/home/user/prd-atlas/data/'; SUS=['hk_tsing_ma_bridge','gz_humen_bridge','gz_nansha_bridge_e','gz_nansha_bridge_w','gz_huangpu_bridge_s','zs_shenzhong_bridge']
class Mesh:
    def __init__(s,z): s.t=z['v'][z['f']].astype(float); n=len(s.t); s.c=z['c'].copy(); s.m=z['m'].copy(); s.ti=z['ti'].copy() if 'ti' in z.files else np.full(n,-1,'i2'); s.uv=z['uv'].reshape(n,3,2).copy() if 'uv' in z.files else np.zeros((n,3,2),'f4'); s.e=z['e'].copy() if 'e' in z.files and len(z['e'])==n else np.zeros((n,3),'f2')
    def keep(s,k):
        for a in('t','c','m','ti','uv','e'): setattr(s,a,getattr(s,a)[k])
    def add(s,t,c,m,e=(0,0,0)):
        n=len(t); s.t=np.concatenate([s.t,t]); s.c=np.concatenate([s.c,np.broadcast_to(np.array(c,s.c.dtype),(n,3))]); s.m=np.concatenate([s.m,np.full(n,m,s.m.dtype)]); s.ti=np.concatenate([s.ti,np.full(n,-1,s.ti.dtype)]); s.uv=np.concatenate([s.uv,np.zeros((n,3,2),s.uv.dtype)]); s.e=np.concatenate([s.e,np.broadcast_to(np.array(e,s.e.dtype),(n,3))])
    def plain(s,k,c): s.c[k]=c; s.ti[k]=-1; s.uv[k]=0
    def save(s,p): v,i=np.unique(np.round(s.t.reshape(-1,3),4),axis=0,return_inverse=True); np.savez_compressed(p+'.tmp.npz',v=v.astype('f4'),f=i.reshape(-1,3).astype('u4'),c=s.c,m=s.m,uv=s.uv,ti=s.ti,e=s.e,lamps=getattr(s,'lamps',np.zeros((0,5),'f4'))); os.replace(p+'.tmp.npz',p)
def cables(M):
    """main cables: connected metal tubes of .4 to .8 m radius, longer than 60 m"""
    k=np.nonzero((M.m==2)&(M.ti<0))[0]; t=M.t[k]; u,i=np.unique(np.round(t.reshape(-1,3),2),axis=0,return_inverse=True); h=i.reshape(-1,3); l=connected_components(coo_matrix((np.ones(2*len(h)),(np.r_[h[:,0],h[:,1]],np.r_[h[:,1],h[:,2]])),(len(u),)*2),directed=False)[1][h[:,0]]; l=np.unique(l,return_inverse=True)[1].ravel(); N=l.max()+1
    lo=np.full((N,3),1e9);hi=-lo; np.minimum.at(lo,l,t.min(1)); np.maximum.at(hi,l,t.max(1)); ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2; ln=np.linalg.norm(hi-lo,axis=1); rad=np.bincount(l,ar,N)/(2*np.pi*np.maximum(ln,.1)); main=np.nonzero((rad>.4)&(rad<.8)&(ln>60)&(hi[:,2]-lo[:,2]>15))[0]; new=[]; kill=np.zeros(len(M.t),bool); R=[]
    for j in main:
        p=np.unique(np.round(t[l==j].reshape(-1,3),3),axis=0); ax=np.linalg.svd(p[:,:2]-p[:,:2].mean(0),full_matrices=False)[2][0]; s=p[:,:2]@ax; o=np.argsort(s); p,s=p[o],s[o]; c=np.array([q.mean(0) for q in np.split(p,np.nonzero(np.diff(s)>1.6)[0]+1)])
        if len(c)<3: continue
        r=float(np.median(np.linalg.norm(p-c[np.abs(p[:,None,:2]@ax-(c[:,:2]@ax)[None]).argmin(1)],axis=1))); R.append(r); f=np.linspace(0,1,6)[:-1]; cc=[]   # Catmull-Rom between the rings: no kinks in the curve
        q=np.r_[[2*c[0]-c[1]],c,[2*c[-1]-c[-2]]]
        for a in range(1,len(q)-2):
            for x in f: cc.append(.5*(2*q[a]+(q[a+1]-q[a-1])*x+(2*q[a-1]-5*q[a]+4*q[a+1]-q[a+2])*x*x+(3*q[a]-q[a-1]-3*q[a+1]+q[a+2])*x**3))
        cc=np.array(cc+[c[-1]]); d=np.gradient(cc,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; sd=np.c_[-d[:,1],d[:,0],0*d[:,0]]; sd/=np.linalg.norm(sd,axis=1)[:,None]; up=np.cross(d,sd); w=np.arange(25)*2*np.pi/24; g=cc[:,None]+r*(sd[:,None]*np.cos(w)[None,:,None]+up[:,None]*np.sin(w)[None,:,None]); a,b,e,h_=g[:-1,:-1],g[:-1,1:],g[1:,1:],g[1:,:-1]; new.append(np.concatenate([np.stack([a,h_,e],2).reshape(-1,3,3),np.stack([a,e,b],2).reshape(-1,3,3)])); kill[k[l==j]]=True
    c0=M.c[kill][0] if kill.any() else None; e0=np.median(M.e[kill],axis=0) if kill.any() else 0; M.keep(~kill); [M.add(x,c0,2,e0) for x in new]; print('  main cables',len(new),'radius',np.round(R,2).tolist(),'old faces',int(kill.sum()),'new',sum(map(len,new)))
def clip(t,s0,s1,ax):
    """part of the triangles between two planes across the axis"""
    o=[]
    for q in t:
        p=q
        for sg,b in((1,s0),(-1,s1)):
            d=sg*(p[:,:2]@ax-b); r=[]
            for i in range(len(p)):
                j=(i+1)%len(p)
                if d[i]>=0: r.append(p[i])
                if (d[i]>=0)!=(d[j]>=0): r.append(p[i]+(p[j]-p[i])*d[i]/(d[i]-d[j]))
            p=np.array(r)
            if len(p)<3: break
        if len(p)>=3: o+=[p[[0,i,i+1]] for i in range(1,len(p)-1)]
    return np.array(o).reshape(-1,3,3)
def tsing_ma(M):
    t=M.t; h=(M.c==(204,208,209)).all(1)&(M.ti<0); hd=t[h].mean(1); W,E=hd[hd[:,0]<0][:,:2].mean(0),hd[hd[:,0]>0][:,:2].mean(0); u=(E-W)/np.linalg.norm(E-W); n=np.array([-u[1],u[0]]); heads=[]
    for T in(W,E):
        q=t[h]; q=q[np.abs((q[...,:2]-T)@u).max(1)<25]; l=(q[...,:2]-T)@n
        for g in(l.mean(1)<0,l.mean(1)>=0):
            p=q[g].reshape(-1,3); s=(p[:,:2]-T)@u; L=(p[:,:2]-T)@n; H=np.array(shapely.MultiPoint(np.c_[s,p[:,2]]).convex_hull.exterior.coords)[:-1]; i=np.nonzero(H[:,1]<H[:,1].min()+.3)[0]; a,b=H[i][:,0].min(),H[i][:,0].max(); z0=H[:,1].min(); arc=H[H[:,1]>z0+3]; arc=arc[np.argsort(-np.arctan2(arc[:,1]-198,arc[:,0]))]; pr=np.r_[[[a,z0]],arc,[[b,z0]]]
            for _ in range(3): pr=np.r_[[pr[0]],np.stack([pr[:-1]*.75+pr[1:]*.25,pr[:-1]*.25+pr[1:]*.75],1).reshape(-1,2),[pr[-1]]]   # corner cutting: smooth arc
            poly=shapely.Polygon(pr); l0,l1=np.percentile(L,[2,98]); rings=[]
            for k in range(7): f=np.radians(15*k); rings.append((l0+.5*(1-np.sin(f)),poly.buffer(-.5*(1-np.cos(f)))))
            K=160; per=lambda pg: np.array([pg.exterior.interpolate(x,normalized=True).coords[0] for x in np.arange(K)/K]); base=per(poly); sec=[]
            for x,pg in rings+[(l0+l1-x,pg) for x,pg in rings[::-1]]: e=pg.exterior; sec.append((x,np.array([e.interpolate(e.project(shapely.Point(*q_))).coords[0] for q_ in base])))
            w3=lambda x,q_: np.c_[T+q_[:,:1]*u+x*n,q_[:,1]]; G=np.array([w3(*r) for r in sec]); G=np.concatenate([G,G[:,:1]],1); a_,b_,c_,d_=G[:-1,:-1],G[:-1,1:],G[1:,1:],G[1:,:-1]; tr=[np.stack([a_,b_,c_],2).reshape(-1,3,3),np.stack([a_,c_,d_],2).reshape(-1,3,3)]
            for r in(G[0],G[-1]): m_=r[:-1].mean(0); tr.append(np.stack([np.broadcast_to(m_,(K,3)),r[:-1],r[1:]],1))
            heads.append(np.concatenate(tr))
    e0=np.median(M.e[h],axis=0); M.keep(~h); [M.add(x,(204,208,209),0,e0) for x in heads]; print('  saddle covers',len(heads))
    t=M.t; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nn/=np.maximum(np.linalg.norm(nn,axis=1),1e-9)[:,None]; s=(t[...,:2]-W)@u; l=(t[...,:2]-W)@n; Ls=(E-W)@u; zl,zh=t[...,2].min(1),t[...,2].max(1); far=np.minimum(np.abs(s.mean(1)),np.abs(s.mean(1)-Ls))
    # deck level along the axis from the railings; deck = photographed faces between 8 m below and 4 m above it, no road surface
    r=(M.c==(146,131,110)).all(1)&(M.ti<0); print('  railing faces',int(r.sum())); M.c[r]=(172,176,178)
    b=np.floor(s[r]/40).ravel(); zr=t[r][...,2].ravel(); ub=np.unique(b); zz=np.interp(s.mean(1),ub*40+20,[np.percentile(zr[b==x],10) for x in ub])     # foot of the railings = level of the deck (flat faces of lamps and gantries would raise it by 14 m)
    a=np.ptp(t,axis=1); po=(M.ti>=0)&(a[:,2]>6)&(a[:,2]<16)&(np.hypot(a[:,0],a[:,1])<.6)&(zl>50)
    if po.any(): # lamp posts of the model: one grey, their heads are the places of the lamps
        c_=np.c_[s[po].mean(1),l[po].mean(1),zh[po]]; g=connected_components(coo_matrix(np.hypot(c_[:,None,0]-c_[None,:,0],c_[:,None,1]-c_[None,:,1])<4.),directed=False); M.lamps=np.array([[*(W+u*q[:,0].mean()+n*q[:,1].mean()),q[:,2].max(),*(-n*np.sign(q[:,1].mean()))] for q in(c_[g[1]==j] for j in range(g[0])) if abs(q[:,1].mean())>12],'f4'); M.plain(po,(140,145,148)); print('  lamp posts',len(M.lamps))
    # one cladding along the whole side, spans and approach: the official picture shows the same panels with joints below on all of it; above it carries hanger shadows of an aerial photograph and, on the approach, a repeating stain
    k=(M.ti>=0)&(zl>zz-11)&(zh<zz+3.5)&~((nn[:,2]>.9)&(zl>zz-2.5)&(np.abs(l).max(1)<16.8))&(np.abs(l).max(1)<45); M.plain(k,(183,186,186)); print('  deck edge faces plain',int(k.sum()),'photographed faces left beside the road',int(((M.ti>=0)&(zl>zz-11)&(zh<zz+3.5)&(np.abs(nn[:,2])<.9)&(np.abs(l).max(1)>14)).sum()))
    side=k&(np.abs(nn[:,2])<.97); T_=t[side]; S_=(T_[...,:2]-W)@u; N_=nn[side]; out=[]
    for x in np.arange(-900.+2.25,Ls+700,4.5):     # joints: a quarter of the hanger spacing (rule)
        j=np.nonzero((S_.min(1)<x+.05)&(S_.max(1)>x-.05))[0]
        for i in j: q=clip(T_[i:i+1],W@u+x-.05,W@u+x+.05,u); out.append((q+N_[i]*.03,q-N_[i]*.03))
    J=np.concatenate([a for p_ in out for a in p_]); M.add(J,(120,122,122),0); print('  joints',len(J),'faces')
if __name__=='__main__':
    for g in sys.argv[1:] or SUS:
        p=A+'models/'+g+'.npz'
        if not os.path.exists(p): print(g,'missing'); continue
        print(g); M=Mesh(np.load(p)); cables(M); tsing_ma(M) if g=='hk_tsing_ma_bridge' else None; M.save(A+'derived/views_models/'+g+'.npz')
