"""Lingnan temple / clan-hall parts: brick walls on a stone base, ribbed glazed roofs, ceramic figure ridges, open porticoes, granite paving.
Local frame of a hall: x along the ridge, front = -y. Heights and member sizes are estimates unless a caller passes published ones."""
from kit import *
BRICK='#8d8c86'; STONE='#b3aea2'; PAVE='#b9b4a7'; TIMB='#6a3428'; LIME='#d5d1c5'; DARK='#2a2622'
GREEN=('#3f7a58','#4a8763','#386f50','#558f6c'); GREY=('#6c706c','#757a75','#626662','#7d817b')
POT=[rgb(q)*.8+rgb('#7d7a55')*.2 for q in('#3f7f5c','#5a8a5f','#c98a3c','#c98a3c','#4f8f6a','#3f7f5c','#3d6f9c','#e6e0cf','#a8562f','#d9b25a')]
WARM=(1.,.62,.32)
def wall(o,x0,y0,x1,y1,z0,z1,th=.45,base=.9,c=BRICK,cs=1.2,top=None):
    """straight wall between two points: stone base, brick above in 1.2 m x .6 m fields of slightly different tone"""
    p,q=np.array([x0,y0],float),np.array([x1,y1],float); L=np.hypot(*(q-p)); u=(q-p)/L; n=np.array([u[1],-u[0]])*th/2; k=max(1,round(L/cs)); zz=[z0]+([z0+base] if base else [])+list(np.linspace(z0+base,z1,max(2,int((z1-z0-base)/.6)+1))[1:])
    for s in(1,-1):
        a,b=(p,q) if s>0 else (q,p); X=a+(b-a)*np.linspace(0,1,k+1)[:,None]+n*s; P=np.array([np.c_[X,np.full(k+1,z)] for z in zz]); C=rgb(c)*(1+o.rng.normal(0,.035,(len(zz)-1,k,1)))
        if base: C[0]=rgb(STONE)*(1+o.rng.normal(0,.03,(k,1)))
        o.grid(P,np.clip(C,0,255))
    for e,d in((p,-1),(q,1)):
        w=np.array([e+n*-d,e+n*d]) ; P=np.array([np.c_[w[::-1] if d>0 else w[::-1],[z,z]] for z in zz]); C=np.repeat(rgb(c)[None,None],len(zz)-1,0).copy(); C[0]=rgb(STONE) if base else C[0]; o.grid(P,C,double=False)
    r=np.array([p+n,p-n,q-n,q+n]); o.cap(r,z1,c if top is None else top)
def ribs(o,X,qm,fn,cols,k,pit=.3,h=.09,lit=None):
    """tile rows: X rib starts, qm(x) upper end, fn(x,q)->xyz; pan strip and roll as a low triangle profile"""
    for x in X:
        g=rgb(cols[o.rng.integers(len(cols))]); q1=min(qm(x+pit*.5),1.)
        if q1<.02: continue
        q=np.linspace(0,q1,max(2,int(np.ceil(k*q1))+1)); s=[(0,0),(.45,0),(.725,h),(1,0)]; P=np.array([[fn(x+a*pit,b)+[0,0,z] for a,z in s] for b in q]); f=np.array([.80,1.06,.96]); C=g*f[None,:,None]*np.linspace(1.03,.93,len(q)-1)[:,None,None]; o.grid(P,np.clip(C,0,255))
