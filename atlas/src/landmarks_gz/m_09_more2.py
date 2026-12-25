"""Poly Skyline Plaza (Pazhou), Huanshi Road / Yuexiu towers, Ersha island halls, Zengcheng, Panyu"""
from kit import *
from m_03_towers import T,F,ST,crown,accent
from m_02_civic import loc
@model('gz_poly_skyline','保利天幕广场','Poly Skyline Plaza',['d5aafecb','6f582e3d','05e192cd'],q=1,src='OSM footprints; C2 311 m, top floor 265 m, C1 198 m, open "gazebo" crowns letting the wind through (SOM, CTBUH, Wikipedia); fin spacing estimated',view=20)
def f(M,c):
    st=dict(fl=4.4,sp=.14,bay=2.6,fin=.22,fd=.5,cg='#6f93a6',cs='#c3cfd4',cf='#eceeec')
    for r,H,zr in ((c.r[0],311.,268.),(c.r[1],198.,166.)):
        r=simp(r,.3); ce=np.array(Polygon(r).centroid.coords[0]); w=lambda p,z,ce=ce,zr=zr:ce+(p-ce)*np.interp(z/zr,[0,.12,.55,1],[.985,1.,1.,.95]); e=M.facade(r,0,zr,warp=w,mech=[(zr*.36-2.5,zr*.36+2.5),(zr*.69-2.5,zr*.69+2.5)],base=14,maxt=34000,**st); M.cap(simp(e,.05),zr,'#aab0b0')
        ring=resample(e,72); top=ce+(ring-ce)*.90; i=np.arange(72); k0=len(M.E)                                        # open crown: tall fins carrying a roof ring
        for j in range(0,72): M.tube([*ring[j],zr],[*top[j],H-5],.42,'#eceeec',METAL,4)
        for f_ in (.35,.7): q=ring+(top-ring)*f_; M.pipe(np.c_[q,np.full(72,zr+(H-5-zr)*f_)],.45,'#dfe4e4',METAL,4,closed=True)
        inn=ce+(top-ce)*.62; M.prism(top,H-5,H,'#e6e9e8',METAL); M.regrad(k0,lambda c,n,col,m:np.tile([[1.1,1.02,.9]],(len(c),1)))
        p=ce+(e-ce)*.55; M.prism(simp(p,.5),zr,zr+(H-zr)*.45,'#8fa4ae',GLASS,'#b9bebe')
    M.night=dict(palette='neutral white',description='open crowns lit from inside (extent assumed)',q=2)
    g=c.g[2]; r=simp(c.r[2],.4); M.tower(r,0,26,fl=6.5,sp=.25,bay=5,fin=.12,cg='#7b9baa',cs='#d9dddc',cf='#eceeec',rk=dict(c='#b9beb8',plant=(.45,3)))
for sl,zh,i in (('a','保利广场A塔','7b535467'),('b','保利广场B塔','46476c26'),('c','保利广场C塔','8a5b4bbf')): T('gz_poly_parcel5_'+sl,zh,'Poly Pazhou parcel 5 tower '+sl.upper(),[i],96,'white','screen',6,q=2,src='96 m (skyscrapercenter lists two parcel 5 towers near 96 m)')
T('gz_wansheng_a','万胜广场A塔','Wansheng Plaza Tower A',['e56575f7'],194,'silver','slopeN',10,mech=(.5,),src='46 F; '+F)
# --- Huanshi Road, Yuexiu
T('gz_telecom_plaza','广东电信广场','Guangdong Telecom Plaza',['829f431b'],260,'blue','step',22,ch=5,mech=(.33,.66),q=1,src='260 m, 66 F, 2003 (OSM, CTBUH, structurae)')
T('gz_zhengjia_huanshi','正佳环市中心','Zhengjia Huanshi Center',['7b1621f6'],216,'stone','flat',8,fl=4,mech=(.5,),q=1,src='216 m, 54 F (OSM)')
T('gz_ccb','建银大厦','CCB Tower Guangzhou',['24339a1f'],185,'bronze','step',16,ch=4,mech=(.5,),q=1,src='185 m (OSM)')
T('gz_dongzhao','东照大厦','Dongzhao Building',['e7e3912c'],155,'silver','step',12,src='37 F; '+F)
T('gz_pearl_river_intl','珠江国际大厦','Pearl River International Building',['bd1b1eb5'],171.5,'grey','flat',7,q=1,src='171.5 m (OSM)')
T('gz_yuecai','粤财大厦','Yuecai Building',['38318c07'],177,'blue','slopeW',12,mech=(.5,),src='42 F; '+F)
T('gz_renfeng','壬丰商业大厦','Renfeng Building',['74f1459d'],172,'silver','flat',7,src='41 F; '+F)
T('gz_times_property','时代地产中心','Times Property Center',['84894e09'],164,'dark','screen',9,src='39 F; '+F)
T('gz_yuexiu_43f','越秀43层大厦','Yuexiu 43-storey tower',['d0c308c4'],181,'pale','step',12,src='43 F; '+F)
T('gz_xinde','信德商务大厦','Xinde Business Building',['d1ad86a9'],160,'white','flat',7,src='38 F; '+F)
T('gz_gdb','广发银行大厦','Guangfa Bank Building',['c1854439'],150,'green','step',12,q=1,src='150 m (OSM)')
T('gz_gie_tower','广州国际电子大厦','Guangzhou International Electronics Tower',['d383da14'],137,'white','step',10,q=1,src='137 m (OSM)')
T('gz_lifung','丽丰广场','Li Fung Plaza',['2c286cbf'],160,'silver','step',12,src='38 F; '+F)
T('gz_xinyu','新裕大厦','Xinyu Building',['a50b9886'],147,'stone','flat',6,src='35 F; '+F)
T('gz_huayitai','华以泰国际大厦','Huayitai International Building',['174ddd49'],139,'blue','flat',6,src='33 F; '+F)
T('gz_yuexiu_city_n','越秀城市广场北塔','Yuexiu City Plaza North Tower',['b0982785'],139,'pale','flat',6,src='33 F; '+F)
@model('gz_asia_intl_hotel','广东亚洲国际大酒店','Guangdong Asia International Hotel',['9dbc6772'],q=2,src='OSM outline; 43 F x 4 m, revolving restaurant on top; tower position on the podium estimated',view=20)
def f(M,c):
    r=simp(c.r[0],.5); ce,a,b,t=mrr(r); M.tower(r,0,20,fl=5,sp=.35,bay=7,fin=.2,cg='#6f8995',cs='#dcd6c8',cf='#e6e0d2',rk=dict(plant=None)); q=chamfer(rot(rect(a*.62,b*.6),t)+ce,6); M.facade(q,19,156,mech=[(88,92)],**ST['white']); M.poly(Polygon(q),156,'#b7bbb9')
    M.revolve([(9,156),(9,160),(15.5,161.5),(16,163)],'#e2e0d8',0,40,*ce); M.revolve([(16,163),(16,167)],'#56798c',GLASS,40,*ce); M.revolve([(16.4,167),(16.4,168.4),(8,170),(3,171)],'#dcdcd6',0,40,*ce); M.revolve([(.8,171),(.5,184),(.15,196)],'#e9ebeb',METAL,8,*ce)
