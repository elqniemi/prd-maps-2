"""mapped underground/indoor footways -> raw/rail/passages.pkl"""
import osmium,pickle,sys
import numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
R='/home/user/prd-atlas/data/raw/rail/'; out=[]
for o in osmium.FileProcessor(sys.argv[1]).with_locations():
    if o.is_way():
        t=dict(o.tags)
        if t.get('highway') not in('corridor','footway','steps','pedestrian','elevator') : continue
        n=t.get('level') or t.get('layer') or '0'
        try: u=float(n.split(';')[0].split('-')[0] or -1)<0
        except: u=False
        if not(t['highway']=='corridor' or t.get('indoor')=='yes' or u and t.get('tunnel') in('yes','building_passage') or u and t.get('level')): continue
        P=np.array([ll2xy(x.lon,x.lat) for x in o.nodes if x.location.valid()],float)
        if len(P)>1: out.append((P,{k:t[k] for k in('highway','level','layer','name','indoor') if k in t}))
pickle.dump(out,open(R+'passages.pkl','wb')); print(len(out))
