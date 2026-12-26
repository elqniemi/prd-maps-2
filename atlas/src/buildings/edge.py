"""Extension of the building layer to x -158520.. / y -135540.. (west strip + south strip) with the same sources and rules as the main run.
Old records keep index and content, new ones are appended. Output: data/staging_edge/bld_*.  stages: fetch | prep | join | block | append | check"""
import sys,os,glob,json,time,re,functools,numpy as np
A='/home/user/prd-atlas'; E=A+'/data/raw/buildings_edge/'; R=A+'/data/raw/buildings/'; D=A+'/data/derived/'; S=A+'/data/staging_edge/'; sys.path[:0]=[A+'/src/common',A+'/src/buildings']
XN,YN=-158520.,-135540.; BOX=dict(w=(112.13,112.27,21.65,23.99),s=(112.15,115.02,21.65,21.83)); stage=sys.argv[1] if len(sys.argv)>1 else ''; what=sys.argv[2:]; t0=time.time()
FL=[-150000.,-120000.,135000.,120000.]
def edge(cx,cy): return (cx>=XN)&(cx<FL[2])&(cy>=YN)&(cy<FL[3])&~((cx>=FL[0])&(cy>=FL[1]))
if stage=='fetch':
    sys.argv=['x']; import fetch as F
    F.OUT=E; scan=F.scan; import pyarrow as pa,pyarrow.parquet as pq
    def run(files,out,cols=None,drop=(),th=1):    # as fetch.run, but row groups are read column by column (memory)
        w=None; n=0; rg=[x for f in files for x in F.scan(f)]; print(out,len(rg),'row groups',flush=True)
        for p,g,_ in rg:
            f=pq.ParquetFile(F.s3.open_input_file(p)); rd=lambda c:f.read_row_group(g,columns=[c],use_threads=False); m=F.inbox(rd('bbox'),F.B); L={}
            for c in f.schema_arrow.names:
                if c not in drop and (cols is None or c in cols): L[c]=rd(c)[c].filter(m).combine_chunks(); L[c]=pa.concat_arrays([L[c]]) if isinstance(L[c],pa.Array) else L[c]; pa.default_memory_pool().release_unused()
            T=pa.table(L)
            if w is None: w=pq.ParquetWriter(E+out+'.tmp',T.schema,compression='zstd')
            if T.num_rows: w.write_table(T); n+=T.num_rows
            print(g,n,round(time.time()-t0),pa.total_allocated_bytes()>>20,flush=True)
        w.close(); os.replace(E+out+'.tmp',E+out); print(out,n,'rows',flush=True)
    F.run=run
    for k,b in BOX.items():
        have=lambda n:os.path.exists(E+n)
        F.B=b; F.scan=functools.partial(scan,B=b)
        if 'gba' in what and not have(f'gba_{k}.parquet'): F.run([F.G+'e110_n25_e115_n20.parquet',F.G+'e115_n25_e120_n20.parquet'],f'gba_{k}.parquet',cols=['source','id','height','var','bbox','geometry'],th=2)
        if 'ov' in what and not have(f'ov_{k}.parquet'): F.run(F.ls(F.R+'building'),f'ov_{k}.parquet',drop=('version','level_rules'),th=1)
        if 'ov' in what and not have(f'part_{k}.parquet'): F.run(F.ls(F.R+'building_part'),f'part_{k}.parquet',drop=('version','level_rules'),th=1)
def link(a,b):
    if os.path.lexists(b): os.remove(b)
    if os.path.exists(a): os.symlink(a,b)
if stage=='prep':
    import pyarrow as pa,pyarrow.parquet as pq,shapely,prep as P
    os.makedirs(E+'blk',exist_ok=True); [os.remove(f) for f in glob.glob(E+'blk/*')]; part=None; cnt={}
    def put(kind,T,g):
        b=shapely.bounds(g); cx,cy=(b[:,0]+b[:,2])/2,(b[:,1]+b[:,3])/2; k=edge(cx,cy)&((cx<FL[0]) if part=='w' else (cx>=FL[0])); ix=np.floor((cx-FL[0])/2e4).astype(int); iy=np.floor((cy-FL[1])/2e4).astype(int)
        for by,bx in sorted(set(zip(iy[k].tolist(),ix[k].tolist()))):
            n=(kind,by,bx); m=np.nonzero(k&(iy==by)&(ix==bx))[0]; cnt[n]=cnt.get(n,0)+len(m)
            if n not in P.W: P.W[n]=pq.ParquetWriter(f'{E}blk/{kind}_{by}_{bx}.parquet',T.schema,compression='zstd')
            P.W[n].write_table(T.take(pa.array(m)))
    P.put=put; P.R=E+'lnk/'; os.makedirs(E+'lnk/buildings',exist_ok=True)
    for part in BOX: link(f'{E}gba_{part}.parquet',E+'lnk/buildings/gba.parquet'); P.ov(f'{E}ov_{part}.parquet','ov'); P.ov(f'{E}part_{part}.parquet','part'); P.gba()
    [w.close() for w in P.W.values()]; print({k:sum(v for (q,_,_),v in cnt.items() if q==k) for k in('ov','gba','part')}); print(sorted(cnt.items()))
    for f in glob.glob(R+'blk/gba_*')+glob.glob(R+'blk/part_*'):    # old neighbour blocks: context only, read-only links
        by,bx=map(int,f[:-8].split('_')[-2:])
        if by==0 or bx==0: link(f,E+'blk/'+os.path.basename(f))
