"""Hong Kong ground check and repair, runs after s8_dem (see docs/terrain.md, "Spikes and pits in Hong Kong").
python3 s8b_hkfix.py prep   water kinds and pond numbers at 5 m -> WORK
python3 s8b_hkfix.py base, then hk5    WORK/dem_hk5.tif = data/derived/dem_hk5.tif with the faulty cells replaced; all other cells keep their value bit for bit
python3 s8b_hkfix.py d10 DIR    DIR/dem_10.tif and DIR/dem_30.tif the same way (new files *.new.tif beside them), DIR = data/derived or data/staging_edge
Causes repaired: (1) streams and ponds that took their level from the 30 m surface model instead of the ground beside them, (2) ponds under 50 m2 that had no level at all and fell to 0,
(3) slivers without official ground beside cliffs and quays that pulled the 30 m model in over 60 m, (4) road corridors of the project ground cut or heaped far from the official terrain model,
(5) first land cell on a cliff that the water mask still counts as water."""
import sys, json
from grid import *
from scipy import ndimage as nd
from rasterio.windows import Window
W, H, _ = grid(30); WORK = os.environ.get("HKFIX", A+"/data/raw/terrain/hkfix"); D5 = DER+"/dem_hk5.tif"; BIAS = 1.15
SEED, NEAR, GROW = 6., 14, 3.                                                                         # m, cells, m
EIGHT = np.ones((3, 3), bool)
def prep():
    import s2_water, s8_dem, shapely; from rasterio.features import rasterize; os.makedirs(WORK, exist_ok=True); g, k = s2_water.load()
    with rasterio.open(D5) as s: t = s.transform; h, w = s.shape
    box = shapely.box(t.c, t.f-h*5, t.c+w*5, t.f); I = np.nonzero(shapely.intersects(g, box))[0]; ar = shapely.area(g[I]); I = I[np.lexsort((-ar, -k[I]))]
    wk = rasterize(((g[i], int(k[i])) for i in I), out_shape=(h, w), transform=t, dtype="u1"); wk[s8_dem.bwmask(t, h, w)] = 9; put("wk", wk, t); J = I[k[I] >= 3]; J = J[np.argsort(-shapely.area(g[J]))]
    assert len(J) < 32000; put("pid", rasterize(((g[i], n+1) for n, i in enumerate(J)), out_shape=(h, w), transform=t, dtype="i2"), t)
