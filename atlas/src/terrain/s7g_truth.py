"""Hong Kong ground (hk5_twin.tif) averaged to the 30 m grid -> hk30truth.npz, target of s7f_fit.py."""
from grid import *
W,H,T=grid(30); d=rasterio.open(RAW+'/hk5_twin.tif'); t=d.transform; print(t, d.shape); ox=(t.c-X0)/30; oy=(Y1-t.f)/30; print(ox,oy)
c0=int(np.ceil(ox)); r0=int(np.ceil(oy)); px=int(round((c0-ox)*6)); py=int(round((r0-oy)*6)); a=d.read(1)[py:,px:]; h,w=a.shape[0]//6,a.shape[1]//6; a=a[:h*6,:w*6].reshape(h,6,w,6); k=np.isfinite(a).sum((1,3)); g=np.where(k>30,np.nansum(a,axis=(1,3))/np.maximum(k,1),np.nan).astype('f4'); np.savez(RAW+'/hk30truth.npz',g=g,rc=[r0,c0]); print(g.shape,np.isfinite(g).sum())
