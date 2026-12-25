"""Second-tier towers of Guangzhou, table driven: real footprints + individual facade grids, set-backs and crowns"""
from kit import *
ST={  # facade presets
 'blue':dict(sp=.2,bay=3.6,fin=.07,cg='#5f87a1',cs='#aebfc8'),'pale':dict(sp=.22,bay=4.,fin=.07,cg='#83a6b5',cs='#d5dfe2'),'silver':dict(sp=.2,bay=4.5,fin=.28,cg='#64808e',cs='#c3cacc',cf='#dde2e3'),
 'grey':dict(sp=.3,bay=5,fin=.22,cg='#5c717c',cs='#aab0b2',cf='#b9bebf'),'white':dict(sp=.34,bay=4.5,fin=.34,cg='#5f7988',cs='#e3e2dc',cf='#efeee9'),'vert':dict(sp=.08,bay=3.6,fin=.42,cg='#587080',cs='#b7bfc2',cf='#e4e7e6'),
 'stone':dict(sp=.36,bay=4.2,fin=.42,cg='#566a74',cs='#cdbfa6',cf='#d8cbb2'),'dark':dict(sp=.18,bay=3.6,fin=.06,cg='#415a6b',cs='#75848c'),'bronze':dict(sp=.25,bay=4.5,fin=.3,cg='#5d6a6c',cs='#a98d6b',cf='#b79a76'),'green':dict(sp=.2,bay=4.,fin=.07,cg='#5e9490',cs='#b5cdc9'),
 'hstripe':dict(sp=.42,cg='#557686',cs='#eceeed'),'red':dict(sp=.4,bay=4,fin=.4,cg='#5a6a70',cs='#b5694f',cf='#c07c60')}
def well(M,i,z,h):
    """floor of an open roof screen: light concrete, plant room, cooling towers, ducts (schematic dressing, no taller than h)"""
    M.cap(i,z,'#b8b9b4'); g=Polygon(i).buffer(0); ce,a,b,t=mrr(i); h=max(h,1.6); core=simp(ce+(i-ce)*.34,.5); M.prism(core,z,z+h*.8,'#a9adac',0,'#c4c6c2'); bz=Polygon(core).buffer(1.); L=max(a,b); ang=t if a>=b else t+90; S=min(a,b); d=np.array([np.cos(np.radians(ang)),np.sin(np.radians(ang))]); n=np.array([-d[1],d[0]])
    for sg in (-1,1):
        off_=sg*S*.33
        for x in np.arange(-L*.36,L*.37,5.4):                                     # cooling tower row with fans
            q=ce+d*x+n*off_; k=rect(4.2,3.4,*q,ang); 
            if not g.buffer(-.8).contains(Polygon(k)) or bz.intersects(Polygon(k)): continue
            M.prism(k,z,z+h*.55,'#c9cdcc',METAL,'#d3d6d4'); M.prism(ellipse(1.25,1.25,10,*q),z+h*.55,z+h*.55+.5,'#8d9496',METAL,'#5a6163')
        q=ce+n*sg*S*.2; k=rect(L*.6,1.1,*q,ang)
        if g.contains(Polygon(k)) and not Polygon(core).intersects(Polygon(k)): M.prism(k,z+.4,z+1.4,'#bfc4c4',METAL)
