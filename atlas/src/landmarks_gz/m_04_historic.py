"""Historic Guangzhou: halls, pagodas, cathedral, clan academy, Shamian, classic hotels, TV masts"""
from kit import *
RED='#a8432f'; WALL='#e8dcc0'; WHT='#ebe7dc'
def pagoda(M,R,fl,H,n=8,cx=0,cy=0,a=22.5,wall='#e9e2d2',roofc='#4f7a5a',col=RED,taper=.62,base=2.,finial=.13,z=0,win='#4a4036',rail=True,eave=1.25,hb=None):
    """storeyed octagonal pagoda"""
    hs=np.linspace(1.12,.86,fl); hs=hs/hs.sum()*(H*(1-finial)-base); M.prism(ellipse(R*1.45,R*1.45,n,cx,cy,a),z,z+base,'#c9c3b4'); zz=z+base
    for k in range(fl):
        r=R*(1-(1-taper)*k/max(1,fl-1)); h=hs[k]; p=ellipse(r,r,n,cx,cy,a); q=np.vstack([p,p[:1]]); pts=[];cc=[]
        for A_,B_ in zip(q[:-1],q[1:]):
            for u,c_ in ((0,col),(.08,wall),(.36,win),(.64,wall),(.92,col)): pts.append(A_+(B_-A_)*u); cc.append(rgb(c_))
        pts=np.array(pts); cc=np.array(cc); w=np.where((np.arange(len(pts))%5==2)[:,None],rgb(wall),cc); M.skin(np.stack([np.c_[pts,np.full(len(pts),v)] for v in (zz,zz+h*.18,zz+h*.62,zz+h)]),np.stack([w,cc,w]))
        e=ellipse(r*eave+.4,r*eave+.4,n*2,cx,cy,a); up=np.where(np.arange(2*n)%2==0,.35*r*.18,0); 
        inn=ellipse(r*1.0,r*1.0,n*2,cx,cy,a)*1.0; 
        M.skin(np.stack([np.c_[e,zz+h*.80+up],np.c_[inn,np.full(2*n,zz+h*1.02)]]),roofc); M.cap(e,zz+h*.80+up,'#7a4a38',down=True)
        if rail and k: rr=ellipse(r*1.17,r*1.17,n,cx,cy,a); P=np.stack([np.c_[rr,np.full(n,zz-.15)],np.c_[rr,np.full(n,zz+min(1.1,h*.2))]]); M.skin(P,col); M.skin(P*[.995,.995,1]+[cx*.005,cy*.005,0],col,flip=True); M.cap(rr,zz-.1,'#b9a58a')
        zz+=h
    r=R*taper; ht=H*finial; M.revolve([(r*1.25,zz-.3),(r*.7,zz+ht*.12),(r*.25,zz+ht*.3),(r*.16,zz+ht*.36)],roofc,0,n,cx,cy,a=a)
    M.revolve([(r*.26,zz+ht*.34),(r*.30,zz+ht*.44),(r*.1,zz+ht*.5),(r*.22,zz+ht*.58),(r*.08,zz+ht*.66),(r*.15,zz+ht*.74),(0.03,zz+ht)],'#c9a24a',METAL,8,cx,cy)
def hall(M,w,d,h,rh,style='xieshan',cx=0,cy=0,a=0,z=0,wall='#e9dcc0',roofc='#5d7f5a',col=RED,eave=2.,bays=5,plinth=1.2,double=False,cr='#c8b887',gable='#b04a3a'):
    M.box(cx,cy,w+eave*2.2,d+eave*2.2,z,z+plinth,'#cfcabd',a,0,'#d6d1c4'); z+=plinth; r=rect(w,d,cx,cy,a); M.facade(r,z,z+h,fl=h,sp=0,bay=w/bays,fin=.16,cg=wall,cf=col,mg=0,mf=0,jit=.02); 
    M.facade(rect(w*.96,d*1.01,cx,cy,a),z,z+h*.8,fl=h*.8,sp=0,bay=w/bays,fin=.3,cg='#5b3a2c',cf=col,mg=0,mf=0,jit=.03) if False else None
    if double:
        M.hip(w+eave*2,d+eave*2,z+h,rh*.55,roofc,cx=cx,cy=cy,a=a,style='wudian',ridge=w*.75,cr=cr); hh=h+rh*.28; M.box(cx,cy,w*.8,d*.72,z+h,z+hh+h*.45,col,a); M.hip(w*.8+eave*2,d*.72+eave*2,z+hh+h*.45,rh,roofc,cx=cx,cy=cy,a=a,style=style,cr=cr,gable=gable); return z+hh+h*.45+rh
    M.hip(w+eave*2,d+eave*2,z+h,rh,roofc,cx=cx,cy=cy,a=a,style=style,cr=cr,gable=gable); return z+h+rh

