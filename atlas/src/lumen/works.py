"""works.py: building sites near the camera. The outline is mapped (class 39 of ar_items: OSM landuse construction / brownfield, docs/ground.md, q 1; data/derived/works_osm.parquet: OSM building=construction over 1,500 m2, q 1,
written by python3 src/lumen/works.py); hoarding, plant, pipes,
spoil heaps, site offices and lamps inside are set by rule (q 3). No names, no lettering."""
import os,numpy as np,shapely
D='/home/user/prd-atlas/data/derived/'
def hx(h): c=np.array([h>>16&255,h>>8&255,h&255])/255.; return tuple(np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4))
def sites(cx,cy,far,mina=250.):
    I=np.load(D+'ar_items.npy',mmap_mode='r'); R=np.load(D+'ar_rings.npy',mmap_mode='r'); V=np.load(D+'ar_verts.npy',mmap_mode='r'); o=[]
    for i in np.nonzero((np.asarray(I['cls'])==39)&(I['x0']<cx+far)&(I['x1']>cx-far)&(I['y0']<cy+far)&(I['y1']>cy-far)&(I['area']>mina))[0]:
        r=R[I['ring0'][i]:I['ring0'][i]+I['nring'][i]]; g=shapely.Polygon(V[r[0][0]:r[0][0]+r[0][1],:2],[V[a:a+c,:2] for a,c in r[1:] if c>2]).buffer(0)
        if not g.is_empty: o.append((g,int(I['seed'][i])))
    if os.path.exists(D+'works_osm.parquet'):       # buildings that OSM maps as under construction: a site, where it is not mapped as one already
        import pandas as pd; U=shapely.union_all([g for g,_ in o]) if o else shapely.Polygon()
        for w,k in zip(*[pd.read_parquet(D+'works_osm.parquet')[c] for c in('wkb','id')]):
            g=shapely.make_valid(shapely.from_wkb(w)); b=g.bounds
            if b[0]<cx+far and b[2]>cx-far and b[1]<cy+far and b[3]>cy-far:
                g=g.difference(U.buffer(1.)); g=shapely.union_all([q for q in(g.geoms if hasattr(g,'geoms') else [g]) if q.geom_type=='Polygon' and q.area>mina])
                if not g.is_empty: o.append((g,int(k)%100003))
    return o
def write():
    import osmium,sys,pandas as pd; sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy; fab=osmium.geom.WKBFactory(); R=[]
    class H(osmium.SimpleHandler):
        def area(s,a):
            if a.tags.get('building')!='construction' or a.tags.get('min_height') : return
            try: g=shapely.from_wkb(fab.create_multipolygon(a),)
            except Exception: return
            g=shapely.transform(g,lambda q: np.stack(ll2xy(q[:,0],q[:,1]),1))
            if g.area>1500: R.append(dict(id=a.orig_id(),wkb=shapely.to_wkb(g),name=a.tags.get('name') or '',area=g.area))
    H().apply_file('/home/user/prd-atlas/data/raw/osm/prd.osm.pbf',locations=True); pd.DataFrame(R).to_parquet(D+'works_osm.parquet'); print(len(R),'buildings under construction over 1,500 m2')