def crown(M,r,z,H,kind,st):
    st={k:v for k,v in st.items() if k!='fl'}; r=simp(r,.05); ce=np.array(Polygon(r).centroid.coords[0]); d=H-z; n=len(r); w=st.get('cf',st['cs'])
    if kind=='flat': M.roof(r,z,plant=(.45,max(1,d)),pc=w); return
    if kind=='step':
        for k,(s,a,b) in enumerate(((.86,0,.4),(.68,.4,.75),(.46,.75,1.))): q=ce+(r-ce)*s; M.tower(q,z+d*a-.3,z+d*b,fl=max(3.5,d*.3),**{**st,'sp':.15},rk=dict(plant=None)); 
        M.poly(Polygon(r).difference(Polygon(ce+(r-ce)*.85)),z,'#b7bcbd'); return
    if kind=='screen':                                  # open glass/fin parapet screen
        M.facade(r,z,H,fl=max(4,d/2),sp=.06,bay=3.2,fin=.35,cg='#93b0bd',cs='#d5dddf',cf='#e9ecec'); i=off(r,-1.2); M.poly(Polygon(r).difference(Polygon(i)),H,'#e6e9e9'); zf=max(z+1,H-4.5); M.skin(np.stack([np.c_[i,np.full(len(i),q)] for q in (zf,H)]),'#9a9ea0',flip=True); well(M,i,zf,min(3.4,H-zf-.6)); return
    if kind in('slope','slopeN','slopeE','slopeS','slopeW'):
        a={'slope':45,'slopeN':90,'slopeE':0,'slopeS':-90,'slopeW':180}[kind]; q=(r-ce)@np.array([np.cos(np.radians(a)),np.sin(np.radians(a))]); zt=z+d*(.18+.82*(q-q.min())/np.ptp(q)); M.skin(np.stack([np.c_[r,np.full(n,z)],np.c_[r,zt]]),'#a8c1cb',GLASS)
        i=ce+(r-ce)*.95; M.grid(np.stack([np.c_[np.vstack([r,r[:1]]),np.r_[zt,zt[:1]]],np.c_[np.vstack([i,i[:1]]),np.r_[zt,zt[:1]]]]),'#e2e7e8'); M.skin(np.stack([np.c_[i,np.full(n,z)],np.c_[i,zt]]),'#9a9ea0',flip=True); well(M,i,z+.1,min(3.4,d*.3)); return
    if kind=='spire':
        crown(M,r,z,z+d*.35,'step',st); M.revolve([(2.6,z+d*.3),(1.6,z+d*.6),(.8,z+d*.85),(.25,H)],'#dfe3e4',METAL,8,*ce); return
    if kind=='pyr':
        q=ce+(r-ce)*1.0; M.skin(np.stack([np.c_[q,np.full(n,z)],np.c_[ce+(r-ce)*.12,np.full(n,H)]]),'#7f9aa6',GLASS); M.cap(ce+(r-ce)*.12,H,'#d5dadb'); return
    if kind=='arc':
        ax,a,b,t=mrr(r); L=rot(r-ax,-t); xs=np.linspace(-a/2,a/2,17); zt=z+d*(.25+.75*np.sqrt(np.clip(1-(xs/(a/2))**2,0,1))); lo=np.r_[np.c_[xs,np.full(17,-b/2)],np.c_[xs,np.full(17,b/2)][::-1]]; zz=np.r_[zt,zt[::-1]]; W=rot(lo,t)+ax
        M.skin(np.stack([np.c_[W,np.full(34,z)],np.c_[W,zz]]),w); P=np.stack([np.c_[W[:17],zt],np.c_[W[17:][::-1],zt]]); M.grid(P,'#c2cbce',METAL); return
