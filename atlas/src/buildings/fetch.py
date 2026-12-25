"""Download GBA LoD1 rows, Overture building_part rows and the Overture building rows outside the first download box."""
import pyarrow.parquet as pq,pyarrow.fs as fs,pyarrow.compute as pc,pyarrow as pa,os,sys,time
from concurrent.futures import ThreadPoolExecutor
A='/home/user/prd-atlas'; OUT=A+'/data/raw/buildings/'
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY') or None)
B=(112.20,115.08,21.78,24.02); B0=(112.3,115.05,21.85,23.8)   # full extent / box already in ov_building.parquet
def scan(p,B=B):
    f=pq.ParquetFile(s3.open_input_file(p)); m=f.metadata; ix={m.schema.column(i).path:i for i in range(m.num_columns)}; o=[]
    for g in range(m.num_row_groups):
        r=m.row_group(g); s=lambda c:r.column(ix[c]).statistics
        if s('bbox.xmin').min<=B[1] and s('bbox.xmax').max>=B[0] and s('bbox.ymin').min<=B[3] and s('bbox.ymax').max>=B[2]:
            o.append((p,g,(s('bbox.xmin').min,s('bbox.xmax').max,s('bbox.ymin').min,s('bbox.ymax').max)))
    return o
def inbox(t,B):
    b=lambda c:pc.struct_field(t['bbox'],c)
    return pc.and_(pc.and_(pc.less(b('xmin'),B[1]),pc.greater(b('xmax'),B[0])),pc.and_(pc.less(b('ymin'),B[3]),pc.greater(b('ymax'),B[2])))
def run(files,out,cols=None,drop=(),notin=None,rgf=None,th=8):
    t0=time.time()
    with ThreadPoolExecutor(16) as ex: rg=[x for o in ex.map(scan,files) for x in o]
    if rgf: rg=[r for r in rg if rgf(r[2])]
    print(out,len(rg),'row groups',time.time()-t0,flush=True); w=None; n=0
    def get(it):
        f=pq.ParquetFile(s3.open_input_file(it[0])); T=f.read_row_group(it[1],columns=cols).drop_columns([c for c in drop if c in f.schema_arrow.names])
        T=T.filter(inbox(T,B))
        return T.filter(pc.invert(inbox(T,notin))) if notin else T
    with ThreadPoolExecutor(th) as ex:
        for i in range(0,len(rg),th*2):
            for T in ex.map(get,rg[i:i+th*2]):
                T=T.replace_schema_metadata(None)
                if w is None: w=pq.ParquetWriter(OUT+out+'.tmp',T.schema,compression='zstd')
                if T.num_rows: w.write_table(T); n+=T.num_rows
    w.close(); os.replace(OUT+out+'.tmp',OUT+out); print(out,n,'rows',time.time()-t0,flush=True)
def ls(p): return [f.path for f in s3.get_file_info(fs.FileSelector(p)) if f.size]
R='overturemaps-us-west-2/release/2026-12-16.0/theme=buildings/type='
G='us-west-2.opendata.source.coop/tge-labs/globalbuildingatlas-lod1/'
if 'gba' in sys.argv: run([G+'e110_n25_e115_n20.parquet',G+'e115_n25_e120_n20.parquet'],'gba.parquet',cols=['source','id','height','var','bbox','geometry'])
if 'part' in sys.argv: run(ls(R+'building_part'),'ov_part.parquet',drop=('version','level_rules'))
if 'rest' in sys.argv:
    inside=lambda b:b[0]>B0[0] and b[1]<B0[1] and b[2]>B0[2] and b[3]<B0[3]
    run(ls(R+'building'),'ov_building_rest.parquet',drop=('version','level_rules'),notin=B0,rgf=lambda b:not inside(b))
