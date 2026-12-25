"""Bridges: pylons, cables, arches and deck girders. z = metres above mean sea level. Deck axis, width and height come from the ground road layer
(so ribbons and girders coincide), also away from the middle: the girder follows the road profile and centre line; pylon positions were read from 10 m satellite mosaics (tower + shadow, +-5 m along axis) or bridges.json."""
from kit import *; from kit import _con
import deckz
CON='#d9d9d3'; WH='#eef0ee'
class Br:
    """axis frame: u along the bridge, v to the left, z up. pts = approximate pylon coordinates (lon,lat,dE,dN)"""
    def __init__(s,M,c,pts,z=None,hw=None,r=70,**ax):
        s.M=M; P=np.array([np.array(ll2xy(p[0],p[1])).ravel()+(p[2:] if len(p)>2 else [0,0]) for p in pts]); m=(P[0]+P[-1])/2
        o,az,zg,w=deckz.axis(*m,r,**ax); o1=[deckz.axis(*p,r,**ax)[0] for p in P] if len(P)>1 else [o]
        if len(P)>1: d=o1[-1]-o1[0]; az=np.degrees(np.arctan2(d[1],d[0])); o=(o1[0]+o1[-1])/2
        s.o=o-c.o; s.az=az; s.z=zg if z is None else z; s.w=w if hw is None else hw; s.u=[float(rot(p-c.o-s.o,-az)[0]) for p in P]
        s.U,s.Zp,s.Cp,s.ends=deckz.profile(o,az,s.z,s.w,**{k:v for k,v in ax.items() if k=='roads'})
    def zf(s,u): return np.interp(u,s.U,s.Zp)
    def p(s,u,v,z): return np.r_[rot(np.array([u,v+np.interp(u,s.U,s.Cp)],float),s.az)+s.o,z]
    def deck(s,u0,u1,h=3.5,c='#cfd2d0',rail='#e6e8e6',w=None,n=9,box=True,m=METAL):
        w=(w or s.w)+1.2; U=np.linspace(u0,u1,max(n,int((u1-u0)/25)+1)); P=np.array([s.p(u,0,s.zf(u)-.25) for u in U]); s.M.sweep(P,[(-w,0),(w,0),(w,-.5),(w*.45,-h),(-w*.45,-h),(-w,-.5)][::-1] if box else [(-w,0),(w,0),(w,-h),(-w,-h)][::-1],c,m)
        for e in (-w,w): s.M.sweep(P,[(e-.15,1.2),(e+.15,1.2),(e+.15,0),(e-.15,0)][::-1],rail,METAL)
    def bx(s,u,v,lu,lv,z0,z1,c=CON,m=0,**k): q=s.p(u,v,0); s.M.box(q[0],q[1],lu,lv,z0,z1,c,s.az,m,**k)
    def leg(s,a,b,wa,wb,c=CON,m=0):
        """tapering rectangular strut from a=(u,v,z) to b; wa/wb = (size along u, size along v)"""
        R=[]
        for (u,v,z),(x,y) in ((a,wa),(b,wb)): R.append([s.p(u+i*x/2,v+j*y/2,z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))])
        s.M.skin(np.array(R),c,m); s.M.add(R[1],[[0,1,2],[0,2,3]],c,m); s.M.add(R[0],[[0,2,1],[0,3,2]],c,m)
    def cable(s,a,b,r=.14,c='#e9ecec'): s.M.tube(s.p(*a),s.p(*b),r,c,METAL,3)
    def piers(s,U,zb=-8,c=CON,lu=3.2,k=.62):
        for u in U: s.bx(u,0,lu,s.w*2*k,zb,s.zf(u)-3.4,c); s.bx(u,0,lu*2.6,s.w*2*k+6,zb,1.5,'#b9bbb6')
    def fan(s,u0,z0,z1,L,vs,vt=None,n=14,r=.14,c='#e9ecec',first=16,side=(-1,1),semi=True):
        """stays from pylon u0 between z0..z1 to the deck out to L[-1]/L[1] metres"""
        for sg,l in zip((-1,1),L):
            if not l: continue
            for v in vs:
                t=v if vt is None else np.sign(v)*vt
                for k in range(n): f=(k+1)/n; ue=u0+sg*(first+(l-first)*f); s.cable((u0,t,z0+(z1-z0)*f),(ue,v,s.zf(ue)+.3),r,c)
