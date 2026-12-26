"""ports.py: containers, berthed ships, cargo working areas and moored small craft as straight solids -> data/derived/port_items.npy.
Places are mapped (yards, quays, shelters, marinas: OSM and Marine Department outlines); what stands or lies there is a rule (q 2), generic, without names or lettering. Fixed seeds per site. Format and rules: docs/ground.md, "Ports and moored craft".
usage: ports.py [site id …] [write]   without ids: all; without write: only counts"""
import sys,json,zlib,numpy as np,shapely,pyarrow.parquet as pq
from shapely import affinity
A='/home/user/prd-atlas'; sys.path.insert(0,A+'/src/common'); sys.path.insert(0,A+'/src/ground'); from proj import ll2xy,xy2ll
D=A+'/data/derived/'; ld=lambda n: np.load(D+n+'.npy',mmap_mode='r')
DT=np.dtype([('x','f4'),('y','f4'),('dx','f4'),('dy','f4'),('len','f4'),('wid','f4'),('z0','f4'),('z1','f4'),('ref','u1'),('kind','u1'),('rgb','u1',3),('tiers','u1'),('seed','u4'),('q','u1')])
BOX,HULL,SCOW,HOUSE,POST,TRUCK,LAMP=1,2,3,4,5,6,7; T=2.59
hx=lambda h: (h>>16&255,h>>8&255,h&255)
AI,AR,AV,BI,BR,BV,LI,LV,PI=(ld(n) for n in('ar_items','ar_rings','ar_verts','bld_items','bld_rings','bld_verts','ln_items','ln_verts','pt_items'))
WT=pq.read_table(D+'water_poly.parquet'); WB=np.stack([WT[k].to_numpy() for k in('x0','y0','x1','y1')],1); WK=WT['kind'].to_numpy().astype(int)
near=lambda I,b: np.nonzero((I['x0']<b[2])&(I['x1']>b[0])&(I['y0']<b[3])&(I['y1']>b[1]))[0]
def rings(I,R,V,i): return [np.asarray(V[s:s+n,:2],float) for s,n in np.asarray(R[I['ring0'][i]:I['ring0'][i]+I['nring'][i]]).astype(int) if n>2]
def poly(I,R,V,i):
    r=rings(I,R,V,i); return shapely.make_valid(shapely.Polygon(r[0],[q for q in r[1:] if len(q)>3])) if r else shapely.Polygon()
def only(g): return shapely.union_all([p for p in shapely.get_parts(g) if p.geom_type=='Polygon']) if g.geom_type not in('Polygon','MultiPolygon') else g
def line(i): return shapely.LineString(np.asarray(LV[LI['v0'][i]:int(LI['v0'][i])+int(LI['nv'][i]),:2],float))
class Site:
    """everything known about the surroundings of one place: land, water, obstacles"""
    def __init__(s,b,m=500.):
        s.b=b=(b[0]-m,b[1]-m,b[2]+m,b[3]+m); bx=shapely.box(*b); k=np.nonzero((WB[:,0]<b[2])&(WB[:,2]>b[0])&(WB[:,1]<b[3])&(WB[:,3]>b[1]))[0]; g=lambda i: shapely.make_valid(shapely.clip_by_rect(shapely.make_valid(shapely.from_wkb(WT['geometry'][int(i)].as_py())),*b))
        w=shapely.union_all([only(g(i)) for i in k if WK[i]]) ; br=[g(i) for i in k if WK[i]==0]; a=near(AI,b); c=np.asarray(AI['cls'][a]); l=near(LI,b); lc=np.asarray(LI['cls'][l]); fl=np.asarray(LI['flags'][l]); lw=np.asarray(LI['width'][l],float); ok=(fl&2)==0
        s.piers=shapely.union_all([poly(AI,AR,AV,i) for i in a[c==11]]+[line(i).buffer(max(w0,1.5)/2,cap_style='flat') for i,w0 in zip(l[(lc==37)],lw[lc==37])]); s.brk=shapely.union_all(br+[poly(AI,AR,AV,i) for i in a[c==43]]+[line(i).buffer(4.5) for i in l[lc==38]])
        s.water=only(w.difference(s.brk)); s.open=only(s.water.difference(s.piers)); s.land=bx.difference(w)
        s.ferry=shapely.union_all([line(i).buffer(25.) for i in l[lc==34]]); s.bridges=shapely.union_all([line(i).buffer(w0/2+6) for i,w0 in zip(l[((fl&1)>0)&ok&(lc<29)],lw[((fl&1)>0)&ok&(lc<29)])])
        bl=near(BI,b); bl=bl[~np.isin(bl,FALSE)&(np.asarray(BI['h'][bl])>0)]; s.bld=shapely.union_all([poly(BI,BR,BV,i).buffer(4.,join_style='mitre') for i in bl if BI['nring'][i]]); r=ok&((fl&1)==0)&((lc<9)|((lc>=14)&(lc<29))); s.roads=shapely.union_all([line(i).buffer(max(w0,4.)/2+1.2,cap_style='flat') for i,w0 in zip(l[r],lw[r])])
        s.green=shapely.union_all([poly(AI,AR,AV,i) for i in a[np.isin(c,(1,5,6,8,9,17,19,23,24,25,26,28,29,30,32,44,45,47,51,55,57,58))]]); p=(PI['x']>b[0])&(PI['x']<b[2])&(PI['y']>b[1])&(PI['y']<b[3]); pc=np.asarray(PI['cls'][p]); xy=np.c_[PI['x'][p],PI['y'][p]].astype(float)
        s.pts=shapely.union_all(list(shapely.points(xy[np.isin(pc,(3,5,6,7,10,14,19,22,27))]).tolist())).buffer(3.); s.cr=shapely.union_all([shapely.Point(q).buffer(26.) for q in xy[np.isin(pc,(8,40))]]); s.boom=[]; md=[]
        for sl,o in MODELS.items():
            if o[2][0]>b[2] or o[2][2]<b[0] or o[2][1]>b[3] or o[2][3]<b[1]: continue
            z=np.load(A+f'/data/models/{sl}.npz'); t=z['v'][z['f']].astype(float); t[:,:,0]+=o[0]; t[:,:,1]+=o[1]; g0=5.2 if sl.startswith('hk') else 0.; lo=t[:,:,2].min(1)-g0; hi=t[:,:,2].max(1)-g0
            f=t[(lo<14)&(hi>.6)][:,:,:2]; q=np.c_[f.min(1),f.max(1)]; g=shapely.union_all(shapely.box(*q.T)); md.append(g.buffer(1.6,join_style='mitre'))
            f=t[(lo>30)&(hi<56)&(np.ptp(t[:,:,:2],axis=1).max(1)>25)][:,:,:2]; s.boom+=[shapely.convex_hull(shapely.MultiPoint(k)) for k in f]
        s.models=shapely.union_all(md); s.boomt=shapely.STRtree(s.boom) if s.boom else None
        s.hard=shapely.union_all([s.bld,s.models,s.cr])
    def quays(s,Y,minlen=70.,reach=70.):
        """straight shores beside the yard Y: (point, direction, length, unit vector to the water)"""
        o=[]; Yb=Y.buffer(reach); inl=s.land.difference(s.brk.buffer(3)); shapely.prepare(inl); shapely.prepare(s.open); shapely.prepare(Yb); wq=s.water
        for g in shapely.get_parts(wq.simplify(2.5)).tolist():
            if g.geom_type!='Polygon': continue
            for r in [g.exterior,*g.interiors]:
                p=np.asarray(r.coords); d=np.diff(p,axis=0); L=np.hypot(*d.T)
                for a,v,l in zip(p[:-1],d,L):
                    if l<minlen: continue
                    v=v/l; m=a+v*l/2
                    if not shapely.contains_xy(Yb,*m): continue
                    n=np.array([-v[1],v[0]]); n=n if shapely.contains_xy(s.water,*(m+n*12)) else -n
                    if shapely.contains_xy(s.water,*(m+n*12)) and shapely.contains_xy(s.water,*(m+n*28)) and all(shapely.contains_xy(inl,*(m-n*k)) for k in (12,26)) and not (abs(m[0]-s.b[0])<9 or abs(m[0]-s.b[2])<9 or abs(m[1]-s.b[1])<9 or abs(m[1]-s.b[3])<9): o.append((a,v,l,n))
        return o
