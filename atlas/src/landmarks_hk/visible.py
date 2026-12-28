"""visible.py [cam ...]: picture area of every city-tile building in the skyline cameras (src/views/cams), hidden by all other buildings and the terrain.
Writes visible.json {id: {cam: pixels at 8K}} into the raw folder; photofetch order for the last photo round."""
import os, json, sys, math, numpy as np, numba as nb, rasterio
from kit import *
import lsd_build as l, fetch3d as F
V_ = '/home/user/prd-atlas/src/views/'; CAMS = ['hk_tst_promenade', 'hk_peak', 'hk_west_kowloon']; W = 3840
@nb.njit(cache=True)
def ras(P, I, H, W, zb, ib):
    for t in range(len(P)):
        a, b, c = P[t, 0], P[t, 1], P[t, 2]
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(W-1, int(max(a[0], b[0], c[0]))+1); y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H-1, int(max(a[1], b[1], c[1]))+1)
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-9: continue
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                px, py = x+.5, y+.5; u = ((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/d; v = ((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/d; w = 1-u-v
                if u >= 0 and v >= 0 and w >= 0:
                    z = u*a[2]+v*b[2]+w*c[2]                     # 1/distance is linear in the picture
                    if z > zb[y, x]: zb[y, x] = z; ib[y, x] = I[t]
def boxes(D, C, R):
    T = []; I = []; ids = []
    for k, rs in D.items():
        for r in rs:
            if r[4] is None or r[5] is None or r[7] is None: continue
            x, y = r[7].bounds[:2]
            if math.hypot(x-C[0], y-C[1]) > R: continue
            for p in polys(shapely.make_valid(r[7])):
                q = np.array(p.exterior.coords)[:, :2]-C; a, b = q[:-1], q[1:]; n = len(a); z0, z1 = np.full(n, r[4]-1.23), np.full(n, r[5]-1.23); A0, B0, A1, B1 = np.c_[a, z0], np.c_[b, z0], np.c_[a, z1], np.c_[b, z1]
                t = [np.stack([A0, B0, B1], 1), np.stack([A0, B1, A1], 1)]; g = [w for w in shapely.get_parts(shapely.constrained_delaunay_triangles(p))]
                if g: t.append(np.array([np.c_[np.array(w.exterior.coords)[:3, :2]-C, [r[5]-1.23]*3] for w in g]))
                t = np.concatenate(t); T.append(t); I.append(np.full(len(t), len(ids)))
            ids.append(k)
    return np.concatenate(T), np.concatenate(I), ids
def ground(C, R, s=15):
    p = '/home/user/prd-atlas/data/raw/terrain/hk5_land.tif'
    with rasterio.open(p if os.path.exists(p) else '/home/user/prd-atlas/data/derived/dem_hk5.tif') as d: w = d.window(C[0]-R, C[1]-R, C[0]+R, C[1]+R); n = int(2*R/s); z = d.read(1, window=w, out_shape=(n, n), boundless=True, fill_value=np.nan)
    z = np.where(np.isfinite(z) & (z > -50), z, 0.)-1.5; x = -R+(np.arange(n)+.5)*2*R/n; X, Y = np.meshgrid(x, -x); G = np.stack([X, Y, z], -1); a, b, c, d = G[:-1, :-1], G[:-1, 1:], G[1:, 1:], G[1:, :-1]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
def main():
    D = l.ld(); J = json.load(open(l.IDX)); st = {}; out = {}
    for e in J:
        if e.get('kind') == 'tile':
            for k in ('photo', 'sampled'):
                for i in e['facade'][k]: st.setdefault(i[1:11], []).append((i, k))
    for n in sys.argv[1:] or CAMS:
        V = dict(json.load(open(V_+'default.json')), **json.load(open(f'{V_}cams/{n}.json'))); C = np.array(ll2xy(V['lon'], V['lat']), float); lk = np.array(ll2xy(*V['look'][:2]), float)-C; R = min(V['range'], 9000)
        hd = math.atan2(*lk); el = 0. if V.get('level') else math.atan2(V['look'][2]-V['z'], np.hypot(*lk)); f = np.array([math.sin(hd)*math.cos(el), math.cos(hd)*math.cos(el), math.sin(el)]); r = np.array([math.cos(hd), -math.sin(hd), 0.]); u = np.cross(r, f); s = W/2/math.tan(math.radians(V['hfov'])/2); H = int(W/V['aspect'])
        T, I, ids = boxes(D, C, R); G = ground(C, R); T = np.concatenate([T, G])-[0, 0, V['z']]; I = np.r_[I, np.full(len(G), -1)]; z = T@f; k = (z > 8).all(1); T, I, z = T[k], I[k], z[k]
        P = np.stack([W/2+s*(T@r)/z, V['cy']*H-s*(T@u)/z, 1/z], -1); zb = np.zeros((H, W)); ib = np.full((H, W), -2, np.int64); ras(P, I, H, W, zb, ib); q, a = np.unique(ib[ib >= 0], return_counts=True); tot = {}
        for j, x in zip(q, a): tot[ids[j]] = tot.get(ids[j], 0)+int(x)*4
        ph = sm = la = 0
        for k_, x in tot.items():
            for i, kind in st.get(k_, []): out.setdefault(i, {})[n] = x
            t = {b for _, b in st.get(k_, [])}; ph += x*('photo' in t); sm += x*(t == {'sampled'}); la += x*(not t)
        S = ph+sm+la; print(f'{n}: {len(tot)} buildings visible, {S/1e6:.1f} Mpx at 8K; tile photo {ph/S:.0%}, tile sampled {sm/S:.0%}, landmarks and outside the tiles {la/S:.0%}', flush=True)
        c = np.where(ib < 0, 0, (ib*7919) % 200+55).astype('u1')
        from PIL import Image; Image.fromarray(c[::3, ::3]).save(f'/tmp/prd/lhk/vis_{n}.png')
    json.dump(out, open(F.R+'visible.json', 'w'))
    PR = json.load(open(F.R+'prio.json')); by = {i: (sh, v[2], v[1]) for sh, d in PR.items() for i, v in d.items()}; sam = {i for L in st.values() for i, k in L if k == 'sampled'}
    Q = sorted(((sum(v.values()), i) for i, v in out.items() if i in sam and i in by), reverse=True); tot = Q and sum(q[0] for q in Q); c = b = 0; mk = [5, 20, 50, 100, 200, 400, 800]
    for n, (a, i) in enumerate(Q, 1):
        c += a; b += by[i][1]
        if n in mk or n == len(Q): print(n, 'buildings', f'{c/tot:.0%} of the sampled area', f'{b/1e9:.2f} GB', 'last', a, 'px', by[i])
if __name__ == '__main__': main()
