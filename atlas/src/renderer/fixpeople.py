"""Figures of the opened stations that stand beside their floor.
python3 fixpeople.py --find LOG[,LOG...]   reads the support check (lines `SUP person`, src/renderer/src/support.rs), tests every place
    against the triangles of the station and adds those with no drawn floor (not the closed passages, part 13) within 5 cm of the centre to figures.json (station, x, y, z)
python3 fixpeople.py --apply MESH_DIR      takes the figures of figures.json out of the copies there; runs at the end of snapshot.py
data/stations stays as it is."""
import sys, json, glob, os, numpy as np, shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
A = '/home/user/prd-atlas/'; LIST = A+'src/renderer/figures.json'; FIG = json.load(open(LIST)) if os.path.exists(LIST) else {}
def bodies(d):
    """closed parts of the figures (faces that share a point): faces, part of each, centre, lowest height"""
    v, F = d['v'], d['f']; man = np.flatnonzero(d['part'] == 7); t = v[F[man]].astype(float); u, q = np.unique(np.round(v[F[man]].reshape(-1, 3), 3), axis=0, return_inverse=True); q = q.reshape(-1, 3)
    g = coo_matrix((np.ones(len(q)*2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), shape=(len(u),)*2); lab = connected_components(g, directed=False)[1][q[:, 0]]; m = np.bincount(lab).astype(float); m[m == 0] = 1
    cx, cy = (np.bincount(lab, t.mean(1)[:, k])/m for k in (0, 1)); lo = np.full(len(m), 1e9); np.minimum.at(lo, lab, t[:, :, 2].min(1)); return man, lab, cx, cy, lo
def at(b, x, y, z): return (np.hypot(b[2]-x, b[3]-y) < .45) & (b[4] > z-.3) & (b[4] < z+2.0)
if sys.argv[1] == '--find':
    L = {tuple(map(float, l.split()[3:6])) for f in sys.argv[2].split(',') for l in open(f) if l.startswith('SUP person')}; M = A+'data/stations/mesh/'; n = 0
    for f in sorted(glob.glob(M+'*_cut.json')):
        o = np.array(json.load(open(f))['o']); P = [(x-o[0], y-o[1], z) for x, y, z in L if np.hypot(*(o-[x, y])) < 900]; k = os.path.basename(f)[:-9]
        if not P: continue
        d = np.load(f[:-9]+'.npz')
        if not (d['part'] == 7).any(): continue
        b = bodies(d); t = d['v'][d['f']].astype(float); c = t.mean(1); m = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); flat = (d['part'] != 7) & (d['part'] != 13) & (abs(m[:, 2]) > .7*np.linalg.norm(m, axis=1)+1e-9)
        for x, y, z in sorted(P):
            if not at(b, x, y, z).any(): continue
            w = flat & (abs(t[:, :, 2].mean(1)-z) < .45) & (np.hypot(c[:, 0]-x, c[:, 1]-y) < 80); e = shapely.distance(shapely.polygons(t[w][:, :, :2]), shapely.Point(x, y)).min() if w.any() else 99.
            q = [round(x, 2), round(y, 2), round(z, 2)]
            if e > .05 and not any(np.hypot(q[0]-a[0], q[1]-a[1]) < .2 and abs(q[2]-a[2]) < .3 for a in FIG.get(k, [])): FIG.setdefault(k, []).append(q); n += 1
    json.dump(dict(sorted(FIG.items())), open(LIST, 'w'), separators=(',', ':')); print('places found', len(L), 'new on the list', n, 'on the list', sum(map(len, FIG.values())), 'in', len(FIG), 'stations')
else:
    n = 0; D = sys.argv[2].rstrip('/')+'/'
    for k, P in FIG.items():
        f = D+k+'.npz'; d = dict(np.load(f)); nf = len(d['f']); b = bodies(d); w = np.zeros(len(b[2]), bool)
        for q in P: w |= at(b, *q)
        drop = np.zeros(nf, bool); drop[b[0][w[b[1]]]] = True
        if not drop.any(): continue
        for a in d:
            if a != 'v' and d[a].ndim and len(d[a]) == nf: d[a] = d[a][~drop]
        np.savez_compressed(f+'.new.npz', **d); os.replace(f+'.new.npz', f); n += 1; print(k, int(drop.sum()), 'faces')
    print('stations changed', n)
