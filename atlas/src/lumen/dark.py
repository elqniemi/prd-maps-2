"""dark.py: places without street lighting. Rule lamps (q 2) on service roads, footways, paths and steps are left out inside country parks, nature reserves and large woodland (OSM outlines), unless a building stands within 40 m or the way itself is tagged lit=yes. Mapped lamps and the official posts of Hong Kong stay.
Used by lights.py. `lights.py dark` lists the lamps of the finished tables that stand in the dark (data/tmp_ground/lights_dropped.npy); `dark.py write` takes these rows out of lights.npy
(data/derived and data/staging_edge) and in the same step renumbers what refers to rows: lights_tiles.npy and lights_changed_walls.npy. Old row numbers: lights_dropped_rows.npy. They also mark that the rule has been applied. `write` puts a backup into data/tmp_ground/lights_before."""
import os,sys,json,re,numpy as np,shapely,pyarrow.parquet as pq
A='/home/user/prd-atlas/'; D=A+'data/derived/'; CLS=(7,10,11,12); MINWOOD=200000.; NOT={16505283}   # Victoria Harbour is a protected area by law of 1997, but no dark place
def zones():
    """list of polygons: protected land, and woodland or scrub over 20 ha without the parks, schools and pitches inside it"""
    Z=[]; P=pq.ParquetFile(A+'data/raw/ground/areas.parquet')
    for b in P.iter_batches(100000,columns=['id','tags','geom']):
        for i,t,g in zip(b['id'].to_pylist(),b['tags'].to_pylist(),b['geom'].to_pylist()):
            if i in NOT or not('"boundary"' in t or 'nature_reserve' in t): continue
            t=json.loads(t)
            if t.get('leisure')=='nature_reserve' or t.get('boundary') in('protected_area','national_park'): Z.append(shapely.make_valid(shapely.from_wkb(g)))
    n=len(Z); I=np.load(D+'ar_items.npy',mmap_mode='r'); R=np.load(D+'ar_rings.npy',mmap_mode='r'); V=np.load(D+'ar_verts.npy',mmap_mode='r')
    def poly(i): r=R[int(I['ring0'][i]):int(I['ring0'][i])+int(I['nring'][i])]; q=[np.asarray(V[s:s+c],float) for s,c in r.astype(int)]; return shapely.make_valid(shapely.Polygon(q[0],q[1:]))
    c=np.asarray(I['cls']); a=np.asarray(I['area']); Z+=[poly(i) for i in np.nonzero(np.isin(c,(28,29))&(a>MINWOOD))[0]]
    X=[poly(i) for i in np.nonzero(np.isin(c,(1,5,6,7,10,37,38,49,52)))[0]]   # lit places inside woodland
    return Z,n,X
def inside(G,x,y,tr=None):
    o=np.zeros(len(x),bool); t=shapely.STRtree(shapely.points(x,y)); i=np.unique(t.query(G,predicate='intersects')[1]) if len(G) else []; o[i]=True; return o
def dark(x,y):
    """True where no lamp by rule may stand"""
    Z,n,X=zones(); p=inside(Z[:n],x,y); w=inside(Z[n:],x,y)&~p; k=np.nonzero(w)[0]; w[k]=~inside(X,x[k],y[k]); d=p|w; k=np.nonzero(d)[0]; print('protected',int(p.sum()),'woodland',int(w.sum()),flush=True)
    B=np.load(D+'bld_items.npy',mmap_mode='r'); R=np.load(D+'bld_rings.npy',mmap_mode='r'); V=np.load(D+'bld_verts.npy',mmap_mode='r'); bx=np.stack([np.asarray(B[n_]) for n_ in('x0','y0','x1','y1')],1); q=shapely.STRtree(shapely.points(x[k],y[k]))
    e=np.nonzero((bx[:,2]-bx[:,0])*(bx[:,3]-bx[:,1])>70)[0]; h=np.zeros(len(k),bool)
    for s in range(0,len(e),200000):   # buildings by their box, wide enough for this purpose
        j=e[s:s+200000]; h[np.unique(q.query(shapely.box(*(bx[j]+[-40,-40,40,40]).T))[1])]=True
    d[k[h]]=False; print('near buildings, stay',int(h.sum()),'dark',int(d.sum()),flush=True); return d
