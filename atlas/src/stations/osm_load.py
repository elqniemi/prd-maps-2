"""Read the filtered OSM extract into a pickle of features in PRDTM metres.  usage: osm_load.py filtered.osm.pbf out.pkl
feature = dict(id,'n|w|r', geom: 'p' (xy) | 'l' (N,2) | 'a' [(outer,[holes])], tags)"""
import sys, pickle, numpy as np, osmium
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/common')
from proj import ll2xy
KEEP = ('indoor','level','railway','public_transport','highway','room','stairs','building:levels:underground','conveying','building')
CTX = len(sys.argv) > 3 and sys.argv[3] == 'ctx'            # surroundings: buildings, streets, green, water
def ok(t): return ('building' in t or 'building:part' in t or t.get('highway') in HW or t.get('natural') in ('water', 'coastline', 'wood') or 'leisure' in t or t.get('landuse') in ('grass', 'forest', 'recreation_ground')) if CTX else any(k in t for k in KEEP)
HW = {'motorway','trunk','primary','secondary','tertiary','residential','unclassified','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link','living_street','service','pedestrian'}
P, L, A_, seen, xs = [], [], [], set(), []
def add(co):                                   # collects lon/lat, projected in bulk at the end
    i = len(xs); xs.extend(co); return (i, len(co))
class H(osmium.SimpleHandler):
    def node(s, n):
        if len(n.tags) and ok(n.tags): P.append(dict(id=n.id, k='n', tags=dict(n.tags), g=('p', add([(n.location.lon, n.location.lat)]))))
    def way(s, w):
        if len(w.tags) and ok(w.tags):
            c = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
            if len(c) > 1: L.append(dict(id=w.id, k='w', tags=dict(w.tags), closed=w.is_closed(), nodes=[n.ref for n in w.nodes], g=('l', add(c))))
    def area(s, a):
        if a.from_way() or not ok(a.tags): return
        g = [(add([(n.lon, n.lat) for n in o]), [add([(n.lon, n.lat) for n in i]) for i in a.inner_rings(o)]) for o in a.outer_rings()]
        if g: A_.append(dict(id=a.orig_id(), k='r', tags=dict(a.tags), g=('a', g)))
H().apply_file(sys.argv[1], locations=True, idx='flex_mem')
q = np.array(xs); x, y = ll2xy(q[:, 0], q[:, 1]); q = np.c_[x, y]; r = lambda t: q[t[0]:t[0]+t[1]]
for f in P: f['g'] = ('p', r(f['g'][1])[0])
for f in L: f['g'] = ('l', r(f['g'][1]))
for f in A_: f['g'] = ('a', [(r(o), [r(i) for i in h]) for o, h in f['g'][1]])
pickle.dump(P+L+A_, open(sys.argv[2], 'wb')); print(len(P), len(L), len(A_))
