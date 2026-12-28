"""Large halls: Canton Fair, railway stations, airport, convention centres, sports halls, Nansha port"""
from kit import *
from m_02_civic import bowl,sport,loc
def bump(x): return np.abs(np.sin(np.pi*x))
@model('gz_canton_fair_a','广交会展馆A区','Canton Fair Complex Area A',['7b64bf97'],q=1,src='OSM footprint and 2-storey hall parts; undulating roof on 126.6 m trusses, c. 40 m (AXS Satow 2002)',view=20)
def f(M,c): fair(M,c.g[0],-2.,58,40,'#d8dee1','#8fb0c0',amp=7,phase=0)
@model('gz_canton_fair_b','广交会展馆B区','Canton Fair Complex Area B',['2c66ca23'],q=1,src='OSM footprint; 2008, roof waves as area A, height estimated',view=20)
def f(M,c): fair(M,c.g[0],-2.,58,38,'#dde2e4','#93b4c4',amp=6,phase=.35)
@model('gz_canton_fair_c','广交会展馆C区','Canton Fair Complex Area C',['de0ae7bc'],q=2,src='OSM footprint; height estimated',view=20)
def f(M,c): fair(M,c.g[0],-2.,54,34,'#d2dadd','#8aa9b8',amp=4,phase=.2)
@model('gz_canton_fair_d','广交会展馆D区','Canton Fair Complex Area D',['ffb8dd54'],q=2,src='OSM footprint; phase IV 2022, white roofs in long waves, height estimated',view=20)
def f(M,c): fair(M,c.g[0],-2.,64,36,'#eceff0','#a7c3cf',amp=6,phase=.0,step=16)
def fair(M,g,t,bay,H,c1,c2,amp=6,phase=0,step=18):
    g=g.simplify(1.); x0,y0,x1,y1=g.bounds; o=np.array([x0,y0]); hy=y1-y0
    zf=lambda p:(lambda q:H-amp+amp*np.sin((q[...,1]/hy*1.35+phase)*2*np.pi)*.55+amp*.6*bump(q[...,0]/bay+.0)-2)(rot(p-o,-t))
    cf=lambda i,j,p:(c2,GLASS) if j%6==5 else ((c1,METAL) if i%4 else (rgb(c1)*.88,METAL))
    shell(M,g,zf,t,bay/6,step,cf=cf,o=o,th=2.); walls(M,g,zf,5.,c='#7c98a6')
    lo=g.buffer(4); M.extr(lo.difference(g.buffer(-6)),0,7,'#bfc6c7',0,'#c9cdcb')
    W=lambda p:rot(p,t)+o
@model('gz_poly_expo','保利世贸博览馆','Poly World Trade Center Expo',['53b2e2bc'],q=2,src='OSM footprint; height estimated',view=20)
def f(M,c): fair(M,c.g[0],-3.,48,30,'#c9d0d3','#87a6b5',amp=3,phase=.1)
@model('gz_south_station','广州南站','Guangzhou South Railway Station',['197d18d5'],q=1,src='OSM footprint; 15 platforms/28 tracks, TFP Farrells: banana-leaf roof shells with central skylight, c. 50 m',view=30)
def f(M,c):
    g=c.g[0].simplify(1.5); t=34.; ce=np.array(g.minimum_rotated_rectangle.centroid.coords[0]); L=shapely.transform(g,lambda p:rot(p-ce,-t)); x0,y0,x1,y1=L.bounds; w=33.     # local y = track direction (124 deg)
    def zf(p):
        q=rot(p-ce,-t); u=q[...,0]/w; v=q[...,1]/((y1-y0)/2); leaf=4.2*np.sqrt(np.clip(1-(2*(u-np.floor(u))-1)**2,0,1)); ax=16*np.exp(-(q[...,0]/34)**2); return 26+leaf+ax*(1-.55*np.abs(v)**2)+4*(1-v*v)
    def cf(i,j,p):
        q=rot(p-ce,-t); u=q[0]/w; f_=u-np.floor(u); 
        if abs(q[0])<17: return ('#9fc4d3',GLASS) if (j%4) else ('#eef1f2',METAL)
        return ('#a9c6d2',GLASS) if f_<.17 else ('#e6eaeb' if j%3 else '#d6dcde',METAL)
    shell(M,g,zf,t,w/6,15,cf=cf,o=ce-rot(np.array([0,0]),t)+0,th=1.6); walls(M,g,zf,9.,c='#83a0ad',z0=0,bay=11)
    M.extr(g.buffer(6).difference(g.buffer(-14)),0,8.5,'#b9bfbf',0,'#c6c9c6')
