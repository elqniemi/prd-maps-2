"""Hong Kong bare earth at 5 m: official DTM (integer metres, still containing podiums, decks and flyovers) corrected with
197,000 official building base levels (LandsD Building Outline, BaseHeight, 0.1 m) -> data/raw/terrain/hk5_clean.tif.
BaseHeight equals the lowest CEDD 2020 LiDAR ground around the footprint within 0.1-0.3 m (docs/terrain.md)."""
import sys
from s8_dem import *
import shapely
from rasterio.features import rasterize
from rasterio.windows import Window
def controls():
    """Footprint polygons and ground level (m msl) of every permanent building."""
    import pyarrow.parquet as pq
    t = pq.read_table(A+"/data/raw/buildings/hk.parquet", columns=["ty", "gnd", "area", "geom"]); z = t["gnd"].to_numpy()-1.23; ty = np.array(t["ty"].to_pylist())
    ok = np.isfinite(z) & np.isin(ty, ("Podium", "Tower")) & (t["area"].to_numpy() > 20) & (z > .3); g = shapely.from_wkb(t["geom"].to_numpy(zero_copy_only=False)[ok]); z = z[ok].astype("f4")
    # a base much above most neighbours within 60 m stands on a deck or podium that is not in the outline data
    from scipy.spatial import cKDTree
    xy = shapely.get_coordinates(shapely.centroid(g)); d, i = cKDTree(xy).query(xy, k=9, distance_upper_bound=60); zz = np.append(z, np.nan)[i]; lo = np.nanpercentile(zz, 35, axis=1); n = np.isfinite(zz).sum(1); rg = np.nanpercentile(zz, 75, axis=1)-np.nanpercentile(zz, 10, axis=1)
    bad = (n >= 5) & (z > lo+5+1.2*rg); print("controls", len(z), "on decks", bad.sum(), flush=True); return g[~bad], z[~bad]
