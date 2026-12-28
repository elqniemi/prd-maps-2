"""Guangzhou cultural, sports and transport buildings around the new central axis and Tianhe"""
from kit import *
def loc(r):                       # centre, angle of long axis -90..90, local fn
    c,a,b,t=mrr(r); t=t-180 if t>90 else t; return c,a,b,t
@model('gz_opera_house','广州大剧院','Guangzhou Opera House',['ab0b520c'],q=1,src='OSM footprint; 43 m, Zaha Hadid "double pebble": dark granite 1804-seat hall, light granite multipurpose hall',height=43,view=0)
def f(M,c):
    def pebble(P,H,hx,n,L,col,seed,peak):
        """faceted boulder on outline P: levels bulge then close to a tilted crest"""
        rg=np.random.default_rng(seed); r=resample(np.array(Polygon(P).convex_hull.exterior.coords),n); ce=r.mean(0); R=[]
        for k,(s,z) in enumerate(L):
            q=ce+(r-ce)*s+np.array(peak)*(z/H)**2*1.0+rg.normal(0,1.1,(n,2))*(0<k<len(L)); 
            d=((r-ce)@hx); zz=z*(1+.22*d/abs(d).max()*(k>1))+rg.normal(0,.7,n)*(k>0); a=.5*(k%2); q=np.array([q[i]*(1-a)+q[(i+1)%n]*a for i in range(n)]); R.append(np.c_[q,np.maximum(zz,0)])
        for k in range(len(R)-1):
            A_,B_=R[k],R[k+1]
            for i in range(n):
                j=(i+1)%n
                tr=[(A_[i],A_[j],B_[i]),(A_[j],B_[j],B_[i])] if k%2==0 else [(A_[i],A_[j],B_[j]),(A_[i],B_[j],B_[i])]
                for w,t in enumerate(tr):
                    gl=(k in(1,2) and rg.random()<.20) or (k==0 and rg.random()<.45) or (k==1 and (i*7+seed)%n<3); base=rgb('#4f6c7a') if gl else rgb(col)*(1+rg.normal(0,.04)); t=np.array(t); nn=max(2,int(round(np.linalg.norm(t[1]-t[0])/1.9)))
                    pt=lambda a,b_:t[0]+(t[1]-t[0])*a/nn+(t[2]-t[0])*b_/nn; V=[];CC=[]
                    for a in range(nn):                                                   # every fold plane is clad in small triangular panels
                        for b_ in range(nn-a):
                            V.append([pt(a,b_),pt(a+1,b_),pt(a,b_+1)]); CC.append(base*(1+rg.normal(0,.045)))
                            if a+b_<nn-1: V.append([pt(a+1,b_),pt(a+1,b_+1),pt(a,b_+1)]); CC.append(base*(.965+rg.normal(0,.045)))
                    V=np.array(V); M.add(V.reshape(-1,3),np.arange(len(V)*3).reshape(-1,3),np.array(CC),GLASS if gl else 0,(1.25,.72,.36) if gl else None)
                    if gl:
                        nv=np.cross(t[1]-t[0],t[2]-t[0]); nv=nv/np.linalg.norm(nv)*.12
                        for a in range(1,nn):
                            for p_,q_ in ((pt(a,0),pt(a,nn-a)),(pt(0,a),pt(nn-a,a)),(pt(a,0),pt(0,a))): M.tube(p_+nv,q_+nv,.11,'#d3d8da',METAL,3)
        T=R[-1]; ct=np.r_[T[:,:2].mean(0),T[:,2].mean()+1.2]; 
        
        for i in range(n):
            t=np.array([T[i],T[(i+1)%n],ct]); nn=7; pt=lambda a,b_:t[0]+(t[1]-t[0])*a/nn+(t[2]-t[0])*b_/nn; V=[[pt(a,b_),pt(a+1,b_),pt(a,b_+1)] for a in range(nn) for b_ in range(nn-a)]+[[pt(a+1,b_),pt(a+1,b_+1),pt(a,b_+1)] for a in range(nn) for b_ in range(nn-a-1)]; V=np.array(V); M.add(V.reshape(-1,3),np.arange(len(V)*3).reshape(-1,3),rgb(col)*(1.05+rg.normal(0,.04,(len(V),1))),0)
        for k in range(len(R)):                                                      # joints of the triangulated stone cladding
            M.pipe(R[k],.16,rgb(col)*.72 if col<'#9' else rgb('#8d9290'),0,3,closed=True)
    L=[(.93,0),(1.0,9),(.985,20),(.86,31),(.62,39.),(.3,42)]
    big=np.array([[17,50.4],[-29.5,58.1],[-52.1,56.3],[-80,53],[-84,-15.7],[-59.3,-52],[-8.3,-76],[13.9,-25.6],[25,-5],[27,20]]); small=np.array([[44.6,42.2],[73.3,45],[97.8,32.8],[100,22],[102,-5.5],[86.1,-35.7],[60,-43],[41,-43],[33,-32],[33.4,-8.8],[36,24.6]])
    pebble(big*.97,41,np.array([-.4,.6]),18,L,'#5a5d60',3,(-3,5)); pebble(small*.97,27,np.array([.5,.4]),14,[(s,z*.64) for s,z in L],'#b9b8b2',8,(2,2))
    M.prism(ccw(np.array(c.g[0].buffer(9).simplify(3).exterior.coords)),-.5,1.2,'#b9b7af',0,'#c6c3ba')
