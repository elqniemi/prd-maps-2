"""Small procedural-modelling kit used by all landmark scripts of this module.
Local frame: metres, x=PRDTM east, y=PRDTM north, z up from ground (or msl for bridges). Faces CCW outward, colour + material per face."""
import numpy as np, sys, json, os, shapely, duckdb, hashlib
from shapely import wkb
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union
A="/home/user/prd-atlas"; sys.path.insert(0,A+"/src/common")
from proj import ll2xy, xy2ll
MAT,GLASS,METAL,LIGHT,WATER,FOLIAGE=range(6)
PQ=A+"/data/raw/landmarks_gz/gz_bld.parquet"; PP=A+"/data/raw/landmarks_gz/building_part.parquet"
_con=duckdb.connect(); _con.execute("set threads=1"); _con.execute(f"create table b as select id,name,g,x0,y0 from '{PQ}'"); _con.execute(f"create table p as select id,building_id bid,geometry g from '{PP}'")
def rgb(c):
    if isinstance(c,str): c=c.lstrip('#'); return np.array([int(c[i:i+2],16) for i in (0,2,4)],float)
    return np.asarray(c,float)
def rot(p,a):                                   # degrees CCW
    a=np.radians(a); c,s=np.cos(a),np.sin(a); p=np.asarray(p,float); o=p.copy(); o[...,0]=p[...,0]*c-p[...,1]*s; o[...,1]=p[...,0]*s+p[...,1]*c; return o
def ccw(r):
    r=np.asarray(r,float)
    if len(r)>1 and np.allclose(r[0],r[-1]): r=r[:-1]
    x,y=r[:,0],r[:,1]; return r if (x*np.roll(y,-1)-y*np.roll(x,-1)).sum()>0 else r[::-1]
def ov(id8,part=False):
    """Overture footprint as shapely polygon in PRDTM metres (absolute); returns (full id, polygon)"""
    r=_con.execute(f"select id,g from {'p' if part else 'b'} where id like '{id8}%'").fetchall()
    if not r and not part: r=_con.execute(f"select id,geometry from read_parquet('{A}/data/raw/ov_building.parquet') where id like '{id8}%'").fetchall()
    assert len(r)==1,(id8,len(r))
    return r[0][0],shapely.transform(wkb.loads(bytes(r[0][1])),lambda p:np.c_[ll2xy(p[:,0],p[:,1])])
def infra(id8):
    r=_con.execute(f"select geometry from '{A}/data/raw/landmarks_gz/infrastructure.parquet' where id like '{id8}%'").fetchall(); return shapely.transform(wkb.loads(bytes(r[0][0])),lambda p:np.c_[ll2xy(p[:,0],p[:,1])])
def rect(w,d,cx=0,cy=0,a=0): return rot(np.array([[-w/2,-d/2],[w/2,-d/2],[w/2,d/2],[-w/2,d/2]],float),a)+[cx,cy]
def ellipse(a,b,n=48,cx=0,cy=0,r=0,t0=0): t=np.arange(n)*2*np.pi/n+t0; return rot(np.c_[a*np.cos(t),b*np.sin(t)],r)+[cx,cy]
def superell(a,b,p=4,n=64): t=np.arange(n)*2*np.pi/n; c,s=np.cos(t),np.sin(t); return np.c_[a*np.sign(c)*abs(c)**(2/p),b*np.sign(s)*abs(s)**(2/p)]
def fillet(ring,r,n=5):
    """round every convex/concave corner of ring with radius r (scalar or per-corner)"""
    ring=ccw(ring); N=len(ring); out=[]; r=np.broadcast_to(r,N)
    for i in range(N):
        p=ring[i]; a=ring[i-1]-p; b=ring[(i+1)%N]-p; la,lb=np.hypot(*a),np.hypot(*b); a=a/la; b=b/lb
        ang=np.arccos(np.clip(a@b,-1,1)); 
        if r[i]<=0 or ang>np.pi*0.985: out.append(p[None]); continue
        t=min(r[i]/np.tan(ang/2),la*.49,lb*.49); rr=t*np.tan(ang/2); c=p+(a+b)/np.hypot(*(a+b))*rr/np.sin(ang/2)
        u=p+a*t-c; v=p+b*t-c; w=np.arccos(np.clip(u@v/rr/rr,-1,1)); s=np.sign(u[0]*v[1]-u[1]*v[0]); th=np.linspace(0,1,n+1)*w*s
        out.append(np.c_[u[0]*np.cos(th)-u[1]*np.sin(th),u[0]*np.sin(th)+u[1]*np.cos(th)]+c)
    return np.vstack(out)
def chamfer(ring,r): return fillet(ring,r,1)
def off(ring,d):
    """inset (d<0) / outset polygon, mitred; largest piece"""
    g=Polygon(ring).buffer(d,join_style=2,mitre_limit=3)
    if g.is_empty: return None
    if g.geom_type!='Polygon': g=max(g.geoms,key=lambda q:q.area)
    return ccw(np.array(g.exterior.coords))
def scale(ring,s,c=(0,0)): return (np.asarray(ring)-c)*s+c
def mrr(ring):
    """oriented rect: centre, long, short, angle of long side (deg 0..180)"""
    m=np.array((ring if hasattr(ring,'geom_type') else Polygon(ring)).minimum_rotated_rectangle.exterior.coords)[:4]; e=m[1]-m[0]; f=m[2]-m[1]; a,b=np.hypot(*e),np.hypot(*f)
    if a<b: e=f; a,b=b,a
    return m.mean(0),a,b,np.degrees(np.arctan2(e[1],e[0]))%180
