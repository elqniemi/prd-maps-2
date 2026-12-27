"""vessels.py: detailed vessels and sea marks for the path-traced views. Same call form and origin as the simple ones: every function returns (triangles [n,3,3], material index);
x = bow (ferry: both ends alike, +x is the way it runs), y = port, z 0 = water line, metres.
ferry(pm) for meshes.ferry, barge(pm) for meshes.barge, junk(pm) for extras.junk, buoy(pm,row) for the body in seamarks.draw (row: kind, shape, colour, pattern, top, topcol, light as in seamarks.parquet;
gives triangles, materials and the height of the lantern). lamps(name): deck lamps of a vessel as rows x,y,z,r,g,b,nx,ny,nz,kind,radius (kind as in lights.bin), only for the night.
Sources (read as search summaries): Star Ferry boats double-ended, green and white, wheelhouse at each end, timber seats, one funnel for show (starferry.com.hk, Wikipedia); 35.61 m overall for one of them (EPD Pilot Green
Transport Fund report). Junk 28 m, three crimson battened sails (Wikipedia, Aqua Luna). Derrick barges of Hong Kong 42 x 16 to 53 x 21 m (ship lists). Everything else, among it all heights, is by rule after the usual build of such boats.
No names, no emblems."""
import numpy as np
from meshes import hx
V=lambda *a: np.array(a,float)
def nrm(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
class G:
    def __init__(s): s.T=[];s.K=[]
    def quads(s,a,b,c,d,p):
        a,b,c,d=np.broadcast_arrays(*[np.atleast_2d(np.asarray(q,float)) for q in(a,b,c,d)]); s.T.append(np.stack([a,b,c,a,c,d],1).reshape(-1,3,3)); s.K.append(np.repeat(np.broadcast_to(p,(len(a),)),2))
    def tris(s,t,p): t=np.asarray(t,float).reshape(-1,3,3); s.T.append(t); s.K.append(np.broadcast_to(p,(len(t),)))
    def grid(s,P,p):                                     # P [n,m,3]; p: one material or one per cell [n-1,m-1]
        p=np.broadcast_to(p,(P.shape[0]-1,P.shape[1]-1)).ravel(); f=lambda q: q.reshape(-1,3); s.quads(f(P[:-1,:-1]),f(P[1:,:-1]),f(P[1:,1:]),f(P[:-1,1:]),p)
    def boxes(s,c,h,p,a=(1,0,0),up=(0,0,1)):              # many boxes: centre, half sizes, own long axis
        c=np.atleast_2d(np.asarray(c,float)); n=len(c); h=np.broadcast_to(np.asarray(h,float),(n,3)); a=nrm(np.broadcast_to(np.asarray(a,float),(n,3))); w=np.broadcast_to(np.asarray(up,float),(n,3)); b=nrm(np.cross(w,a)); w=np.cross(a,b)
        q=lambda i,j,k: c+a*(h[:,:1]*i)+b*(h[:,1:2]*j)+w*(h[:,2:]*k); p=np.broadcast_to(p,(n,))
        for f in(((1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)),((-1,1,-1),(-1,-1,-1),(-1,-1,1),(-1,1,1)),((1,1,-1),(-1,1,-1),(-1,1,1),(1,1,1)),((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)),((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)),((-1,1,-1),(1,1,-1),(1,-1,-1),(-1,-1,-1))): s.quads(*[q(*e) for e in f],p)
    def box(s,x0,y0,z0,x1,y1,z1,p): s.boxes([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2],[abs(x1-x0)/2,abs(y1-y0)/2,abs(z1-z0)/2],p)
    def tube(s,P,r,p,n=6,cap=False):
        P=np.asarray(P,float); r=np.broadcast_to(r,(len(P),)); t=nrm(np.gradient(P,axis=0)); u=np.array([0,0,1.]) if abs(t[0,2])<.9 else np.array([1.,0,0]); A=np.zeros_like(P)
        for i in range(len(P)): u=u-t[i]*(u@t[i]); u=u/np.linalg.norm(u); A[i]=u
        B=np.cross(t,A); g=np.linspace(0,2*np.pi,n+1); R=P[:,None]+(A[:,None]*np.cos(g)[None,:,None]+B[:,None]*np.sin(g)[None,:,None])*r[:,None,None]; s.grid(R,p)
        if cap:
            for i in(0,-1): s.tris(np.stack([np.broadcast_to(P[i],(n,3)),R[i,:-1],R[i,1:]],1),p)
    def rods(s,A,B,r,p,n=4):                              # many straight rods at once
        A,B=np.broadcast_arrays(np.atleast_2d(np.asarray(A,float)),np.atleast_2d(np.asarray(B,float))); d=nrm(B-A); u=np.where(np.abs(d[:,2:])<.9,V(0,0,1),V(1,0,0)); e=nrm(np.cross(d,u)); f=np.cross(d,e); g=np.linspace(0,2*np.pi,n+1)+np.pi/n; r=np.broadcast_to(np.asarray(r,float),(len(A),))[:,None]; p=np.broadcast_to(p,(len(A),))
        for k in range(n): o=lambda q: (e*np.cos(g[q])+f*np.sin(g[q]))*r; s.quads(A+o(k),A+o(k+1),B+o(k+1),B+o(k),p)
    def lathe(s,prof,p,c=(0,0,0),n=18,ax=None):
        prof=np.asarray(prof,float); g=np.linspace(0,2*np.pi,n+1); R=np.stack([prof[:,:1]*np.cos(g),prof[:,:1]*np.sin(g),np.broadcast_to(prof[:,1:],(len(prof),n+1))],2)
        if ax is not None: a=nrm(np.asarray(ax,float)); u=nrm(np.cross(a,V(0,0,1) if abs(a[2])<.9 else V(1,0,0))); R=R[...,:1]*u+R[...,1:2]*np.cross(a,u)+R[...,2:]*a
        s.grid(R+np.asarray(c,float),p)
    def ball(s,c,r,p,n=14,m=8,sq=(1,1,1)): u=np.linspace(-np.pi/2,np.pi/2,m+1); g=np.linspace(0,2*np.pi,n+1); s.grid(np.stack([np.outer(np.cos(u),np.cos(g)),np.outer(np.cos(u),np.sin(g)),np.outer(np.sin(u),np.ones(n+1))],2)*r*np.asarray(sq)+np.asarray(c,float),p)
    def ring(s,c,ax,R,r,p,n=16,m=6,col2=None):            # life ring, tyre; col2: colour of every fourth part
        a=nrm(np.asarray(ax,float)); u=nrm(np.cross(a,V(0,0,1) if abs(a[2])<.9 else V(1,0,0))); w=np.cross(a,u); g=np.linspace(0,2*np.pi,n+1); h=np.linspace(0,2*np.pi,m+1); d=np.cos(g)[:,None]*u+np.sin(g)[:,None]*w
        P=np.asarray(c,float)+d[:,None]*(R+r*np.cos(h))[None,:,None]+a*(r*np.sin(h))[None,:,None]; k=np.full((n,m),p); 
        if col2 is not None: k[np.arange(n)%4==0]=col2
        s.grid(P,k)
    def fan(s,P,p): P=np.asarray(P,float); s.tris(np.stack([np.broadcast_to(P.mean(0),P[:-1].shape),P[:-1],P[1:]],1),p)
    def out(s):
        T,K=np.concatenate(s.T),np.concatenate(s.K).astype(int); k=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)>1e-8; return T[k],K[k]
# ---- closed outline of a deck, walls and rails along it -----------------------------------------------------------------------------
def oval(l,w,q=5.,r=2.,m=200):
    a=np.linspace(0,np.pi,1500); x=l*np.sign(np.cos(a))*np.abs(np.cos(a))**.6; y=w*np.maximum(1-np.abs(x/l)**q,0)**(1/r); P=np.r_[np.c_[x,y],np.c_[-x,-y][1:]]; d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; t=np.linspace(0,d[-1],m+1); return np.c_[np.interp(t,d,P[:,0]),np.interp(t,d,P[:,1])]
def normals(P): t=nrm(np.roll(P[:-1],-1,0)-np.roll(P[:-1],1,0)); n=np.c_[t[:,1],-t[:,0]]; return np.r_[n,n[:1]]
def band(g,P,z0,z1,p,o=.05,i=-.05,keep=None,pin=None):
    n=normals(P); f=lambda e,z: np.c_[P+n*e,np.broadcast_to(z,(len(P),))]; k=np.ones(len(P)-1,bool) if keep is None else keep((P[:-1]+P[1:])/2); A,B,C,D=f(o,z0),f(o,z1),f(i,z1),f(i,z0)
    for a,b,q in((A,B,p),(B,C,p),(C,D,p if pin is None else pin),(D,A,p)): s=lambda e,j: e[j:len(e)-1+j][k]; g.quads(s(a,0),s(a,1),s(b,1),s(b,0),q)
def alongs(P,step,o=0.):                                  # points at equal distance on the outline with tangent and normal
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; m=int(round(d[-1]/step)); t=np.arange(m)*d[-1]/m; N=normals(P); f=lambda Q: np.c_[np.interp(t,d,Q[:,0]),np.interp(t,d,Q[:,1])]; n=nrm(f(N)); p=f(P)+n*o; return p,np.c_[-n[:,1],n[:,0]],n,d[-1]/m
def rail(g,P,z,p,hs=(.35,.7,1.05),step=1.5,r=.022,keep=None,post=None):
    k=np.ones(len(P)-1,bool) if keep is None else keep((P[:-1]+P[1:])/2)
    for h in hs: a=np.c_[P,np.broadcast_to(z,(len(P),))+h]; g.rods(a[:-1][k],a[1:][k],r if h<hs[-1] else r*1.5,p)
    q,_,_,_=alongs(P,step); q=q if keep is None else q[keep(q)]; g.rods(np.c_[q,np.full(len(q),float(np.min(z)))],np.c_[q,np.full(len(q),float(np.min(z))+hs[-1])],r*1.3,post if post is not None else p)
def c3(p,z): return np.c_[p,np.broadcast_to(z,(len(p),))]
def steps(g,a,b,w,p,pr,n=11):                             # open stairs with handrails between two points in one vertical plane
    a,b=V(*a),V(*b); d=(b-a)[:2]; d=d/np.hypot(*d); y=V(-d[1],d[0],0); t=(np.arange(n)+.5)/n; g.boxes(a+(b-a)*t[:,None],[.14,w/2,.02],p,a=(*d,0))
    for s in(-1,1): g.boxes((a+b)/2+y*s*w/2,[np.linalg.norm(b-a)/2,.02,.10],p,a=b-a); g.rods(a+y*s*w/2+V(0,0,.95),b+y*s*w/2+V(0,0,.95),.024,pr); g.rods(a+(b-a)*t[::3,None]+y*s*w/2,a+(b-a)*t[::3,None]+y*s*w/2+V(0,0,.95),.018,pr)