@model('gz_sys_memorial_hall','中山纪念堂','Sun Yat-sen Memorial Hall',['a9242be1'],q=1,src='OSM footprint; 1931, Lu Yanzhi; octagonal hall, blue glazed tiles, height 58 m incl. finial',height=58,view=-3)
def f(M,c):
    t=-3.5; B='#2f6fa8'; cr='#2a5c8c'
    def R(p): return rot(np.asarray(p,float),t)
    M.prism(R(rect(84,92)),0,1.5,'#cfcabc',0,'#d8d3c5')
    M.prism(R(rect(63,42)),1.5,17,WALL); M.facade(R(rect(63,42)),1.5,17,fl=7.7,sp=.25,bay=6,fin=.35,cg='#7d6a55',cs=WALL,cf='#e9dcc0',mg=0); M.facade(R(rect(42,60)),1.5,17,fl=7.7,sp=.25,bay=6,fin=.35,cg='#7d6a55',cs=WALL,cf='#e9dcc0',mg=0)
    M.hip(66,45,17,5.5,B,ridge=40,a=t,style='wudian',cr=cr); M.hip(45,66,17,5.5,B,ridge=1,a=t,style='wudian',cr=cr)
    # porticos: south bigger (double-eave, red columns)
    for k,(ang,w,d,dist,h) in enumerate(((0,42,15,-29.5,14),(180,40,12,-29,13),(90,37,10,-27,13),(270,37,10,-27,13))):
        p=R(rot(np.array([0,dist]),ang)); a=ang+t; M.box(p[0],p[1],w-6,d*.45,1.5,h,'#7a4636',a)
        for x in np.linspace(-w/2+2,w/2-2,8): q=R(rot(np.array([x,dist-d/2+1.6]),ang)); M.tube([*q,1.5],[*q,h],.75,'#a53a2a',0,8)
        M.hip(w+3,d+5,h,4.6,B,ridge=w*.72,cx=p[0],cy=p[1],a=a,style='wudian',cr=cr); M.box(p[0],p[1],w*.8,d*.7,h+1,h+5.6,'#d8b45a',a); M.hip(w*.86,d+2,h+5.4,5.6,B,cx=p[0],cy=p[1],a=a,style='xieshan',cr=cr,gable='#c9a86a')
    oc=lambda r:ellipse(r,r,8,r=t+22.5)
    M.prism(oc(24.5),15,31,WALL); M.facade(oc(24.6),20,30,fl=10,sp=.3,bay=4.6,fin=.5,cg='#80552f',cs='#d8b45a',cf='#b04432',mg=0)
    n=8; prof=[(28.5,30),(23,33.2),(17,37.2),(11,42.2),(5.5,48),(2.2,52.)]; M.skin(np.stack([np.c_[oc(r),np.full(8,z)] for r,z in prof]),B); M.cap(oc(28.5),30,'#7a4a38',down=True)
    for k in range(8): M.pipe([[*oc(r)[k],z+.3] for r,z in prof],.5,cr,0,4)
    M.revolve([(2.4,51.8),(2.7,53),(1.2,54),(1.7,55.3),(.7,56.3),(.05,58)],'#d9b04a',METAL,10)
@model('gz_zhenhai_tower','镇海楼','Zhenhai Tower',['687ef1b9'],q=1,src='OSM footprint; 28 m, 5 storeys, 31x16 m (OSM / museum)',height=28,view=-20)
def f(M,c):
    ce,a,b,t=mrr(c.r[0]); hs=[5.2,4.6,4.2,3.9,3.6]; z=0
    for k,h in enumerate(hs):
        s=1-.045*k; w,d=a*s,b*s*.98; r=rect(w,d,*ce,t); M.facade(r,z,z+h,fl=h,sp=0,bay=w/7,fin=.14,cg='#b4483a' if k<2 else '#a93f30',cf='#8f3226' if k<2 else '#c65a42',mg=0,jit=.02)
        F=rot(rect(w*.9,.5,0,-d/2-.1),t)+ce; M.prism(F,z+h*.2,z+h*.75,'#5d3326' if k else '#7a4636')
        if k<4: M.hip(w+3.4,d+3.4,z+h-.5,1.7,'#5a7f5f',ridge=w-d*.2,cx=ce[0],cy=ce[1],a=t,style='wudian',cr='#7fa07c',lift=.12); r2=rect(w*.955,d*.955,*ce,t); M.prism(r2,z+h-1,z+h+1.3,'#a93f30')
        z+=h
    M.hip(a*.82+4,b*.82+4,z-.2,5.6,'#5a7f5f',cx=ce[0],cy=ce[1],a=t,style='xieshan',cr='#c65a42',gable='#b4483a')
    M.box(ce[0],ce[1],a+16,b+14,-.4,.3,'#c9c4b6',t)