def simp(ring,t): return ccw(np.array(Polygon(ring).simplify(t).exterior.coords))
def resample(ring,n,start=None):
    r=ccw(ring); r=np.vstack([r,r[:1]]); d=np.r_[0,np.cumsum(np.hypot(*np.diff(r,axis=0).T))]; s=np.linspace(0,d[-1],n,endpoint=False)
    o=np.c_[np.interp(s,d,r[:,0]),np.interp(s,d,r[:,1])]
    if start is not None: o=np.roll(o,-np.argmin(((o-start)**2).sum(1)),0)
    return o
def ease(t): t=np.clip(t,0,1); return t*t*(3-2*t)

class Mesh:
    def __init__(s,seed=1): s.V=[];s.F=[];s.C=[];s.M=[];s.E=[];s.n=0; s.glow=None; s.rng=np.random.default_rng(seed)
    def lit(s,c,k=1.):
        """context: faces added inside get night emission c*k (linear rgb, 1 = office window)"""
        import contextlib
        @contextlib.contextmanager
        def g():
            o=s.glow; s.glow=np.asarray(c,float)*k
            try: yield s
            finally: s.glow=o
        return g()
    def add(s,v,f,c,m=0,e=None):
        v=np.asarray(v,float).reshape(-1,3); f=np.asarray(f,np.int64).reshape(-1,3); c=np.broadcast_to(rgb(c),(len(f),3)); m=np.broadcast_to(m,len(f))
        s.V.append(v);s.F.append(f+s.n);s.C.append(c.copy());s.M.append(m.astype(np.uint8)); e=s.glow if e is None else e; s.E.append(np.zeros((len(f),3),'f2') if e is None else np.broadcast_to(np.asarray(e,'f2'),(len(f),3)).copy()); s.n+=len(v); return s
    def merge(s,o,T=None,xf=None):
        for v,f,c,m,e,b in zip(o.V,o.F,o.C,o.M,o.E,np.r_[0,np.cumsum([len(q) for q in o.V])][:-1]): s.add(v if xf is None else xf(v),f-b,c,m,e if e.any() else None)
        return s
    def inst(s,o,x=0,y=0,z=0,a=0,k=1.):          # instance another mesh: scale, rotate, move
        def xf(v): w=v*k; w[:,:2]=rot(w[:,:2],a); return w+[x,y,z]
        return s.merge(o,xf=xf)
    def arrays(s):
        v=np.vstack(s.V);f=np.vstack(s.F);c=np.clip(np.vstack(s.C),0,255).round().astype('u1');m=np.concatenate(s.M)
        a=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1); k=a>1e-5; f,c,m=f[k],c[k],m[k]; s.e=np.vstack(s.E)[k]
        u,i=np.unique(np.round(v,3),axis=0,return_inverse=True); f=i.reshape(-1)[f]; q=np.unique(f); r=np.zeros(len(u),int); r[q]=np.arange(len(q)); return u[q].astype('f4'),r[f].astype('u4'),c,m
    @property
    def nt(s): return sum(len(f) for f in s.F)
    # ---- surfaces
    def skin(s,P,c,m=0,closed=True,flip=False):
        """P [L,K,3] stacked rings -> quads. c scalar colour, [L-1,K',3] or [L-1,3]; m same"""
        P=np.asarray(P,float); L,K=P.shape[:2]; KK=K if closed else K-1; i,j=np.mgrid[0:L-1,0:KK]; a=i*K+j; b=i*K+(j+1)%K; d=a+K; e=b+K
        f=np.stack([np.stack([a,b,e],-1),np.stack([a,e,d],-1)],2).reshape(-1,3)
        if flip: f=f[:,::-1]
        c=np.asarray(rgb(c)); c=np.broadcast_to(c[:,None,:] if c.ndim==2 else c,(L-1,KK,3)); m=np.asarray(m); m=np.broadcast_to(m[:,None] if m.ndim==1 else m,(L-1,KK))
        return s.add(P.reshape(-1,3),f,np.repeat(c.reshape(-1,3),2,0),np.repeat(m.reshape(-1),2))
    def grid(s,P,c,m=0,flip=False,double=False):
        s.skin(P,c,m,False,flip)
        if double:                                  # thin sheet: back skin set off by .12 m along the normal to avoid z-fighting
            P=np.asarray(P,float); n=np.cross(P[-1,-1]-P[0,0],P[-1,0]-P[0,-1]); n=n/(np.linalg.norm(n)+1e-9)*(1 if flip else -1); s.skin(P+n*.12*(1),c,m,False,not flip)
        return s
    def cap(s,ring,z,c,m=0,holes=(),down=False):
        import mapbox_earcut as me
        rs=[np.asarray(ring,float)[:,:2]]+[np.asarray(h,float)[:,:2] for h in holes]; p=np.vstack(rs); f=me.triangulate_float64(p,np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1,3).astype(int)
        zz=np.broadcast_to(z,len(p)); q=p[f]; e1=q[:,1]-q[:,0]; e2=q[:,2]-q[:,0]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; f=np.where((ar<0)[:,None]!=down,f[:,::-1],f)
        return s.add(np.c_[p,zz],f,c,m)
    def poly(s,g,z,c,m=0,down=False):
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type=='Polygon' and q.area>.01: s.cap(np.array(q.exterior.coords)[:-1],z,c,m,[np.array(h.coords)[:-1] for h in q.interiors],down)
        return s
    def prism(s,ring,z0,z1,c,m=0,top=None,tm=0,bottom=False):
        r=ccw(ring); s.skin(np.stack([np.c_[r,np.full(len(r),z)] for z in (z0,z1)]),c,m); s.cap(r,z1,c if top is None else top,tm)
        if bottom: s.cap(r,z0,c,m,down=True)
        return s
    def extr(s,g,z0,z1,c,m=0,top=None,tm=0,bottom=False):   # shapely polygon with holes
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon' or q.area<.01: continue
            for k,h in enumerate([q.exterior,*q.interiors]):
                r=ccw(np.array(h.coords)); r=r[::-1] if k else r; s.skin(np.stack([np.c_[r,np.full(len(r),z)] for z in (z0,z1)]),c,m)
            s.poly(q,z1,c if top is None else top,tm)
            if bottom: s.poly(q,z0,c,m,True)
        return s
    def box(s,cx,cy,w,d,z0,z1,c,a=0,m=0,top=None,tm=0,bottom=False): return s.prism(rect(w,d,cx,cy,a),z0,z1,c,m,top,tm,bottom)
    def tube(s,p,q,r,c,m=0,n=6,r1=None,caps=False):
        return s.pipe([p,q],[r,r if r1 is None else r1],c,m,n,caps)
    def pipe(s,P,r,c,m=0,n=6,caps=False,closed=False):
        P=np.asarray(P,float); r=np.broadcast_to(r,len(P)); T=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
        up=np.where((abs(T[:,2])>.95)[:,None],[1.,0,0],[0,0,1.]) if abs(T[:,2]).min()>.95 or abs(T[:,2]).max()<.95 else np.broadcast_to([.31,.17,.93],T.shape); X=np.cross(up,T); X/=np.linalg.norm(X,axis=1)[:,None]+1e-12; Y=np.cross(T,X)
        t=np.arange(n)*2*np.pi/n+np.pi/n; R=P[:,None]+r[:,None,None]*(X[:,None]*np.cos(t)[None,:,None]+Y[:,None]*np.sin(t)[None,:,None])
        if closed: R=np.concatenate([R,R[:1]])
        s.skin(R,c,m)
        if caps and not closed:
            for k,e in ((0,-1),(-1,0)):
                f=[[0,i,i+1] for i in range(1,n-1)]; f=[q[::-1] for q in f] if k==0 else f; s.add(R[k],f,c,m)
        return s
    def revolve(s,prof,c,m=0,n=24,cx=0,cy=0,sx=1,sy=1,a=0,cap=False):
        """prof [(r,z)...] bottom->top"""
        p=np.asarray(prof,float); t=np.arange(n)*2*np.pi/n; R=np.stack([np.c_[rot(np.c_[r*np.cos(t)*sx,r*np.sin(t)*sy],a)+[cx,cy],np.full(n,z)] for r,z in p]); s.skin(R,c,m)
        if cap and p[-1,0]>0: s.cap(R[-1],p[-1,1],c if np.ndim(rgb(c))==1 else rgb(c)[-1],m)
        return s
    def dome(s,r,h,z,c,m=0,n=24,k=6,cx=0,cy=0,sx=1,sy=1,a=0):
        t=np.linspace(0,np.pi/2,k+1); return s.revolve(np.c_[r*np.cos(t),z+h*np.sin(t)],c,m,n,cx,cy,sx,sy,a)
    def ball(s,x,y,z,r,c,m=0,n=12,k=8,sz=1): t=np.linspace(-np.pi/2,np.pi/2,k+1); return s.revolve(np.c_[r*np.cos(t),z+sz*r*np.sin(t)],c,m,n,x,y)
    def sweep(s,P,sec,c,m=0,closed_sec=True,ends=True):
        """sweep a section [(offset left,+z)...] (CCW seen looking backwards) along 3-D path P, section stays vertical"""
        P=np.asarray(P,float); T=np.gradient(P[:,:2],axis=0); T/=np.hypot(*T.T)[:,None]; N=np.c_[-T[:,1],T[:,0]]; sec=np.asarray(sec,float)
        if sec.ndim==2: sec=np.broadcast_to(sec,(len(P),)+sec.shape)
        R=np.concatenate([P[:,None,:2]+N[:,None]*sec[:,:,:1],P[:,None,2:]+sec[:,:,1:]],-1); K=sec.shape[1]
        # rings run along the section; build as [K,L] so that normals point outward
        Q=R.transpose(1,0,2); Q=np.concatenate([Q,Q[:1]]) if closed_sec else Q; cc=rgb(c); g=R[0].mean(0); nn=[np.cross(Q[a,1]-Q[a,0],Q[a+1,1]-Q[a,0])@((Q[a,0]+Q[a+1,0])/2-g) for a in range(len(Q)-1)]; s.skin(Q,cc,m,False,flip=sum(nn)<0)
        return s
    # ---- facades
    def facade(s,ring,z0,z1,fl=4.2,sp=.3,bay=0,fin=.18,cg='#6f8fa3',cs='#c9ced1',cf=None,mg=GLASS,ms=0,mf=0,jit=.07,mech=(),cm='#59636a',warp=None,grad=0.,lit=0.,smooth=False,base=0,cb='#4a545c',maxt=24000,fd=None,sub=0,night=None):
        """curtain wall: every floor = glass band + spandrel (share sp); every bay gets a real projecting pier/mullion of width fin*bay and depth fd,
        plus `sub` thin mullions in between. ring CCW [K,2]; warp(p[K,2],z)->p. mech=[(z0,z1),...] louvre floors; base=height of the lobby zone; night=(rgb,k) emission of the piers"""
        ring=ccw(ring); cf=cs if cf is None else cf; cg,cs,cf,cm,cb=map(rgb,(cg,cs,cf,cm,cb)); R=np.vstack([ring,ring[:1]]); D_=np.diff(R,axis=0); Ls=np.hypot(*D_.T); fp=[];fu=[]; hf=bay and fin>0
        if smooth and bay:
            d=np.r_[0,np.cumsum(Ls)]; n=max(3,round(d[-1]/bay)); t=np.arange(n)*d[-1]/n; I=lambda t:np.c_[np.interp(t%d[-1],d,R[:,0]),np.interp(t%d[-1],d,R[:,1])]; pts=I(t); w=d[-1]/n
            if hf:
                for q in range(sub+1): a=I(t+w*q/(sub+1)); u=I(t+w*q/(sub+1)+.2)-I(t+w*q/(sub+1)-.2); fp.append((a,u/np.hypot(*u.T)[:,None],np.full(n,fin*w if q==0 else .12)))
            isf=np.zeros(n,bool)
        else:
            pts=[];isf=[]
            for p,q,L in zip(R[:-1],R[1:],Ls):
                n=max(1,round(L/bay)) if bay else 1; t=np.arange(n)/n; pts.append(p+(q-p)*t[:,None]); isf+=[bool(hf and L<bay*.35)]*n
                if hf and L>bay*.6:
                    u=(q-p)/L
                    for m in range(sub+1): a=p+(q-p)*(t+(m/(sub+1) if m else .5*0))[:,None]; fp.append((a,np.tile(u,(n,1)),np.full(n,fin*L/n if m==0 else .12)))
                    if m==0 or True: fp.append((q[None],u[None],np.array([fin*L/n*.9])))
            pts=np.vstack(pts); isf=np.array(isf)
        while len(pts)*2*(z1-z0)/fl*(2 if sp>0 else 1)>maxt and fl<(z1-z0)/3: fl*=2
        nf=max(1,round((z1-z0)/fl)); h=(z1-z0)/nf; lev=[z0];iss=[]
        for k in range(nf):
            if sp>0: lev+=[z0+(k+1-sp)*h,z0+(k+1)*h]; iss+=[0,1]
            else: lev.append(z0+(k+1)*h); iss.append(0)
        lev=np.array(lev); iss=np.array(iss,bool); mid=(lev[1:]+lev[:-1])/2; K=len(pts); Lc=len(mid)
        P=np.empty((len(lev),K,3))
        for i,z in enumerate(lev): P[i,:,:2]=pts if warp is None else warp(pts,z); P[i,:,2]=z
        C=np.empty((Lc,K,3)); fk=np.repeat(np.arange(nf),2 if sp>0 else 1); j=1+jit*s.rng.standard_normal((nf,K))[fk]*.6+jit*s.rng.standard_normal(nf)[fk][:,None]*.5
        g=cg*(1+grad*((mid-z0)/(z1-z0)-.5))[:,None]; C[:]=g[:,None,:]*j[:,:,None]; Mx=np.full((Lc,K),mg)
        if lit>0: l=(s.rng.random((nf,K))[fk]<lit); C[l]=[238,222,176]
        C[iss]=cs; Mx[iss]=ms
        if hf: C[:,isf]=cf; Mx[:,isf]=mf
        for a,b in mech: q=(mid>a)&(mid<b); C[q]=cm; Mx[q]=0
        if base: q=mid<z0+base; C[q]=cb; Mx[q]=mg
        s.skin(P,C,Mx)
        if fp:
            A_=np.vstack([a for a,_,_ in fp]); U=np.vstack([u for _,u,_ in fp]); w=np.concatenate([w for _,_,w in fp]); s.fins(A_,U,w,z0,z1,cf,mf,warp,fd,night=night)
        return P[-1,:,:2]
    def regrad(s,mark,fn):
        """night emission of all chunks added since mark=len(M.E): fn(centroids[N,3],normals[N,3],colours[N,3],materials[N])->[N,3]"""
        b=np.r_[0,np.cumsum([len(q) for q in s.V])]
        for k in range(mark,len(s.E)):
            if len(s.F[k])==0: continue
            t=s.V[k][s.F[k]-b[k]]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; s.E[k]=np.asarray(fn(t.mean(1),n,s.C[k],s.M[k]),'f2').reshape(-1,3)*np.ones((len(t),1),'f2')
    def fins(s,A_,U,w,z0,z1,c='#dfe2e2',m=0,warp=None,fd=None,nz=None,night=None):
        """projecting vertical ribs: base points A_[F,2], tangents U (ring CCW), widths w; depth fd (default 0.3-0.6 m by width)"""
        F=len(A_); w=np.broadcast_to(w,F); d=np.clip(w*.5,.18,.55) if fd is None else np.broadcast_to(fd,F).astype(float); N=np.c_[U[:,1],-U[:,0]]; Z=np.linspace(z0,z1,(nz or 14) if warp is not None else 2); S=len(Z); V=np.empty((S,F,4,3))
        for i,z in enumerate(Z):
            a=A_ if warp is None else warp(A_,z); 
            if warp is not None: b=warp(A_+U*.5,z)-a; u=b/(np.hypot(*b.T)[:,None]+1e-9); n=np.c_[u[:,1],-u[:,0]]
            else: u,n=U,N
            h_=u*(w/2)[:,None]; o_=n*d[:,None]; V[i,:,0,:2]=a-h_-n*.05; V[i,:,1,:2]=a-h_+o_; V[i,:,2,:2]=a+h_+o_; V[i,:,3,:2]=a+h_-n*.05; V[i,:,:,2]=z
        i,f,k=np.meshgrid(np.arange(S-1),np.arange(F),np.arange(3),indexing='ij'); a=(i*F+f)*4+k; b=a+1; e=b+F*4; g=a+F*4; Q=np.stack([np.stack([a,b,e],-1),np.stack([a,e,g],-1)],-2).reshape(-1,3); E_=None
        if night is not None: E_=np.zeros((len(Q),3)); E_[np.repeat((k==1).ravel(),2)]=np.asarray(night[0])*night[1]
        T_=((S-1)*F+np.arange(F))*4; Q2=np.vstack([np.c_[T_,T_+1,T_+2],np.c_[T_,T_+2,T_+3]]); Q=np.vstack([Q,Q2]); E_=None if E_ is None else np.vstack([E_,np.zeros((len(Q2),3))]); return s.add(V.reshape(-1,3),Q,c,m,E_)
    def roof(s,ring,z,c='#a9adae',par=1.6,pc='#c9ced1',t=.6,plant=(.45,5),plc='#9aa0a3',units=True):
        """parapet + deck + plant room with louvre band + rooftop units (schematic dressing)"""
        ring=ccw(ring); i=off(ring,-t)
        if i is None: return s.cap(ring,z,c)
        s.poly(Polygon(ring).difference(Polygon(i)),z,pc); s.skin(np.stack([np.c_[i,np.full(len(i),q)] for q in (z-par,z)]),pc,flip=True); s.cap(i,z-par,c); gi=Polygon(i); A0=gi.area; ce,a,b,ang=mrr(i); keep=None
        if plant:
            p=simp(scale(i,plant[0],np.array(gi.centroid.coords[0])),1.); h=plant[1]; keep=Polygon(p); 
            if h>=3.5 and A0>250: s.prism(p,z-par,z+h*.35,plc); s.skin(np.stack([np.c_[p,np.full(len(p),q)] for q in (z+h*.35,z+h*.8)]),rgb(plc)*.62); s.prism(p,z+h*.8,z+h,plc,0,'#b9bdbe'); q=off(p,-1.2); (s.cap(q,z+h+.05,'#a6abab') if q is not None else None)
            else: s.prism(p,z-par,z+h,plc,0,'#b9bdbe')
        if units and A0>180:
            fr=gi.buffer(-1.6); fr=fr if keep is None else fr.difference(keep.buffer(1.2)); used=[]
            for _ in range(int(min(60,A0/14))):
                if len(used)>=min(16,A0/55) or fr.is_empty: break
                w,d=s.rng.uniform(2,5.2),s.rng.uniform(1.8,3.); q=rot(np.array([s.rng.uniform(-a/2,a/2),s.rng.uniform(-b/2,b/2)]),ang)+ce; r=rect(w,d,*q,ang+(90 if s.rng.random()<.3 else 0)); g=Polygon(r)
                if not fr.contains(g) or any(g.distance(u)<.7 for u in used): continue
                used.append(g); h=s.rng.uniform(1.3,2.6); tone=rgb('#c3c8c8')*s.rng.uniform(.86,1.06); s.prism(r,z-par,z-par+h,tone,METAL)
                for x in (np.arange(max(1,int(w/2.2)))+.5)*w/max(1,int(w/2.2))-w/2: u=(r[1]-r[0])/w; s.cap(ellipse(.72,.72,8,*(q+u*x)),z-par+h+.04,'#4d5456')
        return s
    def tower(s,ring,z0,z1,roof=True,rk={},**k):
        r=s.facade(ring,z0,z1,**k); 
        if roof: s.roof(simp(r,.05),z1,**rk)
        return r
    # ---- Chinese roofs. ring = rect(w,d,...) corner points; eave overhang included by caller
    def hip(s,w,d,z,h,c='#5f6f5a',ridge=None,cx=0,cy=0,a=0,sag=.12,lift=.10,k=5,style='wudian',cr='#8a8f86',gable='#b04a3a',under='#7a4a38',n=6,m=0):
        """curved tiled roof on eave rect w(x) x d(y) at height z. wudian=hip, xieshan=hip-and-gable, yingshan=gable, zan=pyramid"""
        o=Mesh(); rl={'wudian':max(0,w-d*.9),'xieshan':w-d*.55,'yingshan':w,'zan':0}[style] if ridge is None else ridge
        t=np.linspace(0,1,k+1); prof=t-sag*4*t*(1-t)*.9; W=w/2;D=d/2; xe=np.linspace(-1,1,2*n+1); up=lift*h*2
        ghx=(rl/2)
        for sy in (1,-1):
            P=[]
            for q,f in zip(t,prof):
                y=-sy*D*(1-q); hw=W+(ghx-W)*(q if style!='xieshan' else min(1,q/.5))
                x=xe*hw*sy; e=(abs(xe)**4)*up*(1-q)**2; P.append(np.c_[x,np.full(len(x),y),z+h*f+e])
            o.grid(np.array(P),c,m)
        if style!='yingshan':
            qmax=.5 if style=='xieshan' else 1.
            for sx in (1,-1):
                P=[]
                for q,f in [(q,f) for q,f in zip(t,prof) if q<=qmax+1e-9] if style!='xieshan' else [(q,np.interp(q,t,prof)) for q in np.linspace(0,.5,4)]:
                    x=sx*(W+(ghx-W)*min(1,q/qmax)); y=xe*D*(1-q)*sx; e=(abs(xe)**4)*up*(1-q)**2; P.append(np.c_[np.full(len(y),x),y,z+h*f+e])
                o.grid(np.array(P),c,m)
                if style=='xieshan':
                    f5=np.interp(.5,t,prof); G=np.array([[sx*ghx,-sx*D*.5,z+h*f5],[sx*ghx,sx*D*.5,z+h*f5],[sx*ghx,0,z+h]]); o.add(G,[[0,1,2]],gable)
        else:
            for sx in (1,-1):
                yy=np.r_[-D*(1-t),(D*(1-t))[::-1][1:]]*sx; zz=np.r_[prof,prof[::-1][1:]]*h+z; v=np.c_[np.full(len(yy),sx*W),yy,zz]; v=np.vstack([v,[sx*W,0,z]]); N=len(yy); o.add(v,[[i,i+1,N] for i in range(N-1)],gable)
        rr=max(.25,min(w,d)*.018)
        if rl>0: o.pipe([[-rl/2,0,z+h],[-rl*.3,0,z+h],[rl*.3,0,z+h],[rl/2,0,z+h]],rr*1.6,cr,0,4,True)
        else: o.revolve([(rr*3,z+h-.2),(rr*3,z+h+rr*3),(0,z+h+rr*9)],cr,0,8)
        if style in('wudian','zan'):
            for sx in(1,-1):
                for sy in(1,-1): o.pipe([[sx*(W+(ghx-W)*q),sy*D*(1-q),z+h*f+up*(1-q)**2+rr*.5] for q,f in zip(t,prof)],rr,cr,0,4)
        if style=='xieshan':
            for sx in(1,-1):
                for sy in(1,-1):
                    o.pipe([[sx*(W+(ghx-W)*q*2),sy*D*(1-q),z+h*np.interp(q,t,prof)+up*(1-q)**2+rr*.5] for q in np.linspace(0,.5,4)],rr,cr,0,4)
                    o.pipe([[sx*ghx,sy*D*(1-q),z+h*np.interp(q,t,prof)+rr*.5] for q in np.linspace(.5,1,3)],rr,cr,0,4)
        o.cap(rect(w*.985,d*.985),z-.05,under,down=True)
        return s.inst(o,cx,cy,0,a)
    def tree(s,x,y,h=8,r=3,z=0,c='#4f7a3f'):
        c=rgb(c)*(1+.12*s.rng.standard_normal()); s.revolve([(.3,z),(.3,z+h*.4)],'#6b5a48',0,4,x,y); return s.revolve([(0.1,z+h*.25),(r,z+h*.55),(r*.75,z+h*.85),(0,z+h)],c,FOLIAGE,7,x,y)

