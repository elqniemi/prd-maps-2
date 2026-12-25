"""check_spots.py new30.tif old30.tif: ground at 20 dense spots per city, table. Both rasters on the 30 m grid; needs ground30s.npy (s8_dem.py ground)."""
import sys,json
from grid import *
from scipy import ndimage as nd
O=json.load(open(RAW+'/spots.json')); mm=lambda n:np.load(RAW+'/'+n+'.npy',mmap_mode='r'); cop,fb,dk,ch,fw,g=map(mm,('cop30','fbld30','fdeck30','chm30','fwater30','ground30s')); B=rasterio.open(sys.argv[2]); N=rasterio.open(sys.argv[1]) if len(sys.argv)>1 else None; HK=rasterio.open(DER+'/dem_hk5.tif')
G=nd.gaussian_filter; T=[]
for o in O:
    r,c=int((Y1-o[4])/30),int((o[3]-X0)/30); s=np.s_[r-20:r+21,c-20:c+21]; yy,xx=np.mgrid[-20:21,-20:21]; near=np.hypot(yy,xx)<=14; op=near&(G(fb[s]/200.,1)<.03)&(dk[s]==0)&(ch[s]<1)&(fw[s]==0); ref=float(np.median(cop[s][op])-.5) if op.sum()>=6 else np.nan
    m=np.hypot(yy,xx)<=1.5; f=lambda a:float(np.median(a[s][m])); z=lambda d,k:float(np.median(d.read(1,window=rasterio.windows.Window(c-1,r-1,3,3))))
    tr=np.nan
    if o[0]=='HK': i,j=int((HK.transform.f-o[4])/5),int((o[3]-HK.transform.c)/5); tr=float(np.median(HK.read(1,window=rasterio.windows.Window(j-9,i-9,19,19))))
    T.append((o[0],o[1],o[2],f(cop),z(B,0) if o[0]!='HK' else np.nan,z(N,0) if N else f(g),ref,int(op.sum()),tr))
print('| city | nearest station (distance) | surface model | dem_30 before | '+('dem_30 now' if N else 'new ground')+' | open ground within 400 m | HK truth |\n|---|---|---|---|---|---|---|')
t=lambda v:'' if v!=v else '%.1f'%v
for x in T: print(f'| {x[0]} | {x[1]} ({x[2]} m) | {t(x[3])} | {t(x[4])} | {t(x[5])} | {t(x[6])} | {t(x[8])} |')
A_=np.array([x[3:] for x in T],float); 
for ct in ('HK','SZ','GZ','MO_ZH'):
    k=[x[0]==ct for x in T]; print(ct,'medians',[t(v) for v in np.nanmedian(A_[k],0)],'| new-ref med %.1f p90|.| %.1f'%(np.nanmedian((A_[k,2]-A_[k,3])),np.nanpercentile(abs(A_[k,2]-A_[k,3]),90)))