MODELS={}; import os; FALSE=np.load(D+'bld_port_boxes.npy')['row'] if os.path.exists(D+'bld_port_boxes.npy') else np.zeros(0,'u4')   # detected "buildings" that are container stacks (portboxes.py)
def models():
    for f in('hk','sz','gz'):
        v=json.load(open(A+f'/data/models/index_{f}.json')); v=v if isinstance(v,list) else v['models']
        for e in v:
            if e['slug'] in('hk_kwai_tsing_cranes','sz_yantian_cranes','sz_shekou_cranes','sz_dachan_cranes') or e['slug'].startswith('gz_nansha_port'):
                x,y=ll2xy(e['lon'],e['lat']); q=np.load(A+f"/data/models/{e['slug']}.npz")['v']; MODELS[e['slug']]=(x,y,(x+q[:,0].min(),y+q[:,1].min(),x+q[:,0].max(),y+q[:,1].max()))
OUT=[]; MAR=shapely.Polygon()                                       # MAR: outlines of the marinas, they are filled by berthing()
def put(p,d,l,w,z0,z1,ref,kind,rgb,tiers=0,seed=0): OUT.append((p[0],p[1],d[0],d[1],l,w,z0,z1,ref,kind,rgb if isinstance(rgb,tuple) else hx(rgb),tiers,seed,2))
def rect(p,d,l,w): d=np.asarray(d); n=np.array([-d[1],d[0]]); p=np.asarray(p); a,b=d*l/2,n*w/2; return shapely.Polygon([p-a-b,p+a-b,p+a+b,p-a+b])
def boxes(P,d,l,w):
    n=np.array([-d[1],d[0]]); a,b=np.asarray(d)*l/2,n*w/2; return shapely.polygons(np.stack([P-a-b,P+a-b,P+a+b,P-a+b],1))
