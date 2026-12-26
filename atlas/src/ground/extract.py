"""OSM extract -> data/raw/ground/{areas,lines,points}.parquet (tags json + WKB in PRDTM). usage: extract.py file.osm.pbf"""
import os,sys,json,osmium,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq,time
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy,EXTENT,A
OUT=os.environ.get('GROUND_RAW',A+'/data/raw/ground/'); EXTENT=eval(os.environ.get('GROUND_EXTENT','EXTENT')); SRC=sys.argv[1]; t0=time.time()
AK=('landuse','natural','leisure','amenity','aeroway','man_made','waterway','water','tourism','historic','railway','highway','area:highway','public_transport','place','wetland','power','boundary','military','attraction','golf','bridge','tunnel','harbour','industrial','sport','plant:source','reservoir_type','seamark:type','parking')
LK=('highway','railway','waterway','route','man_made','aeroway','natural','power','aerialway','leisure','barrier','attraction','roller_coaster')
PK=('power','man_made','natural','aeroway','seamark:type','highway','leisure','tourism','historic','amenity','railway','emergency','bridge','bridge:support')
def tj(o): return json.dumps({t.k:t.v for t in o.tags if not t.k.startswith(('name:','source','note','addr:','gns','old_','alt_','wikipedia','contact')) or t.k in('name:en','name:zh')},ensure_ascii=False)
class W:
    def __init__(s,n): s.n=n; s.w=None; s.b=[]; s.c=0
    def add(s,*r):
        s.b.append(r)
        if len(s.b)>=100000: s.flush()
    def flush(s):
        if not s.b: return
        ids,cl,tg,g=zip(*s.b); g=shapely.from_wkb(np.array(g,object)) if isinstance(g[0],bytes) else np.array(g,object)
        g=shapely.transform(g,lambda c:np.column_stack(ll2xy(c[:,0],c[:,1]))); b=shapely.bounds(g)
        k=(b[:,0]<EXTENT[2]+3000)&(b[:,2]>EXTENT[0]-3000)&(b[:,1]<EXTENT[3]+3000)&(b[:,3]>EXTENT[1]-3000)
        T=pa.table(dict(id=pa.array(ids),k=pa.array(cl),tags=pa.array(tg),geom=pa.array(shapely.to_wkb(g),pa.binary()))).filter(pa.array(k))
        if s.w is None: s.w=pq.ParquetWriter(OUT+s.n+'.parquet',T.schema,compression='zstd')
        s.w.write_table(T); s.c+=T.num_rows; s.b=[]
    def close(s): s.flush(); s.w.close(); print(s.n,s.c,time.time()-t0,flush=True)
fab=osmium.geom.WKBFactory(); bad=0; err=None
if 'areas' in sys.argv:
    w=W('areas')
    for o in osmium.FileProcessor(SRC).with_areas(osmium.filter.KeyFilter(*AK)).with_filter(osmium.filter.KeyFilter(*AK)):
        if not o.is_area(): continue
        t=o.tags
        if 'building' in t and not any(k in t for k in('man_made','aeroway','amenity','leisure','railway')): continue
        k=next((k for k in AK if k in t),None)
        if k is None or (k=='highway' and t.get('area')!='yes'): continue
        if k=='boundary' and t.get('boundary') not in('national_park','protected_area'): continue
        try: w.add(o.id,k,tj(o),bytes.fromhex(fab.create_multipolygon(o)))
        except Exception as e: bad+=1; err=e
    w.close(); print('bad',bad,err)
if 'lines' in sys.argv:
    w=W('lines'); p=W('points')
    for o in osmium.FileProcessor(SRC,osmium.osm.NODE|osmium.osm.WAY).with_locations().with_filter(osmium.filter.KeyFilter(*set(LK+PK))):
        t=o.tags
        if o.is_node():
            k=next((k for k in PK if k in t),None)
            if k=='highway' and t['highway'] not in('street_lamp','toll_gantry','elevator'): continue
            if k: p.add(o.id,k,tj(o),shapely.Point(o.location.lon,o.location.lat))
            continue
        k=next((k for k in LK if k in t),None)
        if k is None: continue
        try:
            c=[(n.lon,n.lat) for n in o.nodes if n.location.valid()]
            if len(c)>1: w.add(o.id,k,tj(o),shapely.LineString(c))
        except Exception as e: bad+=1; err=e
    w.close(); p.close(); print('bad',bad,err)
