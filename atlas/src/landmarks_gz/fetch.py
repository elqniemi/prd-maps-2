"""Overture 2026-12-16 themes needed for landmarks (building parts, infrastructure, places), west part of the delta. ODbL / CDLA."""
import pyarrow.dataset as ds, pyarrow.parquet as pq, pyarrow.compute as pc, sys
from pyarrow import fs
A="/home/user/prd-atlas/data/raw/landmarks_gz/"
s=fs.S3FileSystem(anonymous=True,region='us-west-2')
R='overturemaps-us-west-2/release/2026-12-16.0/'
f=ds.field
flt=(f('bbox','xmin')<114.0)&(f('bbox','xmax')>112.25)&(f('bbox','ymin')<23.98)&(f('bbox','ymax')>21.8)
for th,ty,cols in [('buildings','building_part',None),('base','infrastructure',None),('places','place',['id','names','basic_category','geometry','confidence','bbox']),('base','land_use',['id','names','subtype','class','geometry','bbox'])]:
    if len(sys.argv)>1 and ty not in sys.argv[1:]: continue
    d=ds.dataset(R+f'theme={th}/type={ty}',filesystem=s,format='parquet')
    t=d.to_table(filter=flt,columns=cols,use_threads=False); pq.write_table(t,A+ty+'.parquet'); print(ty,t.num_rows,flush=True)