def decks():
    """decks.tif: 5 m cells under road and footbridges, viaducts and raised tracks; the official model carries many of them as ground"""
    import shapely; from rasterio.features import rasterize
    with rasterio.open(D5) as s: t = s.transform; h, w = s.shape
    I = np.load(DER+"/ln_items.npy", mmap_mode="r"); V = np.load(DER+"/ln_verts.npy", mmap_mode="r"); x1, y0 = t.c+w*5, t.f-h*5; k = np.nonzero((I["flags"] & 17 > 0) & (I["x1"] > t.c) & (I["x0"] < x1) & (I["y1"] > y0) & (I["y0"] < t.f) & (I["nv"] > 1))[0]
    g = [(shapely.buffer(shapely.linestrings(np.asarray(V[int(I["v0"][i]):int(I["v0"][i])+int(I["nv"][i]), :2], "f8")), max(float(I["width"][i]), 4)/2+12), 1) for i in k]; R = np.load(DER+"/rail_phys.npy", mmap_mode="r"); q = np.asarray(R[(R[:, 0] > t.c) & (R[:, 0] < x1) & (R[:, 1] > y0) & (R[:, 1] < t.f)]); q = q[q[:, 2]-q[:, 3] > 3]
    m = rasterize(g, out_shape=(h, w), transform=t, dtype="u1") if g else np.zeros((h, w), "u1"); m[((t.f-q[:, 1])//5).astype(int), ((q[:, 0]-t.c)//5).astype(int)] = 2; m = np.where(nd.binary_dilation(m == 2, EIGHT, 3), 1, m > 0).astype("u1"); put("decks", m, t); print("deck lines", len(g), "track points", len(q), "km2", m.sum()*25/1e6)
def undeck(c, d, b):
    """official model d without bridge decks: cells under a bridge line (b) where it lies above the project ground take the level of the model around them"""
    m = b & np.isfinite(d) & (d > np.where(np.isfinite(c), c, -9)+3)
    if not m.any(): return d
    hi = np.isfinite(d) & (d > np.where(np.isfinite(c), c, -9)+3) & nd.binary_dilation(b, EIGHT, 5); m = touching(hi, m)                      # decks wider than the line, with their parapets
    m = nd.binary_dilation(m, EIGHT) & np.isfinite(d); ok = np.isfinite(d) & ~m; n = np.zeros(d.shape, "f4"); q = n.copy()
    for s_, f in ((3, 1.), (8, 1e-3), (25, 1e-6)): a = nd.gaussian_filter(np.where(ok, d, 0).astype("f4"), s_, truncate=3); e = nd.gaussian_filter(ok.astype("f4"), s_, truncate=3); n += a*f; q += e*f
    o = np.where(m, np.where(q > 1e-9, n/np.maximum(q, 1e-9), np.nan), d).astype("f4"); i, j = np.nonzero(m & np.isfinite(o)); h, w = d.shape; k = i*w+j; f = o.ravel()   # then a smooth surface held by the edges
    N = [np.where(np.isfinite(f[q_]), q_, k) for q_ in (np.maximum(i-1, 0)*w+j, np.minimum(i+1, h-1)*w+j, i*w+np.maximum(j-1, 0), i*w+np.minimum(j+1, w-1))]
    top = d.ravel()[k]                                                     # the ground is never above the deck
    for _ in range(400): f[k] = np.minimum((f[N[0]]+f[N[1]]+f[N[2]]+f[N[3]])*.25, top)
    return f.reshape(h, w)
def put(n, a, t):
    with rasterio.open(f"{WORK}/{n}.tif", "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype.name, crs=rasterio.CRS.from_proj4(PRDTM), transform=t, compress="deflate", tiled=True, blockxsize=512, blockysize=512) as d: d.write(a, 1)
def get(n):
    with rasterio.open(f"{WORK}/{n}.tif") as d: return d.read(1)
def step(a, ok):
    """largest difference to one of the four neighbours"""
    s = np.zeros(a.shape, "f4")
    for ax in (0, 1):
        d = np.abs(np.diff(np.where(ok, a, np.nan), axis=ax)); d = np.nan_to_num(d); p, q = [slice(None)]*2, [slice(None)]*2; p[ax], q[ax] = slice(None, -1), slice(1, None); np.maximum(s[tuple(p)], d, out=s[tuple(p)]); np.maximum(s[tuple(q)], d, out=s[tuple(q)])
    return s
def span(a, ok, n=5): return nd.maximum_filter(np.where(ok, a, -1e9).astype("f4"), n)-nd.minimum_filter(np.where(ok, a, 1e9).astype("f4"), n)
def touching(m, seed):
    """connected parts of m that contain a cell of seed"""
    lab, n = nd.label(m, EIGHT); k = np.zeros(n+1, bool); k[lab[seed & m]] = True; k[0] = False; return k[lab]
def fade(m, cells): x = np.clip(1-nd.distance_transform_edt(~m)/cells, 0, 1) if m.any() else np.zeros(m.shape); return (x*x*(3-2*x)).astype("f4")
def ground(c, d, R, bu, S):
    """project ground c, official model d (both m msl): c with d where c has steps that d does not know; weight of d"""
    U = bu > .25; ok = np.isfinite(c) & np.isfinite(d) & (c > -1.2); e = np.where(ok, c-d, 0); u = step(c, ok)-span(d, ok); seed = ok & (u > SEED) | ok & (u > 4) & (np.abs(e) > 15)
    if (R == 0).any(): seed |= ok & (c < 4) & (d-c > 8) & (nd.distance_transform_edt(R != 0) < 40)       # the project ground ends short of the land boundary and is flat there
    if not seed.any(): return c, np.zeros(c.shape, "f4")
    far = nd.distance_transform_edt(~seed); v = ok & (step(d, ok)-span(c, ok) > 3); s = ok & (u > 3); r = np.zeros(ok.shape, bool); u2 = nd.binary_dilation(seed, EIGHT); v, s = nd.binary_dilation(v, EIGHT), nd.binary_dilation(s, EIGHT); d0 = np.where(ok, d, 0); H_ = S-d0
    for reach in (np.where(U, NEAR, 3*NEAR), np.full(ok.shape, 5)):                                       # second pass: only close to steps that the first left
        rim = (far > reach-1.5) & (np.abs(e) > 6)
        for sg in (1, -1):                                                                             # heaps and cuts apart; where the steps at the edge belong to d (decks, podiums) or the limit would cut through a wide difference (tips, pits, building sites), c stays
            q = (e*sg > GROW) & (far <= reach) & ~r; lab, n = nd.label(q, EIGHT)
            if not n: continue
            f = lambda m: np.bincount(lab[m & q], minlength=n+1); town = f(U)*2 > np.bincount(lab[q], minlength=n+1); a = f(s); keep = (f(u2) > 0) & (a >= np.where(town, 3, 1)*f(v)) & (f(rim) <= .6*f(u2))
            if sg > 0: k = np.arange(n+1); keep &= ~((nd.standard_deviation(d0, lab, k) < 1.5) & (nd.mean(H_, lab, k) > 10))                  # a hill that only the official model lacks (Signal Hill)
            keep[0] = False; r |= keep[lab]
    if r.any(): r |= touching((np.abs(e) > 5) & ~v & (bu < .5) & (nd.distance_transform_edt(~r) < 80), nd.binary_dilation(r, EIGHT))           # do not stop in the middle of a wrong slope; dense town and steps of d are a barrier
    w = np.where(np.isfinite(d), fade(r, 7), 0).astype("f4"); return np.where(w > 0, np.nan_to_num(c)*(1-w)+np.nan_to_num(d)*w, c).astype("f4"), np.where(np.isfinite(c), w, 0)
def region(t, h, w):
    with rasterio.open(DER+"/region_30.tif") as s: a = s.read(1)
    r = np.clip(((Y1-(t.f-(np.arange(h)+.5)*t.a))//30).astype(int), 0, H-1); c = np.clip(((t.c+(np.arange(w)+.5)*t.a-X0)//30).astype(int), 0, W-1); return a[r][:, c]
def built(t, h, w):
    """share of built-up land cover within about 50 m; town: more than a quarter, dense: more than half"""
    a, b = int((Y1-t.f)//10), int((t.c-X0)//10)
    with rasterio.open(DER+"/landcover_10.tif") as s: x = s.read(1, window=Window(b, a, w//2+2, h//2+2), boundless=True, fill_value=0) == 6
    x = nd.gaussian_filter(x.astype("f4"), 5); return x[((Y1-(t.f-(np.arange(h)+.5)*5))//10).astype(int)-a][:, ((t.c+(np.arange(w)+.5)*5-X0)//10).astype(int)-b]
def watermask(t, h, w):
    """water as the renderer sees it: land cover class 1 or land mask 0, smoothed 1-2-1, on 5 m cells"""
    a, b = int((Y1-t.f)//10)-2, int((t.c-X0)//10)-2; n, m = h//2+5, w//2+5; win = Window(b, a, m, n)
    with rasterio.open(DER+"/landcover_10.tif") as s, rasterio.open(DER+"/land_mask_10.tif") as q: x = ((s.read(1, window=win, boundless=True, fill_value=0) == 1) | (q.read(1, window=win, boundless=True, fill_value=0) == 0)).astype("f4")
    k = np.array([.25, .5, .25], "f4"); x = nd.convolve1d(nd.convolve1d(x, k, 0), k, 1); yy = (Y1-(t.f-(np.arange(h)+.5)*5))/10-.5-a; xx = (t.c+(np.arange(w)+.5)*5-X0)/10-.5-b; i, j = yy.astype(int), xx.astype(int); f, g = (yy-i)[:, None].astype("f4"), (xx-j)[None].astype("f4")
    return (x[i][:, j]*(1-f)+x[i+1][:, j]*f)*(1-g)+(x[i][:, j+1]*(1-f)+x[i+1][:, j+1]*f)*g
def ponds(Z, C, D, pid, out):                                                                        # Z, C, D: open rasters
    """new level per standing water where the old one lies above most of its shore, or far below the ground on which it is mapped"""
    sl = nd.find_objects(pid); h, w = pid.shape; n = 0
    for i, s in enumerate(sl):
        if s is None: continue
        a, b = max(0, s[0].start-3), min(h, s[0].stop+3); c, d = max(0, s[1].start-3), min(w, s[1].stop+3); q = pid[a:b, c:d] == i+1
        if q.size > 4e6: continue                                                                     # reservoirs and ponds of more than 10 km bounding box: levels checked by hand
        W_ = Window(c, a, d-c, b-a); z, g = Z.read(1, window=W_), C.read(1, window=W_); ring = nd.binary_dilation(q, EIGHT, 2) & (pid[a:b, c:d] == 0) & np.isfinite(g); r = g[ring]; o = g[q & np.isfinite(g)]
        if len(r) < 3 or not len(o): continue
        if q.sum() <= 400 and np.ptp(np.percentile(o, (5, 95))) > 5 and (np.abs(z[q]-np.nan_to_num(g[q])) > 2.5).any(): out[i+1] = -1.; continue   # drawn over a slope: follows the ground
        lev = float(np.median(z[q])); p10, p50 = np.percentile(r, (10, 50)); gi = float(np.median(o)); x = (D.read(1, window=W_)-BIAS)[q]; x = x[np.isfinite(x)]; dg = float(np.median(x)) if len(x) else gi; new = None
        if lev > p50+1.5: new = min(p10, gi)-.3 if gi > p10-4 else p10-.3
        elif lev < p10-8 and lev < gi-6 and lev < dg-6 or lev < .05 and p10 > 3 and gi > 3: new = min(p10, gi)-.4
        if new is not None and abs(new-lev) > 1: out[i+1] = max(new, .1); n += 1
    return n
def base():
    """ground.tif, weight.tif (weight of the official model, 0..255) and the new pond levels"""
    with rasterio.open(D5) as s, rasterio.open(RAW+"/hk5_clean.tif") as sc, rasterio.open(RAW+"/hk5_land.tif") as sd, rasterio.open(WORK+"/decks.tif") as db:
        t = s.transform; h, w = s.shape; reg = region(t, h, w); blt = built(t, h, w); P, B = 200, 1200; prof = dict(s.profile); lev = {}
        if not os.path.exists(WORK+"/ground.tif"):
            with rasterio.open(WORK+"/g.tif", "w", **dict(prof, nodata=np.nan)) as g, rasterio.open(WORK+"/weight.tif", "w", **dict(prof, dtype="uint8", nodata=None)) as gw:
                for r in range(0, h, B):
                    a, b = max(0, r-P), min(h, r+B+P); q = Window(0, a, w, b-a); c = sc.read(1, window=q); c, x = ground(c, undeck(c, sd.read(1, window=q)-BIAS, db.read(1, window=q) > 0), reg[a:b], blt[a:b], surf(t, a, b-a, w)); e = min(B, h-r); g.write(c[r-a:r-a+e], 1, window=Window(0, r, w, e)); gw.write(np.round(x[r-a:r-a+e]*255).astype("u1"), 1, window=Window(0, r, w, e))
            os.replace(WORK+"/g.tif", WORK+"/ground.tif")
        with rasterio.open(WORK+"/ground.tif") as g: ponds(s, g, sd, get("pid"), lev)
    json.dump({int(k): float(v) for k, v in lev.items()}, open(WORK+"/ponds.json", "w")); print("ponds with a new level", len(lev))
def hk5():
    lev = {int(k): v for k, v in json.load(open(WORK+"/ponds.json")).items()}; part = WORK+"/dem_hk5.part.tif"
    with rasterio.open(D5) as s, rasterio.open(RAW+"/hk5_land.tif") as sd, rasterio.open(WORK+"/ground.tif") as g, rasterio.open(WORK+"/weight.tif") as gw, rasterio.open(part, "w", **s.profile) as o:
        t = s.transform; h, w = s.shape; pid = get("pid"); wk = get("wk"); reg = region(t, h, w); wm = watermask(t, h, w); P, B = 160, 1200; cause = np.zeros((h, w), "u1"); o.update_tags(**{k: v for k, v in s.tags().items() if k != "AREA_OR_POINT"})
        for r in range(0, h, B):
            a, b = max(0, r-P), min(h, r+B+P); q = Window(0, a, w, b-a); z = s.read(1, window=q); n, y = patch(z, g.read(1, window=q), sd.read(1, window=q)-BIAS, gw.read(1, window=q), wk[a:b], pid[a:b], reg[a:b], wm[a:b], lev, surf(t, a, b-a, w)); e = min(B, h-r); o.write(n[r-a:r-a+e], 1, window=Window(0, r, w, e)); cause[r:r+e] = y[r-a:r-a+e]; print(r, flush=True)
    put("cause", cause, t); print({int(i): int((cause == i).sum()) for i in np.unique(cause)}); os.replace(part, WORK+"/dem_hk5.tif")
def grown(new, z, seed, lo, reach):
    """cells where the new value replaces the old: differences above `lo` that hang together with a seed and lie near it"""
    s = np.abs(new-z) > seed; return (touching((np.abs(new-z) > lo) & (nd.distance_transform_edt(~s) <= reach), s) if s.any() else s)
def surf(t, a, n, m):
    """surface model (30 m) on 5 m cells"""
    x0, y1 = t.c, t.f-a*5; i, j = int((Y1-y1)//30)-2, int((x0-X0)//30)-2
    with rasterio.open(RAW+"/cop30_dsm.tif") as s: q = s.read(1, window=Window(j, i, m//6+6, n//6+6))
    return nd.map_coordinates(np.nan_to_num(q), np.meshgrid((Y1-y1+(np.arange(n)+.5)*5)/30-.5-i, (x0+(np.arange(m)+.5)*5-X0)/30-.5-j, indexing="ij"), order=1, output="f4")
def border(z, d, k, R, S):
    """mainland strip of 200 m where the project ground was extended past the boundary: surface model minus its offset to the official model on the Hong Kong side; plains: level of the Hong Kong side, faded out"""
    ok = nd.binary_erosion(np.isfinite(d), EIGHT, border_value=1); out = ~ok & (k == 0)
    if not out.any() or not ok.any() or not (out & (R == 0)).any(): return z
    out &= nd.distance_transform_edt(~((R == 0) & (k == 0))) < 20
    e, (i, j) = nd.distance_transform_edt(~ok, return_indices=True); m = out & (e < 40)
    if not m.any(): return z
    g = lambda q: nd.gaussian_filter(q.astype("f4"), 30, truncate=3); o = g(np.where(ok, S-np.nan_to_num(d), 0))/np.maximum(g(ok), 1e-3); f = np.clip(e/40, 0, 1); v = S-(o*(1-f)+np.clip(S-z, -5, 12)*f); h = d[i, j]; l = nd.gaussian_filter(np.nan_to_num(h), 4)
    f = f*f*(3-2*f); return np.where(m & (h > 25), v, np.where(m & (z > l), l*(1-f)+z*f, z)).astype("f4")
def patch(z, c, d, x, k, p, R, wm, lev, S):
    o = z.copy(); y = np.zeros(z.shape, "u1"); land = k == 0; fin = np.isfinite(c)
    # (3) land without official ground, or below 0.3 m there: nearest official ground; the mainland keeps the 30 m model, eased over 60 m at the boundary only
    main = (R != 1) & ~fin & land; main = nd.binary_opening(main, EIGHT, 3); edge = nd.distance_transform_edt(~main) < 13 if main.any() else main
    if fin.any(): e, (i, j) = nd.distance_transform_edt(~(fin & (c >= .3)), return_indices=True); f = np.where(fin & (c >= .3), c, np.where(e < 60, np.minimum(c[i, j], 8.), z)); f = np.maximum(f, .25)
    else: f, e = z, np.full(z.shape, 99.)
    r = land & (R == 1) & ~fin & (e > 12); f = np.where(r, np.minimum(z, 7.), f)                        # new reclamation without survey: level of the estimate (about 6 m), no hills and no holes
    if r.any(): r = nd.binary_opening(r, EIGHT, 5); f = np.where(r, np.clip(z, 4.5, 7.), f)
    n = np.where(land & ~main & ~edge, f, z); m = grown(n, z, 4., 1., 14) & land & (x == 0); g = nd.gaussian_filter(np.where(m & np.isfinite(d), np.clip(np.abs(z-d)-np.abs(n-d), -20, 20), 0).astype("f4"), 4); m &= g > -.3; o[m] = n[m]; y[m] = 3      # not where the old value was nearer to the official model
    # (4) official model instead of false road corridors
    m = land & (x > 0) & fin; o[m] = c[m]; y[m & (np.abs(o-z) > .05)] = 4
    n = border(z, d, k, R, S); m = grown(n, z, 8., .3, 60) & land; o[m] = n[m]; y[m] = 6
    # (1) streams: not above the ground beside them, not far below it where both sources agree
    s = k == 2
    if s.any():
        q = np.where(s & fin, c, np.nan); g = med3(q); b = nd.minimum_filter(np.where(land, o, 1e9), 7)
        if (R == 0).any(): near = nd.distance_transform_edt(R != 0) < 40; g = np.where(s & (b < 1e8) & near & (~fin | (g < 4) & (b > g+4)), nd.gaussian_filter(np.where(b < 1e8, b, 0), 2)/np.maximum(nd.gaussian_filter((b < 1e8).astype("f4"), 2), 1e-3)-.5, g)        # no project ground at the boundary: just below the lower bank
        n = np.where(z > g+1., np.where(g > 1.6, g-.6, g), np.where((z < g-8) & (d > z+8), g-1, z)); n = np.where(np.isfinite(n) & s & (n != z), np.maximum(n, .05), z); m = grown(n, z, 2.5, .8, 40) & s | s & (x > 0) & np.isfinite(g); n = np.where((x > 0) & s & np.isfinite(g), g-.6, n); o[m] = n[m]; y[m] = 1
    # breakwaters: crest as in s8_dem, no hill of the 30 m model on them
    q = np.where(fin & (c >= 3.8), c, 3.8); m = (k == 9) & (z > q+4); o[m] = q[m]; y[m] = 3
    # (2) ponds
    if lev:
        T = np.zeros(int(p.max())+1, "f4"); 
        for i, v in lev.items():
            if i < len(T): T[i] = v
        q = T[p]; q = np.where((q < 0) & fin, np.maximum(c-.4, .1), q); m = (k >= 3) & (k < 9) & (q > 0); o[m] = q[m]; y[m] = 2
    # (5) land cells that are drawn as water, or touch it, on a cliff: down to the water, so that the face starts on land
    wet = (k > 0) & (k < 9)
    if wet.any():
        e, (i, j) = nd.distance_transform_edt(~wet, return_indices=True); q = np.maximum(o[i, j], 0); n = q+1.5+np.clip((.62-wm)/.32, 0, 1)*8; m = land & (e < 3) & (wm > .3) & (o > n+3.5); o[m] = n[m]; y[m] = 5
    return o, y
def med3(q):
    """median of the valid cells in 3 x 3"""
    import warnings; o = np.full(q.shape, np.nan, "f4"); r, c = np.nonzero(np.isfinite(q)); P = np.pad(q, 1, constant_values=np.nan)
    if len(r):
        with warnings.catch_warnings(): warnings.simplefilter("ignore"); o[r, c] = np.nanmedian(np.stack([P[r+1+i, c+1+j] for i in (-1, 0, 1) for j in (-1, 0, 1)]), 0)
    return o
def d10(folder):
    """dem_10 and dem_30 in `folder`: mean of four 5 m cells where dem_hk5 was repaired or where a step stands that dem_hk5 does not know; faded over 30 m, everything else stays bit for bit"""
    with rasterio.open(WORK+"/dem_hk5.tif") as n, rasterio.open(D5 if not os.path.exists(WORK+"/old_hk5.tif") else WORK+"/old_hk5.tif") as o, rasterio.open(folder+"/dem_10.tif") as s:
        t = n.transform; h, w = n.shape; T = s.transform; r0, c0 = int(round((T.f-t.f)/10)), int(round((t.c-T.c)/10)); assert abs((T.f-t.f)/10-r0) < 1e-6 and abs((t.c-T.c)/10-c0) < 1e-6
        win = Window(c0, r0, w//2, h//2); m2 = lambda a: a[:h//2*2, :w//2*2].reshape(h//2, 2, w//2, 2).mean((1, 3)); N = np.empty((h//2, w//2), "f4"); C = np.zeros(N.shape, bool)
        for r in range(0, h, 1200):
            a = n.read(1, window=Window(0, r, w, min(1200, h-r))); b = o.read(1, window=Window(0, r, w, min(1200, h-r))); e = len(a)//2; f = lambda q: q.reshape(e, 2, w//2, 2); N[r//2:r//2+e] = f(a).mean((1, 3)); C[r//2:r//2+e] = f(np.abs(a-b) > 1).any((1, 3))
        z = s.read(1, window=win); ok = np.ones(z.shape, bool); u = step(z, ok)-span(N, ok, 5); D = np.abs(z-N); seed = (u > SEED) & (D > 4) | C & (D > 2) | (D > 15) & (u > 0); reg = region(from_origin(t.c, t.f, 10, 10), h//2, w//2) == 1; seed &= nd.binary_dilation(reg, EIGHT, 5)
        m = touching((D > 2) & (nd.distance_transform_edt(~seed) <= 6), seed) if seed.any() else seed; f = np.where(m, 1, fade(m, 4)); q = np.where(f > 0, np.round((z*(1-f)+N*f)*64)/64, z).astype("f4"); q = np.where(np.abs(q-z) > .1, q, z); print(folder, "cells changed", int((q != z).sum()), "largest", float(np.abs(q-z).max()), flush=True); p = dict(s.profile, predictor=3, num_threads=2); R0, C0 = r0, c0
        with rasterio.open(folder+"/dem_10.new.tif", "w", **p) as out:
            out.update_tags(**{k: v for k, v in s.tags().items() if k != "AREA_OR_POINT"})
            with rasterio.open(folder+"/dem_30.tif") as s3: p3 = dict(s3.profile, predictor=3); t3 = {k: v for k, v in s3.tags().items() if k != "AREA_OR_POINT"}; z3 = s3.read(1)
            for r in range(0, s.height, 512):
                e = min(512, s.height-r); a = s.read(1, window=Window(0, r, s.width, e)); i, j = max(r, R0), min(r+e, R0+len(q))
                if j > i: a[i-r:j-r, C0:C0+q.shape[1]] = q[i-R0:j-R0]
                out.write(a, 1, window=Window(0, r, s.width, e)); i = np.arange(r, r+e); i = i[i % 3 == 1]; k = (i-1)//3+int(round((p3["transform"].f-T.f)/-30)); v = (k >= 0) & (k < p3["height"]); b = a[i-r][:, 1::3][:, :p3["width"]]
                same = np.abs(b[v]-z3[k[v]]) <= .05; z3[k[v]] = np.where(same, z3[k[v]], b[v])
    with rasterio.open(folder+"/dem_30.tif") as s3: z0 = s3.read(1); print("dem_30 changed", int((z0 != z3).sum()), flush=True)
    with rasterio.open(folder+"/dem_30.new.tif", "w", **p3) as out: out.update_tags(**t3); out.write(z3, 1)
if __name__ == "__main__":
    a = sys.argv[1:]; globals()[a[0]](*a[1:])
