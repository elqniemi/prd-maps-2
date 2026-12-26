"""openwalls.py test [SLUG...]     Share of the station that the earth walls of its own opening hide, in the view of the map. Without names: every station; list T/openwalls.json, worst first.
openwalls.py trim MESHDIR [SLUG...]   Lowers earth walls that stand between the camera and a storey behind them.
An opening is swept from every storey towards the camera, so the ground between two arms of a station is opened too; the far wall of the nearer arm must then end where the sight line
to the lowest visible floor behind it passes: top = min over storeys of (floor + distance along the view / cot). Works on `part` 8 of the meshes of src/stations with `floors` of <slug>_cut.json."""
import glob, json, math, os, sys
import numpy as np, shapely
from numba import njit
A = '/home/user/prd-atlas/'; T = A+'data/tmp_renderer/'; H, P = math.radians(12), math.radians(55); VF = np.array([math.sin(H), math.cos(H)]); COT = 1/math.tan(P)   # horizontal metres per metre of height along the view; VF points away from the camera
WALLS = (8, 10)
def load(d, s): return np.load(f'{d}/{s}.npz'), json.load(open(f'{d}/{s}_cut.json'))
def polys(j): return [(f['z'], shapely.union_all([shapely.Polygon(p[0], p[1:]).buffer(0) for p in f['poly']])) for f in j['floors']]
@njit(cache=True)
def raster(U, V, D, k, n, m, zb, ib):
    """nearest face per pixel; D grows towards the camera"""
    for t in range(len(U)):
        x0, x1, x2 = U[t]; y0, y1, y2 = V[t]; d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d) < 1e-9: continue
        for i in range(max(0, int(np.ceil(min(x0, x1, x2)-.5))), min(n, int(np.floor(max(x0, x1, x2)-.5))+1)):
            for j in range(max(0, int(np.ceil(min(y0, y1, y2)-.5))), min(m, int(np.floor(max(y0, y1, y2)-.5))+1)):
                a = ((x1-x0)*(j+.5-y0)-(y1-y0)*(i+.5-x0))/d; b = ((i+.5-x0)*(y2-y0)-(j+.5-y0)*(x2-x0))/d
                if a < 0 or b < 0 or a+b > 1: continue
                z = D[t, 0]*(1-a-b)+D[t, 1]*b+D[t, 2]*a
                if z > zb[i, j]: zb[i, j] = z; ib[i, j] = k[t]
def hidden(z, px=.5):
    """(station pixels without walls, share hidden by walls)"""
    v = z['v'][z['f']].astype(np.float64); p = z['part']; g = v[:, :, 0]*VF[0]+v[:, :, 1]*VF[1]; U = (v[:, :, 0]*VF[1]-v[:, :, 1]*VF[0])/px; V = (g*math.sin(P)+v[:, :, 2]*math.cos(P))/px; D = v[:, :, 2]*math.sin(P)-g*math.cos(P)
    U -= U.min(); V -= V.min(); n, m = int(U.max())+2, int(V.max())+2; q = ~np.isin(p, (*WALLS, 9, 13)); w = np.isin(p, WALLS); flo = p == 9; o = []
    for wall in (0, 1):
        zb = np.full((n, m), -1e9); ib = np.zeros((n, m), np.uint8); k = np.where(q, 1, np.where(w, 2, 3)).astype(np.uint8); s = np.ones(len(p), bool) if wall else ~w; raster(U[s], V[s], D[s], k[s], n, m, zb, ib); o.append(ib)
    a = o[0] == 1; h = a & (o[1] == 2); return int(a.sum()), float(h.sum()/max(1, a.sum()))
def limit(q, fl, far=400.):
    """greatest height at points q (just behind a wall) that leaves the storeys behind in view"""
    top = np.full(len(q), 1e9)
    for f, g in fl:
        if g.is_empty: continue
        R = shapely.linestrings(np.stack([q, q+VF*far], 1)); X = shapely.intersection(R, g); k = ~shapely.is_empty(X); d = np.full(len(q), 1e9); d[k] = shapely.distance(shapely.points(q[k]), X[k]); top = np.minimum(top, f+.0+d/COT)
    return top
def trim(z, j):
    """new arrays of a mesh, or None if nothing changes"""
    a = {k: z[k] for k in z.files}; m = np.flatnonzero(z['part'] == 8)
    if not len(m): return None
    o = z['o']; fv = z['v'][z['f'][m]].astype(np.float64); xy = fv[:, :, :2]+o; q = xy.reshape(-1, 2)+VF*.6; u, inv = np.unique(np.round(q, 2), axis=0, return_inverse=True); lim = limit(u, polys(j))[inv.ravel()].reshape(-1, 3); new = np.minimum(fv[:, :, 2], lim); ch = (fv[:, :, 2]-new).max(1) > .05
    if not ch.any(): return None
    flat = ch & (np.ptp(new, 1) < .02); fc = m[ch & ~flat]; nv = fv[ch & ~flat].copy(); nv[:, :, 2] = new[ch & ~flat]; n0 = len(a['v']); f = a['f'].copy(); f[fc] = (n0+np.arange(3*len(fc))).reshape(-1, 3); a['v'] = np.concatenate([a['v'], nv.reshape(-1, 3).astype(a['v'].dtype)])
    keep = np.ones(len(f), bool); keep[m[flat]] = False; a['f'] = f
    for k in list(a):
        if k not in ('o', 'v') and len(a[k]) == len(keep): a[k] = a[k][keep]
    return a
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        d = os.environ.get('MESH', T+'snap/mesh'); S = sys.argv[2:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(d+'/*_cut.json')); R = []
        for s in S:
            z, j = load(d, s); n, h = hidden(z); R.append([round(h, 4), n, s])
        R.sort(reverse=True); json.dump(R, open(T+'openwalls.json', 'w')); print(len(R), 'stations, above 2 %:', sum(r[0] > .02 for r in R)); [print(*r) for r in R if r[0] > .02 or len(S) < 9]
    else:
        d = sys.argv[2]; S = sys.argv[3:] or sorted(os.path.basename(f)[:-9] for f in glob.glob(d+'/*_cut.json')); n = []
        for s in S:
            z, j = load(d, s); a = trim(z, j)
            if a is not None: t = f'{d}/{s}.tmp.npz'; np.savez_compressed(t, **a); os.replace(t, f'{d}/{s}.npz'); n.append(s)
        print(len(n), 'meshes changed:', *n)