def pyl(B,u,top,kind,c=CON,lu=5.,m=0,zt=None):
    """pylon shapes across the deck"""
    w=B.w+3.4; z=B.zf(u)
    B.bx(u,0,lu*3.2,w*2+14,-8,3,'#b9bbb6')
    if kind=='H':
        for sg in(-1,1): B.leg((u,sg*(w+2),2),(u,sg*w,z),(lu*1.35,4.6),(lu*1.15,4)); B.leg((u,sg*w,z),(u,sg*w*.86,top),(lu*1.15,4),(lu*.85,3.4))
        for zz,h in ((z-7,4),(z+(top-z)*.62,4),(top-7,4.5)): B.bx(u,0,lu*.75,w*1.95,zz,zz+h,c)
    elif kind=='portal':
        for sg in(-1,1): B.leg((u,sg*(w+4),2),(u,sg*w,top),(lu*1.7,7),(lu*1.2,5.4)); B.bx(u,sg*w,lu*1.7,7.5,top,top+4,c)
        for zz,h in ((z-9,6),(z+(top-z)*.52,5.5),(top-8,7)): B.bx(u,0,lu*.8,w*2,zz,zz+h,c)
    elif kind=='diamond':
        zj=z+(top-z)*.45
        for sg in(-1,1): B.leg((u,sg*w*.42,2),(u,sg*(w+1),z-3),(lu*1.3,4.6),(lu*1.2,4)); B.leg((u,sg*(w+1),z-3),(u,sg*2.,zj),(lu*1.2,4),(lu*1.05,3.8))
        B.bx(u,0,lu,w*2,z-7,z-3.6,c); B.leg((u,0,zj-4),(u,0,top),(lu*1.05,7.4),(lu*.8,5))
    elif kind=='invY':
        zj=z+(top-z)*.38
        for sg in(-1,1): B.leg((u,sg*w*.75,2),(u,sg*w,z),(lu*1.2,4),(lu*1.1,3.6)); B.leg((u,sg*w,z),(u,sg*1.6,zj),(lu*1.1,3.6),(lu,3.2))
        B.leg((u,0,zj-3),(u,0,top),(lu,6),(lu*.75,4))
    elif kind=='waist':                                             # round column with a slim waist
        q=B.p(u,0,0); f=lambda t:10.5-4.6*np.sin(np.pi*np.clip((t-.08)/.8,0,1))**1.2+0*t; T=np.linspace(0,1,25); B.M.revolve([(f(t),2+(top-2)*t) for t in T]+[(.6,top+.2)],c,0,20,q[0],q[1])
        B.bx(u,0,14,w*2,z-7,z-3.4,c)
def susp(B,u0,u1,zt,zc,sides=(0,0),v=None,every=20,r=.5,c='#e4e6e4',zd=None):
    """main cables + hangers between pylons (tops zt, sag to zc) and backstays to deck/anchorage at distance sides"""
    v=v or B.w+2.4
    for e in (-v,v):
        U=np.linspace(u0,u1,41); t=(U-(u0+u1)/2)/((u1-u0)/2); Z=zc+(zt-zc)*t*t; B.M.pipe(np.array([B.p(u,e,z) for u,z in zip(U,Z)]),r,c,METAL,5)
        n=int((u1-u0)/every)
        for k in range(1,n): u=u0+(u1-u0)*k/n; tt=(u-(u0+u1)/2)/((u1-u0)/2); B.cable((u,e,zc+(zt-zc)*tt*tt),(u,e,B.zf(u)),.16,c)
        for uu,sg,s in ((u0,-1,sides[0]),(u1,1,sides[1])):
            if s:
                f=(zt-zc)*4*(s/(u1-u0))**2; zd=B.zf(uu+sg*s); T=np.linspace(0,1,15); Z=zt+(zd-4-zt)*T-f*4*T*(1-T); B.M.pipe(np.array([B.p(uu+sg*s*t_,e,z) for t_,z in zip(T,Z)]),r,c,METAL,5)
                for k in range(1,int(s/every)):
                    t_=k*every/s; z=zt+(zd-4-zt)*t_-f*4*t_*(1-t_)
                    zd_=B.zf(uu+sg*s*t_)
                    if z>zd_+1.5 and s>250: B.cable((uu+sg*s*t_,e,z),(uu+sg*s*t_,e,zd_),.16,c)
def anchor(B,u,sg=1,L=60,h=None,c='#cfcfc8'):
    """gravity anchorage block"""
    h=h or max(B.zf(u)-6,min(18,B.zf(u)-1.5)); B.bx(u+sg*L*.4,0,L,B.w*2+16,-6,h*.55,c); B.bx(u+sg*L*.25,0,L*.55,B.w*2+12,h*.5,h,c)
