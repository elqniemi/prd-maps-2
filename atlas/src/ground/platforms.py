"""platforms.py check | write | lamps | tiles: platforms of underground stations stay off the ground.
OpenStreetMap maps the platforms of metro stations as areas, most with a negative layer. The renderer paints every area of class 51 at street level, so they lay as pale strips on roads and lawns.
Rule: classes.platform_below (negative layer or level, or named in data/stations/underground_platforms.json; bus stops and platforms at grade or on viaducts stay). build.py uses the same rule.
check  prints what goes and what stays, against the tracks with solved heights (rail_phys)
write  sets cls 0 in ar_items.npy (data/derived and data/staging_edge); nothing else in the row changes, no row moves. Old tables: data/tmp_ground/platforms_before
lamps  takes the platform lamps of these areas (lights.py, kind 9, grid of 9 m) out of lights.npy, renumbers lights_tiles, lights_changed_walls and light_row of ground_shift*; rows of the old edge table: lights_platform_dropped_rows.npy
tiles  data/derived/platform_tiles.json: per sheet the tiles [col, row] whose picture changes"""
import os,sys,json,time,numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/common',A+'src/ground']; from classes import area_class,platform_below
D=A+'data/derived/'; ST=A+'data/staging_edge/'; BK=A+'data/tmp_ground/platforms_before/'; UP={d['id']*2+(d['kind']=='r') for d in json.load(open(A+'data/stations/underground_platforms.json'))}; hsh=lambda i:(int(i)*2654435761)&0xffffffff
def osm():
    """{seed: (id, tags, goes)} of all platforms"""
    o={}
    for f in('','edge_W/','edge_S/'):
        p=A+'data/raw/ground/'+f+'areas.parquet'
        if not os.path.exists(p): continue
        for b in pq.ParquetFile(p).iter_batches(60000,columns=['id','k','tags']):
            for i,k,t in zip(b['id'].to_pylist(),b['k'].to_pylist(),b['tags'].to_pylist()):
                if 'platform' in t:
                    t=json.loads(t)
                    if area_class(k,t)==51: assert o.get(hsh(i),(i,))[0]==i; o[hsh(i)]=(i,t,platform_below(i,t,UP))
    return o
def old(d): p=BK+('edge_' if d==ST else '')+'ar_items.npy'; return np.load(p if os.path.exists(p) else d+'ar_items.npy')
def rows(d,O=None):
    """rows of the table (state before the change) that go"""
    I=old(d); O=O or osm(); k=np.flatnonzero(I['cls']==51); s=[O[int(v)] for v in I['seed'][k]]; return I,k[np.array([q[2] for q in s])],k,s
def poly(I,R,V,i): q=[V[a:a+n] for a,n in R[I['ring0'][i]:I['ring0'][i]+I['nring'][i]]]; return shapely.make_valid(shapely.Polygon(q[0],q[1:]))
def check():
    I,g,k,s=rows(ST); R,V=(np.load(ST+f'ar_{n}.npy',mmap_mode='r') for n in('rings','verts')); P=np.load(D+'rail_phys.npy'); Q=np.load(D+'rail_phys_attr.npy'); H=json.load(open(D+'rail.json'))['phys']; a=np.concatenate([np.arange(p['v0'],p['v0']+p['nv']-1) for p in H if p['rail']!='tram']); L=shapely.linestrings(np.stack([P[a,:2],P[a+1,:2]],1)); T=STRtree(L); st=set(g.tolist()); c={}
    for i,(o,t,x) in zip(k,s):
        b=poly(I,R,V,i).buffer(8); q=T.query(b,predicate='intersects'); m=shapely.length(shapely.intersection(L[q],b)); f=float(m[Q[a[q],0]==1].sum()/m.sum()) if m.sum()>5 else -1; n='no track' if f<0 else 'tunnel only' if f>.995 else 'no tunnel' if f<.005 else 'both'; c[(bool(x),n)]=c.get((bool(x),n),0)+1
    print('class 51:',len(k),'goes',len(g),'of these from the list',sum(o in UP and x for o,t,x in s),'by layer or level',sum(o not in UP and x for o,t,x in s),'| stays although listed',sum(o in UP and not x for o,t,x in s)); [print('goes ' if q[0] else 'stays',q[1],n) for q,n in sorted(c.items())]
