"""Underground station boxes that OSM/Overture list as plain buildings -> data/raw/buildings/ug_stations.json {overture id: [name, reason]}; build.py does not extrude them.
(Buildings flagged is_underground or with level < 0 are dropped in build.py anyway.) Rule for the rest: OSM train_station/transportation outline without height, positive floor count or positive level, >= 1000 m2,
unnamed or named like the station, within 130 m (same name: 250 m) of a station of rail.json whose tracks are all in tunnel; or floor tag <= 0. Outlines replaced by a landmark model are kept."""
import json,pyarrow.parquet as pq,numpy as np,glob,re,shapely
from scipy.spatial import cKDTree
A='/home/user/prd-atlas'; R=A+'/data/raw/buildings/'; S=json.load(open(A+'/data/derived/rail.json'))['stations']; S=S if isinstance(S,list) else list(S.values())
key=lambda s:re.sub(r'(地铁|地鐵|城际)?(站|Station|station)$','',re.split(r'[ (（]',(s or '').strip())[0])
xy=np.array([s['xy'] for s in S]); tun=[{t.get('struct') for l in s['lines'] for t in l.get('stops',[])}=={'tunnel'} for s in S]; nm=[{key(s['zh']),s.get('en') or '-'}|{key(a) for a in s.get('alt') or [] if isinstance(a,str)} for s in S]; t=cKDTree(xy); keep={str(x) for p in glob.glob(A+'/data/models/index*.json') for e in json.load(open(p)) for x in e.get('replaces') or []}
b=pq.read_table(R+'osm_btags.parquet').to_pydict(); lev={}
for i,s in zip(b['id'],b['t']):
    v=json.loads(s).get('building:levels')
    if v and re.fullmatch(r'-?\d+',v.strip()): lev[i]=int(v)
o={}
for p in glob.glob(R+'blk/ov_*.parquet'):
    for r in pq.read_table(p,columns=['oid','rec','osm','name','class','level','is_underground','height','num_floors','area','geom']).to_pylist():
        if not r['osm'] or r['is_underground'] or (r['level'] or 0)<0 or r['oid'] in keep: continue
        L=lev.get(re.match(r'([wr]\d+)',r['rec']).group(1))
        if L is not None and L<=0 and r['class'] in('train_station','transportation'): o[r['oid']]=[r['name'],'floor tag <= 0']; continue
        if r['class'] not in('train_station','transportation') or r['height'] or r['num_floors'] or (L or 0)>0 or (r['level'] or 0)>0 or r['area']<1000: continue
        c=shapely.from_wkb(r['geom']).centroid
        for i in t.query_ball_point([c.x,c.y],250):
            d=np.hypot(*(xy[i]-[c.x,c.y])); same=key(r['name']) in nm[i]
            if tun[i] and ((same and r['name']) or (not r['name'] and d<130)): o[r['oid']]=[r['name'],'tunnel station '+S[i]['zh']]; break
json.dump(o,open(R+'ug_stations.json','w'),ensure_ascii=False,indent=0); print(len(o)); print([(v[0],v[1]) for v in o.values()])
