"""factory_walls.py: solid parts on the near walls of industrial buildings by rule (q 3): downpipes, outdoor units of air conditioning, exhaust ducts, window hoods, grilles, cable trays. They sit on the bays and
storeys that facade.rs draws for class 6 (same hashes). Camera key `factory` = range in metres (default 260). No names."""
import numpy as np
from relief import h2,rnd
def draw(W,pm,obox):
    """W: list of (ox, oy, z base, dx, dy, length, height to the roof line, seed, storey count offset) with the outward normal at (dy, -dx)"""
    from meshes import hx
    pip=[pm(hx(h),seed=8) for h in(0x8a8f8d,0x6f665c,0xa9aaa2,0x5d6a66)]; con=[pm(hx(h),seed=8) for h in(0xa9a59b,0xb8b4aa)]; met=[pm(hx(h),seed=8) for h in(0x9aa0a1,0x858b8c)]; unit=[pm(hx(h),seed=2) for h in(0xc9c9c4,0xb0aea4,0xdcdcd8)]; bar=pm(hx(0x7d8384),seed=8); O=[]
    for ox,oy,z,dx,dy,l,h,sd in W:
        sd=int(sd)&0xffffffff; fl=4.8 if h>16 else 5.5; n=max(1,int(np.floor(l/6.+.5))); bw=l/n; K=int((h-.6)/fl); own=h2(sd,int(abs(ox)*3+abs(oy)*7)&0xffff); hood=rnd(sd,701)<.55
        def put(u,o,zz,hu,ho,hz,m): O.append((ox+dx*u+dy*o,oy+dy*u-dx*o,z+zz,hu,ho,hz,dx,dy,m))
        for i in range(n+1):
            c=h2(own,i+40)
            if .3<i*bw<l-.3 and rnd(c,1)<.45:        # one or two downpipes on the pier between two bays
                for g in range(1+int(rnd(c,2)<.45)):
                    u=i*bw-.16+g*.3; r=.075-.02*g; p=pip[int(rnd(c,3+g)*4)]; put(u,.13,h/2,r,r,h/2,p)
                    for k in np.arange(1.6,h,2.4): put(u,.09,k,r+.03,.09,.025,p)
            if i==n: break
            w=rnd(h2(h2(sd,i),3),1)<.85; e=h2(own,i+900)
            if not w and h>9:                         # blind bay: exhaust duct up to the roof, with branches
                if rnd(e,1)<.6:
                    k0=1+int(rnd(e,2)*max(K-1,1)); z0=k0*fl; put((i+.5)*bw,.38,(z0+h+1.2)/2,.34,.30,(h+1.2-z0)/2,met[0]); put((i+.5)*bw,.38,z0+.1,.40,.36,.10,met[1])
                    for k in np.arange(z0+1.5,h,2.): put((i+.5)*bw,.38,k,.37,.33,.03,met[1])
                continue
            for k in range(K+1):
                a=h2(e,k); v=k*fl
                if v+3.7>h: break
                if k==0: continue
                if hood: put((i+.5)*bw,.20,v+3.60,bw/2-.35,.20,.045,con[sd%2])
                if rnd(a,1)<.46:                      # outdoor units on brackets below the sill
                    for g in range(1+int(rnd(a,2)<.5)+int(rnd(a,3)<.15)):
                        u=.95+g*1.15+rnd(a,4)*(bw-4.6); b=rnd(a,5)<.4; hh=.62 if b else .36
                        if u+.5>bw-.4: break
                        put(i*bw+u,.36,v+1.38-hh,.46,.17,hh,unit[int(rnd(a,6+g)*3)]); put(i*bw+u,.30,v+1.36-2*hh,.40,.30,.02,bar)
                if rnd(a,11)<.16: put((i+.5)*bw,.10,v+2.6,bw/2-.42,.012,.012,bar); [put(i*bw+.5+q,.10,v+2.5,.011,.011,1.05,bar) for q in np.arange(0,bw-1.,.16)]   # grille
        if rnd(own,30)<.6 and K>1: k=1+int(rnd(own,31)*(K-1)); put(l/2,.10,k*fl+.75,l/2-.2,.08,.045,met[1])   # cable tray along the wall
    if O: q=np.array(O,float); obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int))
    return len(W),len(O)
