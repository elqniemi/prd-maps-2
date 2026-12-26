"""photo_towers.py: single towers of the views drawn after own observation (docs/views.md): footprint from the building data, storeys, frames, glass and crown as seen.
news  = tower with a mirror front between pale stone piers, dark ribbed glass on the other street side, stepped crown with a name board
dark  = tower of dark glass with thin pale floor lines, hardly any light"""
import numpy as np
hx=lambda h:np.array([((v+.055)/1.055)**2.4 if v>.04045 else v/12.92 for v in((h>>16&255)/255,(h>>8&255)/255,(h&255)/255)])
class Wall:
    """wall from a to b (plan, metres), outward to the side given by out"""
    def __init__(s,a,b,out,add,obox,pm): s.a=np.array(a,float); d=np.array(b,float)-s.a; s.l=float(np.hypot(*d)); s.d=d/s.l; n=np.array([s.d[1],-s.d[0]]); s.n=n if n@np.array(out)>0 else -n; s.add,s.obox,s.pm=add,obox,pm
    def box(s,u0,u1,z0,z1,o0,o1,p): # boxes in wall coordinates: along, height, outward
        u0,u1,z0,z1=np.broadcast_arrays(*(np.atleast_1d(np.asarray(v,float)) for v in(u0,u1,z0,z1))); c=s.a+s.d*((u0+u1)/2)[:,None]+s.n*(o0+o1)/2; s.obox(np.c_[c,(z0+z1)/2],np.c_[(u1-u0)/2,np.full(len(u0),abs(o1-o0)/2),(z1-z0)/2],s.d[0],s.d[1],p)
    def panes(s,u0,u1,z0,z1,w,h,p,rn,tilt=.0012,o=0.): # mirror panes, each a little out of true
        nu,nz=max(1,round((u1-u0)/w)),max(1,round((z1-z0)/h)); U,Z=np.meshgrid(np.linspace(u0,u1,nu+1)[:-1],np.linspace(z0,z1,nz+1)[:-1]); U,Z=U.ravel(),Z.ravel(); du,dz=(u1-u0)/nu,(z1-z0)/nz; t=rn.normal(0,tilt,(len(U),2)); q=lambda a,b:np.c_[s.a+s.d*(U+a*du)[:,None]+s.n*(o+(a-.5)*du*t[:,0]+(b-.5)*dz*t[:,1])[:,None],Z+b*dz]; A,B,C,D=q(0,0),q(1,0),q(1,1),q(0,1); s.add(np.concatenate([np.stack([A,B,C],1),np.stack([A,C,D],1)]),0,p)
def cap(ring,z,add,p):
    import shapely
    from shapely.ops import triangulate
    g=shapely.Polygon(ring); T=[np.array(t.exterior.coords)[:3] for t in triangulate(g) if g.contains(t.representative_point())]; add(np.array([np.c_[t,np.full(3,z)] for t in T]),0,p)
def outs(ring): # outward direction of each edge
    r=np.asarray(ring,float); q=np.roll(r,-1,0)-r; a=np.sum(r[:,0]*np.roll(r[:,1],-1)-np.roll(r[:,0],-1)*r[:,1]); return np.c_[q[:,1],-q[:,0]]*(1 if a>0 else -1)
