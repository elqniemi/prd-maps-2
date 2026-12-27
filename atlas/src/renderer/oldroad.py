"""Remains of the old patrol road along the border river.
python3 oldroad.py DERIVED_DIR [--go]
The Hong Kong street polygons (hks_ar) still hold the road on the bank of the Shenzhen River between Lo Wu and Liantang as it was
before the river was widened. Where such a piece (carriageway, on the ground) lies in the river area of the ground table and no road
of the line table passes within 10 m, the wet part is cut away; parts on land stay. Only inside BOX: elsewhere in Hong Kong the same
test finds dams, culverts and car parks, which are right. Writes hks_ar_{rings,verts,seam,items}.npy new; numbers of items stay.
Prints the tiles (column, row) that change."""
import sys, os, math, json, numpy as np, shapely
D = sys.argv[1].rstrip('/')+'/'; go = '--go' in sys.argv; BOX = (43700., -40000., 46500., -38550.)
def tab(t): return [np.load(D+t+s) for s in ('_items.npy', '_rings.npy', '_verts.npy')]
I, R, V = tab('ar'); J, S, W = tab('hks_ar'); M = np.load(D+'hks_ar_seam.npy'); Li, Lv = np.load(D+'ln_items.npy'), np.load(D+'ln_verts.npy', mmap_mode='r')
def rings(I, R, V, i): return [np.asarray(V[a:a+n], float) for a, n in R[I['ring0'][i]:int(I['ring0'][i])+int(I['nring'][i])]]
def poly(*a): q = rings(*a); return shapely.Polygon(q[0], q[1:]).buffer(0)
def box(I): return (I['x1'] > BOX[0]) & (I['x0'] < BOX[2]) & (I['y1'] > BOX[1]) & (I['y0'] < BOX[3])
river = shapely.union_all([poly(I, R, V, i) for i in np.flatnonzero((I['cls'] == 30) & box(I))])
road = shapely.union_all([shapely.LineString(np.asarray(Lv[a:a+n, :2], float)).buffer(10) for a, n in ((int(Li['v0'][i]), int(Li['nv'][i])) for i in np.flatnonzero((Li['cls'] <= 11) & (Li['nv'] > 1) & box(Li)))])
wet = river.difference(road); newr, newv, newm = [], [], []; nr, nv = len(S), len(W); hit = []; J = J.copy()
for i in np.flatnonzero((J['cls'] == 101) & (J['layer'] == 0) & box(J)):
    p = poly(J, S, W, i); c = p.intersection(wet)
    if c.area < 1: continue
    k = p.difference(wet); q = [g for g in getattr(k, 'geoms', [k]) if g.geom_type == 'Polygon' and g.area > 2]; hit.append((c.bounds, c.area))
    if not q: v = np.repeat(np.asarray(W[S[J['ring0'][i]][0]][None]), 3, 0)   # nothing left: a ring without area
    else:   # several parts become one ring, joined by an edge out and back
        v = np.asarray(q[0].exterior.coords)[:-1]
        for g in q[1:]: e = np.asarray(g.exterior.coords); v = np.r_[v, v[:1], e, v[:1]]
    newr.append((nv, len(v))); newv.append(v); newm.append(np.ones(len(v), M.dtype)); J['ring0'][i] = nr; J['nring'][i] = 1; nr += 1; nv += len(v)
print('pieces', len(hit), 'square metres', round(sum(a for _, a in hit))); T = {}
h, f = math.radians(12), math.radians(55)
for n, s in (('wall', 3276.8), ('overview', 13107.2)):
    t = set()
    for b, _ in hit:
        for x in (b[0], b[2]):
            for y in (b[1], b[3]): u, w = x*math.cos(h)-y*math.sin(h), (x*math.sin(h)+y*math.cos(h))*math.sin(f); t.add((int((u+157286.4)/s), int((104857.6-w)/s)))
    T[n] = sorted(t)
print(json.dumps(T))
if go and hit:
    for n, a in (('items', J), ('rings', np.r_[S, np.array(newr, S.dtype)]), ('verts', np.r_[W, np.concatenate(newv).astype(W.dtype)]), ('seam', np.r_[M, np.concatenate(newm)])):
        t = f'{D}hks_ar_{n}.npy'; np.save(t+'.new.npy', a); os.replace(t+'.new.npy', t)
    print('written')