def ridge(o,L,z,h=1.5,th=.5,cell=.36,y=0,end=True,cap='#3f7f5c'):
    """ceramic ridge: figure band in cells of c. .4 m with relief between two glazed courses, on a plaster foot"""
    if h<1: o.box(0,y,L,th*.6,z-.25,z+h*.75,'#a5a297'); return o.box(0,y,L,th*.8,z+h*.75,z+h,cap)          # plain ridge of small and side buildings
    o.box(0,y,L,th*.8,z-.25,z+.18,LIME); o.box(0,y,L,th,z+.18,z+.32,'#3f7f5c'); hb=h-.32-.16; nx=max(4,int(L/cell)); nz=max(2,round(hb/cell)); w=L/nx; dz=hb/nz
    for i in range(nx):
        f=abs(i+.5-nx/2)/(nx/2)
        for j in range(nz):
            c=POT[o.rng.integers(len(POT))]*o.rng.uniform(.82,1.1); o.box(-L/2+(i+.5)*w,y,w,th*o.rng.uniform(.55,1.05),z+.32+j*dz,z+.32+(j+1)*dz,np.clip(c,0,255))
    o.box(0,y,L,th,z+h-.16,z+h,'#c98a3c')
    if end:
        for s in(-1,1): o.pipe([[s*(L/2-1.1),y,z+h-.1],[s*(L/2-.5),y,z+h+.55],[s*(L/2-.35),y,z+h+1.15],[s*(L/2-.75),y,z+h+1.5]],[.24,.22,.15,.05],'#3f7f5c',0,5)   # fish finial, outline only
        o.ball(0,y,z+h+.42,.32,'#c0452f',0,8,5); o.revolve([(.16,z+h-.02),(.3,z+h+.1),(.1,z+h+.2)],'#c98a3c',0,8,0,y)
def roof(o,w,d,z,h,style='xieshan',cols=GREEN,rh=1.5,sag=.10,lift=.10,k=6,cr=LIME,cx=0,cy=0,pit=.3,under=TIMB,ends=True,rl=None,glow=None):
    """w,d = eaves. xieshan: hip-and-gable, ying: hard gable. Tile rows, light mortar hips, ceramic main ridge of height rh"""
    W,D=w/2,d/2; G=(W-d*.24) if style=='xieshan' else W; t=np.linspace(0,1,33); pf=t-sag*3.6*t*(1-t); up=lift*h*2 if style=='xieshan' else 0
    H=lambda q:np.interp(q,t,pf); Z=lambda q,e:z+h*H(q)+min(1,abs(e))**4*up*(1-q)**2
    r=Mesh(7); r.rng=o.rng
    for s in(1,-1):
        if style=='xieshan': qm=lambda x:1. if abs(x)<=G else .5*(W-abs(x))/(W-G)
        else: qm=lambda x:1.
        fn=lambda x,q:np.array([x*s,-s*D*(1-q),Z(q,x/(W+(G-W)*min(1,q/.5)) if style=='xieshan' else 0)]); n=max(1,round(w/pit)); ribs(r,-W+np.arange(n)*w/n,qm,fn,cols,k,w/n)
        if style=='xieshan':
            fn2=lambda y,q:np.array([s*(W+(G-W)*min(1,q/.5)),y*s,Z(q,y/(D*(1-q)))]); n=max(1,round(d/pit)); ribs(r,-D+np.arange(n)*d/n,lambda y:min(.5,1-abs(y)/D),fn2,cols,k,d/n)
            z5=Z(.5,0); r.add([[s*G,-s*D*.5,z5],[s*G,s*D*.5,z5],[s*G,0,z+h]],[[0,1,2]],BRICK); r.pipe([[s*G+s*.05,-D*.5,z5],[s*G+s*.05,0,z+h],[s*G+s*.05,D*.5,z5]],.16,cr,0,4)
            for u in(1,-1): r.pipe([[s*(W+(G-W)*q*2),u*D*(1-q),Z(q,1)+.12] for q in np.linspace(0,.5,6)],.17,cr,0,4,True); r.pipe([[s*G,u*D*(1-q),Z(q,0)+.12] for q in np.linspace(.5,1,6)],.17,cr,0,4)
        else:
            for u in(1,-1): r.pipe([[s*(W-.2),u*D*(1-q),Z(q,0)+.14] for q in np.linspace(0,1,8)],.2,cr,0,4,True)
    e=.16                                                                                      # eave board and soffit
    for s in(1,-1):
        xs=np.linspace(-1,1,13); a=np.array([[x*W*s,-s*D,z+abs(x)**4*up] for x in xs]); r.grid(np.array([a-[0,0,e+.12],a]),np.where(np.arange(12)[None,:,None]%2,rgb('#4f7f62') if cols is GREEN else rgb('#8b8e88'),rgb(LIME)*.9))
        if style=='xieshan': a=np.array([[s*W,y*D*s,z+abs(y)**4*up] for y in xs]); r.grid(np.array([a-[0,0,e+.12],a]),rgb(LIME)*.86)
    if glow is not None:
        with r.lit(WARM,glow): r.cap(rect(w*.985,d*.985),z-.2,under,down=True)
    else: r.cap(rect(w*.985,d*.985),z-.2,under,down=True)
    if rh: ridge(r,(2*G if rl is None else rl)-.3,z+h,rh,end=ends,cap='#3f7f5c' if cols is GREEN else '#5d615d')
    o.inst(r,cx,cy)
