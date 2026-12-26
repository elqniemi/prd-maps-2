import osmium,json,re
F='../data/prd.osm.pbf'
P=[];T=[]
class H(osmium.SimpleHandler):
    def node(s,n):
        t=n.tags; nm=t.get('name')
        if nm and any(k in t for k in('railway','public_transport','construction:railway','proposed:railway','subway','train')): P.append((nm,n.location.lon,n.location.lat,{k.k:k.v for k in t if k.k in('railway','public_transport','station','construction','highway','note','network','ref','name:en','bus','train','subway')}))
    def way(s,w):
        t=w.tags; nm=t.get('name','')
        try: c=[(round(n.lon,5),round(n.lat,5)) for n in w.nodes]
        except Exception: return
        if t.get('railway') in('construction','proposed') : T.append((nm or t.get('construction:name') or t.get('proposed:name') or '',t['railway'],{k.k:k.v for k in t if k.k in('construction','proposed','ref','service')},c))
        elif nm and (nm.endswith('站') or 'railway' in t and t.get('railway') in('station','platform','halt') or t.get('building') in('train_station','construction') or t.get('public_transport')): 
            x=sum(a for a,b in c)/len(c);y=sum(b for a,b in c)/len(c); P.append((nm,x,y,{**{k.k:k.v for k in t if k.k in('railway','public_transport','station','building','highway','name:en')},'way':1}))
H().apply_file(F,locations=True)
json.dump([P,T],open('../data/ext.json','w'),ensure_ascii=False); print(len(P),len(T))
from collections import Counter
print(Counter((n,k) for n,k,_,_ in T).most_common(150))
