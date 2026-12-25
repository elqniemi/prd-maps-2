"""Official Hong Kong outlines (LandsD Building Outline, HKPD levels) -> raw/buildings/hk.parquet in PRDTM with stacked podium/tower heights."""
import sqlite3,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq,struct
from pyproj import Transformer
import sys; sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import PRDTM,A
c=sqlite3.connect(f'file:{A}/data/raw/landsd_building/Building_Outline_Public_v20261221.gpkg?mode=ro',uri=True)
R=c.execute("select geom,BuildingBlockType,BuildingCSUID,BuildingNameEN,BuildingNameTC,BaseHeight,TopHeight,Storeys from Building where Status='Active'").fetchall()
def wkb(b): f=b[3]; return bytes(b[8+{0:0,1:32,2:48,3:48,4:64}[(f>>1)&7]:])
g=shapely.force_2d(shapely.from_wkb(np.array([wkb(r[0]) for r in R],object))); tr=Transformer.from_crs('EPSG:2326',PRDTM,always_xy=True)
g=shapely.transform(g,lambda p:np.column_stack(tr.transform(p[:,0],p[:,1]))); bad=~shapely.is_valid(g); g[bad]=shapely.make_valid(g[bad],method='structure',keep_collapsed=False); print('invalid',bad.sum())
P,ix=shapely.get_parts(g,return_index=True); k=shapely.get_type_id(P)==3; P,ix=P[k],ix[k]; s=shapely.simplify(P,0.15); k=shapely.is_valid(s)&~shapely.is_empty(s); P[k]=s[k]
f=lambda j:np.array([np.nan if R[i][j] is None else R[i][j] for i in ix],float); base,top,st=f(5),f(6),f(7); ty=np.array([R[i][1] for i in ix]); n=len(P); ar=shapely.area(P); print(n)
pod=ty=='Podium'; tow=ty=='Tower'; h=top-base; h0=np.zeros(n); gnd=base.copy(); q=np.zeros(n,'u1')
# stack: supporting solids = podiums and towers whose top is close to / above this base and whose base is lower
sup=np.nonzero((pod|tow)&np.isfinite(h)&(h>2))[0]; pt=shapely.point_on_surface(P); tree=shapely.STRtree(P[sup])
def ground(idx):
    i,j=tree.query(pt[idx],predicate='intersects'); j=sup[j]; i=idx[i]; k=(i!=j)&(base[j]<base[i]-1.5)&(top[j]>base[i]-np.where(pod[j],6,3)); i,j=i[k],j[k]
    o=np.argsort(-base[j]); gnd[i[o]]=base[j[o]]
ground(np.nonzero(np.isfinite(base))[0]); raised=np.isfinite(gnd)&(base-gnd>1.5); h0[raised]=(base-gnd)[raised]; h=top-gnd; print('stacked',raised.sum())
miss=~np.isfinite(h)|(h<1.2)
op=ty=='Open-sided Structure'; te=ty=='Temporary Structure'
h=np.where(miss&op,3.8,np.where(miss&te,3.0,np.where(miss,np.maximum(st*3.3,3.3),h))); h=np.where(np.isfinite(h),h,3.5); q[miss]=2; h0[op]=np.maximum(h[op]-0.6,h0[op])
stone=(ar>140)&(ar<170)&(h>285)&np.array([R[i][3] is None for i in ix]); print('stonecutters pylons',stone.sum()); keep=ar>2
T=pa.table(dict(csuid=[R[i][2] for i in ix],ty=ty.tolist(),en=[R[i][3] for i in ix],zh=[R[i][4] for i in ix],h=h.astype('f4'),h0=h0.astype('f4'),gnd=gnd.astype('f4'),st=st.astype('f4'),q=q,area=ar.astype('f4'),geom=pa.array(shapely.to_wkb(P),pa.binary()))).filter(pa.array(keep))
pq.write_table(T,A+'/data/raw/buildings/hk.parquet',compression='zstd'); print(T.num_rows)
for a in('Two International Finance Centre','International Commerce Centre','Central Plaza','The Cullinan I','Cullinan West Tower 5'):
    print(a,[(ty[i],round(h0[i],1),round(h[i],1)) for i in range(n) if R[ix[i]][3]==a])
x=h[tow&~miss]; print(np.percentile(x,[5,25,50,75,90,95,99,99.9]))