def key(a): return np.round(a['x'].astype('f8')*64).astype('i8')*(1<<32)+np.round(a['y'].astype('f8')*64).astype('i8')
def drop(a,b):
    """mask of the records of a that are the lamps b standing in the dark; b: rule lamps of the classes CLS"""
    b=b[dark(b['x'].astype(float),b['y'].astype(float))]; return np.isin(key(a),key(b))&(a['q']==2)&(a['kind']==0)
# ---- second rule, 27 Dec 2026: countryside ----
RD=(6,7,8,10,11,12,13); MAIN=(3,4,5,16,17); FAST=(1,2,14,15); ESTATE=(20,34,35,36,37,38,41,49,50,52)
def features(x,y,E=None):
    """what lies around a lamp (37 points within 60 m, 10 m land cover): share built, wet (ponds, wetland, tidal flat), fields, green; number of buildings within 60 m; inside a mapped estate, port, campus or works"""
    import rasterio; from scipy.spatial import cKDTree
    f=E+'landcover_10.tif' if E and os.path.exists(E+'landcover_10.tif') else D+'landcover_10.tif'
    d=rasterio.open(f); X0,Y1=d.bounds.left,d.bounds.top; r=d.res[0]; H,WD=d.shape; j=((Y1-y)/r).astype(int)
    o=[(0.,0.)]+[(R*np.cos(t),R*np.sin(t)) for R,m in((20,6),(40,12),(60,18)) for t in np.arange(m)*2*np.pi/m]; h=np.zeros((len(x),10),'u1')
    for s in range(0,H,3000):   # in strips: little memory
        k=np.flatnonzero((j>=s)&(j<s+3000)); s0,s1=max(s-8,0),min(s+3008,H)
        if len(k): a=d.read(1,window=((s0,s1),(0,WD)))
        for u,v in(o if len(k) else()): q=a[(((Y1-y[k]-v)/r).astype(int)-s0).clip(0,s1-s0-1),((x[k]+u-X0)/r).astype(int).clip(0,WD-1)].clip(0,9); h[k,q]+=1
    g=h/37.; B=np.load((E or D)+'bld_items.npy',mmap_mode='r'); c=(np.asarray(B['h'])>2.4)&((np.asarray(B['x1'])-np.asarray(B['x0']))*(np.asarray(B['y1'])-np.asarray(B['y0']))>40); T=cKDTree(np.c_[(B['x0'][c]+B['x1'][c])/2.,(B['y0'][c]+B['y1'][c])/2.].astype(float))
    n=np.concatenate([T.query_ball_point(np.c_[x[i:i+200000],y[i:i+200000]],60.,return_length=True) for i in range(0,len(x),200000)] or [np.zeros(0,int)]); G=E or D; I=np.load(G+'ar_items.npy' if os.path.exists(G+'ar_items.npy') else D+'ar_items.npy',mmap_mode='r'); G=G if os.path.exists(G+'ar_items.npy') else D; R=np.load(G+'ar_rings.npy',mmap_mode='r'); V=np.load(G+'ar_verts.npy',mmap_mode='r')
    def poly(i): r=R[int(I['ring0'][i]):int(I['ring0'][i])+int(I['nring'][i])]; q=[np.asarray(V[s:s+c],float) for s,c in r.astype(int)]; return shapely.make_valid(shapely.Polygon(q[0],q[1:]))
    e,pk=(inside([poly(i) for i in np.nonzero(np.isin(np.asarray(I['cls']),c))[0]],x,y) for c in(ESTATE,(1,10,48)))
    return dict(built=g[:,6],wet=g[:,5]+g[:,8]+g[:,9],field=g[:,4],green=g[:,2]+g[:,3],bare=g[:,7],nb=n,estate=e,park=pk)
