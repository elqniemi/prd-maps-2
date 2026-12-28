"""Foshan, Zhuhai, Zhongshan, Jiangmen, Zhaoqing, Qingyuan"""
from kit import *; from kit import _con
from m_02_civic import bowl,sport,loc
from m_03_towers import T,ST,crown
from m_04_historic import pagoda,hall,RED,ll_ring,lattice
from m_05_big import ctower,pier
def D(g):
    """distance to the footprint edge, normalised to the deepest point"""
    b=Polygon(g.exterior).boundary if g.geom_type=='Polygon' else g.boundary; f=lambda p:shapely.distance(shapely.points(p[...,0],p[...,1]),b); return f
def blob(M,g,H,e,w,step=9.,c1='#eef0f0',c2='#e8ebec',glass=None,ang=0,p=.5,inset=3.,wall='#7f9dab',bay=8,add=None,cf=None,th=1.6,fine=False):
    """dome-like metal/membrane roof: height e at the edge rising to H at distance w from it"""
    g0,g=g,curved(g) if fine else g; f=D(g); zf=lambda q:e+(H-e)*np.clip(f(q)/w,0,1)**p+(0 if add is None else add(q)); cf=cf or (lambda i,j,q:('#a5c2cf',GLASS) if (glass and i%glass==0) else ((c1 if i%2 else c2),METAL))
    if fine: zf=eased(g,zf); shell_fine(M,g,g0,zf,ang,step,step,cf,th=th); walls_fine(M,g,zf,inset,c=wall,bay=bay); return zf
    shell(M,g,zf,ang,step,step,cf=cf,th=th); walls(M,g,zf,inset,c=wall,bay=bay); return zf
# ================================================================= Foshan
@model('fs_century_lotus','世纪莲体育场','Century Lotus Stadium',lon=113.1141,lat=22.9699,q=1,src='position and 310 m roof diameter from Sentinel-2 mosaic and GMP data; pleated membrane roof, height 50 m estimated',height=50,view=20)
def f(M,c):
    n=40; ri,ro=62.,150.; K=2*n; th=np.arange(K)*2*np.pi/K; ev=np.arange(K)%2==0; P=lambda r,z:np.c_[np.broadcast_to(r,K)*np.cos(th),np.broadcast_to(r,K)*np.sin(th),np.broadcast_to(z,K)]
    top=np.stack([P(ri,33.),P((ri+ro)/2*1.0,np.where(ev,42.,33.)),P(np.where(ev,ro,ro-6),np.where(ev,49.,36.))]); C=np.where(np.arange(K)%2==0,1.,.93)[:,None]*rgb('#fbfaf6'); M.skin(top[::-1],np.broadcast_to(C,(2,K,3)),0); M.skin(top-[0,0,1.2],'#dcdcd6',0)
    M.pipe(top[2][ev],1.3,'#f4f4f0',METAL,6,closed=True); M.pipe(P(ro-4,22.)[ev],1.4,'#e8e8e4',METAL,6,closed=True); M.pipe(P(ri,33.),.5,'#e8e8e4',METAL,4,closed=True)
    A1,A2=P(ro-1,48.),P(ro-4,22.); A3=P(ro-26,1.)
    for k in range(0,K,2): M.tube(A1[k],A2[(k+1)%K],.7,'#e8e8e4',METAL,4); M.tube(A1[k],A2[k-1],.7,'#e8e8e4',METAL,4); M.tube(A2[k],A3[k],1.,'#d5d5cf',0,4)
    sq=lambda a,b:superell(a,b,2.6,64); L=[(118,104,20),(96,82,9.5),(94,80,8.5),(76,60,1.6)]                      # oval bowl
    M.skin(np.stack([np.c_[sq(a,b),np.full(64,z)] for a,b,z in L]),np.array([rgb('#3f7fb8'),rgb('#d9dcd9'),rgb('#5b97c8')]),0,flip=True); M.skin(np.stack([np.c_[sq(122,108),np.full(64,z)] for z in (0,20)]),'#cfd3d1'); o=sq(122,108); M.cap(o,20,'#c4c9c7',holes=[sq(118,104)]); M.cap(o*1.32,1.,'#c9c6bc',holes=[sq(76,60)]); M.skin(np.stack([np.c_[o*1.32,np.full(64,z)] for z in (0,1.)]),'#b9b6ac')
    sport(M,rot(sq(75,59),90)*1.,1.2)
@model('fs_century_lotus_pool','世纪莲体育中心游泳跳水馆','Century Lotus Natatorium',lon=113.11665,lat=22.97255,q=2,src='plan 205x78 m read from Sentinel-2 mosaic; membrane roof, height estimated',view=20)
def f(M,c):
    n=14; L=205.; W=78.; xs=np.linspace(-W/2,W/2,7); ys=np.linspace(-L/2,L/2,2*n+1); Z=np.array([[24+5*(1-(x/(W/2))**2)+(2.6 if j%2 else -1.2) for x in xs] for j in range(2*n+1)]); Pz=np.array([[[x,y,Z[j,i]] for i,x in enumerate(xs)] for j,y in enumerate(ys)]); M.grid(Pz,'#f6f6f2',0,flip=False)
    M.facade(rect(W-8,L-8),0,22,fl=11,sp=.12,bay=8,fin=.15,cg='#86a7b5',cs='#dfe2e0',cf='#eceeec'); M.cap(rect(W-8,L-8),22,'#c9cdcb')
    for s in(-1,1):
        q=Pz[:,0 if s<0 else -1]; M.pipe(q,.7,'#e8e8e4',METAL,4)
        for j in range(0,2*n+1,2): M.tube(q[j],[s*(W/2+4),ys[j],0],.6,'#e8e8e4',METAL,4)
T('fs_poly_dongping_a','保利东平商务中心','Poly Dongping Business Center',['42ae9389'],248,'pale','screen',14,q=1,src='248 m, 55 F (OSM/CTBUH)',mech=(.33,.66),taper=(1.,1.,.96),view=20)
T('fs_poly_dongping_b','保利东平洲际酒店塔','InterContinental Foshan (Poly Dongping)',['a81fdc54'],250,'silver','slope',14,q=1,src='250 m (OSM/CTBUH)',mech=(.4,.7),taper=(1.,1.,.96),view=20)
@model('fs_grand_theatre','佛山大剧院','Foshan Grand Theatre',['c1c0ec4a'],q=2,src='OSM footprint; stacked translucent boxes ("urban building blocks"), box heights estimated',view=20)
def f(M,c):
    g=c.g[0]; x0,y0,x1,y1=g.bounds; M.extr(g,0,14,'#cfd6d6',0,'#c9cecb'); M.facade(ccw(np.array(g.exterior.coords)),0,13.9,fl=7,sp=.2,bay=5,fin=.3,cg='#8fa9b2',cs='#e8eae8',cf='#f1f2f0',maxt=5000)
    for a,b,u,v,z0,z1,cc in ((0,.42,.05,.9,13,36,'#eef1f0'),(.10,.36,.2,.75,36,47,'#dfe8ea'),(.42,.72,.42,1.,13,29,'#dbe5e7'),(.70,.99,.5,1.,13,38,'#eef1f0'),(.62,.98,0.,.24,13,24,'#e4eaea')):
        X0,X1=x0+(x1-x0)*a,x0+(x1-x0)*b; Y0,Y1=y0+(y1-y0)*u,y0+(y1-y0)*v; r=rect(X1-X0-3,Y1-Y0-3,(X0+X1)/2,(Y0+Y1)/2); M.facade(r,z0,z1,fl=(z1-z0)/max(2,round((z1-z0)/5)),sp=.5,bay=4,fin=.5,cg='#b9ced4',cs=cc,cf=cc); M.roof(r,z1,c='#e9ecea',plant=(.4,3),pc=cc,plc='#dfe3e2')