HG={}
def hit(H):
    """True if a vessel already lies there; else the place is taken"""
    b=H.bounds; ks=[(i,j) for i in range(int(b[0]//40),int(b[2]//40)+1) for j in range(int(b[1]//40),int(b[3]//40)+1)]
    if any(H.intersects(o) for k in ks for o in HG.get(k,())): return True
    [HG.setdefault(k,[]).append(H) for k in ks]; return False
sd=lambda rn: int(rn.integers(1,2**32-1))
# ---------- container yards ----------
def truck(p,d,rn,load=True):
    d=np.asarray(d); c=[0xd9dcdc,0x3e6fa8,0xb4392f,0xe0b63c,0x2e7d5b,0xf0f0ec][int(rn.integers(6))]; put(p+d*7.35,d,2.3,2.5,.5,3.3,0,TRUCK,c,0,sd(rn)); put(p,d,12.4,2.4,.75,1.35,0,TRUCK,0x3a3d40,0,sd(rn))
    if load: put(p-d*.05,d,12.19,2.44,1.36,1.36+T,0,BOX,0x8a8f94,1,sd(rn))
RT=[]
def rtg(p,d,span,h,rn,col):
    """rubber-tyred yard gantry over one block; p centre, d along the block"""
    if any((p[0]-q[0])**2+(p[1]-q[1])**2<900 for q in RT): return
    RT.append(p); d=np.asarray(d); n=np.array([-d[1],d[0]])
    for s in(-1,1):
        for e in(-1,1): put(p+n*s*span/2+d*e*3.6,d,1.,.9,0.,h-1.,0,POST,col)
        put(p+n*s*span/2,d,11.5,1.1,.5,1.8,0,POST,col); put(p+n*s*span/2,d,8.2,.9,h-2.4,h-1.2,0,POST,col)
    for e in(-1,1): put(p+d*e*2.4,n,span+1.5,1.1,h-1.2,h+.5,0,POST,col)
    t=float(rn.uniform(-.36,.36))*span; put(p+n*t,d,6.2,3.2,h+.5,h+2.4,0,POST,0xe8e9e6); put(p+n*(t+2.2)+d*3.2,d,1.8,1.6,h-3.4,h-1.2,0,POST,0xe8e9e6)
def yard(S,Y,Q,rn,apron,fill=.86,high=5,gantry=True,mixed=False):
    """rows of boxes parallel to the nearest quay between the mapped lanes"""
    free=Y.intersection(S.land); ob=[S.hard,S.roads,S.green,S.pts,S.bridges.buffer(2),S.water.buffer(6)]+[shapely.Polygon([a,a+v*l,a+v*l-n*apron,a-n*apron]) for a,v,l,n in Q]; free=free.difference(shapely.union_all(ob)).buffer(-1.2).buffer(1.); col=[0x2f5f9e,0xe9ebe8,0xd9822b,0xc8412f,0x3a8a6a][int(rn.integers(5))]; nb=0
    qs=[(shapely.LineString([a,a+v*l]),v) for a,v,l,n in Q]
    for g in sorted((g for g in shapely.get_parts(free).tolist() if g.geom_type=='Polygon' and g.area>420),key=lambda g:(round(g.centroid.x),round(g.centroid.y))):
        kg,ng=len(OUT),nb; island=g.area<2500 and 12.566*g.area/g.length**2>.86     # round patch: middle of a roundabout, emptied below
        c=g.centroid; mr=np.asarray(g.minimum_rotated_rectangle.exterior.coords); e=np.diff(mr,axis=0)[:2]; le=np.hypot(*e.T); ax=e[int(np.argmax(le))]/le.max(); d=ax
        if qs:
            v=min(qs,key=lambda q:q[0].distance(c))[1]; k=abs(float(v@ax)); d=v if k>.985 or .174>k or g.area>60000 else ax
            if k<.174: d=ax if g.area<60000 else v
        d=d/np.hypot(*d); n=np.array([-d[1],d[0]]); q=np.asarray(g.exterior.coords); u,w=q@d,q@n; H=w.max()-w.min(); shapely.prepare(g); nr=6; lane=5.2; pitch=nr*2.9+lane+2.4
        if H<pitch: nb0=max(1,int((H+.4)/pitch*1.)); nr=max(1,min(6,int((H-1.)//2.9)))
        m=max(1,int((H+lane)//pitch)); off=w.min()+max(.6,(H+lane-m*pitch)/2)
        for j in range(m):
            w0=off+j*pitch; U=np.arange(u.min()+7.,u.max()-6.,12.75); U=U[(np.floor((U-u.min())/12.75).astype(int)%20)<19]
            if not len(U): continue
            if mixed and rn.random()>.36:                                  # general cargo: loose goods on some strips, others empty
                if rn.random()<.55:
                    kd=str(rn.choice(['steel','tarp','steel','sand'])); t=u.min()+8.
                    while t<u.max()-30:
                        L=float(rn.choice([14.,21.,28.])); p=d*(t+L/2)+n*(w0+nr*1.45); t+=L+rn.uniform(4,22)
                        if rn.random()<.7 and shapely.contains_properly(g,rect(p,d,L,nr*2.7)): cargo(p,d,L-1,nr*2.6,0.,0,rn,kd)
                continue
            style=rn.random(); base=rn.integers(2,5) if style<.62 else(high if style<.86 else 2); ph=rn.random()*6; blk=[]; tall=0
            for a,uu in enumerate(U):
                r=rn.random()
                if r>fill: continue
                t0=np.clip(base+1.1*np.sin(a*.55+ph)+rn.normal(0,.5),1,high); twenty=rn.random()<.24; blk.append(uu)
                R=np.arange(nr); t=np.clip(np.round(t0-(rn.random(nr)<.3)-(rn.random(nr)<.14)),0,high).astype(int); P=d*uu+n*(w0+1.45+R[:,None]*2.9)
                ln,ofs=(6.06,(-3.06,3.06)) if twenty else(12.19,(0.,))
                for o in ofs:
                    B=boxes(P+d*o,d,ln,2.44); ok=shapely.contains_properly(g,B); t1=np.clip(t-(rn.random(nr)<.15)*(len(ofs)>1),0,high)
                    for i in R[ok&(t1>0)]: put(P[i]+d*o,d,ln,2.44,0.,t1[i]*T,0,BOX,0x8a8f94,int(t1[i]),sd(rn)); nb+=1; tall=max(tall,t1[i])
            if gantry and nr==6 and len(blk)>5:
                for z in range(max(1,len(blk)//24)):
                    if rn.random()<.62:
                        p=d*(blk[int(rn.integers(2,len(blk)-2))]+6.37)+n*(w0+(pitch-2.4)/2-.6)
                        if shapely.contains(g.buffer(1.4),rect(p,d,11.8,pitch-1.6)) : rtg(p,d,pitch-2.6,19.5 if high>=5 else 17.,rn,col)
            for uu in np.arange(u.min()+20,u.max()-20,46.):
                if rn.random()<.24 and nr==6:
                    s=1 if rn.random()<.5 else -1; p=d*uu+n*(w0+nr*2.9+lane/2+.1)
                    if shapely.contains(g,rect(p,d,17.,2.7)) and clear(p,d,17.,2.7): truck(p,d*s,rn,rn.random()<.7)
        if island: del OUT[kg:]; nb=ng
    return nb
def clear(p,d,l,w):
    """no post of a yard gantry in the way (last 900 records)"""
    r=rect(p,d,l,w); return not any(o[9]==POST and o[6]<.6 and r.distance(shapely.Point(o[0],o[1]))<.9 for o in OUT[-900:])
# ---------- ships ----------
SHIP=[(399,61.,16.,.45),(366,51.,15.,.6),(335,45.6,14.,.75),(300,40.,13.,.85),(262,32.3,12.,.7),(215,30.,9.5,.45),(172,27.,8.,.4)]; HC=[0x1f3b63,0x25282c,0x6d2a2a,0x5e6a72,0x24564a,0x4f86ab,0x8c3b2a,0x2c4c86]
def outline(p,d,L,B): d=np.asarray(d); n=np.array([-d[1],d[0]]); a,b=L/2,B/2; return shapely.Polygon([p+d*u+n*v for u,v in((-a,-b*.85),(a*.45,-b),(a*.82,-b*.6),(a,0),(a*.82,b*.6),(a*.45,b),(-a,b*.85))])
hw=lambda u,L,B: np.interp(u,[-L/2,L*.225,L*.41,L/2],[B*.425,B*.5,B*.3,0.])
def ship(S,p,d,L,B,f,rn,work=.12,cap=43.):
    d=np.asarray(d); n=np.array([-d[1],d[0]]); hc=HC[int(rn.integers(len(HC)))]; put(p,d,L,B,0.,f,1,HULL,hc,0,sd(rn)); w=0xeeeeea; top=min(f+2+B*.55+6,54.); sup=[]
    if L>=340: a,e=L*.17,-L*.27; put(p+d*a,d,13.,B*.86,f,top,1,HOUSE,w,0,sd(rn)); put(p+d*(a+2),d,4.,B*.99,top-3.4,top-.4,1,HOUSE,w,0,sd(rn)); put(p+d*e,d,15.,B*.5,f,top-13,1,HOUSE,w,0,sd(rn)); put(p+d*e,d,8.,8.,top-13,top-5,1,POST,hc); sup=[(a,8.5),(e,9.5)]
    elif L>=200: a=-L*.20; put(p+d*a,d,13.,B*.84,f,top,1,HOUSE,w,0,sd(rn)); put(p+d*(a+2),d,4.,B*.99,top-3.2,top-.4,1,HOUSE,w,0,sd(rn)); put(p+d*(a-11),d,8.,B*.36,f,top-3,1,POST,hc); sup=[(a-4,13.5)]
    else: a=-L*.40; put(p+d*a,d,11.,B*.8,f,top,1,HOUSE,w,0,sd(rn)); put(p+d*(a+1.5),d,3.5,B*.95,top-3.,top-.4,1,HOUSE,w,0,sd(rn)); put(p+d*(a-7.5),d,4.5,B*.3,f,top-1.5,1,POST,hc); sup=[(a-6,14.)]
    a=sup[0][0]+(4 if L>=200 and L<340 else 6 if L<200 else 0); put(p+d*(a+1),d,.6,.6,top,top+7,1,POST,0xd8dada); put(p+d*(a+1),n,4.5,.4,top+5,top+5.4,1,POST,0xd8dada); u=L*.445; put(p+d*u,d,L*.05,hw(u+L*.02,L,B)*1.1,f,f+2.2,1,POST,hc); put(p+d*(L*.455),d,.5,.5,f+2.2,f+11,1,POST,0xd8dada)
    mt={0:9,1:8,2:8,3:7,4:6,5:5,6:4}[min(range(7),key=lambda i:abs(SHIP[i][0]-L))]; ph=rn.random()*6
    for i,u in enumerate(np.arange(-L*.475+7,L*.405,14.4)):
        if any(abs(u-c)<q+6.4 for c,q in sup): continue
        W=hw(u+6.1,L,B)*2-1.; nr=int(W//2.54)
        if nr<2: continue
        put(p+d*u,d,12.6,W,f,f+1.5,1,POST,0x7d5648); t0=mt-1.1*max(0,(u/L-.18)*9)+.7*np.sin(i*.8+ph)+rn.normal(0,.5)
        if rn.random()<work: t0=rn.uniform(0,2)
        t0=min(t0,(cap-f-1.5)/T); P=p+d*u+n*((np.arange(nr)-(nr-1)/2)*2.54)[:,None]; t=np.clip(np.floor(t0+.5-(rn.random(nr)<.22)-(np.minimum(np.arange(nr),nr-1-np.arange(nr))==0)*(rn.random(nr)<.6)),0,9).astype(int); tw=rn.random()<.18
        for k in np.nonzero(t)[0]:
            for o,l in(((-3.06,6.06),(3.06,6.06)) if tw else((0.,12.19),)): put(P[k]+d*o,d,l,2.44,f+1.5,f+1.5+t[k]*T,1,BOX,0x8a8f94,int(t[k]),sd(rn))
        if L>250 and i%2: put(p+d*(u+7.2),n,W,.7,f,f+1.5+3.2*T,1,POST,0x6a6f72)
def bulker(S,p,d,L,B,f,rn):
    d=np.asarray(d); n=np.array([-d[1],d[0]]); hc=[0x25282c,0x6d2a2a,0x24564a,0x1f3b63][int(rn.integers(4))]; put(p,d,L,B,0.,f,1,HULL,hc,0,sd(rn)); a=-L*.40; t=f+B*.5+3; put(p+d*a,d,10.,B*.78,f,t,1,HOUSE,0xeeeeea,0,sd(rn)); put(p+d*(a-6.5),d,4.,B*.3,f,t-1,1,POST,hc); m=5 if L>150 else 3; e=np.linspace(-L*.29,L*.35,m)
    for i,u in enumerate(e):
        put(p+d*u,d,(e[1]-e[0])*.68,min(B*.55,hw(u+8,L,B)*1.5),f,f+2.3,1,POST,[0x8a5a44,0x6f7d78,0x9b6a4a][int(rn.integers(3))])
        if i<m-1: c=u+(e[1]-e[0])/2; put(p+d*c,d,1.8,1.8,f,f+15,1,POST,0xe3dcc4); boom(p+d*c,d if rn.random()<.5 else -d,f+13,f+16,18.,1,0xe3dcc4,.9)
    put(p+d*L*.445,d,L*.045,B*.4,f,f+2,1,POST,hc)
def boom(p,d,z0,z1,l,ref,col,t=.7):
    """sloping arm as stepped pieces"""
    d=np.asarray(d); k=max(3,int(l/2.4)); 
    for i in range(k): u=(i+.5)/k; z=z0+(z1-z0)*u; put(p+d*l*u,d,l/k+.1,t,z-t/2-abs(z1-z0)/k/2,z+t/2,ref,POST,col)
def cargo(p,d,l,w,z,ref,rn,kind=None):
    """loose load: boxes, steel, covered piles, sand"""
    d=np.asarray(d); n=np.array([-d[1],d[0]]); k=kind or rn.choice(['box','box','steel','tarp','sand'])
    if k=='sand':
        for i,(a,b) in enumerate(((1,1),(.82,.78),(.58,.5),(.3,.2))): put(p,d,l*.9*a,w*.84*b,z+i*.8,z+i*.8+.8,ref,POST,[0xb79a6b,0xa58d66,0x8d8b86][int(rn.integers(1))])
        return
    m=max(1,int(l//(12.7 if k=='box' else 7.))); q=max(1,int(w//(2.6 if k=='box' else 3.4)))
    for i in range(m):
        for j in range(q):
            if rn.random()<.2: continue
            c=p+d*((i-(m-1)/2)*l/m)+n*((j-(q-1)/2)*w/q)
            if k=='box': t=int(rn.integers(1,4)); put(c,d,12.19 if rn.random()<.6 else 6.06,2.44,z,z+t*T,ref,BOX,0x8a8f94,t,sd(rn))
            else: h=float(rn.uniform(.7,2.1)); put(c,d,min(l/m*.86,rn.uniform(4,9)),min(w/q*.8,rn.uniform(1.6,3.2)),z,z+h,ref,POST,([0x7c4a35,0x8d8f90,0x6b5348] if k=='steel' else[0x3f73a6,0x4c7d5a,0xb9b4a4,0xa2713f])[int(rn.integers(4 if k=='tarp' else 3))])
def barge(p,d,L,B,rn,derrick=None,load=None):
    """harbour lighter with deckhouse at the stern, most with a derrick"""
    d=np.asarray(d); n=np.array([-d[1],d[0]]); f=float(rn.uniform(1.5,2.4)); hc=[0x4a2f28,0x2b2d30,0x5c3a2e,0x27466a,0x3b5a4c][int(rn.integers(5))]; put(p,d,L,B,0.,f,1,SCOW,hc,0,sd(rn)); hl=min(8.,L*.18); a=-L/2+hl/2+1.2; put(p+d*a,d,hl,B*.72,f,f+2.9,1,HOUSE,0xe6e4dc,0,sd(rn)); put(p+d*(a-hl*.1),d,hl*.62,B*.5,f+2.9,f+5.5,1,HOUSE,0xe6e4dc,0,sd(rn)); g=L-hl-4
    dk=rn.random()<.68 if derrick is None else derrick; x0=-L/2+hl+2.6
    if dk:
        m=p+d*(x0+1.6); h=L*.40; c=[0xc9a23a,0xb5472f,0x8d9296][int(rn.integers(3))]
        for s in(-1,1): put(m+n*s*B*.27,d,.7,.7,f,f+h,1,POST,c)
        put(m,n,B*.6,.7,f+h-.7,f+h,1,POST,c); put(m,d,2.8,B*.36,f,f+2.6,1,POST,0x6f7b80); t=rn.uniform(-.5,.5); v=d*np.cos(t)+n*np.sin(t); boom(m+d*1.2,v,f+2.6,f+h*rn.uniform(.75,1.05),L*rn.uniform(.42,.58),1,c); x0+=4.
    r=L/2-2.5-x0
    if r>8: cargo(p+d*(x0+r/2),d,r,B*.84,f,1,rn,load)
def spots(S,Q,rn,kinds,gap,share,apron=0,depth=None,taken=None):
    """vessels along quay lines; share of the berths taken exactly to rounding"""
    taken=taken if taken is not None else []; O=[]; W=S.open.difference(shapely.union_all([S.ferry,S.bridges.buffer(8),S.bld])).buffer(.4); shapely.prepare(W); B0=[]
    for a,v,l,n in Q:
        t=6.
        while True:
            c=[k for k in kinds if k[0]+12<=l-t+6 and rn.random()<=k[3]]
            if not c: 
                c=[k for k in kinds if k[0]<=l-t+4]
                if not c: break
                c=[c[0]] if l>1.5*c[0][0] else c[-1:]
            k=c[int(rn.integers(len(c)))]; B0.append((a,v,l,n,t+k[0]/2,k)); t+=k[0]+gap*rn.uniform(.8,1.4)
    k=int(round(share*len(B0))); pick=set(rn.permutation(len(B0))[:k].tolist())
    for i,(a,v,l,n,t,k) in enumerate(B0):
        if i not in pick: continue
        L,B,f,_=k; s=1 if rn.random()<.72 else -1; done=False; cand=[]
        for q in (0,8,-8,16,-16,24,-24):
            for off in(1.6,2.6,4.,6.,8.):
                p=a+v*(t+q)+n*(off+B/2); H=rect(p,v,L,B)
                if W.contains(H) and not any(H.distance(h)<(9 if L>90 else 1.5) for h in taken): cand.append((p,H,q)); break
        for p,H,q in cand[:7]:
            if S.boomt is None or L<150: break
            if L>=340: w=[(L*.17,8.)]
            elif L>=200: w=[(-L*.2-3,14.)]
            else: w=[(-L*.4,10.)]
            if not any(len(S.boomt.query(rect(p+v*s*u,v,2*r,B),predicate='intersects')) for u,r in w): break
        else:
            if cand: p,H,q=cand[0]
        if cand and not hit(H): taken.append(H); O.append((p,v*s,k))
    return O
RIVER=[(118,18.5,5.5,.25),(88,15.8,3.,.8),(68,14.,2.4,1.),(49,12.6,2.,1.)]
def riverbox(p,d,L,B,f,rn):
    """river container vessel: box hull with raked bow, house aft"""
    d=np.asarray(d); n=np.array([-d[1],d[0]]); hc=[0x27466a,0x6d2a2a,0x2b2d30,0x31604f][int(rn.integers(4))]; put(p,d,L,B,0.,f,1,HULL if L>60 else SCOW,hc,0,sd(rn)); a=-L*.42; put(p+d*a,d,L*.10,B*.74,f,f+6.,1,HOUSE,0xecebe4,0,sd(rn)); put(p+d*a,d,L*.06,B*.6,f+6.,f+8.6,1,HOUSE,0xecebe4,0,sd(rn)); ph=rn.random()*6
    for i,u in enumerate(np.arange(-L*.35+6.5,L*.36-3,13.)):
        nr=int((hw(u+6,L,B)*2-.8)//2.54); t0=2.4+1.*np.sin(i*.9+ph)+rn.normal(0,.6)
        for k in range(nr):
            t=int(np.clip(t0-(rn.random()<.3)+.5,0,4))
            if t: put(p+d*u+n*(k-(nr-1)/2)*2.54,d,12.19,2.44,f+.4,f+.4+t*T,1,BOX,0x8a8f94,t,sd(rn))
# ---------- small craft ----------
def yacht(p,d,L,rn):
    d=np.asarray(d); B=.27*L+.4; k=L/17; f=1.6*k**.8; c=[0xf2f2ef,0xf2f2ef,0xf2f2ef,0xe4e8ea,0x22334d][int(rn.integers(5))]; w=0xf4f4f1; g=0x23292e; put(p,d,L,B,0.,f,1,HULL,c,0,sd(rn)); q=p-d*L*.06; put(q,d,L*.52,B*.76,f,f+.7*k,1,HOUSE,w,0,sd(rn)); put(q,d,L*.50,B*.72,f+.7*k,f+1.35*k,1,POST,g); put(q-d*L*.03,d,L*.52,B*.78,f+1.35*k,f+1.6*k,1,HOUSE,w,0,sd(rn))
    if L>13: put(q-d*L*.04,d,L*.24,B*.56,f+1.6*k,f+2.4*k,1,HOUSE,w,0,sd(rn)); put(q-d*L*.10,d,L*.28,B*.66,f+3.2*k,f+3.35*k,1,POST,w); [put(q-d*L*.10+np.array([-d[1],d[0]])*s*B*.28,d,.35,.35,f+1.6*k,f+3.2*k,1,POST,w) for s in(-1,1)]
    return B
def sail(p,d,L,rn):
    d=np.asarray(d); B=.24*L+.7; put(p,d,L,B,0.,1.1,1,HULL,[0xf2f2ef,0xf2f2ef,0x2b4668,0x7c2c2c][int(rn.integers(4))],0,sd(rn)); put(p+d*L*.06,d,L*.34,B*.52,1.1,1.7,1,HOUSE,0xf2f2ef,0,sd(rn)); put(p+d*L*.07,d,.3,.3,1.1,1.1+L*1.28,1,POST,0xd0d4d6); put(p-d*L*.13,d,L*.38,.36,2.2,2.65,1,POST,[0x2c4a72,0x2c4a72,0x6d2430,0xdcd8c8][int(rn.integers(4))])
def sampan(p,d,L,rn):
    d=np.asarray(d); L=min(L,9.); put(p,d,L,.31*L,0.,.8,1,HULL,[0x6d4b33,0x3c6a55,0x8a6a48,0x34587a][int(rn.integers(4))],0,sd(rn)); put(p-d*L*.06,d,L*.48,.25*L,1.9,2.15,1,POST,[0x4c6f5c,0x3f73a6,0xc9c4b4,0x9d4a3a][int(rn.integers(4))]); n=np.array([-d[1],d[0]]); [put(p-d*L*.06+d*a*L*.21+n*b*L*.11,d,.22,.22,.8,1.9,1,POST,0x6d4b33) for a in(-1,1) for b in(-1,1)]
def launch(p,d,L,rn):
    d=np.asarray(d); B=.29*L; put(p,d,L,B,0.,1.4,1,HULL,[0x2d4f63,0x2b2d30,0x7a2f2a,0x2f6b57][int(rn.integers(4))],0,sd(rn)); put(p-d*L*.08,d,L*.46,B*.68,1.4,3.1,1,HOUSE,0xe6e3d8,0,sd(rn)); put(p+d*L*.06,d,L*.16,B*.54,3.1,4.7,1,HOUSE,0xe6e3d8,0,sd(rn)); put(p-d*L*.02,d,.3,.3,4.7,7.2,1,POST,0x8d9296)
def trawler(p,d,L,rn):
    """steel or wooden fishing vessel, 18 to 36 m"""
    d=np.asarray(d); n=np.array([-d[1],d[0]]); B=.235*L+.4; k=L/28; f=2.5*k; hc=[0x2e6b52,0x2a5a80,0x6a3b2a,0x7b4a30,0x35505c,0xa9a290][int(rn.integers(6))]; w=0xe9e6db; tr=[0x2e6b52,0x3a6f9c,0xb0523a,0xe9e6db][int(rn.integers(4))]
    put(p,d,L,B,0.,f,1,HULL,hc,0,sd(rn)); put(p+d*L*.33,d,L*.17,B*.6,f,f+1.*k,1,POST,hc); a=p-d*L*.10; put(a,d,L*.34,B*.66,f,f+2.5*k,1,HOUSE,w,0,sd(rn)); put(a-d*L*.02,d,L*.38,B*.76,f+2.5*k,f+2.7*k,1,POST,tr); put(a+d*L*.05,d,L*.17,B*.5,f+2.7*k,f+4.8*k,1,HOUSE,w,0,sd(rn)); put(a+d*L*.04,d,L*.20,B*.58,f+4.8*k,f+5.*k,1,POST,tr)
    put(a,d,.35,.35,f+5.*k,f+9.5*k,1,POST,0xcfc9b8); m=p+d*L*.17; put(m,d,.45,.45,f,f+10.*k,1,POST,0xcfc9b8); boom(m,-d,f+4.8*k,f+6.6*k,L*.16,1,0xcfc9b8,.35); g=p-d*L*.36; put(g+n*B*.08,d,L*.14,B*.44,f,f+1.*k,1,POST,[0x2c4a3a,0x24506a,0x5a5146][int(rn.integers(3))]); [put(g-d*L*.09+n*s*B*.34,d,.4,.4,f,f+4.6*k,1,POST,0xcfc9b8) for s in(-1,1)]; put(g-d*L*.09,n,B*.7,.4,f+4.4*k,f+4.8*k,1,POST,0xcfc9b8)
    if rn.random()<.35: put(m,d,.5,.5,f+9.6*k,f+10.*k,1,LAMP,0xffe2b0)
KIND=dict(yacht=(yacht,11,24,.31),sail=(sail,8.5,13,.31),sampan=(sampan,6.5,9,.33),launch=(launch,11,18,.30),trawler=(trawler,19,33,.255),barge=(lambda p,d,L,rn: barge(p,d,L,L*.30,rn),34,54,.30))
def fairway(S,W,Z,width):
    """open channel from every mouth of the basin to its far ends"""
    from skimage.graph import MCP_Geometric; from scipy.ndimage import distance_transform_edt as edt,label
    r=6.; b=W.bounds; nx,ny=int((b[2]-b[0])/r)+3,int((b[3]-b[1])/r)+3; X,Yy=np.meshgrid(b[0]+(np.arange(nx)-1)*r,b[1]+(np.arange(ny)-1)*r); shapely.prepare(W); M=shapely.contains_xy(W,X,Yy); wo=S.open.difference(W.buffer(2)); shapely.prepare(wo); mouth=edt(~shapely.contains_xy(wo,X,Yy))<4; mouth&=M; lb,k=label(mouth,np.ones((3,3)))
    dd=edt(np.pad(M|(edt(~M)<1.5)&shapely.contains_xy(S.open,X,Yy),1))[1:-1,1:-1]*r; cost=np.where(M,1+(45/np.maximum(dd,2))**2,-1.); o=[]
    seeds=[]
    for i in range(1,k+1):
        y,x=np.nonzero(lb==i)
        if len(y)*r>20: j=np.argmax(dd[y,x]); seeds.append((y[j],x[j]))
    if not seeds: return shapely.Polygon()
    m=MCP_Geometric(cost); c,_=m.find_costs(seeds[:1]); c=np.where(np.isfinite(c)&M&(dd>12),c,-1); ends=seeds[1:]; q=c.copy()
    for _ in range(3):
        j=np.unravel_index(np.argmax(q),q.shape)
        if q[j]<=0: break
        ends.append(j); q[np.hypot(X-X[j],Yy-Yy[j])<220]=-1
    for e in ends:
        if c[e]<0 and e not in seeds: continue
        try: t=np.array(m.traceback(e))
        except ValueError: continue
        if len(t)>4: o.append(shapely.LineString(np.c_[X[t[:,0],t[:,1]],Yy[t[:,0],t[:,1]]]).simplify(8.).buffer(width/2))
    return shapely.union_all(o)
def moor(S,Z,rn,mix,fill,width=44.,raft=(2,7),angle=None,own=False):
    """rafts of craft in rows across the basin, fairway free; along breakwaters and quays craft lie with the bow outwards"""
    W=only(Z.intersection(S.open).difference(shapely.union_all([S.ferry,S.bridges,S.bld,S.piers.buffer(7),shapely.Polygon() if own else MAR])))
    if W.area<900: return 0
    F=fairway(S,W,Z,width) if width else shapely.Polygon(); free=only(W.difference(F).buffer(-2.)); names=list(mix); pr=np.array([mix[k] for k in names]); pr=pr/pr.sum(); cnt=0; mr=np.asarray(Z.minimum_rotated_rectangle.exterior.coords); e=np.diff(mr,axis=0)[:2]; le=np.hypot(*e.T); ax=e[int(np.argmax(le))]/le.max()
    if angle is not None: ax=np.array([np.cos(np.radians(angle)),np.sin(np.radians(angle))])
    n=np.array([-ax[1],ax[0]]); shapely.prepare(free); q=np.asarray(Z.exterior.coords) if Z.geom_type=='Polygon' else np.concatenate([np.asarray(g.exterior.coords) for g in Z.geoms]); u,w=q@ax,q@n; y=w.min()+16; hd=n if rn.random()<.5 else -n; used=[]; row=0
    while y<w.max()-8:
        big=rn.random(); x=u.min()+rn.uniform(5,25); dep=0.
        ph=rn.random()*6; rowk=names[int(rn.choice(len(names),p=pr))]; h=KIND[rowk]; Lr=rn.uniform(h[1],h[2])
        while x<u.max():
            k=rowk if rn.random()<.78 else names[int(rn.choice(len(names),p=pr))]; fn,l0,l1,be=KIND[k]
            if l0>Lr*1.45: k=rowk; fn,l0,l1,be=KIND[k]
            m=int(rn.integers(raft[0],raft[1]+1)) if k in('trawler','sampan','launch') else int(rn.integers(1,4)) if k=='barge' else 1; t=rn.normal(0,.05 if m>1 else .10); v=hd*np.cos(t)+ax*np.sin(t); wob=rn.normal(0,1.8)
            for j in range(m):
                L=float(np.clip(rn.normal((l0+l1)/2,(l1-l0)/4),l0,l1)); B=be*L+1.; x+=B/2+(.5 if m>1 else 0); p=ax*x+n*(y+wob+3.5*np.sin(x/61.+ph))+v*rn.normal(0,.03)*L; x+=B/2
                if rn.random()<fill and free.contains(rect(p,v,L+1,B)) and not hit(rect(p,v,L,B-.85)): (fn(p,v,L,rn)); cnt+=1; dep=max(dep,L)
            x+=rn.uniform(9,26) if m>1 else rn.uniform(3,9) if k!='barge' else 14
        y+=max(Lr,12.)*1.12+(26. if row%2 else 7.); row+=1
    return cnt
def berthing(S,Z,rn,occ=.8,Lmax=26.,mix=(('yacht',.8),('sail',.2)),minseg=6.5):
    """craft at the pontoons of a marina, square to the walkways, finger piers alongside"""
    W=only(Z.buffer(3).intersection(S.open).difference(shapely.union_all([S.ferry,S.bridges,S.bld]))); P=S.piers.intersection(Z.buffer(15))
    if P.is_empty or W.is_empty: return 0
    seg=[]
    for g in shapely.get_parts(only(shapely.make_valid(P)).simplify(.7)).tolist():
        if g.geom_type!='Polygon': continue
        for r in[g.exterior,*g.interiors]:
            c=np.asarray(r.coords); d=np.diff(c,axis=0); L=np.hypot(*d.T); seg+=[(l,a,v/l) for a,v,l in zip(c[:-1],d,L) if l>minseg]
    seg.sort(key=lambda s:(-round(s[0],1),s[1][0],s[1][1])); tk=[]; cnt=0; Ws=W.buffer(.3); shapely.prepare(Ws); nm=[m[0] for m in mix]; pr=np.array([m[1] for m in mix]); pr=pr/pr.sum()
    for l,a,v in seg:
        n=np.array([-v[1],v[0]]); m=a+v*l/2; n=n if shapely.contains_xy(W,*(m+n*3)) else -n
        if not shapely.contains_xy(W,*(m+n*3)): continue
        ray=[r for r in(8,12,16,20,26,32,40,52,66) if shapely.contains_xy(W,*(m+n*r))]; dep=ray[-1] if ray and len(ray)==[8,12,16,20,26,32,40,52,66].index(ray[-1])+1 else(ray[0] if ray else 0); base=float(np.clip(dep/2.5,7.,Lmax)); base*=rn.uniform(.72,1.); t=1.2
        while t<l-2:
            k=nm[int(rn.choice(len(nm),p=pr))]; fn,l0,l1,be=KIND[k]; L=float(np.clip(base*rn.uniform(.82,1.12),6.5 if k in('yacht','sail') else l0,Lmax)); 
            if k=='sail': L=min(L,14.)
            B=be*L+.6; p=a+v*(t+B/2)+n*(1.+L/2); H=rect(p,n,L,B)
            if t+B>l+.6: break
            if rn.random()<occ and Ws.contains(H) and not hit(H): fn(p,n if rn.random()<.35 else -n,L,rn); cnt+=1
            t+=B+rn.uniform(.5,1.2)
    return cnt
def basin(S,x,y,r,mouth=45.):
    """sheltered water around a point: the part of the open water inside radius r that a circle of the mouth's half width cannot leave"""
    w=S.open.intersection(shapely.Point(x,y).buffer(r)); e=w.buffer(-mouth/2); g=[k for k in shapely.get_parts(e).tolist() if k.geom_type=='Polygon' and not k.is_empty]
    if not g: return only(w)
    k=min(g,key=lambda k:k.distance(shapely.Point(x,y))); return only(k.buffer(mouth/2+6).intersection(w))
# ---------- places ----------
YARD=dict(c='葵青貨櫃碼頭|盐田港$|南沙海港集装箱|南沙港区三期码头|南沙港区二期码头|南沙港区一期码头|南沙港区四期|^南沙港$|东莞港|蛇口集装箱|大铲湾集装箱|River Trade|赤湾集装箱|妈湾集装箱|新港码头|新港二期|南海国际货柜|近洋码头|花都港|三榕港|GCT|和记内陆|北滘港|顺德新港|三水南港|现代集装箱|高明港|南沙货运|中外运|肇庆新港|沥滘码头|三水港|龙沙港|小榄港|容奇港|中山港国际货柜|貨櫃場|貨櫃物流|南利货柜|貨櫃碼頭聯合|貨櫃倉|斗门港|高要港|和乐港|Yuen Fat',
          g='新沙港|高栏港|老港码头|粮食及通用|中威码头|南江码头|金港码头|永泰港务|台山公益|新南鲲|莲花山港|南港码头|东江口码头|新塘港|南庄码头|关塘码头|海星码头|Long Tong|西部政府|东沙港|物资码头')
PCWA=(963191593,589295296,943558460,458267776,912162259,912162257,1317078648,1369970977,223136844,764145303)
SEA=[k for k in SHIP]; FEED=[(215,30.,9.5,.35),(172,27.,8.,.8),(140,22.5,6.8,1.)]+RIVER[:2]; BULK=[(225,32.3,8.,.5),(190,32.,7.5,.6),(169,27.,7.,.8),(110,17.5,5.,1.)]
FISH=dict(trawler=.46,sampan=.16,launch=.14,barge=.10,yacht=.14); WORK=dict(barge=.44,launch=.22,trawler=.16,sampan=.10,yacht=.08); LEIS=dict(yacht=.62,sail=.26,sampan=.05,launch=.07); SMALL=dict(yacht=.5,sampan=.3,launch=.1,sail=.1)
# mapped basins: OSM id -> (mix, share of places, fairway m, rafts)
BASIN={963191588:('new-yau-ma-tei',WORK,.80,60,(2,6)),-15069373:('kwun-tong',WORK,.55,55,(2,5)),-13988174:('aberdeen-south',dict(trawler=.5,sampan=.12,launch=.12,yacht=.2,barge=.06),.80,48,(3,8)),-13988175:('aberdeen-west',dict(trawler=.62,sampan=.14,launch=.12,yacht=.08,barge=.04),.80,48,(3,8)),-14139891:('causeway-bay',dict(yacht=.6,sail=.2,launch=.08,sampan=.12),.78,36,(1,3)),1317078650:('rambler',WORK,.7,48,(2,5)),
 1351169555:('shuen-wan',SMALL,.6,30,(1,3)),1351171198:('shuen-wan-hoi',SMALL,.6,30,(1,3)),1351466451:('tai-mei-tuk',LEIS,.6,30,(1,2)),1377374453:('ma-wan',FISH,.5,18,(1,3)),605572363:('hongwan',dict(trawler=.9,sampan=.05,launch=.05),.80,60,(4,9)),1119737821:('nansha-19',dict(trawler=.6,sampan=.3,launch=.1),.6,40,(2,6)),-6965559:('shadi',dict(trawler=.9,sampan=.1),.55,80,(3,8)),-6965420:('guanghai',dict(trawler=.8,sampan=.2),.5,60,(3,8)),1590563584:('yau-ma-tei-small',WORK,.35,70,(1,3)),943558462:('chai-wan-basin',WORK,.35,45,(1,3)),943558456:('chai-wan-bay',WORK,.25,45,(1,3))}
# shelters with a mapped name but no outline: lon, lat, reach m, mouth m, mix, share, fairway, rafts
POINT=dict(shau_kei_wan=(114.2283,22.2822,420,60,dict(trawler=.42,sampan=.18,launch=.14,yacht=.24,barge=.02),.72,38,(2,6)),sam_ka_tsuen=(114.2352,22.2905,260,40,dict(trawler=.3,sampan=.3,launch=.2,yacht=.2),.72,26,(1,4)),to_kwa_wan=(0,0,420,70,WORK,.6,44,(1,5)),yim_tin_tsai=(0,0,420,70,SMALL,.55,36,(1,4)),hei_ling_chau=(0,0,1100,120,WORK,.36,80,(1,4),((114.0268,22.2525),(114.0264,22.2465),(114.0302,22.2417),(114.0322,22.2412),(114.0330,22.2405),(114.0386,22.2424),(114.0396,22.2445),(114.0385,22.2490),(114.0350,22.2505),(114.0310,22.2538))),cheung_chau=(0,0,620,110,dict(trawler=.5,sampan=.24,launch=.12,yacht=.14),.72,48,(2,7)),tuen_mun=(0,0,620,80,dict(trawler=.45,sampan=.2,launch=.12,yacht=.13,barge=.1),.72,48,(2,7)),
 sai_kung=(114.2722,22.3785,420,70,dict(sampan=.42,yacht=.3,launch=.18,trawler=.1),.62,40,(2,6)),yung_shue_wan=(114.1039,22.2207,260,80,dict(sampan=.5,launch=.2,yacht=.3),.5,30,(1,4)),yantian_shelter=(114.2705,22.5868,500,60,dict(trawler=.5,sampan=.3,launch=.2),.7,34,(2,6),((114.2678,22.5890),(114.2708,22.5888),(114.2713,22.5858),(114.2678,22.5853))),guishan=(113.8150,22.1445,900,80,dict(trawler=.6,sampan=.3,launch=.1),.62,46,(2,6),((113.8118,22.1418),(113.8140,22.1486),(113.8180,22.1492),(113.8176,22.1420))),guishan_east=(113.8245,22.1510,700,60,dict(trawler=.5,sampan=.3,yacht=.2),.5,44,(2,5),((113.8225,22.1482),(113.8226,22.1546),(113.8266,22.1546),(113.8268,22.1482))),pak_sha_wan=(114.2665,22.3645,700,60,LEIS,.6,44,(1,2),((114.2615,22.3685),(114.2615,22.3625),(114.2660,22.3600),(114.2715,22.3620),(114.2685,22.3665),(114.2660,22.3665))),deep_water_bay=(114.1850,22.2385,500,60,LEIS,.6,40,(1,2),((114.1815,22.2375),(114.1822,22.2395),(114.1885,22.2392),(114.1890,22.2368))),nanao=(114.4870,22.5345,420,90,dict(trawler=.4,sampan=.4,launch=.2),.5,46,(2,5)))
# fishing craft rafted at the quays of the Inner Harbour of Macau: a strip along the shore
STRIP=dict(macau_inner=((113.5290,22.1885),(113.5400,22.2070),(113.545,22.197),62,8.,dict(trawler=.72,sampan=.1,launch=.18),.62,(2,5)))
NODE=dict(to_kwa_wan=2065212814,shau_kei_wan=2065212816,sam_ka_tsuen=2065212817,yim_tin_tsai=2936285834,hei_ling_chau=6324482054,cheung_chau=6324482055,tuen_mun=6324482056)
def main():
    a=sys.argv[1:]; wr='write' in a; want=[k for k in a if k!='write']; models(); H={r['id']:r for r in pq.read_table(A+'/data/raw/ground/harbours.parquet').to_pylist()}; geo=lambda i: only(shapely.make_valid(shapely.from_wkb(H[i]['geom']))); log=[]; isM=lambda r,t: r['kind']=='a' and r['area']>=2500 and r['id'] not in BASIN and r['id'] not in PCWA and (t.get('leisure')=='marina' or t.get('landuse')=='harbour' and t.get('industrial') is None and '港' not in r['name']) and not re.search('桨板|龙舟|渡',r['name'])
    import re; nm={r['i']:r['name'] or '' for r in pq.read_table(D+'ar_names.parquet').to_pylist()}; y=np.nonzero(np.asarray(AI['cls'])==20)[0]; P={k:[only(poly(AI,AR,AV,i)) for i in y if re.search(v,nm.get(int(i),''))] for k,v in YARD.items()}; pc=[geo(i) for i in PCWA]; PC=shapely.union_all(pc)
    C=only(shapely.union_all(P['c']).difference(PC)); G=only(shapely.union_all(P['g']).difference(C.buffer(5)).difference(PC)); jobs=[]
    for t,U in(('c',C),('g',G),('p',PC)):
        for g in shapely.get_parts(U.buffer(18).buffer(-18) if t!='p' else U.buffer(60).buffer(-60)).tolist():
            if g.area<4000: continue
            lo,la=xy2ll(g.centroid.x,g.centroid.y); jobs.append((f'{t}_{lo:.3f}_{la:.3f}',t,only(g.intersection(U)),lo,la))
    global MAR; MAR=shapely.union_all([geo(i) for i,r in H.items() if isM(r,json.loads(r['tags']))])
    TK=[]                                                           # every berthed vessel, for the craft in the basins
    for n,t,g,lo,la in sorted(jobs,key=lambda j:j[0]):
        if want and not any(k in n for k in want): continue
        k0=len(OUT); rn=np.random.default_rng(zlib.crc32(n.encode())); S=Site(g.bounds); Q=S.quays(g); L=sum(q[2] for q in Q); rtt=abs(lo-113.941)<.006 and abs(la-22.363)<.006; deep=not rtt and (bool(S.boom) or any(q[2]>420 for q in Q) and t=='c' and L>900)
        nb=ns=0
        if t=='c':
            nb=yard(S,g,Q,rn,46. if deep else 24.,.88 if deep else .74,5 if deep else 4); big=[q for q in Q if q[2]>=175]; sm=[q for q in Q if q[2]<175]
            for q,kk,gap in((big,SEA if deep else RIVER+FEED[2:3] if rtt else FEED,24.),(sm,RIVER,9.)):
                for p,d,k in spots(S,q,rn,kk,gap,.67,taken=TK):
                    if k[0]>125: ship(S,p,d,k[0]*rn.uniform(.96,1.),k[1],k[2],rn)
                    else: riverbox(p,d,k[0],k[1],k[2],rn)
                    ns+=1
        elif t=='g':
            nb=yard(S,g,Q,rn,30.,.72,3,False,True)
            for p,d,k in spots(S,Q,rn,BULK,18.,.55,taken=TK): (bulker(S,p,d,k[0],k[1],k[2],rn) if k[0]>100 else barge(p,d,k[0],k[1],rn)); ns+=1
        else: nb,ns=pcwa(S,g,Q,rn,TK)
        log.append((n,round(lo,3),round(la,3),'stacks',nb,'ships',ns,'quay m',int(L),'records',len(OUT)-k0)); print(*log[-1],flush=True)
    for i,v in BASIN.items():
        if want and not any(k in v[0] for k in want): continue
        k0=len(OUT); g=geo(i); S=Site(g.bounds,300.); rn=np.random.default_rng(zlib.crc32(v[0].encode())); g=only(g.intersection(S.open)); tk=shapely.union_all([h for h in TK if h.intersects(g)]).buffer(24); c=moor(S,only(g.difference(tk)),rn,v[1],v[2],v[3],v[4]); print(v[0],'craft',c,'records',len(OUT)-k0,flush=True)
    for n,v in POINT.items():
        if want and n not in want: continue
        q=shapely.from_wkb(H[NODE[n]]['geom']) if n in NODE else shapely.Point(ll2xy(v[0],v[1])); x,y=q.x,q.y; k0=len(OUT); S=Site((x-v[2],y-v[2],x+v[2],y+v[2]),150.); g=only(shapely.Polygon([ll2xy(*c) for c in v[8]]).intersection(S.open)) if len(v)>8 else basin(S,x,y,v[2],v[3]); rn=np.random.default_rng(zlib.crc32(n.encode())); c=moor(S,g,rn,v[4],v[5],v[6],v[7]); print(n,'ha',round(g.area/1e4,1),'craft',c,'records',len(OUT)-k0,flush=True)
    for n,v in STRIP.items():
        if want and n not in want: continue
        k0=len(OUT); a,b,c=(np.array(ll2xy(*q)) for q in v[:3]); S=Site((*np.minimum(a,b),*np.maximum(a,b)),400.); land=min(shapely.get_parts(S.land).tolist(),key=lambda g:g.distance(shapely.Point(c))); d=b-a; ang=np.degrees(np.arctan2(d[1],d[0])); m=shapely.LineString([a,b]).buffer(330.,cap_style='flat'); g=only(land.buffer(v[3]).intersection(S.open).intersection(m)); rn=np.random.default_rng(zlib.crc32(n.encode())); c=moor(S,g,rn,v[5],v[6],0.,v[7],ang); print(n,'craft',c,'records',len(OUT)-k0,flush=True)
    big=[(i,geo(i).buffer(5)) for i,r in H.items() if isM(r,json.loads(r['tags']))]
    for i,r in H.items():
        t=json.loads(r['tags'])
        if not isM(r,t) or any(j!=i and g.area>1.3*r['area'] and g.contains(geo(i)) for j,g in big): continue
        if want and str(i) not in want: continue
        k0=len(OUT); g=geo(i); S=Site(g.bounds,250.); rn=np.random.default_rng(abs(i)%2**32); c=berthing(S,g,rn) or (moor(S,g,rn,LEIS,.6,34.,(1,2),None,True) if g.intersection(S.open).area>15000 else 0); print('marina',i,r['name'][:30],'craft',c,'records',len(OUT)-k0,flush=True)
    Z=np.array(OUT,DT) if OUT else np.zeros(0,DT); cx,cy=np.floor(Z['x']/512).astype(int),np.floor(Z['y']/512).astype(int); Z=Z[np.lexsort((Z['z0'],Z['y'],Z['x'],cy,cx))]; print(len(Z),'records',Z.nbytes/1e6,'MB',np.bincount(Z['kind']))
    f=D+'port_items.npy' if wr and not want else A+'/data/tmp_ground/port_test.npy'; np.save(f+'.new.npy',Z); import os; os.replace(f+'.new.npy',f); print(f)
def pcwa(S,g,Q,rn,TK):
    """public cargo working area: low stacks, loose cargo and lorries on the quay, derrick lighters alongside"""
    free=g.buffer(34.).intersection(S.land).difference(shapely.union_all([S.hard,S.roads,S.green,S.pts,S.bridges.buffer(1)])).buffer(-1.); used=[]; nb=0; shapely.prepare(free); ql=[(shapely.LineString([a,a+v*l]),v,n) for a,v,l,n in Q]
    if not ql: return 0,0
    for a,v,l,n in Q:
        for r in range(5):                                              # strips behind the quay edge: 9 m working lane, then cargo with lanes between
            t=6.; dist,wd=(9.6,6.) if r==0 else(20.+(r-1)*15.5,9.)
            while t<l-8:
                L=float(rn.choice([13.,19.,26.])); p=a+v*(t+L/2)-n*dist; t+=L+(rn.uniform(3,6) if rn.random()<.75 else rn.uniform(14,30)); R=rect(p,v,L,wd)
                if rn.random()<.80 and free.contains(R) and not any(R.distance(h)<2.5 for h in used): cargo(p,v,L-1,wd-.6,0.,0,rn); used.append(R); nb+=1
        for t in np.arange(18,l-18,31.):
            p=a+v*t-n*4.6; R=rect(p,v,17.5,2.8)
            if rn.random()<.42 and free.buffer(1.).contains(R) and not any(R.distance(h)<.8 for h in used): truck(p,v if rn.random()<.5 else -v,rn,rn.random()<.6); used.append(R)
    ns=0
    for p,d,k in spots(S,Q,rn,[(54,16.,2.,.6),(45,14.,2.,1.),(38,12.,1.8,1.)],7.,.85,taken=TK):
        barge(p,d,k[0],k[1],rn,None if rn.random()<.3 else True); ns+=1
        n=np.array([-d[1],d[0]])                                        # second lighter outside the first
        n=n if S.open.contains(shapely.Point(p+n*(k[1]*1.5))) and not S.land.contains(shapely.Point(p+n*(k[1]*1.5))) else -n; q=p+n*(k[1]+13)/1.; H=rect(p+n*(k[1]/2+7.2),d,42,12.6)
        if rn.random()<.5 and S.open.contains(H) and not any(H.distance(h)<1. for h in TK if h is not None and h.distance(H)<40 and not h.contains(shapely.Point(p))) and H.distance(S.ferry)>0 and not hit(H): barge(p+n*(k[1]/2+7.2),d if rn.random()<.7 else -d,42,12.2,rn); TK.append(H); ns+=1
    return nb,ns
if __name__=='__main__': main()
