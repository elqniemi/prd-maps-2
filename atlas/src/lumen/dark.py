"""dark.py: places without street lighting. Rule lamps (q 2) on service roads, footways, paths and steps are left out inside country parks, nature reserves and large woodland (OSM outlines), unless a building stands within 40 m or the way itself is tagged lit=yes. Mapped lamps and the official posts of Hong Kong stay.
Used by lights.py. `lights.py dark` lists the lamps of the finished tables that stand in the dark (data/tmp_ground/lights_dropped.npy); `dark.py write` takes these rows out of lights.npy
(data/derived and data/staging_edge) and in the same step renumbers what refers to rows: lights_tiles.npy and lights_changed_walls.npy. Old row numbers: lights_dropped_rows.npy. They also mark that the rule has been applied. `write` puts a backup into data/tmp_ground/lights_before."""
import os,sys,json,numpy as np,shapely,pyarrow.parquet as pq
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
