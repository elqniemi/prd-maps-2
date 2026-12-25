"""Build a small local db (pickle) of OSM features (HK + Macau) in PRDTM: buildings, building parts, piers, bridges, towers..."""
import osmium, shapely, shapely.wkb, pickle, sys
sys.path.insert(0, '/home/user/prd-atlas/src')
from common.proj import ll2xy, A
D = A+'/data/raw/landmarks_hk/'
KEYS = ('building', 'building:part', 'man_made', 'tourism', 'leisure', 'attraction', 'historic', 'amenity', 'bridge', 'sport', 'natural')
def conv(g):
    return shapely.transform(g, lambda a: __import__('numpy').stack(ll2xy(a[:, 0], a[:, 1]), 1))
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.o = []; s.w = osmium.geom.WKBFactory()
    def area(s, a):
        t = a.tags
        if any(k in t for k in KEYS):
            try: g = s.w.create_multipolygon(a)
            except Exception: return
            s.o.append(('w' if a.from_way() else 'r', a.orig_id(), dict(t), g))
    def way(s, w):
        t = w.tags
        if not w.is_closed() and ('bridge' in t or 'man_made' in t or 'attraction' in t or 'bridge:support' in t):
            try: s.o.append(('l', w.id, dict(t), s.w.create_linestring(w)))
            except Exception: pass
    def node(s, n):
        t = n.tags
        if any(k in t for k in ('man_made', 'historic', 'bridge:support', 'attraction')) or ('tourism' in t and 'name' in t):
            s.o.append(('n', n.id, dict(t), s.w.create_point(n)))
h = H(); h.apply_file(D+'hkmo.osm.pbf', locations=True, idx='flex_mem')
out = [(k, i, t, conv(shapely.from_wkb(bytes.fromhex(g) if isinstance(g, str) else g))) for k, i, t, g in h.o]
pickle.dump(out, open(D+'osm.pkl', 'wb')); print(len(out), sum('building:part' in o[2] for o in out))
