"""harbours.py: outlines of shelters, marinas, fishing harbours, basins and cargo working areas from OSM -> data/raw/ground/harbours.parquet (id, name, tags, geom WKB in PRDTM). Input for ports.py."""
import sys,re,json,osmium,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy,A
S=A+'/data/raw/osm/prd.osm.pbf'; R=re.compile('避风塘|避風塘|typhoon shelter|渔港|漁港|sheltered anchorage|yacht club|遊艇會|游艇会|cargo working|cargo handling|裝卸區|遊艇停泊',re.I); F=osmium.geom.WKBFactory(); O=[]
def hit(t):
    n=t.get('name','')+' '+t.get('name:en','')
    if t.get('highway') or t.get('public_transport') or t.get('area:highway') or t.get('shop') or t.get('tourism') or t.get('boundary')=='protected_area' or t.get('landuse')=='residential' or 'Victoria Harbour' in n: return False
    return t.get('leisure')=='marina' or t.get('harbour')=='yes' or t.get('landuse')=='harbour' or t.get('seamark:type') in('harbour','small_craft_facility') or 'small_craft' in t.get('seamark:anchorage:category','') or bool(R.search(n))
K=osmium.filter.KeyFilter('leisure','harbour','seamark:type','natural','name','landuse')
for o in osmium.FileProcessor(S).with_areas(K).with_filter(K):
    t=dict(o.tags)
    if o.is_relation() or not hit(t): continue
    try:
        if o.is_node(): k,g='n',F.create_point(o)
        elif o.is_area(): k,g='a',F.create_multipolygon(o)
        elif o.is_way() and not o.is_closed(): k,g='l',F.create_linestring(o)
        else: continue
    except Exception: continue
    g=shapely.transform(shapely.from_wkb(g),lambda c: np.column_stack(ll2xy(c[:,0],c[:,1]))); i=o.id if k!='a' else o.orig_id()*(1 if o.from_way() else -1); O.append((k,i,t.get('name',''),json.dumps(t,ensure_ascii=False),shapely.to_wkb(g),g.area))
pq.write_table(pa.table(dict(zip(('kind','id','name','tags','geom','area'),map(list,zip(*O))))),A+'/data/raw/ground/harbours.parquet'); print(len(O))
