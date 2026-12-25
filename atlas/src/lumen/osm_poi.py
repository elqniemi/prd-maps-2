"""named POIs and lighting tags from the OSM extract -> data/raw/lumen/osm_poi.parquet (points) and osm_lit.parquet (way id, lit)"""
import sys,json,osmium,numpy as np,pyarrow as pa,pyarrow.parquet as pq
A='/home/user/prd-atlas/'; SRC=sys.argv[1]
K=('shop','amenity','tourism','office','leisure','healthcare','craft','railway','public_transport','cinema','historic','building')
S=('name','name:zh','name:zh-Hant','name:zh-Hans','name:en','level','addr:housenumber','addr:street','opening_hours','lit','cuisine')
P=[];L=[]
ff=osmium.FileProcessor(SRC,osmium.osm.NODE|osmium.osm.WAY).with_locations().with_filter(osmium.filter.KeyFilter(*K,'lit','light_source'))
for o in ff:
    t=o.tags
    if o.is_way() and 'highway' in t:
        if 'lit' in t: L.append((o.id,t['lit']))
        continue
    if o.is_node() and t.get('highway')=='street_lamp': continue
    if not any(k in t for k in('name','name:zh','name:en')): continue
    k=next((k for k in K if k in t),None)
    if k is None or t[k] in('no','bus_stop','platform','stop_position','bench'): continue
    if o.is_node(): x,y=o.location.lon,o.location.lat
    else:
        c=[(n.lon,n.lat) for n in o.nodes if n.location.valid()]
        if not c: continue
        x,y=np.mean(c,0)
    P.append((o.id,'n' if o.is_node() else 'w',k,t[k],x,y,json.dumps({s:t[s] for s in S if s in t},ensure_ascii=False)))
z=list(zip(*P)); pq.write_table(pa.table(dict(id=z[0],t=z[1],k=z[2],v=z[3],lon=z[4],lat=z[5],tags=z[6])),A+'data/raw/lumen/osm_poi.parquet',compression='zstd')
z=list(zip(*L)); pq.write_table(pa.table(dict(id=z[0],lit=z[1])),A+'data/raw/lumen/osm_lit.parquet',compression='zstd')
import collections; print(len(P),len(L),collections.Counter((p[2]) for p in P).most_common(),collections.Counter(l[1] for l in L).most_common(8))