@model('gz_six_banyan_pagoda','六榕寺花塔','Flower Pagoda, Temple of the Six Banyan Trees',['68702548'],q=1,src='OSM footprint; 57.6 m, 9 visible storeys (17 inside), octagonal, 1097',height=57.6,view=0)
def f(M,c): pagoda(M,6.6,9,57.6,wall='#efe9dc',roofc='#6d7f63',col='#a8432f',taper=.70,base=1.6,finial=.15,a=8,eave=1.28)
@model('gz_six_banyan_temple','六榕寺','Temple of the Six Banyan Trees',['228e9608','14a65df9','0585a4b6','df37481d'],q=2,src='OSM footprints',view=0)
def f(M,c):
    for r,h,rh in zip(c.r,(6.5,6,5.5,4),(5.5,4.5,4.5,2.6)): ce,a,b,t=mrr(r); hall(M,a*.86,b*.82,h,rh,cx=ce[0],cy=ce[1],a=t,roofc='#7b8f72',eave=1.4)
@model('gz_pazhou_pagoda','琶洲塔','Pazhou Pagoda',['9b12050c'],q=1,src='OSM footprint; 59 m (OSM), 1600, 9 storeys octagonal brick',height=59,view=0)
def f(M,c): pagoda(M,6.6,9,59,wall='#e6d9c4',roofc='#8f6a4a',col='#b0573e',taper=.58,base=1.8,finial=.14,eave=1.18,rail=False)
@model('gz_lotus_pagoda','莲花塔','Lotus Hill Pagoda',['60d0810f'],q=1,src='OSM footprint; 49.3 m (OSM), 1612, 9 storeys octagonal',height=49.3,view=0)
def f(M,c): pagoda(M,5.8,9,49.3,wall='#ece4d3',roofc='#5f7f62',col='#b0573e',taper=.62,base=1.4,finial=.13,eave=1.2,rail=False)
@model('gz_chen_clan','陈家祠（陈氏书院）','Chen Clan Academy',['518b9590','613935dc','6638eb30','c8dc826c','a9fb270d'],q=1,src='OSM footprints of the three rows and two side wings; 1894, nine halls and six courtyards, ceramic, brick, stone and wood carving (web search extracts); split of each row into three halls, heights and gable form estimated',view=-12)
def f(M,c):
    import lingnan as L
    fr=[]
    for k,r in enumerate(c.r[:3]):
        ce,a,b,t=mrr(r); t=t-180 if t>90 else t; fr.append((ce,a,b,t)); u=rot(np.array([1.,0]),t)
        for x,w in((-.345,.27),(0,.36),(.345,.27)):
            W=w*a-2.6; mid=x==0; o=Mesh(200+k*10+int(x*3)); h=(6.6 if k==1 else 6.0) if mid else 5.4
            L.hall(o,W,b-2.6,h,(4.4 if k==1 else 3.9) if mid else 3.5,'ying',L.GREY,bays=5 if mid else 3,pl=.9 if k==1 else .7,front='brick' if k==0 else 'open',back='none' if k==0 else 'wall',br=False,ridge_h=(2.2 if k==0 else 1.9) if mid else 1.7,dpt=2.6,doors=[(0,2.8,4.2,False)] if k==0 else None,pad=.4)
            L.put(M,o,ce+u*x*a,t)
        for x in(-.185,.185): p=ce+u*x*a; M.box(p[0],p[1],3.0,b,0,.5,L.STONE,t,0,L.PAVE)                      # lanes between the halls
    for k in(0,1):                                                                                              # six courtyards with covered walks beside the lanes
        (c0,a,b0,t),(c1,_,b1,_)=fr[k],fr[k+1]; v=rot(np.array([0,1.]),t); u=rot(np.array([1.,0]),t); g=np.dot(c1-c0,v)-(b0+b1)/2; m=c0+v*(b0/2+g/2)+u*np.dot(c1-c0,u)*.5
        for x,w in((-.345,.27),(0,.36),(.345,.27)): L.paving(M,rect(w*a-1.,g-.4,0,0,t)+m+u*x*a,.3,1.8,.9,t)
        for x in(-.185,.185):
            o=Mesh(260+k); n=max(2,int(g/3.)); o.box(0,0,3.0,g,0,.5,L.STONE,0,0,L.PAVE); [L.column(o,s*1.2,y,.5,3.9,'#4c5650',.09) for s in(-1,1) for y in np.linspace(-g/2+.5,g/2-.5,n+1)]; L.roof(o,g,3.6,3.9,1.0,'ying',L.GREY,rh=.5,ends=False,k=2,under='#5a4a3e') if 0 else None
            q=Mesh(261); L.roof(q,g,3.6,3.9,1.0,'ying',L.GREY,rh=.5,ends=False,k=2,under='#5a4a3e'); o.inst(q,0,0,0,90); L.put(M,o,m+u*x*a,t)
    for r in c.r[3:]:
        ce,a,b,t=mrr(r); o=Mesh(280); s=1 if np.dot(rot(np.array([0,-1.]),t),fr[1][0]-ce)>0 else -1
        L.hall(o,a-1.,b-1.2,4.6,2.4,'ying',L.GREY,bays=15,pl=.4,front='brick',br=False,ridge_h=.9,dpt=1.8,pad=.2,glow=.5,doors=[(x,1.4,2.6,False) for x in np.linspace(-.42,.42,8)*a]); L.put(M,o,ce,t if s>0 else t+180)