def roofs(T,C,O,pm,obox,rng=260.):
    """plant on flat roofs of industrial buildings near the camera by rule (q 3): water tanks, rows of outdoor units, ducts, pipes, exhaust fans, cable trays, a mast. T: triangles in scene metres.
    Only where the surface of the scene is really flat and free: the roof is read from the triangles on a 0.5 m grid. Buildings: class 6 (industrial) of bld_items."""
    import shapely; from scipy.ndimage import distance_transform_edt; from meshes import hx
    D='/home/user/prd-atlas/data/derived/'; I=np.load(D+'bld_items.npy',mmap_mode='r'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); V=np.load(D+'bld_verts.npy',mmap_mode='r'); cx,cy=C[0]+O[0],C[1]+O[1]
    k=np.nonzero((np.asarray(I['cls'])==6)&(I['x0']<cx+rng)&(I['x1']>cx-rng)&(I['y0']<cy+rng)&(I['y1']>cy-rng)&(np.asarray(I['h'])>8))[0]
    if not len(k): return 0,0
    a=[]
    for s in range(0,len(T),2000000):      # horizontal triangles near the camera
        q=np.asarray(T[s:s+2000000]); m=(np.abs(q[:,0,0]-C[0])<rng+60)&(np.abs(q[:,0,1]-C[1])<rng+60); q=q[m].astype('f8'); n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); a.append(q[np.abs(n[:,2])>.97*np.maximum(np.linalg.norm(n,axis=1),1e-9)])
    a=np.concatenate(a); lo,hi=a[...,:2].min(1),a[...,:2].max(1); wh=pm(hx(0xd4d5d0),seed=8); gr=pm(hx(0x8f9594),seed=8); dk=pm(hx(0x5e6463),seed=8); rs=pm(hx(0x7a5a48),seed=8); un=[pm(hx(h),seed=2) for h in(0xc9c9c4,0xb0aea4,0xdcdcd8)]; B=[]; nr=0
    for i in k:
        r=R[I['ring0'][i]]; g=shapely.Polygon(np.asarray(V[r[0]:r[0]+r[1],:2]).astype('f8')-O[:2]).buffer(0)
        if g.is_empty or g.area<120 or g.distance(shapely.Point(C[0],C[1]))>rng: continue
        x0,y0,x1,y1=g.bounds; nx,ny=int((x1-x0)*2)+1,int((y1-y0)*2)+1; Z=np.full((ny,nx),-1e3); X=x0+(np.arange(nx)+.5)/2; Y=y0+(np.arange(ny)+.5)/2
        for t in a[(lo[:,0]<x1)&(hi[:,0]>x0)&(lo[:,1]<y1)&(hi[:,1]>y0)]:
            i0,i1=np.searchsorted(X,[t[:,0].min(),t[:,0].max()]); j0,j1=np.searchsorted(Y,[t[:,1].min(),t[:,1].max()])
            if i1<=i0 or j1<=j0: continue
            px,py=np.meshgrid(X[i0:i1],Y[j0:j1]); d=[(t[(e+1)%3,0]-t[e,0])*(py-t[e,1])-(t[(e+1)%3,1]-t[e,1])*(px-t[e,0]) for e in range(3)]; ins=((d[0]>=0)&(d[1]>=0)&(d[2]>=0))|((d[0]<=0)&(d[1]<=0)&(d[2]<=0)); w=Z[j0:j1,i0:i1]; w[ins]=np.maximum(w[ins],t[:,2].mean())
        px,py=np.meshgrid(X,Y); Z[~shapely.contains_xy(g,px,py)]=-1e3; v=Z[Z>-900]
        if len(v)<300: continue
        u,c=np.unique(np.round(v*4),return_counts=True); z=u[c.argmax()]/4; free=np.abs(Z-z)<.2
        if free.sum()<300: continue
        nr+=1; rn=np.random.default_rng(int(I['seed'][i])); w=np.asarray(shapely.minimum_rotated_rectangle(g).exterior.coords); w=max((w[1]-w[0],w[2]-w[1]),key=lambda q:np.hypot(*q)); w=w/np.hypot(*w); nn=np.array([-w[1],w[0]]); F=np.pad(free,1)
        def spot(rad,edge=.6):
            dt=distance_transform_edt(F)[1:-1,1:-1]/2; q=np.argwhere(dt>rad+edge)
            if not len(q): return None
            j,i_=q[rn.integers(len(q))]; F[1:-1,1:-1][np.hypot(X[None,:]-X[i_],Y[:,None]-Y[j])<rad+.5]=False; return np.array([X[i_],Y[j]])
        def put(p,h,s,m,ang=0): B.append((p[0],p[1],z+h,*s,*(w if not ang else nn),m))
        A=free.sum()/4
        for _ in range(int(np.clip(A/220,1,4))):          # water tanks on a low frame
            p=spot(2.4)
            if p is not None: s=rn.uniform(1.1,1.7); [put(p+w*a_*s*.8+nn*b_*.8,.35,(.07,.07,.35),dk) for a_ in(-1,1) for b_ in(-1,1)]; put(p,1.55,(s,1.0,.85),wh); put(p,2.43,(.35,.35,.04),gr); put(p+w*(s+.08),1.2,(.05,.05,1.2),gr)
        for _ in range(int(np.clip(A/130,2,9))):          # rows of outdoor units on rails
            n_=int(rn.integers(2,6)); p=spot(.6*n_+.3)
            if p is None: continue
            for q in(-.22,.22): put(p+nn*q,.10,(.55*n_,.03,.10),gr)
            for q in range(n_): b=rn.random()<.35; h=.62 if b else .38; put(p+w*(q-(n_-1)/2)*1.08,.2+h,(.46,.18,h),un[int(rn.integers(3))])
        for _ in range(int(np.clip(A/350,1,3))):          # duct with a cowl
            p=spot(3.2)
            if p is not None: put(p,.75,(2.6,.35,.32),gr); [put(p+w*q,.22,(.05,.3,.22),dk) for q in(-2.,0.,2.)]; put(p+w*2.6,1.35,(.42,.42,.95),gr); put(p+w*2.6,2.36,(.55,.55,.05),dk)
        for _ in range(int(np.clip(A/180,1,6))):          # mushroom fans
            p=spot(.6)
            if p is not None: put(p,.3,(.26,.26,.3),gr); put(p,.68,(.42,.42,.09),wh)
        for _ in range(int(np.clip(A/160,2,7))):          # pipes on sleepers, along or across
            c_=int(rn.random()<.4); p=spot(1.2)
            if p is None: continue
            t_=nn if c_ else w; L=0.
            for q in np.arange(.5,16,.5):                  # as long as the roof stays free
                e=[p+t_*q*s_ for s_ in(-1,1)]; ij=[(int((v_[1]-y0)*2),int((v_[0]-x0)*2)) for v_ in e]
                if all(0<=a_<ny and 0<=b_<nx and free[a_,b_] for a_,b_ in ij): L=q
                else: break
            for q in range(int(rn.integers(1,4))): put(p+(w if c_ else nn)*q*.16,.24,(L,.045,.045),[gr,rs,wh][int(rn.integers(3))],c_)
            for q in np.arange(-L+.4,L,2.): put(p+t_*q+(w if c_ else nn)*.16,.09,(.08,.35,.09),dk,c_)
        p=spot(.5)
        if p is not None: put(p,2.6,(.035,.035,2.6),gr); [put(p,h,(.45,.015,.015),gr) for h in(4.2,4.6,5.)]
    if B: q=np.array(B,float); obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int))
    return nr,len(B)