if stage=='join':
    import join as J
    import pyarrow as pa,pyarrow.parquet as pq; os.makedirs(E+'root/data/raw/ground',exist_ok=True); a,b=[pq.read_table(f'{A}/data/raw/ground/edge_{k}/areas.parquet') for k in'WS']; b=b.filter(pa.array(~np.isin(b['id'].to_numpy(),a['id'].to_numpy()))); pq.write_table(pa.concat_tables([a,b]),E+'root/data/raw/ground/areas.parquet'); print('areas',len(a),len(b))
    J.R=E; J.A=E+'root'; os.makedirs(E+'feat',exist_ok=True); [os.remove(f) for f in glob.glob(E+'feat/*')]; J.main()
if stage=='block':
    V=E+'view/'; os.makedirs(V,exist_ok=True); os.makedirs(E+'tmp',exist_ok=True); [os.remove(f) for f in glob.glob(E+'tmp/*')]
    for n in('landcover_10.tif','dem_30.tif','pt_items.npy','ar_items.npy','ar_rings.npy','ar_verts.npy','ln_items.npy','ln_verts.npy'): p=S+n if os.path.exists(S+n) else D+n; link(p,V+n); print(p)
    for n in('osm_btags.parquet','hk.parquet','ug_stations.json','hkb.wkb'): link(R+n,E+n)
    import build as B; B.R=E; B.D=V; B.TMP=E+'tmp/'
    for p in sorted(glob.glob(E+'blk/ov_*.parquet')): print(B.block(p),round(time.time()-t0),flush=True)
def polys(I,Rg,Vt,k):
    import shapely
    return np.array([shapely.Polygon(Vt[Rg[a][0]:int(Rg[a][0])+int(Rg[a][1])],[Vt[Rg[c][0]:int(Rg[c][0])+int(Rg[c][1])] for c in range(a+1,a+n)]) for a,n in zip(I['ring0'][k].astype(int),I['nring'][k].astype(int))],object)
