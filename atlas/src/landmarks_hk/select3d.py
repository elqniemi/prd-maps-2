"""which LandsD models belong to which landmark -> data/raw/landmarks_hk/lsd3d/select.json {slug:[[sheet,id_ind,bytes]...]}"""
import json, re, shapely, numpy as np
from kit import *
import fetch3d, sites
from gltf import T
def pos(i): return T.transform(800000+int(i[1:6]), 800000+int(i[6:11]))      # model id carries its HK1980 grid reference
_b = {}
def sheets_near(kind, g):
    if kind not in _b: _b[kind] = {s: shapely.box(*shapely.from_geojson(json.dumps(f['geometry'])).bounds) for s, f in fetch3d.index(kind).items()}
    ll = shapely.transform(g, lambda p: np.stack(xy2ll(p[:, 0], p[:, 1]), 1)); return [s for s, b in _b[kind].items() if b.intersects(ll)]
def area(R): return shapely.union_all([shapely.make_valid(geom(k)) for k in R['osm']]+[Point(*ll2xy(a, b)).buffer(r) for a, b, r in R['circ']])
if __name__ == '__main__':
    rx = re.compile(sys.argv[1] if len(sys.argv) > 1 else '.'); p = fetch3d.R+'select.json'; out = json.load(open(p)) if os.path.exists(p) else {}; tot = 0
    for R in sites.sites():
        if not rx.search(R['slug']): continue
        L = [[a, b, sum(q[2] for q in fetch3d.models('ind', a)[b])] for a, b in R['ids']]; G = area(R).buffer(3)
        if L and not R['osm'] and not R['circ']: out[R['slug']] = L; continue
        for s in sheets_near('ind', G):
            for i, m in fetch3d.models('ind', s).items():
                if re.match(r'^[BI]\d{10}', i) and not (i[0] == 'I' and i[11:13] == '01') and G.contains(Point(*pos(i))): L.append([s, i, sum(q[2] for q in m)])
        out[R['slug']] = L; n = sum(q[2] for q in L)/1e6; tot += n; print(R['slug'], len(L), f'{n:.1f} MB', [(q[1], round(q[2]/1e6, 1)) for q in sorted(L, key=lambda q: -q[2])[:4]], flush=True)
    json.dump(out, open(fetch3d.R+'select.json', 'w')); print('total', tot)