def shell(M,g,zf,ang=0.,du=20.,dv=20.,col='#e4e8ea',col2=None,every=0,th=1.6,edge='#f3f5f5',under='#9aa3a7',m=METAL,m2=GLASS,cf=None,o=(0,0)):
    """curved roof over shapely polygon g: cut into du x dv cells (u along ang), top at zf(p). every k-th u-strip gets col2/m2 (skylights); cf(iu,iv,centre)->(colour,mat) overrides"""
    o=np.asarray(o,float); L=shapely.transform(g,lambda p:rot(p-o,-ang)); x0,y0,x1,y1=L.bounds; shapely.prepare(L); W=lambda p:rot(p,ang)+o
    for i,x in enumerate(np.arange(x0,x1,du)):
        for j,y in enumerate(np.arange(y0,y1,dv)):
            q=sbox(x,y,min(x+du,x1),min(y+dv,y1)); q=q if L.contains(q) else L.intersection(q)
            for s in getattr(q,'geoms',[q]):
                if s.geom_type!='Polygon' or s.area<.5: continue
                c,mm=(col2,m2) if (every and i%every==every-1) else (col,m)
                if cf is not None: c,mm=cf(i,j,W(np.array(s.centroid.coords[0])))
                p=W(np.array(s.exterior.coords)[:-1]); M.cap(p,zf(p),c,mm)
    for s in getattr(g,'geoms',[g]):
        for r in [s.exterior,*s.interiors]:
            r=np.array(r.segmentize(min(du,dv)).coords)[:-1]; r=ccw(r); fl=r is not None and False
            z=zf(r); inner=not (s.exterior.length==0) and Polygon(r).area<Polygon(s.exterior).area*.999; M.skin(np.stack([np.c_[r,z-th],np.c_[r,z]]),edge,m,flip=inner)