def figure(g,c,h,p,skin,hair,sit=True,rn=None):           # passenger without a face: rounded trunk, head with hair, legs
    x,y,z=c; b=.62 if sit else .62; z0=z if sit else z+.84; g.ball((x,y,z0+b*.45),.30,p,8,4,(.55,.72,1.05)); g.ball((x,y,z0+b+.18),.115,skin,6,4,(.95,.85,1.15)); g.ball((x-.015*h,y,z0+b+.215),.12,hair,6,4,(.95,.9,1.))
    for s in(-1,1): 
        if sit: g.rods((x,y+s*.09,z0+.02),(x+.38*h,y+s*.09,z0+.02),.075,hair,4); g.rods((x+.38*h,y+s*.09,z0+.02),(x+.40*h,y+s*.09,z0-.42),.055,hair,4)
        else: g.rods((x,y+s*.09,z),(x,y+s*.08,z+.9),.075,hair,4)
        g.rods((x,y+s*.22,z0+b*.72),(x+.18*h,y+s*.2,z0+b*.18),.045,p,4)
def navlight(g,pm,c,col,a0,a1,r=.075,h=.16,black=None):   # lamp that shines from a0 to a1 degrees (0 = ahead, + = port): lit lens in the sector, dark housing behind
    e=dict(red=((.4,.01,.01),(34,1.6,.6)),green=((.01,.28,.10),(1.2,26,9)),white=((.8,.8,.76),(30,28,23)))[col]; p=pm(*e); a=np.radians(np.linspace(a0,a1,max(4,int(abs(a1-a0)/18)))); c=np.asarray(c,float); f=lambda z,k=1.: c+np.c_[np.cos(a)*r*k,np.sin(a)*r*k,np.full(len(a),z)]
    A,B=f(-h/2),f(h/2); g.quads(A[:-1],A[1:],B[1:],B[:-1],p)
    if abs(a1-a0)<350:                                    # fins at the limits of the sector
        d=np.array([[np.cos(q),np.sin(q),0] for q in np.radians([a0,a1])]); g.boxes(c+d*(r+.13),[.14,.006,h/2+.03],black,d); b=np.radians(np.linspace(a1,a0+360,9)); F=lambda z: c+np.c_[np.cos(b)*r,np.sin(b)*r,np.full(9,z)]; A,B=F(-h/2),F(h/2); g.quads(A[:-1],A[1:],B[1:],B[:-1],black)
    g.lathe([(0,-h/2-.05),(r*1.25,-h/2-.05),(r*1.25,-h/2),(0,-h/2)],black,c,10); g.lathe([(0,h/2),(r*1.3,h/2),(r*1.1,h/2+.05),(0,h/2+.08)],black,c,10)