def br(slug,zh,en,lon,lat,h,src,q=1,view=None): return model(slug,zh,en,lon=lon,lat=lat,q=q,src=src,height=h,zref='msl',auto=False,view=view)
SAT='pylon positions from Sentinel-2 10 m mosaic (Copernicus) ; '
# ---------------------------------------------------------------- Guangzhou
@br('gz_liede_bridge','猎德大桥','Liede Bridge',113.3285,23.1124,128,SAT+'single shell pylon 128 m above water-level datum, 47+167+219+47 m self-anchored suspension (design data); shell section estimated',view=60)
def f(M,c):
    B=Br(M,c,[(113.3285,23.1124,5.6,-8.3)]); s=1 if np.sin(np.radians(B.az))<0 else -1; top=128.; w=B.w+3.
    # u axis: s*219 to the south, 167 to the north
    B.deck(-300 if s>0 else -300,300,h=3.6,c='#dfe1de')
    n=26; T=np.linspace(0,1,19); hv=lambda t:(w+3.5)*np.sqrt(np.clip(1-((t*1.28-.28)/1.0)**2.6,0,1)) if t>.22 else w+3.5-(.22-t)*10   # half width across the deck: a shell / raindrop outline
    out=[]; inn=[]
    for t in T: z=2+(top-2)*t; hh=max(float(hv(t)),.4); out.append((hh,z,3.2+5.2*(1-t)))
    for sg in(-1,1):                                                 # two curved shell halves meeting at the crown, opening in between
        S=[]
        for hh,z,lu in out:
            i=max(hh-(5.6-1.6*(z/top)),0.); S.append([B.p(-lu/1.0,sg*i,z),B.p(-lu*.55,sg*hh,z),B.p(lu*.55,sg*hh,z),B.p(lu/1.0,sg*i,z)])
        S=np.array(S)[::1]; M.skin(S,WH,0,flip=(sg>0)!=False)
    for zz in (72,84,96,106): B.bx(0,0,5,2*float(hv((zz-2)/(top-2)))-6,zz,zz+3.2,WH)
    B.bx(0,0,20,w*2+16,-6,4,'#c9cbc6')
    zt=106.
    for L,sg in ((219,s),(167,-s)):                                  # spatial main cables from the crown to the deck edges
        for e in (-1,1):
            K=np.linspace(0,1,17); zz=zt+(B.z+2.5-zt)*K-(26 if L>200 else 17)*4*K*(1-K)*.72; vv=e*(2.5+(B.w+1.5-2.5)*np.sin(K*np.pi/2)**1.0); ze=B.zf(sg*L); zz=zt+(ze+2.5-zt)*K-(26 if L>200 else 17)*4*K*(1-K)*.72; Q=[(sg*L*k,v,z) for k,v,z in zip(K,vv,zz)]; M.pipe(np.array([B.p(*q) for q in Q]),.55,'#f2f3f1',METAL,6)
            for k in range(1,int(L/12)): f_=k*12/L; z=np.interp(f_,K,zz); v=np.interp(f_,K,vv); B.cable((sg*f_*L,v,z),(sg*f_*L,e*(B.w+1.2),B.zf(sg*f_*L)),.13)
    B.piers([s*219,s*266,-s*167,-s*214],lu=4)
@br('gz_haiyin_bridge','海印大桥','Haiyin Bridge',113.2812,23.1120,71.4,SAT+'1988, twin-pylon single-plane cable-stayed bridge 35+87.5+175+87.5+35 m; pylons 57.4 m above deck',view=60)
def f(M,c):
    B=Br(M,c,[(113.2812,23.1120,79-25,40-84),(113.2812,23.1120,79+25,40+84)]); m=(B.u[0]+B.u[1])/2; B.deck(m-215,m+215,h=3.,c='#d8dad7')
    for u in (m-87.5,m+87.5):                                        # "goat horn" towers: two legs on the central axis splaying below the deck
        B.bx(u,0,12,B.w*2+4,-6,3,'#b9bbb6'); 
        for sg in(-1,1): B.leg((u,sg*B.w*.85,2),(u,sg*2.4,B.z+26),(4.5,3.4),(4,2.4)); B.leg((u,sg*2.4,B.z+26),(u,sg*1.4,B.z+57.4),(4,2.4),(3,1.6))
        B.bx(u,0,3.6,5.6,B.z+26,B.z+29,CON); B.bx(u,0,3.2,4,B.z+50,B.z+53,CON); B.fan(u,B.z+28,B.z+55,(83,83),(0.,),n=15,r=.2,c='#d8b23c',first=10)
    B.piers([m-175,m-210,m+175,m+210])
def cs(slug,zh,en,lon,lat,h,src,pts,kind,L,n=16,vs=None,vt=None,view=None,q=1,c=CON,lu=5.,ext=60,z=None,colc='#e9ecec',piers=(),zc=.55,mains=None,h_=3.5,ax={}):
    """cable-stayed bridge factory. L = stay reach per pylon [(left,right)...]"""
    @br(slug,zh,en,lon,lat,h,src,q,view)
    def f(M,c_):
        B=Br(M,c_,pts,z=z,**ax); U=B.u
        if mains: m=(U[0]+U[-1])/2; tot=sum(mains); U=[m-tot/2+sum(mains[:i]) for i in range(len(mains)+1)]
        B.deck(U[0]-L[0][0]-ext,U[-1]+L[-1][1]+ext,n=11,h=h_)
        for u,l in zip(U,L):
            pyl(B,u,h,kind,c,lu); top=h-4; z0=B.z+(h-B.z)*zc; v=vs or ((-B.w-.8,B.w+.8) if kind!='waist' else (-B.w*.2,B.w*.2)); vv=vt if vt is not None else (B.w*.95 if kind=='H' else 1.2); B.fan(u,z0,top,l,v,vv if kind!='waist' else None,n=n,c=colc)
        B.piers([U[0]-L[0][0]-k for k in (0,ext-4)]+[U[-1]+L[-1][1]+k for k in (0,ext-4)]+[U[0]-L[0][0]*.55,U[-1]+L[-1][1]*.55]*bool(piers))
