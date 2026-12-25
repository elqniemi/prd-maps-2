"""Zhujiang New Town super-talls + Canton Tower"""
from kit import *
W='#dfe3e4'
@model('gz_canton_tower','广州塔','Canton Tower',['8a3ca89e'],q=1,src='Overture/OSM parts; ellipses 60x80 m / 40.5x54 m turned 45deg, 24 columns, 46 rings, 454 m + mast 600 m (Arup/IBA papers)',view=75)
def f(M,c):
    # bottom ellipse major axis at 139deg (E ccw), top at 94deg, columns run clockwise by 135deg in total
    n=24; H=454.; tt=np.arange(n)*2*np.pi/n
    def E(a,b,ang,t): return rot(np.c_[a*np.cos(t),b*np.sin(t)],ang)
    def pt(t,z,k=1.): 
        s=(np.asarray(z,float)+10)/(450+10); p=E(38.8*k,29.3*k,139,t); q=E(26.6*k,20.0*k,94,t-np.pi/2); return p+(q-p)*np.reshape(s,(-1,1))
    sd=np.array([np.cos(np.radians(200)),np.sin(np.radians(200))])                     # ring tilt direction (low side ~ river/north-east high)
    tl=lambda z:np.tan(np.radians(15.5))*np.clip(z/60,0,1)
    def ring(zc,k=1.,m=48):
        t=np.arange(m)*2*np.pi/m; z=np.full(m,float(zc))
        for _ in range(4): p=pt(t,z,k); z=zc-(p@sd)*tl(zc)
        return np.c_[p,z]
    ztop=443.
    def col(j,zc):                                                                    # point of column j on ring zc
        z=float(zc)
        for _ in range(6): p=pt(tt[j:j+1],[z])[0]; z=zc-(p@sd)*tl(zc)
        return np.r_[p,z]
    zr=np.r_[0,np.linspace(8,ztop,45)]; J=np.array([[col(j,z) for z in zr] for j in range(n)])
    steel='#e9ebec'; ringc='#d5d9dc'; k0=len(M.E)
    for j in range(n):
        P=np.vstack([J[j,::3],J[j,-1:]]); M.pipe(P,np.interp(P[:,2],[0,450],[1.05,.62]),steel,METAL,6)
    for k in range(1,len(zr)): M.pipe(ring(zr[k]),.42 if k<len(zr)-1 else 1.0,ringc,METAL,4,closed=True)
    for k in range(len(zr)-1):
        for j in range(n): M.tube(J[j,k],J[(j+1)%n,k+1],.36,'#c4cace',METAL,3)
    g0=np.array([1,.42,.45]); g1=np.array([1,.70,.30]); grad=lambda z:g0+(g1-g0)*np.clip((np.asarray(z)-60)/360,0,1)[...,None]   # calm two-tone gradient, waist to top
    M.regrad(k0,lambda c,n,col,m:grad(c[:,2])*.75)
    o8=np.array([[1,0,0],[0,1,0],[-1,0,0],[0,-1,0],[0,0,1],[0,0,-1]],float)*.55; f8=np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4],[1,0,5],[2,1,5],[3,2,5],[0,3,5]])
    k0=len(M.E); N_=J[:,1:].reshape(-1,3); N_=N_*[1,1,1]+np.c_[N_[:,:2]/np.hypot(*N_[:,:2].T)[:,None]*.95,np.zeros(len(N_))]
    M.add((N_[:,None]+o8).reshape(-1,3),(np.arange(len(N_))[:,None,None]*6+f8).reshape(-1,3),'#f3f1ec',LIGHT); M.regrad(k0,lambda c,n,col,m:grad(c[:,2])*6.5)
    M.night=dict(palette='warm rose to amber gradient',description='LED nodes on the 24-column lattice, everyday gradient; core dark',sources='compoundsemiconductor.net 87684; news.ycwb.com 53788477',q=1)
    # core and suspended glass floor blocks
    core=ellipse(8.5,7.,24,r=94); M.prism(core,0,440,'#b9bec2',0)
    def block(z0,z1,k=.90,fl=5.2,cg='#54788f'):
        nz=max(2,int(round((z1-z0)/fl))); L=[];C=[];mm=[]
        for i in range(nz):
            a=z0+(z1-z0)*i/nz; b=z0+(z1-z0)*(i+1)/nz
            for q,cc,gm in ((a,cg,GLASS),(b-1.1,'#d9dcdc',0)): L.append(ring(q,k,40)); C.append(rgb(cc)); mm.append(gm)
        L.append(ring(z1,k,40)); M.skin(np.array(L),np.array(C),np.array(mm)); M.cap(L[-1],L[-1][:,2],'#b8bdbf'); M.cap(L[0],L[0][:,2],'#8d9498',down=True)
    block(8,33,.93,6.2); block(85,121,.88); block(147,168,.86); block(334,355,.84); block(376,439,.90)
    for k in range(60):                                                                # open spiral stair round the core in the waist
        a=np.radians(-k*24); z=168+k*166/60; b=np.radians(-(k+1)*24); M.tube(np.r_[9.3*np.cos(a),9.3*np.sin(a),z],np.r_[9.3*np.cos(b),9.3*np.sin(b),z+166/60],.55,'#aab1b6',0,3)
    # roof deck, bubble tram, mast
    top=ring(ztop+1,.97); M.cap(top,top[:,2],'#9fa6aa'); rr=ring(ztop+3.2,.99,64); M.pipe(rr,.5,'#f4f5f5',METAL,4,closed=True)
    for q in ring(ztop+4.8,.99,16): M.ball(q[0],q[1],q[2],1.7,'#cfe3ec',GLASS,8,5)
    mid=ring(ztop+5,.55,40); up=mid.copy(); up[:,2]=457; M.skin(np.array([mid-[0,0,9],up]),'#7f929c',GLASS); M.cap(up,457,'#c9cdcf')
    M.revolve([(7.5,448),(6.3,462),(5.,474)],'#d9dcde',METAL,12)
    sq=lambda r,z:np.c_[rot(rect(2*r,2*r),20),np.full(4,z)]
    zz=np.linspace(454,517,10); rad=np.interp(zz,[454,517],[4.6,2.3])                  # lattice mast
    for a in range(4):
        M.pipe([sq(r,z)[a] for r,z in zip(rad,zz)],.38,W,METAL,4)
        for i in range(9): M.tube(sq(rad[i],zz[i])[a],sq(rad[i+1],zz[i+1])[(a+1)%4],.22,W,METAL,3); M.tube(sq(rad[i],zz[i])[(a+1)%4],sq(rad[i+1],zz[i+1])[a],.22,W,METAL,3)
    M.revolve([(2.4,454),(1.7,517)],'#aeb4b8',METAL,8)
    for z0,z1,r,cc in ((516.5,520,1.5,'#c8352b'),(520,523.5,1.45,'#f3f3f1'),(523.5,527,1.4,'#c8352b'),(527,530.5,1.35,'#f3f3f1'),(530.5,534,1.3,'#c8352b'),(534,550.5,1.2,'#f3f3f1'),(550.5,567,1.05,'#c8352b'),(567,583.5,.9,'#f3f3f1'),(583.5,600,.7,'#c8352b')): M.revolve([(r,z0),(r*.97,z1)],cc,0,8,cap=True)
    kk=len(M.E)-9; M.regrad(kk,lambda c,n,col,m:np.where(col[:,1:2]>120,[[1.4,1.3,1.2]],[[1.5,.12,.08]]))
    pl=ellipse(52,44,48,r=139); M.prism(pl,0,5.5,'#c7ccca',0,'#d9d6cb'); M.prism(ellipse(43,33,48,r=139),5.5,7.5,'#7f95a0',GLASS,'#d2d0c8')