def ctr(I): return (I['x0'].astype(float)+I['x1'])/2,(I['y0'].astype(float)+I['y1'])/2
NX,NY,XO,YO=148,128,-160000.,-136000.
if stage=='append':
    import shapely,pyarrow as pa,pyarrow.parquet as pq,build as B
    OI,OR,OV,OT,OA=[np.load(D+f'bld_{n}.npy',mmap_mode='r') for n in('items','rings','verts','tiles','attr')]
    fs=sorted(glob.glob(E+'tmp/*.npz')); I=[];Rc=[];V=[];T=[];W=[]
    for p in fs: z=np.load(p); I.append(z['I']);Rc.append(z['rc']);V.append(z['V']);T.append(pq.read_table(p[:-4]+'.parquet'));W.append(np.full(len(z['I']),os.path.basename(p).split('_')[1]=='-1.npz'))
    I,Rc,V,W=map(np.concatenate,(I,Rc,V,W)); T=pa.concat_tables(T); I['ring0']=np.r_[0,np.cumsum(I['nring'].astype('i8'))[:-1]]; Rg=np.column_stack([np.r_[0,np.cumsum(Rc.astype('i8'))[:-1]],Rc]).astype('i8'); G=polys(I,Rg,V,np.arange(len(I))); bad=~shapely.is_valid(G); G[bad]=shapely.make_valid(G[bad])
    # against the old layer along the seam
    k=np.nonzero((OI['x0']<FL[0]+400)|(OI['y0']<FL[1]+400))[0]; OG=polys(OI,OR,OV,k); bad=~shapely.is_valid(OG); OG[bad]=shapely.make_valid(OG[bad]); a,b=shapely.STRtree(OG).query(G,predicate='intersects'); w=shapely.area(shapely.intersection(G[a],OG[b])); ga,oa=shapely.area(G),shapely.area(OG)
    # rule of the main run: machine footprints (and GBA-only ones) yield; more than 45 % of the smaller one shared = the same building
    hit=(w>0.45*np.minimum(ga[a],oa[b]))|((T['hs'].to_numpy()[a]==7)&(w>0.08*ga[a])); drop=np.unique(a[hit]); left=(~np.isin(a,drop))&(w>1); print('new',len(I),'touching old',len(np.unique(a)),'dropped as double',len(drop),'small overlaps left',int(left.sum()),np.round(np.sort(w[left])[-8:],1))
    keep=np.ones(len(I),bool); keep[drop]=False
    x,y=ctr(I); tx=np.floor((x-XO)/2000).astype(int); ty=np.floor((y-YO)/2000).astype(int); tx[W]=np.minimum(tx[W],4); ty[~W]=np.minimum(ty[~W],7); tx=tx.clip(0,NX-1); ty=ty.clip(0,NY-1); t=ty*NX+tx
    od=np.nonzero(keep)[0]; od=od[np.argsort(t[od],kind='stable')]; t=t[od]
    rn=np.concatenate([np.arange(a,a+n) for a,n in zip(I['ring0'][od].astype(int),I['nring'][od].astype(int))]); vi=np.concatenate([np.arange(a,a+n) for a,n in Rg[rn]]); I=I[od]; NV=V[vi]; rc=Rg[rn,1]; no,nr,nv=len(OI),len(OR),len(OV)
    I['ring0']=nr+np.r_[0,np.cumsum(I['nring'].astype('i8'))[:-1]]; I['lm']=0; NR=np.column_stack([nv+np.r_[0,np.cumsum(rc)[:-1]],rc]); assert NR.max()<2**32
    TL=np.zeros((NY,NX,2),'i8'); TL[8:128,5:148]=OT; c=np.bincount(t,minlength=NX*NY).reshape(NY,NX); assert not c[8:128,5:148].any(); s=no+np.r_[0,np.cumsum(c.ravel())[:-1]].reshape(NY,NX); m=c>0; TL[m,0]=s[m]; TL[m,1]=c[m]
    T=T.take(pa.array(od)); at=np.zeros(len(I),B.ATT); [at.__setitem__(f,T[f].to_numpy()) for f in B.ATT.names]
    def cat(n,o,v):
        v=np.ascontiguousarray(v.astype(o.dtype)); h=dict(descr=np.lib.format.dtype_to_descr(o.dtype),fortran_order=False,shape=(len(o)+len(v),)+o.shape[1:])
        with open(S+n+'.tmp','wb') as f:
            np.lib.format.write_array_header_1_0(f,h)
            for q in range(0,len(o),1000000): f.write(np.ascontiguousarray(o[q:q+1000000]).tobytes())
            f.write(v.tobytes())
    cat('bld_items.npy',OI,I); cat('bld_rings.npy',OR,NR); cat('bld_verts.npy',OV,NV); cat('bld_attr.npy',OA,at)
    with open(S+'bld_tiles.npy.tmp','wb') as f: np.save(f,TL)
    F=pq.ParquetFile(D+'bld_ids.parquet'); sc=F.schema_arrow; hs=T['hs'].to_numpy(); Q=T.select(['oid','name','name_en','csuid']).append_column('h_source',pa.DictionaryArray.from_arrays(pa.array(hs.astype('i8')),pa.array(B.HSN))).append_column('i',pa.array(np.arange(no,no+len(I)),pa.uint32()))
    w=pq.ParquetWriter(S+'bld_ids.parquet.tmp',sc,compression='zstd')
    for g in range(F.metadata.num_row_groups): w.write_table(F.read_row_group(g))
    w.write_table(Q.select(sc.names).cast(sc)); w.close()
    json.dump(dict(origin=[XO,YO],cell=2000,shape=[NY,NX],order='[row from south, column from west] = (start,count) into bld_items',x0=XN,y0=YN,x1=FL[2],y1=FL[3],crs='PRDTM (src/common/proj.py)',old_records=no,new_records=len(I),old_index='data/derived/bld_tiles.npy = this[8:128,5:148]',note='records 0..old_records-1 are identical to data/derived; new ones follow'),open(S+'bld_tiles.json.tmp','w'),indent=1)
    import shutil; shutil.copyfile(D+'bld_lm.json',S+'bld_lm.json.tmp')
    for n in('items.npy','rings.npy','verts.npy','attr.npy','tiles.npy','ids.parquet','tiles.json','lm.json'): os.replace(S+f'bld_{n}.tmp',S+f'bld_{n}')
    print('old',no,'new',len(I),'west',int((ctr(I)[0]<FL[0]).sum()),'rings',len(NR),'verts',len(NV))