def brackets(o,w,d,z0,z1,sp=1.1,c=('#7a4030','#4f6f5e'),glow=.10):
    """bracket sets under the eaves as a row of stepped blocks"""
    with o.lit(WARM,glow):
        for L,s,ax in((w,-d/2,0),(w,d/2,0),(d,-w/2,1),(d,w/2,1)):
            n=max(2,int(L/sp))
            for i in range(n):
                u=-L/2+(i+.5)*L/n
                for j in range(3): a=.34+.2*j; zz=z0+(z1-z0)*np.array([j/3,(j+1)/3]); p=(u,s) if ax==0 else (s,u); o.box(*p,*((a,.5+.35*j) if ax==0 else (.5+.35*j,a)),zz[0],zz[1]-.02,c[(i+j)%2])
def column(o,x,y,z0,z1,c=STONE,r=.24,glow=None):
    o.box(x,y,r*3,r*3,z0,z0+.35,STONE); 
    if glow: 
        with o.lit(WARM,glow): o.pipe([[x,y,z0+.35],[x,y,(z0+z1)/2]],r,c,0,8)
        o.pipe([[x,y,(z0+z1)/2],[x,y,z1]],r,c,0,8)
    else: o.pipe([[x,y,z0+.35],[x,y,z1]],r,c,0,8)
def door(o,x,y,w,h,z,arch=False,n=8,c=DARK,leaf='#7f2a20',glow=.22,fr=STONE):
    """opening in a wall that faces -y: frame, dark reveal, half-open door leaves, lit depth behind"""
    a=np.array([[-w/2,0],[w/2,0]]+([[w/2*np.cos(t),h-w/2+w/2*np.sin(t)] for t in np.linspace(0,np.pi,n+1)] if arch else [[w/2,h],[-w/2,h]])); b=a*[1+.5/w,1]+np.where(a[:,1:]>.01,[0,.25],0); K=len(a)
    f=lambda q,dy:np.c_[q[:,0]+x,np.full(K,y+dy),q[:,1]+z]
    o.add(f(b,-.12),[[0,i,i+1] for i in range(1,K-1)],fr); i=np.arange(K); 
    with o.lit(WARM,glow): o.add(f(a,-.16),[[0,i,i+1] for i in range(1,K-1)],c)
    for s in(-1,1): o.box(x+s*w*.43,y-.24,w*.14,.12,z,z+h*(.72 if arch else .94),leaf)
