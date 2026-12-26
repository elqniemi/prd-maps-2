"""Stream and pond levels and the first land cell on cliffs outside Hong Kong; runs after s8_dem and s8b_hkfix (see docs/terrain.md).
python3 s8c_mainfix.py levels       WORK/mainlev.json: new level per mapped pond or lake, where its banks and the surface model both contradict the old one
python3 s8c_mainfix.py calc IN NAME       changed cells of IN (data/derived/dem_10.tif: NAME 10, dem_hk5.tif: NAME 5) -> WORK/main_NAME; Hong Kong is never touched
python3 s8c_mainfix.py apply IN OUT NAME  OUT = IN with these cells, all others bit for bit; also for data/staging_edge/dem_10.tif
python3 s8c_mainfix.py d30 DIR      DIR/dem_30.new.tif from DIR/dem_10.new.tif
A cell without a deciding second source keeps its value."""
from s8b_hkfix import *
import shapely
from rasterio.features import rasterize
OUTSIDE = 60.                                                                                          # m kept free around Hong Kong
def polys():
    import s2_water; g, k = s2_water.load(); i = np.nonzero(k >= 3)[0]; return g[i], i, k
def surface(x0, y1, res, n, m):
    """surface model (30 m) on n x m cells of size res"""
    y = (Y1-y1+(np.arange(n)+.5)*res)/30-.5; x = (x0+(np.arange(m)+.5)*res-X0)/30-.5; i, j = int(y[0])-2, int(x[0])-2
    with rasterio.open(RAW+"/cop30_dsm.tif") as s: q = s.read(1, window=Window(j, i, int(x[-1])-j+4, int(y[-1])-i+4), boundless=True, fill_value=0)
    return nd.map_coordinates(np.nan_to_num(q), np.meshgrid(y-i, x-j, indexing="ij"), order=1, output="f4", mode="nearest")
def judge(z, s, q, land):
    """new level of one pond q (mask) or None; -1 = lies across a slope, follows the ground beside it"""
    ring = nd.binary_dilation(q, EIGHT, 2) & land
    if ring.sum() < 4:                                                                                 # drawn inside another water: the level of that water, if the surface model agrees
        r = nd.binary_dilation(q, EIGHT, 1) & ~q
        if not r.any(): return None
        lev, m, new = float(np.median(z[q])), float(np.median(s[q])), max(float(np.median(z[r])), .1); return new if abs(new-lev) > 1 and abs(m-new) < 2 else None
    lev = float(np.median(z[q])); r = z[ring]; p10, p50 = np.percentile(r, (10, 50)); m = float(np.median(s[q])); flat = np.subtract(*np.percentile(s[q], (85, 15))) < 5; new = None     # flat: the surface model shows a water surface
    if q.sum() <= 100 and p50-p10 > 5 and (lev > p50+3 or lev < p10-6) and abs(m-(p50-.5)) < abs(m-lev)-2: return max(min(max(m, p10-.3), p50-.3), .1) if flat else -1.
    if lev > p50+1.5 and m < lev-1.5: new = p10-.3                                                     # above most of its shore
    elif flat and lev < p10-6 and m > lev+5 or lev < .35 and p10 > 3 and m > 3: new = min(p10, m)-.4               # far below its shore, and the surface model sees no hole
    if new is None: return None
    new = max(new, .1); return new if abs(new-lev) > 1 and abs(m-new) < abs(m-lev) else None