def rural(x,y,cls,lit,hk,vi,glow,post,dens,name,E=None):
    """True where a lamp by rule is taken out. cls road class, lit 1 = way tagged lit=yes, hk in Hong Kong, vi radiance there (night_30, nW), glow mean radiance on a ring of 600 m, post distance to the next surveyed post, dens surveyed posts within 400 m (150 = town), name of the way.
    Hong Kong, where the table of official posts covers the public roads: expressways, trunk and main roads keep their lamps (new ones are missing in the table); minor roads, footways, cycleways and steps only inside estates, ports,
    campuses, works, town parks and other built-up land or within 60 m of a surveyed post, never inside protected land, wetland or between ponds. Border Road: a surveyed post within 60 m, or a radiance above that of both sides.
    Elsewhere: service roads, footways, paths, steps and cycleways among ponds, fields and woods where the satellite sees little light (under 10 nW, under 15 where no building stands and nearly nothing is built)."""
    d=np.zeros(len(x),bool); k=np.nonzero((lit!=1)&np.where(hk,np.isin(cls,RD),np.isin(cls,(7,10,11,12,13))&(vi<15)))[0]
    if not len(k): return d
    x,y,cls,hk,vi,glow,post,dens=(np.asarray(a)[k] for a in(x,y,cls,hk,vi,glow,post,dens)); f=features(x,y,E); Z,n,X=zones(); pr=inside(Z[:n],x,y); b,w,g,e,nb=f['built'],f['wet'],f['green'],f['estate'],f['nb']; soft=w+f['field']+g
    town=e|(((b>=.35)|(nb>=4)|f['park']|(dens>=150)|((soft<.4)&(vi>=15)))&(w<.3)); near=post<=60; o=np.where(pr,~(near&(nb>=4)),np.where(w>=.3,~e,~(town|near)))
    bo=np.array([bool(re.search('Border (Fence )?Road|邊境道?路|邊界道路',str(name[i]))) for i in k]); o=np.where(bo&hk,~(near|(vi>=1.1*glow)|(town&~pr)),o)
    m=~e&(b<.2)&(nb<3)&(soft>=.6)&((vi<10)|((nb==0)&(b<.05)&(soft>=.8))); d[k]=np.where(hk,o,m); return d
