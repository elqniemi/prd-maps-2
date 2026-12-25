"""VIIRS DNB monthly cloud-free composites (Light Every Night, bucket globalnightlight) -> data/derived/night_30.tif (nW cm-2 sr-1, PRDTM 30 m)
usage: night30.py j01_202410 j01_202411 ...   cloud-free-observation weighted trimmed mean of the months; bicubic resampling, clipped at 0."""
import sys,re,urllib.request,numpy as np,rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import PRDTM,EXTENT
A='/home/user/prd-atlas/'; H='https://globalnightlight.s3.amazonaws.com/'; B=(112.05,21.65,115.25,24.15)
def keys(p): return re.findall('<Key>([^<]*)</Key>',urllib.request.urlopen(H+'?list-type=2&prefix='+p,timeout=60).read().decode())
def rd(k):
    with rasterio.open('/vsicurl/'+H+k) as d:
        w=from_bounds(*B,d.transform).round_offsets().round_lengths(); return d.read(1,window=w).astype('f4'),d.window_transform(w)
R=[];W=[]
for m in sys.argv[1:]:
    k=keys(f'composites/{m}'); r=[x for x in k if 'slcorr' in x and 'avg_rade9' in x][0]; c=[x for x in k if 'slcorr' in x and 'n_cf' in x][0]
    a,T=rd(r); n,_=rd(c); a[~np.isfinite(a)|(a<-10)]=np.nan; print(m,a.shape,np.nanmax(a),np.median(n),flush=True); R.append(a); W.append(np.where(np.isfinite(a),n,0))
R=np.stack(R);W=np.stack(W); med=np.nanmedian(np.where(W>1,R,np.nan),0); med=np.where(np.isfinite(med),med,np.nanmedian(R,0)); dv=np.abs(R-med)<=np.maximum(2.0,0.5*np.abs(med)); W=W*dv
a=np.where(W.sum(0)>0,(np.nan_to_num(R)*W).sum(0)/np.maximum(W.sum(0),1e-6),med); a=np.nan_to_num(a)
x0,y0,x1,y1=EXTENT; w,h=int((x1-x0)/30),int((y1-y0)/30); o=np.zeros((h,w),'f4')
reproject(a.astype('f4'),o,src_transform=T,src_crs='EPSG:4326',dst_transform=from_origin(x0,y1,30,30),dst_crs=PRDTM,resampling=Resampling.cubic_spline if 0 else Resampling.cubic); o=np.maximum(o,0)
with rasterio.open(A+'data/derived/night_30.tif','w',driver='GTiff',width=w,height=h,count=1,dtype='float32',crs=PRDTM,transform=from_origin(x0,y1,30,30),tiled=True,blockxsize=256,blockysize=256,compress='deflate',predictor=3) as d:
    d.write(o,1); d.update_tags(units='nW cm-2 sr-1',source='VIIRS DNB monthly composites '+' '.join(sys.argv[1:])+', Earth Observation Group / Light Every Night')
print(o.min(),np.percentile(o,[50,90,99]),o.max())