@model('fs_west_railway','佛山西站','Foshan West Railway Station',['6d70f97c'],q=2,src='OSM footprint, roof bands from Sentinel-2 mosaic; heights estimated',view=12)
def f(M,c):
    g=c.g[0].simplify(1.); ce,a,b,t=mrr(g); t=t-180 if t>90 else t; o=ce; R_=lambda x,y:rot(np.array([x,y],float),t)+o
    M.extr(g,0,9,'#b9bfbf',0,'#a9aeac')
    H=Polygon(rot(np.array([[-122,-150],[95,-150],[95,122],[-122,122]],float),t)+o); H=H if H.is_valid else H.buffer(0); zf=lambda p:(lambda q:30+3.2*np.abs(np.sin(q[...,1]/21*np.pi))+5*np.cos(np.clip(q[...,0]/125,-1,1)*1.3))(rot(p-o,-t))
    shell(M,H,zf,t,31,5.25,cf=lambda i,j,p:('#6d8894',GLASS) if j%4==0 else ('#eceeee' if j%4<3 else '#d9dede',METAL),o=o,th=2.2); walls(M,H,zf,6.,z0=9,c='#7f9dab',bay=9)
    for s,(x0,x1) in ((-1,(-238,-126)),(1,(99,238))):                # platform canopies
        for k in range(7): y=-95+k*27.; p=R_((x0+x1)/2,y); (M.box(p[0],p[1],x1-x0-6,14,15.2,16.4,'#d8dddd',t,METAL,None,METAL,True) if g.contains(Point(p)) else None)
@model('fs_lingnan_pearl','岭南明珠体育馆','Lingnan Mingzhu Gymnasium',['ec793ed2'],q=1,src='OSM footprint, roof form from Sentinel-2; 2006, three stepped spiral domes, main dome c. 38 m',view=20)
def f(M,c):
    g=c.g[0].simplify(.6); M.extr(g,0,8,'#aab7bc',GLASS,'#e6e8e6'); lobes=[]
    f_=D(g); x0,y0,x1,y1=g.bounds; X,Y=np.meshgrid(np.arange(x0,x1,3),np.arange(y0,y1,3)); P=np.c_[X.ravel(),Y.ravel()]; P=P[shapely.contains_xy(g,*P.T)]; d=f_(P)
    for _ in range(3): k=d.argmax(); lobes.append((P[k],d[k])); d=np.where(np.hypot(*(P-P[k]).T)<d[k]*1.35,0,d)
    for (q,r) in lobes:                                              # overlapping ring roofs stepping inwards like a spiral
        h=39*(r/lobes[0][1])**.8; n=48; m=7; 
        for k in range(m): s0=1-k/m; s1=1-(k+1)/m; z=9+(h-9)*np.sin((k+.4)/m*np.pi/2); off_=rot(np.array([2.2,0]),k*70); R0=ellipse(r*(s0+.02),r*(s0+.02),n,*(q+off_)); M.prism(R0,z-4.4,z,'#8ea9b4' if k else '#a9bfc8',GLASS,'#f4f5f3' if k%2 else '#e9ebea',METAL); M.skin(np.stack([np.c_[R0,np.full(n,z-1.3)],np.c_[R0*1.0+(R0-q-off_)*.012,np.full(n,z)]]),'#fafaf8',METAL)
        M.dome(r/m*1.2,3,h-1.5,'#f4f5f3',METAL,24,4,*(q+rot(np.array([2.2,0]),(m-1)*70)))
@model('fs_arena','佛山国际体育文化演艺中心','Foshan International Sports and Cultural Arena',['00038915'],q=2,src='OSM footprint; 2019 arena, woven shell facade, white roof; height estimated 38 m',view=20)
def f(M,c):
    r=resample(simp(c.r[0],.5),64); ce=np.array(Polygon(r).centroid.coords[0]); W=lambda s,z:np.c_[ce+(r-ce)*s,np.full(64,z)]; M.skin(np.stack([W(.93,0),W(.96,6),W(1.02,18),W(1.0,30),W(.95,36)]),np.where((np.arange(64)%2==0)[:,None],rgb('#e2d2b0'),rgb('#c9b48c'))[None].repeat(4,0),METAL); M.skin(np.stack([W(.95,36),W(.7,39.5),W(.3,41),W(.01,41.3)]),np.array([rgb('#f3eee6'),rgb('#ece6dc'),rgb('#f3eee6')]),METAL); M.extr(Polygon(W(1.12,0)[:,:2]),0,3,'#c9c6bc',0)
@model('fs_zumiao','佛山祖庙','Foshan Ancestral Temple (Zumiao)',['08658f44','2a11a909','5ec34bbe','ffbb2f1d','173f8ae3','792f64c1'],q=1,src='OSM footprints of front hall, main hall, Qingzhen pavilion, three-gate building (Sanmen), Wanfu stage and one hall north-west of them; mapped Lingying archway, Jinxiang pond and squares. Published: Sanmen ridge 31.7 m long, 1.78 m high, three arched doors, eight columns; stage platform 2.07 m, 12 m wide; archway of three tiers (web search extracts). Other heights, gable form and wall colours estimated',view=-10)
def f(M,c):
    import lingnan as L
    def fr(k,flip=0):
        ce,a,b,t=mrr(c.r[k]); t=t-180 if t>90 else t
        if abs(t)>45: a,b,t=b,a,t-90 if t>0 else t+90
        return ce,a,b,t+flip
    N=lambda k:Mesh(100+k); o=N(3); ce,a,b,t=fr(3)                                                              # Sanmen
    L.hall(o,a-1.0,5.2,5.4,2.3,'ying',bays=9-2,pl=.9,front='granite',br=False,ridge_h=1.78,dpt=1.9,doors=[(-9.2,2.2,3.5,True),(0,2.6,3.9,True),(9.2,2.2,3.5,True)],pad=.5)
    with o.lit(L.WARM,.12): o.box(0,-.99,4.2,.12,5.05,5.85,'#7f2a20'); o.box(0,-1.06,3.6,.06,5.2,5.7,'#c9a24a')                                # name board
    L.put(M,o,ce,t)
    o=N(0); ce,a,b,t=fr(0); L.hall(o,a-2.8,b-2.8,4.8,3.8,'xieshan',bays=3,pl=1.1,ridge_h=1.4,pad=.6); L.put(M,o,ce,t)      # front hall
    o=N(1); ce,a,b,t=fr(1); L.hall(o,a-3.2,b-3.2,5.8,5.0,'xieshan',bays=3,pl=1.4,ridge_h=1.6,pad=.7); L.put(M,o,ce,t)      # main hall
    o=N(2); ce,a,b,t=fr(2); w,d=a-1.4,b-1.8                                                                     # Qingzhen pavilion, two storeys
    L.hall(o,w,d,7.6,3.0,'ying',bays=5,pl=.9,front='brick',br=False,ridge_h=1.3,dpt=2.2,doors=[(0,2.4,3.0,False),(-5.2,1.6,2.6,False),(5.2,1.6,2.6,False)],pad=.4)
    o.box(0,-d/2+1.1,w-.2,2.2,4.55,4.8,'#7a4030',bottom=True)
    for x in np.arange(-w/2+.4,w/2,.5): o.box(x,-d/2+.22,.09,.09,4.8,5.7,'#7f3a2c')
    o.box(0,-d/2+.22,w-.4,.14,5.7,5.82,'#7f3a2c')
    with o.lit(L.WARM,.10): o.box(0,-d/2+1.95,w*.9,.1,5.0,7.4,'#6a3428'); [o.box(x,-d/2+1.88,1.3,.08,5.1,7.2,'#a8855a') for x in np.arange(-w*.4,w*.41,w*.16)]
    L.put(M,o,ce,t)
    o=N(4); ce,a,b,t=fr(4,180); w,d=12.,b-1.6; P=2.07                                                           # Wanfu stage, open to the north
    o.box(0,0,a,b,0,P,L.STONE,0,0,L.PAVE); zt=P+4.6; L.wall(o,w/2,d/2,-w/2,d/2,P,zt,base=.5)
    for s in(-1,1): L.wall(o,s*w/2,s*(d/2) if s<0 else 0,s*w/2,0 if s<0 else d/2,P,zt,base=.5) if s>0 else L.wall(o,-w/2,d/2,-w/2,0,P,zt,base=.5)
    with o.lit(L.WARM,.28): o.box(0,.6,w-.5,.16,P,zt-.4,'#8a3a26'); [o.box(x,.48,1.5,.08,P+.5,zt-1.1,'#c79a48') for x in(-4.4,-2.6,0,2.6,4.4)]; o.box(0,.5,2.6,.1,zt-1.0,zt-.5,'#c9a24a')
    for x in(-w/2,-w*.2,w*.2,w/2): L.column(o,x,-d/2+.3,P,zt-.5,'#8a3427',.2,.06)
    L.brackets(o,w,d,zt-.7,zt); L.roof(o,w+2.6,d+2.6,zt,3.4,'xieshan',rh=1.2,glow=.12); L.put(M,o,ce,t)
    o=N(5); ce,a,b,t=fr(5); g=5.6                                                                               # building north-west of the axis: outline mapped, form assumed (two rows, courtyard)
    for y,h in((-b/2+4.2,4.8),(b/2-4.8,5.4)): q=N(50+int(h)); L.hall(q,a-1.6,7.4,h,2.7,'ying',L.GREY,bays=7,pl=.5,front='brick',br=False,ridge_h=.7,dpt=1.8,doors=[(0,2.2,3.,False)],pad=.3,glow=.5); o.inst(q,0,y)
    for s in(-1,1): q=N(60+s); L.hall(q,b-17.5,4.2,3.6,1.5,'ying',L.GREY,bays=3,pl=.5,br=False,ridge_h=.4,dpt=1.2,pad=.1,glow=.3); o.inst(q,s*(a/2-2.9),-.3,0,-90*s)
    o.cap(rect(a-8,b-16),.12,L.PAVE); L.put(M,o,ce,t)
    o=N(6); p=np.array([3.,-52.65])                                                                             # Lingying archway: mapped position, 13 m, three tiers
    o.box(0,0,13,3.0,0,.9,L.STONE,0,0,L.PAVE)
    for x in(-5.4,-2.3,2.3,5.4):
        for y in(-1.05,0,1.05): o.box(x,y,.62,.62,.9,1.9,L.STONE); o.box(x,y,.42,.42,1.9,5.3 if abs(x)>3 else 7.6,'#8a3427')
    for x0,w,z in((-3.85,3.6,4.3),(3.85,3.6,4.3),(0,5.2,5.6)):
        with o.lit(L.WARM,.12): o.box(x0,0,w,.5,z,z+.9,'#8a3427'); o.box(x0,0,w*.72,.56,z+.18,z+.74,'#c9a24a' if x0==0 else '#4f6f5e')
    for s in(-1,1): q=N(70+s); L.brackets(q,3.6,2.4,5.2,5.8,.8); L.roof(q,4.8,4.0,5.8,1.5,'xieshan',rh=.7,ends=False,glow=.14); o.inst(q,s*4.1,0)
    q=N(72); L.brackets(q,5.6,2.4,6.5,7.2,.8); L.roof(q,7.4,4.6,7.2,1.6,'xieshan',rh=0,glow=.14); q.box(0,0,4.4,1.8,8.2,9.6,'#8a3427'); L.brackets(q,4.4,1.9,9.0,9.7,.8); L.roof(q,6.2,4.0,9.7,1.7,'xieshan',rh=.9,glow=.14); o.inst(q); L.put(M,o,p,4)
    a4=3.9
    L.paving(M,[[-8.7,-21.0],[-7.6,-36.0],[11.1,-34.7],[10.0,-19.9]],.14,a=a4); L.paving(M,[[-7.9,-54.6],[-5.7,-79.4],[17.4,-77.9],[14.4,-53.6]],.14,a=a4)
    r=np.array([[-7.5,-36.7],[-6.5,-51.4],[12.1,-50.1],[11.1,-35.4]])                                            # stone balustrade of Jinxiang pond
    for i in range(4):
        p,q=r[i],r[(i+1)%4]; n=max(2,round(np.hypot(*(q-p))/1.6)); X=p+(q-p)*np.linspace(0,1,n+1)[:,None]; an=np.degrees(np.arctan2(*(q-p)[::-1])); m=(p+q)/2; l=np.hypot(*(q-p)); M.box(*m,l,.14,.1,.75,'#bdb8ab',an); M.box(*m,l,.22,.75,.9,L.STONE,an)
        for x in X[:-1]: M.box(*x,.26,.26,0,1.25,L.STONE,an)
    for p,q in(([-8.5,-53.4],[-8.9,-47.3]),([14.7,-46.6],[14.8,-51.8]),([-10.7,-29.6],[-11.7,-21.1]),([13.4,-19.2],[13.8,-27.8])):        # mapped side gates in the enclosure wall; form assumed
        p,q=np.array(p),np.array(q); m=(p+q)/2; l=np.hypot(*(q-p)); an=np.degrees(np.arctan2(*(q-p)[::-1])); o=N(80); L.wall(o,-l/2,0,l/2,0,0,4.6,.5); [L.door(o,0,s*.27 if s<0 else -.27,2.0,3.0,0,True) for s in(-1,)]; k=Mesh(81); L.door(k,0,-.27,2.0,3.0,0,True); o.inst(k,a=180); L.roof(o,l+.5,1.7,4.6,.8,'ying',rh=.35,ends=False,k=2); M.inst(o,*m,0,an)
