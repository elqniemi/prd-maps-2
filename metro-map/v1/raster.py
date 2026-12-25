import sys; sys.path.insert(0,sys.argv[1])
from geo import *
import pyarrow.parquet as pq, shapely, rasterio.features as rf, rasterio.transform as rt, time
from shapely import transform
T=rt.from_origin(X0,Y1,RES,RES)
def load(f,pred,cols):
    out=[]
    for r in pq.read_table(f).to_pylist():
        if pred(r): out.append(shapely.from_wkb(r['geometry']))
    return out
def K(g): return transform(g,lambda a:np.column_stack(km(a[:,0],a[:,1])))
def burn(gs):
    gs=[K(g) for g in gs if g.geom_type in('Polygon','MultiPolygon')]
    return rf.rasterize(((g,1) for g in gs),out_shape=(H,W),transform=T,fill=0,dtype='uint8',all_touched=False) if gs else np.zeros((H,W),'uint8')
t=time.time()
land=burn(load('ov_division_area.parquet',lambda r:r['class']=='land' and ((r['subtype']=='region' and r['country']=='CN') or r['subtype']=='dependency'),0))
print('land',land.mean(),time.time()-t)
water=burn(load('ov_water.parquet',lambda r:(r['subtype'],r['class']) in {('river','river'),('water','water'),('reservoir','reservoir'),('lake','lake'),('canal','canal'),('ocean','ocean'),('water','tidal_channel'),('physical','bay'),('physical','strait')},0))
ocean=burn(load('ov_water.parquet',lambda r:r['subtype']=='ocean',0))
lc=lambda s:burn(load('ov_land_cover.parquet',lambda r:r['subtype']==s and r['cartography']['max_zoom']>10,0))
urban=lc('urban'); print(time.time()-t); forest=lc('forest'); mang=lc('mangrove')
np.savez_compressed('ras.npz',land=land,water=water,ocean=ocean,urban=urban,forest=forest)
from PIL import Image
im=np.full((H,W,3),245,'uint8'); im[forest>0]=(205,225,200); im[urban>0]=(225,180,150); im[(water>0)|(land==0)]=(150,195,225); im[ocean>0]=(120,170,215)
Image.fromarray(im).resize((W*2//3,H*2//3)).save('back.png'); print(time.time()-t)
