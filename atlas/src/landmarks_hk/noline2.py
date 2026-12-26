"""noline2.py: visible outlines whose id belongs to no model, matched with the tile buildings whose own id has no outline (after noline.py)"""
import json as js, sys, types
from kit import *
import lsd_build as l, fetch3d as F, visible as V_
from pyproj import Transformer
from common.proj import PRDTM
D = l.ld(); J = js.load(open(l.IDX)); known = {i[1:11] for e in J for i in (e.get('lsd') or [])+[x for k in ('photo', 'sampled') for x in (e.get('facade') or {}).get(k, [])]}; un = [k for k in D if k not in known]; out = {}
fake = {'kind': 'tile', 'slug': 'x', 'facade': {'photo': [], 'sampled': ['X'+k+'000A0' for k in un]}}
def load(f): r = js.load(f); return r+[fake] if isinstance(r, list) and r and 'slug' in r[0] else r
V_.json = types.SimpleNamespace(load=load, dump=lambda o, f: (out.update(o), f.write(js.dumps({i: v for i, v in o.items() if i[0] != 'X'}))), loads=js.loads, dumps=js.dumps); sys.argv = ['x']; V_.main()
TR = Transformer.from_crs(2326, PRDTM, always_xy=True); c = [(i, k, e['slug'][8:]) for e in J if e.get('kind') == 'tile' for k in ('photo', 'sampled') for i in e['facade'][k] if not any(x[7] is not None and x[4] is not None and x[5] is not None for x in D.get(i[1:11], []))]
pt = [shapely.Point(TR.transform(800000+float(i[1:6]), 800000+float(i[6:11]))) for i, _, _ in c]; P = js.load(open(F.R+'prio.json')); A = {}
for x, v in sorted(((i, v) for i, v in out.items() if i[0] == 'X'), key=lambda t: -sum(t[1].values()))[:150]:
    g = shapely.union_all([r[7] for r in D[x[1:11]] if r[7] is not None]); d = [g.distance(p) for p in pt]; n = int(np.argmin(d)); r = D[x[1:11]][0]
    print(x[1:11], r[2], 'top', r[5], v, '->', c[n] if d[n] < 120 else None, round(d[n]))
    if d[n] < 120: A.setdefault(c[n][0], [0, c[n][1], c[n][2], []]); A[c[n][0]][0] += sum(v.values()); A[c[n][0]][3].append(r[2])
print('BY MODEL')
for i, a in sorted(A.items(), key=lambda t: -t[1][0]): print(i, a, round(P.get(a[2].upper().replace('_', '-'), {}).get(i, [0, 0, 0])[2]/1e6, 1), 'MB')