@model('fs_nanfeng_kiln','南风古灶','Nanfeng Ancient Kiln',lon=113.0724,lat=23.0108,q=3,src='dragon kiln 34.4 m long rising up the slope; place point only (Overture places), axis and shed estimated',view=60)
def f(M,c):
    n=18; T_=np.linspace(0,1,n); P=np.c_[np.zeros(n),-17+34*T_,1+9*T_]; r=1.9
    M.box(0,0,9,38,0,.4,'#b39a78'); a=np.linspace(0,np.pi,9); S=np.array([[[x+r*np.cos(q),y,z+1.6*np.sin(q)] for q in a] for x,y,z in P]); M.grid(S,'#a5603c',0,flip=False)
    M.prism(rect(4.4,34.4),0,1.0,'#8a5a3a')
    for k in range(4): y=-14+k*9.; z=1+9*(y+17)/34+5.4; M.hip(10,10,z,2.4,'#6d6a62',cx=0,cy=y,a=90,style='yingshan',sag=.03); [M.box(sx,sy+y,.35,.35,0,z,'#6b4a34') for sx in(-4.2,4.2) for sy in(-4,4)]
    M.revolve([(1.1,9),(.9,16),(.95,16.4)],'#9a5a3a',0,8,0,17.6)
def guanyin(M,H,cx=0,cy=0,z=0,face=-90,c='#e8e3d6',seated=True):
    """Guanyin statue: seated on lotus (Xiqiao) or standing; H total incl. lotus"""
    o=Mesh(); 
    if seated:
        o.revolve([(14,0),(15.5,3),(17.5,8),(16,10.5)],c,0,32); [o.ball(16.4*np.cos(q),16.4*np.sin(q),5.5,3.1,rgb(c)*(.95 if k%2 else 1.02),0,6,5,1.4) for k,q in enumerate(np.arange(20)*np.pi/10)]
        for s in(-1,1): o.pipe([[s*3,-1,13],[s*11.5,-5,14.5],[s*8,-10,13],[s*-1,-11.5,12.6]],[4.6,4.2,3.4,2.4],c,0,10)      # folded legs
        o.revolve([(10.5,10.5),(10,16),(8.2,24),(8.6,32),(9.4,38),(7,42.5),(2.9,44.6)],c,0,20,0,1.5,sx=1.05,sy=.72); [o.pipe([[s*8.6,1.5,39.5],[s*11.2,0,30],[s*7.5,-6,23],[s*1.5,-9,21.5]],[3.1,2.9,2.3,1.6],c,0,8) for s in(-1,1)]
        hz,k=44,1.; 
    else:
        o.revolve([(9,0),(10.5,2),(11,5),(9.4,6.4)],c,0,28); o.revolve([(6.6,6),(6.2,16),(5.5,28),(5.9,38),(6.2,43),(4,46),(2,47.5)],c,0,18,sy=.72); [o.pipe([[s*5.6,0,43],[s*6.8,-1,35],[s*2.5,-4.4,33+s]],[2.,1.8,1.2],c,0,8) for s in(-1,1)]; hz,k=47,.72
    o.ball(0,.2,hz+5.4*k,4.9*k,c,0,16,10,1.22); o.revolve([(5.6*k,hz+3*k),(5.9*k,hz+8*k),(4.6*k,hz+11.5*k),(3.*k,hz+15*k),(.8*k,hz+17.6*k)],c,0,14,0,1.4*k); o.revolve([(8.2*k,hz-14*k),(7.*k,hz-4*k),(6.3*k,hz+5*k),(5.4*k,hz+10*k),(2.8*k,hz+14*k)],c,0,18,0,2.4*k,sx=1.,sy=.62)
    top=hz+17.6*k; q=H/top; M.inst(o,cx,cy,z,face+90,q)
@model('fs_xiqiao_guanyin','南海观音（西樵山）','Nanhai Guanyin, Xiqiao Mountain',['40a5e5e8'],q=1,src='OSM footprint; seated bronze statue 61.9 m; terrace depth from Sentinel-2; stepped base estimated',view=0)
def f(M,c):
    ce=mrr(c.r[0])[0]; 
    for k,(r,h) in enumerate(((44,3),(36,6))): M.prism(ellipse(r,r*1.05,48,*ce),h-3 if k else 0,h,'#d9d6cc',0,'#e3e0d6')
    M.box(ce[0],ce[1]+62,96,34,0,3,'#dedbd1'); M.box(ce[0],ce[1]+48,30,34,0,4.5,'#d2cec3'); guanyin(M,61.9,ce[0],ce[1],6,90,'#c9b27e')