cs('gz_hedong_bridge','鹤洞大桥','Hedong Bridge',113.2478,23.0826,128,SAT+'1998, 144+360+144 m; pylon height estimated',[(113.2478,23.0826,-111,-114),(113.2478,23.0826,216,30)],'H',[(140,176),(176,140)],n=18,mains=[360],view=300,q=2)
cs('gz_panyu_bridge','番禺大桥','Panyu Bridge',113.3352,23.0480,140,SAT+'1998, 161+380+161 m; pylon height estimated',[(113.3346,23.0470,103,-30),(113.3346,23.0470,197,338)],'invY',[(155,186),(186,155)],n=20,mains=[380],view=60,q=2)
@br('gz_huangpu_bridge_n','黄埔大桥（北汊斜拉桥）','Huangpu Bridge north channel',113.4822,23.0807,226.14,SAT+'2008, single-pylon cable-stayed, 383 m main span, 226.14 m pylon (structurae.net)',view=320)
def f(M,c):
    B=Br(M,c,[(113.4825,23.0795,-26,139)]); B.deck(-345,420); s=1 if np.cos(np.radians(B.az))>0 else -1; pyl(B,0,226.14,'H',CON,8.); B.fan(0,B.z+92,220,(322,383) if s>0 else (383,322),(-B.w-.8,B.w+.8),B.w*.95,n=22,r=.17,first=20); B.piers([-322*s,383*s,-260*s,-190*s,-120*s])
def sb(slug,zh,en,lon,lat,h,src,pts,sides,sag,L=None,view=None,q=1,zt=None,lu=7.,ext=0,kind='portal',an=True,every=20,c=CON,h_=4.):
    @br(slug,zh,en,lon,lat,h,src,q,view)
    def f(M,c_):
        B=Br(M,c_,pts); u0,u1=B.u[0],B.u[-1]; 
        if L: m=(u0+u1)/2; u0,u1=m-L/2,m+L/2
        e=ext+(56 if an else 0); B.deck(u0-sides[0]-e,u1+sides[1]+e,n=15,h=h_); T=h-4
        for u in (u0,u1): pyl(B,u,T,kind,c,lu)
        susp(B,u0,u1,h,h-sag,sides,every=every)
        if an: anchor(B,u0-sides[0],-1); anchor(B,u1+sides[1],1)
        for s,u,g in ((sides[0],u0,-1),(sides[1],u1,1)):
            if s<400: B.piers([u+g*k for k in np.arange(62,s-10,62)],k=.55)
