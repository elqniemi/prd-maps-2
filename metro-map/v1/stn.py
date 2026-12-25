import osmium,json
R=[];n=w=0
try:
    for o in osmium.FileProcessor('prd.osm.pbf'):
        if o.is_way(): w+=1; continue
        if not o.is_node(): continue
        t=o.tags; n+=1
        rv=t.get('railway'); f=None
        if rv in('station','halt','tram_stop'): f='O'
        for p in('construction','proposed','planned','disused','abandoned'):
            if t.get(p+':railway') in('station','halt','tram_stop','yes') or (rv==p and (t.get(p) in('station','halt','tram_stop') or t.get('name'))) or (t.get(p)=='station'): f=p
        if t.get('public_transport')=='station' and not f and t.get('train','')+t.get('subway',''): f='pt'
        if f and t.get('name'): R.append((o.id,o.location.lon,o.location.lat,f,dict(t)))
except Exception as e: print(e)
json.dump(R,open('stn.json','w'),ensure_ascii=False); print(n,w,len(R))
import collections; print(collections.Counter(r[3] for r in R))
for r in R:
    if r[3]!='O': print(r[3],r[4].get('name'),r[4].get('name:en'),r[4].get('network'),r[4].get('station'),round(r[1],3),round(r[2],3))