@model('gz_lotus_hill_guanyin','莲花山望海观音','Lotus Hill Guanyin',['8c6ab'],q=2,src='OSM footprint; gilded bronze statue 40.88 m incl. base; pose simplified',view=0)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); r=min(a,18)/2+3; M.prism(ellipse(r+4,r+4,32,*ce),0,2,'#d9d6cc'); guanyin(M,39,ce[0],ce[1],2,-90,'#d8ae4a',False)
T('fs_shunde_poly_1','顺德保利国际金融中心1号楼','Shunde Poly International Finance Center T1',['e63e079f'],218,'pale','screen',10,q=1,src='218 m, 50 F (OSM tag)',mech=(.35,.68),view=20)
T('fs_shunde_poly_3','顺德保利国际金融中心3号楼','Shunde Poly International Finance Center T3',['9caffe63'],160,'pale','flat',6,q=1,src='160 m, 38 F (OSM tag)',view=20)
T('fs_shunde_hengji','恒基国际金融大厦','Hengji International Finance Tower',['4ad26d01'],160,'silver','step',10,q=1,src='160 m, 38 F (OSM tag)',view=20)
@model('fs_shunde_theatre','顺德演艺中心','Shunde Performing Arts Centre',['75083dd3'],q=2,src='OSM footprint; 2005, large tilted glazed roof; height estimated 42 m',view=20)
def f(M,c):
    g=c.g[0].simplify(.8); ce,a,b,t=mrr(g); zf=lambda p:(lambda q:20+18*np.exp(-((q[...,0]+a*.12)/(a*.28))**2)+4*np.cos(q[...,1]/b*np.pi))(rot(p-ce,-t)); shell(M,g,zf,t,12,12,cf=lambda i,j,p:('#9fbecb',GLASS) if i%4==0 else ('#dfe4e6' if i%2 else '#e8ebec',METAL),o=ce,th=2.); walls(M,g,zf,5.,bay=8)
@model('fs_tv_tower','佛山电视塔','Foshan TV Tower',['8f38b800'],q=1,src='OSM footprint and 238 m tag; form simplified',view=20)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); r=5.2; M.tower(simp(c.r[0],.3),0,12,fl=4,sp=.4,bay=5,fin=.3,cg='#6a8794',cs='#dcdcd6',rk=dict(plant=None)); M.revolve([(8.5,10),(6.2,40),(5.,90),(4.4,140)],'#e2e1da',0,16,*ce); M.revolve([(4.6,128),(12.5,136),(13.5,140)],'#e8e8e4',0,24,*ce); M.revolve([(13.5,140),(13.8,147)],'#4f7f96',GLASS,24,*ce); M.revolve([(14.2,147),(14.2,149),(9,152),(9,157),(3.4,160)],'#eceeec',0,24,*ce); lattice(M,4.6,238,[158,190,216],[4.6,2.6,1.3],cx=ce[0],cy=ce[1],a=t,mast=.35)
# ================================================================= Zhuhai
@model('zh_opera_house','珠海大剧院（日月贝）','Zhuhai Opera House (Sun and Moon Shells)',lon=113.58405,lat=22.2872,q=1,src='position/orientation from Sentinel-2 mosaic; 90 m and 56 m shells (sznews.com), disc curvature estimated',height=90,view=75)
def f(M,c):
    o0=c.ll([113.5836],[22.2871])[0]
    def leaf(cen,az,R,H,off_,bow,sg):
        """vertical scallop disc: radius R, top at H; stands on the plane az, offset off_ to the sg side, bowed outwards"""
        u=np.array([np.cos(np.radians(az)),np.sin(np.radians(az))]); n=np.array([-u[1],u[0]])*sg; zc=H-R; nr,nt=9,45; fan=np.linspace(np.radians(-28),np.radians(208),nt); base=np.array([0,-R*.62]); G=[]
        for i in range(nr+1):
            row=[]
            for a in fan:
                e=np.array([R*np.cos(a),R*np.sin(a)]); q=base+(e-base)*(i/nr); rr=np.hypot(*q)/R; b=bow*(1-min(rr,1)**2); y=max(zc+q[1],0.); d=off_+b; p=cen+u*q[0]+n*(d*(.72+.28*np.clip(y/H,0,1))); row.append([*p,y])
            G.append(row)
        G=np.array(G); k=np.arange(nt-1); C=np.where((k%4==0)[:,None],rgb('#c9d3d8'),np.where((k%2==0)[:,None],rgb('#f7f8f7'),rgb('#eaeeef'))); C=np.broadcast_to(C,(nr,nt-1,3)); fl=(G[-1,5]-G[0,5]); 
        nn=np.cross(G[4,20]-G[3,20],G[3,21]-G[3,20]); f_=(nn[:2]@n)<0; M.grid(G[1:],C[1:],METAL,flip=not f_); M.grid(G[1:]-np.r_[n*1.6,0],'#b9c8cf',GLASS,flip=f_)
        for j in range(0,nt,4): M.pipe(G[1:,j]+np.r_[n*.35,0],.42,'#ffffff',METAL,4)
        M.pipe(G[-1],1.,'#ffffff',METAL,6); return G
    def shellpair(cen,az,R,H,off_,bow):
        A_=leaf(cen,az,R,H,off_,bow,1); B_=leaf(cen,az,R,H,off_,bow,-1); e1,e2=A_[-1],B_[-1]; k=len(e1); M.grid(np.stack([e1,e2])*np.array([1,1,.94]),'#8fb4c4',GLASS,double=True)      # glazed gap
    b=o0+[65,28]; s=o0+[-16,-25]; shellpair(b,86,60,90,9,13); shellpair(s,141,37,56,6,8)
    M.extr(Polygon(np.vstack([ellipse(92,78,40,*(b+[-6,-8]),86)])).union(Polygon(ellipse(64,48,32,*s,141))),0,4.5,'#cfcabd',0,'#ddd9cd')
@model('zh_fisher_girl','珠海渔女','Fisher Girl Statue',lon=113.58323,lat=22.26536,q=2,src='place point, position checked on Sentinel-2; 8.7 m granite statue, pose simplified',height=11,view=60)
def f(M,c):
    r=M.rng; [M.ball(r.uniform(-4,4),r.uniform(-4,4),0,r.uniform(1.5,3),'#8d8578',0,7,5,.7) for _ in range(12)]; S='#d8c8b4'
    M.revolve([(1.1,1.6),(1.0,3),(.82,4.6),(.62,6.1),(.78,7.1),(.85,8.),(.35,8.6)],S,0,12,sy=.75); M.ball(0,0,9.3,.62,S,0,10,8,1.15); [M.pipe([[s*.8,0,8.1],[s*1.15,0,9.4],[s*.35,0,10.6]],.24,S,0,6) for s in(-1,1)]; M.ball(0,0,10.9,.32,'#f2ede2',METAL,8,6); M.pipe([[.6,.4,8],[.9,.9,5],[.5,1.1,2]],[.3,.5,.3],S,0,6)
@model('zh_zhuhai_center','珠海中心大厦','Zhuhai Center Tower',['d8e793ee'],q=1,src='OSM footprint; 328.8 m, 65 F, RMJM (CTBUH); entasis profile and facade folds estimated',view=30)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); g=c.g[0]; H=328.8; r=resample(superell(27,27,6,96),96); r=rot(r,t)+ce; k=lambda z:np.interp(z/H,[0,.08,.35,.7,.88,1.],[.92,.97,1.,.94,.80,.66]); 
    def w(p,z): q=p-ce; s=k(z); m=1-.10*ease((z/H-.55)/.45); rr=np.hypot(*q.T)[:,None]; lim=33*m; q=q*np.minimum(1,lim/rr); return ce+q*s*(1+.018*np.cos(np.arctan2(q[:,1],q[:,0])*16)[:,None])
    M.facade(r,0,300,fl=4.6,sp=.14,bay=3.4,fin=.42,cg='#6f97a9',cs='#cfd8db',cf='#eef1f1',mech=[(104,110),(214,220)],warp=w,base=12,maxt=22000)
    T_=np.linspace(300,H,7); th=np.arange(16)*np.pi/8+np.radians(t)
    for q in w(r,300.)[::6]:                                                       # crown petals leaning inwards
        d=(q-ce)/np.hypot(*(q-ce)); e=np.array([-d[1],d[0]]); M.grid(np.array([[[*(ce+(q-ce)*s-e*wd),z],[*(ce+(q-ce)*s+e*wd),z]] for s,wd,z in ((1.,1.8,298),(.97,1.7,312),(.86,1.3,322),(.72,.7,H))]),'#eef1f1',METAL,double=True)
    M.cap(w(r,300.),300,'#b5bdbf'); M.prism(ce+(w(r,300.)-ce)*.72,300,316,'#7fa3b3',GLASS,'#c9d0d1')