def write():
    O=osm()
    for d in(D,ST):
        b=BK+('edge_' if d==ST else '')+'ar_items.npy'; I,g,k,_=rows(d,O); assert (np.load(d+'ar_items.npy',mmap_mode='r')==I).all(),'already written'
        if not os.path.exists(b): os.link(d+'ar_items.npy',b)
        J=I.copy(); J['cls'][g]=0; np.save(d+'ar_items.npy.new.npy',J); os.replace(d+'ar_items.npy.new.npy',d+'ar_items.npy')
        x=np.fromfile(b,'u1'); y=np.fromfile(d+'ar_items.npy','u1'); w=np.flatnonzero(x!=y); print(d,'rows',len(I),'changed bytes',len(w),'= rows',len(g),'| only 51 -> 0:',bool((x[w]==51).all() and (y[w]==0).all()),'| same size',len(x)==len(y),'| left of class 51',int((J['cls']==51).sum()))
def lamprows():
    """rows of the edge table of lamps that stand on the 9 m grid of a platform that goes, and on none that stays"""
    I,g,k,_=rows(ST); R,V=(np.load(ST+f'ar_{n}.npy',mmap_mode='r') for n in('rings','verts')); st=set(g.tolist()); M=np.load(BK+'edge_lights.npy' if os.path.exists(BK+'edge_lights.npy') else ST+'lights.npy',mmap_mode='r'); r=np.flatnonzero(np.asarray(M['kind'])==9); C={}
    key=lambda x,y:list(zip(np.round(np.asarray(x,'f4').astype('f8')*50).astype(int).tolist(),np.round(np.asarray(y,'f4').astype('f8')*50).astype(int).tolist()))
    for i in k:                                                                # same grid as lights.py
        p=shapely.Polygon(V[R[I['ring0'][i]][0]:][:R[I['ring0'][i]][1]]); xx,yy=[z.ravel() for z in np.meshgrid(np.arange(I['x0'][i]+4.5,I['x1'][i],9),np.arange(I['y0'][i]+4.5,I['y1'][i],9))]; m=shapely.contains_xy(p,xx,yy) if len(xx) else np.zeros(0,bool); xx,yy=xx[m],yy[m]
        if not len(xx): q=p.representative_point(); xx,yy=[q.x],[q.y]
        for q in key(xx,yy): C.setdefault(q,[0,0])[int(i in st)]+=1
    n=0; o=[]
    for j,q in zip(r,key(M['x'][r],M['y'][r])):
        z=next((C[w] for w in((q[0]+a,q[1]+b) for a in(0,-1,1) for b in(0,-1,1)) if w in C),None)
        if z is None: n+=1
        elif z[1] and not z[0]: o.append(j)
        elif z[1] and z[0]: z[0]-=1                                            # one lamp stays for the platform that stays
    print('lamps of kind 9',len(r),'without a platform grid',n,'go',len(o)); return np.array(o),M
def lamps():
    r,_=lamprows(); F=[D+'lights.npy',ST+'lights.npy',D+'lights_tiles.npy',D+'lights_changed_walls.npy']; G=[D+n+'.npz' for n in('ground_shift_1226','ground_shift_main_1226')]; b=lambda f:BK+('edge_' if f.startswith(ST) else '')+os.path.basename(f)
    if os.path.exists(b(F[0])): sys.exit('lamps are out already')
    L,M,T,W=(np.load(f,mmap_mode='r') for f in F); assert (np.asarray(M[:len(L)])==np.asarray(L)).all() and not np.isin(W['row'],r).any()
    k=np.zeros(len(M),bool); k[r]=True; kl=k[:len(L)]; a,m=L[~kl],M[~k]; t0=np.repeat(np.arange(T[...,0].size),T.reshape(-1,2)[:,1]); assert len(t0)==len(L); c=np.bincount(t0[~kl],minlength=T[...,0].size); t=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(T.shape).astype(T.dtype); w=W.copy(); w['row']-=np.searchsorted(r,W['row']).astype(w['row'].dtype); assert (a[w['row']]==L[W['row']]).all() and (m[:len(a)]==a).all() and t[...,1].sum()==len(a)
    Z=[]
    for f in G:
        z=dict(np.load(f)); g=~np.isin(z['light_row'],r); z={q:(v[g] if q[:5]=='light' else v) for q,v in z.items()}; q=z['light_row']; z['light_row']=(q-np.searchsorted(r,q)).astype(q.dtype); assert (m[z['light_row']]==M[q]).all(); Z.append(z); print(os.path.basename(f),'lamps',int(g.sum()),'of',len(g))
    for f in F+G: os.link(f,b(f))
    X=dict(zip(F,(a,m,t,w))); X[D+'lights_platform_dropped_rows.npy']=r.astype('i4')
    for f,x in X.items(): np.save(f+'.new.npy',x)
    for f,z in zip(G,Z): np.savez(f+'.new.npz',**z)
    for f in X: os.replace(f+'.new.npy',f)
    for f in G: os.replace(f+'.new.npz',f)
    print('derived',len(L),'->',len(a),'edge',len(M),'->',len(m))
