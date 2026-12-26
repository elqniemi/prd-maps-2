"""Read the filtered OSM extract into a pickle of features in PRDTM metres.  usage: osm_load.py filtered.osm.pbf out.pkl
feature = dict(id,'n|w|r', geom: 'p' (xy) | 'l' (N,2) | 'a' [(outer,[holes])], tags)"""
import sys, pickle, numpy as np, osmium
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/common')
from proj import ll2xy
KEEP = ('indoor','level','railway','public_transport','highway','room','stairs','building:levels:underground','conveying','building')
CTX = len(sys.argv) > 3 and sys.argv[3] == 'ctx'            # surroundings: buildings, streets, green, water
STREET = len(sys.argv) > 3 and sys.argv[3] == 'street'      # 4th argument: list of 'lon lat' lines. Paths, crossings, single trees, car parks, squares, plots within 600 m of these points
if STREET:
    BOX = np.loadtxt(sys.argv[4]); GR = {(int(x//.01)+i, int(y//.01)+j) for x, y in BOX for i in (-1, 0, 1) for j in (-1, 0, 1)}
    def near(x, y): return (int(x//.01), int(y//.01)) in GR and bool(((np.abs(BOX[:, 0]-x) < .0062) & (np.abs(BOX[:, 1]-y) < .0057)).any())
    KEEP2 = ('landuse', 'natural', 'barrier', 'place', 'area:highway', 'man_made', 'footway', 'construction', 'surface', 'crossing')
else: near = lambda x, y: True
def ok(t): return (t.get('highway') in ('footway', 'path', 'cycleway', 'steps', 'track', 'crossing', 'bus_stop', 'street_lamp', 'traffic_signals', 'construction') or t.get('amenity') in ('parking', 'bus_station', 'fountain', 'taxi') or any(k in t for k in KEEP2)) and 'building' not in t if STREET else ('building' in t or 'building:part' in t or t.get('highway') in HW or t.get('natural') in ('water', 'coastline', 'wood') or 'leisure' in t or t.get('landuse') in ('grass', 'forest', 'recreation_ground')) if CTX else any(k in t for k in KEEP)
HW = {'motorway','trunk','primary','secondary','tertiary','residential','unclassified','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link','living_street','service','pedestrian'}
P, L, A_, seen, xs = [], [], [], set(), []
def add(co):                                   # collects lon/lat, projected in bulk at the end
    i = len(xs); xs.extend(co); return (i, len(co))
class H(osmium.SimpleHandler):
    def node(s, n):
        if len(n.tags) and (not STREET or near(n.location.lon, n.location.lat)) and ok(n.tags): P.append(dict(id=n.id, k='n', tags=dict(n.tags), g=('p', add([(n.location.lon, n.location.lat)]))))
    def way(s, w):
        if len(w.tags) and ok(w.tags):
            c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(c) > 1 and (not STREET or any(near(*q) for q in c[::max(1, len(c)//12)])): L.append(dict(id=w.id, k='w', tags=dict(w.tags), closed=w.is_closed(), nodes=[n.ref for n in w.nodes], g=('l', add(c))))
    def area(s, a):
        if a.from_way() or not ok(a.tags): return
        g = [(add([(n.lon, n.lat) for n in o]), [add([(n.lon, n.lat) for n in i]) for i in a.inner_rings(o)]) for o in a.outer_rings()]
        if g and (not STREET or any(near(xs[i[0]+k][0], xs[i[0]+k][1]) for i, _ in g for k in range(0, i[1], max(1, i[1]//12)))): A_.append(dict(id=a.orig_id(), k='r', tags=dict(a.tags), g=('a', g)))
H().apply_file(sys.argv[1], locations=True, idx='flex_mem')
q = np.array(xs); x, y = ll2xy(q[:, 0], q[:, 1]); q = np.c_[x, y]; r = lambda t: q[t[0]:t[0]+t[1]]
for f in P: f['g'] = ('p', r(f['g'][1])[0])
for f in L: f['g'] = ('l', r(f['g'][1]))
for f in A_: f['g'] = ('a', [(r(o), [r(i) for i in h]) for o, h in f['g'][1]])
pickle.dump(P+L+A_, open(sys.argv[2], 'wb')); print(len(P), len(L), len(A_))
