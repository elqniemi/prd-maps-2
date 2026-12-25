"""query: q.py name-regex | q.py lon lat radius"""
import pickle,sys,re,shapely,numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src')
from common.proj import ll2xy,xy2ll,A
import pyarrow.parquet as pq
db=pickle.load(open(A+'/data/raw/landmarks_hk/osm.pkl','rb'))
def show(o):
    k,i,t,g=o; c=g.centroid; lo,la=xy2ll(c.x,c.y); a=g.area
    T={x:y for x,y in t.items() if re.match(r'(name(:en|:zh)?$|building|height|min_height|roof|levels|man_made|bridge|leisure|layer)',x)}
    print(k,i,f'{lo:.5f},{la:.5f} A={a:.0f} L={g.length:.0f}',T)
if len(sys.argv)==2:
    r=re.compile(sys.argv[1],re.I)
    for o in db:
        if any(r.search(v) for k,v in o[2].items() if k.startswith(('name','alt_name','old_name'))): show(o)
else:
    x,y=ll2xy(float(sys.argv[1]),float(sys.argv[2])); p=shapely.Point(x,y).buffer(float(sys.argv[3]))
    for o in db:
        if o[3].intersects(p) and ('building' in o[2] or 'building:part' in o[2] or 'man_made' in o[2]): show(o)