@model('gz_sacred_heart','石室圣心大教堂','Sacred Heart Cathedral',['0c837417'],q=1,src='OSM footprint + parts; granite, 78.7 m long, twin spires 58.5 m, 1888',height=58.5,view=-12)
def f(M,c):
    t=-6.; G='#b9b6ac'; Gd='#a5a298'; rf='#7d5a49'; X=lambda p:rot(np.asarray(p,float),t)
    def bx(x,y,w,d,z0,z1,cc=G,top=None): p=X([x,y]); M.box(p[0],p[1],w,d,z0,z1,cc,t,0,top)
    W=lambda p,z:np.r_[X(p),z]
    def gable(x0,x1,y0,y1,z,h,cc=rf,wall=G):                   # ridge along y
        xm=(x0+x1)/2; a,b,d,e,r0,r1=W([x0,y0],z),W([x1,y0],z),W([x1,y1],z),W([x0,y1],z),W([xm,y0],z+h),W([xm,y1],z+h); M.add([b,d,r1,r0],[[0,1,2],[0,2,3]],cc); M.add([e,a,r0,r1],[[0,1,2],[0,2,3]],cc); M.add([a,b,r0],[[0,1,2]],wall); M.add([d,e,r1],[[0,1,2]],wall)
    # nave 28 m to the ridge, aisles, transept, apse
    M.facade(X(rect(13,58,0,4)),0,18,fl=18,sp=0,bay=6,fin=.55,cg='#4b5560',cf=G,mg=GLASS); gable(-6.9,6.9,-26,33,18,10.2)
    for s in (-1,1):
        M.facade(X(rect(9.5,50,s*11,3)),0,9,fl=9,sp=0,bay=6,fin=.55,cg='#4b5560',cf=Gd); P=[W([s*6.3,-22],14),W([s*6.3,28],14),W([s*16,28],9),W([s*16,-22],9)]; M.add(P,[[0,2,1],[0,3,2]] if s>0 else [[0,1,2],[0,2,3]],rf)
        for y in np.arange(-19,29,6):                          # flying buttresses with pinnacles
            bx(s*16.2,y,1.6,1.3,0,14.5,Gd); p=X([s*16.2,y]); M.revolve([(.9,14.5),(.05,19)],G,0,4,*p,a=t+45); M.tube(W([s*15.8,y],13.),W([s*6.6,y],18.),.45,G,0,4)
    M.facade(X(rect(35,11,0,10.8)),0,18,fl=18,sp=0,bay=5.5,fin=.55,cg='#4b5560',cf=G)
    a_=[]; y0,y1=5,16.6
    for s in (1,): 
        ym=(y0+y1)/2; p=[W([-17.6,y0],18),W([17.6,y0],18),W([17.6,y1],18),W([-17.6,y1],18),W([-17.6,ym],27.5),W([17.6,ym],27.5)]; M.add(p,[[0,1,5],[0,5,4],[2,3,4],[2,4,5]],rf); M.add(p,[[1,2,5],[3,0,4]],G)
    for s in(-1,1): p=W([s*17.7,(y0+y1)/2],15); 
    ap=[X([7*np.cos(q)*1.0,32+5.5*np.sin(q)]) for q in np.linspace(0,np.pi,9)]; M.prism(np.array(ap),0,16,G); zz=np.array(ap); M.skin(np.stack([np.c_[zz,np.full(9,16)],np.c_[np.tile(X([0,32]),(9,1)),np.full(9,24)]]),rf,closed=False)
    amb=[X([14*np.cos(q),30+8.5*np.sin(q)]) for q in np.linspace(0,np.pi,11)]; M.prism(np.array(amb),0,8.5,Gd,0,rf)
    # west front (faces south): towers 11 m wide, spires
    for s in (-1,1):
        x,y=s*9.6,-29.5; bx(x,y,9.6,9.4,0,33,G,Gd)
        for zz0,zz1 in ((13,21),(23.5,31.5)):
            for q in (-2,2): bx(x+q,y-4.75,1.9,.25,zz0,zz1,'#39424a'); p=X([x+s*4.85,y+q]); M.box(p[0],p[1],.25,1.9,zz0,zz1,'#39424a',t); p=X([x-s*4.85,y+q]); M.box(p[0],p[1],.25,1.9,max(zz0,21),zz1,'#39424a',t)
        for a in (-1,1):
            for b in (-1,1): p=X([x+a*4.3,y+b*4.2]); M.revolve([(1.1,28),(1.1,35.5),(.05,42)],G,0,4,*p,a=t+45)
        p=X([x,y]); M.revolve([(5.0,33),(4.3,38),(.35,57.),(.05,58.5)],G,0,8,*p,a=t+22.5); 
        for k in range(4): q=rot(np.array([3.9,0]),t+90*k)+p; M.box(q[0],q[1],1.8,1.8,34,39.5,G,t+90*k); M.revolve([(1.4,39.5),(.05,43)],G,0,4,*q,a=t+45)
    bx(0,-29,10,8,0,22,G); gable(-5.6,5.6,-33.2,-25,22,6.5)
    p=X([0,-33.35]); R=[np.r_[rot(np.array([3.4*np.cos(q),0]),t)+p,17.2+3.4*np.sin(q)] for q in np.linspace(0,2*np.pi,20,endpoint=False)]; M.add(R,[[0,i,i+1] for i in range(1,19)],'#5b6f86',GLASS); 
    for q in np.linspace(0,np.pi,6,endpoint=False): d=3.4*np.array([np.cos(q),np.sin(q)]); e=rot(np.array([d[0],-.12]),t); e2=rot(np.array([-d[0],-.12]),t); M.tube(np.r_[p+e,17.2+d[1]],np.r_[p+e2,17.2-d[1]],.16,G,0,3)
    for x,w,h in ((0,4.6,9),(-9.6,3.6,7.5),(9.6,3.6,7.5)): bx(x,-34.35 if x else -33.2,w,.4,0,h,'#4a3a30'); 
