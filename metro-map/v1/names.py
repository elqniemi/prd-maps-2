# all named features -> names.json {name:[(lon,lat,kind)]}
import osmium,json,collections,sys
D=collections.defaultdict(list); loc={}
fp=osmium.FileProcessor(sys.argv[1]).with_locations()
for o in fp:
    if o.is_relation(): continue
    t=o.tags; n=t.get('name')
    if not n: continue
    k=next((x+'='+t[x] for x in('place','highway','leisure','amenity','landuse','building','natural','waterway','shop','tourism','railway','public_transport') if x in t),'')
    if k.startswith('waterway') : continue
    if o.is_node(): p=(o.location.lon,o.location.lat)
    else:
        q=[x for x in o.nodes if x.location.valid()]
        if not q: continue
        if k.startswith('highway'):
            for x in q[::max(1,len(q)//4)]: D[n].append((round(x.location.lon,4),round(x.location.lat,4),k))
            continue
        p=(sum(x.location.lon for x in q)/len(q),sum(x.location.lat for x in q)/len(q))
    D[n].append((round(p[0],4),round(p[1],4),k))
json.dump(D,open(sys.argv[2],'w'),ensure_ascii=False); print(len(D))
