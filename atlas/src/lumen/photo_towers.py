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
    li=pm(hx(0xe8e0d0),(1.5,1.35,1.02))
    for u,zz,w in((9.,.80,3.2),(13.5,.70,1.4),(28.,.72,3.0),(31.,.62,3.4),(33.,.55,2.8),(20.,.30,1.6),(12.,.18,2.4)): n.box(u,u+w,z+zz*H,z+zz*H+1.1,.02,.06,li)
    for u,zz in((20.,.33),(27.,.325),(29.6,.325),(12.,.21)): e.box(u,u+.9,z+zz*H,z+zz*H+1.5,.02,.06,li)
    e.box(np.arange(29.,45.,.9),np.arange(29.,45.,.9)+.55,z+.155*H,z+.155*H+.8,.03,.42,pm(hx(0xdfe6d8),(1.1,1.2,.95)))
    for w in(W[0],W[1],W[5]): w.box(0,w.l,z,top,-.6,.2,stone)
    cap(ring,top,add,pm(hx(0x3a3b3a))); e.box(9.5,37.,top,z+H+.6,-4.2,-3.2,pale); e.box(9.6,36.9,top+.2,z+H,-26.,-4.2,pm(hx(0x4a4a47))); e.box(38.2,45.,top,z+H-1.5,-14.,-6.,stone); return dict(w=e,u=(7.8,38.2),z=(z+7.5,top-1),skip=(m,m+3.4))
def lamps(m,cam,P,E,BI,O,zat,add,pm,gain):
    """lamps are points without a surface, so a mirror would not show them: each lamp in front of the mirror wall is put on it where the camera sees its image, if no building stands between"""
    w=m['w']; a=w.a; n=w.n; d=(P[:,:2]-a)@n; k=(d>4)&(d<900)&(np.hypot(*(P[:,:2]-a).T)<1100)&(E.max(1)>1); P,E,d=P[k].astype(float),E[k],d[k]; I=P.copy(); I[:,:2]-=2*d[:,None]*n; dc=(cam[:2]-a)@n; t=dc/(dc+d); M=cam+(I-cam)*t[:,None]; u=(M[:,:2]-a)@w.d; k=(u>m['u'][0])&(u<m['u'][1])&(M[:,2]>m['z'][0])&(M[:,2]<m['z'][1])&~((M[:,2]>m['skip'][0])&(M[:,2]<m['skip'][1])); P,E,M=P[k],E[k],M[k]
    x0,y0,x1,y1=(np.asarray(BI[q],'f8')-O[i%2] for i,q in enumerate(('x0','y0','x1','y1'))); j=np.nonzero((np.hypot((x0+x1)/2-a[0],(y0+y1)/2-a[1])<1100)&(np.asarray(BI['h'])>12))[0]; x0,y0,x1,y1,h=x0[j],y0[j],x1[j],y1[j],np.asarray(BI['h'])[j]; gz=zat((x0+x1)/2,(y0+y1)/2); T=[]; c=[]; ps=np.linspace(.03,.97,60)
    for p,e,q in zip(P,E,M):
        s=q+(p-q)*ps[:,None]; 
        if ((s[:,0,None]>x0+1)&(s[:,0,None]<x1-1)&(s[:,1,None]>y0+1)&(s[:,1,None]<y1-1)&(s[:,2,None]<gz+h)).any(): continue
        r=.16; A,B=q[:2]+n*.26-w.d*r,q[:2]+n*.26+w.d*r; z=q[2]; v=[np.r_[A,z-r],np.r_[B,z-r],np.r_[B,z+r],np.r_[A,z+r]]; T+=[[v[0],v[1],v[2]],[v[0],v[2],v[3]]]; col=e/max(e.max(),1e-6); c+=[pm(hx(0x101010),tuple(float(x) for x in col*min(6.,.35*gain*float(e.max())**.6)))]*2
    if T: add(np.array(T),0,np.array(c))
    return len(T)//2
def dark(ring,z,H,add,obox,pm):
    rn=np.random.default_rng(41); F=3.7; gl=pm(np.array([.34,.38,.42]),m=9); ln=pm(hx(0x8c9094)); li=pm(hx(0xe0e0dc),(.75,.78,.76)); o=outs(ring); zf=np.arange(z+4.,z+H-1,F)
    for i in range(len(ring)):
        w=Wall(ring[i],ring[(i+1)%len(ring)],o[i],add,obox,pm); w.panes(0,w.l,z,z+H,1.6,F/2,gl,rn); w.box(0,w.l,zf-.10,zf+.10,0,.35,ln); nc=int(w.l/3.2)
        for a in range(nc):
            k=zf[rn.random(len(zf))<.045]
            if len(k): w.box(a*3.2+.3,a*3.2+2.7,k+.9,k+2.4,.02,.05,li)
    cap(ring,z+H,add,pm(hx(0x2c2e30)))
KIND=dict(news=news,dark=dark)