def walls(M,g,zf,inset=4.,z0=0.,c='#7f9dab',c2='#d4dadb',bay=8.,m=GLASS,drop=1.6):
    """glazed wall under a shell roof"""
    h=g.buffer(-inset,join_style=2)
    for s in getattr(h,'geoms',[h]):
        if s.is_empty: continue
        for r in [s.exterior,*s.interiors]:
            q=ccw(np.array(r.segmentize(bay).coords)[:-1]); inner=Polygon(q).area<Polygon(s.exterior).area*.999; n=len(q); C=np.where((np.arange(n)%2==0)[:,None],rgb(c),rgb(c)*1.1)[None]; zt=zf(q)-drop; zm=z0+(zt-z0)*.72
            M.skin(np.stack([np.c_[q,np.full(n,z0)],np.c_[q,zm-.0]]),C,m,flip=inner); M.skin(np.stack([np.c_[q,zm],np.c_[q,zm+1.2]]),c2,0,flip=inner); M.skin(np.stack([np.c_[q,zm+1.2],np.c_[q,zt]]),C,m,flip=inner)

def curve(ring,step=2.5,corner=35.,straight=45.):
    """smooth curve through the mapped vertices of a ring, evenly divided: corners turning more than `corner` degrees and edges longer than `straight` m stay as mapped"""
    r=ccw(ring); n=len(r); d=np.roll(r,-1,0)-r; l=np.hypot(*d.T); d=d/l[:,None]; p=np.roll(d,1,0); lp=np.roll(l,1); turn=np.degrees(np.arctan2(p[:,0]*d[:,1]-p[:,1]*d[:,0],(p*d).sum(1))); co=np.abs(turn)>corner; st=l>straight; sp=np.roll(st,1)
    t=p*l[:,None]+d*lp[:,None]; t=np.where((st&~sp)[:,None],d,np.where((sp&~st)[:,None],p,t)); t/=np.hypot(*t.T)[:,None]; out=[]
    for i in range(n):
        j=(i+1)%n; m=max(1,int(np.ceil(l[i]/step))); u=np.arange(m)[:,None]/m; mir=lambda v,e:(1+2*(e@v))*e-v         # end tangent at a corner: between chord and circular arc
        if st[i] or (co[i] and co[j]): out.append(r[i]+(r[j]-r[i])*u); continue
        a=t[i] if not co[i] else mir(t[j],d[i]); b=t[j] if not co[j] else mir(t[i],d[i]); a,b=a/np.hypot(*a),b/np.hypot(*b); k=1/max(.5,(1+a@b)/2)**.5; a,b=a*l[i]*k,b*l[i]*k
        out.append((2*u**3-3*u**2+1)*r[i]+(u**3-2*u**2+u)*a+(3*u**2-2*u**3)*r[j]+(u**3-u**2)*b)
    return np.vstack(out)