def draw(c,far=1000.):
    """c: O C infr zat pm obox add bldmask (x, y -> a house stands there) LG ldtype"""
    O,C,zat,pm,obox=c['O'],c['C'],c['zat'],c['pm'],c['obox']; S=[(shapely.affinity.translate(g,-O[0],-O[1]),s) for g,s in sites(O[0]+C[0],O[1]+C[1],far)]; S=[(g,s) for g,s in S if g.distance(shapely.Point(*C))<far]
    if not S: return {}
    n=dict(sites=len(S)); steel=pm(hx(0x5c6062)); dark=pm(hx(0x2b2c2d)); yel=[pm(hx(q)) for q in(0xc9952a,0xb9672a,0xc4a23c)]; cab=pm(hx(0x3a464c)); soil=pm(hx(0x7d6650)); trench=pm(hx(0x3b3128)); pipe=[pm(hx(q)) for q in(0x4a6f86,0x8c8d88,0x6e5a49)]; off=[pm(hx(q)) for q in(0xb9bcb8,0x8fa0a6,0xc3bca6)]
    FC=[[pm(tuple(np.array(hx(q))*k)) for k in(.92,1.,1.07)] for q in(0x4f7a62,0x9aa3a6,0x56728a,0xb5b2a6)]; red,wht=pm(hx(0xa8432f)),pm(hx(0xc9c8c0)); B={}
    def box(x,y,z,l,w,h,a,m): B.setdefault(m,[]).append((x,y,z,l/2,w/2,h/2,np.cos(a),np.sin(a)))
    T=[]; TI=[]
    def tris(t,m): T.append(np.asarray(t,float).reshape(-1,3,3)); TI.append(np.full(len(T[-1]),m))
    def beam(p,q,w,h,m):   # sloping bar between two points
        p,q=np.array(p,float),np.array(q,float); d=q-p; d/=np.linalg.norm(d); s=np.cross(d,[0,0,1.]); s/=max(np.linalg.norm(s),1e-6); u=np.cross(s,d); k=[p+s*a*w/2+u*b*h/2 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; e=[v+(q-p) for v in k]
        for i in range(4): j=(i+1)%4; tris([[k[i],k[j],e[j]],[k[i],e[j],e[i]]],m)
        tris([[k[0],k[1],k[2]],[k[0],k[2],k[3]],[e[0],e[1],e[2]],[e[0],e[2],e[3]]],m)
    def digger(x,y,a,rn):
        m=yel[int(rn.integers(3))]; z=float(zat(np.array([x]),np.array([y]))[0]); f=np.array([np.cos(a),np.sin(a)]); s=np.array([-f[1],f[0]]); b=a+rn.uniform(-1.2,1.2); g=np.array([np.cos(b),np.sin(b)]); t=np.array([-g[1],g[0]])
        for k in(-1,1): box(*(np.array([x,y])+s*k*1.15),z+.42,3.9,.6,.84,a,dark)
        box(x,y,z+.95,1.6,1.4,.3,a,dark); box(*(np.array([x,y])-g*.75),z+1.65,2.7,2.5,1.1,b,m); box(*(np.array([x,y])-g*1.9),z+1.6,.7,2.5,1.2,b,dark); box(*(np.array([x,y])+g*1.0+t*.7),z+2.05,1.7,1.0,1.75,b,cab); box(*(np.array([x,y])+g*1.0+t*.7),z+2.96,1.8,1.1,.08,b,m)
        P=lambda r,h,o=-.25: [*(np.array([x,y])+g*r+t*o),z+h]; r=rn.uniform(.8,1.1); beam(P(.9,1.5),P(3.2*r,4.3),.42,.55,m); beam(P(3.2*r,4.3),P(5.5*r,3.6),.40,.48,m); beam(P(5.4*r,3.9),P(6.6*r,1.3),.34,.42,m); beam(P(1.5,2.1),P(3.4*r,3.9),.12,.14,steel); box(*(np.array([x,y])+g*6.7*r+t*-.25),z+.85,.9,1.05,.85,b,dark)
    def heap(x,y,r,h,rn):
        a=np.linspace(0,2*np.pi,15)[:-1]; z=float(zat(np.array([x]),np.array([y]))[0]); q=[np.c_[x+np.cos(a)*r*k*rn.uniform(.85,1.12,14),y+np.sin(a)*r*k*rn.uniform(.85,1.12,14),z+h*v+rn.uniform(-.05,.05,14)*h*(v>0)] for k,v in((1,-.05),(.6,.55),(.22,.95))]; top=np.array([x,y,z+h])
        for p,o in zip(q,q[1:]): j=np.roll(np.arange(14),-1); tris(np.concatenate([np.stack([p,p[j],o[j]],1),np.stack([p,o[j],o],1)]),soil)
        j=np.roll(np.arange(14),-1); tris(np.stack([q[-1],q[-1][j],np.repeat(top[None],14,0)],1),soil)
    U=shapely.union_all([g for g,_ in S]); lamp=[]; np_=0; hit=c['bldmask']; RG=np.array([[0,0]]+[[np.cos(a)*k,np.sin(a)*k] for k in(.5,1.) for a in np.arange(8)*np.pi/4])
    for g,s in S:
        rn=np.random.default_rng(s); far_=g.distance(shapely.Point(*C)); fc=FC[int(rn.integers(4))]
        for p in(g.geoms if hasattr(g,'geoms') else [g]):
            e=p.buffer(-.35,join_style='mitre')
            for q in(e.geoms if hasattr(e,'geoms') else [e]):
                if q.is_empty: continue
                v=np.asarray(shapely.geometry.polygon.orient(q).exterior.coords); gate=rn.uniform(0,q.exterior.length); run=0.
                for a,b in zip(v[:-1],v[1:]):
                    L=np.hypot(*(b-a)); k=max(int(round(L/2.4)),1); an=np.arctan2(*(b-a)[::-1]); w=L/k
                    if L<.3: run+=L; continue
                    u=(np.arange(k)+.5)/k; m_=a+(b-a)*u[:,None]; z=zat(m_[:,0],m_[:,1]); o=m_+np.array([(b-a)[1],-(b-a)[0]])/L*1.2; shared=shapely.contains_xy(U,o[:,0],o[:,1])
                    shared|=hit(m_[:,0],m_[:,1])
                    for i in np.nonzero(~shared)[0]:
                        if abs(run+u[i]*L-gate)<4.: continue        # an opening of 8 m for lorries
                        box(*m_[i],z[i]+1.2,w-.02,.05,2.4,an,fc[int(rn.choice(3,p=[.2,.65,.15]))]); np_+=1
                        if far_<500: box(*(m_[i]-(b-a)/L*w/2),z[i]+1.23,.08,.10,2.46,an,steel)
                    run+=L
            q=p.buffer(-5.)
            if q.is_empty or q.area<60: continue
            R=shapely.minimum_rotated_rectangle(p); w=np.asarray(R.exterior.coords); w=max(((w[1]-w[0]),(w[2]-w[1])),key=lambda d:np.hypot(*d)); ax=np.arctan2(w[1],w[0]); b_=q.bounds; used=[]
            def spot(r,tries=60):
                for _ in range(tries):
                    x,y=rn.uniform(b_[0],b_[2]),rn.uniform(b_[1],b_[3])
                    if q.contains(shapely.Point(x,y).buffer(r*.7)) and all(np.hypot(x-a,y-b)>r+k for a,b,k in used) and not hit(x+r*RG[:,0],y+r*RG[:,1]).any(): used.append((x,y,r)); return x,y
            A=min(q.area,90000.); kA=max(1.,A/30000.)
            # trenches for mains with pipes beside them, along the long side
            for _ in range(int(np.clip(A/900,1,14*kA))):
                t=spot(7.)
                if t is None: continue
                l=rn.uniform(9,15); an=ax+(np.pi/2 if rn.random()<.25 else 0); z=float(zat(np.array([t[0]]),np.array([t[1]]))[0]); f=np.array([np.cos(an),np.sin(an)]); sd=np.array([-f[1],f[0]]); box(*t,z+.03,l,1.7,.06,an,trench)
                for k in(-1,1): box(*(np.array(t)+sd*k*.95),z+.35,l,.06,.9,an,steel)
                m=pipe[int(rn.integers(3))]
                for k in range(int(rn.integers(2,6))): box(*(np.array(t)+sd*(1.8+k*.5)),z+.28,6.,.42,.42,an,m)
                for k in np.arange(-l/2,l/2,1.6): box(*(np.array(t)+f*k-sd*2.1),z+.45,1.5,.35,.9,an,red if int(round((k+l/2)/1.6))%2 else wht)
            for _ in range(int(np.clip(A/1500,1,8*kA))):
                t=spot(6.)
                if t: digger(*t,rn.uniform(0,6.28),rn)
            for _ in range(int(np.clip(A/1300,1,9*kA))):
                t=spot(5.)
                if t: heap(*t,rn.uniform(2.6,4.6),rn.uniform(1.2,2.4),rn)
            for _ in range(int(np.clip(A/2500,1,4*kA))):   # site offices: cabins of 6 x 2.4 m, one or two high
                t=spot(9.)
                if t is None: continue
                z=float(zat(np.array([t[0]]),np.array([t[1]]))[0]); f=np.array([np.cos(ax),np.sin(ax)]); sd=np.array([-f[1],f[0]]); m=off[int(rn.integers(3))]
                for i in range(int(rn.integers(2,4))):
                    for h in range(int(rn.integers(1,3))): o=np.array(t)+sd*(i-1)*2.5; box(*o,z+1.35+h*2.65,6.,2.4,2.6,ax,m); box(*(o+f*3.01),z+1.6+h*2.65,.04,1.1,.9,ax,cab)
                lamp.append([*(np.array(t)+f*3.4),z+3.,9.,9.,8.6,2])
            for _ in range(int(np.clip(A/4000,1,3*kA))):   # a lighting mast that stays on at night
                t=spot(2.)
                if t: z=float(zat(np.array([t[0]]),np.array([t[1]]))[0]); box(*t,z+3.5,.12,.12,7.,0,steel); box(*t,z+7.,1.2,.3,.35,ax,steel); lamp.append([t[0]+.45*np.cos(ax),t[1]+.45*np.sin(ax),z+6.7,120.,117.,108.,0])
    for m,l in B.items(): l=np.array(l); obox(l[:,:3],l[:,3:6],l[:,6],l[:,7],m)
    if T: c['add'](np.concatenate(T),0,np.concatenate(TI))
    if lamp:
        L=np.array(lamp); r=np.zeros(len(L),c['ldtype']); r['p']=L[:,:3]; r['e']=L[:,3:6]; r['k']=L[:,6]; r['r']=.10; r['n'][:,2]=-1; c['LG'].append(r)
    return dict(n,hoarding=np_,solids=sum(map(len,B.values())),triangles=sum(map(len,T)),lamps=len(lamp))
if __name__=='__main__': write()
