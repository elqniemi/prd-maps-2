"""region_30.tif: 0 mainland, 1 Hong Kong, 2 Macau (PRDTM 30 m). usage: region30.py <Overture division_area parquet of the region>"""
import sys,numpy as np,rasterio,shapely,pyarrow.parquet as pq
from rasterio.features import rasterize
from rasterio.transform import from_origin
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy,EXTENT,PRDTM,A
t=pq.read_table(sys.argv[1]).to_pydict(); sh=[]
for c,s,g in zip(t['country'],t['subtype'],t['geometry']):
    if c in('HK','MO') and s=='dependency': sh.append((shapely.transform(shapely.from_wkb(g),lambda a:np.column_stack(ll2xy(a[:,0],a[:,1]))),1 if c=='HK' else 2))
tr=from_origin(EXTENT[0],EXTENT[3],30,30); a=rasterize(sh,(8000,9500),fill=0,transform=tr,dtype='u1')
with rasterio.open(A+'/data/derived/region_30.tif','w',driver='GTiff',width=9500,height=8000,count=1,dtype='uint8',crs=PRDTM,transform=tr,tiled=True,compress='deflate') as d: d.write(a,1); d.update_tags(values='0 mainland 1 Hong Kong 2 Macau',source='Overture divisions')