# ---- harbour ferry with two ends ------------------------------------------------------------------------------------------------------
ZL,ZU,ZR=1.85,4.40,6.95                                   # lower deck, upper deck, roof
def ferry(pm,double=True):
    g=G(); rn=np.random.default_rng(5); gr=pm(hx(0x1f5a41)); gr2=pm(hx(0x174534)); wh=pm(hx(0xece9de)); wh2=pm(hx(0xdcd8cb)); boot=pm(hx(0x4a1f1b)); blk=pm(hx(0x1b1c1d)); tim=pm(hx(0x5a4430)); teak=pm(hx(0x8f6238)); teak2=pm(hx(0x7a5230)); deck=pm(hx(0x6f6a5f)); rf=pm(hx(0xb9bcb5)); st=pm(hx(0xc9ccca),m=2); dk=pm(hx(0x3a3f40)); gl=pm((.55,.66,.66),m=1); ora=pm(hx(0xd9552a)); rope=pm(hx(0xb8a883)); ceil=pm(hx(0xe9e6da),(.36,.29,.17)); lamp=pm((.8,.8,.75),(7.5,6.3,4.2)); cv=pm(hx(0xcfc6a8)); skin=pm(hx(0xb98d70)); hair=pm((.02,.017,.015))
    cloth=[pm(hx(h)) for h in(0xd8d6d0,0x2c3440,0x5f7693,0x8a3b36,0xb99c62,0x3f5d4c,0x9ca3a8,0xc7a9a4)]
    sh=lambda x: ZL-.10+.34*(np.abs(x)/17)**2.4                                                   # sheer of the deck edge
    # hull: fine below, full above, stem and stern raked alike; every level a full outline
    s=np.sin(np.linspace(-1,1,57)*np.pi/2); lv=np.r_[np.linspace(0,.30,4),np.linspace(.36,1,10)]
    P=[]
    for v in lv: X=s*(13.3+3.7*v**.75); q=2.0+1.7*v; Y=(3.15+1.28*v**.62)*np.maximum(1-np.abs(s)**q,0)**(.95-.45*v); z=-1.+v*(sh(X)+1.); P.append(np.stack([X,Y,z],1))
    P=np.array(P); c=np.where(P[:-1,:-1,2].mean(1)<.12,boot,gr)
    for y in(1,-1): g.grid(P*[1,y,1],np.repeat(c[:,None],56,1))
    E=oval(17.,4.43,3.7,2.,120); band(g,E,sh(E[:,0])-.26,sh(E[:,0])-.02,tim,.17,0); band(g,E,sh(E[:,0])-.20,sh(E[:,0])-.08,blk,.22,.16)          # rubbing strake with rubber
    k=np.argmin(np.abs(lv-.62)); M=np.r_[P[k],(P[k]*[1,-1,1])[::-1]]; n=normals(np.r_[M[:,:2],M[:1,:2]])[:-1]; A=M.copy(); A[:,:2]+=n*.09; g.quads(A[:-1]+[0,0,.09],A[1:]+[0,0,.09],A[1:]-[0,0,.09],A[:-1]-[0,0,.09],tim); g.quads(A[:-1]+[0,0,.09],A[1:]+[0,0,.09],M[1:]+[0,0,.09],M[:-1]+[0,0,.09],tim)
    for e in(1,-1):                                       # screw aperture, rudder, stem bar, towing eye
        g.boxes([e*15.0,0,-.45],[.55,.05,.62],dk,(1,0,0)); g.rods((e*15.2,0,.1),(e*15.35,0,1.2),.09,dk,6); g.tube([(e*(13.3+3.7*v**.75)+e*.03,0,-1+v*(sh(np.array(17.))+1)) for v in np.linspace(0,1,9)],.07,gr2,6)
        for a in range(4): t=a*np.pi/2+.4; g.boxes([e*14.25,.42*np.cos(t),-.62+.42*np.sin(t)],[.05,.36,.13],pm(hx(0x8a6a3a),m=2),(e*1.,.35*np.sin(t),0),(0,np.cos(t),np.sin(t)) if abs(np.sin(t))>.5 else (0,0,1))
        for y in(-1,1): g.boxes([e*14.9,y*1.55,ZL+.42],[.16,.10,.03],dk); [g.lathe([(0,0),(.09,0),(.09,.30),(.13,.34),(.13,.40),(0,.40)],dk,(e*14.9+d,y*1.55,ZL+.05),8) for d in(-.2,.2)]
        g.ring((e*13.9,1.0,ZL+.08),(0,0,1),.32,.07,rope,14,5); g.ring((e*13.9,1.0,ZL+.18),(0,0,1),.28,.06,rope,14,5)
    g.fan(c3(E,ZL),deck)
    gate=lambda c0,w: (lambda q: ~((np.abs(np.abs(q[:,0])-c0)<w)&(np.abs(q[:,1])>1.5)))                                                       # gangway openings on both sides
    GL,GU=gate(6.6,1.05),gate(3.3,.85); E2=oval(16.75,4.36,3.9,2.,112)
    band(g,E2,sh(E2[:,0])-.05,ZL+.98,gr,.05,-.04,GL,wh2); band(g,E2,ZL+.98,ZL+1.05,teak,.10,-.09,GL)
    U=oval(15.7,4.30,6.,2.,112); R=oval(16.05,4.62,6.,2.,112); g.fan(c3(U,ZU),deck); g.fan(c3(oval(15.6,4.2,6.,2.,120),ZU-.12),ceil); band(g,U,ZU-.34,ZU+.05,wh,.09,-.10); band(g,U,ZU-.08,ZU+.0,gr,.12,.09)
    band(g,U,ZU+.05,ZU+.92,wh,.04,-.04,GU,wh2); band(g,U,ZU+.92,ZU+.99,teak,.09,-.08,GU); rail(g,U,ZU+.55,st,(.62,),2.2,.018,GU)
    band(g,U,ZR-.30,ZR,wh,.05,-.08); g.fan(c3(oval(15.6,4.2,6.,2.,120),ZR-.10),ceil); band(g,R,ZR-.03,ZR+.10,wh,.02,-.5); Rz=c3(R,ZR+.10); Q=Rz*[.86,.72,1]+[0,0,.16]; g.quads(Rz[:-1],Rz[1:],Q[1:],Q[:-1],rf); g.fan(Q,rf); band(g,R,ZR+.02,ZR+.06,gr,.035,.02)
    # posts, sliding shutters, sashes, rolled blinds
    for z0,z1,K,off in((ZL+1.05,ZU-.34,GL,.12),(ZU+.99,ZR-.30,GU,.02)):
        p,t,n,w=alongs(U,1.36,-off); m=len(p); k=K(p); g.boxes(c3(p,(z0+z1)/2)[k],[.055,.07,(z1-z0)/2],wh,c3(t,0)[k]); e=~k; g.boxes(c3(p,(z0+z1)/2-.5)[e],[.05,.06,(z1-z0)/2+.5],wh,c3(t,0)[e]); p2=np.roll(p,-1,0); mid=(p+p2)/2; tm=nrm(p2-p); nm=np.c_[-tm[:,1],tm[:,0]]; ln=np.hypot(*(p2-p).T); ok=K(mid)&k&np.roll(k,-1)
        g.rods(c3(p,z1-.36)[ok],c3(p2,z1-.36)[ok],.03,wh); g.rods(c3(p-nm*0,z0+.02)[ok],c3(p2,z0+.02)[ok],.03,wh)
        for i in range(m):
            if not ok[i]: continue
            a=np.r_[tm[i],0]; u=rn.random(); cen=lambda f,z: np.r_[p[i]*(1-f)+p2[i]*f,z]; inn=np.r_[nm[i],0]*(-.05 if nm[i]@p[i]>0 else .05)
            if abs(p[i,0])>13.6: 
                if u<.5: g.rods(cen(.06,z1-.44),cen(.94,z1-.44),.06,cv,6)
                continue
            if u<.30:                                     # louvred shutter pushed over half the bay
                f=.27 if u<.15 else .73; g.boxes([cen(f-.23,(z0+z1-.36)/2)+inn,cen(f+.23,(z0+z1-.36)/2)+inn],[.03,.02,(z1-.36-z0)/2],wh2,a); z=np.arange(z0+.08,z1-.40,.125); g.boxes(np.array([cen(f,v)+inn for v in z]),[ln[i]*.22,.012,.045],wh,a,nrm(V(-inn[1]*0+inn[0]*8,inn[1]*8,1.)))
            elif u<.72:                                   # glazed sash
                f=.27 if u<.5 else .73; g.boxes([cen(f-.23,(z0+z1-.36)/2)+inn,cen(f+.23,(z0+z1-.36)/2)+inn],[.025,.02,(z1-.36-z0)/2],wh,a); g.boxes([cen(f,z0+.04)+inn,cen(f,(z0+z1-.36)/2)+inn,cen(f,z1-.40)+inn],[ln[i]*.23,.018,.025],wh,a); A,B=cen(f-.22,z0+.05)+inn,cen(f+.22,z0+.05)+inn; h=V(0,0,z1-.41-z0); g.quads(A,B,B+h,A+h,gl)
            else: g.rods(cen(.05,z1-.44),cen(.95,z1-.44),.05+.03*rn.random(),cv,6)
    # gates, hinged gangways, timber fenders beside them
    for z,xs,w,y0 in((ZL,(-6.6,6.6),1.0,4.33),(ZU,(-3.3,3.3),.92,4.30)):
        for x in xs:
            for s_ in(-1,1):
                y=s_*(y0*(1-abs(x/16.75)**4)**.5 if z==ZL else y0); g.rods([(x-w,y,z+h) for h in(.25,.55,.85,1.08)],[(x+w,y,z+h) for h in(.25,.55,.85,1.08)],.022,st); g.rods([(x+d,y,z-.02) for d in np.linspace(-w,w,6)],[(x+d,y,z+1.08) for d in np.linspace(-w,w,6)],.018,st); g.boxes([x,y-s_*.55,z+.655],[w*.8,.03,.70],tim,(1,0,0),(0,s_*.35,1.))
                if z==ZL: g.boxes([[x+d,y+s_*.16,1.42] for d in(-1.6,-1.25,1.25,1.6)],[.10,.14,.55],tim); g.boxes([[x,y+s_*.06,ZL-.02]],[w,.12,.03],st)
    # benches: slatted seat and a back that swings over, on iron frames; seats stand crosswise with a passage in the middle
    for z,xm,ym in((ZL,11.4,3.72),(ZU,13.0,3.85)):
        xs=np.arange(-xm,xm+.1,1.0); xs=xs[~((np.abs(xs)<2.0)|((np.abs(np.abs(xs)-(6.6 if z==ZL else 3.3))<1.0)))]
        for x in xs:
            h=-1 if (x<0)^(rn.random()<.12) else 1; ym_=min(ym,(4.05*(1-abs(x/16)**4)**.5)-.35)
            for a,b in((.55,ym_),(-ym_,-.55)):
                c,l=(a+b)/2,(b-a)/2; g.boxes([[x+d,c,z+.45] for d in(-.15,0.,.15)],[.062,l,.014],teak); g.boxes([[x-h*.21-h*.03*j,c,z+.60+.13*j] for j in range(3)],[.012,l,.05],teak2); f=[a+.06,b-.06]; g.rods([(x-.16,y,z) for y in f],[(x-.16,y,z+.44) for y in f],.02,dk); g.rods([(x+.16,y,z) for y in f],[(x+.16,y,z+.44) for y in f],.02,dk); g.rods([(x+h*.02,y,z+.42) for y in f],[(x-h*.29,y,z+.92) for y in f],.018,dk)
                if rn.random()<.62:
                    for y in np.arange(a+.35,b-.2,.6):
                        if rn.random()<.29: figure(g,(x,y,z+.47),h,cloth[int(rn.integers(8))],skin,hair)
        g.rods([(x,s_*1.9,z) for x in np.arange(-xm,xm+.1,2.72) for s_ in(-1,1)],[(x,s_*1.9,z+2.45) for x in np.arange(-xm,xm+.1,2.72) for s_ in(-1,1)],.04,wh,6)
        top=(ZU-.14 if z==ZL else ZR-.12); g.boxes([[x,y,top-.05] for x in np.arange(-12.2,12.3,2.72) for y in(-1.0,1.0)],[.55,.05,.035],lamp); g.boxes([[x,y,top-.03] for x in np.arange(-12.2,12.3,2.72) for y in(-2.9,2.9)],[.30,.30,.05],pm(hx(0xc8c4b6)))
    for x in(-1.35,1.35): g.box(x-.45,-1.5,ZL,x+.45,1.5,ZU-.12,wh2)
    g.box(-.95,-1.1,ZL,.95,1.1,ZR-.1,wh2); g.boxes([[0,s_*1.11,ZU+1.0] for s_ in(-1,1)],[.42,.02,.95],teak2)                                        # casing below the funnel
    for e in(1,-1): steps(g,(e*4.6,-e*1.0,ZL),(e*2.0,-e*1.0,ZU),.8,dk,st); steps(g,(e*13.9,e*1.4,ZU),(e*13.1,e*1.4,ZR+.1),.55,dk,st,8)
    # wheelhouses: curved front with raked panes, wings, searchlight, horn
    zr=ZR+.18
    for e in(1,-1):
        cx=e*10.4; f=np.radians(np.linspace(-62,62,8)); F=lambda k,o=0.: np.c_[cx+e*((np.cos(f)-np.cos(f[0]))*2.5+1.05+k),np.sin(f)*(1.72+o)]; B=[(cx-e*1.05,1.50),(cx-e*1.05,-1.50)]
        O=lambda k,o=0.: np.r_[F(k,o),[B[0]],[B[1]],F(k,o)[:1]]
        lo,md,hi=c3(O(0),zr),c3(O(.0),zr+1.02),c3(O(.16,.02),zr+1.92); g.quads(lo[:-1],lo[1:],md[1:],md[:-1],wh); top=c3(O(.16,.02),zr+2.20); g.quads(hi[:-1],hi[1:],top[1:],top[:-1],wh); g.quads(md[8:9],md[9:10],hi[9:10],hi[8:9],wh); g.boxes([cx-e*1.07,.55,zr+.95],[.38,.02,.92],teak,(0,1,0)); ii=[0,1,2,3,4,5,6,7,9]; g.quads(md[ii],md[[i+1 for i in ii]],hi[[i+1 for i in ii]],hi[ii],gl); g.rods(md[:-1],hi[:-1],.045,wh,5); g.rods(md[:-1],md[1:],.045,teak,4); g.rods(md[7]*.5+md[8]*.5,hi[7]*.5+hi[8]*.5,.035,wh); g.rods(md[9]*.5+md[10]*.5,hi[9]*.5+hi[10]*.5,.035,wh)
        r=c3(O(.45,.22),zr+2.20); r[8]+=[-e*.25,.2,0]; r[9]+=[-e*.25,-.2,0]; r2=r+[0,0,.09]; g.quads(r[:-1],r[1:],r2[1:],r2[:-1],wh); g.fan(r2+[0,0,0],rf); g.fan(r,pm(hx(0xe9e6da),(.05,.04,.025))); g.rods(r2[:-1]+[0,0,.02],r2[1:]+[0,0,.02],.03,gr)
        g.box(cx+e*.55,-.95,zr,cx+e*1.15,.95,zr+.98,dk); g.ring((cx+e*.42,0,zr+1.0),(e,0,.25),.42,.03,teak,18,5); g.rods([(cx+e*.42,0,zr+1.0)]*4,[(cx+e*.42,.42*np.cos(a),zr+1+.42*np.sin(a)) for a in np.arange(4)*np.pi/2+.4],.018,teak); figure(g,(cx+e*.05,.15,zr),e,cloth[0],skin,hair,False)
        for s_ in(-1,1):                                  # wings
            g.boxes([cx+e*.35,s_*2.75,zr+.03],[.62,1.05,.04],deck); W=[(cx-e*.27,s_*1.75),(cx-e*.27,s_*3.8),(cx+e*.97,s_*3.8),(cx+e*.97,s_*1.75)]; W=np.array(W); A,Bz=c3(W,zr+.05),c3(W,zr+1.0); g.quads(A[1:3],A[2:4],Bz[2:4],Bz[1:3],wh); g.rods(Bz[:-1],Bz[1:],.03,teak); g.rods(A,Bz,.022,st); g.rods(c3(W[:1],zr+.5),c3(W[1:2],zr+.5),.018,st); g.boxes([cx+e*.35,s_*3.62,ZR+.05],[.05,.05,.12],st)
            navlight(g,pm,(cx+e*1.02,s_*3.86,zr+1.18),'red' if s_*e>0 else 'green',0 if s_>0 else -112,112 if s_>0 else 0,black=blk) if e>0 else g.box(cx+e*1.0-.08,s_*3.86-.08,zr+1.05,cx+e*1.0+.08,s_*3.86+.08,zr+1.3,blk)
            g.boxes([cx+e*1.32,s_*3.765,zr+1.18],[.52,.012,.12],blk); g.rods((cx+e*.95,s_*3.765,zr+1.),(cx+e*1.8,s_*3.765,zr+1.07),.014,st)
        g.lathe([(0,0),(.16,0),(.19,.30),(.21,.32),(0,.33)],st,(cx+e*.5,-.6,zr+2.62),12,ax=(e,0,-.12)); g.tube([(cx+e*.6,-.6,zr+2.3),(cx+e*.6,-.6,zr+2.6)],.03,st); g.lathe([(.03,0),(.04,.3),(.10,.5),(.13,.55)],pm(hx(0xb08a3a),m=2),(cx+e*.4,.7,zr+2.45),10,ax=(e,0,0)); g.rods((cx+e*.55,.7,zr+2.28),(cx+e*.55,.7,zr+2.45),.03,st)
        # mast: tapered, stays, yard, lamps
        mx=e*7.6; g.tube([(mx,0,zr),(mx,0,zr+2.5),(mx,0,zr+5.0)],[.085,.07,.045],wh,8,True); g.rods((mx,-1.0,zr+3.5),(mx,1.0,zr+3.5),.03,wh); g.rods([(mx,0,zr+4.6)]*4,[(mx-e*2.6,-2.9,zr),(mx-e*2.6,2.9,zr),(mx+e*1.4,-2.2,zr),(mx+e*1.4,2.2,zr)],.011,dk,3); g.rods([(mx,y,zr+3.5) for y in(-.8,.8)],[(mx-e*.5,y*1.6,zr+.9) for y in(-.8,.8)],.006,rope,3)
        g.rods([(mx+e*.0,.12,zr+.4+.33*i) for i in range(9)],[(mx,-.12,zr+.4+.33*i) for i in range(9)],.012,wh)
        if e>0: navlight(g,pm,(mx+.16,0,zr+4.55),'white',-112,112,black=blk); g.box(mx,-.05,zr+4.4,mx+.16,.05,zr+4.44,wh)
        else: g.lathe([(0,0),(.08,0),(.08,.18),(0,.22)],blk,(mx-.16,0,zr+4.4),8); g.box(mx-.16,-.05,zr+4.4,mx,.05,zr+4.44,wh)
        if e<0: g.boxes([mx,0,zr+3.05],[.10,.85,.05],wh,(0.35,.94,0),(0,0,1)); g.boxes([mx+.0,0,zr+2.9],[.16,.16,.12],wh); g.boxes([mx+.14,0,zr+2.78],[.24,.2,.02],st)
    navlight(g,pm,(-15.9,0,ZU+1.12),'white',112,248,black=blk)                                                                            # stern lamp
    # funnel for show, oval, with black top and rim; ventilators, rafts, rings, ladders, railing on the roof
    a=np.linspace(0,2*np.pi,29); O=lambda k,z: np.stack([1.25*k*np.cos(a),.92*k*np.sin(a),np.full(29,z)],1); lv=[(1.0,zr-.1),(.985,zr+1.1),(.97,zr+2.35),(.97,zr+2.35),(.955,zr+3.25),(1.02,zr+3.25),(1.02,zr+3.36),(.90,zr+3.36),(.88,zr+2.9)]; g.grid(np.array([O(*q) for q in lv]),np.repeat(np.array([wh,wh,wh,blk,blk,blk,blk,blk])[:,None],28,1)); g.fan(O(.88,zr+2.9),blk); g.grid(np.array([O(.99,zr+1.95),O(.985,zr+2.35)])*[1.012,1.012,1],gr); g.grid(np.array([O(1.08,zr-.05),O(1.06,zr+.18)]),wh2)
    g.rods([(1.18,-.18,zr+.2+.3*i) for i in range(10)],[(1.18,.18,zr+.2+.3*i) for i in range(10)],.014,st); g.rods([(1.24,y,zr) for y in(-.18,.18)],[(1.20,y,zr+3.3) for y in(-.18,.18)],.018,st); g.tube([(-.5,0,zr+3.0),(-.5,0,zr+3.75),(-.75,0,zr+3.95)],.07,blk,8)
    for x,y in((2.9,1.3),(2.9,-1.3),(-2.9,1.3),(-2.9,-1.3),(5.4,0),(-5.4,0)): d=1 if x>0 else -1; g.tube([(x,y,zr-.05),(x,y,zr+.55),(x+d*.08,y,zr+.72),(x+d*.26,y,zr+.80)],[.13,.13,.16,.22],wh2,10); g.ring((x+d*.26,y,zr+.80),(1,0,.2),.21,.02,wh2,12,4)
    for x in(4.4,-4.4,2.4,-2.4):                          # rafts in canisters on their cradles, with straps
        for s_ in(-1,1): g.lathe([(0,-.62),(.24,-.60),(.31,-.52),(.31,-.03),(.33,-.03),(.33,.03),(.31,.03),(.31,.52),(.24,.60),(0,.62)],wh,(x,s_*3.0,zr+.45),14,ax=(1,0,0)); g.boxes([[x+d,s_*3.0,zr+.09] for d in(-.35,.35)],[.04,.30,.12],st); [g.ring((x+d,s_*3.0,zr+.45),(1,0,0),.318,.012,dk,14,3) for d in(-.35,.35)]
    for x in(-11.,-5.6,0.,5.6,11.):
        for s_ in(-1,1): y=4.30*(1-abs(x/15.7)**6)**.5+.10; g.ring((x+.6,s_*y,ZU+.48),(0,1,0),.29,.065,ora,20,6,wh)
    for x in(-9.,9.): 
        for s_ in(-1,1): g.ring((x,s_*4.33*(1-abs(x/16.75)**3.9)**.5*1.03,ZL+.50),(0,1,0),.29,.065,ora,20,6,wh)
    R2=oval(14.6,3.95,6.,2.,84); rail(g,R2,ZR+.10,st,(.5,.95),1.6,.014)
    g.boxes([[x,0,zr+.24] for x in(-13.4,13.4)],[.35,.9,.24],wh2); g.boxes([[x,0,zr+.50] for x in(-13.4,13.4)],[.38,.93,.02],teak)          # lockers
    return g.out()