@model('gz_aiqun_hotel','爱群大厦','Aiqun Hotel',['f2c2c61a','bafeb769','0bd7d9fa','000fecd8'],q=1,src='OSM footprints; 1937, 15 F, 64 m (OSM 65); 1960s wing with revolving restaurant 72 m',height=72,view=20)
def f(M,c):
    w=dict(fl=4.2,sp=.18,bay=3.,fin=.5,cg='#6a7680',cs='#d3cdbd',cf='#ece6d6',mg=GLASS)
    r=fillet(simp(c.r[0],1.),[1.5]*len(simp(c.r[0],1.)),2); M.facade(r,0,52,base=5,**w); ce=np.array(Polygon(r).centroid.coords[0]); M.roof(simp(r,.2),52,plant=None,pc='#ece6d6')
    for s,z0,z1 in ((.80,52,57),(.55,57,61.5),(.32,61.5,65)): M.tower(ce+(r-ce)*s,z0-1,z1,rk=dict(plant=None,pc='#ece6d6'),**w)
    M.revolve([(.6,65),(.3,71)],'#d8d4c8',0,6,*ce)
    for i in (1,2): M.tower(simp(c.r[i],.3),0,60,fl=3.6,sp=.35,bay=4,fin=.2,cg='#657985',cs='#e4e0d2',cf='#ece8dc',rk=dict(plant=(.4,4)))
    ce=np.array(Polygon(c.r[3]).centroid.coords[0]); M.prism(ellipse(8,8,24,*ce),58,64,'#d8d4c6'); M.revolve([(10,64),(10.8,65),(10.8,69),(10,70.2)],np.array([rgb('#e6e2d6'),rgb('#5f7d8c'),rgb('#e6e2d6')]),np.array([0,1,0]),24,*ce); M.cap(ellipse(10,10,24,*ce),70.2,'#c9c5b8'); M.prism(ellipse(3,3,12,*ce),70.2,72,'#d8d4c6')
