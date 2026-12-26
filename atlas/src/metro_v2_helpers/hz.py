import osmium,sys
from geo import km
import numpy as np
F=__import__('os').environ['V2_WORK']+'/data/prd.osm.pbf'
st=[];w=[]
class H(osmium.SimpleHandler):
    def node(s,n):
        t=n.tags
        if t.get('railway') in('station','halt','construction','proposed') or 'proposed:railway' in t or t.get('public_transport')=='station':
            nm=t.get('name','')
            if any(k in nm for k in('惠东','惠阳','惠州南','惠城南','仲恺')): st.append((nm,round(n.location.lon,3),round(n.location.lat,3),{k.k:k.v for k in t if k.k in('old_name','railway','name:en','network','operator','alt_name','station')}))
    def way(s,x):
        t=x.tags; nm=t.get('name','')
        if 'railway' in t and any(k in nm for k in('厦深','广汕','深汕','杭深','汕')):
            try: w.append((nm,t['railway'],np.array([(n.lon,n.lat) for n in x.nodes])))
            except Exception: pass
        if any(k in nm for k in('惠东','惠阳','惠州南')) and (t.get('railway') or t.get('building')=='train_station'): 
            try: st.append((nm,round(x.nodes[0].lon,3),round(x.nodes[0].lat,3),'way',t.get('railway'),t.get('old_name')))
            except Exception: st.append((nm,'way'))
H().apply_file(F,locations=True)
for s in st:
    if len(s)<4: print(s); continue
    d={}
    for nm,r,c in w:
        q=np.hypot((c[:,0]-s[1])*102,(c[:,1]-s[2])*111).min(); d[nm,r]=min(d.get((nm,r),99),round(float(q),2))
    print(s,km(s[1],s[2]),sorted(d.items(),key=lambda t:t[1])[:3])