def glow(a,x,y,X0,Y1,r=30.,R=600.): return np.mean([a[((Y1-y-R*np.sin(t))/r).astype(int).clip(0,a.shape[0]-1),((x+R*np.cos(t)-X0)/r).astype(int).clip(0,a.shape[1]-1)] for t in np.arange(12)*np.pi/6],0)
if __name__=='__main__' and sys.argv[1:]==['write']:
    import shutil; ST=A+'data/staging_edge/'; BK=A+'data/tmp_ground/lights_before/'; F=[D+'lights.npy',ST+'lights.npy',D+'lights_tiles.npy',D+'lights_changed_walls.npy']
    if os.path.exists(D+'lights_dropped_rows.npy'): sys.exit('lights_dropped_rows.npy exists: rule already applied')
    q=key(np.load(A+'data/tmp_ground/lights_dropped.npy')); L,M,T,W=(np.load(f) for f in F); assert (M[:len(L)]==L).all()
    tl=lambda a: ((a['y'].astype('f8')+120000)//2000).astype(int).clip(0,119)*143+((a['x'].astype('f8')+150000)//2000).astype(int).clip(0,142)
    k=np.isin(key(M),q)&(M['q']==2)&(M['kind']==0); kl=k[:len(L)]; r=np.flatnonzero(k); a,m=L[~kl],M[~k]; t0=np.repeat(np.arange(120*143),T.reshape(-1,2)[:,1]); assert len(t0)==len(L) and (T[...,0].ravel()==np.r_[0,np.cumsum(T[...,1].ravel())[:-1]]).all()
    c=np.bincount(t0[~kl],minlength=120*143); t=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(T.shape).astype(T.dtype); w=W.copy(); assert not np.isin(W['row'],r).any(); w['row']-=np.searchsorted(r,W['row']).astype(w['row'].dtype)
    assert (m[:len(a)]==a).all() and (a[w['row']]==L[W['row']]).all() and kl.sum()==len(q); print('lamps',len(L),'->',len(a),'edge',len(M),'->',len(m),'stand in their tile',float((tl(a)==t0[~kl]).mean()),'before',float((tl(L)==t0).mean()))
    os.makedirs(BK); [shutil.copy2(f,BK+('edge_' if f.startswith(ST) else '')+os.path.basename(f)) for f in F]
    for f,x in zip(F+[D+'lights_dropped_rows.npy'],(a,m,t,w,r.astype('i4'))): np.save(f+'.new.npy',x)
    for f in F+[D+'lights_dropped_rows.npy']: os.replace(f+'.new.npy',f)
if __name__=='__main__' and sys.argv[1:]==['rural']:
    """after lights.py rural and lights.py rural --edge: new tables next to the old ones (…_rural.npy), lights_rural_dropped_rows.npy = rows of the old edge table taken out; nothing is replaced"""
    ST=A+'data/staging_edge/'; L,M,T,W=(np.load(f) for f in(D+'lights.npy',ST+'lights.npy',D+'lights_tiles.npy',D+'lights_changed_walls.npy')); assert (M[:len(L)]==L).all(); r=np.sort(np.concatenate([np.load(A+f'data/tmp_ground/rural_{n}.npz')['row'] for n in('main','edge')])); assert (np.diff(r)>0).all() and (M['q'][r]==2).all() and (M['kind'][r]==0).all()
    k=np.zeros(len(M),bool); k[r]=True; kl=k[:len(L)]; a,m=L[~kl],M[~k]; t0=np.repeat(np.arange(T[...,0].size),T.reshape(-1,2)[:,1]); assert len(t0)==len(L) and not np.isin(W['row'],r).any(); c=np.bincount(t0[~kl],minlength=T[...,0].size); t=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(T.shape).astype(T.dtype); w=W.copy(); w['row']-=np.searchsorted(r,W['row']).astype(w['row'].dtype)
    assert (m[:len(a)]==a).all() and (a[w['row']]==L[W['row']]).all() and t[...,1].sum()==len(a)
    for f,x in((D+'lights_rural.npy',a),(D+'lights_tiles_rural.npy',t),(D+'lights_changed_walls_rural.npy',w),(D+'lights_rural_dropped_rows.npy',r.astype('i4')),(ST+'lights_rural.npy',m)): np.save(f+'.new.npy',x); os.replace(f+'.new.npy',f)
    print('derived',len(L),'->',len(a),'edge',len(M),'->',len(m))
if __name__=='__main__' and sys.argv[1:]==['rural','swap']:
    """the new tables take the place of the old ones, together with every list that names rows; the old ones go to data/tmp_ground/lights_before_rural"""
    import shutil; ST=A+'data/staging_edge/'; BK=A+'data/tmp_ground/lights_before_rural/'; P=((D+'lights.npy',D+'lights_rural.npy'),(ST+'lights.npy',ST+'lights_rural.npy'),(D+'lights_tiles.npy',D+'lights_tiles_rural.npy'),(D+'lights_changed_walls.npy',D+'lights_changed_walls_rural.npy'))
    if os.path.exists(BK): sys.exit('already swapped')
    r=np.load(D+'lights_rural_dropped_rows.npy'); L,a,M,m=(np.load(f,mmap_mode='r') for f in P[0]+P[1]); assert len(M)-len(m)==len(r) and len(L)-len(a)==(r<len(L)).sum()
    k=np.ones(len(M),bool); k[r]=False; assert (np.asarray(M)[k]==m).all() and (np.asarray(L)[k[:len(L)]]==a).all(),'the tables have changed since: run rural again'
    G=[]
    for n in('ground_shift_1226','ground_shift_main_1226'): z=dict(np.load(D+n+'.npz')); g=~np.isin(z['light_row'],r); z={q:(v[g] if q[:5]=='light' else v) for q,v in z.items()}; q=z['light_row']; z['light_row']=q-np.searchsorted(r,q); assert (a[z['light_row']]==L[q]).all(); G.append((D+n+'.npz',z)); print(n,'lamps',int(g.sum()),'of',len(g))
    links={o:os.stat(o).st_nlink for o,_ in P}; os.makedirs(BK)
    for f in [o for o,_ in P]+[f for f,_ in G]: os.link(f,BK+('edge_' if f.startswith(ST) else '')+os.path.basename(f))
    for f,z in G: np.savez(f+'.new.npz',**z); os.replace(f+'.new.npz',f)
    for o,n in P: os.replace(n,o)
    print('swapped; old tables that have a further name (hard link), which still holds the old one:',[o for o,n in links.items() if n>1])