if stage=='check':
    import hashlib,shapely,pyarrow.parquet as pq
    def pay(p,n=None):
        with open(p,'rb') as f:
            v=np.lib.format.read_magic(f); shp,_,dt=np.lib.format.read_array_header_1_0(f); L=int(np.prod(shp))*dt.itemsize; L=n or L; q=L; h=hashlib.sha256()
            while q: b=f.read(min(q,1<<24)); assert b; h.update(b); q-=len(b)
            return h.hexdigest(),L
    for n in('items','rings','verts','attr'): h,L=pay(D+f'bld_{n}.npy'); h2,_=pay(S+f'bld_{n}.npy',L); print(n,'old part identical',h==h2,L,'bytes')
    a=pq.ParquetFile(D+'bld_ids.parquet'); b=pq.ParquetFile(S+'bld_ids.parquet'); print('ids identical',all(a.read_row_group(g).equals(b.read_row_group(g)) for g in range(a.metadata.num_row_groups)),b.metadata.num_rows)
    I,Rg,Vt,TL,AT=[np.load(S+f'bld_{n}.npy',mmap_mode='r') for n in('items','rings','verts','tiles','attr')]; no=a.metadata.num_rows; print('lengths',len(I),len(AT),'rings',int(I[-1]['ring0'])+int(I[-1]['nring'])==len(Rg),'verts',int(Rg[-1].astype('i8').sum())==len(Vt)); OT=np.load(D+'bld_tiles.npy'); print('old tiles kept',np.array_equal(TL[8:128,5:148],OT),'count sum',int(TL[...,1].sum())==len(I))
    J=np.array(I[no:]); x,y=ctr(J); mis=0
    for r,c in zip(*np.nonzero(TL[...,1])):
        s,n=TL[r,c]
        if s>=no: k=slice(s-no,s-no+n); mis+=int(((np.abs((x[k]-XO)//2000-c)>0)|(np.abs((y[k]-YO)//2000-r)>0)).sum())
    print('new items outside their tile',mis); print('extent new',x.min(),y.min(),x.max(),y.max(),'h>=2.2',bool((J['h']>=2.19).all()),'finite',bool(np.isfinite(J['h']).all()))
    ox,oy=ctr(np.array(I[:no][['x0','y0','x1','y1']])); f=lambda J_:' '.join(f'{np.bincount(J_["cls"],minlength=12)[c]}' for c in range(12))
    print('per 10 km: buildings W strip | same width east;  median/p95 height; median area')
    from numpy import percentile as pc
    ar=lambda u:(u['x1']-u['x0'])*(u['y1']-u['y0'])
    for y0 in np.arange(-140000,120000,10000):
        p=J[(x<FL[0])&(y>=y0)&(y<y0+1e4)]; q=np.array(I[:no][(ox<FL[0]+8520)&(oy>=y0)&(oy<y0+1e4)]); d=lambda u:'%6d %4.1f %5.1f %5.0f q3 %.2f'%(len(u),np.median(u['h']),pc(u['h'],95),np.median(ar(u)),np.mean(u['q']==3)) if len(u) else '     0'
        print(int(y0),d(p),'|',d(q))
    p=J[x<FL[0]]; q=np.array(I[:no][(ox<FL[0]+8520)]); print('cls W',f(p),'\ncls E',f(q)); e=np.arange(-152000,-147999,500); print('500 m columns across the edge',e.tolist(),np.histogram(np.r_[x,ox],e)[0])
    k=np.nonzero(((x>FL[0]-300)&(y>=FL[1]))|((y>FL[1]-300)&(x>=FL[0])))[0]+no; m=np.nonzero((ox<FL[0]+300)|(oy<FL[1]+300))[0]; G=polys(I,Rg,Vt,k); H=polys(I,Rg,Vt,m); G=shapely.make_valid(G); H=shapely.make_valid(H); a_,b_=shapely.STRtree(H).query(G,predicate='intersects'); w=shapely.area(shapely.intersection(G[a_],H[b_])); print('seam: new',len(k),'old',len(m),'overlapping pairs >1 m2',int((w>1).sum()),'max share',float((w/np.minimum(shapely.area(G)[a_],shapely.area(H)[b_])).max()) if len(w) else 0)
    k=np.arange(no,len(I)); G=shapely.make_valid(polys(I,Rg,Vt,k)); a_,b_=shapely.STRtree(G).query(G,predicate='intersects'); m=a_<b_; a_,b_=a_[m],b_[m]; w=shapely.area(shapely.intersection(G[a_],G[b_]))/np.minimum(shapely.area(G)[a_],shapely.area(G)[b_]); print('within new: pairs sharing >45 %',int((w>.45).sum()))