def curved(g,**k): return Polygon(curve(np.array(g.exterior.coords),**k),[curve(np.array(h.coords),**k) for h in g.interiors])
def eased(g,zf,s=5.):
    """height function without the crease over the middle line of the plan: smoothed (Gauss, s metres) away from the edge, exact at the edge, same highest point"""
    from scipy import ndimage as nd
    x0,y0,x1,y1=g.bounds; X,Y=np.meshgrid(np.arange(x0-2,x1+3),np.arange(y0-2,y1+3)); Q=np.stack([X,Y],-1); shapely.prepare(g); I=shapely.contains_xy(g,X,Y); Z=np.where(I,zf(Q),0.); w=nd.gaussian_filter(I*1.,s); S=np.where(w>1e-3,nd.gaussian_filter(Z,s)/np.maximum(w,1e-3),0); b=g.boundary; shapely.prepare(b)
    def f(p): d=shapely.distance(shapely.points(p[...,0],p[...,1]),b); k=ease((d-3)/15); return zf(p)*(1-k)+k*nd.map_coordinates(S,[p[...,1]-y0+2,p[...,0]-x0+2],order=3,mode='nearest')
    top=np.where(I,f(Q),-9e9); top,old=top.max(),Z.max()
    def h(p): z=f(p); d=shapely.distance(shapely.points(p[...,0],p[...,1]),b); return z+(old-top)*ease((d-3)/15)
    return h