def tiles():
    from proj import Camera
    I,g,_,_=rows(ST); R,V=(np.load(ST+f'ar_{n}.npy',mmap_mode='r') for n in('rings','verts')); r,M=lamprows(); P=Camera(12,55,5.,1.0,-157286.4,104857.6); K=json.load(open(A+'src/carto/products/tiles.json'))['grids']
    f=lambda n: np.load((ST if os.path.exists(ST+'bld_items.npy') else D)+f'bld_{n}.npy',mmap_mode='r'); B,BR,BV=f('items'),f('rings'),f('verts'); bb=[np.asarray(B[q]) for q in('x0','y0','x1','y1')]
    import rasterio; z=rasterio.open(ST+'dem_30.tif' if os.path.exists(ST+'dem_30.tif') else D+'dem_30.tif'); H=lambda x,y: max(float(next(z.sample([(x,y)]))[0]),0.)
    N=[]; X=np.c_[M['x'][r],M['y'][r]].astype('f8'); LT=STRtree(shapely.points(X)); near={}
    x0=min(I['x0'][g])-60; 
    for i in g:
        p=poly(I,R,V,i); b=p.bounds; k=np.flatnonzero((bb[0]<b[2]+1)&(bb[2]>b[0]-1)&(bb[1]<b[3]+1)&(bb[3]>b[1]-1)); u=shapely.union_all([poly(B,BR,BV,j) for j in k]) if len(k) else shapely.Polygon(); c=p.representative_point(); N.append((p,p.difference(u),H(c.x,c.y),u))
    lit=[]                                                                     # lamps outside every building
    for p,_,h,u in N:
        for j in LT.query(p.buffer(.1),predicate='intersects'):
            if not u.contains(shapely.Point(X[j])): lit.append((X[j],h))
    def hit(p,h,s,m,up=(0.,1.1)):                                              # tiles of a polygon on the page, exact
        t=set()
        for q in shapely.get_parts(p):
            if q.geom_type!='Polygon' or q.area<1: continue
            w=np.asarray(q.exterior.coords); pg=[]
            for e in up: U,W=P.uv(w[:,0],w[:,1],np.full(len(w),h+e)); pg.append(np.c_[(U-P.u0)/s,(P.v0-W)/s])
            G=shapely.MultiPoint(np.concatenate(pg)).convex_hull if len(up)>1 else shapely.Polygon(pg[0]); a,b,c,d=G.bounds; t|={(i,j) for i in range(int(a//1),int(c//1)+1) for j in range(int(b//1),int(d//1)+1) if G.intersects(shapely.box(i,j,i+1,j+1))}
        return t
    out={}
    for n,q in K.items():
        m=q['m_per_px']; s=2048*m; ok={(c,r_) for r_,a,b in q['runs'] for c in range(a,b+1)}; day,night,hid=set(),set(),set()
        for p,v,h,u in N:
            a=hit(p,h,s,m)
            if v.area>max(4.,20*m*m): day|=hit(v.buffer(3.),h,s,m)                  # 3 m for the shadow of the 1.1 m edge
            else: hid|=a
        for x,h in lit: night|=hit(shapely.Point(x).buffer(30.,4),h,s,m,(0.,4.2))
        day&=ok; day|=(hid&ok) if m<3 else set(); night=(night&ok)|day;   # a footprint need not hide the ground (Mei Foo: the box of the station is drawn as park)
        out[n]=dict(day=sorted(map(list,day)),night=sorted(map(list,night)),hidden=sorted(map(list,(hid&ok)-night))); print(f"{n:12s} of {len(ok):6d} day {len(day):4d} night {len(night):4d} touched but hidden by buildings {len((hid&ok)-night)}",flush=True)
    json.dump(dict(note=__doc__.split('\n')[0]+' day = the ground outside the buildings changes; night = also the light of the lamps that go; hidden = below buildings or too small to see at this scale, no new drawing needed (overview). Tiles [col, row] of each sheet.',platforms=len(g),lamps=len(r),lamps_outdoor=len(lit),tiles=out),open(D+'platform_tiles.json.tmp','w')); os.replace(D+'platform_tiles.json.tmp',D+'platform_tiles.json')
if __name__=='__main__': dict(check=check,write=write,lamps=lamps,tiles=tiles,lamprows=lamprows)[sys.argv[1]]()