@model('zh_hengqin_ifc','横琴国际金融中心','Hengqin International Financial Center',['6316f974','cef05cab'],q=1,src='OSM podium outline; 339 m, 69 F, Aedas (CTBUH); tower position from Sentinel-2, twist and flares estimated',view=30)
def f(M,c):
    ce=c.ll([113.52947],[22.16620])[0]; H=339.; n=72; g=c.g[1].simplify(.6)
    zf=lambda p:22+np.clip(1-np.hypot(*(p-ce).T if p.ndim==2 else (p-ce))/52,0,1)**1.4*46; q=lambda pp:22+np.clip(1-np.hypot(pp[...,0]-ce[0],pp[...,1]-ce[1])/52,0,1)**1.4*46
    shell(M,g,q,8,6,6,cf=lambda i,j,p:('#5f93a4',GLASS) if (i+j)%3 else ('#b9cdd3',METAL),o=ce,th=1.4); walls(M,g,q,1.5,bay=6)
    base=resample(superell(25.5,25.5,3.6,144),n)
    def w(p,z): s=np.interp(z/H,[0,.12,.3,.6,.85,1.],[1.22,1.05,1.,.98,.90,.80]); m=ease(z/H); q_=p*(1-m)+p/np.hypot(*p.T)[:,None]*25.*m*.9+p*m*.1; lob=1+.05*np.cos(4*np.arctan2(p[:,1],p[:,0]))[:,None]*(1-m); return rot(q_*lob*s,8+42*ease(z/H))+ce
    M.facade(base,14,312,fl=4.5,sp=.2,bay=0,cg='#5c93a3',cs='#bcd0d5',warp=w,mech=[(110,115),(218,223)],smooth=True,maxt=24000)
    R=w(base,312.); a_=np.arctan2(R[:,1]-ce[1],R[:,0]-ce[0]); zt=325+13.5*np.cos(a_-np.radians(150)); top=ce+(R-ce)*.93; M.skin(np.stack([np.c_[R,np.full(n,312.)],np.c_[top,zt]]),'#7fb0be',GLASS); M.skin(np.stack([np.c_[top*.985+ce*.015,np.full(n,309.)],np.c_[top*.985+ce*.015,zt]]),'#a9c6ce',GLASS,flip=True); M.cap(ce+(top-ce)*.98,309,'#9fabae'); M.pipe(np.c_[top,zt],.6,'#eef3f3',METAL,4,closed=True)
    for k in range(4):                                                             # four rising glass ribs
        i=int(k*n/4+n/8)%n; Z=np.linspace(16,320,40); M.pipe(np.array([[*w(base,z)[i],z] for z in Z]),np.interp(Z,[16,60,320],[2.2,1.,.7]),'#dfe9eb',METAL,5)
T('zh_hengqin_hq_t2','横琴总部大厦T2栋','Hengqin Headquarters Tower T2',['9052299e'],278,'silver','slope',14,q=1,src='278 m (OSM tag)',mech=(.3,.62),ch=6,taper=(1.,1.,.95),view=20)
T('zh_hengqin_hq_t3','横琴总部大厦T3栋','Hengqin Headquarters Tower T3',['597bb47d'],289,'silver','slopeW',15,q=1,src='289 m (OSM tag)',mech=(.3,.62),ch=6,taper=(1.,1.,.95),view=20)
@model('zh_convention','珠海国际会展中心','Zhuhai International Convention and Exhibition Center',['6808c6dd'],q=2,src='OSM footprint, striped dark metal roof from Sentinel-2; height estimated 32 m',view=20)
def f(M,c):
    g=c.g[0].simplify(.8); ce,a,b,t=mrr(g); zf=lambda p:(lambda q:24+6*np.cos(q[...,1]/b*np.pi)+2*np.sin(q[...,0]/40))(rot(p-ce,-t)); shell(M,g,zf,t,11,16,cf=lambda i,j,p:(('#c98f7f',METAL) if i%3==0 and abs(rot(p-ce,-t)[1])<62 and abs(rot(p-ce,-t)[0])<110 else ('#8f959a' if i%2 else '#7f868c',METAL)),o=ce,th=2.2); walls(M,g,zf,5.,bay=9)
