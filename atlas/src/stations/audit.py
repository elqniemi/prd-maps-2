"""checks of a finished plate scene that need the geometry, independent of the code that built it.
hidden(): share of every surveyed platform and hall floor seen by the plate camera, with and without walls, earth faces and city. walls(): how much of the wall area of the official building models on the block is really drawn.
usage: audit.py [slug,slug]   without a list all Hong Kong stations; results in data/stations/audit.json"""
import sys, os, json, time, numpy as np, shapely
A = '/home/user/prd-atlas/'; sys.path[:0] = [__file__.rsplit('/', 1)[0], A+'src/common']
from mesh import *; import ground as Gr
from scipy.spatial import cKDTree
LOSS, WALL, SAME = .30, .70, .90            # largest loss of a platform; least wall area of a house; least official wall area of a house drawn from its model
def covered(P, D, uv, dp, eps=.35):
    """is a point (page position P, depth D) behind one of the triangles"""
    if not len(uv) or not len(P): return np.zeros(len(P), bool)
    lo, hi = uv.min(1), uv.max(1); T = shapely.STRtree(shapely.box(lo[:, 0], lo[:, 1], hi[:, 0], hi[:, 1])); i, j = T.query(shapely.points(P)); a, e1, e2 = uv[j, 0], uv[j, 1]-uv[j, 0], uv[j, 2]-uv[j, 0]; q = P[i]-a; d = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]; ok = np.abs(d) > 1e-9; d = np.where(ok, d, 1)
    s, t = (q[:, 0]*e2[:, 1]-q[:, 1]*e2[:, 0])/d, (e1[:, 0]*q[:, 1]-e1[:, 1]*q[:, 0])/d; z = dp[j, 0]+s*(dp[j, 1]-dp[j, 0])+t*(dp[j, 2]-dp[j, 0]); out = np.zeros(len(P), bool); out[i[ok & (s >= 0) & (t >= 0) & (s+t <= 1) & (z < D[i]-eps)]] = True; return out
def grid(g, n=500):
    st = max(1., np.sqrt(g.area/n)); x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.arange(x0+st/2, x1, st), np.arange(y0+st/2, y1, st)); P = np.c_[X.ravel(), Y.ravel()]; return P[shapely.contains_xy(g, P[:, 0], P[:, 1])]
def hidden(S, d, V):
    w = V.world(d['v']); f, pt = d['f'], d['pt']; ok = ((d['fl'] & 1) == 0) & (d['a'][f[:, 0]] > .9); uv, dp = V.uv(w)[f], (w@V.f)[f]; R = []; free, earth, city = ok & np.isin(pt, (0, 12)), ok & np.isin(pt, (1, 8, 9, 10)), ok & (pt == 13)
    for l in S['levels']:
        pf = unary_union([u['g'] for u in l['units'] if u['k'] == 'platform']+[Polygon()]) if l['edges'] else l['poly']; pf = l['poly'] if pf.is_empty else pf; hall = 'Concourse' in l['en']
        if not (l['edges'] or hall) or pf.area < 60: continue
        P = grid(pf.buffer(-.4)); 
        if len(P) < 8: continue
        q = V.world(np.c_[P, np.full(len(P), l['z']), np.full(len(P), .1)]); u, z = V.uv(q), q@V.f; a, b, c = [covered(u, z, uv[k], dp[k]) for k in (free, earth, city)]; n0 = (~a).mean(); n1 = (~(a | b)).mean(); n2 = (~(a | b | c)).mean()
        R.append(dict(level=l['en'], z=round(float(l['z']), 1), under=bool(l['under']), platform=bool(l['edges']), free=round(float(n0), 2), earth=round(float(n1), 2), all=round(float(n2), 2), lost=round(float(1-n2/n0), 2) if n0 > .02 else 0.))
    return R
def spots(t, dens=.35, seed=1):
    """points spread evenly over triangles"""
    r = np.random.default_rng(seed); ar = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2; n = np.floor(ar*dens+r.random(len(t))).astype(int); k = np.repeat(np.arange(len(t)), n); a, b = r.random((2, len(k))); w = a+b > 1; a[w], b[w] = 1-a[w], 1-b[w]; return t[k, 0]+a[:, None]*(t[k, 1]-t[k, 0])+b[:, None]*(t[k, 2]-t[k, 0]), k