def news(ring,z,H,add,obox,pm):
    rn=np.random.default_rng(87); F=3.6; top=z+H-7.; stone=pm(hx(0xb9b2a0)); pale=pm(hx(0xc9c2ae)); dk=pm(hx(0x15171a)); rib=pm(hx(0x8f8e86),m=2); mir=pm(np.array([.80,.84,.80]),m=8); dgl=pm(np.array([.42,.46,.48]),m=9); o=outs(ring); W=[Wall(ring[i],ring[(i+1)%6],o[i],add,obox,pm) for i in range(6)]; zf=np.arange(z+7.,top-1.,F)
    e=W[2]; e.box(0,7.6,z,top,-.6,.35,stone); e.box(6.5,7.62,zf+1.,zf+2.3,0,.40,dk); e.panes(7.6,38.4,z+7.,top,1.1,F/2,mir,rn); e.box(np.arange(7.7,38.5,1.1),np.arange(7.7,38.5,1.1)+.10,z+7.,top,0,.24,rib); e.box(7.6,38.4,z,z+7.,-.5,.05,dk); m=z+.62*(H-7); e.box(7.6,38.4,m,m+3.4,.05,.30,dk)
    e.box(38.4,e.l,z,top,-.6,.35,stone); e.box(39.1,e.l+.02,zf+.9,zf+2.5,0,.40,dk); e.box(7.6,38.4,top-.9,top+.6,0,.4,dk)
    c=W[3]; c.panes(0,c.l,z,top,1.1,F/2,dgl,rn); c.box(.6,c.l-.6,z+12.,z+18.,.02,.10,pm(hx(0x7a4a24),(.55,.21,.05)))
    n=W[4]; n.box(0,3.6,z,top,-.6,.35,stone); n.box(1.0,3.62,zf+.9,zf+2.4,0,.40,dk); n.panes(3.6,n.l,z,top,1.5,F/2,dgl,rn); k=np.arange(3.7,n.l,1.5); n.box(k,k+.12,z,top,0,.30,dk)
    r2=np.random.default_rng(18); rooms(n,3.8,n.l-.2,zf,r2,pm,.030,r2.random(len(zf))<.05,.03,.9,2.7,-1.3); rooms(e,8.,38.,zf[zf<z+.40*H],np.random.default_rng(77),pm,.03,None,.03,.9,2.7,-2.0); rooms(c,.8,c.l-.6,zf,r2,pm,.02,None,.03,.9,2.7,-1.4)
    e.box(np.arange(29.,45.,.9),np.arange(29.,45.,.9)+.55,z+.155*H,z+.155*H+.8,.03,.42,pm(hx(0xdfe6d8),(1.1,1.2,.95)))
    for w in(W[0],W[1],W[5]): w.box(0,w.l,z,top,-.6,.2,stone)
    cap(ring,top,add,pm(hx(0x3a3b3a))); e.box(9.5,37.,top,z+H+.6,-4.2,-3.2,pale); e.box(9.6,36.9,top+.2,z+H,-26.,-4.2,pm(hx(0x4a4a47))); e.box(38.2,45.,top,z+H-1.5,-14.,-6.,stone); return dict(w=e,u=(7.8,38.2),z=(z+7.5,top-1),skip=(m,m+3.4))
def lamps(m,cam,P,E,BI,O,zat,add,pm,gain):
    """lamps are points without a surface, so a mirror would not show them: each lamp in front of the mirror wall is put on it where the camera sees its image, if no building stands between"""
    w=m['w']; a=w.a; n=w.n
    if (cam[:2]-a)@n<=0 or w.l<3: return 0
    d=(P[:,:2]-a)@n; k=(d>4)&(d<900)&(np.hypot(*(P[:,:2]-a).T)<1100)&(E.max(1)>1); P,E,d=P[k].astype(float),E[k],d[k]; I=P.copy(); I[:,:2]-=2*d[:,None]*n; dc=(cam[:2]-a)@n; t=dc/(dc+d); M=cam+(I-cam)*t[:,None]; u=(M[:,:2]-a)@w.d; k=(u>m['u'][0])&(u<m['u'][1])&(M[:,2]>m['z'][0])&(M[:,2]<m['z'][1])&~((M[:,2]>m['skip'][0])&(M[:,2]<m['skip'][1])); P,E,M=P[k],E[k],M[k]
    x0,y0,x1,y1=(np.asarray(BI[q],'f8')-O[i%2] for i,q in enumerate(('x0','y0','x1','y1'))); j=np.nonzero((np.hypot((x0+x1)/2-a[0],(y0+y1)/2-a[1])<1100)&(np.asarray(BI['h'])>12))[0]; x0,y0,x1,y1,h=x0[j],y0[j],x1[j],y1[j],np.asarray(BI['h'])[j]; gz=zat((x0+x1)/2,(y0+y1)/2); T=[]; c=[]; ps=np.linspace(.03,.97,60)
    for p,e,q in zip(P,E,M):
        s=q+(p-q)*ps[:,None]; 
        if ((s[:,0,None]>x0+1)&(s[:,0,None]<x1-1)&(s[:,1,None]>y0+1)&(s[:,1,None]<y1-1)&(s[:,2,None]<gz+h)).any(): continue
        r=.16; A,B=q[:2]+n*.26-w.d*r,q[:2]+n*.26+w.d*r; z=q[2]; o_=np.r_[q[:2]+n*.26,z]; v=[o_+np.r_[w.d*np.cos(t)*r,np.sin(t)*r] for t in np.arange(8)/8*2*np.pi]; T+=[[o_,v[t],v[(t+1)%8]] for t in range(8)]; col=e/max(e.max(),1e-6); c+=[pm(hx(0x101010),tuple(float(x) for x in col*m.get('f',1.)*min(6.,.35*gain*float(e.max())**.6)))]*8
    if T: add(np.array(T),0,np.array(c))
    return len(T)//8