def podiums(T,B,C,pm,obox,rng=2600.,lo=7.,hi=62.):
    """plant and skylights on the large flat podium roofs of landmark models that come without any (rule, q 3): glazed ridge lights in rows, air handlers with ducts, cooling towers, low screens, walkways.
    B: (slug, x0, y0, x1, y1, level of the foot) of the models in scene metres. Only on cells of a 1 m grid whose highest surface is one flat level; places that carry anything already stay free."""
    from scipy.ndimage import distance_transform_edt,label; from meshes import hx
    lt=pm(hx(0xc8cac7),seed=8); gr=pm(hx(0x9a9f9f),seed=8); dk=pm(hx(0x606668),seed=8); gl=pm(hx(0x27424a),m=1); wk=pm(hx(0xb4b0a6),seed=8); O=[]; na=0
    B=[b for b in B if np.hypot((b[1]+b[3])/2-C[0],(b[2]+b[4])/2-C[1])<rng and (b[3]-b[1])*(b[4]-b[2])>2500]; W=[[] for _ in B]
    for s in range(0,len(T),2000000):
        q=np.asarray(T[s:s+2000000]); a0,a1=q[...,:2].min(1),q[...,:2].max(1)
        for w,b in zip(W,B):
            m=(a0[:,0]<b[3])&(a1[:,0]>b[1])&(a0[:,1]<b[4])&(a1[:,1]>b[2])&(q[...,2].max(1)>b[5]+lo-3)
            if m.any(): w.append(q[m].astype('f8'))
    for w,b in zip(W,B):
        if not w: continue
        t=np.concatenate(w); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); f=np.abs(n[:,2])/np.maximum(np.linalg.norm(n,axis=1),1e-9); x0,y0=b[1],b[2]; nx,ny=int(b[3]-x0)+1,int(b[4]-y0)+1; Z=np.full((ny,nx),-1e3); X=x0+np.arange(nx)+.5; Y=y0+np.arange(ny)+.5; bad=np.zeros((ny,nx),bool)
        for q in t[f<=.985]: # walls, parapets, slopes: their cells are not free
            m=max(2,int(np.ptp(q[:,:2],0).max()*2)+1); u=np.linspace(0,1,min(m,400)); 
            for i in range(3): p=q[i]+(q[(i+1)%3]-q[i])*u[:,None]; j=((p[:,1]-y0)).astype(int); k=((p[:,0]-x0)).astype(int); o=(j>=0)&(j<ny)&(k>=0)&(k<nx); bad[j[o],k[o]]=True; np.maximum.at(Z,(j[o],k[o]),p[o,2])
        for q in t[f>.985]:
            i0,i1=np.searchsorted(X,[q[:,0].min(),q[:,0].max()]); j0,j1=np.searchsorted(Y,[q[:,1].min(),q[:,1].max()])
            if i1<=i0 or j1<=j0: continue
            px,py=np.meshgrid(X[i0:i1],Y[j0:j1]); d=[(q[(e+1)%3,0]-q[e,0])*(py-q[e,1])-(q[(e+1)%3,1]-q[e,1])*(px-q[e,0]) for e in range(3)]; ins=((d[0]>=0)&(d[1]>=0)&(d[2]>=0))|((d[0]<=0)&(d[1]<=0)&(d[2]<=0)); w_=Z[j0:j1,i0:i1]; w_[ins]=np.maximum(w_[ins],q[:,2].max())
        R=np.where((Z>b[5]+lo)&(Z<b[5]+hi),np.round(Z*4),-9999).astype(int); u,c=np.unique(R[R>-9999],return_counts=True)
        for z_ in u[c>1200]:
            F=(np.abs(R-z_)<=1); lb,m=label(F); cn=np.bincount(lb.ravel()); fr=np.zeros_like(F)
            for l in np.nonzero(cn>1200)[0]:
                if l==0: continue
                P=lb==l; z=np.median(Z[P]); free=P&~bad; clut=1-free[P].mean(); 
                if clut>.30: continue                                        # this roof already carries its own plant
                na+=1; rn=np.random.default_rng(int(abs(x0*7+y0*13+z_))%2**31); j,k=np.nonzero(P); q=np.c_[X[k],Y[j]]; e=np.linalg.eigh(np.cov((q-q.mean(0)).T))[1][:,1]; v=np.array([-e[1],e[0]]); G=np.pad(free,1)
                def spot(r,edge=2.5):
                    dt=distance_transform_edt(G)[1:-1,1:-1]; o=np.argwhere(dt>r+edge)
                    if not len(o): return None
                    j,k=o[rn.integers(len(o))]; G[1:-1,1:-1][np.hypot(X[None]-X[k],Y[:,None]-Y[j])<r+2]=False; return np.array([X[k],Y[j]])
                def put(p,h,s,m_,c_=0): a_=v if c_ else e; O.append((p[0],p[1],z+h,*s,*a_,m_))
                A=len(q)
                for _ in range(int(np.clip(A/3500,0,5))):            # field of ridge lights
                    p=spot(11.)
                    if p is None: break
                    for i in range(-2,3): put(p+v*i*3.6,.35,(8.,1.05,.35),lt); put(p+v*i*3.6,.80,(7.8,.75,.16),gl); put(p+v*i*3.6,1.02,(7.8,.30,.10),gl)
                for _ in range(int(np.clip(A/1100,1,26))):           # air handlers with duct and small fans
                    p=spot(6.)
                    if p is None: break
                    l=rn.uniform(2.4,4.2); put(p,1.25,(l,1.25,1.0),[lt,gr][int(rn.integers(2))]); put(p,.12,(l+.3,1.4,.12),dk); put(p+e*(l+1.6),1.1,(1.6,.45,.42),gr); put(p+e*(l+3.),.75,(.45,.45,.75),gr); [put(p+e*q_,2.33,(.55,.55,.10),dk) for q_ in np.arange(-l+1.,l-.6,1.6)]; put(p+v*2.4,.3,(l+1.5,.07,.07),gr); put(p+v*2.65,.3,(l+1.5,.07,.07),gr)
                for _ in range(int(np.clip(A/2600,0,6))):            # row of cooling towers behind a low screen
                    p=spot(8.)
                    if p is None: break
                    for i in range(-2,3): put(p+e*i*2.7,1.7,(1.2,1.5,1.7),gr); put(p+e*i*2.7,3.5,(.85,.85,.12),dk)
                    put(p-v*2.7,1.6,(7.4,.06,1.5),lt); put(p+v*2.7,1.6,(7.4,.06,1.5),lt)
                for _ in range(int(np.clip(A/900,1,18))):            # small fans and hatches
                    p=spot(1.6,1.2)
                    if p is None: break
                    put(p,.45,(.5,.5,.45),gr); put(p,.95,(.65,.65,.08),dk)
                for _ in range(int(np.clip(A/3000,1,5))): 
                    p=spot(3.,1.)
                    if p is not None: put(p,.03,(3.,.5,.03),wk)
    if O: q=np.array(O,float); obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int))
    return na,len(O)