# ---- three-masted junk ------------------------------------------------------------------------------------------------------------------
def junk(pm):
    g=G(); rn=np.random.default_rng(9); wd=[pm(hx(h)) for h in(0x5a2f22,0x633526,0x522a1e,0x5e3223)]; lo=[pm(hx(h)) for h in(0x3a211a,0x40251d,0x351d17)]; seam=pm(hx(0x20120e)); dks=[pm(hx(h)) for h in(0x9a7a58,0x91714f,0xa28361)]; trim=pm(hx(0xb08a4a)); mast=pm(hx(0x6b4a33)); iron=pm(hx(0x2a2a2b)); rope=pm(hx(0xb8a27a)); wire=pm(hx(0x3a3835)); bat=pm(hx(0x54241a)); teak=pm(hx(0x7d5535)); cush=pm(hx(0x7e2a24)); glow=pm((.9,.8,.6),(3.,1.9,.9)); lan=pm(hx(0xa82c1e),(5.,.75,.28)); blk=pm(hx(0x1b1c1d)); st=pm(hx(0xc9ccca),m=2); ora=pm(hx(0xd9552a)); wh=pm(hx(0xe8e5da))
    sails=[pm(hx(h),e) for h,e in((0xa8321f,(.022,.0035,.0016)),(0xa02d1c,(.020,.003,.0015)),(0xb03a25,(.024,.004,.002)))]
    XB,XS=13.9,-13.6; f=lambda x: (x-XS)/(XB-XS)
    def hw(x): s=np.clip(f(np.asarray(x,float)),0,1); return np.where(s<.42,3.9*(1-.27*((.42-s)/.42)**2.),3.9*np.maximum(1-(np.maximum(s-.42,0)/.60)**2.5,.12)**.85)
    def zs(x): s=np.clip(f(np.asarray(x,float)),0,1); return 1.95+3.0*np.clip((.32-s)/.32,0,1)**1.5+1.8*np.clip((s-.66)/.34,0,1)**1.7
    X=np.linspace(XS,XB,47); n=len(X); lv=np.linspace(0,1,13)
    def sec(v,o=0.): s=f(X); rake=np.where(s>.8,(s-.8)*4.2*(1-v)*2.,0)+np.where(s<.1,-(.1-s)*9*(1-v)*.9,0); return np.stack([X-rake,(hw(X)*(.56+.44*v**.55)+o),-.95+v*(zs(X)+.95)],1)
    S=np.array([sec(v) for v in lv])
    for y in(1,-1):                                       # planks: butts shifted from strake to strake, own tone, dark seams
        c=np.array([[(lo if S[i,j,2]<.75 else wd)[int(q)%(3 if S[i,j,2]<.75 else 4)] for j,q in enumerate(np.repeat(rn.integers(0,12,20),5)[i%5:][:n-1])] for i in range(12)]); g.grid(S*[1,y,1],c)
        for v in lv[1:-1]: a=sec(v,.012)*[1,y,1]; g.quads(a[:-1]+[0,0,-.014],a[1:]+[0,0,-.014],a[1:]+[0,0,.014],a[:-1]+[0,0,.014],seam)
        for v,o,h,p in((.86,.07,.085,trim),(.70,.09,.10,wd[2]),(.50,.08,.08,wd[2])): g.grid(np.array([a+[0,y*k,z] for a in[sec(v)*[1,y,1]] for k,z in((0,h),(o,h),(o,-h),(0,-h))]),p)
        B0=np.stack([X,y*hw(X),zs(X)],1); B1=B0+[0,0,.72]; g.quads(B0[:-1],B0[1:],B1[1:],B1[:-1],np.array(wd)[rn.integers(0,4,n-1)]); k=B0-[0,y*.07,0]; k1=B1-[0,y*.07,0]; g.quads(k[:-1],k[1:],k1[1:],k1[:-1],wd[1]); g.grid(np.array([B1+[0,y*.09,-.03],B1+[0,y*.09,.06],B1+[0,-y*.14,.06],B1+[0,-y*.14,-.03]]),teak); q=np.arange(1,n,3); g.boxes((B0-[0,y*.12,-.34])[q],[.05,.05,.36],teak)
        for x in(-9.5,-3.,3.5,8.): g.ring((x,y*(float(hw(x))+.16),float(zs(x))*.55),(0,1,0),.36,.13,iron,14,6); g.rods((x,y*(float(hw(x))+.12),float(zs(x))*.55+.36),(x,y*(float(hw(x))+.03),float(zs(x))+.7),.015,rope)
        for x in(-6.,4.8): g.ring((x,y*(float(hw(x))+.12),float(zs(x))+.38),(0,1,0),.29,.06,ora,16,5,wh)
        for x in(-1.2,): g.boxes([[x,y*(float(hw(x))*(.56+.44*((.55+.36*i+.95)/(float(zs(x))+.95))**.55)+.04),.55+.36*i] for i in range(4)],[.25,.09,.02],teak)       # boarding cleats
    for i in(0,-1): A=S[:,i]; B=A*[1,-1,1]; g.quads(A[:-1],A[1:],B[1:],B[:-1],np.array([wd[k%4] for k in range(12)]))                       # stern and bow boards
    zt=float(zs(XS)); y0=float(hw(XS)); g.boxes([[XS-.03,0,zt+.36]],[.05,y0,.38],wd[1]); g.boxes([[XS-.06,0,zt+.80]],[.10,y0+.15,.06],teak); g.boxes([[XS-.10,0,zt-.9]],[.04,y0*.80,.42],wd[3]); g.boxes([[XS-.15,s*(y0*.40),zt-.9] for s in(-1,1)],[.02,y0*.30,.24],glow); g.rods([(XS-.18,s*y0*.40+d,zt-1.14) for s in(-1,1) for d in(-.35,0,.35)],[(XS-.18,s*y0*.40+d,zt-.66) for s in(-1,1) for d in(-.35,0,.35)],.022,teak); g.boxes([[XS-.12,0,zt-.42],[XS-.12,0,zt-1.38]],[.06,y0*.84,.045],trim)
    zb=float(zs(XB)); g.boxes([[XB+.02,0,zb+.36]],[.05,float(hw(XB)),.40],wd[1]); g.rods((XB-1.6,0,zb+.75),(XB+1.7,0,zb+1.35),.10,mast,8)
    Y=np.linspace(-1,1,17); D=np.stack([np.stack([X,hw(X)*y*.985,zs(X)+.02],1) for y in Y]); g.grid(D,np.array([[dks[(i*7+(j+i*2)//5*3)%3] for j in range(n-1)] for i in range(16)]))                       # deck planks
    # rudder with holes on the sternpost: post, straps and front edge of the blade follow the raking stern boards and touch them; tiller, tackle
    xp=lambda z: XS+.81*(1-(z+.95)/(zt+.95))-.09
    for z in np.linspace(-1.2,1.9,9): g.boxes([[xp(z+.16)-(.78 if z<1 else .5),0,z+.16]],[.78 if z<1 else .5,.045,.165],lo[int(z*3)%3])
    g.boxes([[xp(z+.1)-(.62 if z<1 else .42),s*.05,z+.1] for z in(-.6,.4,1.4) for s in(-1,1)],[.72,.012,.035],iron); g.boxes([[xp(.02+.42*j)-1.08+.36*i,s*.047,.02+.42*j] for i in range(3) for j in range(2) for s in(-1,1)],[.07,.004,.07],seam,(1,0,1),(-1,0,1)); g.rods((xp(-1.15),0,-1.15),(xp(zt)-.10,0,zt+1.15),.11,mast,8); g.rods((xp(zt)-.10,0,zt+1.05),(XS+2.3,0,zt+1.0),.05,mast,6)
    # stern house with lattice windows, upper deck, railings, awning; midship cabin roof on posts, benches, lamps
    zz=float(zs(-10.6)); H=zz+2.15; hx0,hx1=-12.9,-6.3; w=2.45; g.box(hx0,-w,2.4,hx1,w,H,wd[0]); g.boxes([[(hx0+hx1)/2,0,H+.04]],[(hx1-hx0)/2+.35,w+.35,.06],dks[0]); g.boxes([[(hx0+hx1)/2,s*(w+.36),H+.04] for s in(-1,1)],[(hx1-hx0)/2+.36,.03,.09],trim); g.boxes([[hx1+.36,0,H+.04],[hx0-.36,0,H+.04]],[.03,w+.36,.09],trim)
    g.boxes([[x,s*(w+.015),H-.82] for x in np.arange(-12.1,-6.6,1.32) for s in(-1,1)],[.48,.02,.42],glow); g.rods([(x+d,s*(w+.05),H-1.24) for x in np.arange(-12.1,-6.6,1.32) for d in np.linspace(-.42,.42,5) for s in(-1,1)],[(x+d,s*(w+.05),H-.40) for x in np.arange(-12.1,-6.6,1.32) for d in np.linspace(-.42,.42,5) for s in(-1,1)],.016,teak); g.rods([(x-.48,s*(w+.055),H-.82+d) for x in np.arange(-12.1,-6.6,1.32) for d in(-.42,-.14,.14,.42) for s in(-1,1)],[(x+.48,s*(w+.055),H-.82+d) for x in np.arange(-12.1,-6.6,1.32) for d in(-.42,-.14,.14,.42) for s in(-1,1)],.018,teak)
    g.boxes([[hx1+.02,-.0,3.55]],[.03,.42,1.0],teak); g.boxes([[hx1+.02,s*1.45,3.8] for s in(-1,1)],[.02,.55,.42],glow); g.rods([(hx1+.05,s*1.45+d,3.38) for s in(-1,1) for d in(-.36,-.12,.12,.36)],[(hx1+.05,s*1.45+d,4.22) for s in(-1,1) for d in(-.36,-.12,.12,.36)],.016,teak)
    Q=V([hx1+.2,-w-.15],[hx0-.2,-w-.15],[hx0-.2,w+.15],[hx1+.2,w+.15],[hx1+.2,-w-.15]); 
    for a,b in zip(Q[:-1],Q[1:]):
        m=max(2,int(np.hypot(*(b-a))/.24)); t=np.linspace(0,1,m+1)[:,None]; L=a+(b-a)*t; g.rods(c3(L,H+.1),c3(L,H+.86),.022,teak); g.rods([(*a,H+.90),(*a,H+.42)],[(*b,H+.90),(*b,H+.42)],[.045,.025],teak); g.rods(c3(V(a),H+.08),c3(V(a),H+1.05),.05,teak)
    steps(g,(-4.4,1.75,2.1),(-6.1,1.75,H+.08),.7,teak,rope,9); g.boxes([[-9.6,s*1.6,H+.45] for s in(-1,1)],[2.6,.26,.05],cush); g.boxes([[-9.6,s*1.6,H+.24] for s in(-1,1)],[2.6,.22,.17],teak); g.boxes([[-9.6,0,H+.72]],[1.5,.38,.03],teak); g.rods([(-10.6,0,H+.1),(-8.6,0,H+.1)],[(-10.6,0,H+.7),(-8.6,0,H+.7)],.05,teak)
    ax,bx=-5.4,4.6; xx=np.linspace(ax,bx,9); yy=np.linspace(-2.75,2.75,9); zz_=lambda y: 4.42-.028*y*y; C=np.stack([np.stack([np.full(9,x),yy,zz_(yy)-.03*np.cos((i%2)*np.pi)],1) for i,x in enumerate(xx)]); g.grid(C,pm(hx(0xcdbf9c))); g.grid(C-[0,0,.035],pm(hx(0xcdbf9c),(.10,.075,.04))); g.rods([(x,-2.75,zz_(2.75)-.05) for x in xx[::2]],[(x,2.75,zz_(2.75)-.05) for x in xx[::2]],.03,teak)
    px=np.array([-5.1,-2.7,-.3,2.1,4.4])
    for s in(-1,1): g.rods([(x,s*2.6,2.) for x in px],[(x,s*2.6,4.25) for x in px],.055,teak,6); g.rods((ax,s*2.75,4.17),(bx,s*2.75,4.17),.045,teak); g.boxes([[-.4,s*2.45,2.43]],[4.2,.28,.05],cush); g.boxes([[-.4,s*2.45,2.20]],[4.2,.24,.18],teak); g.boxes([[-.4,s*2.72,2.80]],[4.2,.04,.18],teak)
    for x in(-3.,1.5,3.6): g.boxes([[x,0,2.72]],[.55,.42,.03],teak); g.rods((x,0,2.),(x,0,2.7),.06,teak); g.boxes([[x+d,s*.75,2.42] for d in(-.35,.35) for s in(-1,1)],[.2,.2,.03],teak); g.rods([(x+d,s*.75,2.) for d in(-.35,.35) for s in(-1,1)],[(x+d,s*.75,2.42) for d in(-.35,.35) for s in(-1,1)],.03,teak)
    for x in(-3.9,-1.5,.9,3.2):                           # paper lanterns below the awning
        for s in(-1,1): g.lathe([(0,.17),(.09,.16),(.17,.07),(.17,-.07),(.09,-.16),(0,-.17)],lan,(x,s*2.6,3.82),10); g.rods((x,s*2.6,3.98),(x,s*2.6,4.2),.008,wire)
    # masts, sails with battens, sheets, stays
    for mx,Hm,B,z0,rk in((9.2,14.8,5.6,4.9,.05),(1.2,20.2,8.4,5.2,.01),(-8.6,13.2,4.6,H+1.3,-.03)):
        xm=lambda z: mx+rk*(z-3); zd=float(zs(mx)); g.tube([(xm(z),0,z) for z in(zd-.3,Hm*.5,Hm)],[.22,.18,.10],mast,10,True); g.tube([(xm(z),0,z) for z in(zd,zd+.35)],.30,teak,10); [g.ring((xm(z),0,z),(0,0,1),.20,.02,iron,12,4) for z in(zd+1.2,Hm*.35,Hm*.62,Hm*.85)]; g.boxes([[xm(Hm-.35),0,Hm-.35]],[.10,.16,.12],iron); g.lathe([(0,0),(.13,.03),(.13,.09),(0,.16)],trim,(xm(Hm),0,Hm),10)
        nb=8; t=np.linspace(0,1,nb+1); zl=z0+(Hm-1.5-z0)*t; zt_=z0+.15+(Hm+.35-z0)*(t*.95+.05*t*t); lead=mx+B*.20*(1-.35*t); tr=mx-B*(.86-.10*t-.42*t**3); off=.32
        nc,nr=12,4; c=np.linspace(0,1,nc+1); G_=[]
        for k in range(nb*nr+1):                          # between two battens the cloth sags outward and its rear edge is hollow
            u=k/nr; i=min(int(u),nb-1); q=u-i; mixv=lambda a: a[i]*(1-q)+a[i+1]*q; b=np.sin(np.pi*q); y=off+.95*np.sin(np.pi*c**.8)*(1-.3*u/nb)+b*(.16*np.sin(np.pi*np.clip(c*1.02,0,1))**.5+.030*np.sin(c*23+i*1.7)*c); x0,x1=mixv(lead)-.03*b,mixv(tr)+b*.13*B/6; z=mixv(zl)+(mixv(zt_)-mixv(zl))*c-.05*b*np.sin(np.pi*c); G_.append(np.stack([x0+(x1-x0)*c,y,z],1))
        G_=np.array(G_); g.grid(G_,np.array([[sails[(j//2+(k//nr)*2)%3] for j in range(nc)] for k in range(nb*nr)])); 
        for k in range(nb+1):
            P=G_[k*nr]; r=.045 if k<nb else .075
            for s in(-1,1): g.tube(P[::2]+[0,s*.05,0],r,bat,5)
            g.ring((float(xm(P[3,2])),0.05,float(np.interp(xm(P[3,2]),P[::-1,0],P[::-1,2]))),(rk,0,1),.30,.018,rope,12,3)                                                          # parrel round the mast
            if k<nb: e_=P[-1]; eb=V(mx-B*1.08,off*.5+.2*(k%2),z0-.55+.05*k); g.rods(e_,eb,.010,rope,3)
        sy=V(mx-B*1.08,off*.5+.1,z0-.7); dk_=float(zs(max(mx-B*1.05,XS+.3)))+(.8 if mx>-5 else .7); g.boxes([sy],[.06,.05,.20],teak); g.rods([sy,sy],[(max(mx-B*1.05,XS+.2),-.8,dk_),(max(mx-B*1.05,XS+.2),.9,dk_)],.012,rope,3); g.rods([(xm(Hm-.3),0,Hm-.3)]*2,[G_[-1,nc*2//5],G_[-1,nc//2+1]],.014,rope,3); g.rods((xm(Hm-.35),-.12,Hm-.4),(mx-.5,-.35,zd+.9),.013,rope,3)
        for s in(-1,1): g.rods([(xm(Hm-.6),0,Hm-.6)]*2,[(mx+d,s*float(hw(mx+d))*.99,float(zs(mx+d))+.75) for d in(-1.1,.9)],.014,wire,3); g.boxes([(mx+d,s*float(hw(mx+d))*.97,float(zs(mx+d))+.85) for d in(-1.1,.9)],[.05,.03,.12],iron)
        g.rods([G_[-1,3],G_[-1,nc-2]],[G_[0,3]+[0,.12,0],G_[0,nc-2]+[0,.12,0]],.009,rope,3)
    g.rods([(9.8,0,14.4),(1.4,0,19.7)],[(XB+1.6,0,zb+1.32),(9.7,0,14.4)],.013,wire,3)
    # anchor on the bow, windlass, coils, lamps of a motor vessel
    g.rods((XB-.3,.60,zb+.62),(XB+1.1,.60,zb-.5),.06,iron,6); g.rods((XB+1.1,.05,zb-.55),(XB+1.1,1.15,zb-.45),.05,iron,6); g.lathe([(0,-.9),(.16,-.9),(.16,.9),(0,.9)],mast,(11.2,0,float(zs(11.2))+.55),10,ax=(0,1,0)); g.boxes([[11.2,s*.95,float(zs(11.2))+.32] for s in(-1,1)],[.12,.06,.34],teak)
    for x,y in((7.2,1.6),(-5.6,-1.9),(10.4,-1.)): [g.ring((x,y,float(zs(x))+.09+.1*i),(0,0,1),.30-.03*i,.06,rope,14,4) for i in range(2)]
    navlight(g,pm,(1.2+.30,0,19.0),'white',-112,112,.07,.14,blk); g.boxes([[1.35,0,18.88]],[.14,.05,.02],iron); navlight(g,pm,(XS-.12,.9,zt+1.0),'white',112,248,.07,.14,blk)
    for s,col,a,b in((1,'red',0,112),(-1,'green',-112,0)): navlight(g,pm,(hx1+.3,s*(w+.42),H+1.02),col,a,b,.07,.14,blk); g.boxes([[hx1+.58,s*(w+.325),H+1.02]],[.52,.012,.13],blk); g.rods((hx1+.1,s*(w+.325),H+.5),(hx1+1.0,s*(w+.325),H+.9),.014,teak); g.rods((hx1+.1,s*(w+.33),H+.1),(hx1+.1,s*(w+.33),H+.95),.02,teak)
    return g.out()
# ---- derrick barge ---------------------------------------------------------------------------------------------------------------------
def lattice(g,A,B,wa,wb,wm,r,p,n=14,side=None):            # four-chord boom from A to B: width at both ends and in the middle, lacing on all four faces
    A,B=np.asarray(A,float),np.asarray(B,float); a=nrm(B-A); s=nrm(np.cross(a,V(0,0,1))) if side is None else nrm(np.asarray(side,float)); u=np.cross(s,a); t=np.linspace(0,1,n+1); w=np.interp(t,[0,.16,.84,1],[wa,wm,wm,wb])/2; C=A+(B-A)*t[:,None]; Q=[C+s*(w*i)[:,None]+u*(w*j)[:,None] for i,j in((1,1),(1,-1),(-1,-1),(-1,1))]
    for k in range(4):
        q,o=Q[k],Q[(k+1)%4]; g.rods(q[:-1],q[1:],r,p,6); g.rods(q,o,r*.5,p,4); e=np.arange(n)%2==0; g.rods(np.where(e[:,None],q[:-1],o[:-1]),np.where(e[:,None],o[1:],q[1:]),r*.5,p,4)
def barge(pm):
    g=G(); rn=np.random.default_rng(12); hu=pm(hx(0x4a3b34)); hu2=pm(hx(0x3b3431)); boot=pm(hx(0x4f211b)); dk=pm(hx(0x6d6a64)); rust=pm(hx(0x6b4430)); blk=pm(hx(0x1a1b1c)); wh=pm(hx(0xdedbd0)); wh2=pm(hx(0xc7c5bb)); yel=pm(hx(0xc09a3a)); yel2=pm(hx(0xa98430)); st=pm(hx(0x8d9296)); wire=pm(hx(0x2c2d2e)); win=pm((.04,.05,.05),(1.15,.92,.58)); gl=pm(hx(0x2f6d63)); ora=pm(hx(0xd9552a)); chain=pm(hx(0x3b3027)); red=pm(hx(0x9c3328)); blu=pm(hx(0x2f5478)); grn=pm(hx(0x3b6a52)); lamp=pm((.8,.8,.75),(26,24,19)); rope=pm(hx(0xb8a27a)); wood=pm(hx(0x8a6b48))
    D=2.35; B=7.5                                          # hull: raked ends, turn of the bilge, plating seams, rubbing bars
    xs=np.array([-22.,-21.7,-17.,17.,21.7,22.]); zb=np.array([1.15,.55,-1.1,-1.1,.55,1.15]); 
    for y in(1,-1):
        for a,b,p in((0,.2,boot),(.2,D,hu)): lo=np.maximum(a,zb); lo=np.minimum(lo,b); g.quads(np.c_[xs[:-1],np.full(5,y*B),lo[:-1]],np.c_[xs[1:],np.full(5,y*B),lo[1:]],np.c_[xs[1:],np.full(5,y*B),np.full(5,b)],np.c_[xs[:-1],np.full(5,y*B),np.full(5,b)],p)
        g.boxes([[0,y*(B+.07),z] for z in(D-.18,1.05)],[21.9,.09,.10],hu2); x=np.arange(-19.6,20,2.8); g.boxes(np.c_[x,np.full(len(x),y*(B+.03)),np.full(len(x),1.62)],[.05,.05,.52],hu2)
        for x in np.arange(-19.,19.5,3.8): g.ring((x,y*(B+.30),1.12+.12*rn.random()),(0.05*rn.normal(),1,0),.46,.20,blk,18,7); g.rods([(x+d,y*(B+.20),1.55) for d in(-.2,.2)],[(x+d*1.6,y*(B-.02),D+.10) for d in(-.2,.2)],.022,chain,4)
        for x in(-20.,-14.5,-2.,6.6,14.,20.): g.boxes([[x,y*(B-.42),D+.04]],[.42,.18,.04],hu2); [g.lathe([(.13,0),(.13,.42),(.18,.46),(.18,.54),(0,.55)],blk,(x+d,y*(B-.42),D+.05),10) for d in(-.25,.25)]; g.ring((x+.25,y*(B-.42),D+.25),(0,0,1),.17,.035,rope,12,4)
        g.boxes([[x,y*(B-.05),D+.16] for x in(-21.3,21.3)],[.7,.05,.18],hu2)
    for e in(0,3): i=e; [g.quads((xs[k],-B,zb[k]),(xs[k],B,zb[k]),(xs[k+1],B,zb[k+1]),(xs[k+1],-B,zb[k+1]),boot if max(zb[k],zb[k+1])<.6 else hu) for k in((0,1) if e==0 else (3,4))]
    for s in(-1,1): g.quads((s*22,-B,1.15),(s*22,B,1.15),(s*22,B,D),(s*22,-B,D),hu); g.boxes([[s*22.05,0,D-.18]],[.09,B,.12],hu2); [g.ring((s*22.32,y,1.72),(1,0,0),.46,.20,blk,18,7) for y in(-5.5,-1.8,1.8,5.5)]
    P=np.stack(np.meshgrid(np.linspace(-22,22,23),np.linspace(-B,B,9),indexing='ij'),-1); g.grid(np.dstack([P,np.full(P.shape[:2],D)]),np.array([dk,dk,pm(hx(0x65625c)),pm(hx(0x746d64)),rust])[rn.choice(5,(22,8),p=[.35,.25,.2,.17,.03])])
    # hold: coaming with stays, sand heap, steel and boxes
    h0,h1,hy=-18.2,2.2,5.3; g.boxes([[(h0+h1)/2,s*hy,D+.55] for s in(-1,1)],[(h1-h0)/2,.07,.55],hu); g.boxes([[x,0,D+.55] for x in(h0,h1)],[.07,hy,.55],hu); g.boxes([[(h0+h1)/2,s*hy,D+1.12] for s in(-1,1)],[(h1-h0)/2+.1,.14,.05],hu2); g.boxes([[x,0,D+1.12] for x in(h0,h1)],[.14,hy+.1,.05],hu2); x=np.arange(h0+.8,h1,1.5); g.boxes([[a,s*(hy+.16),D+.5] for a in x for s in(-1,1)],[.04,.14,.5],hu2)
    a,b=np.linspace(h0+.1,-6.4,20),np.linspace(-hy+.1,hy-.1,15); A,Bb=np.meshgrid(a,b,indexing='ij'); zz=D+.45+1.9*np.exp(-((A+14.6)/3.1)**2-((Bb-.8)/3.1)**2)+1.3*np.exp(-((A+9.2)/2.4)**2-((Bb+1.6)/2.6)**2)+.10*rn.random(A.shape); g.grid(np.stack([A,Bb,zz],2),np.array([pm(hx(h)) for h in(0xb09a72,0xa8926a,0xb8a37c)])[rn.integers(0,3,(19,14))]); g.quads((-6.4,-hy,D+.06),(h1,-hy,D+.06),(h1,hy,D+.06),(-6.4,hy,D+.06),rust)
    for (cx,cy,cz,p) in((-2.9,-3.4,D+.1,red),(-2.9,-.8,D+.1,blu),(-2.9,-3.4,D+2.7,grn)):                                                # 20 foot boxes without marks
        g.box(cx-3.03,cy-1.2,cz,cx+3.03,cy+1.2,cz+2.56,p); x=np.arange(-2.85,2.9,.28); g.boxes(np.array([[cx+q,cy+s*1.21,cz+1.28] for q in x for s in(-1,1)]),[.07,.025,1.14],p); g.boxes([[cx+a_*3.0,cy+s*1.19,cz+1.28] for a_ in(-1,1) for s in(-1,1)],[.09,.09,1.30],p); g.rods([(cx+3.07,cy+d,cz+.2) for d in(-.75,-.3,.3,.75)],[(cx+3.07,cy+d,cz+2.4) for d in(-.75,-.3,.3,.75)],.025,st)
    g.boxes([[-2.,2.6+.32*(i%4),D+.2+.24*(i//4)] for i in range(11)],[3.6,.11,.11],rust); g.boxes([[-4.6,2.9,D+.1],[.6,2.9,D+.1]],[.1,1.2,.06],wood)
    # deck house at the end, two floors, windows with frames, doors, gallery, stairs, tank, boats gear
    f1,f2=D+2.75,D+5.35; g.box(13.2,-4.6,D,20.6,4.6,f1,wh); g.box(13.0,-5.0,f1,20.9,5.0,f1+.12,wh2); g.box(14.0,-3.5,f1+.12,19.4,3.5,f2,wh); g.box(13.6,-3.9,f2,19.8,3.9,f2+.12,wh2); g.boxes([[17,0,D+.12]],[3.75,4.65,.12],hu2)
    W=[((x,s*4.62,D+1.62),(1,0,0)) for x in(14.4,17.6,19.4) for s in(-1,1)]+[((s_,y,D+1.62),(0,1,0)) for s_ in(13.18,20.62) for y in(-3.2,-1.3,1.6,3.3)]+[((x,s*3.52,f1+1.45),(1,0,0)) for x in(15.0,16.4,18.6) for s in(-1,1)]+[((13.98,y,f1+1.45),(0,1,0)) for y in(-2.6,-1.3,0.,1.3,2.6)]+[((19.42,y,f1+1.45),(0,1,0)) for y in(-2.,2.)]
    c=np.array([q[0] for q in W]); t=np.array([q[1] for q in W],float); g.boxes(c,[.46,.02,.42],win,t); z=V(0,0,1); [g.rods(c+t*a_[0]*.48+z*a_[1]*.44,c+t*b_[0]*.48+z*b_[1]*.44,.032,st) for a_,b_ in(((-1,-1),(1,-1)),((1,-1),(1,1)),((1,1),(-1,1)),((-1,1),(-1,-1)),((0,-1),(0,1)))]; g.boxes(c+z*.56,[.58,.14,.02],wh2,t)
    for p_,t_ in(((16.0,4.63,D+1.05),(1,0,0)),((16.0,-4.63,D+1.05),(1,0,0)),((17.5,3.53,f1+1.1),(1,0,0)),((17.5,-3.53,f1+1.1),(1,0,0))): g.boxes([p_],[.40,.03,.98],gl,t_); g.ball(np.array(p_)+[.3,np.sign(p_[1])*.05,0],.035,st,6,4)
    r=V([13.1,-4.9],[20.8,-4.9],[20.8,4.9],[13.1,4.9],[13.1,-4.9]); rr=lambda r_,z_: [(lambda L: ([g.rods(c3(L[:1],z_+h),c3(L[-1:],z_+h),.022,wh) for h in(.4,.72,1.04)],g.rods(c3(L,z_),c3(L,z_+1.04),.024,wh)))(a_+(b_-a_)*np.linspace(0,1,max(2,int(np.hypot(*(b_-a_))/1.2))+1)[:,None]) for a_,b_ in zip(r_[:-1],r_[1:])]
    rr(r,f1+.12); rr(V([13.7,-3.8],[19.7,-3.8],[19.7,3.8],[13.7,3.8],[13.7,-3.8]),f2+.12); steps(g,(11.7,5.2,D),(13.3,5.2,f1+.1),.7,st,wh,10); steps(g,(20.2,-4.2,f1+.1),(19.0,-4.2,f2+.1),.6,st,wh,9)
    g.lathe([(0,-1.1),(.62,-1.08),(.70,-.95),(.70,.95),(.62,1.08),(0,1.1)],blu,(18.4,2.0,f2+.95),16,ax=(1,0,0)); g.boxes([[17.8,2.,f2+.3],[19.,2.,f2+.3]],[.08,.5,.2],st); g.boxes([[x,-3.55-.2,f1+2.0] for x in(16.2,18.)],[.38,.18,.26],wh2); g.boxes([[17.0,4.8,D+2.2],[14.2,-4.8,D+2.2]],[.38,.18,.26],wh2); g.tube([(20.2,3.9,f1),(20.2,3.9,f2+1.3),(20.5,3.9,f2+1.5)],.13,blk,10)
    g.tube([(16.4,0,f2),(16.4,0,f2+4.8)],[.08,.05],wh,8,True); g.rods((16.4,-.9,f2+3.4),(16.4,.9,f2+3.4),.03,wh); g.rods([(16.4,0,f2+4.4)]*4,[(13.8,s*3.7,f2+.2) for s in(-1,1)]+[(19.5,s*3.7,f2+.2) for s in(-1,1)],.010,wire,3); g.rods((16.7,.4,f2),(16.7,.4,f2+3.2),.012,wh); navlight(g,pm,(16.4,0,f2+4.95),'white',0,360,.08,.16,blk); g.box(16.36,-.6,f2+2.5,16.48,.6,f2+2.6,wh)
    for x,s in((14.9,1),(18.9,-1)): g.ring((x,s*4.95,f1+.62),(0,1,0),.29,.06,ora,16,5,wh)
    # derrick: portal mast with back stays, winches with drums, operator's cabin, lattice boom, luffing and hoist ropes, hook block with grab
    ap=V(9.6,0,18.6); 
    for s in(-1,1): lattice(g,(8.6,s*4.6,D+.1),ap+[0,s*.7,0],.8,.5,.8,.075,yel,12,(1,0,0)); g.boxes([[8.6,s*4.6,D+.08]],[.8,.8,.08],hu2); g.tube([ap+[0,s*.6,0],(20.9,s*5.6,D+.1)],.085,yel2,8); g.boxes([[20.9,s*5.6,D+.25]],[.35,.12,.28],yel2)
    g.boxes([ap+[0,0,.1]],[.45,1.25,.32],yel); g.rods((9.05,-2.65,10.2),(9.05,2.65,10.2),.14,yel,8); g.rods([(9.0,-3.1,7.),(9.0,3.1,7.)],[(9.1,2.2,11.6),(9.1,-2.2,11.6)],.05,yel2,5); g.boxes([ap+[-.1,s*.35,.6] for s in(-1,1)],[.32,.05,.32],st); g.tube([ap+[0,0,.4],ap+[0,0,2.2]],.05,wh,6); navlight(g,pm,ap+V(0,0,2.3),'red',0,360,.06,.12,blk)
    g.box(5.9,-1.6,D,9.0,1.6,D+.35,hu2); pv=V(5.7,0,D+1.0); g.boxes([[5.8,s*.75,D+.7] for s in(-1,1)],[.35,.08,.45],yel2); hd=V(-15.2,0,20.6); lattice(g,pv,hd,.9,.55,1.35,.075,yel,26)
    for x,y in((10.6,-1.2),(10.6,1.4),(12.0,-1.2)): g.lathe([(0,-.75),(.62,-.75),(.62,-.68),(.36,-.66),(.36,.66),(.62,.68),(.62,.75),(0,.75)],st,(x,y,D+.85),16,ax=(0,1,0)); g.lathe([(.40,-.62),(.42,-.3),(.42,.3),(.40,.62)],wire,(x,y,D+.85),16,ax=(0,1,0)); g.boxes([[x,y+s*.82,D+.5] for s in(-1,1)],[.55,.05,.5],gl); g.boxes([[x+.85,y,D+.45]],[.3,.45,.4],gl)
    g.box(6.6,2.1,D+.3,8.2,3.7,D+2.7,yel); g.boxes([[6.58,2.9,D+1.85]],[.02,.62,.55],win); g.boxes([[7.4,3.72,D+1.85],[7.4,2.08,D+1.85]],[.55,.02,.55],win); g.box(6.4,1.95,D+2.7,8.35,3.85,D+2.78,yel2)
    ld=nrm(hd-pv); up=V(-ld[2],0,ld[0]); up=up if up[2]>0 else -up; top=hd+up*.35
    for y in(-.42,-.14,.14,.42): g.rods(ap+[-.2,y,.55],top+[0,y,0],.022,wire,4)
    for s in(-1,1): g.rods(ap+[0,s*.35,.6],(10.6,s*1.2+.1,D+1.2),.018,wire,4); g.ring(hd+[-.1,s*.18,-.1],(0,1,0),.36,.06,st,16,5); g.ring(ap+[-.1,s*.35,.6],(0,1,0),.32,.05,st,14,5)
    hk=V(hd[0]-.45,0,8.6); g.rods([hd+[-.45,y,-.1] for y in(-.18,-.06,.06,.18)],[hk+[0,y,.6] for y in(-.18,-.06,.06,.18)],.016,wire,4); g.rods(hd+[0,0,.35],(12.0,-1.2,D+1.25),.016,wire,4); g.boxes([hk+[0,0,.25]],[.34,.26,.42],yel); g.ring(hk+[0,0,-.42],(0,1,0),.20,.055,st,14,6)
    g.rods(hk+[0,0,-.55],hk+[0,0,-.95],.045,st,6); g.boxes([hk+[0,0,-1.1]],[.55,.35,.28],hu2)                                                                                              # clamshell grab, half open
    for s in(-1,1): g.grid(np.array([[hk+V(s*(.12+.95*np.sin(q)),y,-1.35-.95*(1-np.cos(q))-.25*np.sin(q)) for y in(-.7,.7)] for q in np.linspace(.0,1.35,7)]),rust); g.rods([hk+[s*.45,y,-1.2] for y in(-.45,.45)],[hk+[s*.95,y,-1.75] for y in(-.45,.45)],.05,hu2)
    g.boxes([(pv+(hd-pv)*t+[0,0,-.9]) for t in(.45,.80)],[.22,.30,.14],blk); g.boxes([(pv+(hd-pv)*t+[0,0,-1.055]) for t in(.45,.80)],[.17,.25,.012],lamp); g.boxes([[8.5,s*3.6,9.3] for s in(-1,1)],[.14,.22,.18],blk); g.boxes([[8.345,s*3.6,9.27] for s in(-1,1)],[.012,.18,.14],lamp)
    for x,y in((-20.6,3.),(4.6,-5.2),(11.6,3.2)): [g.ring((x,y,D+.08+.11*i),(0,0,1),.42-.02*i,.06,rope,16,4) for i in range(3)]
    for x,y in((4.2,4.2),(4.9,4.3),(4.5,3.6),(12.4,2.3)): g.lathe([(.29,0),(.30,.28),(.29,.29),(.29,.58),(.30,.59),(.29,.87),(0,.87)],[blu,red,grn,rust][int(x*7)%4],(x,y,D+.02),12)
    g.lathe([(0,-.8),(.30,-.8),(.30,.8),(0,.8)],rust,(-20.,0,D+.55),14,ax=(0,1,0)); g.rods((-20.,0,D+.8),(-22.1,0,D+.1),.05,chain,5); g.rods((-22.15,0,D+.1),(-22.25,0,.3),.05,chain,5); g.boxes([[-20.,s*.95,D+.35] for s in(-1,1)],[.35,.06,.35],hu2)
    return g.out()
# ---- buoys, beacons, mooring buoys --------------------------------------------------------------------------------------------------------
COL=dict(red=(.55,.03,.025),green=(.02,.26,.10),yellow=(.75,.50,.03),white=(.78,.78,.76),black=(.03,.03,.032),orange=(.70,.22,.03),blue=(.03,.09,.35)); COL['']=(.62,.40,.05)
def buoy(pm,row):
    """body, tower, lantern and top mark of one sea mark; every part stands on the one below. Shape and colours as mapped, sizes by rule"""
    get=(lambda k: str(row.get(k,'') or '')) if hasattr(row,'get') else (lambda k: str(getattr(row,k,'') or '')); kind,shape,top=get('kind'),get('shape'),get('top'); g=G(); M={k:pm(v) for k,v in COL.items()}
    cs=[q for q in get('colour').split(';') if q in COL and q] or (['yellow'] if kind=='mooring' else ['white'] if kind.startswith('light') and kind!='light_float' else ['']); tc=[q for q in get('topcol').split(';') if q in COL and q]; st=pm(hx(0x8d9296),m=2); blk=M['black']; lit=get('light').split(';')[0]; rub=pm(hx(0x1a1b1c)); vert=get('pattern')=='vertical' or kind=='buoy_safe_water' and get('pattern')!='horizontal'; cs=cs if vert or len(cs)==2 and 'isolated' in kind else cs[::-1];  # colours are mapped from the top down, the bands are built from the water up
    nk=len(cs) if kind!='buoy_isolated_danger' else 3; land=kind.startswith(('light','beacon')) and kind!='light_float'
    def at(ang,h): return M[cs[int(ang*max(2,2*len(cs)))%len(cs)] if vert else cs[min(nk-1,int(max(h,0)*nk))%len(cs)]]            # colour at a turn 0..1 and a height 0..1
    def body(prof,z0,z1,n=24):
        prof=np.array(prof,float); P2=[prof[0]]
        for a,b in zip(prof[:-1],prof[1:]): m=max(1,int(np.ceil(abs(b[1]-a[1])/.12))); P2+=[a+(b-a)*q/m for q in range(1,m+1)]
        P2=np.array(P2); c=np.array([[at((j+.5)/n,((P2[i,1]+P2[i+1,1])/2-z0)/(z1-z0)) for j in range(n)] for i in range(len(P2)-1)]); g.lathe(P2,c,(0,0,0),n)
    def tower(z0,z1,r0,r1,n=4,skin=True):                 # legs, rings, braces; slats in the colours of the mark
        a=np.arange(n)*2*np.pi/n+np.pi/4; f=lambda t: np.c_[np.cos(a)*(r0+(r1-r0)*t),np.sin(a)*(r0+(r1-r0)*t),np.full(n,z0+(z1-z0)*t)]; g.rods(f(0),f(1),.045,at(.1,.5),6); L=np.linspace(0,1,5); 
        for u,v in zip(L[:-1],L[1:]): g.rods(f(v),np.roll(f(v),-1,0),.025,at(.1,.5)); g.rods(f(u),np.roll(f(v),-1,0),.02,at(.1,.5)); g.rods(np.roll(f(u),-1,0),f(v),.02,at(.1,.5))
        if skin:
            m=24; b=(np.arange(m)+.5)/m*2*np.pi; h=np.linspace(.34,.97,max(nk,1)+1)
            for i in range(m):
                for k in range(len(h)-1): p,q=[V(np.cos(b[i])*(r0+(r1-r0)*t+.05),np.sin(b[i])*(r0+(r1-r0)*t+.05),z0+(z1-z0)*t) for t in(h[k],h[k+1])]; g.boxes([(p+q)/2],[np.linalg.norm(q-p)/2,.075*(r0+r1)/1.0,.012],M[cs[int(i/m*max(2,2*len(cs)))%len(cs)]] if vert else M[cs[k%len(cs)]],q-p,(np.cos(b[i]),np.sin(b[i]),0))
            for t in(.34,.65,.97): g.ring((0,0,z0+(z1-z0)*t),(0,0,1),r0+(r1-r0)*t+.03,.022,st,20,4)
    def lantern(z):                                       # base, lens, cap, solar panels, bird spikes
        e={'red':(9.,.5,.2),'green':(.5,7.,2.6),'yellow':(7.,4.6,.7),'white':(6.,5.6,4.8),'blue':(.6,1.6,8.)}.get(lit,(0,0,0)); g.lathe([(0,0),(.15,0),(.15,.10),(.11,.12)],blk,(0,0,z),14); g.lathe([(.11,.12),(.125,.17),(.125,.27),(.11,.32)],pm({'red':(.35,.02,.015),'green':(.02,.24,.10),'yellow':(.5,.32,.03),'blue':(.03,.08,.4)}.get(lit,(.6,.62,.62)),e),(0,0,z),16); g.lathe([(.11,.32),(.15,.33),(.13,.39),(0,.42)],blk,(0,0,z),14); g.rods([(np.cos(a)*.10,np.sin(a)*.10,z+.38) for a in np.arange(5)*1.257],[(np.cos(a)*.16,np.sin(a)*.16,z+.52) for a in np.arange(5)*1.257],.004,st,3); return z+.22
    if kind=='mooring' and shape!='dolphin' or shape in('barrel','super-buoy'):
        body([(1.2,-.5),(1.5,-.35),(1.55,.1),(1.55,.85),(1.42,1.02),(.35,1.10),(0,1.10)],0,1.1,28); g.ring((0,0,.62),(0,0,1),1.60,.11,rub,28,6); g.ring((0,0,.12),(0,0,1),1.60,.11,rub,28,6); g.boxes([[0,0,1.16]],[.30,.30,.06],st); g.ring((0,0,1.42),(0,1,0),.24,.05,st,18,6); g.rods([(np.cos(a)*1.2,np.sin(a)*1.2,1.04) for a in np.arange(6)*np.pi/3],[(np.cos(a)*1.2,np.sin(a)*1.2,1.55) for a in np.arange(6)*np.pi/3],.02,st); g.ring((0,0,1.55),(0,0,1),1.2,.022,st,24,4); zt=1.1; base=.5; g.tube([(.55,0,1.08),(.55,0,1.62)],.045,st,6); g.boxes([[.55,0,1.64]],[.16,.16,.02],st)
        if lit or top: L_=len(g.T); hl=lantern(1.66); [g.T.__setitem__(i,g.T[i]+[.55,0,0]) for i in range(L_,len(g.T))]
        else: hl=1.6
        return (*g.out(),hl)
    if land or shape=='dolphin':
        if shape=='dolphin': [g.tube([(np.cos(a)*1.3,np.sin(a)*1.3,-3.),(np.cos(a)*.45,np.sin(a)*.45,2.7)],.20,pm(hx(0x5b4a3c)),8,True) for a in np.arange(4)*np.pi/2+.4]; g.lathe([(0,2.2),(.85,2.2),(.85,2.9),(0,2.9)],pm(hx(0xa9a79f)),(0,0,0),14); g.ring((0,0,2.0),(0,0,1),.72,.10,rub,16,5); zt=2.9
        else: H=3.6 if kind.startswith('light') else 4.2; g.lathe([(0,-1.5),(.62,-1.5),(.62,.32),(.55,.38),(0,.38)],pm(hx(0xa9a79f)),(0,0,0),16); body([(.17,.38),(.14,H-.1),(.14,H)],.38,H,14); g.lathe([(0,H-.62),(.48,H-.62),(.48,H-.57),(0,H-.57)],st,(0,0,0),18); g.ring((0,0,H-.02),(0,0,1),.46,.018,st,20,4); g.ring((0,0,H-.30),(0,0,1),.46,.014,st,20,4); g.rods([(np.cos(a)*.46,np.sin(a)*.46,H-.6) for a in np.arange(6)*np.pi/3],[(np.cos(a)*.46,np.sin(a)*.46,H) for a in np.arange(6)*np.pi/3],.014,st); g.rods([(.24,s*.17,.4) for s in(-1,1)],[(.24,s*.17,H+.1) for s in(-1,1)],.017,st); g.rods([(.24,-.17,z) for z in np.arange(.6,H,.3)],[(.24,.17,z) for z in np.arange(.6,H,.3)],.012,st); g.boxes([[-.26,0,H-1.3]],[.02,.26,.20],pm(hx(0x1c2a44)),(.5,0,.85),(-.85,0,.5)) ; g.rods((-.15,0,H-1.3),(-.25,0,H-1.3),.02,st); zt=H
        g.tube([(0,0,zt-.1),(0,0,zt+.12)],.07,st,8); hl=lantern(zt+.12); zm=zt+.50; base=.12
    else:
        g.lathe([(0,-1.0),(.45,-.95),(.9,-.6)],rub,(0,0,0),20); q=.25 if shape=='spherical' and not lit else 0.; g.rods([(np.cos(a)*(.95+q),np.sin(a)*(.95+q),.55) for a in(0,np.pi)],[(np.cos(a)*(1.12+q*1.3),np.sin(a)*(1.12+q*1.3),.92) for a in(0,np.pi)],.05,st,6)
        if shape=='conical' and not lit: body([(.9,-.6),(1.3,-.2),(1.35,.35),(1.2,.55),(.85,1.2),(.20,3.0),(0,3.05)],-.2,3.05); zt=3.05
        elif shape=='can' and not lit: body([(.9,-.6),(1.3,-.2),(1.35,.35),(1.2,.55),(.92,.62),(.90,2.7),(.86,2.76),(0,2.76)],-.2,2.8); zt=2.76
        elif shape=='spherical' and not lit: body([(.9,-.6),(1.3,-.2),*[(1.35*np.cos(q),.55+1.35*np.sin(q)) for q in np.linspace(-.3,np.pi/2,10)]],-.2,1.9); zt=1.9
        else:
            body([(.9,-.6),(1.3,-.25),(1.38,.05),(1.38,.42),(1.25,.62),(.72,.78),(0,.80)],-.25,3.3 if not vert else 3.3); g.ring((0,0,.24),(0,0,1),1.41,.07,rub,28,6); [g.ring((np.cos(a)*.98,np.sin(a)*.98,.80),(np.sin(a),-np.cos(a),0),.10,.03,st,10,5) for a in(.8,.8+np.pi)]; r0,r1=(.70,.70) if shape=='can' else (.74,.26) if shape=='conical' else (.62,.36); tower(.76,3.0,r0,r1); g.lathe([(0,3.0),(r1+.12,3.0),(r1+.12,3.06),(0,3.06)],st,(0,0,0),18); zt=3.06; g.rods([(-(r0+.08),s*.15,.8) for s in(-1,1)],[(-(r1+.10),s*.15,3.05) for s in(-1,1)],.016,st); g.rods([(-(r0+.08+(r1-r0)*t),-.15,.8+2.2*t) for t in np.linspace(.05,.95,8)],[(-(r0+.08+(r1-r0)*t),.15,.8+2.2*t) for t in np.linspace(.05,.95,8)],.012,st); [g.boxes([[np.cos(a)*(r1+.16),np.sin(a)*(r1+.16),2.80]],[.16,.02,.14],pm(hx(0x1c2a44)),(-np.sin(a),np.cos(a),0),(np.cos(a)*-.5,np.sin(a)*-.5,.85)) for a in(.8,2.37,3.94,5.5)]
        g.tube([(0,0,zt-.1),(0,0,zt+.10)],.06,st,8); hl=lantern(zt+.10) if lit else zt+.1; zm=zt+(.48 if lit else .1); base=.13 if lit else 0.
    # top mark on its own rods beside the lantern, so that the lamp stays free
    T=top.lower(); marks=[]
    if 'sphere' in T or kind=='buoy_safe_water' and not T: marks=['ball']*(2 if T.startswith('2') else 1)
    elif 'x' in T and 'shape' in T: marks=['x']
    elif 'cylinder' in T: marks=['can']
    elif T.startswith('2 cones'): marks=dict(up=['up','up'],down=['down','down'],together=(['up','down'] if 'point' in T else ['down','up']))[T.split()[-1]]
    elif 'cone, point up' in T or 'triangle, point up' in T: marks=['up']
    elif 'cone, point down' in T or 'triangle, point down' in T: marks=['down']
    elif 'rhombus' in T: marks=['down','up']
    if kind=='buoy_isolated_danger' and not marks: marks=['ball','ball']
    if marks:
        tops=tc or (['red'] if kind=='buoy_safe_water' else ['black'] if 'cardinal' in kind or 'isolated' in kind else [cs[-1]]); h=.62; g.rods([(np.cos(a)*(base or .03),np.sin(a)*(base or .03),zt-.05) for a in np.arange(3)*2.094+.5],[(np.cos(a)*(base*.9 or .02),np.sin(a)*(base*.9 or .02),zm+.05) for a in np.arange(3)*2.094+.5],.016,blk,5) if base else None; g.lathe([(0,0),((base or .05)+.03,0),((base or .05)+.03,.04),(0,.04)],blk,(0,0,zm+.03),12); g.rods((0,0,zm+.0 if base else zt-.05),(0,0,zm+.15+(h+.12)*len(marks)),.028,blk,8)
        for i,q in enumerate(marks):                      # lower mark first
            c=M[tops[min(i,len(tops)-1)]]; z=zm+.16+i*(h+.14)+h/2
            if q=='ball': g.ball((0,0,z),h/2,c,20,12)
            elif q=='can': g.lathe([(0,-h/2),(.22,-h/2),(.22,h/2),(0,h/2)],c,(0,0,z),18)
            elif q=='x': [g.boxes([[0,0,z]],[.42,.03,.055],c,(np.cos(b)*.71,np.sin(b)*.71,s*.71),(-np.cos(b)*.71*s,-np.sin(b)*.71*s,.71)) for b in(0,np.pi/2) for s in(-1,1)]
            else: s=1 if q=='up' else -1; g.lathe([(0,-s*h/2),(.31,-s*h/2),(.0,s*h/2)],c,(0,0,z),18)
    return (*g.out(),hl)
# ---- lamps for the night -----------------------------------------------------------------------------------------------------------------------
def lamps(name):
    """x,y,z, r,g,b, direction, kind (2 all round, 1 beam), radius; strengths follow the real lamps: 40 W saloon lamps, floods of a few hundred watt, navigation lights are lit lenses of the mesh with housing and screens, so each shows only in its sector"""
    W=(1.2,.95,.62); C=(1.25,1.15,.95); L=[]; add=lambda p,e,n=(0,0,-1),k=2,r=.08: L.append((*p,*e,*n,k,r)); f=lambda c,s: tuple(q*s for q in c)
    if name=='ferry':
        for x in np.arange(-12.2,12.3,5.44):
            for z in(ZU-.42,ZR-.40): add((x,0,z),f(W,5.))
    elif name=='junk':
        for x in(-3.9,.9): 
            for s in(-1,1): add((x,s*2.45,3.66),f((1.3,.75,.42),2.2))
        add((-5.6,0,4.4),f(W,3.)); [add((x,s*y,z),f((1.3,.95,.62),q*(1 if s>0 else .8)),(0,0,1),2,.10) for x,y,z,q in((7.8,2.3,4.0,4.),(-1.8,2.6,4.65,9.),(-9.6,2.2,6.1,2.2)) for s in(-1,1)]
    elif name=='barge':
        for y in(-3.6,3.6): add((8.2,y,9.2),f(C,60.),(-.75,-y*.03,-.65),1,.12)
        for x,z in((-3.7,10.4),(-11.0,16.3)): add((x,0,z),f(C,45.),(-.1,0,-1),1,.12)
        for y in(-4.8,4.8): add((16.6,y,4.8),f(W,3.))
    return np.array(L,float).reshape(-1,11)