CW=[hx(v) for v in(0xe4e8e4,0xd4e4f0,0xffd8a0,0xffc070,0xf0f0e0)]
def rooms(w,u0,u1,zf,rn,pm,share=.05,dim=None,o=.02,y0=.9,y1=2.7,level=-1.05):
    """rooms of uneven width behind the glass; few are lit, some behind half drawn blinds, on a few floors a dim light in every room"""
    blind=pm(hx(0x8a8678),(.055,.050,.040)); bar=pm(hx(0x202224))
    for k in range(len(zf)):
        u=u0; run=0; same=None; dk=dim is not None and dim[k]
        while u<u1-.9:
            b=min(float(rn.choice([1.5,2.2,3.0,4.4,6.0],p=[.25,.3,.25,.13,.07])),u1-u); lit=rn.random()<(share if not run else .45); run=lit
            if lit or dk:
                if not lit or same is None: same=CW[rn.choice(5,p=[.34,.18,.2,.1,.18])]
                e=(.022 if not lit else float(rn.lognormal(level,.75)))*(.7+.6*rn.random()); c0=same/same.max(); a=y0+rn.uniform(0,.4) if lit else y0+.1; cut=a+(y1-a)*rn.uniform(.3,.8) if lit and rn.random()<.4 else y1
                w.box(u+.12,u+b-.12,zf[k]+a,zf[k]+cut,o,o+.02,pm(c0*.3,tuple(float(q) for q in c0*min(e,1.3))))
                if cut<y1: w.box(u+.12,u+b-.12,zf[k]+cut,zf[k]+y1,o,o+.03,blind)
                if lit and b>2.6: n=int(b/1.5); t=u+.12+(b-.24)*np.arange(1,n)/n; w.box(t-.05,t+.05,zf[k]+a,zf[k]+y1,o,o+.05,bar)
            u+=b+(.0 if rn.random()<.7 else .5)
def dark(ring,z,H,add,obox,pm):
    rn=np.random.default_rng(41); F=3.7; gl=pm(np.array([.42,.46,.50]),m=9); ln=pm(hx(0xb4b8bc)); o=outs(ring); zf=np.arange(z+4.,z+H-1,F); nf=len(zf); M=[]; dim=rn.random(nf)<.10
    for i in range(len(ring)):
        w=Wall(ring[i],ring[(i+1)%len(ring)],o[i],add,obox,pm); w.panes(0,w.l,z,z+H,1.6,F/2,gl,rn); w.box(0,w.l,zf-.14,zf+.14,0,.45,ln); M.append(dict(w=w,u=(.3,w.l-.3),z=(z+6,z+H-1),skip=(0,0),f=.30))
        rooms(w,.3,w.l-.3,zf,rn,pm,.05,dim)
    cap(ring,z+H,add,pm(hx(0x2c2e30))); return M
KIND=dict(news=news,dark=dark)