sb('gz_huangpu_bridge_s','黄埔大桥（南汊悬索桥）','Huangpu Bridge south channel',113.4752,23.0713,192.5,SAT+'2008, suspension bridge 290+1108+350 m, pylons c. 190 m (structurae.net)',[(113.4765,23.0740,-360,-759),(113.4825,23.0795,-402,-450)],(290,350),110,L=1108,view=320)
sb('gz_humen_bridge','虎门大桥','Humen Bridge',113.6157,22.7970,150,SAT+'1997, 888 m suspension span, side spans 302/348.5 m on piers',[(113.6120,22.7949,9,9),(113.6194,22.7991,4,13)],(302,348),82,L=888,view=330)
sb('gz_nansha_bridge_e','南沙大桥·坭洲水道桥','Nansha Bridge, Nizhou Channel',113.5654,22.8860,260,SAT+'2019, 658+1688+522 m, 260 m pylons',[(113.5574,22.8847,6.5,170),(113.5735,22.8811,4,230)],(658,522),178,L=1688,view=20,lu=9.)
sb('gz_nansha_bridge_w','南沙大桥·大沙水道桥','Nansha Bridge, Dasha Channel',113.5190,22.8833,193,SAT+'2019, 360+1200+480 m, 193 m pylons',[(113.5138,22.8809,-22,-2),(113.5241,22.8863,4,-87)],(360,480),128,L=1200,view=330,lu=8.)
sb('zs_shenzhong_bridge','深中大桥（伶仃洋大桥）','Shenzhong Bridge (Lingdingyang Bridge)',113.7257,22.5555,270,SAT+'2024, 580+1666+580 m, 270 m pylons',[(113.7180,22.5528,9,35),(113.7332,22.5578,21,7)],(580,580),172,L=1666,view=340,lu=9.)
cs('zs_zhongshan_bridge','中山大桥（深中通道）','Zhongshan Bridge (Shenzhen-Zhongshan Link)',113.6307,22.5556,213.5,SAT+'2024, 110+185+580+185+110 m, 213.5 m diamond pylons',[(113.6307,22.5556,-270,-67),(113.6307,22.5556,285,96)],'diamond',[(284,282),(282,284)],n=20,mains=[580],view=345,lu=7.,ext=20)
def arch(B,u0,u1,zs,rise,v,wr,hr,c,brace=9,hang=10,truss=False,cr=None,rel=False,mid=False):
    """pair of arch ribs (box or truss) springing at zs (rel: on the deck), lateral bracing, hangers above and columns below the deck"""
    n=36; U=np.linspace(u0,u1,n+1); t=(U-(u0+u1)/2)/((u1-u0)/2); Z=(B.zf(U) if rel else zs)+rise*(1-t*t)
    for e in (-v,0,v) if mid else (-v,v):
        if truss:
            d=hr*(1+.55*t**2)
            for o_ in (-wr/2,wr/2): B.M.pipe(np.array([B.p(u,e+o_,z) for u,z in zip(U,Z)]),.9,c,METAL,4); B.M.pipe(np.array([B.p(u,e+o_,z-q) for u,z,q in zip(U,Z,d)]),.9,c,METAL,4)
            for k in range(n+1):
                a=(U[k],e,Z[k]); b=(U[k],e,Z[k]-d[k]); B.cable(a,b,.55,c)
                if k<n: B.cable((U[k],e,Z[k]) if k%2 else b,(U[k+1],e,Z[k+1]-d[k+1]) if k%2 else (U[k+1],e,Z[k+1]),.5,c)
        else: B.M.sweep(np.array([B.p(u,e,z) for u,z in zip(U,Z)]),[(-wr/2,0),(wr/2,0),(wr/2,-hr),(-wr/2,-hr)][::-1],c,METAL)
        dd=hr if not truss else hr*1.1
        for u in np.arange(u0+hang,u1-1,hang):
            z=np.interp(u,U,Z)-dd; dz=B.zf(u)
            if z>dz+3: B.cable((u,e,z),(u,e,dz),.16,'#e9ecec')
            elif z+dd<dz-5 and not rel: B.leg((u,e,z+dd-1),(u,e,dz-2),(1.6,1.6),(1.6,1.6),c)
    for k in np.linspace(0,n,brace+2)[1:-1].round().astype(int):
        if Z[k]-hr>B.z+7: 
            for zz in ((0,-hr) if truss else (-hr/2,)): B.M.tube(B.p(U[k],-v,Z[k]+zz),B.p(U[k],v,Z[k]+zz),.8,cr or c,METAL,4)
            if k+2<=n: B.cable((U[k],-v,Z[k]),(U[k+2],v,Z[k+2]),.4,cr or c); B.cable((U[k],v,Z[k]),(U[k+2],-v,Z[k+2]),.4,cr or c)
@br('gz_yajisha_bridge','丫髻沙大桥','Yajisha Bridge',113.2690,23.0605,88,SAT+'2000, half-through concrete-filled steel-tube arch 76+360+76 m, rise 76.45 m, springing level estimated',view=300)
def f(M,c):
    B=Br(M,c,[(113.2702,23.0611)]); m=-150. if np.cos(np.radians(B.az))>0 else 150.; B.deck(m-262,m+262); arch(B,m-180,m+180,9,79,B.w+2,3.,4.4,'#dfe3e2',brace=7,truss=True)
    for sg in(-1,1):                                                 # side half arches
        for e in(-B.w-2,B.w+2): T=np.linspace(0,1,12); M.pipe(np.array([B.p(m+sg*(180+76*t),e,8+(B.zf(m+sg*(180+76*t))-10.5)*np.sin(t*np.pi/2)) for t in T]),1.4,'#dfe3e2',METAL,5)
        B.bx(m+sg*181,0,18,B.w*2+16,-6,8,'#b9bbb6'); B.piers([m+sg*256])
@br('gz_xinguang_bridge','新光大桥','Xinguang Bridge',113.3215,23.0515,116,SAT+'2008, 177+428+177 m steel truss arch with V-shaped concrete frames; main arch 416 m clear, rise 104 m, side arches 171 m, rise 56 m, truss 7.5-12 m deep (cces.net.cn); springing level estimated from the lifting height',view=300)
def f(M,c):
    B=Br(M,c,[(113.3216,23.0510,-9,206)]); m=0.; R='#c8402f'; B.deck(m-395,m+395,n=13)
    arch(B,m-208,m+208,11.5,104,B.w+2.5,3.,7.5,R,brace=11,truss=True,hang=12)
    for sg in(-1,1):
        a,b=sorted((m+sg*220,m+sg*391)); arch(B,a,b,11.5,56,B.w+2.5,2.4,5.,R,brace=5,truss=True,hang=12)
        for e in(-B.w-2.5,B.w+2.5): B.leg((m+sg*212,e,6),(m+sg*180,e,B.z-3),(7,4),(6,3.4)); B.leg((m+sg*216,e,6),(m+sg*248,e,B.zf(m+sg*248)-3),(7,4),(6,3.4))
        B.bx(m+sg*214,0,26,B.w*2+16,-6,9,'#b9bbb6'); B.piers([m+sg*391])