def split_edges(p,F,C,K,zf,tol=.1,it=6):
    """halve every edge (also longest edges of a triangle whose middle is off) that leaves the surface by more than tol metres, measured across the face; neighbours share the new points, so no gaps open"""
    u,i=np.unique(np.round(p,3),axis=0,return_inverse=True); p=u; F=i.reshape(-1)[F]; k=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0]); F,C,K=F[k],C[k],K[k]; z=zf(p)
    for _ in range(it):
        E=np.sort(np.stack([F,np.roll(F,-1,1)],-1),-1); e,j=np.unique(E.reshape(-1,2),axis=0,return_inverse=True); j=j.reshape(-1,3); t=np.c_[p,z][F]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); nz=np.abs(n[:,2])/np.maximum(np.linalg.norm(n,axis=1),1e-9); f=np.ones(len(e)); np.minimum.at(f,j.ravel(),np.repeat(np.maximum(nz,.05),3)); f=np.where(np.isfinite(f),f,1); m=(p[e[:,0]]+p[e[:,1]])/2; l=np.hypot(*(p[e[:,0]]-p[e[:,1]]).T); mk=(np.abs(zf(m)-(z[e[:,0]]+z[e[:,1]])/2)*f>tol)&(l>.15)
        ce=t.mean(1); bad=(np.abs(zf(ce[:,:2])-ce[:,2])*nz>tol); mk[j[np.arange(len(F)),l[j].argmax(1)][bad]]=True; mk&=l>.15
        if not mk.any(): break
        new=np.full(len(e),-1); new[mk]=len(p)+np.arange(mk.sum()); p=np.vstack([p,m[mk]]); z=np.r_[z,zf(m[mk])]; h=new[j]; nm=(h>=0).sum(1); out=[(F[nm==0],np.flatnonzero(nm==0))]
        for a in range(3):
            b,c=(a+1)%3,(a+2)%3; q=np.flatnonzero((nm==1)&(h[:,a]>=0)); out+=[(np.c_[F[q,a],h[q,a],F[q,c]],q),(np.c_[h[q,a],F[q,b],F[q,c]],q)]
            q=np.flatnonzero((nm==2)&(h[:,c]<0)); out+=[(np.c_[h[q,a],F[q,b],h[q,b]],q),(np.c_[F[q,a],h[q,a],h[q,b]],q),(np.c_[F[q,a],h[q,b],F[q,c]],q)]
        q=np.flatnonzero(nm==3); out+=[(np.c_[F[q,0],h[q,0],h[q,2]],q),(np.c_[h[q,0],F[q,1],h[q,1]],q),(np.c_[h[q,2],h[q,1],F[q,2]],q),(np.c_[h[q,0],h[q,1],h[q,2]],q)]; q=np.concatenate([b for _a,b in out]); F=np.vstack([a for a,_b in out]); C,K=C[q],K[q]
    return p,F,C,K,z