@model('gz_ifc','广州国际金融中心（西塔）','Guangzhou International Finance Centre',['ebcbae5c'],q=1,src='OSM footprint; 440.2 m, 103 F, diagrid diamonds 54 m high (CTBUH, WilkinsonEyre)',view=20)
def f(M,c):
    b=resample(c.r[0],240); k=np.exp(-.5*(np.arange(-12,13)/6.)**2);k/=k.sum()
    b=np.stack([np.convolve(np.r_[b[-12:,i],b[:,i],b[:12,i]],k,'valid') for i in (0,1)],1); b=resample(b*1.0,90)
    H=440.; s=lambda z:np.interp(z,[0,60,140,220,300,380,440],[.955,1.01,1.03,1.0,.93,.835,.75]); w=lambda p,z:p*s(z)
    M.facade(b,0,424,fl=4.28,maxt=42000,sp=.16,cg='#5f86a0',cs='#93aebd',ms=GLASS,mg=GLASS,jit=.05,warp=w,mech=[(48,54),(130,137),(212,219),(292,299),(368,374)],cm='#4c6675',base=16,cb='#43545f')
    zz=np.linspace(424,440,3); k0=len(M.E); M.skin(np.stack([np.c_[w(b,z),np.full(90,z)] for z in zz]),'#a9c3d0',GLASS); M.regrad(k0,lambda c,n,col,m:np.tile([[1.1,1.15,1.2]],(len(c),1))); M.night=dict(palette='cool white',description='glowing crown',q=2); i=w(b,440)*.975; M.poly(Polygon(w(b,440)).difference(Polygon(i)),440,'#d3dde1'); M.skin(np.stack([np.c_[i,np.full(90,z)] for z in (428,440)]),'#8ba1ad',GLASS,flip=True); M.cap(i,428,'#a7adaf')
    hp=ellipse(12,12,28); M.prism(hp*.7,428,434,'#9aa3a7'); M.prism(hp,434,435.5,'#6f7a7e',0,'#5d7f6b'); M.poly(Polygon(ellipse(9,9,28)).difference(Polygon(ellipse(8,8,28))),435.6,'#f2f2ee')
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(np.vstack([b,b[:1]]),axis=0).T))]; B=np.vstack([b,b[:1]]); per=d[-1]
    def P(u,z): u=(u%1)*per; p=np.array([np.interp(u,d,B[:,0]),np.interp(u,d,B[:,1])]); p=p*s(z); n=p/np.hypot(*p); return np.r_[p+n*.18,z]
    n=15; hz=440/16.3
    for j in range(n):                                                                # two families of straight-ish diagonals, 27 m per half diamond
        for sg in (1,-1):
            pts=[P((j+sg*z/(54.)*.5*1.0)/n,z) for z in np.arange(0,437,9.)]; pts=np.array(pts); T=np.gradient(pts,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=pts*[1,1,0]; N/=np.linalg.norm(N,axis=1)[:,None]; S=np.cross(N,T)*np.interp(pts[:,2],[0,440],[.95,.55])[:,None]
            M.grid(np.stack([pts-S,pts+S],1),'#dde7ec',METAL,flip=True)

@model('gz_ctf','广州周大福金融中心（东塔）','Guangzhou CTF Finance Centre',['6774b05d'],q=1,src='OSM parts; 530 m, 111 F, four angled set-backs (KPF); white terracotta mullions',view=25)
def f(M,c):
    o=np.array([-28.2,-31.4]); wc='#ece9e1'; a0=-2.5
    def sq(w,d,ch,dx=0,dy=0): return rot(chamfer(rect(w,d,dx,dy),ch),a0)+o
    # nested volumes: (w,d,chamfer,dx,dy, top heights of S,E,N,W parapets)
    vols=[(61,61,9,0,0,(292,307,292,307)),(55.5,55.5,8.5,0,0,(400,388,400,388)),(50,50,8,0,0,(476,490,476,490)),(43,43,8,0,0,(530,518,530,518))]; z0=0
    for k,(w,d,ch,dx,dy,tp) in enumerate(vols):
        r=sq(w,d,ch,dx,dy); zb=min(tp)-1; L=k and vols[k-1]; zs=z0
        M.facade(r,zs,zb,fl=4.5,sp=.12,bay=3.,fin=.42,fd=.6,maxt=40000,cg='#70868f',cs='#d5d6d0',cf=wc,mg=GLASS,jit=.09,base=14 if k==0 else 0,cb='#5b6f79',mech=[(104,109),(205,210)] if k==0 else ([(348,352)] if k==1 else []),cm='#8a9291')
        # angled parapets: each side rises to its own height, corners slope between them
        ring=resample(r,96); lo=rot(ring-o,-a0); ang=np.degrees(np.arctan2(lo[:,1],lo[:,0])); 
        zt=np.interp((ang+90)%360,[0,38,52,90,128,142,180,218,232,270,308,322,360],[tp[0],tp[0],tp[1],tp[1],tp[1],tp[2],tp[2],tp[2],tp[3],tp[3],tp[3],tp[0],tp[0]])
        n=96; cc=np.where((np.arange(n)%2==0)[:,None],rgb(wc),rgb('#8197a0'))[None]; M.skin(np.stack([np.c_[ring,np.full(n,zb)],np.c_[ring,zt]]),cc,np.where(np.arange(n)%2==0,0,1)[None])
        inn=o+(ring-o)*(.955)
        with M.lit((1,.93,.84),1.9 if k<3 else 2.4): M.grid(np.stack([np.c_[np.vstack([ring,ring[:1]]),np.r_[zt,zt[:1]]],np.c_[np.vstack([inn,inn[:1]]),np.r_[zt,zt[:1]]]]),wc)
        M.night=dict(palette='neutral white',description='lit edges of the four set-backs and the crown',q=2); M.skin(np.stack([np.c_[inn,np.full(n,zb-5)],np.c_[inn,zt]]),'#d8d5cc',flip=True); M.cap(inn,zb-5,'#86a06d' if k<3 else '#b4b6b2',FOLIAGE if k<3 else 0); z0=zb-5.5
    M.prism(sq(26,26,4),510,520,'#c9c8c1')
    p=c.p[0] if len(c.p) else None
    pod=c.g[0].difference(Polygon(sq(60,60,8)).buffer(.5)); north=Polygon(ccw(np.array(ov('a2b2805e',True)[1].exterior.coords))-c.o); low=pod.difference(north)
    for g,h in ((low,24.),(north,54.)):
        for q in (g.geoms if hasattr(g,'geoms') else [g]):
            if q.geom_type!='Polygon' or q.area<30: continue
            r=ccw(np.array(q.simplify(.4).exterior.coords)); M.tower(r,0,h,fl=6,sp=.22,bay=5.,fin=.35,cg='#6d858f',cs='#dcd9d0',cf=wc,rk=dict(c='#a7aba6',plant=(.4,4) if h>30 else None))

@model('gz_pearl_river_tower','珠江城大厦','Pearl River Tower',['5d15aae9'],q=1,src='OSM footprint; 309.6 m, 71 F, wind openings on two mechanical levels (SOM)',view=10)
def f(M,c):
    r=simp(c.r[0],.1); ax,a,b,t=mrr(r); H=309.6; t=t if t<90 else t-180; L=rot(r-ax,-t)     # local: x along slab, -y = south
    hx=L[:,0].max(); xs=np.linspace(-hx,hx,29); hy=(np.ptp(L[:,1]))/2
    def sec(z):
        s=np.zeros(29)
        for zm in (112,214): s+=np.exp(-((z-zm)/17.)**2)                                   # facade is drawn in to the openings
        fun=sum(np.exp(-((xs-q)/9.)**2) for q in (-hx*.47,hx*.47)); yS=-hy*(1-.10*(xs/hx)**2*2.2)+s*(1.6+4.6*fun)*1.0
        yN=hy*(1-.13*(xs/hx)**2*1.6)-.9*s
        tp=np.clip((z-262)/(H-262),0,1); k=np.sqrt(np.clip(1-(tp*.93)**2.4,0,1)); m=(yN+yS)/2*0+1.5; return m+(yS-m)*k,m+(yN-m)*k   # rounded top
    nf=74; lev=[];cc=[];mm=[]; g=rgb('#7fa3b5'); 
    for i in range(nf):
        z=H*i/nf; h=H/nf; lev+=[z,z+h*.72]; isM=abs(z-112)<5 or abs(z-214)<5; j=1+.05*M.rng.standard_normal()
        cc+=[g*j if not isM else rgb('#4d5a62'),rgb('#dfe6e8')]; mm+=[GLASS if not isM else 0,METAL]
    lev.append(H); P=[]
    for z in lev: yS,yN=sec(z); P.append(np.c_[np.r_[xs,xs[::-1]],np.r_[yS,yN[::-1]],np.full(58,z)])
    P=np.array(P); P[:,:,:2]=rot(P[:,:,:2],t)+ax; M.skin(P,np.array(cc),np.array(mm)); M.cap(P[-1],H,'#cfd8dc',METAL)
    for zm in (112,214):
        for q in (-hx*.47,hx*.47):
            yS,yN=sec(zm); y=np.interp(q,xs,yS); yn=np.interp(q,xs,yN)
            for yy,sg in ((y,-1),(yn,1)):
                p=rot(np.array([q,yy+sg*.15]),t)+ax; M.box(p[0],p[1],7,1.0,zm-3.6,zm+3.6,'#1d2429',t); M.box(p[0],p[1],8.4,.7,zm+3.6,zm+4.6,'#eef2f3',t); M.box(p[0],p[1],8.4,.7,zm-4.6,zm-3.6,'#eef2f3',t)

@model('gz_leatop','利通广场','Leatop Plaza',['f5a0d339'],q=1,src='OSM footprint; 302.7 m, 64 F (CTBUH); sloped glass crown, tube bracing (Jahn)',view=20)
def f(M,c):
    r=c.r[0]; ce=r.mean(0); q=chamfer(r,3.2); H=302.7; zb=272.
    M.facade(q,0,zb,fl=4.25,sp=.16,bay=4.2,fin=.06,cg='#86aebd',cs='#c5d8de',ms=GLASS,jit=.05,base=12,cb='#6d8792',grad=.12)
    # crown: planes sloping up to the north-east edge
    n=len(q); d=(q-ce)@rot(np.array([.7071,.7071]),-3); zt=zb+4+(H-zb-4)*(d-d.min())/(np.ptp(d)); top=np.c_[q,zt]; M.skin(np.stack([np.c_[q,np.full(n,zb)],top]),'#a3c6d2',GLASS); M.cap(q,zt,'#8fb4c2',GLASS)
    # storey-high zig-zag bracing visible behind the glass, 4 mega modules of 16 floors
    e=[(r[i],r[(i+1)%4]) for i in range(4)]; hz=zb/8
    for a,b in e:
        u=(b-a)/np.hypot(*(b-a)); N=np.array([u[1],-u[0]])*.12; a=a+u*3.2+N; b=b-u*3.2+N
        for k in range(8):
            p,s=(a,b) if k%2==0 else (b,a); P0=np.r_[p,k*hz+1];P1=np.r_[s,(k+1)*hz-1]; w=np.array([0,0,.9]); Q=np.array([[P0-w,P0+w],[P1-w,P1+w]]); M.grid(Q,'#e6eff2',METAL,flip=k%2==1)
        for f_ in (.0,1.): p=a+(b-a)*f_; M.grid(np.array([[np.r_[p-u*.35,0],np.r_[p+u*.35,0]],[np.r_[p-u*.35,zb],np.r_[p+u*.35,zb]]]),'#eef4f5',METAL)

@model('gz_pinnacle','广晟国际大厦','The Pinnacle',['ab19331e'],q=1,src='OSM footprint; 360 m to spire tip (350.3 CTBUH), 60 F',view=30)
def f(M,c):
    r=simp(c.r[0],1.2); ce=np.array(Polygon(r).centroid.coords[0]); w=lambda p,z:ce+(p-ce)*np.interp(z,[0,235,300],[1,1,.94])
    M.facade(r,0,268,fl=4.3,sp=.22,bay=4.2,fin=.06,cg='#5d7d93',cs='#b9c6cc',jit=.06,base=14,mech=[(88,93),(176,181)],warp=w)
    for k,(z0,z1,s) in enumerate(((268,284,.90),(284,298,.78),(298,310,.62))): M.tower(ce+(r-ce)*s,z0-.5,z1,fl=4,sp=.2,bay=5,fin=.25,cg='#7f9dae',cs='#d6dee1',rk=dict(plant=None,c='#8d979b')); 
    r2=ce+(r-ce)*.9; M.poly(Polygon(ce+(r-ce)*.94).difference(Polygon(r2)),268,'#a7afb1')
    for q in w(r,0): M.tube(np.r_[q,0],np.r_[ce+(q-ce)*.945,276],.55,'#e6eaeb',METAL,4)
    M.revolve([(4.5,309),(3.,322),(1.3,336),(.9,350),(.25,360)],'#e3e7e8',METAL,10,*ce)

@model('gz_yuexiu_financial','越秀金融大厦','Yuexiu Financial Tower',['d31aa6e2'],q=1,src='OSM footprint (rhomboid); 309.4 m, 68 F',height=309.4,view=0)
def f(M,c):
    r=chamfer(c.r[0],4.); ce=r.mean(0); H=309.4; d=(r-ce)[:,0]
    M.facade(r,0,286,fl=4.3,sp=.2,bay=4.2,fin=.06,cg='#6b93ad',cs='#a9c1cc',ms=GLASS,jit=.06,base=13,mech=[(92,97),(186,191)])
    n=len(r); zt=np.interp(d,[d.min(),d.max()],[H,292]); M.skin(np.stack([np.c_[r,np.full(n,286)],np.c_[r,zt]]),'#a7c4d2',GLASS); i=ce+(r-ce)*.965; M.grid(np.stack([np.c_[np.vstack([r,r[:1]]),np.r_[zt,zt[:1]]],np.c_[np.vstack([i,i[:1]]),np.r_[zt,zt[:1]]]]),'#dfe7ea'); M.skin(np.stack([np.c_[i,np.full(n,284)],np.c_[i,zt]]),'#8fa7b2',GLASS,flip=True); M.cap(i,284,'#9ba3a6'); M.prism(ce+(r-ce)*.4,284,292,'#b1b8ba')
    for q in r: M.tube(np.r_[q,0],np.r_[q,np.interp(q[0]-ce[0],[d.min(),d.max()],[H,292])],.45,'#e4eaec',METAL,4)

@model('gz_bank_of_guangzhou','广州银行大厦','Bank of Guangzhou Tower',['f2f16329'],q=1,src='OSM footprint; 267.8 m, 57 F',view=20)
def f(M,c):
    r=c.r[0]; q=chamfer(r,4.5); ce=r.mean(0)
    M.facade(q,0,246,fl=8.8,sp=.1,bay=4.4,fin=.3,cg='#5b7c90',cs='#a7b4ba',cf='#dfe3e3',jit=.05,base=12)
    M.facade(ce+(q-ce)*.96,246,258,fl=12,sp=0,bay=3.1,fin=.4,cg='#7d99a8',cf='#e3e6e6'); M.roof(simp(ce+(q-ce)*.96,.05),258,plant=None); M.poly(Polygon(q).difference(Polygon(ce+(q-ce)*.96)),246,'#c5cacb')
    M.tower(chamfer(rect(26,26,*ce),4),256,267.8,fl=11.8,sp=0,bay=3,fin=.35,cg='#8099a5',cf='#e3e6e6',rk=dict(plant=None))

@model('gz_rf_yingkai','富力盈凯广场（柏悦酒店）','R&F Yingkai Square (Park Hyatt)',['fb7ee680'],q=1,src='OSM footprint; 296.5 m, 66 F (Goettsch): notched corners, sky terraces',height=296.5,view=20)
def f(M,c):
    r=c.r[0]; ce=r.mean(0); a=mrr(r)[3]; a=a-90 if a>45 else a; w=47.; H=296.5
    def notched(cuts,s=1.):                                      # square with rectangular notches at chosen corners (SW,SE,NE,NW)
        p=[]; h=w/2*s; n=6.5
        for k,(sx,sy) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            if cuts[k]: q=[(sx*h,sy*(h-n)),(sx*(h-n),sy*(h-n)),(sx*(h-n),sy*h)]; p+= q if k%2==0 else q[::-1]
            else: p.append((sx*h,sy*h))
        return rot(np.array(p,float),a)+ce
    seg=[(0,66,(0,0,0,0)),(66,128,(1,0,0,0)),(128,190,(1,0,1,0)),(190,240,(1,1,1,0)),(240,278,(1,1,1,1))]; prev=None
    for z0,z1,cu in seg: M.facade(notched(cu),z0,z1,fl=4.35,sp=.24,bay=6,fin=.10,cg='#61808f',cs='#c7ced0',cf='#dfe3e3',jit=.06,base=12 if z0==0 else 0); M.cap(notched(cu),z1,'#7f9a72' if z1<270 else '#a5abad',FOLIAGE if z1<270 else 0)
    M.tower(notched((1,1,1,1),.82),278,H-4,fl=9,sp=.12,bay=4,fin=.2,cg='#7e9baa',cs='#dfe3e3'); M.prism(rot(rect(20,20),a)+ce,H-6,H,'#b5bbbd')

@model('gz_gf_securities','广发证券大厦','GF Securities Tower',['f80a88e3'],q=1,src='OSM footprint; 308 m, 60 F (JAHN / GDAD)',view=20)
def f(M,c):
    r=c.r[0]; ce=np.array(Polygon(r).centroid.coords[0]); q=fillet(r,6,4) if len(r)<8 else simp(r,.3); H=308; w=lambda p,z:ce+(p-ce)*np.interp(z,[0,60,308],[1.05,1,.94])
    M.facade(q,0,290,fl=4.4,sp=.18,bay=4.2,fin=.06,cg='#6e97ad',cs='#c0d0d7',jit=.05,warp=w,base=14,mech=[(98,103),(196,201)])
    e=w(q,290); M.facade(e,290,308,fl=6,sp=0,bay=3,smooth=True,fin=.25,cg='#9fc0ce',cf='#e6ecee'); i=ce+(e-ce)*.95; M.poly(Polygon(e).difference(Polygon(i)),308,'#dfe5e7'); M.skin(np.stack([np.c_[i,np.full(len(i),z)] for z in (291,308)]),'#93aab5',GLASS,flip=True); M.cap(i,291,'#9aa2a5'); M.prism(ce+(q-ce)*.45,291,300,'#b3babc')
