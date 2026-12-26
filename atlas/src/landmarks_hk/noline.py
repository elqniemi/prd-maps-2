"""noline.py: buildings whose id is missing in the outline layer. Their faces are taken from the tile meshes (component nearest to the point coded in the id), height listed, and they take part in visible.py -> noline.json"""
import json, sys
from kit import *
import lsd_build as l, fetch3d as F, visible as V_
from pyproj import Transformer
from common.proj import PRDTM
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
def find():
    TR = Transformer.from_crs(2326, PRDTM, always_xy=True); D = l.ld(); INF = np.array([176*65536+178*256+174, 128*65536+129*256+129, 186*65536+188*256+184]); O = {}
    g = [r[7] for rs in D.values() for r in rs if r[4] is not None and r[5] is not None and r[7] is not None]; tr = shapely.STRtree(g)
    for e in json.load(open(l.IDX)):
        if e.get('kind') != 'tile': continue
        ids = [(i, k) for k in ('photo', 'sampled') for i in e['facade'][k] if not any(x[4] is not None and x[5] is not None and x[7] is not None for x in D.get(i[1:11], []))]
        if not ids: continue
        z = np.load(l.OUT+e['slug']+'.npz'); T = z['v'][z['f']].astype(float); T[..., :2] += np.round(ll2xy(e['lon'], e['lat']), 1); T[..., 2] += e.get('z0') or 0; k = (z['ti'] >= 0) | ~np.isin(z['c'].astype(int)@[65536, 256, 1], INF); T = T[k]
        _, u = np.unique(np.round(T.reshape(-1, 3)*20).astype(np.int64), axis=0, return_inverse=True); u = u.reshape(-1, 3); n = u.max()+1; _, lab = connected_components(coo_matrix((np.ones(2*len(u)), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 2]])), (n, n)), directed=False); lab = lab[u[:, 0]]
        m = T.mean(1)[:, :2]; q = tr.query(shapely.points(m), predicate='intersects'); inn = np.zeros(len(m), bool); inn[q[0]] = True; w = np.bincount(lab, inn)/np.maximum(np.bincount(lab), 1); free = w[lab] < .5; T, m = T[free], m[free]; lab = lab[free]
        if not len(T): continue
        p = np.array([TR.transform(800000+int(i[1:6])*1., 800000+int(i[6:11])*1.) if 0 else TR.transform(800000+int(i[1:6])/1., 800000+int(i[6:11])/1.) for i, _ in ids]); d, j = cKDTree(p).query(m); o = np.argsort(d); best = {}
        for a in o: best.setdefault(lab[a], j[a]) if d[a] < 80 else None        # whole component to the id nearest to any of its faces
        a = np.array([best.get(x, -1) for x in lab])
        for n_, (i, k_) in enumerate(ids):
            t = T[a == n_]
            if len(t): O[i] = (e['slug'], k_, t)
            else: print('no free faces', e['slug'], i)
    return O
if __name__ == '__main__':
    O = find(); H = {i: (float(t[..., 2].max()), float(np.ptp(t[..., 0])), float(np.ptp(t[..., 1]))) for i, (s, k, t) in O.items()}; b0 = V_.boxes
    def boxes(D, C, R):
        T, I, ids = b0(D, C, R); ids = list(ids); A = [T]; B = [I]
        for i, (s, k, t) in O.items():
            q = t-np.r_[C[:2], 0.]
            if np.hypot(*q[..., :2].mean((0, 1))) > R: continue
            A.append(q); B.append(np.full(len(q), len(ids))); ids.append(i[1:11])
        return np.concatenate(A), np.concatenate(B), ids
    V_.boxes = boxes; sys.argv = ['x']; V_.main(); V = json.load(open(F.R+'visible.json')); P = json.load(open(F.R+'prio.json')); R = sorted(((sum(V.get(i, {}).values()), i) for i in O), reverse=True)
    json.dump({i: [O[i][0], O[i][1], H[i], V.get(i, {})] for i in O}, open(F.R+'noline.json', 'w')); sh = lambda s: s[8:].upper().replace('_', '-'); print('over 40 m:')
    for a, i in R:
        if H[i][0] > 40 or a > 5000: print(i, sh(O[i][0]), O[i][1], 'top', round(H[i][0]), 'extent', round(H[i][1]), round(H[i][2]), 'px', a, {c[3:]: x for c, x in V.get(i, {}).items()}, round(P.get(sh(O[i][0]), {}).get(i, [0, 0, 0])[2]/1e6, 1), 'MB')
