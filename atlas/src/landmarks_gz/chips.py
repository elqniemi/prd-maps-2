"""satellite chips (S2 quarterly mosaic, 10 m, resampled 5 m) to locate pylons. chips.py out.png name,lon,lat,r,az ... ; az = bridge axis (deg CCW from E); ticks every 100 m along the axis"""
import sys,os; sys.path[:0]=['/home/user/prd-atlas/src/common']
os.environ.update(AWS_NO_SIGN_REQUEST='YES',GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif')
import numpy as np, rasterio
from rasterio.warp import reproject,Resampling,transform_bounds
from rasterio.windows import from_bounds
from PIL import Image,ImageDraw
from proj import ll2xy
B="/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics/"
CRS=rasterio.CRS.from_proj4('+proj=tmerc +lat_0=22.9 +lon_0=113.7 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m')
def tile(lon,lat):
    from pyproj import Transformer
    z=49 if lon<114 else 50; e,n=Transformer.from_crs(4326,32600+z,always_xy=True).transform(lon,lat); 
    c='STUVWXYZ' if z%3==0 else ('ABCDEFGH' if z%3==1 else 'JKLMNPQR'); col=c[int(e//1e5)-1]; rows='ABCDEFGHJKLMNPQRSTUV'; row=rows[(int(n//1e5)+(5 if z%2==0 else 0))%20]; return f"{z}Q{col}{row}"
def chip(name,lon,lat,r,az,q='2025/Q4',px=460):
    x,y=[float(v) for v in ll2xy(lon,lat)]; t=rasterio.transform.from_bounds(x-r,y-r,x+r,y+r,px,px); o=np.zeros((3,px,px),'f4'); n=tile(lon,lat)
    for k,b in enumerate(('B04','B03','B02')):
        with rasterio.open(f"{B}{q}/{n}_0_0/{b}.tif") as d: reproject(rasterio.band(d,1),o[k],dst_transform=t,dst_crs=CRS,resampling=Resampling.cubic)
    v=o[:,40:-40,40:-40]; lo,hi=np.percentile(v,1),np.percentile(v,99.3); im=Image.fromarray((np.clip((o-lo)/(hi-lo),0,1)**.8*255).astype('u1').transpose(1,2,0)); D=ImageDraw.Draw(im); a=np.radians(az); u=np.array([np.cos(a),np.sin(a)]); s=px/2/r
    for m in np.arange(-r//100*100,r,100):
        if abs(m)>r: continue
        p=np.array([px/2,px/2])+np.array([u[0],-u[1]])*m*s+np.array([u[1],u[0]])*60*s*1.; L=10 if m%500==0 else 5; D.line([*p,*(p+np.array([u[1],u[0]])*L)],fill=(255,60,60) if m else (255,255,0),width=2)
    D.text((4,4),f"{name} {n} r{r} az{az}",fill=(255,255,0)); return im
if __name__=='__main__':
    I=[]
    for a in sys.argv[2:]:
        n,lon,lat,r,az=a.split(',')
        try: I.append(chip(n.split(':')[0],float(lon),float(lat),float(r),float(az),*n.split(':')[1:]))
        except Exception as e: print(n,repr(e)[:200])
    c=4; S=Image.new('RGB',(c*464,-(-len(I)//c)*464)); [S.paste(i,((k%c)*464,k//c*464)) for k,i in enumerate(I)]; S.save(sys.argv[1])