def cv(z, w, s):
    """Normalised convolution; wide kernels run on a reduced grid."""
    if s < 8: n, d = G(z*w, s), G(w, s); return n/np.maximum(d, 1e-9), d
    f = int(s//3); H_, W_ = z.shape; p, q = -H_ % f, -W_ % f; r = lambda a: np.pad(a, ((0, p), (0, q))).reshape((H_+p)//f, f, (W_+q)//f, f).mean((1, 3)); n, d = G(r(z*w), s/f), G(r(w), s/f)
    y, x = (np.arange(H_)+.5)/f-.5, (np.arange(W_)+.5)/f-.5; u = lambda a: nd.map_coordinates(a, np.meshgrid(y, x, indexing="ij"), order=1, mode="nearest").astype("f4"); return u(n/np.maximum(d, 1e-9)), u(d)
def fl(z, ok, scales, w=None):
    out = np.where(ok, z, 0).astype("f4"); need = ~ok; w = ok.astype("f4") if w is None else w; src = out.copy()
    for s in scales:
        if not need.any(): break
        m, d = cv(src, w, s); k = need & (d > (.06 if s != scales[-1] else 1e-6)); out[k] = m[k]; need &= ~k
    return out
def ringmin(x, usable, lab, n):
    """Position and value of the lowest terrain pixel in the 2-pixel ring around every footprint."""
    dist, (iy, ix) = nd.distance_transform_edt(lab == 0, return_indices=True); near = (dist <= 2.9) & usable; l = np.where(near, lab[iy, ix], 0); y, xx = np.nonzero(l); v = x[y, xx]; L_ = l[y, xx]; o = np.lexsort((v, L_)); f = np.r_[True, L_[o][1:] != L_[o][:-1]]; o = o[f]
    return L_[o]-1, y[o], xx[o], v[o]
def clean(x, m, lab, zc):
    v = np.isfinite(x); x0 = np.where(v, x, 0).astype("f4"); vf = v.astype("f4"); n = len(zc)
    if n == 0: return clean5(x, m)
    i, y, c, r = ringmin(x0, v, lab, n); low = zc[i]-r > 2.5; A1, A2 = np.zeros_like(x0), np.zeros_like(x0); A1[y, c] = low; A2[y, c] = 1; a1, a2 = cv(A1, vf, 12)[0], cv(A2, vf, 12)[0]
    hilly = cv((nd.maximum_filter(x0[::4, ::4], 11)-nd.minimum_filter(x0[::4, ::4], 11)), vf[::4, ::4], 4)[0][y//4, c//4] > 45; keep = ~(low & ~hilly & (a1[y, c] < .6*a2[y, c])); i, y, c = i[keep], y[keep], c[keep]; used = np.zeros(n, bool); used[i] = True      # a lone base above the (always too high) model is a deck level
    S = np.zeros_like(x0); K = np.zeros(x0.shape, bool); S[y, c] = zc[i]; K[y, c] = True
    sf = fl(S, K, (4, 8, 16, 32, 64)); den = cv(S, K.astype("f4"), 16)[1]*(2*np.pi*256)                                    # control surface; controls within ~80 m
    rng = lambda F, bad, a: F(np.where(v, a, bad), 41); rel = np.clip(rng(nd.maximum_filter, -999, sf)-rng(nd.minimum_filter, 9999, sf), 0, 300); rel = cv(rel, vf, 8)[0]
    trust = ss(den, .4, 1.6)*(1-ss(rel, 40, 90)); far = nd.distance_transform_edt(lab == 0)*5; tol = 1.8+.45*rel+.6*np.clip(far-8, 0, None); high = (x0-sf > tol) & (trust > .5)                    # decks, podium slabs, walls standing above every building base around
    deck = nd.binary_dilation(m == 2, iterations=2); cand = v & (m == 0) & ~deck & ~nd.binary_dilation(m == 1, iterations=1) & ~nd.binary_opening(high, iterations=1) & ~(high & nd.binary_dilation(m > 0, iterations=4))
    cur = np.where(cand, x0, np.minimum(np.where(v, x0, 9999), fl(x0, cand, (2, 5, 10, 20, 45)))); flat = rel < 14; near = nd.uniform_filter((m > 0).astype("f4"), 25) > .06; cur = np.where(v, cur, 9999)
    for k, dh in ((9, 1.5), (21, 2.2), (41, 3.)):
        op = nd.grey_opening(cur, size=(k, k)); hit = near & flat & (cur-op > dh+.2*rel*min(1, k/30)); cand &= ~hit; cur = np.where(hit, op, cur)
    data = np.where(cand, x0, 0); w = cand.astype("f4"); data[y, c] = zc[i]; w[y, c] = 3
    lv = (lab > 0) & np.append(used, False)[lab-1] & (rel < 10); data[lv] = zc[lab[lv]-1]; w[lv] = 1; have = w > 0; g = fl(data, have, (1.5, 3, 6, 12, 25, 45), w)
    g = np.where(cand, x0, cv(g, np.where(have, 1, .3).astype("f4"), 1.2)[0]); g = np.where(v, g, 0)
    U = np.zeros_like(x0); W1 = np.zeros_like(x0); U[y, c] = np.clip(zc[i]-r[keep], 0, 15); W1[y, c] = 1; cap = x0+.8+fl(U, W1 > 0, (4, 10, 25, 60))*ss(den, .1, .6); built = cv((m > 0).astype("f4"), vf, 6)[0]
    for s in (14, 6, 2.5):                                                                                              # settle on the official levels, coarse to fine
        i, y, c, r = ringmin(g, v, lab, n); u = used[i]; i, y, c, r = i[u], y[u], c[u], r[u]; e = np.clip(r-zc[i], -3, 40); E = np.zeros_like(g); w = np.zeros_like(g); E[y, c] = e; w[y, c] = 1; d, k = cv(E, w, s); g = np.where(v, g-d*np.clip(k*(2*np.pi*s*s)/.8, 0, 1)*ss(built, .01, .08), 0); g = np.minimum(g, cap)
    core = nd.binary_erosion(lab > 0, iterations=1); g = np.where(core, np.minimum(g, zc[lab-1]+2.5), g)                      # floors cut into a slope
    z = g; k = nd.binary_dilation(~cand, iterations=2); z = np.where(k, cv(z, vf, 1.)[0], z); return np.where(v, z, np.nan).astype("f4")
def window(src, D, C, r, c, h, w):
    x, m = hkwin(src, r, c, h, w, D)
    if m is None: return x, None, None, None
    g, z, tr = C; t = rasterio.transform.from_origin(src.transform.c+c*5, src.transform.f-r*5, 5, 5); b = shapely.box(t.c, t.f-h*5, t.c+w*5, t.f); i = tr.query(b, predicate="contains"); lab = np.zeros((h, w), "i4")
    if len(i): i = i[np.argsort(-z[i])]; lab = rasterize(((g[k], j+1) for j, k in enumerate(i)), out_shape=(h, w), transform=t, dtype="i4")
    return x, m, lab, z[i]
def run():
    src = rasterio.open(RAW+"/hk5_land.tif"); h, w = src.shape; D = hkvec(src.transform, h, w); g, z = controls(); C = (g, z, shapely.STRtree(g)); S, P = 1280, 200; tmp = RAW+"/hk5_clean.tif.tmp.tif"
    with rasterio.open(tmp, "w", **src.profile) as dst:
        for r in range(0, h, S):
            for c in range(0, w, S):
                a, b, e, a2, b2, e2 = max(0, r-P), min(h, r+S+P), min(h, r+S), max(0, c-P), min(w, c+S+P), min(w, c+S); x, m, lab, zc = window(src, D, C, a, a2, b-a, b2-a2)
                if m is not None: x = clean(x, m, lab, zc)
                dst.write(x[r-a:e-a, c-a2:e2-a2].astype("f4"), 1, window=Window(c, r, e2-c, e-r))
            print(r, h, flush=True)
    os.replace(tmp, RAW+"/hk5_clean.tif")
if __name__ == "__main__": run()
