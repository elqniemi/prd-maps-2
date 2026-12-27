"""Puts the grids corrected by s8d_joints.py in place: dem_10 and dem_30 of both extents and dem_hk5.
python3 s8e_swap.py check    old values of the live grids agree with those the correction was calculated from
python3 s8e_swap.py build    writes the smaller extent and both dem_30 to data/staging_water
python3 s8e_swap.py go       replaces the live grids by rename; the old dem_30 go to data/old_grids_2026-12-27
python3 s8e_swap.py verify   after go: corrected cells and dem_30 of the live grids
The replaced dem_10 and dem_hk5 can be restored from the live grids with the old values in data/raw/terrain/joints/*.npz."""
import sys,os,numpy as np,rasterio,shutil; from rasterio.windows import Window
D='/home/user/prd-atlas/data/'; W=D+'staging_water/'; K=D+'old_grids_2026-12-27/'; E=D+'staging_edge/'; V=D+'derived/'
def diff(a,off,p):
    r,c=p['row'],p['col']+off; k=(c>=0)&(c<a.width)&(r<a.height); r,c,o=r[k],c[k],p['old'][k]; bad=0
    for i in range(0,a.height,1024):
        s,e=np.searchsorted(r,(i,i+1024))
        if e>s: z=a.read(1,window=Window(0,i,a.width,min(1024,a.height-i))); bad+=int((z[r[s:e]-i,c[s:e]]!=o[s:e]).sum())
    return len(r),bad
def pred(b): t=b.tags(ns='IMAGE_STRUCTURE').get('PREDICTOR'); return {'predictor':int(t)} if t else {}
def third(f10,f30,out=None):
    with rasterio.open(f10) as a,rasterio.open(f30) as b:
        q=b.profile; q.update(zlevel=6,num_threads=2,**pred(b)); d=rasterio.open(out,'w',**q) if out else None; n=0
        for i in range(0,b.height,256):
            h=min(256,b.height-i); z=a.read(1,window=Window(0,3*i,a.width,min(3*h,a.height-3*i)))[1::3,1::3][:h,:b.width]; w=Window(0,i,z.shape[1],z.shape[0])
            if d: d.write(z,1,window=w)
            else: n+=int((b.read(1,window=w)!=z).sum())
        if d: d.update_tags(**{k:v for k,v in b.tags().items() if k!='AREA_OR_POINT'}); d.close()
        return n,a.shape,b.shape
p=np.load(D+'raw/terrain/joints/dem_10.npz')
def off():
    with rasterio.open(E+'dem_10.tif') as a,rasterio.open(V+'dem_10.tif') as b: assert a.transform.f==b.transform.f; return round((a.transform.c-b.transform.c)/10)
if sys.argv[1]=='check':
    with rasterio.open(V+'dem_10.tif') as b: print('derived/dem_10 offset',off(),b.shape,'cells, differing old values',diff(b,off(),p))
    with rasterio.open(V+'dem_hk5.tif') as b: print('dem_hk5',diff(b,0,np.load(D+'raw/terrain/joints/dem_hk5.npz')))
    for d in (E,V): print(d,'dem_30 vs dem_10[1::3,1::3] differing',third(d+'dem_10.tif',d+'dem_30.tif'))
if sys.argv[1]=='build':
    o=off()
    with rasterio.open(V+'dem_10.tif') as a:
        q=a.profile; q.update(zlevel=6,num_threads=2,**pred(a)); r,c=p['row'],p['col']+o; k=(c>=0)&(c<a.width)&(r<a.height); r,c,v=r[k],c[k],p['new'][k]
        with rasterio.open(W+'derived_dem_10.tif','w',**q) as d:
            for i in range(0,a.height,512):
                w=Window(0,i,a.width,min(512,a.height-i)); z=a.read(1,window=w); s,e=np.searchsorted(r,(i,i+512)); z[r[s:e]-i,c[s:e]]=v[s:e]; d.write(z,1,window=w)
            d.update_tags(**{x:y for x,y in a.tags().items() if x!='AREA_OR_POINT'})
    third(W+'dem_10.tif',E+'dem_30.tif',W+'dem_30.tif'); third(W+'derived_dem_10.tif',V+'dem_30.tif',W+'derived_dem_30.tif'); print(third(W+'dem_10.tif',W+'dem_30.tif'),third(W+'derived_dem_10.tif',W+'derived_dem_30.tif'))
if sys.argv[1]=='go':
    L=[('dem_10.tif',E+'dem_10.tif'),('dem_30.tif',E+'dem_30.tif'),('derived_dem_10.tif',V+'dem_10.tif'),('derived_dem_30.tif',V+'dem_30.tif'),('dem_hk5.tif',V+'dem_hk5.tif')]; assert all(os.path.exists(W+a) for a,b in L)
    for a,b in L:
        if b.endswith('dem_30.tif'): k=K+os.path.basename(os.path.dirname(b)); os.makedirs(k,exist_ok=True); assert not os.path.exists(k+'/dem_30.tif'); os.rename(b,k+'/dem_30.tif')
        os.replace(W+a,b); print('swapped',b)
if sys.argv[1]=='verify':
    for f,n,o in ((E+'dem_10.tif','dem_10',0),(V+'dem_10.tif','dem_10',off()),(V+'dem_hk5.tif','dem_hk5',0)):
        q=np.load(D+f'raw/terrain/joints/{n}.npz')
        with rasterio.open(f) as b: print(f,b.shape,'corrected cells, not as calculated',diff(b,o,dict(row=q['row'],col=q['col'],old=q['new'])))
    for d in (E,V): print(d,'dem_30 against dem_10[1::3,1::3]',third(d+'dem_10.tif',d+'dem_30.tif'))