@model('gz_museum','广东省博物馆','Guangdong Museum',['0661c1a9'],q=1,src='OSM footprint 114x114 m; 44.5 m "lacquer treasure box" (Rocco)',height=44.5,view=0)
def f(M,c):
    r=c.r[0]; ce,a,b,t=loc(r); w=111.
    M.prism(rot(rect(w-22,w-22),t)+ce,0,9,'#5b6d76',GLASS,bottom=False); M.prism(rot(rect(w+26,w+26),t)+ce,-.5,1.5,'#7f9a63',FOLIAGE,'#8aa76b',FOLIAGE)
    # facade as an irregular mosaic of recessed boxes
    lev=np.array([9,13,17,21.5,25,29.5,33,37.5,41,44.5]); n=38
    for s in range(4):
        th=t+90*s; g=np.zeros((9,n),int); rg=M.rng
        for _ in range(34):
            i,j=rg.integers(1,7),rg.integers(1,n-4); h,l=rg.integers(1,3),rg.integers(2,8); g[i:min(i+h,8),j:min(j+l,n-1)]=rg.integers(1,4)
        for i in range(9):
            for j in range(n):
                x0,x1=-w/2+w*j/n,-w/2+w*(j+1)/n; y=-w/2; d={0:0,1:2.2,2:2.2,3:1.2}[g[i,j]]; col={0:'#54565a',1:'#a63a2c',2:'#7d8f98',3:'#3b3d41'}[g[i,j]]; cc=rgb(col)*(1+rg.normal(0,.05)); z0,z1=lev[i],lev[i+1]
                P=np.array([[x0,y+d,z0],[x1,y+d,z0],[x1,y+d,z1],[x0,y+d,z1]]); T=lambda P:np.c_[rot(P[:,:2],th)+ce,P[:,2]]; M.add(T(P),[[0,1,2],[0,2,3]],cc,GLASS if g[i,j]==2 else 0,(1.5,.18,.09) if g[i,j]==1 else None)
                if d:
                    for (p,q) in (((x0,z0),(x1,z0)),((x1,z0),(x1,z1)),((x1,z1),(x0,z1)),((x0,z1),(x0,z0))):
                        nb={((x0,z0),(x1,z0)):(i-1,j),((x1,z0),(x1,z1)):(i,j+1),((x1,z1),(x0,z1)):(i+1,j),((x0,z1),(x0,z0)):(i,j-1)}[(p,q)]
                        if 0<=nb[0]<9 and 0<=nb[1]<n and g[nb]!=0: continue
                        Q=np.array([[p[0],y,p[1]],[q[0],y,q[1]],[q[0],y+d,q[1]],[p[0],y+d,p[1]]]); M.add(T(Q),[[0,1,2],[0,2,3]],'#b2402f',0,(1.,.12,.06))
    top=rot(rect(w,w),t)+ce; M.cap(top,44.5,'#5f6165'); M.cap(rot(rect(w,w),t)+ce,9,'#7c2f25',down=True)
    for x in np.linspace(-42,42,8):
        for y in (-34,-12,12,34): p=rot(np.array([x,y]),t)+ce; M.box(p[0],p[1],7,12,44.4,45,'#8d9aa1',t,GLASS)
    M.box(ce[0],ce[1],24,24,44.4,45.6,'#a9c0ca',t,GLASS)
    for s in range(4):
        for x in np.linspace(-45,45,4): p=rot(np.array([x,-w/2+6]),t+90*s)+ce; M.tube([*p,0],[*p,9],.9,'#8d8f92',0,6)
