"""Overture places (theme=places) for the PRD from the public S3 release -> data/raw/lumen/places.parquet"""
import os,time,pyarrow.parquet as pq,pyarrow.fs as fs,pyarrow as pa,pyarrow.compute as pc
from concurrent.futures import ThreadPoolExecutor
A='/home/user/prd-atlas/'; B=(112.2,115.1,21.75,24.05); t=time.time()
s3=fs.S3FileSystem(anonymous=True,region='us-west-2',proxy_options=os.environ.get('HTTPS_PROXY') or None)
R='overturemaps-us-west-2/release/2026-12-16.0/theme=places/type=place'
F=[f.path for f in s3.get_file_info(fs.FileSelector(R)) if f.path.endswith('parquet')]; print(len(F),flush=True)
C=['id','names','categories','basic_category','confidence','brand','addresses','geometry','bbox','sources','operating_status']
def one(p):
    f=pq.ParquetFile(s3.open_input_file(p)); nm=[f.metadata.schema.column(i).path for i in range(f.metadata.num_columns)]; ix={k:nm.index('bbox.'+k) for k in('xmin','xmax','ymin','ymax')}; out=[]
    for g in range(f.metadata.num_row_groups):
        r=f.metadata.row_group(g); s={k:r.column(i).statistics for k,i in ix.items()}
        if s['xmin'].min>B[1] or s['xmax'].max<B[0] or s['ymin'].min>B[3] or s['ymax'].max<B[2]: continue
        tb=f.read_row_group(g,columns=[c for c in C if c in f.schema_arrow.names]); b=pc.struct_field
        out.append(tb.filter(pc.and_(pc.and_(pc.less(b(tb['bbox'],'xmin'),B[1]),pc.greater(b(tb['bbox'],'xmax'),B[0])),pc.and_(pc.less(b(tb['bbox'],'ymin'),B[3]),pc.greater(b(tb['bbox'],'ymax'),B[2])))))
    return out
with ThreadPoolExecutor(4) as ex: L=[x for o in ex.map(one,F) for x in o]
T=pa.concat_tables(L,promote_options='default'); pq.write_table(T,A+'data/raw/lumen/places.parquet',compression='zstd'); print(T.num_rows,time.time()-t)