def levels():
    g, idx, _ = polys(); b = shapely.bounds(g); cy = (b[:, 1]+b[:, 3])/2; big = np.maximum(b[:, 2]-b[:, 0], b[:, 3]-b[:, 1]) > 7000; out = {}; kinds = {}; Rg = read(DER+"/region_30.tif"); B, P = 600, 380
    with rasterio.open(DER+"/dem_10.tif") as D, rasterio.open(RAW+"/waterkind_10.tif") as K:
        w, h = D.width, D.height
        def run(I, a, e, c0, c1):
            t = from_origin(X0+c0*10, Y1-a*10, 10, 10); o = I[np.argsort(-shapely.area(g[I]))]; pid = rasterize(((g[i], n+1) for n, i in enumerate(o)), out_shape=(e-a, c1-c0), transform=t, dtype="i4"); q = Window(c0, a, c1-c0, e-a); z = D.read(1, window=q); land = K.read(1, window=q) == 0; s = surface(t.c, t.f, 10, e-a, c1-c0)
            land &= pid == 0
            for n, sl in enumerate(nd.find_objects(pid)):
                if sl is None or n >= len(o): continue
                y0, y1, x0, x1 = max(0, sl[0].start-3), sl[0].stop+3, max(0, sl[1].start-3), sl[1].stop+3; u = np.s_[y0:y1, x0:x1]; r, c = (a+(sl[0].start+sl[0].stop)//2)//3, (c0+(sl[1].start+sl[1].stop)//2)//3
                if min(b[o[n], 0]-X0, X1-b[o[n], 2], b[o[n], 1]-Y0, Y1-b[o[n], 3]) < 100: continue
                if Rg[min(r, H-1), min(c, W-1)] == 1: continue
                v = judge(z[u], s[u], pid[u] == n+1, land[u])
                if v is not None: out[int(idx[o[n]])] = v; kinds["slope" if v < 0 else "level"] = kinds.get("slope" if v < 0 else "level", 0)+1
        for r in range(0, h, B):
            y = Y1-r*10; I = np.nonzero((cy <= y) & (cy > y-B*10) & ~big)[0]
            if len(I): run(I, max(0, r-P), min(h, r+B+P), 0, w)
            print(r, len(out), flush=True)
        for i in np.nonzero(big)[0]:
            c0, c1 = max(0, int((b[i, 0]-X0)//10)-5), min(w, int((b[i, 2]-X0)//10)+6); a, e = max(0, int((Y1-b[i, 3])//10)-5), min(h, int((Y1-b[i, 1])//10)+6)
            if c1 > c0 and e > a and (c1-c0)*(e-a) < 1.2e8: run(np.array([i]), a, e, c0, c1)
    json.dump(out, open(WORK+"/mainlev.json", "w")); print("large", int(big.sum()), "new levels", kinds)
def wetshare(t, res, n, m):
    """water as the renderer sees it (land cover 1 or land mask 0, smoothed 1-2-1) at the cell centres"""
    y = (Y1-t.f+(np.arange(n)+.5)*res)/10-.5; x = (t.c+(np.arange(m)+.5)*res-X0)/10-.5; a, b = int(y[0])-3, int(x[0])-3; q = Window(b, a, int(x[-1])-b+5, int(y[-1])-a+5)
    with rasterio.open(DER+"/landcover_10.tif") as s, rasterio.open(DER+"/land_mask_10.tif") as l: v = ((s.read(1, window=q, boundless=True, fill_value=1) == 1) | (l.read(1, window=q, boundless=True, fill_value=0) == 0)).astype("f4")
    k = np.array([.25, .5, .25], "f4"); v = nd.convolve1d(nd.convolve1d(v, k, 0), k, 1)
    return v[np.round(y-a).astype(int)][:, np.round(x-b).astype(int)] if res == 10 else nd.map_coordinates(v, np.meshgrid(y-a, x-b, indexing="ij"), order=1, output="f4")
def repair(z, k, lev, s, wm, free, res):
    """z heights, k water kind (9 = breakwater), lev new pond level (0 none, -1 follows the ground), s surface model, free = cells that may change"""
    f = int(10//res); o = z.copy(); y = np.zeros(z.shape, "u1"); land = k == 0; num = nd.gaussian_filter(np.where(land, z, 0), 2.*f, truncate=3); den = nd.gaussian_filter(land.astype("f4"), 2.*f, truncate=3); g = np.where(den > .02, num/np.maximum(den, .02), np.nan)      # ground carried on under narrow water
    low = nd.minimum_filter(np.where(land, z, 1e9), 5*f | 1); low = np.where(low < 1e8, low, np.nan); r = k == 2
    n = z.copy(); hi = r & (z > g+1.5) & (z > low+1) & (s < z-1.5); n[hi] = np.maximum(np.minimum(g, low+3)-.8, .05)[hi]          # only downwards: a river far below its banks can be a gorge that the surface model smears over
    n = np.where(np.isfinite(n) & (np.abs(s-n) < np.abs(s-z)), n, z)
    m = r & free & grown(n, z, 2.5, .8, 40*f); o[m] = n[m]; y[m] = 1
    q = np.where(lev < 0, np.maximum(g-.5, .1), lev); m = free & (k >= 3) & (k < 9) & (lev != 0) & np.isfinite(q); o[m] = q[m]; y[m] = 2
    m = free & (k == 9) & (z > 5.8) & (s < z-5); o[m] = np.maximum(s, 3.8)[m]; y[m] = 3                   # breakwaters and jetties with the height of the hill behind them
    wet = (k > 0) & (k < 9)
    if wet.any():
        # shore: the ground carried on from the hillside stood above the surface model; it cannot, so that is its ceiling up to 100 m from the water (new land that the surface model does not know: 6.5 m)
        e, (i, j) = nd.distance_transform_edt(~wet, return_indices=True); e = e*res; l = np.maximum(o[i, j], 0); cap = np.maximum(s+1, l+np.where(l < 2, 6.5, 1.)); d = np.where(land & free & (e < 100), z-cap, 0); d = d*np.clip((100-e)/40, 0, 1)
        near = (e < 25) & (d > np.where((s < 1.5) & (l < .3), 2.5, 6)); m = touching((d > 1) & (nd.distance_transform_edt(~near)*res < 60), near) if near.any() else near; o[m] = (z-d)[m]; y[m] = 4
        n = np.maximum(o[i, j], 0)+1.5+np.clip((.62-wm)/.32, 0, 1)*8; m = free & land & (e < 15) & (wm > .3) & (o > n+3.5); o[m] = n[m]; y[m] = 5                    # then the first land cell on a cliff that is drawn as water
    return np.where(y > 0, np.round(o*64)/64, z).astype("f4"), y
def calc(src, name):
    """changed cells of one raster, block by block -> WORK/main_<name>/<row>.npz (row, column, value, cause); resumes after a stop"""
    from s8_dem import bwmask; g, idx, _ = polys(); L = {int(a): v for a, v in json.load(open(WORK+"/mainlev.json")).items()}; J = np.array([n for n, i in enumerate(idx) if int(i) in L]); J = J[np.argsort(-shapely.area(g[J]))]; G, V = g[J], np.array([L[int(i)] for i in idx[J]]); tree = shapely.STRtree(G); out = f"{WORK}/main_{name}"; os.makedirs(out, exist_ok=True)
    hk = nd.binary_dilation(read(DER+"/region_30.tif") == 1, EIGHT, int(OUTSIDE/30))
    with rasterio.open(src) as S, rasterio.open(RAW+"/waterkind_10.tif") as K:
        T = S.transform; res = T.a; f = int(10//res); h, w = S.shape; B, P, C = 1024, 64*f, 2048
        if f > 1: import s2_water; g0, k0 = s2_water.load(); allw = shapely.STRtree(g0); a0 = shapely.area(g0)
        assert T.c >= X0-1e-6 and T.f <= Y1+1e-6
        for r in range(0, h, B):
            if os.path.exists(f"{out}/{r}.npz"): continue
            a, b = max(0, r-P), min(h, r+B+P); e = min(B, h-r); n = b-a; I = [[], [], [], []]; ii = np.clip(((Y1-T.f+(np.arange(a, b)+.5)*res)//30).astype(int), 0, H-1); zr = S.read(1, window=Window(0, a, w, n)); kr = K.read(1, window=Window(0, a, w, n)) if f == 1 else None
            for x0 in range(0, w, C):
                w0, w1 = max(0, x0-P), min(w, x0+C+P); m = w1-w0; u = from_origin(T.c+w0*res, T.f-a*res, res, res); box = shapely.box(u.c, u.f-n*res, u.c+m*res, u.f); free = ~hk[ii][:, np.clip(((u.c-X0+(np.arange(m)+.5)*res)//30).astype(int), 0, W-1)]
                if not free.any(): continue
                if f == 1: k = kr[:, w0:w1].copy()
                else: q = allw.query(box); q = q[np.lexsort((-a0[q], -k0[q]))]; k = rasterize(((g0[i], int(k0[i])) for i in q), out_shape=(n, m), transform=u, dtype="u1") if len(q) else np.zeros((n, m), "u1")
                if not k.any() or (k == 1).all(): continue
                k[bwmask(u, n, m)] = 9; i = np.sort(tree.query(box)); lev = rasterize(((G[q], float(V[q])) for q in i), out_shape=(n, m), transform=u, dtype="f4") if len(i) else np.zeros((n, m), "f4")
                z = zr[:, w0:w1]; x, y = repair(z, k, lev, surface(u.c, u.f, res, n, m), wetshare(u, res, n, m), free, res); d = x != z; d[:r-a] = 0; d[r-a+e:] = 0; d[:, :x0-w0] = 0; d[:, x0-w0+C:] = 0; p, q = np.nonzero(d)
                for t, v in zip(I, (p+a, q+w0, x[p, q], y[p, q])): t.append(v)
            I = [np.concatenate(t) if t else np.zeros(0) for t in I]; np.savez(f"{out}/{r}.tmp.npz", r=I[0].astype("i4"), c=I[1].astype("i4"), z=I[2].astype("f4"), y=I[3].astype("u1"), res=res, x0=T.c, y1=T.f); os.replace(f"{out}/{r}.tmp.npz", f"{out}/{r}.npz"); print(r, len(I[0]), flush=True)
    print("calculated", name)
def patches(name):
    import glob; L = [np.load(f) for f in glob.glob(f"{WORK}/main_{name}/*[0-9].npz")]; return [np.concatenate([q[k] for q in L]) for k in "rczy"], float(L[0]["res"]), float(L[0]["x0"]), float(L[0]["y1"])
def apply(src, dst, name):
    """dst = src with the changed cells of `name`; src may have a larger extent"""
    (r, c, v, y), res, x0, y1 = patches(name)
    with rasterio.open(src) as S:
        T = S.transform; assert T.a == res; r, c = r+int(round((T.f-y1)/res)), c+int(round((x0-T.c)/res)); p = dict(S.profile, num_threads=2); st = S.tags(ns="IMAGE_STRUCTURE"); o = np.argsort(r, kind="stable"); r, c, v = r[o], c[o], v[o]
        if "PREDICTOR" in st: p["predictor"] = int(st["PREDICTOR"])
        big = np.zeros(4, "i8")
        with rasterio.open(dst, "w", **p) as O:
            O.update_tags(**{a: b for a, b in S.tags().items() if a != "AREA_OR_POINT"})
            for a in range(0, S.height, 512):
                q = Window(0, a, S.width, min(512, S.height-a)); z = S.read(1, window=q); i, j = np.searchsorted(r, (a, a+512)); old = z[r[i:j]-a, c[i:j]].copy(); z[r[i:j]-a, c[i:j]] = v[i:j]; d = np.abs(old-v[i:j]); big += [int((d > t).sum()) for t in (.5, 3, 8, 15)]; O.write(z, 1, window=q)
    print(dst, "changed", len(r), "by cause", {int(i): int((y == i).sum()) for i in np.unique(y)}, "moved >0.5 3 8 15 m", big.tolist())
def d30(folder):
    with rasterio.open(folder+"/dem_10.new.tif") as s, rasterio.open(folder+"/dem_30.tif") as o: z0 = o.read(1); p = dict(o.profile, predictor=3); t = {a: b for a, b in o.tags().items() if a != "AREA_OR_POINT"}; z = np.empty_like(z0); n = s.height//3*3
    with rasterio.open(folder+"/dem_10.new.tif") as s:
        for r in range(0, n, 510): z[r//3:min(r+510, n)//3] = s.read(1, window=Window(0, r, s.width, min(510, n-r)))[1::3, 1::3][:, :z.shape[1]]
    with rasterio.open(folder+"/dem_30.new.tif", "w", **p) as d: d.update_tags(**t); d.write(z, 1)
    print(folder, "dem_30 changed", int((z != z0).sum()))
if __name__ == "__main__":
    a = sys.argv[1:]; globals()[a[0]](*a[1:])