def shell_fine(M,g,g0,zf,ang,du,dv,cf,th=1.6,edge='#f3f5f5',o=(0,0),sub=3,rings=(.3,.9,1.8,3.2,5.2,8.)):
    """as shell(), same panels and colours (panel grid laid over g0), but every panel divided `sub` times and the steep edge into offset bands, all corners on the surface"""
    o=np.asarray(o,float); x0,y0,_,_=shapely.transform(g0,lambda p:rot(p-o,-ang)).bounds; L=shapely.transform(g,lambda p:rot(p-o,-ang)); bx=L.bounds; W=lambda p:rot(p,ang)+o; a,b=du/sub,dv/sub; I=np.arange(np.floor((bx[0]-x0)/a),np.ceil((bx[2]-x0)/a)); J=np.arange(np.floor((bx[1]-y0)/b),np.ceil((bx[3]-y0)/b)); i,j=(q.ravel() for q in np.meshgrid(I,J)); B=shapely.box(x0+i*a,y0+j*b,x0+(i+1)*a,y0+(j+1)*b); off_=[L]+[L.buffer(-r) for r in rings]+[None]; V,F,C,K=[],[],[],[]; n=0; import mapbox_earcut as me
    for q0,q1 in zip(off_[:-1],off_[1:]):
        band=q0 if q1 is None else q0.difference(q1)
        if band.is_empty: continue
        shapely.prepare(band); k=np.flatnonzero(shapely.intersects(band,B)); full=shapely.contains(band,B[k]); P=np.where(full,B[k],shapely.intersection(B[k],band))
        for e,s in zip(k,P):
            for s in getattr(s,'geoms',[s]):
                if s.geom_type!='Polygon' or s.area<1e-3: continue
                rs=[np.array(r.coords)[:-1] for r in [s.exterior,*s.interiors]]; p=np.vstack(rs); f=me.triangulate_float64(p,np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1,3).astype(int); q=p[f]; e1,e2=q[:,1]-q[:,0],q[:,2]-q[:,0]; f=np.where((e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]<0)[:,None],f[:,::-1],f); c,mm=cf(max(0,int(i[e]//sub)),max(0,int(j[e]//sub)),None); V.append(p); F.append(f+n); n+=len(p); C+=[rgb(c)]*len(f); K+=[mm]*len(f)
    p,F,C,K,z=split_edges(W(np.vstack(V)),np.vstack(F),np.array(C),np.array(K),zf); M.add(np.c_[p,z],F,C,K,np.full((len(F),3),-1.))          # -1: roof surface, not lit by the wall wash of night.py
    for r in [g.exterior,*g.interiors]: r_=ccw(np.array(r.coords)[:-1]); z=zf(r_); M.skin(np.stack([np.c_[r_,z-th],np.c_[r_,z]]),edge,METAL,flip=r is not g.exterior and Polygon(r).area<Polygon(g.exterior).area*.999)
def walls_fine(M,g,zf,inset=4.,z0=0.,c='#7f9dab',c2='#d4dadb',bay=8.,m=GLASS,drop=1.6,step=2.5):
    """as walls(), bays of equal width counted along the curve"""
    h=g.buffer(-inset,join_style=2)
    for s in getattr(h,'geoms',[h]):
        if s.is_empty: continue
        for r in [s.exterior,*s.interiors]:
            q=ccw(np.array(r.simplify(.02).coords)[:-1]); inner=Polygon(q).area<Polygon(s.exterior).area*.999; d=np.r_[0,np.cumsum(np.hypot(*(np.roll(q,-1,0)-q).T))]; nb=max(2,2*round(d[-1]/bay/1.7*1.0)); w=d[-1]/nb; t=np.unique(np.round(np.r_[d[:-1],np.arange(nb)*w],3)); t=t[np.r_[True,np.diff(t)>.05]]; x=np.vstack([q,q[:1]]); q=np.c_[np.interp(t,d,x[:,0]),np.interp(t,d,x[:,1])]; n=len(q); C=np.where((((t+.03)//w).astype(int)%2==0)[:,None],rgb(c),rgb(c)*1.1)[None]; zt=zf(q)-drop; zm=z0+(zt-z0)*.72
            M.skin(np.stack([np.c_[q,np.full(n,z0)],np.c_[q,zm]]),C,m,flip=inner); M.skin(np.stack([np.c_[q,zm],np.c_[q,zm+1.2]]),c2,0,flip=inner); M.skin(np.stack([np.c_[q,zm+1.2],np.c_[q,zt]]),C,m,flip=inner)

# ---------------------------------------------------------------- registry
REG={}
def model(slug,zh,en,ids=(),lon=None,lat=None,q=1,src='',height=None,view=None,zref='ground',auto=True,parts=()):
    """decorator. fn(M,c) with c = Ctx holding local polygons of the listed Overture ids"""
    def deco(fn): REG[slug]=dict(slug=slug,zh=zh,en=en,ids=list(ids),lon=lon,lat=lat,q=q,src=src,height=height,view=view,zref=zref,auto=auto,parts=list(parts),fn=fn); return fn
    return deco
class Ctx:
    def __init__(s,e):
        P=[ov(i) for i in e['ids']]; s.full=[p[0] for p in P]
        if e['lon'] is None: x,y=P[0][1].centroid.coords[0]; e['lon'],e['lat']=map(float,xy2ll(x,y))
        s.o=np.array(ll2xy(e['lon'],e['lat']),float); s.g=[shapely.transform(p[1],lambda q:q-s.o) for p in P]
        s.r=[ccw(np.array(g.exterior.coords)) if g.geom_type=='Polygon' else ccw(np.array(max(g.geoms,key=lambda q:q.area).exterior.coords)) for g in s.g]
        s.p=[ccw(np.array(shapely.transform(ov(i,True)[1],lambda q:q-s.o).exterior.coords)) for i in e['parts']]
    def ll(s,lon,lat): return np.array(ll2xy(lon,lat)).T-s.o