@model('gz_library','广州图书馆','Guangzhou Library',['67e83358'],q=2,src='OSM footprint; south block 8 F, north block 10 F (gz.gov.cn), c. 50 m (Nikken Sekkei)',height=50,view=0)
def f(M,c):
    g=c.g[0]; ce,a,b,t=loc(c.r[0]); g=g.simplify(1.); 
    xs=np.linspace(-a/2+3,a/2-3,73); lo,hi=[],[]
    from shapely.affinity import rotate
    G=shapely.transform(g,lambda p:rot(p-ce,-t))
    for x in xs: q=LineString([(x,-200),(x,200)]).intersection(G.buffer(.1)).bounds; lo.append(q[1]);hi.append(q[3])
    lo=np.convolve(np.pad(lo,10,'edge'),np.ones(21)/21,'valid');hi=np.convolve(np.pad(hi,10,'edge'),np.ones(21)/21,'valid'); m0=(lo+hi)/2; gap=5.
    def slab(y0,y1,H,lean,inner):
        base=np.r_[np.c_[xs,y0],np.c_[xs,y1][::-1]]; k=int(H/2.3); lev=[];C=[];Mx=[];rg=M.rng
        for i in range(k):
            z=H*i/k; s=lean*np.sin(np.pi*min(1,z/H*.9))*4.5+rg.uniform(-.8,.8); r=base.copy(); r[:len(xs),1]+=s*(lean<0)*1.; r[len(xs):,1]+=s*(lean>0)*1.; r[:,0]*=1+.03*z/H
            for zz in (z,z+H/k): lev.append(np.c_[rot(r,t)+ce,np.full(len(r),zz)])
            gl=rg.random()<.33 or i<2; K=len(r); run=np.repeat(rg.random(K//2+1)<(.88 if gl else .16),2)[:K]; row=np.where(run[:,None],rgb('#64808e'),rgb('#d2ccbe'))*(1+rg.normal(0,.03,(K,1))); C+=[row,np.tile(rgb('#a9a498'),(K,1))]; Mx+=[np.where(run,GLASS,0),np.zeros(K,int)]
        P=np.array(lev); M.skin(P,np.array(C[:-1]),np.array(Mx[:-1])); M.roof(simp(P[-1][:,:2],.2),H,par=1.2,c='#b9b8b0',pc='#ddd8cb',plant=(.35,2.5))
    slab(lo,m0-gap,43,-1,1); slab(m0+gap,hi,50,1,1)
    at=np.r_[np.c_[xs[1:-1],(m0-gap)[1:-1]],np.c_[xs[1:-1],(m0+gap)[1:-1]][::-1]]; q=rot(at,t)+ce; M.prism(q,0,39,'#7fa0b0',GLASS,'#a7c2cd',GLASS)
@model('gz_childrens_palace','广州市第二少年宫','Guangzhou Second Children\'s Palace',['21996fbf'],q=2,src='OSM footprint; looping ribbon building, c. 40 m (Steffian Bradley); height estimated',view=0)
def f(M,c):
    r=simp(c.r[0],.8); g=Polygon(r); w='#e6e6e2'
    M.tower(r,0,14,fl=4.7,sp=.4,bay=0,cg='#6f8d9b',cs=w,rk=dict(c='#cfd2cf',plant=None))
    x0,y0,x1,y1=g.bounds; yb=y1-17
    M.tower(rect(142,30,(x0+x1)/2,yb),13,30,fl=5.5,sp=.45,bay=0,cg='#7397a8',cs='#e9e9e5',rk=dict(c='#d3d5d2',plant=None))
    for cx,rr,col in ((-46,19,'#e08a2c'),(2,22,'#e6e6e2'),(46,18,'#c9482f')):                     # arched tubes standing through the slab
        th=np.linspace(0,np.pi,17); P=np.c_[cx-rr*np.cos(th),np.full(17,yb-1.),rr*1.85*np.sin(th)]; sec=rect(13,5)
        T=np.gradient(P,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]; N=np.c_[-T[:,2],np.zeros(17),T[:,0]]
        R=P[:,None]+sec[None,:,:1]*np.array([0,1.6,0])+sec[None,:,1:]*N[:,None]; M.skin(R,col,flip=False)
@model('gz_haixinsha','海心沙亚运公园主看台','Haixinsha Asian Games Park grandstand',['92fce6d1','ac999b62'],q=2,src='OSM footprints and mapped masts; four sail screens on c. 70 m steel towers (2010 opening ceremony); two mapped lighting towers as plain masts, height estimated',height=72,view=60)
def f(M,c):
    a,b=c.g; x0,y0,x1,y1=unary_union([a,b]).bounds; W_='#eceeed'
    r=simp(c.r[0],1.); M.facade(r,0,13,fl=4.3,sp=.35,bay=8,fin=.15,cg='#6c8796',cs='#d6d9d8'); 
    # raked terrace rising to the west, seats facing the stage in the east
    ys=np.linspace(y0+6,y1-6,40); P=[]
    for s in np.linspace(0,1,41):
        row=[]
        for y in ys:
            q=LineString([(x0-5,y),(x1+30,y)]).intersection(Polygon(r)); bx=q.bounds; X=bx[2]+(bx[0]+28-bx[2])*s; row.append([X,y,13+19*s**1.15])
        P.append(row)
    P=np.array(P); stair=np.zeros((40,39,3)); stair[:]=rgb('#4f86b5'); stair[::2]=rgb('#4579a6'); stair[:,::5]=rgb('#d9dcdc'); stair[19:22]=rgb('#e6e6e2'); M.grid(P,stair)
    back=P[-1]; q=np.r_[back[:,:2],back[::-1,:2]-[14,0]]; M.prism(ccw(q),0,36,'#c7cccc',GLASS,'#dcdfde'); M.cap(r,13,'#c3c6c4')
    # cantilevered white roof wings
    n=len(ys); s=np.linspace(0,1,7); R=np.array([[ [back[i,0]-18+62*k,ys[i],36+9*np.sin(np.pi*(.15+.75*k))+3*np.cos((ys[i]-y0)/(y1-y0)*np.pi*4)] for i in range(n)] for k in s]); M.grid(R,W_,METAL,flip=True); M.grid(R-[0,0,.8],'#c9cfd1',METAL)
    for i in range(1,n,6): M.tube(R[0,i]-[0,0,14],R[0,i],.7,W_,METAL); M.tube([back[i,0],ys[i],30],R[4,i],.45,W_,METAL,4)
    M.poly(b.difference(a),6,'#cfd2d0')
    # sails on the stage side
    pts=c.ll([113.31813,113.31823,113.31827,113.31822],[23.11359,23.11386,23.11427,23.11456])
    for k,p in enumerate(pts):
        H=72; sd=1 if k<2 else -1; M.tube([*p,0],[*p,H],1.3,'#dfe3e4',METAL,8,.7); M.tube([p[0]+9,p[1],0],[p[0],p[1],H*.72],.6,'#dfe3e4',METAL,5)
        zz=np.linspace(6,H-3,13); w=20*np.sin(np.pi*np.clip((zz-6)/(H-3)*.72+.28,0,1))**.8; u=np.linspace(0,1,6); S=np.array([[ [p[0]-3*np.sin(np.pi*v),p[1]+sd*(1+wi*v),z] for v in u] for z,wi in zip(zz,w)]); M.grid(S,'#eef1f1',0,double=True)
    for p in c.ll([113.31771,113.31766],[23.11315,23.11502]): M.tube([*p,0],[*p,38],.8,'#d8dcdd',METAL,6)      # OSM: lighting towers of metal (nodes 9906173103, 9906173104); height estimated, no source for the form of the lamp heads, so none is drawn
def deckfoot(P,cls,r=14.):
    """height of the foot ways of the ground layer along the plan line P (PRDTM), smoothed; the bridge deck follows them"""
    import deckz; it,V=deckz.L(); z=np.full(len(P),np.nan); lo,hi=P.min(0)-30,P.max(0)+30; k=np.nonzero(np.isin(it['cls'],cls)&(it['x0']<hi[0])&(it['x1']>lo[0])&(it['y0']<hi[1])&(it['y1']>lo[1]))[0]; S=[]
    for i in k: p=np.array(V[int(it['v0'][i]):int(it['v0'][i])+int(it['nv'][i])],float); S.append(np.c_[p[:-1],p[1:]])
    S=np.concatenate(S); d=S[:,3:5]-S[:,:2]; l=np.maximum((d**2).sum(1),1e-9)
    for i,p in enumerate(P):
        t=np.clip(((p-S[:,:2])*d).sum(1)/l,0,1); e=np.hypot(*(S[:,:2]+d*t[:,None]-p).T); g=e<r
        if g.any(): y=(S[g,2]+(S[g,5]-S[g,2])*t[g]); w=1/(e[g]+1); z[i]=(y*w).sum()/w.sum()
    q=np.arange(len(P)); g=np.isfinite(z); return np.convolve(np.pad(np.interp(q,q[g],z[g]),2,'edge'),np.ones(5)/5,'valid')
@model('gz_haixin_bridge','海心桥','Haixin Bridge',lon=113.31398,lat=23.11106,q=1,src='OSM deck outline; 198 m span, arch leaning 10deg east, 56 m high, deck 15 m (Archiposition)',zref='msl',auto=False,view=60)
def f(M,c):
    r=infra('eaeab862'); g=shapely.transform(r,lambda q:q-c.o); cl=infra('73443704'); L=shapely.transform(cl,lambda q:q-c.o); p=np.array(L.coords); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s=np.linspace(0,d[-1],61); P=np.c_[np.interp(s,d,p[:,0]),np.interp(s,d,p[:,1])]
    mid=int(np.argmin(np.abs(P-0).sum(1))); z=deckfoot(P+c.o,(10,11))-.2; D=np.c_[P,z]
    M.sweep(D,[(-7.5,0),(7.5,0),(7.5,-.6),(4,-2.2),(-4,-2.2),(-7.5,-.6)][::-1],np.array([rgb(q) for q in ('#e6e8e8','#d6dadb','#e6e8e8','#f2f3f3','#c9b28f','#f2f3f3')])[:,None,:],METAL)
    for sg in (-7.4,7.4): 
        T=np.gradient(P,axis=0);T/=np.hypot(*T.T)[:,None]; N=np.c_[-T[:,1],T[:,0]]; M.pipe(np.c_[P+N*sg,z+1.1],.12,'#ffffff',METAL,3)
    i0,i1=np.argmin(abs(s-(s[mid]-99))),np.argmin(abs(s-(s[mid]+99))); A0,B0=D[i0],D[i1]; ax=(B0-A0)[:2]; ax/=np.hypot(*ax); ea=np.array([ax[1],-ax[0]]); ea*=np.sign(ea[0]) or 1
    t=np.linspace(0,1,41); h=56*4*t*(1-t); base=A0[:2]+(B0-A0)[:2]*t[:,None]+ea*-3; arch=np.c_[base+ea*(h*np.tan(np.radians(10)))[:,None],2+h]; M.pipe(arch,np.interp(abs(t-.5),[0,.5],[1.35,2.2]),'#f5f5f3',METAL,8)
    for k in range(5,36,2):                                                      # hangers fan to the deck edge
        q=arch[k]; j=np.argmin(((P-q[:2])**2).sum(1)); 
        for e in (-6.8,6.8):
            T=P[min(j+1,60)]-P[j-1]; T/=np.hypot(*T); e2=P[j]+np.array([-T[1],T[0]])*e; M.tube(q,[*e2,z[j]],.14,'#e9ecec',METAL,3)
    for k in (i0,i1): M.box(D[k][0],D[k][1],16,8,-6,D[k][2]-2,'#cfd2d0',np.degrees(np.arctan2(ax[1],ax[0]))+90)
    M.box(*D[mid][:2],20,14,z[mid]+0,z[mid]+4.5,'#e7eaea',np.degrees(np.arctan2(ax[1],ax[0])),0) if False else None
@model('gz_tianhe_stadium','天河体育中心体育场','Tianhe Stadium',['7869902a'],q=1,src='OSM footprint; 54,856 seats, cantilevered ring roof',view=0)
def f(M,c): bowl(M,c,H=31,roof='#dfe3e6',seat=('#c8443a','#d8b23c','#3f7fb8'),front=.30,pitch=True,ribs=48)
def bowl(M,c,H=30,roof='#e6e8e9',seat=('#3f7fb8',),front=.35,pitch=True,ribs=40,wave=0,ext='#d9dbda',rcov=.55,g=None,out=1.,rings=None,pa=None):
    """96 columns between outer and inner edge; rings = (outer, inner, columns per panel, start index) gives both edges ready made"""
    g=g or c.g[0]; N,K,s0=96,1,0
    if rings: o,i,K,s0=rings; N=len(o); ce=i.mean(0)
    else:
        o=resample(np.array(g.exterior.coords),96); inn=np.array(max(g.interiors,key=lambda q:Polygon(q).area).coords); i=resample(inn,96); ce=i.mean(0)
        k=np.argmin(((i[None]-o[0])**2).sum(-1)); i=np.roll(i,-int(np.argmin([((o-np.roll(i,-q,0))**2).sum() for q in range(96)])),0)
    f=lambda s:i+(o-i)*s
    zw=H+wave*np.cos(2*(np.linspace(0,2*np.pi,96) if rings is None else (np.arange(N)-s0)*2*np.pi/N))
    # facade with ribs
    cc=np.where((np.arange(N)//K%2==0)[:,None],rgb(ext),rgb('#8c9ba3')); lev=[(1.,0),(1.,H*.35),(1.+.02*out,H*.7),(1.,1.)]
    M.skin(np.stack([np.c_[f(1.),np.zeros(N)],np.c_[f(1.),zw*.42],np.c_[f(1.03),zw*.80],np.c_[f(1.),zw]]),np.broadcast_to(cc,(3,N,3)),0)
    # seating bowl in tiers
    sc=[rgb(q) for q in seat]; S=np.linspace(front*0-.12,.92,17); zz=1.2+(H*.84)*np.linspace(0,1,17)**1.35; C=np.zeros((16,N,3))
    for a in range(16): C[a]=sc[min(len(sc)-1,a*len(sc)//16)]; 
    C[:,np.arange(N)//K%8==0]=rgb('#c9cbca'); C[7]=rgb('#b9bcbc'); R=np.stack([np.c_[f(s),np.full(N,z)] for s,z in zip(S,zz)]); M.skin(R,C,0,flip=True)
    # ring roof
    a=1-rcov; t=np.linspace(1.03,a,6); z=[zw,zw+3.2,zw+4.2,zw+4.,zw+3.2,zw+2.]; RR=np.stack([np.c_[f(s),q] for s,q in zip(t,z)]); rc=np.broadcast_to(np.where((np.arange(N)//K%4==0)[:,None],rgb(roof)*.86,rgb(roof)),(5,N,3)); M.skin(RR,rc,METAL); M.skin(RR-[0,0,.9],'#aab0b3',METAL,flip=True); M.skin(np.stack([RR[-1]-[0,0,.9],RR[-1]]),'#f2f3f3',METAL,flip=False)
    if pitch: sport(M,f(-.12),1.,t=pa)
def sport(M,ring,z=.6,track=True,t=None):
    ce,a,b,t_=loc(ring); t=t_ if t is None else t; M.cap(ring,z,'#b9604d' if track else '#79a35a'); 
    L,W=(min(a*.62,105),min(b*.62,68)); 
    if track: M.poly(shapely.transform(Polygon(np.r_[ellipse(W/2+2,W/2+2,24,t0=-np.pi/2)[:13]+[L/2-14,0],ellipse(W/2+2,W/2+2,24,t0=np.pi/2)[:13]-[L/2-14,0]]).buffer(1),lambda p:rot(p,t)+ce),z+.08,'#7aa65c',FOLIAGE)
    for k in range(10): x=-L/2+L*(k+.5)/10; M.cap(rot(rect(L/10,W,x),t)+ce,z+.16,'#5f9a49' if k%2 else '#6fab55',FOLIAGE)
    for w,d,x in ((L,.5,None),): 
        for y in (-W/2,W/2): M.cap(rot(rect(L,.4,0,y),t)+ce,z+.24,'#ffffff')
        for x in (-L/2,0,L/2): M.cap(rot(rect(.4,W,x),t)+ce,z+.24,'#ffffff')
    M.poly(shapely.transform(Point(0,0).buffer(9.15,8).difference(Point(0,0).buffer(8.7,8)),lambda p:rot(p,t)+ce),z+.24,'#ffffff')
@model('gz_tianhe_gym','天河体育馆','Tianhe Gymnasium',['e285fd7b'],q=1,src='OSM footprint; hexagonal hall 1987',height=26,view=0)
def f(M,c): hexhall(M,c.r[0],24,'#d9dddf')
@model('gz_tianhe_natatorium','天河体育中心游泳馆','Tianhe Natatorium',['ad63f669'],q=1,src='OSM footprint; 1987',height=24,view=0)
def f(M,c): hexhall(M,c.r[0],22,'#cfd9de')
def hexhall(M,r,H,col):
    r=simp(r,1.2); ce=np.array(Polygon(r).centroid.coords[0]); M.facade(r,0,H*.55,fl=4.4,sp=.35,bay=6,fin=.25,cg='#6b8592',cs='#d9dad6')
    e=ce+(r-ce)*1.04; M.skin(np.stack([np.c_[ce+(e-ce)*s,np.full(len(e),z)] for s,z in ((1,H*.55),(1,H*.62),(.72,H*.86),(.34,H*.98))]),np.array([rgb('#eef0f0'),rgb(col),rgb(col)*1.05]),METAL); M.cap(ce+(e-ce)*.34,H*.98,'#a9bfc9',GLASS); M.cap(e,H*.55,'#8f979a',down=True)
    for q in e: M.tube([*q,H*.62],[*(ce+(q-ce)*.34),H*.99],.6,'#f4f5f5',METAL,4)
@model('gz_olympic_stadium','广东奥林匹克体育场','Guangdong Olympic Stadium',['5d4f5ae3','735d7fbd'],q=1,src='OSM ribbon-roof outlines; 80,012 seats, NBBJ, roof ribbons to c. 60 m',height=60,view=300)
def f(M,c):
    u=unary_union([c.g[0],c.g[1]]); 
    pit=ellipse(62,100,96,0,0); ps=[]
    # inner field centre between ribbons
    a,b=c.r; ce=np.array(u.convex_hull.centroid.coords[0]); xs=[q[0] for q in a if abs(q[1]-ce[1])<25]; X0=max(xs); X1=min(q[0] for q in b if abs(q[1]-ce[1])<25); ce=np.array([(X0+X1)/2,ce[1]-5]); 
    base=ellipse((X1-X0)/2-4,95,96)+ce; ou=ellipse((X1-X0)/2+52,150,96)+ce; f_=lambda s:base+(ou-base)*s
    S=np.linspace(0,1,17); C=np.zeros((16,96,3)); C[:6]=rgb('#c9c2b2'); C[6:11]=rgb('#d06a3c'); C[11:]=rgb('#b8463a'); C[:,::8]=rgb('#d6d6d2'); zz=1+44*S**1.25; hh=.62+.38*np.abs(np.cos(np.linspace(0,2*np.pi,96,endpoint=False)))**.8
    M.skin(np.stack([np.c_[f_(s),z*np.where(s>.4,hh,1)] for s,z in zip(S,zz)]),C,flip=True); top=45*hh; cc=np.where((np.arange(96)%2==0)[:,None],rgb('#d5d4cd'),rgb('#7f8d94'))[None]; M.skin(np.stack([np.c_[f_(1.),np.zeros(96)],np.c_[f_(1.),top]]),cc)
    sport(M,base,.8)
    # two S-shaped ribbon roofs
    for g,hi in ((c.g[0],0),(c.g[1],1)):
        r=ccw(np.array(g.exterior.coords)); q=resample(r,160); y=q[:,1]-ce[1]; 
        d=np.hypot((q[:,0]-ce[0])/1.0,(q[:,1]-ce[1])*.72); 
        zf=lambda p:46+11*np.cos(np.clip((p[...,1]-ce[1])/170,-1,1)*np.pi*.5)-14*(np.clip(abs(p[...,1]-ce[1])/175,0,1.2))**3+np.clip((np.hypot(p[...,0]-ce[0],(p[...,1]-ce[1])*.7)-75)*.07,-3,8)
        import trimesh
        gg=Polygon(q); x0,y0,x1,y1=gg.bounds; cut=[]
        for yy in np.arange(y0,y1,12.):
            s=gg.intersection(sbox(x0-1,yy,x1+1,yy+12.)); cut+=[p for p in getattr(s,'geoms',[s]) if p.geom_type=='Polygon' and p.area>.1]
        for k,p in enumerate(cut):
            pp=np.array(p.exterior.coords)[:-1]; M.cap(pp,zf(pp),rgb('#cfd6dc') if k%2 else rgb('#c2cad1'),METAL); M.cap(pp,zf(pp)-1.4,'#8d979c',METAL,down=True)
        z=zf(q); M.skin(np.stack([np.c_[q,z-1.4],np.c_[q,z]]),'#eceff0',METAL)
        for m in range(0,160,10):
            p=q[m]; n=min(range(96),key=lambda j:((f_(1.)[j]-p)**2).sum()); 
            if np.hypot(*(f_(1.)[n]-p))<60: M.tube([*f_(1.)[n],top[n]*.7],[*p,z[m]-1.4],.6,'#e8eaea',METAL,5)
@model('gz_olympic_aquatics','广东奥林匹克体育中心游泳跳水馆','Guangdong Olympic Aquatics Centre',['277eb6f1'],q=2,src='OSM footprint; 2010, wave roof in blue/white; height estimated',view=0)
def f(M,c):
    ce,a,b,t=loc(c.r[0]); xs=np.linspace(-a/2,a/2,49); ys=np.linspace(-b/2,b/2,9)
    zf=lambda x,y:24+5.5*np.sin(x/a*2*np.pi*1.5+.6)+3*np.cos(y/b*np.pi)
    M.facade(rot(rect(a-8,b-8),t)+ce,0,20,fl=5,sp=.2,bay=5,fin=.2,cg='#5f8ca6',cs='#dfe5e8'); P=np.array([[ [*(rot(np.array([x,y]),t)+ce),zf(x,y)] for x in xs] for y in ys]); C=np.zeros((8,48,3)); C[:]=rgb('#e9eef0'); C[:,1::4]=rgb('#4a90c2'); C[:,2::4]=rgb('#86b9d9'); M.grid(P,C,METAL); M.grid(P-[0,0,2],'#c3ccd0',METAL,flip=True)
    e=np.r_[P[0],P[1:,-1],P[-1,::-1][1:],P[::-1,0][1:-1]]; M.skin(np.stack([e-[0,0,2],e]),'#f3f5f5',METAL); lo=e.copy(); lo[:,2]=19; M.skin(np.stack([lo*[.97,.97,1],e*[.97,.97,1]-[0,0,2]]),'#7fa3b6',GLASS)