def nightplan(slug,H):
    import hashlib
    u=int(hashlib.md5(('n'+slug).encode()).hexdigest()[:8],16); k=u%10; col=[((1,.93,.84),'neutral white'),((1,.80,.58),'warm white'),((1,.62,.30),'3000 K')][(u//10)%3]
    k=0 if (k<3 or H<60) else (1 if k<7 else 2); return dict(k=k,c=np.array(col[0]),pal=col[1],amp=.8+.7*((u//100)%7)/6,txt=['dark','crown edge line and wash','crown edge and vertical corner lines'][k])
def accent(M,k0,e,z,h,na,style):
    if not na['k']: return
    a=na['c']*na['amp']; M.regrad(k0,lambda c,n,col,m:np.where((abs(n[:,2])<.5)&(m!=1),.45,0)[:,None]*a)
    e=simp(e,.05); o=off(e,.12)
    if o is None or len(o)<3: return
    with M.lit(a,1.5): M.pipe(np.c_[o,np.full(len(o),z+.1)],.16,'#e9ebea',LIGHT,3,closed=True)
    if na['k']==2:
        t=np.roll(o,-1,0)-o; b=o-np.roll(o,1,0); an=np.degrees(np.arccos(np.clip((t*b).sum(1)/np.hypot(*t.T)/np.hypot(*b.T),-1,1)))
        with M.lit(a,1.1):
            for q in o[an>50][:8]: M.tube([*q,10],[*q,z],.16,'#e9ebea',LIGHT,3)
def T(slug,zh,en,tid,H,style,kind='flat',cr=5.,part=False,pod=None,ph=24.,fl=4.2,mech=(),ch=0,q=2,src='',taper=None,view=None,split=1,podst=None,**kw):
    ids=([] if part else [tid])+([pod] if pod else [])
    if part and not pod: raise ValueError(slug)
    tids=tid if isinstance(tid,(list,tuple)) else [tid]
    if not part: ids=list(tids)+([pod] if pod else [])
    Hs=H if isinstance(H,(list,tuple)) else [H]*len(tids)
    @model(slug,zh,en,ids,q=q,src='OSM footprint; '+src,parts=tids if part else (),view=view,height=max(Hs))
    def f(M,c):
        st={**ST[style],**kw}; rs=c.p if part else c.r[:len(tids)]; tw=[]; na=nightplan(slug,max(Hs))
        for r,h in zip(rs,Hs):
            r=simp(r,.35); r=chamfer(r,ch) if ch else r; ce=np.array(Polygon(r).centroid.coords[0]); w=None if taper is None else (lambda p,z,ce=ce,h=h:ce+(p-ce)*np.interp(z/h,np.linspace(0,1,len(taper)),taper))
            e=M.facade(r,0,h-cr,fl=fl,mech=[(h*a-2.5,h*a+2.5) for a in mech],warp=w,base=8,**st); k0=len(M.E); crown(M,simp(e,.05),h-cr,h,kind,st); accent(M,k0,e,h-cr,h,na,style); tw.append(Polygon(r).buffer(.4))
        M.night=dict(palette=na['pal'],description='accent lighting assumed per tower: '+na['txt'],q=2) if na['k'] else None
        if pod:
            g=c.g[-1].difference(unary_union(tw))
            for p in getattr(g,'geoms',[g]):
                if p.geom_type=='Polygon' and p.area>60:
                    p=p.simplify(.4)
                    if p.interiors:
                        M.facade(np.array(p.exterior.coords),0,ph,fl=ph/max(2,round(ph/6)),sp=.35,bay=8,fin=.2,cg='#6f8995',cs='#d3d5d2',cf='#dcdedb'); q=p.exterior; M.poly(p,ph-.02,'#aeb3ae'); M.poly(Polygon(q).difference(Polygon(q).buffer(-.9,join_style=2)),ph,'#d8dad7')
                    else:
                        r=ccw(np.array(p.exterior.coords)); M.facade(r,0,ph,fl=ph/max(2,round(ph/6)),sp=.35,bay=8,fin=.2,cg='#6f8995',cs='#d3d5d2',cf='#dcdedb') if podst is None else M.facade(r,0,ph,**podst); i=off(r,-.8); M.poly(Polygon(r).difference(Polygon(i)),ph,'#d8dad7'); M.skin(np.stack([np.c_[i,np.full(len(i),z)] for z in (ph-1.4,ph)]),'#cfd1ce',flip=True); M.cap(i,ph-1.4,'#aeb3ae'); 
                        rp=Polygon(i); x0,y0,x1,y1=rp.bounds
                        for _ in range(int(min(14,rp.area/500))):
                            x,y=M.rng.uniform(x0,x1),M.rng.uniform(y0,y1); b=rect(M.rng.uniform(5,12),M.rng.uniform(4,8),x,y,mrr(r)[3])
                            if rp.buffer(-1).contains(Polygon(b)): M.prism(b,ph-1.4,ph+M.rng.uniform(1,2.5),'#c3c6c4')
    return f
C='heights: CTBUH / Wikipedia list / OSM tag'
F='height from floor count x 4.2 m'
# --- Zhujiang New Town
T('gz_global_city_square','环球都会广场','Global City Square',['6637c301'],318.9,'pale','slope',16,part=True,pod='73949f2a',ph=26,mech=(.33,.66),ch=5,q=1,src='318.9 m, 67 F (Wikipedia)',taper=(1.,1.,.97))
T('gz_rf_center','富力中心','R&F Center',['cae83468'],243,'silver','screen',12,mech=(.35,.7),ch=6,q=1,src='243 m, 54 F (CTBUH)')
T('gz_kaihua','凯华国际中心','Kaihua International Center',['f05380cb'],252,'blue','slopeN',18,mech=(.4,.72),q=2,src='252 m / 53 F (forum source)')
T('gz_tianying_east','天盈广场东塔','Tianying Plaza East Tower',['07133264'],262,'vert','slopeE',16,ch=5,mech=(.36,.7),src='57 F; '+F)
T('gz_tianying_west','天盈广场西塔（康莱德酒店）','Tianying Plaza West Tower (Conrad)',['73fcc6fb'],180,'vert','screen',10,mech=(.5,),src='39 F; '+F)
T('gz_igc','天汇广场','IGC Mall',['bb1ad1b0'],34,'hstripe','flat',2,src='6 F; '+F)
T('gz_zhonghe','中和广场','Zhonghe Plaza',['73e0789c'],160,'grey','step',14,ch=8,src='34 F; '+F)
T('gz_gwm','广物中心','GWM Center',['873730b7'],150,'dark','screen',8,q=3,src='height estimated')
T('gz_gac','广汽中心','GAC Center',['2997a79d'],165,'silver','flat',6,q=3,src='height estimated')
T('gz_ifp','合景国际金融广场','International Finance Place',['3bfbaa33'],198,'silver','slopeW',14,part=True,pod='26d552fa',ph=26,mech=(.5,),q=1,src='198 m, 39 F')
T('gz_quanqiutong','广东全球通大厦','Guangdong Mobile GoTone Tower',['1a829719'],170,'blue','slopeS',14,part=True,pod='2e2afd56',ph=28,q=2,src='height estimated')
T('gz_gtland_winter','高德置地广场（冬）','GT Land Plaza Winter',['2483e91c','e91f0abb'],[212,216],'vert','screen',12,part=True,pod='94ddee10',ph=36,mech=(.4,.72),src='46/47 F; '+F)
T('gz_gtland_autumn','高德置地广场（秋）','GT Land Plaza Autumn',['cd0bcffd'],36,'stone','flat',3,q=3,src='height estimated')
T('gz_gtland_summer','高德置地广场（夏）','GT Land Plaza Summer',['8b99a164','c3911f68'],[170,150],'silver','flat',8,part=True,pod='0768887d',ph=36,q=2,src='height estimated')
T('gz_gtland_spring','高德置地广场（春）','GT Land Plaza Spring',['cddc5d35','1ac1d38f'],[140,66],'stone','step',8,part=True,pod='122a79c8',ph=26,q=2,src='15 F tag; height estimated')
T('gz_poly_vdo','保利V座','Poly V Tower',['7cd34c8b','0ccf3d2b'],170,'pale','flat',7,part=True,pod='d76d241b',ph=16,src='40 F; '+F)
T('gz_w_hotel','W酒店','W Guangzhou',['bc0d16a0'],140,'dark','flat',6,src='height estimated',q=2)
T('gz_jiayu_center','嘉裕中心','Jiayu Center',['fc1c4199'],200,'silver','slopeW',12,part=True,pod='7118649c',ph=24,src='47 F; '+F)
T('gz_grand_hyatt','富力君悦大酒店','Grand Hyatt / R&F Junyue',['1535b2e1','43b05902'],[110,96],'pale','flat',6,part=True,pod='376c199f',ph=22,src='height estimated',q=2)
T('gz_rf_46f','珠江新城46层大厦','Zhujiang New Town 46-storey tower',['b2bb67d3'],195,'blue','screen',9,src='46 F; '+F,mech=(.5,))
T('gz_agile_center','雅居乐中心','Agile Center',['137b9535'],198,'pale','slopeE',14,q=2,src='39 F')
T('gz_rf_yingxin','富力盈信大厦','R&F Yingxin Tower',['f835ce35'],178,'silver','flat',7,src='41 F; '+F)
T('gz_banghua','邦华环球中心','Banghua Global Center',['9e68eb4b'],165,'blue','screen',8,src='37 F; '+F)
T('gz_customs','广州海关大楼','Guangzhou Customs Building',['515a6823'],100,'stone','step',12,q=1,src='100 m (OSM)')
T('gz_devcenter','发展中心大厦','Guangzhou Development Center Building',['f99f0b65'],150,'vert','flat',6,q=1,src='150 m; gmp design with rotating vertical louvres')
T('gz_rf_new','富力新天地中心','R&F Xintiandi Center',['616e5cfe'],230,'pale','flat',8,src='55 F; '+F)
T('gz_picc','人保大厦','PICC Tower',['aee6967f'],110,'bronze','step',10,pod='fceb8eee',ph=20,src='26 F; '+F)
# --- Tianhe
T('gz_taikoo_hui','太古汇','Taikoo Hui',['8eac32e1','8f375891','22359849'],[212,165,113],'silver','screen',9,part=True,pod='9d07fd74',ph=28,q=1,src='49/38/27 F, Arquitectonica; towers 212/165 m',podst=dict(fl=9,sp=.5,bay=16,fin=.12,cg='#6d8590',cs='#d9d5ca',cf='#c9c4b8'))
T('gz_tianhe_city','天河城','Teemall',['98ad5431','1b74354e'],[215,195],'blue','step',12,pod='f5258d3d',ph=38,q=1,src='215/195 m (OSM)')
T('gz_grandview','正佳广场','Grandview Mall',['cde71271','3f04d8ba'],[188,110],'stone','flat',8,pod='24f20e99',ph=44,q=1,src='188 m (OSM), 25 F')
# --- old centre
T('gz_gitic','广东国际大厦','Guangdong International Building',['16a8d7b3'],200,'hstripe','flat',8,pod='a691f995',ph=22,ch=6,mech=(.38,.7),q=1,src='200 m, 63 F, 1990: tallest in China when built; white horizontal bands')
T('gz_baiyun_hotel','白云宾馆','Baiyun Hotel',['e22ebf03'],93,'hstripe','flat',5,q=1,src='93 m, 33 F, 1976')
@model('gz_shangrila','广州香格里拉酒店','Shangri-La Guangzhou',['36bf4162'],q=3,src='OSM podium; 37-storey slab, height 140 m and slab position estimated',view=10)
def f(M,c):
    r=simp(c.r[0],.6); M.tower(r,0,20,fl=5,sp=.4,bay=8,fin=.25,cg='#6f8995',cs='#dcd6c8',cf='#e6e0d2',rk=dict(plant=None)); ce,a,b,t=mrr(r); q=fillet(rot(rect(72,24,0,18),t-180 if t>90 else t)+ce,8,4); st=dict(fl=4,sp=.42,cg='#6f8995',cs='#e6dfcf'); M.facade(q,19,130,**st); crown(M,simp(q,.05),130,140,'step',{**st,'cf':'#ece6d8'})
# --- Pazhou west
T('gz_tencent','腾讯广州总部大楼','Tencent Guangzhou HQ',['7071a489'],206.75,'pale','screen',10,part=True,pod='8fab1127',ph=20,q=1,mech=(.5,),src='206.75 m, 39 F (OSM)')
T('gz_alibaba','阿里巴巴华南运营中心','Alibaba South China HQ',['36276c88','19650319'],[207,57.5],'hstripe','flat',6,q=1,src='207 / 57.5 m (OSM)')
T('gz_vipshop','唯品会总部大厦','Vipshop HQ',['2d4fb4b5','7e220dee'],[172,138],'white','screen',8,q=1,src='172 / 138 m (OSM)')
T('gz_huanju','欢聚大厦','Huanju (YY) Tower',['99f35f92'],146,'dark','flat',6,q=2,src='height estimated')
T('gz_fosun','复星国际中心','Fosun International Center',['0643910a'],207,'bronze','screen',9,q=1,src='207 m, 48 F (OSM)',mech=(.33,.66))
T('gz_xiaomi','小米大厦','Xiaomi Tower',['06158fce','aaac82e7'],[172,106],'silver','flat',5,q=1,src='172 / 106 m (OSM)')
T('gz_pazhou_6b2','琶洲西区34层大厦','Pazhou West 34-storey tower',['6b2aea0e'],172,'white','flat',6,q=1,src='172 m, 34 F (OSM)')
T('gz_pazhou_2bf','琶洲AH040214大厦','Pazhou West office tower',['2bfee61f'],172,'blue','screen',7,q=1,src='172 m, 34 F (OSM)')
T('gz_pazhou_6ae','琶洲西区36层大厦','Pazhou West office tower II',['6ae47eff'],161,'vert','flat',6,q=1,src='161 m, 36 F (OSM)')
T('gz_huanglong','黄龙信息科技总部','Huanglong IT HQ',['3822ea00'],172,'pale','slopeE',8,q=1,src='172 m, 33 F (OSM)')
T('gz_yuecaimei','粤传媒大厦','Guangdong Media Tower',['d459c178'],150,'grey','flat',6,q=3,src='height estimated')
T('gz_oppein','欧派总部大楼','Oppein HQ',['48001da0'],180,'white','step',9,q=1,src='180 m, 34 F (OSM)')
T('gz_tcl','TCL大厦','TCL Tower Guangzhou',['60ab02b2','7c93108e'],[100,100],'pale','flat',5,q=3,src='height estimated') if False else None
T('gz_wansheng','万胜广场','Wansheng Plaza (Guangzhou Metro HQ)',['c523e48b','d27f2394'],[184,132],'silver','slopeN',10,q=2,src='heights estimated')
@model('gz_canton_fair_westin','广交会大厦·威斯汀酒店','Canton Fair Tower / The Westin Pazhou',['2a7c16b8'],q=3,src='OSM footprint of the complex; 42 F tag, 170 m estimated; slab position on the podium estimated',view=10)
def f(M,c):
    r=simp(c.r[0],.6); M.tower(r,0,26,fl=5.2,sp=.35,bay=8,fin=.2,cg='#6f8995',cs='#d3d5d2',cf='#dcdedb',rk=dict(plant=None)); q=rect(100,27,4,12,-2); st=dict(fl=4.2,sp=.2,cg='#7fa3b4',cs='#d5dfe2'); M.facade(q,25,160,mech=[(92,97)],**st); crown(M,q,160,170,'slopeE',st)
@model('gz_poly_intl_plaza','保利国际广场','Poly International Plaza',['dcbfb640'],q=2,src='OSM podium outline; two 165 m slabs by SOM with diagonal bracing; slab positions on the podium estimated',view=15)
def f(M,c):
    g=c.g[0]; M.extr(g,0,14,'#7f98a4',GLASS,'#aab79c'); t=-1.; x0,y0,x1,y1=g.bounds
    for cx,cy in ((x1-38,y1-17),(x0+40,y0+17)):
        q=rect(72,25,cx,cy,t); M.facade(q,13,158,fl=4.3,sp=.2,cg='#6d8fa1',cs='#b9c6cb'); M.roof(q,158,plant=(.6,6)); q2=rect(72,25.6,cx,cy,t)
        for s in (0,2):                                    # diagonal bracing on the long faces
            A_,B_=q2[s],q2[(s+1)%4]; P=lambda u,z:np.r_[A_+(B_-A_)*u,z]
            for i in range(4):
                for k in range(6):
                    z0,z1=13+k*24.2,13+(k+1)*24.2; u0,u1=i/4,(i+1)/4; M.tube(P(u0 if (i+k)%2 else u1,z0),P(u1 if (i+k)%2 else u0,z1),.5,'#eef1f1',METAL,4)
T('gz_langham','广州朗豪酒店','Langham Place Guangzhou',['229d37a9'],120,'stone','flat',6,pod='242b8f21',ph=26,q=2,src='height estimated')
T('gz_poly_world_trade','保利世界贸易中心','Poly World Trade Center',['40162fc0','8ba59898','4d3a8010'],[190,190,170],'blue','flat',7,q=2,src='45 F; '+F)
T('gz_china_hotel','中国大酒店','China Hotel',['feed9892'],68,'stone','flat',5,part=True,pod='e08c778a',ph=15,fl=3.8,maxt=30000,q=2,src='18 F, 1984; '+F)
T('gz_gdtv_centre','广东电视中心','Guangdong TV Centre',['50e26979'],120,'white','step',12,q=2,src='28 F; '+F)
T('gz_gdtv_phase2','广东广播电视台二期中心大厦','Guangdong Radio & TV phase II tower',['217512e9'],150,'pale','screen',8,q=3,src='height estimated')
T('gz_hengda_huanshi','寰城中心广场','Huancheng Center Plaza',['bcc61384'],205,'dark','screen',9,src='50 F; '+F)

@model('gz_citic_plaza','中信广场','CITIC Plaza',['2916cd9b','88bf0bda','6f70819e','e3cf0626'],q=1,src='OSM footprints; 390.2 m incl. masts, roof c. 322 m, 80 F (CTBUH); 38 F apartment wings',view=20)
def f(M,c):
    r=c.r[0]; ce=r.mean(0); t=mrr(r)[3]; t=t-90 if t>45 else t; w=46.5; h=w/2
    def cr(s,n=5.5,k=0):                                   # square with re-entrant corners
        p=[]; H_=h*s
        for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1)):
            q=[(sx*H_,sy*(H_-n)),(sx*(H_-n),sy*(H_-n)),(sx*(H_-n),sy*H_)]; p+=q if sx*sy>0 else q[::-1]
        return rot(np.array(p),t)+ce
    seg=[(0,300,1.)]; M.facade(cr(1),0,296,fl=3.9*1.0,sp=.3,bay=4.5,fin=.30,cg='#6d8fa0',cs='#b9c4c6',cf='#e2e6e4',jit=.05,mech=[(96,100),(196,200)],base=18) if False else M.facade(cr(1),0,296,fl=7.8,sp=.24,bay=5.1,fin=.32,cg='#6d8fa0',cs='#b9c4c6',cf='#e2e6e4',jit=.05,mech=[(96,103),(196,203)],base=18)
    M.cap(cr(1),296,'#c3c9ca')
    for s,z0,z1 in ((.86,296,308),(.68,308,316),(.46,316,323)): M.tower(cr(s,4.5),z0-.3,z1,fl=6,sp=.2,bay=4,fin=.35,cg='#7f9ba7',cs='#cfd6d6',cf='#e8ebe9',rk=dict(plant=None))
    for y in (-7,7): p=rot(np.array([0,y]),t)+ce; M.revolve([(1.7,322),(1.4,345),(.9,365),(.3,390.2)],'#e4e6e4',METAL,8,*p)
    pod=c.g[1]; pr=np.array(pod.simplify(.5).exterior.coords); M.facade(pr,0,18,fl=4.5,sp=.35,bay=8,fin=.2,cg='#7391a0',cs='#d6d8d3',cf='#e2e3de'); M.roof(simp(pr,.1),18,plant=None,c='#aeb3ae'); 
    for k in (2,3): M.tower(simp(c.r[k],.5),0,122,fl=3.2*1,sp=.45,bay=6,fin=.25,cg='#66808d',cs='#d9dbd6',cf='#e6e7e2',rk=dict(plant=(.5,6)))
@model('gz_gmb_chamber','广商中心','Guangdong Business Center',['0a7f7d44'],q=1,src='OSM plot outline; 375.5 m, 60 F, SOM: offset core, mega-braced steel exoskeleton on three faces, 22 m high lobby',view=330)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); t=t-90 if t>45 else t; H=375.5; T_=lambda p:rot(np.asarray(p,float),t)+ce
    M.prism(T_(rect(88,84)),0,.6,'#c9c9c3'); w,d=58.,54.; ox=-4.
    body=T_(rect(w,d,ox,0)); core=T_(rect(15,40,ox+w/2+7,0))
    M.prism(T_(rect(w-14,d-14,ox,0)),0,22,'#88a3ae',GLASS); M.facade(body,22,352,fl=4.55*1,sp=.2,bay=0,cg='#6e94a8',cs='#c4d0d4',jit=.05,mech=[(118,124),(228,234)]); M.cap(body,22,'#c9d0d2',down=True)
    M.facade(core,0,360,fl=9.1,sp=.12,bay=3.7,fin=.35,cg='#7a8d97',cs='#c7cccd',cf='#d8dcdc'); M.cap(core,360,'#aeb4b5')
    M.facade(body,352,H,fl=8,sp=.06,bay=4,fin=.2,cg='#9db9c4',cs='#dfe5e6'); i=T_(rect(w-3,d-3,ox,0)); M.poly(Polygon(body).difference(Polygon(i)),H,'#eceeee'); M.skin(np.stack([np.c_[i,np.full(4,z)] for z in (354,H)]),'#93a7b0',GLASS,flip=True); M.cap(i,354,'#a5acae')
    # exoskeleton: X braces over five 66 m modules on west, south, north faces
    g=1.6; X0,X1,Y0,Y1=ox-w/2-g,ox+w/2+g,-d/2-g,d/2+g; mod=np.linspace(0,352,6); W='#f1f2f0'
    for A_,B_ in (((X0,Y0),(X1,Y0)),((X0,Y1),(X0,Y0)),((X1,Y1),(X0,Y1))):
        A_,B_=T_(A_),T_(B_)
        for z0,z1 in zip(mod[:-1],mod[1:]): 
            M.tube([*A_,z0],[*B_,z1],.95,W,METAL,4); M.tube([*B_,z0],[*A_,z1],.95,W,METAL,4)
        for z in mod[1:]: M.tube([*A_,z],[*B_,z],.7,W,METAL,4)
    for p in ((X0,Y0),(X1,Y0),(X0,Y1),(X1,Y1)): M.tube([*T_(p),0],[*T_(p),356],1.1,W,METAL,6)
@model('gz_star_river_center','星河湾中心','Guangzhou Star River Center',['66c44e6c'],q=1,src='OSM footprint; 259.5 m, SOM: parabolic taper, pleated facade',height=259.5,view=10)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); H=259.5; n=96; base=superell(27.5,26.5,6,n); base=resample(base,n); al=np.arctan2(base[:,1],base[:,0]); pl=np.where(np.arange(n)%2==0,1.,.957)
    nf=58; P=[];C=[];Mx=[]
    for i in range(nf):
        for e in (0,.76):
            z=H*(i+e)/nf; s=1-.36*(z/H)**2.1; P.append(np.c_[rot(base*s*pl[:,None],t)+ce,np.full(n,z)]); g=rgb('#6f8fa0') if e==0 else rgb('#dadcd8'); C.append(np.where((np.arange(n)%2==0)[:,None],g,rgb('#e4e5e1') if e==0 else g)); Mx.append(np.where(np.arange(n)%2==0,1 if e==0 else 0,0))
    s=.64; P.append(np.c_[rot(base*s*pl[:,None],t)+ce,np.full(n,H)]); M.skin(np.array(P),np.array(C),np.array(Mx)); M.cap(P[-1],H-.01,'#b3b9ba'); M.prism(rot(superell(9,9,5,20),t)+ce,H-.5,H+0.2,'#c9cdcd')
@model('gz_trendy_hq','赫基国际大厦','Trendy International Tower',['d32a6d31'],q=1,src='OSM footprint; 193 m, 39 F; gmp, facade of woven steel tubes',view=10)
def f(M,c):
    r=simp(c.r[0],.6); ce=np.array(Polygon(r).centroid.coords[0]); H=193; M.facade(r,0,H-6,fl=4.8,sp=.22,bay=0,cg='#4c5f69',cs='#7f8b90',jit=.05); M.roof(r,H-6,plant=(.5,6))
    b=np.array(Polygon(r).buffer(1.1).exterior.coords); b=resample(b,24); z=np.arange(4,H,13.6)
    for k in range(len(z)-1):
        for j in range(24):
            o=(k%2)*.5; p=lambda u,zz:[*(b[int(np.floor(u))%24]*(1-u%1)+b[(int(np.floor(u))+1)%24]*(u%1)),zz]
            for d in (-.5,.5): M.tube(p(j+o,z[k]),p(j+o+d,z[k+1]),.42,'#d9dcdc',METAL,3)
    for zz in z[::2]: M.pipe(np.c_[b,np.full(24,zz)],.4,'#e3e5e4',METAL,3,closed=True)
@model('gz_circle','广州圆大厦','Guangzhou Circle',['4e58eb48'],q=1,src='OSM parts; 138 m, 33 F, 50 m wide circular void, gold panels (Joseph di Pasquale)',view=300)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); R=73.; zc=R-7.9; ri=23.5; hw=15.; T_=lambda p:np.c_[rot(p[:,:2],t)+ce,p[:,2]]; n=96; th=np.arange(n)*2*np.pi/n
    gold='#c89a3e'; 
    def ring(r,y): return np.c_[r*np.cos(th),np.full(n,y),zc+r*np.sin(th)]
    cl=lambda P:np.c_[P[:,:2],np.maximum(P[:,2],0)]
    # two gold discs + set back glass drum
    for y0,y1 in ((-hw,-hw+6),(hw-6,hw)):
        for (r,yA,yB,fl) in ((R,y0,y1,False),(ri,y0,y1,True)): M.skin(np.stack([T_(cl(ring(r,yB))),T_(cl(ring(r,yA)))]),gold if r==R else '#d8b05a',METAL,flip=fl)
        for y,fl in ((y0,True),(y1,False)): 
            rr=np.linspace(ri,R,6); C=np.zeros((5,n,3)); C[:]=rgb(gold); C[::2]=rgb('#b98a33'); C[:,::12]=rgb('#8f6a2a'); C[2]=np.where((np.arange(n)%2==0)[:,None],rgb('#5f7480'),rgb('#caa04a')); M.skin(np.stack([T_(cl(ring(q,y))) for q in rr]),C,METAL,flip=fl)
    for r,fl in ((R-5,False),(ri+3,True)): M.skin(np.stack([T_(cl(ring(r,hw-6))),T_(cl(ring(r,-hw+6)))]),np.where((np.arange(n)%2==0)[:,None],rgb('#5b7887'),rgb('#7d95a0'))[None],GLASS,flip=fl)
    for k in range(3): 
        for s in (-1,1): p=T_(np.array([[s*(30+k*12),0,0]]))[0]; M.box(p[0],p[1],8,26,0,10,'#a8864a',t)