@model('gz_baiyun_station','广州白云站','Guangzhou Baiyun Railway Station',['85b55e16'],q=1,src='OSM footprint; opened 2023, 11 platforms/21 tracks, "kapok flower" roof with central oculus, c. 40 m',view=20)
def f(M,c):
    g=c.g[0].simplify(1.); ce=np.array(g.centroid.coords[0]); x0,y0,x1,y1=g.bounds; a,b=(x1-x0)/2,(y1-y0)/2; mid=ce
    def pol(p): q=(p-mid)/np.array([a,b]); return np.hypot(q[...,0],q[...,1]),np.arctan2(q[...,1],q[...,0])
    def zf(p): r,th=pol(p); return 24+14*np.exp(-(r/.62)**2)+3.2*np.abs(np.sin(th*4+r*2.2))*np.clip(r,0,1)
    nT=128; R_=np.r_[0,.10,.20,np.linspace(.28,1.5,15)]; T=lambda k:2*np.pi*k/nT; X=lambda r,k:mid+np.array([a,b])*r*np.array([np.cos(T(k)-r*.55),np.sin(T(k)-r*.55)]); gp=g; shapely.prepare(gp)
    def zf(p): r,th=pol(p); return 24+14*np.exp(-(r/.62)**2)+3.4*np.abs(np.sin((th+r*.55)*4))*np.clip(r*1.5,0,1)
    for i in range(len(R_)-1):
        for k in range(nT):
            q=Polygon([X(R_[i],k),X(R_[i+1],k),X(R_[i+1],k+1),X(R_[i],k+1)] if i else [mid,X(R_[1],k),X(R_[1],k+1)])
            if not gp.contains(q): q=gp.intersection(q)
            c_,mm=('#8fb9ca',GLASS) if i<2 else (('#a6c6d2',GLASS) if k%16 in(15,0) else ('#eceff0' if (k//4)%2 else '#e0e5e7',METAL))
            for s_ in getattr(q,'geoms',[q]):
                if s_.geom_type=='Polygon' and s_.area>.5: p=np.array(s_.exterior.coords)[:-1]; M.cap(p,zf(p),c_,mm)
    r=ccw(np.array(g.exterior.segmentize(8).coords)[:-1]); z=zf(r); M.skin(np.stack([np.c_[r,z-1.6],np.c_[r,z]]),'#f3f5f5',METAL); walls(M,g,zf,7.,c='#83a0ad',bay=9); M.extr(g.buffer(5).difference(g.buffer(-12)),0,8,'#c3c8c7',0,'#ccd0cd')
@model('gz_east_station','广州东站','Guangzhou East Railway Station',['72d41366'],q=2,src='OSM footprint; 1996 terminal building with stepped tower-like front, height estimated',view=20)
def f(M,c):
    r=simp(c.r[0],1.5); M.tower(r,0,22,fl=5.5,sp=.4,bay=9,fin=.3,cg='#6a8794',cs='#d9d4c8',cf='#e3ded2',rk=dict(plant=None,c='#b6b8b2')); g=Polygon(r); ce,a,b,t=mrr(r); 
    h=c.g[0].buffer(-22); h=max(getattr(h,'geoms',[h]),key=lambda q:q.area); q=ccw(np.array(h.simplify(4).exterior.coords)); M.tower(q,21,34,fl=6,sp=.35,bay=8,fin=.25,cg='#6a8794',cs='#dcd8cd',cf='#e8e4d9',rk=dict(plant=(.6,5),c='#a7b0ae'))
@model('gz_guangzhou_station','广州站（广州火车站）','Guangzhou Railway Station',['f2f9875e','c1995acc','fa891b4a'],q=1,src='OSM footprints; 1974 terminal, c. 28 m, roof slogan signs and clock',height=31,view=335)
def f(M,c):
    g=c.g[0]; W_='#ddd8ca'
    for q in getattr(g,'geoms',[g]):
        r=simp(np.array(q.exterior.coords),1.); M.facade(r,0,19,fl=6.3,sp=.32,bay=5,fin=.35,cg='#66808c',cs=W_,cf='#ebe6da'); M.poly(Polygon(r,[h.coords for h in q.interiors]),19,'#b3b3aa'); 
        for h in q.interiors: hr=ccw(np.array(h.coords)); M.skin(np.stack([np.c_[hr,np.full(len(hr),z)] for z in (0,19)]),W_,flip=True)
    ce,a,b,t=mrr(np.array(max(getattr(g,'geoms',[g]),key=lambda q:q.area).exterior.coords)); t=t-180; T_=lambda x,y:rot(np.array([x,y],float),t)+ce; 
    front=-b/2+9
    M.box(*T_(0,front),72,18,18,27,W_,t); M.box(*T_(0,front-9.2),66,.4,3,24,'#5f7c8a',t,GLASS); M.box(*T_(0,front),12,10,27,31,'#e6e1d4',t); 
    p=T_(0,front-5.2); R=[np.r_[rot(np.array([2.*np.cos(q),0]),t)+p,29+1.9*np.sin(q)] for q in np.linspace(0,2*np.pi,16,endpoint=False)]; M.add(R,[[0,i,i+1] for i in range(1,15)],'#f5f5f0',LIGHT)
    for x0,n in ((-31,4),(12,4)):
        for k in range(n): q=T_(x0+k*6,front-6); M.box(q[0],q[1],4.2,.6,27.6,31.8,'#d2281f',t,LIGHT)
    for r in c.r[1:]: r=simp(r,.8); M.extr(Polygon(r),8,9.4,'#cfd3d2',0,'#c3c8c7',0,True)
def airroof(M,g,t,H,zfun,w,c1='#e4e8ea',c2='#9fbecb',z0=0,wall='#7f9dab',cell=None,inset=5.,every=3):
    ce=np.array(g.minimum_rotated_rectangle.centroid.coords[0]); L=lambda p:rot(p-ce,-t); zf=lambda p:zfun(L(p)); cu,cv=cell or (w,w)
    shell(M,g,zf,t,cu,cv,cf=lambda i,j,p:(c2,GLASS) if (i%every==every-1 and j%2==0) else (c1 if (i//every)%2 else rgb(c1)*.95,METAL),o=ce,th=1.5); walls(M,g,zf,inset,z0=z0,c=wall,bay=12)
def pier(M,g,H=17,c1='#dfe4e6',c2='#9dbccb',w=14):
    """concourse arms: arched section across the local width"""
    b=g.boundary; zf=lambda p:H-6+6*np.sqrt(np.clip(shapely.distance(shapely.points(p[...,0],p[...,1]),b)/22,0,1)); ce,a,bb,t=mrr(g)
    shell(M,g,zf,t,w,w,cf=lambda i,j,p:(c2,GLASS) if (i%3==0 and b.distance(Point(p))>w*.62) else (c1,METAL),o=ce,th=1.4); walls(M,g,zf,3.,c='#7f9dab',bay=12)
@model('gz_airport_t1','白云国际机场T1航站楼','Baiyun International Airport Terminal 1',['ede0aaf8','5bc15c54','40613419'],q=1,src='OSM footprints; 2004, Parsons/URS Greiner, arched main hall c. 40 m, membrane skylights',view=345)
def f(M,c):
    m=c.g[0]; airroof(M,m,-14.,40,lambda q:22+16*np.cos(np.clip(q[...,1]/135,-1,1)*np.pi/2)+1.5*bump(q[...,0]/18),18,cell=(9,16),every=2)
    for g in c.g[1:]: pier(M,g.difference(m.buffer(2)),18)
@model('gz_airport_t2','白云国际机场T2航站楼','Baiyun International Airport Terminal 2',['600e887b'],q=1,src='OSM footprint; 2018, GDAD, 43.5 m wave roof',view=345)
def f(M,c):
    g=c.g[0].simplify(1.5); ce,a,b,t=loc(c.r[0]); core=g.buffer(-44).buffer(44).intersection(g); cp=max(getattr(core,'geoms',[core]),key=lambda q:q.area); t=-14.
    airroof(M,cp,t,43,lambda q:30+6*np.sin(q[...,0]/72*2*np.pi)*.6+8*np.cos(np.clip(q[...,1]/230,-1,1)*np.pi/2),18,cell=(18,20),every=4)
    pier(M,g.difference(cp.buffer(1)),20,w=18)
@model('gz_airport_t3','白云国际机场T3航站楼','Baiyun International Airport Terminal 3',['a68a7f52'],q=1,src='OSM footprint; opened Oct 2025, T-shaped finger with flowing "flower" roof, c. 44 m',view=345)
def f(M,c):
    g=c.g[0]; b=Polygon(g.exterior).boundary; o=c.ll([113.3150],[23.3668])[0]
    d=lambda p:shapely.distance(shapely.points(p[...,0],p[...,1]),b)
    def zf(p): e=d(p); k=np.exp(-(np.hypot(p[...,0]-o[0],p[...,1]-o[1])/330)**2); return 12+7*np.sqrt(np.clip(e/24,0,1))+k*22*np.clip(e/75,0,1)**.8+1.6*k*np.sin(p[...,0]/19)
    ax=np.radians(74.); U=np.array([np.cos(ax),np.sin(ax)]); V=np.array([-U[1],U[0]])            # north axis of the hall
    def cf(i,j,p):
        q=p-o; y=q@U; x=q@V
        if -230<y<190 and abs(x)<62+np.clip(-y,0,230)*.42:
            w=(34 if y>0 else 34+(-y)*.33); s=x/w*2.2; return ('#6f8c99',GLASS) if abs(s-np.round(s))>.36 else ('#f4f5f4',METAL)
        return ('#a3c4d2',GLASS) if d(p)>17 and i%3==0 else ('#f1f3f3',METAL)
    shell(M,g,zf,-14.,9,9,cf=cf,o=o,th=1.6); walls(M,g,zf,4.,c='#83a3b1',bay=14)
@model('gz_airport_tower','白云国际机场塔台','Baiyun Airport control tower and ATC building',['7a37eec9'],q=2,src='OSM ATC building footprint; tower 109 m (CAAC), position on the building estimated',height=109,view=345)
def f(M,c):
    r=simp(c.r[0],1.); M.tower(r,0,20,fl=5,sp=.4,bay=7,fin=.2,cg='#6d8894',cs='#e2e4e1',rk=dict(plant=None)); p=np.array(Polygon(r).representative_point().coords[0]); ctower(M,p,109)
def ctower(M,p,H,r=4.6,col='#e4e6e4'):
    M.revolve([(r*1.5,0),(r,H*.25),(r*.86,H*.78),(r*1.6,H*.86)],col,0,16,*p); M.revolve([(r*1.75,H*.86),(r*1.75,H*.885),(r*1.55,H*.89),(r*1.85,H*.945),(r*1.9,H*.955),(r*1.2,H*.965)],np.array([rgb('#d5d8d6'),rgb('#d5d8d6'),rgb('#4f7486'),rgb('#eef0ee'),rgb('#dfe2e0')]),np.array([0,0,1,0,0]),20,*p); M.cap(ellipse(r*1.2,r*1.2,20,*p),H*.965,'#c5cac8'); M.tube([*p,H*.96],[*p,H],.4,'#d8483a',METAL,5); M.ball(p[0]+2,p[1],H*.975,1.4,'#f4f4f2',0,8,5)
@model('gz_baiyun_convention','广州白云国际会议中心','Baiyun International Convention Center',['c6ccddf1'],q=1,src='OSM footprint (five parallel blocks); 2007, c. 42 m; sloping planted/stone roofs (BUROII+CITIC)',view=335)
def f(M,c):
    g=c.g[0]; 
    for k,p in enumerate(sorted(getattr(g,'geoms',[g]),key=lambda q:q.centroid.y)):
        p=p.simplify(.8); o=np.array(p.centroid.coords[0]); u=np.array([np.cos(np.radians(64-90)),np.sin(np.radians(64-90))]); ext=max(abs((np.array(p.exterior.coords)-o)@u)); zf=lambda q,o=o:24+13*np.clip(((q-o)@u)/ext,-1,1)*(-1)+3*np.cos(np.clip(((q-o)@u)/ext,-1,1)*3); shell(M,p,zf,64-90,16,16,cf=lambda i,j,q:('#8fae74',FOLIAGE) if (i%5 in(1,2)) else ('#d8d2c3',0),o=o,th=2.2,edge='#e6e1d3'); walls(M,p,zf,3.,c='#7793a0',c2='#d8d2c3',bay=7,drop=2.2)
@model('gz_baiyun_intl_hall','白云国际会议中心国际会堂','Guangzhou International Conference Hall',['a01bd13e'],q=1,src='OSM plot outline 247x239 m; 2023, He Jingtang: Lingnan double-eave roof, c. 60 m',view=335)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); t=t-90 if t>45 else t; t=t if abs(t)<=45 else 0; T_=lambda x,y:rot(np.array([x,y],float),t)+ce; R='#6f7d78'
    M.box(*ce,212,196,0,6,'#d2ccbd',t,0,'#c9c6b8'); M.facade(rect(186,150,*ce,t),6,30,fl=8,sp=.3,bay=9,fin=.35,cg='#7393a1',cs='#e2dbca',cf='#efe8d8')
    for w,d,z,h in ((206,170,29,9),(166,128,40,8)): M.hip(w,d,z,h,R,ridge=w*.62,cx=ce[0],cy=ce[1],a=t,style='wudian',cr='#c9b27a',sag=.16,lift=.18,k=7)
    M.facade(rect(150,112,*ce,t),32,41,fl=9,sp=.2,bay=7,fin=.35,cg='#89a9b6',cs='#e2dbca',cf='#efe8d8'); M.facade(rect(104,70,*ce,t),45,52,fl=7,sp=.2,bay=7,fin=.35,cg='#89a9b6',cs='#e2dbca',cf='#efe8d8'); M.hip(124,90,51,9.5,R,ridge=62,cx=ce[0],cy=ce[1],a=t,style='wudian',cr='#c9b27a',sag=.16,lift=.18,k=7)
    for s in(-1,1): M.box(*T_(s*98,0),16,120,6,17,'#ded7c6',t,0,'#bfc3b6')
@model('gz_utown_stadium','大学城中心体育场','University Town Central Stadium',['52fa2577'],q=1,src='OSM footprint; 39,346 seats, 2007; canopy height estimated',view=0)
def f(M,c):
    """two crescent stands (west one larger, tips north and south). The mapped edge is a saw of about 40 teeth, 4 to 8 m deep; drawn as the smooth line through their middle, same area"""
    g=c.g[0]; inn=Polygon(max(g.interiors,key=lambda q:Polygon(q).area)); inn=inn.buffer(-14).buffer(14); q=resample(np.array(inn.exterior.coords),720); F=np.fft.fft(q[:,0]+1j*q[:,1]); k=np.fft.fftfreq(720,1/720); F*=np.exp(-(k/9)**2); q=np.fft.ifft(F); inn=Polygon(np.c_[q.real,q.imag]); ce=np.array(inn.centroid.coords[0]); r=ccw(np.array(g.exterior.coords))-ce; h=np.diff(np.hypot(*np.vstack([r,r[:1]]).T)); r=np.roll(r,-int(np.argmin(h))-1,0); n0=int(np.argmax(np.diff(np.hypot(*r.T))))+1; arcs=(r[:n0],r[n0:]); A=[]      # the two radial cuts at the tips are the largest steps in radius
    for q in arcs:                                                          # east, west: r(angle) as one smooth curve; the straight radial cuts between them stay
        w=np.array(LineString(q).segmentize(.25).coords); t=np.unwrap(np.arctan2(w[:,1],w[:,0])); p=np.polynomial.Polynomial.fit(t,np.hypot(*w.T),8); d=np.linspace(t[0],t[-1],2000); A.append((d,p(d)))
    A[1]=(A[1][0]+2*np.pi*round((A[0][0][-1]-A[1][0][0])/(2*np.pi)),A[1][1]); mN=(A[0][0][-1]+A[1][0][0])/2; mS=(A[1][0][-1]+A[0][0][0]+2*np.pi)/2; E_=((mS-2*np.pi,mN),(mN,mS)); L=[np.r_[0,np.cumsum(np.hypot(np.diff(q*np.cos(d)),np.diff(q*np.sin(d))))] for d,q in A]; K=4; n=[K*8*round(96/8*l[-1]/(L[0][-1]+L[1][-1])) for l in L]; o,T_=[],[]
    for (d,q),l,k,(m0,m1) in zip(A,L,n,E_): s=np.linspace(0,l[-1],k); a=np.interp(s,l,d); o.append(ce+np.c_[np.cos(a),np.sin(a)]*np.interp(s,l,q)[:,None]); T_.append(m0+(a-d[0])/(d[-1]-d[0])*(m1-m0))
    o=np.vstack(o); T_=np.concatenate(T_); U=np.c_[np.cos(T_),np.sin(T_)]; b=inn.boundary; i=np.array([max(np.hypot(*(np.array(z.coords[0])-ce)) for z in getattr(x,'geoms',[x])) for x in (b.intersection(LineString([ce,ce+u*300])) for u in U)]); s0=np.argmin(((o-np.array(c.g[0].exterior.coords)[0])**2).sum(1)); bowl(M,c,H=30,g=g,roof='#eef0f0',seat=('#4a8f5a','#d9c04a','#4a8f5a'),wave=5,rcov=.45,rings=(o,ce+U*i[:,None],K,s0),pa=89.3)   # pa: axis of the mapped pitch
@model('gz_science_center','广东科学中心','Guangdong Science Center',['cf47ad36'],q=1,src='OSM footprint: kapok flower / aircraft-carrier shape, c. 64 m; roof heights estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(.8); b=g.boundary; o=np.array(g.representative_point().coords[0]); o=np.array([30.,10.]) if g.contains(Point(30,10)) else o
    def zf(p): e=shapely.distance(shapely.points(p[...,0],p[...,1]),b); r=np.hypot(p[...,0]-o[0],p[...,1]-o[1]); return 14+20*np.sqrt(np.clip(e/52,0,1))+16*np.exp(-(r/70)**2)+np.clip((r-90)/120,0,1)*9
    shell(M,g,zf,20,9,9,cf=lambda i,j,p:('#7fa9bb',GLASS) if (i%6==5) else ('#cdd5d9' if i%2 else '#d9dfe2',METAL),o=o,th=2.); walls(M,g,zf,2.5,c='#6f8f9e',bay=9)
@model('gz_asian_games_gym','亚运城综合体育馆','Asian Games Town Gymnasium',['b35da28d'],q=1,src='OSM footprint; 2010, ribbon-like stainless roof, 34 m (GDAD)',view=20)
def f(M,c):
    g0=c.g[0]; g=curved(g0,straight=30.,corner=42.); b=g.boundary
    def zf(p): e=shapely.distance(shapely.points(p[...,0],p[...,1]),b); return 11+19*np.sqrt(np.clip(e/46,0,1))+3*np.sin(p[...,0]/40+p[...,1]/60)
    zf=eased(g,zf); shell_fine(M,g,g0,zf,25,10,10,lambda i,j,p:('#9ab8c6',GLASS) if (j%9==8) else ('#dfe3e5' if (i//2)%2 else '#cbd3d7',METAL),o=(0,0),th=2.); walls_fine(M,g,zf,4.,c='#6f8f9e',bay=8)
@model('gz_guangzhou_gymnasium','广州体育馆','Guangzhou Gymnasium',['a8ea0aa7'],q=1,src='OSM footprint (three shells); 2001, Paul Andreu, translucent roofs like carambola slices',view=300)
def f(M,c):
    g=c.g[0]; ps=list(getattr(g,'geoms',[g]))
    if len(ps)==1: s=g.buffer(-14); ps=[q.buffer(14).intersection(g) for q in getattr(s,'geoms',[s]) if q.area>500]
    for p in ps:
        ce,a,b,t=mrr(p); zf=lambda q,ce=ce,a=a,b=b,t=t:(lambda L:1.5+(28 if a>170 else 21)*np.sqrt(np.clip(1-(L[...,1]/(b/2+2))**2,0,1))*np.sqrt(np.clip(1-(L[...,0]/(a/2+4))**2,0,1)))(rot(q-ce,-t))
        shell(M,p,zf,t,a/24,b/12,cf=lambda i,j,q:('#f1f3f1',METAL) if (j in(5,6)) else (('#dfe9ea',GLASS) if i%2 else ('#c9d7da',GLASS)),o=ce,th=1.5); 
        L_=np.linspace(-a/2,a/2,13); M.pipe(np.array([[*(rot(np.array([x,0]),t)+ce),zf(rot(np.array([x,0]),t)+ce)+.6] for x in L_]),.9,'#ffffff',METAL,4)
@model('gz_chimelong_circus','长隆国际大马戏','Chimelong International Circus',['c64a07f1'],q=1,src='OSM footprint, circular hall 128 m; height estimated',view=20)
def f(M,c):
    r=128/2; M.facade(ellipse(r-4,r-4,48),0,15,fl=7.5,sp=.35,bay=8,smooth=True,fin=.3,cg='#8a6a3a',cs='#d9a441',cf='#b8402f',mg=0); n=48; C=np.where((np.arange(n)%4<2)[:,None],rgb('#c43b2d'),rgb('#ecc75a'))
    P=[(r,15),(r*.8,21),(r*.55,29),(r*.3,38),(r*.08,48)]; M.skin(np.stack([np.c_[ellipse(q,q,n),np.full(n,z)] for q,z in P]),np.broadcast_to(C,(4,n,3)),0); M.cap(ellipse(r,r,n),15,'#8a5a3a',down=True); M.revolve([(5,47.5),(5.6,52),(3.4,55),(.2,62)],'#ecc75a',METAL,12)
    for k in range(8): p=ellipse(r+1,r+1,8)[k]; M.revolve([(2.5,0),(2.5,18),(3.4,18.5),(.1,27)],'#ecc75a' if k%2 else '#c43b2d',0,8,*p)
@model('gz_chimelong_hotel','长隆酒店','Chimelong Hotel',['2c34dbd5'],q=1,src='OSM footprint; African-style wings, 8-9 F; heights estimated',view=335)
def f(M,c):
    r=simp(c.r[0],1.); H=34; M.facade(r,0,H,fl=4.25,sp=.34,bay=6,fin=.45,cg='#6e7f80',cs='#d8b98a',cf='#e2c79c'); g=c.g[0].simplify(1.); b=g.boundary; zf=lambda p:H+np.clip(shapely.distance(shapely.points(p[...,0],p[...,1]),b)*.42,0,6); ce,a,bb,t=mrr(r); shell(M,g.buffer(1.5,join_style=2),lambda p:zf(p),t,7,7,cf=lambda i,j,p:('#925d3f' if i%2 else '#976142',0),o=ce,th=.8,edge='#7a4a30')
    for k in range(0,len(r),9): p=r[k]; M.revolve([(4,0),(4,H+4),(5.4,H+5),(2,H+12),(.1,H+17)],'#c9955c',0,8,*p)
def sts():
    """ship-to-shore gantry crane, quay along +y, boom towards +x (sea). 60 m gauge set, 75 m high, blue/white"""
    o=Mesh(); B='#2f6db0'; W_='#e9ecec'; R='#d2452f'
    for x in (-15,15):
        for y in (-9,9): o.box(x,y,1.8,1.8,0,46,B); o.box(x,y*1.02,3.2,7,0,2.4,'#555c60')
        o.box(x,0,1.7,18,14,16,B); o.box(x,0,1.6,18,44,46,B)
    for y in (-9,9): o.box(0,y,30,1.4,14,15.6,B); o.tube([-15,y,16],[15,y,44],.6,B,METAL,4); o.box(0,y,30,1.4,44,46,B)
    for y in (-3.2,3.2): o.box(-20,y,38,1.3,46,48.6,W_); o.box(35,y,72,1.3,46,48.6,W_)
    for x in range(-36,72,9): o.box(x,0,.9,6.4,46.6,47.8,W_)
    for y in (-3.4,3.4): o.tube([15,y*2.4,46],[13,y*.5,74],.8,B,METAL,4); o.tube([-15,y*2.4,46],[11,y*.5,74],.6,B,METAL,4); o.tube([13,y*.5,74],[42,y,48.6],.32,R,METAL,4); o.tube([13,y*.5,74],[68,y,48.6],.32,R,METAL,4); o.tube([13,y*.5,74],[-36,y,48.6],.32,R,METAL,4)
    o.box(-30,0,11,8,48.6,54,W_,0,0,'#c9cfd0'); o.box(38,0,5,5.5,42,45.5,R); o.box(43,0,2.6,2.6,40,43,'#4f7486',0,1); return o
def quay_port(M,polys,sea,ncr,o,rg,boxes=700,gap=36):
    cr=sts()                                                 # containers and yard gantries: src/ground/ports.py
    for g,n in zip(polys,ncr):
        L=shapely.transform(g,lambda q:q-o); mr=L.minimum_rotated_rectangle; p=np.array(mr.exterior.coords)[:4]; best=max(range(4),key=lambda i:((p[i]+p[(i+1)%4])/2-p.mean(0))@sea); a,b=p[best],p[(best+1)%4]; u=(b-a)/np.hypot(*(b-a)); N=np.array([u[1],-u[0]]); N=N if N@sea>0 else -N; Lq=np.hypot(*(b-a)); ang=np.degrees(np.arctan2(N[1],N[0]))
        for k in range(n):
            q=a+u*Lq*(k+.5+rg.uniform(-.25,.25))/n
            ln=LineString([q+N*300,q-N*900]).intersection(L)
            if ln.is_empty: continue
            cs=np.array(getattr(ln,'geoms',[ln])[0].coords) if not hasattr(ln,'geoms') else np.array(ln.geoms[0].coords); e=max(cs,key=lambda z:z@N)
            if abs((e-a)@N)>70: continue
            q=e-N*20; M.inst(cr,q[0],q[1],0,ang)
def lu(i):
    r=duckdb.sql(f"select geometry from '{A}/data/raw/landmarks_gz/land_use.parquet' where names.primary='{i}'").fetchall(); return shapely.transform(wkb.loads(bytes(r[0][0])),lambda p:np.c_[ll2xy(p[:,0],p[:,1])])
def port(slug,zh,en,area,n,sea,lon,lat,src,boxes=160):
    @model(slug,zh,en,lon=lon,lat=lat,q=2,src=src,height=76,auto=False,view=290)
    def f(M,c): quay_port(M,[lu(area)],np.array(sea,float),[n],c.o,M.rng,boxes)
S_='terminal polygon from OSM land use; crane count approximate, crane positions by rule along the mapped quay'
port('gz_nansha_port_1','南沙港区一期码头','Nansha Port Phase I','广州港南沙港区一期码头',13,(1,.35),113.6735,22.6530,S_)
port('gz_nansha_port_2','南沙港区二期码头','Nansha Port Phase II','广州港南沙港区二期码头',18,(1,.25),113.6777,22.6380,S_)
port('gz_nansha_port_3','南沙港区三期码头','Nansha Port Phase III','广州港南沙港区三期码头',20,(1,.2),113.6825,22.6175,S_)
port('gz_nansha_port_4','南沙港区四期全自动化码头','Nansha Port Phase IV (automated)','广州港南沙港区四期全自动化码头',9,(.3,1),113.6600,22.6600,S_,110)
@model('gz_nansha_ferry','南沙客运港','Nansha Passenger Port',['b23d66d4'],q=2,src='OSM footprint; shell-shaped terminal, height estimated',view=30)
def f(M,c):
    g=c.g[0].simplify(.6); b=g.boundary; zf=lambda p:9+13*np.sqrt(np.clip(shapely.distance(shapely.points(p[...,0],p[...,1]),b)/38,0,1)); ce,a,bb,t=mrr(g); shell(M,g,zf,t,6,6,cf=lambda i,j,p:('#9fc0ce',GLASS) if i%5==4 else ('#eef0ef' if i%2 else '#e1e6e7',METAL),o=ce); walls(M,g,zf,3.,bay=6)