def upright(t): n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); L = np.linalg.norm(n, axis=1)+1e-9; return np.abs(n[:, 2]) < .3*L, n/L[:, None]
def walls(S, d, V, I, near=3.5):
    """per house on the block: share of the official wall area that has a drawn wall within `near` metres (drawn), the same for walls turned to the camera (front), and share where the drawn wall is the official one itself, within 1 m (same; it counts for houses drawn from their model, a prism only follows the footprint)"""
    import proj; lm = Gr.landmarks(); H, G = S['H'], I['ground']; B = Gr.buildings(S, I['block'].buffer(12)); shown = {q[0]: q for q in I['bld']}; f = d['f'][(d['pt'] == 13) & ((d['fl'] & 1) == 0)]; v = np.c_[d['v'][:, :2], d['v'][:, 2]+d['v'][:, 3]]; t = v[f]; t = t[upright(t)[0]]
    if not B or not shown: return []
    D = spots(t, 1.5)[0]; T = cKDTree(D) if len(D) else None; tr = shapely.STRtree([b[1] for b in B]); top = np.array([float(H(np.array(b[1].centroid.coords))[0])+float(b[2]['h']) for b in B]); foot = unary_union([G]+[q[1].buffer(1.5) for q in shown.values()]); shapely.prepare(foot); acc = {}
    for k in {int(b[2]['lm']) for b in B if b[0] in shown and int(b[2]['lm']) in lm}:
        m = lm[k]; p = A+f"data/models/{m['slug']}.npz"
        if not os.path.exists(p) or m.get('kind') == 'bridge': continue
        z = np.load(p); x, y = proj.ll2xy(m['lon'], m['lat']); x, y = float(x)-S['ox'], float(y)-S['oy']; r = np.radians(m.get('rot', 0) or 0); q = z['v'].astype(float); tile = m.get('kind') == 'tile'; q = np.c_[q[:, 0]*np.cos(r)+q[:, 1]*np.sin(r)+x, -q[:, 0]*np.sin(r)+q[:, 1]*np.cos(r)+y, q[:, 2]+(float(m.get('z0') or 0) if tile else 0. if m.get('zref') else float(H([[x, y]])[0]))]
        t = q[z['f'].astype(int)]; b = np.array(I['block'].bounds)+(-8, -8, 8, 8); t = t[(t[:, :, 0].max(1) > b[0]) & (t[:, :, 0].min(1) < b[2]) & (t[:, :, 1].max(1) > b[1]) & (t[:, :, 1].min(1) < b[3])]
        if not len(t): continue
        up, n = upright(t); t, n = t[up], n[up]; P, j = spots(t); ok = shapely.contains_xy(foot, P[:, 0], P[:, 1]); P, j = P[ok], j[ok]
        if not len(P): continue
        a, c = tr.query(shapely.points(P[:, :2]), predicate='dwithin', distance=7.); g = P[a, 2] < top[c]+5; a, c = a[g], c[g]
        if not len(a): continue
        dd = shapely.distance(shapely.points(P[a, :2]), tr.geometries[c]); o = np.lexsort((-top[c], np.round(dd, 1), a)); a, c = a[o], c[o]; _, u = np.unique(a, return_index=True); a, c = a[u], c[u]      # the nearest house that is tall enough
        dist = T.query(P[a], distance_upper_bound=near)[0] if T is not None else np.full(len(a), 9.); hit, own = dist < near, dist < 1.; cam = np.abs(n[j[a]]@V.fh) > .3
        for i in np.unique(c):
            b_ = B[i]
            if b_[0] not in shown or int(b_[2]['lm']) != k: continue
            s = shown[b_[0]]; e = (c == i) & (P[a, 2] < s[3]+min(float(s[5]), float(s[2]['h']))-1.) & (P[a, 2] > s[3]+.5)
            if s[5] < 4 or e.sum() < 40: continue
            acc[b_[0]] = dict(row=int(b_[0]), xy=[round(v) for v in b_[1].centroid.coords[0]], h=round(float(s[2]['h'])), model=m['slug'], m2=round(e.sum()/.35), drawn=round(float(hit[e].mean()), 2), front=round(float(hit[e & cam].mean()), 2) if (e & cam).sum() > 20 else 1., as_model=b_[0] in S.get('by_model', ()), same=round(float(own[e].mean()), 2))
    return list(acc.values())
def stumps(S, I):
    """houses on the block whose tower is left out of the picture: [row, place, share of the footprint on the block, height of the missing tower]"""
    B = Gr.buildings(S, I['block']); own = unary_union([l['poly'].buffer(0) for l in S['levels'] if not l['under']]+[Polygon()]); shown = {q[0]: q for q in I['bld']}; R = []
    for i, q in shown.items():
        h = float(q[2]['h']); m = [float(it['h']) for j, g, it in B if j not in shown and float(it['h']) > max(26., h+4) and float(it['h0']) > h-4 and g.intersection(q[7]).area > .3*g.area and g.area > .3*q[7].area and g.intersection(own).area < .3*g.area]
        if m: R.append([int(i), [round(v) for v in q[7].centroid.coords[0]], round(q[1].area/q[7].area, 2), round(max(m))])
    return R
def run(S, M, V, I):
    d = M.get(); return dict(floors=hidden(S, d, V), houses=walls(S, d, V, I), stumps=stumps(S, I))
def faults(a): return [[f['level'], f['lost']] for f in a['floors'] if f['platform'] and f['lost'] > LOSS], [[h['row'], h['xy'], h['m2'], h['drawn'], h['front'], h['same'], 'model' if h['as_model'] else 'prism'] for h in a['houses'] if min(h['drawn'], h['front']) < WALL or h['as_model'] and h['same'] < SAME]+[[*q[:2], 0, 0, 0, q[2], f'tower {q[3]} m left out'] for q in a['stumps'] if q[2] < .9]
if __name__ == '__main__':
    import hk_official as h, view as vw, scene; from make import VIEWS; sel = sys.argv[1].split(',') if len(sys.argv) > 1 else None; o = A+'data/stations/audit.json'; R = json.load(open(o)) if os.path.exists(o) else {}
    for v, f in h.venues().items():
        s = h.slug(f['properties']['venue_name_en'])
        if sel and s not in sel: continue
        t = time.time()
        try: S = h.build(v); hd, phi, E = vw.auto_view(S); hd, E = VIEWS.get(s, (hd, E)); M, V, I = scene.plate(S, hd, phi, E, A+'data/raw/stations/ctx_hk.pkl'); R[s] = run(S, M, V, I)
        except Exception as e: print(s, 'ERR', repr(e)[:150], flush=True); continue
        p, w = faults(R[s]); json.dump(R, open(o+'.tmp', 'w'), indent=0); os.replace(o+'.tmp', o); print(s, f'{time.time()-t:.0f}s', 'floors', [(x['level'][:28], x['free'], x['earth'], x['all']) for x in R[s]['floors'] if x['platform']], 'LOST' if p else '', p, len(R[s]['houses']), 'houses', 'WALLS' if w else '', w, flush=True)
