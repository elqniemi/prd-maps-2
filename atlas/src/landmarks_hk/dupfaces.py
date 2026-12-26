"""dupfaces.py [--dry]: removes exact duplicate faces (same place, area and orientation) inside a model and between models; the copy with photograph stays; the landmark wins over the tile, the photographed tile over the other"""
import json, sys
from kit import *
import lsd_build as l
from scipy.spatial import cKDTree
O = l.OUT; DRY = '--dry' in sys.argv
def geo(e):
    z = np.load(O+e['slug']+'.npz'); o = np.array(ll2xy(e['lon'], e['lat'])); o = np.round(o, 1) if e.get('kind') == 'tile' else o
    T = z['v'][z['f']].astype(float); T[..., :2] += o; T[..., 2] += e.get('z0') or 0; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); a = np.linalg.norm(n, axis=1)/2
    return T.mean(1), a, n/np.maximum(2*a[:, None], 1e-9), (z['ti'] >= 0) if 'ti' in z.files else np.zeros(len(a), bool)
def same(A, B, r=.06):
    """for every face of A: index of an equal face of B or -1"""
    if not len(A[0]) or not len(B[0]): return np.full(len(A[0]), -1)
    d, j = cKDTree(B[0]).query(A[0], distance_upper_bound=r); h = np.isfinite(d); k = np.where(h, j, 0); ok = h & (abs(A[1]-B[1][k]) < .03*A[1]+.02) & ((A[2]*B[2][k]).sum(1) > .95) & (A[1] > .005); return np.where(ok, j, -1)
def drop(e, rm):
    z = np.load(O+e['slug']+'.npz'); d = {k: z[k] for k in z.files}; M = len(d['f']); k = ~rm; d.update({q: a[k] for q, a in d.items() if np.ndim(a) and len(a) == M and q != 'v'}); u, i = np.unique(d['f'], return_inverse=True); f0 = d['f'].dtype
    for q, a in list(d.items()):
        if q not in ('v', 'f') and np.ndim(a) and len(a) == len(z['v']) != M: d[q] = a[u]
    d['v'] = d['v'][u]; d['f'] = i.reshape(-1, 3).astype(f0)
    if 'nx' in d and np.ndim(d['nx']) == 0: d['nx'] = np.array(int(z['nx'])-int(rm[-int(z['nx']):].sum()) if int(z['nx']) else 0)
    savez(O+e['slug']+'.npz', **d); return len(d['f'])
def main():
    J = [e for e in json.load(open(l.IDX)) if e['slug'][:3] == 'hk_']; J.sort(key=lambda e: (e.get('kind') == 'tile', -(len(e['facade']['photo']) if e.get('facade') else 0))); G = {}; ch = []; tot = [0, 0.]
    for e in J:
        g = geo(e); n = len(g[0]); rm = np.zeros(n, bool); q = np.round(np.c_[g[0]*20, g[2]*4]).astype(np.int64); po = np.argsort(~g[3], kind='stable'); _, first = np.unique(q[po], axis=0, return_index=True); first = po[first]; k = np.ones(n, bool); k[first] = False; big = np.nonzero(k & (g[1] > .005))[0]
        if len(big):                                             # equal centre and direction: same area too?
            _, inv = np.unique(q, axis=0, return_inverse=True); f1 = first[inv.ravel()[big]]; rm[big] = abs(g[1][big]-g[1][f1]) < .03*g[1][big]+.02
        ins = float(g[1][rm].sum()); lo, hi = g[0].min(0)-.1, g[0].max(0)+.1; cro = 0.
        for s, h in G.items():
            a = np.maximum(lo, h[4]); b = np.minimum(hi, h[5])
            if (a >= b).any(): continue
            i = np.nonzero(((g[0] >= a) & (g[0] <= b)).all(1) & ~rm)[0]; j = ((h[0] >= a) & (h[0] <= b)).all(1)
            if not len(i) or not j.any(): continue
            w = same([x[i] for x in g[:3]], [x[j] for x in h[:3]]); m = i[w >= 0]; rm[m] = True; ar = float(g[1][m].sum()); cro += ar
            if ar > 20: print('  ', e['slug'], 'faces of', s, len(m), round(ar), 'm2')
        if rm.any():
            tot[0] += int(rm.sum()); tot[1] += float(g[1][rm].sum())
            if ins > 50: print(e['slug'], 'inside itself', round(ins), 'm2')
            if not DRY: ch.append(dict(e, tris=drop(e, rm)))
        k = ~rm; G[e['slug']] = tuple(x[k].astype('f4') if x.dtype != bool and x is not g[0] else x[k] for x in g)+(lo, hi)
    if ch: l.index_update(ch)
    print('duplicate faces', tot[0], round(tot[1]), 'm2; changed models', len(ch), flush=True)
if __name__ == '__main__': main()