def hall(o,w,d,h,rh,style='xieshan',cols=GREEN,bays=5,pl=1.0,eave=1.4,front='open',back='wall',ridge_h=1.5,colc=STONE,inner=TIMB,br=True,sides=True,doors=None,glow=1.,dpt=2.4,pad=.8):
    """one hall: granite plinth with steps, brick side and rear walls, front row of stone columns, recessed front with doors; returns top"""
    o.box(0,0,w+pad*2,d+pad*2,0,pl,STONE,0,0,PAVE)
    for j in range(max(1,round(pl/.16))): n=max(1,round(pl/.16)); o.box(0,-(d/2+pad+.32*(n-j)/2),w*.42,.32*(n-j),pl*j/n,pl*(j+1)/n,'#bdb8ab')
    zt=pl+h; bz=.9 if br else .25; W,D=w/2,d/2; yf=-D+dpt
    if sides: wall(o,-W,D,-W,yf-.2,pl,zt); wall(o,W,yf-.2,W,D,pl,zt)
    if back=='wall': wall(o,W,D,-W,D,pl,zt)
    xb=np.linspace(-W,W,bays+1); mid=(xb[:-1]+xb[1:])/2; bw=w/bays
    if front!='open': wall(o,-W,yf,W,yf,pl,zt,c='#a9a69b' if front=='granite' else BRICK)
    else:
        with o.lit(WARM,.05*glow): o.box(0,D-.5,w-1,.1,pl,zt,'#4a2f26'); o.cap(rect(w-1,d-dpt-.8,0,dpt/2),pl+.02,'#6b665b')
        with o.lit(WARM,.30*glow):                                                               # altar niche, gilded
            o.box(0,D-1.6,bw*1.3,1.4,pl+.1,pl+h*.62,'#8a5a2a'); o.box(0,D-2.35,bw*1.0,.1,pl+.9,pl+h*.5,'#c79a48')
        for x in xb[1:-1]:
            for y in np.linspace(yf+.2,D-2.4,max(2,int(d/4.5))): o.pipe([[x,y,pl],[x,y,zt]],.24,inner,0,7)
        for x in(mid[0],mid[-1]): wall(o,x-bw/2+.2,yf,x+bw/2-.1,yf,pl,zt)
    for x,dw,dh,ar in(doors or []): door(o,x,yf-.24,dw,dh,pl,ar,glow=.22*glow)
    for x in xb: column(o,x,-D+.25,pl,zt-bz*.6,colc,.23,glow=.05*glow if glow else None)
    with o.lit(WARM,.10*glow): o.box(0,-D+.25,w,.3,zt-bz-.35,zt-bz,'#7a3a2c'); o.box(0,-D+.22,w*.98,.12,zt-bz-.75,zt-bz-.35,'#b08a4a')      # tie beam and carved board
    o.box(0,0,w-.4,d-.4,zt-.35,zt-.3,'#4a2f26',bottom=True)
    if br: brackets(o,w+.3,d+.3,zt-bz,zt,glow=.10*glow)
    if style=='ying':
        for s in(-1,1):                                                                          # hard gable: brick to the roof line, dark plaster band under the verge
            t=np.linspace(0,1,9); pf=t-.10*3.6*t*(1-t); Y=np.r_[-(D+eave*.5)*(1-t),((D+eave*.5)*(1-t))[::-1][1:]]; Zz=zt+rh*np.r_[pf,pf[::-1][1:]]; x=s*(W+.24)
            v=np.c_[np.full(17,x),Y,Zz]; v0=np.c_[np.full(17,x),Y,np.full(17,zt-.3)]; P=np.array([v0,v]); o.grid(P,BRICK,flip=s<0); o.grid(np.array([v-[0,0,.55],v+[0,0,.05]])+[s*.05,0,0],'#4b4d4b',flip=s<0)
            o.grid(np.array([v-[0,0,.72],v-[0,0,.55]])+[s*.06,0,0],'#dcd8cc',flip=s<0)
        roof(o,w+.7,d+eave*1.0,zt,rh,'ying',cols,ridge_h,glow=.06*glow,sag=.10)
    else: roof(o,w+eave*2,d+eave*2,zt,rh,'xieshan',cols,ridge_h,glow=.10*glow)
    return zt+rh+ridge_h
def paving(o,ring,z,sx=1.6,sy=.8,a=0,c=PAVE):
    """granite slabs inside a ring, courses along x of the frame turned by a"""
    g=Polygon(rot(np.asarray(ring,float),-a)); x0,y0,x1,y1=g.bounds; o.extr(Polygon(ring),0,z-.02,c)
    for j,y in enumerate(np.arange(y0,y1,sy)):
        for x in np.arange(x0-(j%2)*sx/2,x1,sx):
            q=sbox(x+.02,y+.02,x+sx-.02,y+sy-.02).intersection(g)
            if q.geom_type=='Polygon' and q.area>.1: o.cap(rot(ccw(np.array(q.exterior.coords)),a),z,np.clip(rgb(c)*o.rng.normal(1,.05),0,255))
def put(M,o,p,a,z=0): M.inst(o,p[0],p[1],z,a)