@br('gz_mingzhuwan_bridge','明珠湾大桥','Mingzhu Bay Bridge',113.5584,22.7433,120,SAT+'2021, three-main-truss double-deck steel arch, 436 m main span, arch 109 m high; springing level and distance between the decks (10.5 m) estimated',view=300,q=2)
def f(M,c):
    B=Br(M,c,[(113.5555,22.7408,293,270)]); R='#cf6a5a'; B.deck(-400,400,h=1.8,c='#c9796b',box=False); U=np.arange(-400,401,14.5); w=B.w+1.2; LD=10.5   # upper road deck, lower deck, three N trusses between them
    M.sweep(np.array([B.p(u,0,B.zf(u)-LD+1.2) for u in U]),[(-w,0),(w,0),(w,-1.2),(-w,-1.2)][::-1],'#c9796b',METAL)
    for e in (-w,0,w):
        for k,(u,q) in enumerate(zip(U[:-1],U[1:])): B.cable((u,e,B.zf(u)-1.6),(u,e,B.zf(u)-LD+1),.5,R); B.cable((u,e,B.zf(u)-(1.6 if u<0 else LD-1)),(q,e,B.zf(q)-(LD-1 if u<0 else 1.6)),.45,R)
    arch(B,-218,218,11,109,B.w+1.5,2.6,9.,R,brace=11,truss=True,hang=14.5,mid=True)
    for sg in(-1,1): B.bx(sg*218,0,16,B.w*2+12,-6,10,CON); B.piers([sg*314,sg*390]); [B.M.pipe(np.array([B.p(sg*(218+96*t),e,B.zf(sg*(218+96*t))-9.5-(B.z-20)*(1-t)**2) for t in np.linspace(0,1,8)]),1.,R,METAL,4) for e in(-B.w-1.5,B.w+1.5)]
@br('fs_dongping_bridge','东平大桥','Dongping Bridge',113.1179,22.9771,66,SAT+'2006, 95.5+300+95.5 m three-rib steel arch, red; rise estimated',view=300)
def f(M,c):
    B=Br(M,c,[(113.1179,22.9777,4,-70)]); R='#c4483a'; B.deck(-250,250,c='#c9b7ae'); arch(B,-150,150,5,54,B.w+1.5,2.4,4.2,R,brace=9,hang=9)
    n=30; U=np.linspace(-150,150,n+1); t=U/150; M.sweep(np.array([B.p(u,0,5+61*(1-q*q)) for u,q in zip(U,t)]),[(-1.2,0),(1.2,0),(1.2,-3.6),(-1.2,-3.6)][::-1],R,METAL)   # raised centre rib
    for sg in(-1,1):
        for e in(-B.w-1.5,0,B.w+1.5): M.pipe(np.array([B.p(sg*(150+95*q),e,4+(B.zf(sg*(150+95*q))-6.5)*np.sin(q*np.pi/2)) for q in np.linspace(0,1,8)]),1.6,R,METAL,4)
        B.bx(sg*150,0,16,B.w*2+12,-6,5.5,'#b9bbb6'); B.piers([sg*245])
@br('gz_haizhu_bridge','海珠桥','Haizhu Bridge',113.2617,23.1156,24,'1933, rebuilt 1950, restored 2013; steel truss spans 67+48+67 m, axis from OSM; grey-green trusses, height estimated',view=30)
def f(M,c):
    B=Br(M,c,[(113.26165,23.1154)]); G='#8fa0a3'; v=B.w+.6; B.deck(-125,125,h=1.6,box=False,c='#b9beba')
    for a,b in ((-92,-25),(25,92)):
        n=10; U=np.linspace(a,b,n+1); H=B.zf(U)+np.where((np.arange(n+1)==0)|(np.arange(n+1)==n),0,7+4.6*np.sin(np.linspace(0,np.pi,n+1)))
        for e in(-v,v):
            for k in range(n): B.M.tube(B.p(U[k],e,H[k]),B.p(U[k+1],e,H[k+1]),.55,G,METAL,4); B.cable((U[k+1],e,H[k+1]),(U[k+1],e,B.zf(U[k+1])),.35,G); (B.cable((U[k],e,H[k]),(U[k+1],e,B.zf(U[k+1])),.32,G) if k<n/2 else B.cable((U[k],e,B.zf(U[k])),(U[k+1],e,H[k+1]),.32,G)) if 0<k<n-1 else None
        for k in range(1,n): B.M.tube(B.p(U[k],-v,H[k]),B.p(U[k],v,H[k]),.4,G,METAL,4); (B.cable((U[k],-v,H[k]),(U[k+1],v,H[k+1]),.25,G) if k<n-1 else None)
        for u in (a,b): B.bx(u,0,5,2*v+6,-6,B.zf(u)-1.6,'#c9c5b8')
    for e in(-v,v): B.M.tube(B.p(-25,e,B.z+.8),B.p(25,e,B.z+.8),.5,G,METAL,4)
    B.piers([-120,120],lu=2.4)