# --- Ersha island
@model('gz_xinghai_hall','星海音乐厅','Xinghai Concert Hall',['baf89cf3'],q=2,src='OSM footprint; hyperbolic-paraboloid concrete shell with raised corners, 1998 (global-sci.org article); height and corner heights estimated',view=0)
def f(M,c):
    r=simp(c.r[0],.5); ce,a,b,t=mrr(r); M.tower(r,0,9,fl=4.5,sp=.3,bay=5,fin=.15,cg='#6d8996',cs='#dcdad2',cf='#e6e4dc',rk=dict(plant=None,c='#c2c0b8',units=False)); s=min(58,b*.86); n=25; u=np.linspace(-1,1,n); U,V=np.meshgrid(u,u,indexing='ij')
    q=rot(np.c_[(U*s/2).ravel(),(V*s/2).ravel()],t+45*0)+ce; z=17+U*V*11*np.sign(1.)+3*(np.abs(U*V)); P=np.dstack([q.reshape(n,n,2),z]); col=np.zeros((n-1,n-1,3)); col[:]=rgb('#e4e3dd'); col[::4]=rgb('#d6d5cf'); M.grid(P,col,flip=True); M.grid(P-[0,0,.9],'#cfcec8')
    E=[P[0],P[-1],P[:,0],P[:,-1]]
    for e in E: 
        M.pipe(e-[0,0,.4],.7,'#f0efea',0,5); i=ce+(e[:,:2]-ce)*.93; W=np.stack([np.c_[i,np.full(n,8.)],np.c_[i,e[:,2]-1.6]]); M.grid(W,'#6b8d9e',GLASS,double=True)
    for k in (0,-1):
        for j in (0,-1): M.tube([*P[k,j,:2],0],P[k,j]-[0,0,.5],1.1,'#e4e3dd',0,6,.6)
@model('gz_museum_of_art','广东美术馆','Guangdong Museum of Art',['f3ac21c5'],q=2,src='OSM footprint, 1997; granite volumes; height estimated',view=0)
def f(M,c):
    g=c.g[0]; M.extr(g.buffer(-.4),0,14.2,'#cfc9ba',0,'#c5c2b8'); M.facade(simp(c.r[0],1.),0,14.2,fl=4.7,sp=.55,bay=6,fin=.55,cg='#5b7480',cs='#cfc9ba',cf='#d8d2c4'); 
    for s,h,cc in ((.62,18,'#d8d2c4'),(.4,22,'#c2bcad')):
        q=g.buffer(-(8 if s>.5 else 13)); 
        for p in getattr(q,'geoms',[q]):
            if p.area>60: M.extr(p.simplify(.5),13,h,cc,0,'#c5c2b8')
    ce=np.array(max(getattr(g.buffer(-13),'geoms',[g.buffer(-13)]),key=lambda q:q.area).representative_point().coords[0]); M.prism(rect(12,12,*ce,33),21.5,24,'#9db8c4',GLASS,'#b4cbd4',GLASS)
# --- outer districts
T('gz_zengcheng_hyatt','广州增城凯悦酒店','Hyatt Regency Guangzhou Zengcheng',['5242bd1b'],100,'white','flat',5,fl=4,q=1,src='100 m, 25 F (OSM)')
T('gz_zengcheng_east','增城东塔','Zengcheng east tower',['7a933a6f'],200,'pale','screen',10,mech=(.5,),q=1,src='200 m, 36 F (OSM)')