@model('zh_sheraton','珠海华发喜来登酒店','Sheraton Zhuhai',['98bb18e9'],q=2,src='OSM footprint; tower wing 25 F estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(.8); r=ccw(np.array(g.exterior.coords)); M.tower(r,0,18,fl=6,sp=.3,bay=8,fin=.25,cg='#7f9dab',cs='#e6e8e4',rk=dict(plant=None)); h=g.buffer(-9); h=max(getattr(h,'geoms',[h]),key=lambda q:q.area).buffer(2); cx=h.centroid.x; r2=ccw(np.array(h.simplify(1.).exterior.coords)); ce,a,b,t=mrr(r); q=fillet(rect(120,22,*Polygon(r).representative_point().coords[0],t),6,4); M.facade(q,17,96,fl=3.9,sp=.36,bay=5,fin=.25,cg='#6d91a2',cs='#eceeea',cf='#f4f5f2'); crown(M,simp(q,.05),96,104,'slope',{**ST['white']})
@model('zh_hzmb_port','港珠澳大桥珠海公路口岸','HZMB Zhuhai Port',['9766c1db','40ad33de','46a35939','18140879'],q=1,src='OSM footprints, white "ruyi" ring roof from Sentinel-2; heights estimated',view=20)
def f(M,c):
    g=c.g[0]; b=g.boundary; f_=lambda q:shapely.distance(shapely.points(q[...,0],q[...,1]),b); x0,y0,x1,y1=g.bounds; zf=lambda q:22+10*np.sqrt(np.clip(f_(q)/45,0,1))+3*np.cos((q[...,1]-(y0+y1)/2)/160)
    shell(M,g,zf,0,14,14,cf=lambda i,j,p:('#9db7c2',GLASS) if (p[0]>x0+(x1-x0)*.62 and j%3==0 and x0+(x1-x0)*.70<p[0]<x0+(x1-x0)*.93) else ('#f3f1f3' if i%2 else '#eae8ec',METAL),th=2.2); walls(M,g,zf,6.,bay=10)
    in_=Polygon(g.interiors[0]).buffer(-6); M.extr(in_,0,13,'#9fb0b4',GLASS,'#a9b3b2'); X0,Y0,X1,Y1=in_.bounds
    for k in range(5): y=Y0+(Y1-Y0)*(k+.5)/5; q=sbox(X0,y-6,X1,y+6).intersection(in_.buffer(-4)); M.extr(q,13,16,'#dfe3e2',0,'#b9d0d8',GLASS)
    ce=c.g[1].difference(g.buffer(2)); M.extr(ce,0,14,'#c9cecd',0,'#b9beba')
    for r,h in ((c.g[2],24),(c.g[3],20)): zz=lambda q,h=h:h+0*q[...,0]; r=r.simplify(.6).difference(g.buffer(-1)); shell(M,r,zz,0,13,13,cf=lambda i,j,p:('#a9c1ca',GLASS) if j%4==2 else ('#eeecee',METAL),th=1.6); walls(M,r,zz,3.,bay=9)
@model('zh_airport_t2','珠海金湾机场T2航站楼','Zhuhai Jinwan Airport Terminal 2',['5d7975fd'],q=1,src='OSM footprint, ribbed silver roof from Sentinel-2; 2024, height estimated 38 m',view=330)
def f(M,c):
    g=c.g[0].simplify(1.); core=g.buffer(-34).buffer(34).intersection(g); cp=max(getattr(core,'geoms',[core]),key=lambda q:q.area); ce,a,b,t=mrr(cp); f_=D(cp); zf=lambda p:16+18*np.clip(f_(p)/70,0,1)**.6+1.4*np.abs(np.sin(rot(p-ce,-45)[...,0]/16*np.pi)); shell(M,cp,zf,45,8,24,cf=lambda i,j,p:('#9fb9c4',GLASS) if i%6==5 else ('#dbe1e4' if i%2 else '#cbd3d8',METAL),o=ce,th=1.8); walls(M,cp,zf,5.,bay=11); pier(M,g.difference(cp.buffer(1)),17)
@model('zh_spaceship','长隆宇宙飞船','Chimelong Spaceship',['c044474f','9244d057','f5af87d0'],q=1,src='OSM footprint, silver hull with dark domes from Sentinel-2; 2023, height estimated 58 m',view=340)
def f(M,c):
    g=c.g[0].union(c.g[1]).buffer(1).buffer(-1); g=max(getattr(g,'geoms',[g]),key=lambda q:q.area).simplify(1.5); f_=D(g); ce,a,b,t=mrr(g); w=f_(np.array([ce]))[0]; dm=[c.ll([113.5345],[22.0968])[0]+q for q in ((-20,-62),(-247,-192),(-405,-269))]
    zf=lambda p:8+46*np.sqrt(np.clip(1-(1-np.clip(f_(p)/82,0,1))**2,0,1)); shell(M,g,zf,t,12,12,cf=lambda i,j,p:('#e9edf0' if j%3 else '#bcc5cc',METAL),o=ce,th=2.); walls(M,g,zf,3.,bay=12,c='#5d7480')
    for q in dm:
        if g.contains(Point(q)): z=float(zf(np.array(q))); M.dome(38,13,z-5,'#4d6674',GLASS,40,8,*q); M.revolve([(41,z-9),(40.5,z-3.5),(37.5,z-3.5)],'#dfe4e7',METAL,40,*q)
    r=c.g[2]; M.extr(r,0,34,'#a9b8c0',METAL,'#c9d2d7')
def tent(M,g,H,e,c1,c2,n=24,spire=True):
    ce=np.array(g.centroid.coords[0]); r=resample(np.array(g.exterior.coords),n*2); C=np.where((np.arange(2*n)%4<2)[:,None],rgb(c1),rgb(c2)); R=lambda s,z:np.c_[ce+(r-ce)*s,np.full(2*n,z)]; M.skin(np.stack([R(.96,0),R(.96,e)]),'#d8d0c0'); M.skin(np.stack([R(1.02,e),R(.72,e+(H-e)*.28),R(.42,e+(H-e)*.55),R(.16,e+(H-e)*.84),R(.02,H)]),np.broadcast_to(C,(4,2*n,3))); M.cap(R(1.02,e)[:,:2],e,'#8a7a6a',down=True)
    if spire: M.revolve([(2.2,H-2),(2.6,H+3),(.1,H+11)],c2,METAL,10,*ce)
@model('zh_chimelong_circus','长隆横琴国际马戏城','Chimelong Hengqin International Circus',['a9e14777'],q=2,src='OSM footprint; tent form, height estimated',view=20)
def f(M,c): tent(M,c.g[0],44,13,'#e9e6dc','#c9b27a')
@model('zh_chimelong_theatre','长隆剧院','Chimelong Theatre (Hengqin)',['dbf62ca3'],q=2,src='OSM footprint (12-lobed), golden roof from Sentinel-2; height estimated',view=20)
def f(M,c): tent(M,c.g[0],52,16,'#f0dfa0','#d8b352')
@model('zh_chimelong_bay_hotel','长隆横琴湾酒店','Chimelong Hengqin Bay Hotel',['c26cd471'],q=1,src='OSM footprint; 1,888 rooms, c. 12 F, blue domes and coral-pink walls; heights estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(1.); r=ccw(np.array(g.exterior.coords)); H=46; M.facade(r,0,H,fl=3.9,sp=.32,bay=5,fin=.42,cg='#6e8d9b',cs='#e6cfc4',cf='#efdcd2',maxt=14000); f_=D(g); m=min(16.,g.buffer(0).area/g.length*2); zf=lambda p:H+np.clip(f_(p)*.55,0,9); shell(M,g.buffer(1.2,join_style=2),zf,mrr(r)[3],8,8,cf=lambda i,j,p:('#5389ab' if i%2 else '#588eb0',0),th=1.)
    x,y=r.T; k=[int(np.argmax(x*np.cos(q)+y*np.sin(q))) for q in np.arange(6)*np.pi/3]; 
    for i in sorted(set(k)): p=r[i]; M.revolve([(6,0),(6,H+6),(7,H+7),(6.6,H+12),(4,H+17),(1.2,H+21),(.1,H+28)],np.array([rgb('#efdcd2'),rgb('#dcc3b6')]+[rgb('#3f7fa6')]*4),0,14,*p)
@model('zh_penguin_hotel','长隆企鹅酒店','Chimelong Penguin Hotel',['46c5c8ba'],q=2,src='OSM footprint; iceberg-like white/blue wings, heights estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(1.); r=ccw(np.array(g.exterior.coords)); f_=D(g); M.facade(r,0,38,fl=3.8,sp=.42,bay=5,fin=.3,cg='#6fa3bd',cs='#eef3f5',cf='#f7fafb',maxt=9000); zf=lambda p:38+np.clip(f_(p)*.7,0,10)+3*np.sin(p[...,0]/11)*np.cos(p[...,1]/13); shell(M,g,zf,20,7,7,cf=lambda i,j,p:('#f4f8fa' if (i*3+j)%4 else '#a9cfe0',0),th=1.2)
@model('zh_hengqin_port','横琴口岸','Hengqin Port',['f52ea92b','9dc71f37'],q=2,src='OSM footprints; layered white canopy, height estimated',view=20)
def f(M,c):
    g=c.g[0].union(c.g[1].buffer(.5)); g=max(getattr(g,'geoms',[g]),key=lambda q:q.area).simplify(.8)
    for k,(s,z) in enumerate(((0,10),(-7,19),(-16,28))): q=g.buffer(s); [M.extr(p,z-9 if k else 0,z-2,'#7f9dab',GLASS) or M.extr(p.buffer(5),z-2,z,'#eff1f0',0,'#e4e7e6',0,True) for p in getattr(q,'geoms',[q]) if p.area>200]
    cc=g.buffer(-24); [blob(M,p,38,28,30,8) for p in getattr(cc,'geoms',[cc]) if p.area>400]
@model('zh_stadium','珠海体育中心体育场','Zhuhai Sports Centre Stadium',['5ec0f4ee'],q=1,src='OSM footprint, white membrane crescents from Sentinel-2; height estimated',view=0)
def f(M,c): g=c.g[0]; bowl(M,c,H=32,g=Polygon(g.exterior.simplify(1.),[max(g.interiors,key=lambda q:Polygon(q).area).simplify(3.)]),roof='#f4efe2',seat=('#d9a23c','#c8443a','#3f7fb8'),wave=5,rcov=.5)
def island(slug,zh,en,i,lon,lat,ax):
    @model(slug,zh,en,[i],lon=lon,lat=lat,q=2,src='OSM building footprint, position checked on Sentinel-2; tiered building with white fins, heights estimated; the island ground itself is left to the terrain layer',view=20)
    def f(M,c):
        g=c.g[0].simplify(.5); ce,a,b,t=mrr(g); t=t-180 if abs(t-180)<90 else t
        for k,(s,z0,z1) in enumerate(((0,0,6),(-3,6,12),(-8,12,18),(-15,18,24))):
            q=g.buffer(s); q=max(getattr(q,'geoms',[q]),key=lambda p:p.area); r=ccw(np.array(q.simplify(.4).exterior.coords)); M.facade(r,z0,z1-1,fl=z1-z0-1,sp=.05,bay=4,fin=.22,cg='#6f97a9',cs='#f0f1ef',cf='#fafaf8'); M.extr(q.buffer(2.6),z1-1,z1,'#f6f6f3',0,'#e7e8e4',0,True)
        q=g.buffer(-19); M.extr(q,24,27,'#8fb0bd',GLASS,'#dfe4e4')
        p=ce+rot(np.array([ax*(a/2+95),0]),t)                              # tunnel portal light screens
        for k in range(9): u=ce+rot(np.array([ax*(a/2+14+k*7),0]),t); M.box(u[0],u[1],1.2,34,6.2,7.4,'#e9ebe8',t,0,None,0,True)
        for s in(-1,1): u=ce+rot(np.array([ax*(a/2+44),s*17.5]),t); M.box(u[0],u[1],66,1.4,0,7.4,'#d9dad4',t)
island('zh_hzmb_west_island','港珠澳大桥西人工岛','HZMB West Artificial Island','1c97b96f',113.7853,22.2832,-1)
island('zh_hzmb_east_island','港珠澳大桥东人工岛','HZMB East Artificial Island','ae9bcddb',113.8422,22.2825,1)
# ================================================================= Zhongshan
@model('zs_sys_memorial_hall','孙中山纪念堂（中山）','Sun Yat-sen Memorial Hall, Zhongshan',['7e35156a'],q=2,src='OSM footprint; 1983, twin round halls with tiled conical roofs simplified; height estimated',view=0)
def f(M,c):
    g=c.g[0].simplify(.5); g=Polygon(g.exterior); M.extr(g,0,2.2,'#cfcabd',0,'#d9d5c9'); h=g.buffer(-3); M.facade(ccw(np.array(h.exterior.coords)),2.2,13,fl=10.8,sp=.12,bay=4,fin=.35,cg='#6a7f86',cs='#e9e2d0',cf='#efe9da'); f_=D(g); zf=lambda p:13+np.clip(f_(p)*.55,0,7); shell(M,g.buffer(-1),zf,0,5,5,cf=lambda i,j,p:('#cb8538' if i%2 else '#c57f34',0),th=1.2,edge='#b0682a'); p=np.array(g.centroid.coords[0]); M.prism(ellipse(15,15,24,*p),18,25,'#e9e2d0'); M.revolve([(18,24.5),(12,28.5),(6,33),(.8,37)],'#d08a3c',0,24,*p); M.cap(ellipse(18,18,24,*p),24.5,'#8a5a30',down=True); M.revolve([(1,36.5),(1.2,38),(.1,41)],'#d8b24a',METAL,8,*p)
@model('zs_expo','中山博览中心','Zhongshan Expo Center',['7f693aa6'],q=1,src='OSM footprint, white modular membrane-like roof grid from Sentinel-2; height estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(1.); ce,a,b,t=mrr(g); t=t-180 if t>90 else t; zf=lambda p:(lambda q:18+4.5*np.abs(np.sin(q[...,0]/28*np.pi)*np.sin(q[...,1]/28*np.pi)))(rot(p-ce,-t)); 
    def cf(i,j,p):
        q=rot(p-ce,-t); return ('#59656b',GLASS) if abs(q[0]+22)<11 else (('#fafaf8' if i%2 else '#f1f2f1'),0)
    shell(M,g,zf,t,14,14,cf=cf,o=ce,th=1.8); walls(M,g,zf,4.,bay=10)
@model('zs_library','中山纪念图书馆','Zhongshan Memorial Library',['690a9be5'],q=2,src='OSM footprint; 2019, folded terracotta/glass volumes simplified, height estimated 45 m',view=20)
def f(M,c):
    r=simp(c.r[0],.8); g=Polygon(r); M.facade(r,0,16,fl=8,sp=.2,bay=7,fin=.2,cg='#7f9dab',cs='#e2ded4',cf='#ece8de'); M.poly(g,16,'#b9bdb8'); q=g.buffer(-7); q=max(getattr(q,'geoms',[q]),key=lambda p:p.area); s=ccw(np.array(q.simplify(1.).exterior.coords)); M.facade(s,16,40,fl=6,sp=.3,bay=3.2,fin=.45,cg='#6d838b',cs='#c9a98a',cf='#d8bb9c'); M.roof(s,40,plant=(.55,5),pc='#d8bb9c')
T('zs_agri_bank','中山农商银行大厦','Zhongshan Rural Commercial Bank Tower',['6c76108f'],180,'silver','screen',10,q=3,src='height estimated (no tag)',ch=5,view=20)
@model('zs_gymnasium','中山体育馆','Zhongshan Gymnasium',['df699eb4'],q=2,src='OSM footprint; height estimated',view=20)
def f(M,c): blob(M,c.g[0],26,13,42,8,glass=6,fine=True)
@model('zs_sys_residence','孙中山故居纪念馆','Museum of Dr Sun Yat-sen, Cuiheng',['092c6f4c'],q=2,src='OSM footprint; low Lingnan-style halls, height estimated',view=0)
def f(M,c):
    r=simp(c.r[0],1.2); ce,a,b,t=mrr(r); t=t-180 if t>90 else t; g=Polygon(r); M.facade(r,0,9,fl=4.5,sp=.4,bay=4,fin=.4,cg='#6a7f86',cs='#e9e2d6',cf='#efe9de'); M.poly(g,9,'#a9a59a')
    for x,w in ((-.3,.34),(.3,.34),(0,.4)): p=rot(np.array([x*a,0]),t)+ce; M.hip(w*a,b*.8,9,5,'#6d7f6a',cx=p[0],cy=p[1],a=t,style='xieshan')
# ================================================================= Jiangmen
@model('jm_kaiping_zili','开平碉楼·自力村','Kaiping Diaolou, Zili Village',lon=112.57480,lat=22.37685,q=1,src='OSM footprints and names of 14 houses; 22.61 m (Mingshi Lou) and 18.88 m (Yunhuan Lou) from OSM, other heights and the crown types estimated',view=20,ids=['789f02bc','02dbf936','ab99a7f8','09c22e01','ea58d829','b66b8613','aa179f40','0c14aa41','aa64b4db','ff41d26d','a46c2ee0','51fee45a','a4c698ad','98343f62'])
def f(M,c):
    H=[22.61,18.88,15,14.5,14,14,15,15,12.5,14.5,13,13.5,10.5,13]
    for k,r in enumerate(c.r): diaolou(M,simp(r,.4),H[k],[0,1,2,0,1,2,1,2,0,1,2,0,1,2][k],'#c9c1b0' if k%3 else '#b9b4a8')
def diaolou(M,r,H,k=0,col='#c9c1b0'):
    ce,a,b,t=mrr(r); a,b=min(a,14),min(b,14); q=rect(a*.92,b*.92,*ce,t); hz=H*.72; n=max(3,round(hz/3.3)); M.facade(q,0,hz,fl=hz/n,sp=.55,bay=a*.92/3,fin=.68,cg='#4a5054',cs=col,cf=col,mg=0,jit=.03); G=lambda s:rect(a*s,b*s,*ce,t)
    M.skin(np.stack([np.c_[G(.92),np.full(4,hz-.9)],np.c_[G(1.12),np.full(4,hz)]]),rgb(col)*1.04); M.prism(G(1.14),hz,hz+.6,'#ddd6c6'); z=hz+.6                      # cantilevered gallery with arcade
    M.prism(G(.86),z,z+3.2,rgb(col)*.8); [M.box(*p,.55,.55,z,z+3.2,'#e6e0d2',t) for p in np.vstack([G(1.08)+(np.roll(G(1.08),-1,0)-G(1.08))*u for u in (0,.25,.5,.75)])]
    for p in G(1.12): M.revolve([(.9,hz-1.5),(1.05,hz),(1.05,z+3.4),(.2,z+4.6)],'#ddd6c6',0,8,*p)
    z+=3.2; M.prism(G(1.12),z,z+.5,'#e6e0d2'); z+=.5; h=H-z
    if k%3==0: M.prism(G(.55),z,z+h*.45,col); M.dome(a*.26,h*.4,z+h*.45,'#b9b2a2',0,14,5,*ce); M.revolve([(.3,z+h*.83),(.05,H)],'#8a8478',0,6,*ce); [M.revolve([(.45,z),(.45,z+1.4),(.05,z+2.2)],'#ddd6c6',0,6,*p) for p in G(.95)]
    elif k%3==1: M.hip(a*.8,b*.8,z+h*.35,h*.55,'#5f7f6a',cx=ce[0],cy=ce[1],a=t,style='zan',n=4) if False else M.revolve([(a*.52,z+h*.3),(a*.30,z+h*.62),(.1,H)],'#5f7f6a',0,6,*ce); [M.box(*p,.4,.4,z,z+h*.32,'#ddd6c6',t) for p in G(.6)]
    else: M.prism(G(.5),z,z+h*.55,col); M.prism(G(.6),z+h*.55,z+h*.65,'#ddd6c6'); s=rect(a*.5,.5,*ce,t); M.prism(s,z+h*.65,H,'#ddd6c6')
@model('jm_station','江门站','Jiangmen Railway Station',['75536bfa'],q=1,src='OSM footprint, white vault from Sentinel-2; 2020, height estimated 38 m',view=20)
def f(M,c):
    g=c.g[0].simplify(.8); ce,a,b,t=mrr(g); t=t-180 if t>90 else t; zf=lambda p:(lambda q:20+17*np.sqrt(np.clip(1-(q[...,1]/(b/2+3))**2,0,1))+2*np.abs(np.sin(q[...,0]/27*np.pi)))(rot(p-ce,-t)); shell(M,g,zf,t,9,10,cf=lambda i,j,p:('#a9c4cf',GLASS) if i%6==0 else ('#f6f6f3',METAL),o=ce,th=2.); walls(M,g,zf,5.,bay=8)
@model('jm_sports_centre','江门体育中心体育场','Jiangmen Sports Centre Stadium',['1915186f'],q=1,src='OSM footprint, white petal roof from Sentinel-2; 25,000 seats, height estimated',view=20)
def f(M,c):
    g=c.g[0]; g=g if g.geom_type=='Polygon' else max(g.geoms,key=lambda q:q.area); e=Polygon(g.exterior).buffer(-6).buffer(6).simplify(1.); bowl(M,c,H=33,g=Polygon(e.exterior,[max(g.interiors,key=lambda q:Polygon(q).area).simplify(3.)]) if g.interiors else Polygon(e.exterior,[ellipse(48,88,40,*e.centroid.coords[0])]),roof='#f4f3ef',seat=('#7a78b8','#c9c7dd'),wave=7,rcov=.6)
@model('jm_sports_halls','江门体育中心体育馆群','Jiangmen Sports Centre Halls',['142a97d1'],q=1,src='OSM footprint, overlapping leaf roofs from Sentinel-2; height estimated',view=20)
def f(M,c):
    g=c.g[0]; ce,a,b,t=mrr(g); blob(M,g,27,10,34,8,fine=True,ang=t,add=lambda p:2.5*np.sin(rot(p-ce,-t)[...,0]/36*np.pi),glass=5)
T('jm_finance','江门国际金融大厦','Jiangmen International Finance Tower',['e289d72c'],150,'pale','step',10,q=3,src='height estimated (no tag)',view=20)
@model('jm_tv_centre','江门广播电视中心','Jiangmen Radio and TV Centre',['de38cf7c'],q=3,src='OSM footprint; height and massing estimated',view=20)
def f(M,c):
    r=simp(c.r[0],1.); M.tower(r,0,20,fl=5,sp=.35,bay=8,fin=.25,cg='#6f8995',cs='#dcdedb',rk=dict(plant=None)); ce=np.array(Polygon(r).representative_point().coords[0]); q=rect(34,24,*ce,mrr(r)[3]); M.facade(q,19,92,fl=4,sp=.22,bay=4.5,fin=.25,cg='#5f87a1',cs='#c3cacc'); M.roof(q,92); lattice(M,6,132,[92,112],[6,2.6],cx=ce[0],cy=ce[1],a=mrr(r)[3],mast=.4,n=6)
# ================================================================= Zhaoqing
@model('zq_sports_centre','肇庆新区体育中心','Zhaoqing New Area Sports Centre',['c899668e'],q=1,src='OSM footprint, silver connected shells from Sentinel-2; 2018, height estimated 40 m',view=0)
def f(M,c):
    g0=c.g[0]; g=curved(g0); b=g.boundary; f_=lambda q:shapely.distance(shapely.points(q[...,0],q[...,1]),b); zf=lambda p:9+25*np.sqrt(np.clip(1-(1-np.clip(f_(p)/62,0,1))**2,0,1)); zf=eased(g,zf); shell_fine(M,g,g0,zf,0,9,9,lambda i,j,p:('#ccd4da' if i%2 else '#d3dade',METAL),th=2.); walls_fine(M,g,zf,3.,bay=8,c='#6b8794')
    i_=resample(np.array(Polygon(g.interiors[0]).exterior.coords),256); ce=i_.mean(0); W=lambda s,z:np.c_[ce+(i_-ce)*s,np.full(256,z)]; M.skin(np.stack([W(1.18,15),W(.98,2)]),'#c86a4a',0,flip=True); r=W(.98,0)[:,:2]; M.cap(W(1.,0)[:,:2],.4,'#8d9a8a'); t=mrr(r)[3]; sport(M,r,.8)
@model('zq_liqiao_tower','丽谯楼','Liqiao Tower',['5eb3e623'],q=2,src='OSM footprint; city gate platform with timber hall, height estimated',view=0)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); t=t-180 if t>90 else t; M.box(*ce,a+8,b+8,0,7,'#8f8a7c',t,0,'#b9b3a4'); q=rot(np.array([0,-b/2-4.05]),t)+ce; M.box(*q,4.6,.3,0,4.6,'#3f3a34',t); hall(M,a*.86,b*.8,6,4.4,'xieshan',*ce,t,z=7,wall='#e2d2b4',roofc='#5f7f62',eave=1.6)
@model('zq_meian','梅庵','Mei An Temple',['864aa295'],q=2,src='OSM plot; Song dynasty timber hall 996 AD; hall sizes estimated',view=0)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); t=t-180 if t>90 else t; t=t+90 if abs(t)>60 else t; M.extr(c.g[0].simplify(.5),0,.5,'#cfc9ba',0,'#d6d0c2')
    for y,w,h,rh in ((-15,18,4.6,3.6),(0,16,5.4,4.6),(15,18,4.6,3.6)): p=rot(np.array([0,y*b/48]),t)+ce; hall(M,w,9.5,h,rh,'yingshan',*p,t,wall='#b08a66',roofc='#6d6f66',eave=.9)
    for s in(-1,1): p=rot(np.array([s*14,0]),t)+ce; hall(M,30*b/48,6,3.8,2.8,'yingshan',*p,t+90,wall='#c9b69a',roofc='#6d6f66',eave=.6)
@model('zq_star_crags_arch','七星岩牌坊','Seven Star Crags Gateway',lon=112.4641,lat=23.0572,q=2,src='gateway at the south plaza (OSM junction, plaza seen on Sentinel-2); white stone five-bay archway with golden glazed roofs, size estimated',view=0)
def f(M,c):
    xs=(-15,-9,-3.6,3.6,9,15); Y='#d8a03c'
    for x in xs: M.box(x,0,1.5,3.2,0,9.5 if abs(x)>4 else 12.5,'#efeae0'); M.box(x,0,2.2,5,0,1.6,'#d6d0c4')
    for x,w,z in ((0,8.6,11),(-6.3,6.6,8.6),(6.3,6.6,8.6),(-12,7,7),(12,7,7)): M.box(x,0,w,1.6,z-1.6,z+1.2,'#efeae0'); M.box(x,0,w*.7,1.7,z-1.1,z+.7,'#3f6fa0'); M.hip(w+2.2,5.2,z+1.2,2.6,Y,cx=x,cy=0,style='wudian',cr='#c98a2c')
# ================================================================= Qingyuan
@model('qy_sports_stadium','清远体育中心体育场','Qingyuan Sports Centre Stadium',['115e7856'],q=1,src='OSM footprint, white crescent roof from Sentinel-2; height estimated 40 m',view=0)
def f(M,c): g=c.g[0]; bowl(M,c,H=36,g=Polygon(g.exterior.simplify(1.),[g.interiors[0].simplify(3.)]),roof='#f5f5f2',seat=('#c8443a','#e0c9b8'),wave=8,rcov=.65)
@model('qy_gymnasium','清远体育中心体育馆','Qingyuan Sports Centre Gymnasium',['92adc081'],q=1,src='OSM footprint; height estimated',view=20)
def f(M,c): blob(M,c.g[0],33,12,56,9,ang=26,p=.6,fine=True)
@model('qy_natatorium','清远体育中心游泳馆','Qingyuan Sports Centre Natatorium',['dfe7d899'],q=1,src='OSM footprint; height estimated',view=20)
def f(M,c): blob(M,c.g[0],27,10,38,9,ang=73,p=.6,fine=True)
@model('qy_giraffe_hotel','清远长隆长颈鹿城堡酒店','Chimelong Giraffe Castle Hotel',['c201a3fc'],q=2,src='OSM footprint; thatched-castle look simplified, heights estimated',view=20)
def f(M,c):
    g=c.g[0].simplify(1.); r=ccw(np.array(g.exterior.coords)); H=30; M.facade(r,0,H,fl=4.2,sp=.34,bay=6,fin=.45,cg='#6e7f80',cs='#d9b071',cf='#e4c188',maxt=9000); f_=D(g); shell(M,g.buffer(1.4,join_style=2),lambda p:H+np.clip(f_(p)*.6,0,8),mrr(r)[3],8,8,cf=lambda i,j,p:('#ab7842' if i%2 else '#b17e47',0),th=1.)
    for q in r[::max(1,len(r)//8)]: M.revolve([(5,0),(4.6,H+8),(6,H+9),(3,H+17),(.1,H+23)],np.array([rgb('#e4c188'),rgb('#d9b071'),rgb('#9a6a38'),rgb('#a8743f')]),0,10,*q)