@model('gz_white_swan','白天鹅宾馆','White Swan Hotel',['25d1cdd8','1a3a9aec'],q=1,src='OSM footprints; 1983, c. 100 m / 28 F (OSM tower 90 m), She Junnan & Mo Bozhi',height=98,view=10)
def f(M,c):
    pr=simp(c.r[0],2.); M.tower(pr,0,13,fl=4.3,sp=.45,bay=8,fin=.2,cg='#6d8590',cs='#ebe9e2',cf='#f0eee8',rk=dict(plant=None,c='#c9ccc6'))
    r=ccw(np.array(c.g[1].exterior.coords)); ce=np.array(Polygon(r).centroid.coords[0]); H=90; n=26; hf=(H-13)/n
    # white slab: every room bay is a triangular balcony -> saw-tooth facade
    q=[]; R=np.vstack([r,r[:1]])
    for A_,B_ in zip(R[:-1],R[1:]):
        L=np.hypot(*(B_-A_)); 
        if L<14: q.append(A_); continue
        m=max(2,round(L/4.2)); u=(B_-A_)/L; N=np.array([u[1],-u[0]])
        for k in range(m): q+=[A_+u*L*k/m,A_+u*L*(k+.72)/m+N*1.5]
    q=np.array(q); M.facade(q,13,H,fl=hf,sp=.42,bay=0,cg='#6f7f88',cs='#f4f3ee',jit=.04,ms=0); M.cap(q,H,'#dcdcd6'); M.tower(ce+(r-ce)*.62,H-.2,H+6,fl=6,sp=.4,cg='#8a979d',cs='#f2f1ec',rk=dict(plant=(.4,2)))
@model('gz_garden_hotel','花园酒店','Garden Hotel',['f2b22c44','4e2cd3cc'],q=1,src='OSM footprints; 1985, 107 m / 30 F Y-shaped tower with revolving restaurant (S. Smith)',height=112,view=10)
def f(M,c):
    r=c.r[0]; M.tower(r,0,14,fl=4.6,sp=.45,bay=7,fin=.25,cg='#6d8590',cs='#dcd8cc',cf='#e8e4d8',rk=dict(plant=None,c='#c1c3bb')); M.tower(simp(c.r[1],1.5),0,9,fl=4.5,sp=.5,bay=0,cg='#7c97a3',cs='#dcd8cc',rk=dict(plant=None))
    ce=np.array([4.,-1.]); arms=[Polygon(rot(np.array([[0,-9],[62,-9],[62,9],[0,9]],float),a)+ce) for a in (148,30,270)]; hub=Polygon(ellipse(17,17,24,*ce)); g=unary_union([arms[0].buffer(0),arms[1],arms[2],hub]); g=g.intersection(Polygon(r).buffer(12)); y=ccw(np.array(g.simplify(.3).exterior.coords))
    M.facade(y,13,100,fl=3.3,sp=.4,bay=0,cg='#6f7f88',cs='#efece2',jit=.03) ; M.roof(simp(y,.2),100,plant=None,pc='#efece2')
    M.prism(ellipse(9,9,24,*ce),98,103,'#e4e0d4'); M.revolve([(13,103),(14.2,104.2),(14.2,107.5),(12.5,109)],np.array([rgb('#efece2'),rgb('#5f7d8c'),rgb('#efece2')]),np.array([0,1,0]),28,*ce); M.cap(ellipse(12.5,12.5,28,*ce),109,'#cfcdc4'); M.prism(ellipse(4,4,12,*ce),109,112,'#d8d4c6')
