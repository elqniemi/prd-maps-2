"""Prints longitudinal deck profiles of the documented bridges (QA)."""
import numpy as np,pyarrow.parquet as pq,sys
D='/home/user/prd-atlas/data/derived/'; N=pq.read_table(D+'ln_names.parquet').to_pandas(); I=np.load(D+'ln_items.npy'); V=np.load(D+'ln_verts.npy',mmap_mode='r'); nm=N.name.fillna('')+N.bridge_name.fillna('')
for pat,c in (('港珠澳大桥',1),('深中大桥',1),('虎门大桥',1),('南沙大桥',1),('黄茅海大桥',1),('黄埔大桥',1),('Tsing Ma Bridge',1),('Tsing Ma Bridge',25),('Kap Shui Mun Bridge',1),('昂船洲大橋',1),('汀九橋',1),('深圳灣公路大橋',1),('狮子洋大桥',18),('中山大桥',1),('Ponte de Sai Van',3),('友誼大橋',3)):
    ix=np.nonzero((nm.str.contains(pat)).values&(I['cls']==c)&((I['flags']&1)>0))[0]
    for i in sorted(ix,key=lambda i:-I['nv'][i])[:2]:
        v=np.asarray(V[I['v0'][i]:I['v0'][i]+I['nv'][i]]); s=np.r_[0,np.cumsum(np.hypot(*np.diff(v[:,:2],axis=0).T))]; q=np.linspace(0,s[-1],18); z=np.interp(q,s,v[:,2]); g=np.diff(np.interp(np.arange(0,s[-1],50),s,v[:,2]))/50; print(pat,c,round(s[-1]),z.round().astype(int),'grade %.3f'%(np.abs(g).max() if len(g) else 0))