@br('gz_jiefang_bridge','解放大桥','Jiefang Bridge',113.2587,23.1141,34,'1998, three-span tied tube arches 55+83.6+55 m, axis from OSM polygon; arch height estimated',view=30)
def f(M,c):
    B=Br(M,c,[(113.2587,23.1141)]); W='#e8e4de'; B.deck(-133,133,h=2.); v=B.w*.45
    for a,b,h in ((-98,-43,14),(-41.8,41.8,21),(43,98,14)): arch(B,a,b,0,h,B.w+.6,1.6,2.4,W,brace=3,hang=5,rel=True)
    B.piers([-99,-42.4,42.4,99,-130,130],lu=3)
# ---------------------------------------------------------------- Zhuhai / HZMB (positions bridges.json, OSM) and western delta
@br('zh_hzmb_qingzhou','港珠澳大桥·青州航道桥','HZMB Qingzhou Channel Bridge',113.7316,22.2830,163,'110+236+458+236+110 m, 163 m H pylons with Chinese-knot crossbeam; pylon positions OSM',view=20)
def f(M,c):
    B=Br(M,c,[(113.72936,22.28303),(113.73386,22.28305)]); R='#e8e8e4'; B.deck(B.u[0]-350,B.u[1]+350,h=4.5,n=11); w=B.w+3.4
    for u in B.u:
        B.bx(u,0,22,w*2+16,-10,4,'#b9bbb6'); t=163.
        for sg in(-1,1): B.leg((u,sg*(w+5),2),(u,sg*w,B.z),(9.5,6),(8,5.4),R); B.leg((u,sg*w,B.z),(u,sg*(w-1.5),t),(8,5.4),(6,4.6),R)
        B.bx(u,0,6,w*2,B.z-9,B.z-4,R); kz=t-22.; q=w-1.5                # knot: interlaced diamonds between the leg tops
        for s0 in (1.,.58):
            K=[(0,kz+20*s0),(q*s0,kz),(0,kz-20*s0),(-q*s0,kz)]
            for i in range(4): a,b=K[i],K[(i+1)%4]; B.M.tube(B.p(u,a[0],a[1]),B.p(u,b[0],b[1]),2.1 if s0==1 else 1.7,'#dfe3e6',METAL,4)
        for a in(-1,1): B.M.tube(B.p(u,-q,kz+a*18),B.p(u,q,kz-a*18),1.5,'#dfe3e6',METAL,4)
        B.fan(u,B.z+54,t-46+18,(218,218),(-B.w-.8,B.w+.8),w-2.5,n=14,r=.2,first=26)
    B.piers([B.u[0]-236,B.u[0]-346,B.u[1]+236,B.u[1]+346],lu=5)
@br('zh_hzmb_jianghai','港珠澳大桥·江海直达船航道桥','HZMB Jianghai Channel Bridge (dolphin towers)',113.64947,22.24866,112,'110+129+258+258+129+110 m, three steel dolphin towers c. 110 m; positions OSM',view=20)
def f(M,c):
    B=Br(M,c,[(113.64705,22.24806),(113.64947,22.24866),(113.6519,22.24928)]); B.deck(B.u[0]-239,B.u[2]+239,h=4.5,n=11)
    for u in B.u:                                                    # dolphin: curved mast on the centre line, snout up, fin to one side (across the bridge)
        B.bx(u,0,20,34,-10,4,'#b9bbb6'); B.bx(u,0,8,12,2,B.z-4,CON); T=np.linspace(0,1,21); z=B.z+(112-B.z)*T; ctr=6.5*np.sin(np.pi*T)*1.; wd=np.interp(T,[0,.12,.45,.75,.92,1],[5.2,7.2,9.4,6.8,3.2,.6]); lu=np.interp(T,[0,.5,1],[6.,4.4,1.2]); S=[]
        for zz,cc,ww,l in zip(z,ctr,wd,lu): S.append([B.p(u+l/2*np.cos(a)*1.0,cc+ww/2*np.sin(a),zz) for a in np.arange(12)*np.pi/6])
        C=np.array([rgb('#e9edee')]*20); M.skin(np.array(S),C,METAL); M.add(np.array(S[-1]),[[0,i,i+1] for i in range(1,11)],'#e9edee',METAL)
        f_=[(8.5,B.z+36),(19,B.z+26),(10.5,B.z+50)]; P=np.array([B.p(u,*q) for q in f_]); M.add(np.vstack([P,P+[0,0,.0]+(B.p(1,0,0)-B.p(0,0,0))*1.2]),[[0,1,2],[3,5,4],[0,3,4],[0,4,1],[1,4,5],[1,5,2],[2,5,3],[2,3,0]],'#dfe4e6',METAL)
        B.fan(u,B.z+34,B.z+70,(108,108),(0.,),n=9,r=.24,first=34)
    B.piers([B.u[0]-129,B.u[0]-236,B.u[2]+129,B.u[2]+236],lu=5)