def lattice(M,w0,H,hs,ws,cx=0,cy=0,a=0,red=('#c8402f','#efefec'),plat=(),mast=None,t=.45,n=14):
    zz=np.r_[np.linspace(0,hs[-1]**.8,n+1)**(1/.8)]; W=np.interp(zz,hs,ws); C=lambda k:np.c_[rot(rect(W[k],W[k]),a)+[cx,cy],np.full(4,zz[k])]
    for k in range(n):
        A_,B_=C(k),C(k+1); cc=red[(k*6//n)%2]; r=np.interp(zz[k],[0,hs[-1]],[t*1.6,t*.55])
        for i in range(4):
            j=(i+1)%4; M.tube(A_[i],B_[i],r,cc,METAL,4); M.tube(A_[i],B_[j],r*.55,cc,METAL,3); M.tube(A_[j],B_[i],r*.55,cc,METAL,3); M.tube(B_[i],B_[j],r*.6,cc,METAL,3)
    for z,s in plat: M.prism(rect(s,s,cx,cy,a),z,z+3.2,'#dfe2e2',0,'#b9bfc1',0,True)
    z0=hs[-1]
    if mast:
        k=0; seg=np.linspace(z0,H,7)
        for u,v in zip(seg[:-1],seg[1:]): M.revolve([(mast*(1-.75*(u-z0)/(H-z0)),u),(mast*(1-.75*(v-z0)/(H-z0)),v)],red[k%2],METAL,6,cx,cy,cap=True); k+=1
@model('gz_tv_tower_guangzhou','广州电视塔（越秀山）','Guangzhou TV Tower, Yuexiu Hill',['dbc35712'],q=1,src='OSM footprint and height tag',height=250,view=15)
def f(M,c): lattice(M,30,250,[0,40,95,150,185],[29,18,10,5.5,3.4],a=43,plat=((95,15),(138,10)),mast=1.4)
@model('gz_tv_tower_guangdong','广东电视塔（越秀山）','Guangdong TV Tower, Yuexiu Hill',['42664932'],q=1,src='OSM footprint and height tag',height=200,view=15)
def f(M,c):
    r=simp(c.r[0],.5); M.tower(r,0,9,fl=4.5,sp=.4,bay=6,fin=.25,cg='#6d8590',cs='#dcdad0',rk=dict(plant=None)); lattice(M,30,200,[0,35,80,125,150],[30,19,10.5,5.6,3.6],a=0,plat=((78,14),(112,9)),mast=1.3)
@model('gz_five_rams','五羊石像','Five Rams Sculpture',lon=113.25772,lat=23.14068,q=2,src='1960, 11 m granite; position from Overture places',height=11,view=30)
def f(M,c):
    G='#b5ada0'; rg=M.rng; M.revolve([(5.2,0),(4.8,1.6),(4.2,3.4),(3.,5.2),(1.6,6.6),(.2,7.2)],G,0,9)
    def ram(x,y,z,k,a,nk=1.):
        o=Mesh(); o.ball(0,0,2.1,1.,G,0,8,6,1.); o.ball(1.,0,2.2,.85,G,0,8,6); o.tube([1.3,0,2.3],[2.1,0,3.7*nk],.5,G,0,6,.35); o.ball(2.3,0,3.8*nk,.5,G,0,6,5); 
        for s in(-1,1): o.pipe([[2.2,s*.3,4.1*nk],[1.7,s*.6,4.8*nk],[1.1,s*.7,4.5*nk]],.17,'#a39b8e',0,4)
        for u in(-.7,1.2):
            for s in(-.45,.45): o.tube([u,s,1.8],[u+.1,s,0],.22,G,0,4)
        M.inst(o,x,y,z,a,k)
    ram(-.5,0,6.0,1.05,20,1.); ram(3.3,-1.8,2.3,.75,-60); ram(-3.3,-1.7,2.2,.75,200); ram(1.6,-3.4,1.4,.6,-100); ram(-1.,-3.6,1.2,.55,-20)
@model('gz_nansha_tin_hau','南沙天后宫','Nansha Tin Hau Palace',lon=113.61480,lat=22.76110,q=2,src='OSM temple precinct and plaza polygons; 1996, axis from the sea plaza up the hill; building positions along the axis estimated; pagoda 45 m, statue 14.5 m',view=-25)
def f(M,c):
    pl=c.ll([113.61489,113.61636],[22.76012,22.76043]); A0=c.ll([113.61542],[22.76028])[0]; d=rot(np.array([0,1.]),25.); L=lambda s,x=0:A0+d*s+np.array([d[1],-d[0]])*x; a=25.
    M.revolve([(4.5,0),(4.5,4),(4,4.5)],'#d6d2c6',0,12,*L(0),cap=True); M.revolve([(1.9,4.5),(2.1,8),(1.7,13),(.9,16),(1.1,17),(.3,19)],'#e9e7df',0,10,*L(0))
    R='#c08a3a'; z=0
    for k,(s,w,dd,h,rh) in enumerate(((58,24,9,7,4.5),(92,26,13,8,5.5),(132,34,20,10,8.),(166,28,14,8.5,6))):
        z=k*4.; M.box(*L(s+8),84-k*6,34,-3,z,'#c9c2b2',a,0,'#d2ccbd'); hall(M,w,dd,h,rh,'xieshan',*L(s),a=a,z=z,roofc=R,cr='#d9a94a',double=k>=2,eave=2)
        for x in (-32+k*2,32-k*2): hall(M,24,8,5,3.2,'yingshan',*L(s+8,x),a=a+90,z=z,roofc=R,cr='#d9a94a',eave=1.)
        for x in (-22,22): hall(M,7,7,6,4,'zan',*L(s-3,x),a=a,z=z,roofc=R,cr='#d9a94a',eave=1.,bays=3) if k in(0,1) else None
    p=L(205); M.box(*p,26,26,-6,18,'#c9c2b2',a); pagoda(M,7.2,8,45,cx=p[0],cy=p[1],z=18,wall='#efe6d2',roofc=R,col='#b03a2a',taper=.72,eave=1.35)
def _shamian():
    c=duckdb.connect(); w="bbox.xmin>113.2345 and bbox.xmax<113.2437 and bbox.ymin>23.1071 and bbox.ymax<23.1112"
    R=c.execute(f"select id,names.primary,num_floors,geometry from read_parquet('{A}/data/raw/ov_building.parquet') where {w}").fetchall(); return [r for r in R if r[0][:8] not in ('25d1cdd8','1a3a9aec','ca9a1811','00e554b2','59ecaac3')]
@model('gz_shamian','沙面历史建筑群','Shamian Island historic quarter',lon=113.2395,lat=23.1095,q=2,src='OSM/Overture footprints on the island; storeys tagged where known, else 3; colonial facades and hipped roofs by rule',view=5)
def f(M,c):
    ids=[]; pal=['#e8d9b0','#efe6d2','#d9b48a','#e3c9b0','#cfd6cf','#e9d3a4','#dcc7b8','#f0ead9']; rf=['#9a6a52','#8f7a68','#a5735a','#7f7a72']; rg=M.rng
    isl=Polygon(ll_ring([(113.2347,23.1092),(113.2349,23.1112),(113.2435,23.1112),(113.2437,23.1095),(113.2420,23.1077),(113.2372,23.1077)]))
    for i,nm,fl,g in _shamian():
        g=shapely.transform(wkb.loads(bytes(g)),lambda p:np.c_[ll2xy(p[:,0],p[:,1])]); 
        if g.geom_type!='Polygon' or not isl.contains(g.centroid) or g.area<45: continue
        ids.append(i); g=shapely.transform(g,lambda q:q-c.o).simplify(.4); r=ccw(np.array(g.exterior.coords)); n=fl if fl and fl<14 else 3; h=n*4.2 if g.area>150 else 4.; cc=pal[rg.integers(len(pal))]; ce,a,b,t=mrr(r)
        M.skin(np.stack([np.c_[r,np.full(len(r),z)] for z in (0,3.6,4.2,h)]),np.array([rgb(cc)*.93,rgb('#f1ece0'),rgb(cc)]),np.array([6,0,6])); k=off(r,.5); M.prism(k if k is not None else r,h,h+.7,'#f3efe4')
        if g.area/(a*b)>.86 and a<45 and rg.random()<.75: M.hip(a+.6,b+.6,h+.7,min(4.,b*.22),rf[rg.integers(4)],cx=ce[0],cy=ce[1],a=t,sag=0,lift=0,k=1,n=1,style='wudian')
        elif g.area>120: M.roof(r,h+1.2,par=.9,plant=(.3,2.2),c='#b9a593',pc=cc)
    c.full=ids
    for lo,la in ((113.2412,23.10975),): pass
    # French chapel (Our Lady of Lourdes) spire and avenue trees along the three-row central garden
    for x in np.linspace(113.2355,113.2430,44):
        for la in (23.10965,23.10995): p=c.ll([x],[la])[0]+rg.normal(0,1.5,2); M.tree(p[0],p[1],rg.uniform(11,16),rg.uniform(5,7),c='#4c7440')
def ll_ring(p): p=np.array(p); return np.c_[ll2xy(p[:,0],p[:,1])]
