"""admin cells + place points on the km grid"""
import duckdb,numpy as np,json,shapely,rasterio.features as rf,rasterio.transform as rt
from geo import *; from shapely import transform
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
T=rt.from_origin(X0,Y1,RES,RES)
q=duckdb.sql(f"""select country,subtype,names."primary",names.common['en'],names.common['zh-Hans'],names.common['zh'],names.common['zh-Hant'],geometry from '{D}ov_division_area.parquet'
 where class='land' and ((country='CN' and subtype in('locality','localadmin','county','region')) or (country='HK' and subtype='region') or (country='MO' and subtype='region'))""").to_arrow_table().to_pylist() if False else None
import pyarrow.parquet as pq
rows=[]
for r in pq.read_table(D+'ov_division_area.parquet').to_pylist():
    if r['class']!='land': continue
    k=(r['country'],r['subtype'])
    if k not in {('CN','locality'),('CN','localadmin'),('CN','county'),('HK','region'),('MO','region')}: continue
    c=dict(r['names']['common'] or []); g=transform(shapely.from_wkb(r['geometry']),lambda a:np.column_stack(km(a[:,0],a[:,1])))
    if g.geom_type not in('Polygon','MultiPolygon'): continue
    p=g.representative_point()
    if not(X0<p.x<X1 and Y0<p.y<Y1): continue
    rows.append(dict(k=k,n=r['names']['primary'],en=c.get('en'),g=g,a=g.area))
from collections import Counter
print(Counter(r['k'] for r in rows))
for k in {('CN','localadmin'),('CN','county'),('MO','region'),('HK','region')}: print(k,[(r['n'],r['en'],round(r['a'])) for r in rows if r['k']==k][:90])
L=[r for r in rows if r['k']==('CN','locality')]; print(sorted([(r['n'],round(r['a'],1)) for r in L],key=lambda t:-t[1])[::25])
print('named en',sum(bool(r['en']) for r in L))
rows.sort(key=lambda r:-r['a'])
use=[r for r in rows if r['k'][1]=='locality' or r['k'][0] in('HK','MO')]
ras=rf.rasterize(((r['g'],i+1) for i,r in enumerate(use)),out_shape=(H,W),transform=T,fill=0,dtype='int32')
NC=len(use); dd=[r for r in rows if r['k'][1] in('localadmin',)]; dd.sort(key=lambda r:-r['a']); co=[r for r in rows if r['k'][1]=='county']
import re
okc=np.array([0]+[1 if r['k'][0]!='CN' or re.search('(街道|镇|乡|林场|农场|开发区|管理区|工业园区|试验区|办事处)$',r['n']) else 0 for r in use],bool)
ras=np.where(okc[ras],ras,0); fill=rf.rasterize(((r['g'],NC+i+1) for i,r in enumerate(co+dd)),out_shape=(H,W),transform=T,fill=0,dtype='int32'); ras=np.where(ras==0,fill,ras); use=use+co+dd
land=np.load(D+'ras.npz')['land']; print('land uncovered',((ras==0)&(land>0)).sum()/land.sum())
np.savez_compressed(D+'cells.npz',ras=ras); json.dump([dict(k=r['k'],n=r['n'],en=r['en'],a=r['a'],x=r['g'].centroid.x,y=r['g'].centroid.y) for r in use],open(D+'cells.json','w'),ensure_ascii=False)
from collections import defaultdict
C=Counter()
pt=[]
for r in pq.read_table(D+'ov_division.parquet').to_pylist():
    g=shapely.from_wkb(r['geometry']); x,y=km(g.x,g.y); C[r['subtype'],r['class']]+=1
    pt.append((float(x),float(y),r['subtype'],r['class'],r['names']['primary'],dict(r['names']['common'] or []).get('en'),r['population']))
print(C); json.dump(pt,open(D+'points.json','w'),ensure_ascii=False)
hk=[p for p in pt if -45<p[0]<95 and -80<p[1]<-32 and p[3] in('town','suburb','quarter','neighbourhood','city')]; print(len(hk),[(p[4],p[2],p[3]) for p in hk if ord(p[4][0])>0][:150])