@br('zh_hzmb_jiuzhou','港珠澳大桥·九洲航道桥','HZMB Jiuzhou Channel Bridge (sail towers)',113.5965,22.2205,120,'85+127.5+268+127.5+85 m, two sail-shaped steel towers 120 m; positions OSM',view=20)
def f(M,c):
    B=Br(M,c,[(113.5954,22.21978),(113.59753,22.22116)]); B.deck(B.u[0]-212,B.u[1]+212,h=4.5,n=11); n=20; T=np.linspace(0,1,n+1)
    for u,sg in zip(B.u,(-1,1)):                                     # vertical mast + curved outer rib = sail
        B.bx(u,0,22,32,-10,4,'#b9bbb6'); B.bx(u,0,9,13,2,B.z-4,CON); B.leg((u,0,B.z-4),(u,0,120),(5,5),(3,3),'#eef0ee',METAL)
        rib=np.array([B.p(u+sg*(26*np.sin(np.pi*t**.8*.98)*(1-.25*t)+2),0,B.z+t*(117-B.z)) for t in T]); M.pipe(rib,np.linspace(2.2,1.1,n+1),'#eef0ee',METAL,6)
        for k in range(3,n-1,2): M.tube(rib[k],B.p(u,0,rib[k][2]),.55,'#dfe3e4',METAL,4)
        B.fan(u,B.z+30,114,(118,118),(0.,),n=8,r=.24,first=40)
    B.piers([B.u[0]-127,B.u[0]-209,B.u[1]+127,B.u[1]+209],lu=5)
cs('zh_honghe_bridge','洪鹤大桥','Honghe Bridge',113.4327,22.1689,168.5,SAT+'2020, two cable-stayed bridges in series with 500 m main spans (oeeee.com); tallest pylon 168.484 m, water-drop shape (zhuhaidaily.hizh.cn), used for all four',[(113.4330,22.1690,-504,-320),(113.4330,22.1690,-74,-64),(113.4330,22.1690,325,176),(113.4330,22.1690,753,430)],'diamond',[(230,246),(246,226),(226,246),(246,230)],n=18,mains=None,view=330,q=2,ext=20)
cs('zh_jinhai_bridge','金海大桥','Jinhai Bridge',113.4603,22.0966,137,SAT+'2024, road-rail four-pylon cable-stayed 3x340 m, 49.6 m wide deck, pylons 106.8 m above deck (thepaper.cn); tower shape simplified',[(113.4566,22.0950,-125,-90),(113.4566,22.0950,177,66),(113.4566,22.0950,479,222),(113.4566,22.0950,782,380)],'H',[(160,166)]*3+[(166,160)],n=13,view=330,q=2,ext=20,ax=dict(roads=(1,)))   # axis from the two carriageways
cs('jm_huangmaohai_bridge','黄茅海大桥','Huangmaohai Bridge',113.0909,22.0092,254.7,SAT+'2024, 2x720 m three-pylon cable-stayed, 254.7 m slender-waist round pylons (ycwb.com)',[(113.0909,22.0092,-693,-215),(113.0909,22.0092,-9,14),(113.0909,22.0092,679,239)],'waist',[(330,352),(352,352),(352,330)],n=26,view=340,vs=None,ext=30,zc=.58)
cs('zh_gaolangang_bridge','高栏港大桥','Gaolan Port Bridge',113.1213,22.0210,254.7,SAT+'2024, 700 m cable-stayed span, 254.7 m round pylons (ycwb.com)',[(113.1213,22.0210,-327,-157),(113.1213,22.0210,316,181)],'waist',[(330,344),(344,330)],n=26,mains=[700],view=330,ext=30,zc=.58)
cs('fs_fulong_xijiang_bridge','富龙西江特大桥','Fulong Xijiang Bridge',112.8427,22.9980,194.3,SAT+'2024, 176+580+176 m cable-stayed span, pylons 194.3 m (fsonline.com.cn); pylon shape simplified',[(112.8365,22.9952,412,130),(112.8365,22.9952,856,496)],'H',[(260,284),(284,260)],n=20,mains=[580],view=310,q=2)
cs('gz_panzhong_bridge','番中大桥','Panzhong Bridge',113.3739,22.7671,110,SAT+'cable-stayed span c. 340 m between Nansha and Zhongshan; pylon height estimated from shadow',[(113.3738,22.7665,-109,-61),(113.3738,22.7665,133,189)],'H',[(150,166),(166,150)],n=16,view=310,q=2)
