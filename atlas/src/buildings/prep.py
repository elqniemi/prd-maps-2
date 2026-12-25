"""Raw parquet -> 20 km blocks in PRDTM (data/raw/buildings/blk/{ov,gba,part}_{by}_{bx}.parquet)."""
import sys,os,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,time
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy,EXTENT,A
R=A+'/data/raw/'; O=R+'buildings/blk/'; os.makedirs(O,exist_ok=True); BS=20000.; NX=int(np.ceil((EXTENT[2]-EXTENT[0])/BS)); NY=int(np.ceil((EXTENT[3]-EXTENT[1])/BS)); t0=time.time()
W={}
def put(kind,T,g):
    b=shapely.bounds(g); cx,cy=(b[:,0]+b[:,2])/2,(b[:,1]+b[:,3])/2
    ok=(cx>=EXTENT[0])&(cx<EXTENT[2])&(cy>=EXTENT[1])&(cy<EXTENT[3]); ix=((cx-EXTENT[0])//BS).astype(int); iy=((cy-EXTENT[1])//BS).astype(int); k=np.where(ok,iy*NX+ix,-1)
    od=np.argsort(k,kind='stable'); k=k[od]; T=T.take(pa.array(od)); u,s=np.unique(k,return_index=True); s=list(s)+[len(k)]
    for i,v in enumerate(u):
        if v<0: continue
        n=(kind,int(v))
        if n not in W: W[n]=pq.ParquetWriter(f'{O}{kind}_{v//NX}_{v%NX}.parquet',T.schema,compression='zstd')
        W[n].write_table(T.slice(s[i],s[i+1]-s[i]))
def geo(T):
    g=shapely.from_wkb(np.array(T['geometry'].to_pylist(),dtype=object)); g=shapely.transform(g,lambda c:np.column_stack(ll2xy(c[:,0],c[:,1])))
    bad=~shapely.is_valid(g)
    if bad.any(): g[bad]=shapely.make_valid(g[bad],method='structure',keep_collapsed=False)
    parts,ix=shapely.get_parts(g,return_index=True); k=shapely.get_type_id(parts)==3; parts,ix=parts[k],ix[k]
    s=shapely.simplify(parts,0.3); k2=shapely.is_empty(s)|~shapely.is_valid(s)|(shapely.get_type_id(s)!=3); s[k2]=parts[k2]; ar=shapely.area(s); k=ar>4
    return s[k],ix[k],ar[k]
def ov(p,kind):
    f=pq.ParquetFile(p); n=0
    for bt in f.iter_batches(batch_size=250000):
        T=pa.Table.from_batches([bt]).combine_chunks(); g,ix,ar=geo(T); has=set(T.schema.names)
        src=pc.list_element(T['sources'],0); ds=pc.struct_field(src,'dataset'); nm=T['names']; pr=pc.struct_field(nm,'primary')
        en=pa.array([None if (x is None or x['common'] is None) else dict(x['common']).get('en') for x in nm.to_pylist()],pa.string())
        d=dict(oid=T['id'],osm=pc.cast(pc.equal(ds,'OpenStreetMap'),pa.uint8()),rec=pc.struct_field(src,'record_id'),name=pr,name_en=en)
        for c in('height','min_height','num_floors','min_floor','level','is_underground','subtype','class','facade_color','facade_material','roof_material','roof_shape','roof_direction','roof_orientation','roof_color','roof_height','has_parts','building_id'):
            if c in has: d[c]=T[c]
        N=pa.table(d).take(pa.array(ix)).append_column('area',pa.array(ar,pa.float32())).append_column('geom',pa.array(shapely.to_wkb(g),pa.binary()))
        put(kind,N,g); n+=len(g); print(kind,n,round(time.time()-t0),flush=True)
def gba():
    for bt in pq.ParquetFile(R+'buildings/gba.parquet').iter_batches(batch_size=250000,columns=['source','height','var','geometry']):
        T=pa.Table.from_batches([bt]); g,ix,ar=geo(T)
        N=pa.table(dict(source=T['source'],height=pc.cast(T['height'],pa.float32(),safe=False),var=pc.cast(T['var'],pa.float32(),safe=False))).take(pa.array(ix)).append_column('area',pa.array(ar,pa.float32())).append_column('geom',pa.array(shapely.to_wkb(g),pa.binary()))
        put('gba',N,g); print('gba',len(g),round(time.time()-t0),flush=True)
if __name__=='__main__':
    ov(R+'ov_building.parquet','ov'); ov(R+'buildings/ov_building_rest.parquet','ov'); ov(R+'buildings/ov_part.parquet','part'); gba()
    for w in W.values(): w.close()
    print('done',time.time()-t0)
