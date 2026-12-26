"""Merged bare-earth + bathymetry grid: dem_30.tif, dem_q_30.tif, dem_hk5.tif. Steps are pure functions of the layers in data/raw/terrain."""
from grid import *
from scipy import ndimage as nd
import json
W, H, T = grid(30)
G = lambda a, s: nd.gaussian_filter(a, s, mode="nearest", truncate=3)
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def nconv(v, w, s, eps=1e-4):
    n = G(v*w, s); d = G(w, s); return n/np.maximum(d, 1e-12), d
def fill(v, ok, scales=(1.5, 3, 6, 12, 25, 60)):
    """Fill ~ok from valid neighbours, finest scale that has support."""
    out = np.where(ok, v, 0).astype("f4"); need = ~ok; w = ok.astype("f4")
    for s in scales:
        if not need.any(): break
        m, d = nconv(np.where(ok, v, 0).astype("f4"), w, s); k = need & (d > .08 if s != scales[-1] else d > 1e-6); out[k] = m[k]; need &= ~k
    return out
def dist(m, cap):
    """Euclidean distance (px, float32) inside mask m, exact up to cap, in row chunks to bound memory."""
    out = np.empty(m.shape, "f4"); S = 1000
    for r in range(0, m.shape[0], S):
        a, b = max(0, r-cap-2), min(m.shape[0], r+S+cap+2); x = nd.distance_transform_edt(m[a:b]) if not m[a:b].all() else np.full((b-a, m.shape[1]), cap); out[r:r+S] = np.minimum(x, cap)[r-a:r-a+S]
    return out
def cop_bias(h): return .55+8*(1-np.exp(-h/5))          # GLO-30 minus CEDD 2020 LiDAR ground as a function of mean canopy height (m)
def als(c, w, s, p, it, z):
    """Asymmetric (expectile) smoothing: a surface that hugs the lower values, i.e. street level between buildings."""
    for _ in range(it): z = nconv(c, w*np.where(c > z, p, 1-p).astype("f4"), s)[0]
    return z
def base():
    """Learned bias of the surface model (s7e_debias.py) -> bias30.npy. Resumes after a stop."""
    import pickle, s7e_debias as D
    m = pickle.load(open(RAW+"/debias.pkl", "rb")); P, S, Q = 60, 500, 2400; p, okf = RAW+"/bias30.part.npy", RAW+"/bias30.ok"; done = set(open(okf).read().split()) if os.path.exists(okf) else set(); sea = np.load(RAW+"/fwater30.npy", mmap_mode="r")
    z = np.lib.format.open_memmap(p, "r+" if done else "w+", *(() if done else ("f2", (H, W))))
    for r in range(0, H, S):
        for c in range(0, W, Q):
            if f"{r},{c}" in done: continue
            a, b, a2, b2, e, e2 = max(0, r-P), min(H, r+S+P), max(0, c-P), min(W, c+Q+P), min(H, r+S), min(W, c+Q)
            if (sea[r:e, c:e2] >= 199).all(): z[r:e, c:e2] = 0
            else: z[r:e, c:e2] = D.bias(a, b, m, a2, b2)[r-a:e-a, c-a2:e2-a2]; z.flush()
            open(okf, "a").write(f"{r},{c}\n")
        print("bias", r, flush=True)
    del z; os.replace(p, RAW+"/bias30.npy"); os.remove(okf)
def bathy(kind):
    """GEBCO 2025 (15 arc-sec; 2024/2026 releases only fill its gaps) -> continuous 30 m bed surface, plus support (0..1)."""
    L = [np.load(RAW+f"/gebco{y}.npy").astype("f4") for y in (2025, 2024, 2026)]; g = L[0].copy(); n, m = g.shape
    for o in L[1:]: k = g > -.4; g[k] = np.minimum(o[k], 0)
    sea = (kind[1::3, 1::3] == 1).astype("f4"); wat = np.isin(kind[1::3, 1::3], (1, 2)).astype("f4")
    la, lo = 24.25-(np.arange(n)+.5)/240, 112+(np.arange(m)+.5)/240; LO, LA = np.meshgrid(lo, la); x, y = ll2xy(LO, LA); c = [(Y1-y)/90-.5, (x-X0)/90-.5]
    f = nd.map_coordinates(nd.uniform_filter(wat, 5), c, order=1, mode="nearest"); fs = nd.map_coordinates(nd.uniform_filter(sea, 5), c, order=1, mode="nearest"); del sea, wat
    ok = (f > .5) & (g < -.4)
    sim = sum((np.abs(np.roll(g, (i, j), (0, 1))-g) < np.maximum(2.5, .35*np.abs(g))) & np.roll(ok, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j); ok &= sim >= 2
    # rivers: keep depths only where the grid follows the channel without gaps; isolated scour spots in the source are dropped
    rv = (f > .2) & (fs < .3); sup = nd.gaussian_filter((ok & (g < -1.5)).astype("f4")*rv, 6)/np.maximum(nd.gaussian_filter(rv.astype("f4"), 6), 1e-3); drop = rv & (sup < .55); ok &= ~drop
    # whole-metre source: smoothest surface that still rounds to the published value
    z = fill(np.where(ok, g, 0)+np.where(drop, -1.5, 0), ok | drop, (.8, 1.5, 3, 6, 12, 40)); z = np.minimum(z, -.6); r = z.copy(); fix = ok | drop
    for sg in [1.6]*25+[1.]*15: z = nd.gaussian_filter(z, sg); z = np.where(fix, np.clip(z, r-.5-.03*np.abs(r), r+.5+.03*np.abs(r)), z)
    out = np.empty((H, W), "f4"); so = np.empty((H, W), "f4"); xs = X0+(np.arange(W)+.5)*30; okf = nd.gaussian_filter(ok.astype("f4"), 1.)
    for r in range(0, H, 1000):
        yy = Y1-(np.arange(r, min(H, r+1000))+.5)*30; X, Y = np.meshgrid(xs, yy); a, b = xy2ll(X, Y); c = [(24.25-b)*240-.5, (a-112)*240-.5]
        out[r:r+1000] = .5*nd.map_coordinates(z, c, order=3, mode="nearest")+.5*nd.map_coordinates(z, c, order=3, prefilter=False, mode="nearest"); so[r:r+1000] = nd.map_coordinates(okf, c, order=1)
    print("bathy cells", ok.sum(), "river cells dropped", drop.sum()); np.minimum(out, -.6, out=out); nd.gaussian_filter(out, 3., mode="nearest", truncate=3, output=out); return out, so
def hkmask(t, h, w, D):
    """Built objects at 5 m: 1 roofs and station buildings, 2 bridges, flyovers and rail decks (all mapped geometry)."""
    from rasterio.features import rasterize; import shapely
    x0, x1, y0, y1 = t.c, t.c+w*5, t.f-h*5, t.f; m = np.zeros((h, w), "u1"); B, R, V, I, U, Q = D; g = []
    for i in np.nonzero((B[0] > x0) & (B[1] < x1) & (B[2] > y0) & (B[3] < y1))[0]:
        s_, n = R[B[4][i]]
        if n > 2: g.append(shapely.polygons(np.asarray(V[s_:s_+n], float)))
    if g: rasterize(((q, 1) for q in g), out=m, transform=t)
    g = []
    for i in np.nonzero((I[0] > x0) & (I[1] < x1) & (I[2] > y0) & (I[3] < y1))[0]:
        v = np.asarray(U[I[4][i]:I[4][i]+I[5][i], :2], float)
        if len(v) > 1: g.append(shapely.linestrings(v).buffer(float(I[6][i])/2+(7 if I[7][i] in (24, 25) else 9)))
    k = (np.maximum(Q[:, 0], Q[:, 2]) > x0) & (np.minimum(Q[:, 0], Q[:, 2]) < x1) & (np.maximum(Q[:, 1], Q[:, 3]) > y0) & (np.minimum(Q[:, 1], Q[:, 3]) < y1)
    if k.any(): g += list(shapely.buffer(shapely.linestrings(Q[k, :4].reshape(-1, 2, 2).astype(float)), Q[k, 4].astype(float)+6))
    if g: rasterize(((q, 2) for q in g), out=m, transform=t)
    return m
def raildecks():
    """Rail segments on viaducts and bridges: x0 y0 x1 y1 half-width."""
    import json; ld = lambda n: np.load(DER+"/"+n+".npy", mmap_mode="r"); ph = json.load(open(DER+"/rail.json"))["phys"]; PV, PA = ld("rail_phys"), ld("rail_phys_attr")
    ok = np.isin(PA[:, 0], (2, 4)); ok[[p["v0"]+p["nv"]-1 for p in ph if p["nv"]]] = False; i = np.nonzero(ok[:-1])[0]
    return np.column_stack([PV[i, 0], PV[i, 1], PV[i+1, 0], PV[i+1, 1], np.clip(np.nan_to_num(np.maximum(np.abs(PV[i, 4]), np.abs(PV[i, 5])), nan=5), 3, 15)])
def decks30():
    """Share of each 30 m cell under mapped bridges, flyovers and rail viaducts (u8, /200)."""
    from rasterio.features import rasterize; import shapely
    I = np.load(DER+"/ln_items.npy", mmap_mode="r"); V = np.load(DER+"/ln_verts.npy", mmap_mode="r"); g = []
    for s_ in range(0, len(I), 200000):
        c = np.array(I[s_:s_+200000])
        for q in c[((c["flags"] & 1) > 0) & (c["nv"] > 1)]: g.append(shapely.linestrings(np.asarray(V[q["v0"]:q["v0"]+q["nv"], :2], float)).buffer(float(q["width"])/2+8))
    Q = raildecks(); g += list(shapely.buffer(shapely.linestrings(Q[:, :4].reshape(-1, 2, 2).astype(float)), Q[:, 4].astype(float)+8)); tr = shapely.STRtree(g); out = np.empty((H, W), "u1")
    for r in range(0, H, 500):
        i = tr.query(shapely.box(X0, Y1-(r+500)*30, X1, Y1-r*30)); a = rasterize(((g[j], 1) for j in i), out_shape=(1500, W*3), transform=from_origin(X0, Y1-r*30, 10, 10), dtype="u1"); out[r:r+500] = np.round(a.reshape(500, 3, W, 3).mean((1, 3))*200)
    np.save(RAW+"/fdeck30.npy", out); print(len(g), "decks", (out > 0).mean())
def hkvec(t, h, w):
    x0, x1, y0, y1 = t.c, t.c+w*5, t.f-h*5, t.f; ld = lambda n: np.load(DER+"/"+n+".npy", mmap_mode="r"); out = []
    for n, f in (("bld_items", lambda c: c["h0"] < 3), ("ln_items", lambda c: (c["flags"] & 1) > 0)):
        a = ld(n); L = []
        for s_ in range(0, len(a), 500000):
            c = np.array(a[s_:s_+500000]); c = c[(c["x1"] > x0) & (c["x0"] < x1) & (c["y1"] > y0) & (c["y0"] < y1) & f(c)]; L.append(c)
        out.append(np.concatenate(L))
    B, I = out; Q = raildecks(); Q = Q[(Q[:, 0] > x0) & (Q[:, 0] < x1) & (Q[:, 1] > y0) & (Q[:, 1] < y1)]
    return [B["x1"], B["x0"], B["y1"], B["y0"], B["ring0"]], ld("bld_rings"), ld("bld_verts"), [I["x1"], I["x0"], I["y1"], I["y0"], I["v0"], I["nv"], I["width"], I["cls"]], ld("ln_verts"), Q
def clean5(x, m, r0=14, tb=.12):
    """x: 5 m terrain (NaN outside), m: mapped objects. Lowers podiums, decks and embank-like bridge walls to the surrounding ground.
    Roof footprints and the opening filter act only where the district is flat (relief of the local ground < r0 m); mapped bridges everywhere."""
    v = np.isfinite(x); f0 = lambda k: np.where(v, k, 0)
    c1 = v & ~nd.binary_dilation(m > 0, iterations=1) & ~nd.binary_dilation(m == 2, iterations=3); lo = fill(f0(np.where(c1, x, 0)), c1, (2, 5, 10, 20, 45)); lo = nconv(f0(np.minimum(np.where(v, x, 0), lo)), v.astype("f4"), 6)[0]
    lo = np.where(v, lo, 0); q = lambda F, bad: F(np.where(v, lo, bad), 41); rel = np.clip(q(nd.maximum_filter, -99)-q(nd.minimum_filter, 9999), 0, 300); rel = nconv(f0(rel), v.astype("f4"), 8)[0]  # relief within 200 m
    flat = rel < r0; near = nd.uniform_filter((m > 0).astype("f4"), 25) > .06; obj = v & ((m == 2) | ((m == 1) & flat)); cand = v & ~nd.binary_dilation(obj, iterations=1) & ~nd.binary_dilation(m == 2, iterations=3)
    cur = np.where(cand, x, np.minimum(np.where(v, x, 9999), fill(f0(np.where(cand, x, 0)), cand, (2, 5, 10, 20, 45))+.2)); cur = np.where(v, cur, 9999)
    for k, dh in ((9, 1.5), (21, 2.2), (41, 3.)):
        op = nd.grey_opening(cur, size=(k, k)); hit = near & flat & (cur-op > dh+.2*rel*min(1, k/30)); cand &= ~hit; cur = np.where(hit, op, cur)
    g = fill(f0(np.where(cand, x, 0)), cand, (1.5, 3, 6, 12, 25, 45)); g = np.where(cand, x, G(g, 1.5)); bad = v & ~cand
    z = np.where(bad, np.minimum(x, g+.2+tb*np.clip(rel-6, 0, 60)), x); s2 = nconv(f0(z), v.astype("f4"), 1.5)[0]; return np.where(nd.binary_dilation(bad, iterations=2) & v, s2, z).astype("f4")
def dtm_bias(h, city): return 1.15+2.2*(1-np.exp(-h/3))*(1-city)      # LandsD 5 m DTM minus CEDD 2020 LiDAR ground: open ground 1.15 m, slightly more under trees
def hkwin(src, r, c, h, w, D):
    """Window of the official DTM reduced to bare earth, and its object mask."""
    from rasterio.windows import Window; T5 = src.transform; x = src.read(1, window=Window(c, r, w, h)); x0, y1 = T5.c+c*5, T5.f-r*5
    if not np.isfinite(x).any(): return x, None
    with rasterio.open(DER+"/canopy_4.tif") as d: ch = d.read(1, window=Window((x0-X0)/4, (Y1-y1)/4, w*1.25, h*1.25), out_shape=(h, w), resampling=rasterio.enums.Resampling.average, boundless=True, fill_value=0).astype("f4")
    m = hkmask(rasterio.transform.from_origin(x0, y1, 5, 5), h, w, D); city = np.clip(nd.uniform_filter((m > 0).astype("f4"), 31)*5, 0, 1)      # street trees are not in the official model
    return x-dtm_bias(G(ch, 2.), city), m
def hkclean():
    """Official Hong Kong terrain -> bare earth (own module)."""
    import s7d_hktwin; s7d_hktwin.run(); s7d_hktwin.clean()
def copm():
    p = RAW+"/cop30.npy"
    if not os.path.exists(p): np.save(p, read(RAW+"/cop30_dsm.tif"))
    return np.load(p, mmap_mode="r")
def chunked(fn, pad, S=1500):
    for r in range(0, H, S): a, b, e = max(0, r-pad), min(H, r+S+pad), min(H, r+S); fn(a, b, r, e)
def ground():
    """bias30 + surface model -> ground30s.npy (bare ground), near30.npy (built-up)."""
    import s7e_debias as D
    ld = lambda n, a, b: np.array(np.load(RAW+f"/{n}30.npy", mmap_mode="r")[a:b]).astype("f4"); o = np.lib.format.open_memmap(RAW+"/ground30s.npy", "w+", "f4", (H, W)); near = np.zeros((H, W), bool)
    def one(a, b, r, e):
        z, f = D.shape(ld("cop", a, b), ld("bias", a, b), ld("chm", a, b), ld("fbld", a, b)/200, ld("fdeck", a, b)/200, ld("vol", a, b), ld("fwater", a, b) > 60); o[r:e] = z[r-a:e-a]; near[r:e] = (G(f, 3) > .02)[r-a:e-a]
    chunked(one, 110, 800); np.save(RAW+"/near30.npy", near); peaks(o); o.flush()
def peaks(o):
    """Built-over hills (Penha, Monte, ...): where a mapped summit height confirms the surface model but the learned bias cut the hill off, restore it."""
    import json, re
    cop, ch, sea = copm(), np.load(RAW+"/chm30.npy", mmap_mode="r"), np.load(RAW+"/fwater30.npy", mmap_mode="r"); n = 0
    for f in json.load(open(RAW+"/osm_ele.geojson"))["features"]:
        p = f["properties"]
        if p.get("natural") != "peak" or f["geometry"]["type"] != "Point": continue
        try: e = float(re.sub(r"[^0-9.\-]", "", p["ele"]))
        except ValueError: continue
        x, y = ll2xy(*[[v] for v in f["geometry"]["coordinates"][:2]]); r, c = int((Y1-y[0])/30), int((x[0]-X0)/30); R = 30
        if not (R < r < H-R and R < c < W-R): continue
        s = np.s_[r-R:r+R+1, c-R:c+R+1]; a = np.array(cop[s]); z = np.array(o[s]); m = np.s_[R-2:R+3, R-2:R+3]; top = a[m].max()
        if abs(top-e) > max(12, .12*e) or min(top, e)-z[m].max() < 7: continue
        yy, xx = np.mgrid[-R:R+1, -R:R+1]; dist = np.hypot(yy, xx); base = np.percentile(z[dist < 20], 10); rs = np.minimum(G(a, .7)-np.minimum(.5+1.1*G(np.array(ch[s]).astype("f4"), .7), 8), e); lab, _ = nd.label((rs > base+.55*(e-base)) & (dist < 24)); i, j = np.unravel_index(np.argmax(a[m]), (5, 5)); q = lab[R-2+i, R-2+j]
        if not q: continue
        comp = lab == q; w = np.clip(1-nd.distance_transform_edt(~comp)/5, 0, 1); w = w*w*(3-2*w); wat = np.array(sea[s]) > 40; w *= np.clip(nd.distance_transform_edt(~wat)/4, 0, 1) if wat.any() else 1; t = np.where(comp, rs, nd.maximum_filter(np.where(comp, rs, 0), 3)); t = np.where(comp, t, base+.55*(e-base)); v = np.maximum(z, z*(1-w)+np.minimum(t, e)*w); o[s] = v; n += 1
    print("summits restored", n, flush=True)
def fields():
    """Continuous 30 m surfaces: land_c30 (ground carried on under water), bed_c30, riverlevel_c30, quality."""
    kind = read(RAW+"/waterkind_10.tif")[1::3, 1::3].copy(); cop = copm(); np.save(RAW+"/z30.npy", np.load(RAW+"/ground30s.npy", mmap_mode="r")); z = np.load(RAW+"/z30.npy", mmap_mode="r+"); near = np.load(RAW+"/near30.npy")
    water = kind > 0; land = ~water; q = np.where(near, 2, 1).astype("u1")
    # reclamation younger than the 2011-15 radar data: vector coast says land, surface model says sea level
    rec = np.zeros((H, W), bool)
    for r in range(0, H, 1000): a, b = max(0, r-3), min(H, r+1003); rec[r:r+1000] = (nd.median_filter(np.asarray(cop[a:b]), 5) <= .05)[r-a:r-a+1000]
    rec &= land; rec = nd.binary_opening(rec, iterations=2); rec = nd.binary_dilation(rec, iterations=3) & land & (cop < 1)
    lab, n = nd.label(rec); rec &= (np.bincount(lab.ravel()) > 30)[lab]; del lab; print("reclaimed km2", rec.sum()*9e-4); q[rec] = 3
    hk5 = os.path.exists(RAW+"/hk5_clean.tif")              # edge strips have no Hong Kong part
    if hk5:
        with rasterio.open(RAW+"/hk5_clean.tif") as s:
            ht = s.transform; h, w = s.shape; g = np.empty((h//6, w//6), "f4")
            for i in range(0, h, 600):
                B = s.read(1, window=rasterio.windows.Window(0, i, w, min(600, h-i))); B = B.reshape(B.shape[0]//6, 6, w//6, 6); n = np.isfinite(B).sum((1, 3)); g[i//6:i//6+B.shape[0]] = np.where(n > 17, np.nansum(B, axis=(1, 3))/np.maximum(n, 1), np.nan)
        r0, c0 = round((Y1-ht.f)/30), round((ht.c-X0)/30); s = np.s_[r0:r0+h//6, c0:c0+w//6]
        hk = np.isfinite(g) & ~rec[s]; mainland = land[s] & ~np.isfinite(g); f = np.clip(nd.distance_transform_edt(~mainland)/10, 0, 1); f[~hk] = 0
        e = (z[s]-g)[hk & land[s]]; print("ours-DTM in HK: median %.2f, p10 %.2f, p90 %.2f" % tuple(np.percentile(e, [50, 10, 90])))
        z[s] = z[s]*(1-f)+np.where(hk, g, 0)*f; q[s][f > .5] = 0
    ok = land & ~rec & ~nd.binary_dilation(water, iterations=1)
    if hk5: ok[s] |= (f > .5) & land[s]
    thin = land & ~rec & ~nd.binary_dilation(ok, iterations=2); ok |= thin; out = np.lib.format.open_memmap(RAW+"/land_c30.npy", "w+", "f4", (H, W))
    def one(a, b, r, e):
        x = fill(np.where(ok[a:b], z[a:b], 0), ok[a:b], (1.2, 2.5, 5, 12, 35)); k = rec[a:b]; x = np.where(k, np.clip(G(x, 4), 3.5, 6), x); out[r:e] = np.maximum(x, .25)[r-a:e-a]
    chunked(one, 110, 1000); out.flush(); np.save(RAW+"/q30.npy", q); print("land field", flush=True)
def fields2():
    kind = read(RAW+"/waterkind_10.tif")[1::3, 1::3].copy(); cop = copm(); q = np.load(RAW+"/q30.npy")
    riv = kind == 2; lvl = np.lib.format.open_memmap(RAW+"/riverlevel_c30.npy", "w+", "f4", (H, W))
    def two(a, b, r, e):
        k = riv[a:b]; v = np.where(k, np.clip(cop[a:b], 0, None), 0).astype("f4"); o = None
        for sg in (12, 40): m, d = nconv(v, k.astype("f4"), sg); o = m if o is None else np.where(d0 > .004, o, m); d0 = d if sg == 12 else d0
        o = G(o, 3); lvl[r:e] = (o*ss(o, 1., 3.))[r-a:e-a]
    chunked(two, 125, 1000); lvl.flush(); tidal = (kind == 1) | (riv & (lvl < .15)); print("levels; tidal km2", tidal.sum()*9e-4, flush=True); del lvl, cop
    b, sup = bathy(np.where(tidal, kind, 0)); o = np.load(RAW+"/osm_river_depth.npy", mmap_mode="r"); k = (o > 0) & (kind == 2)
    def three(a, e_, r, e):
        kk = k[a:e_]; m, d = nconv(np.where(kk, o[a:e_], 0).astype("f4"), kk.astype("f4"), 10); w_ = np.clip(d*4, 0, 1)*np.clip(1-sup[a:e_]*2, 0, 1); x = b[a:e_]*(1-w_)-m*w_; new[r:e] = np.minimum(x, -.6)[r-a:e-a]
    new = np.lib.format.open_memmap(RAW+"/bed_c30.npy", "w+", "f4", (H, W)); chunked(three, 40, 1000); q[tidal] = np.where(sup[tidal] > .5, 4, np.where(o[tidal] > 0, 5, 6)); np.save(RAW+"/q30.npy", q); np.save(RAW+"/tidal30.npy", tidal)
def still_levels():
    """One water level per mapped standing-water polygon (median of the hydro-flattened surface model, or just below the bank for tiny ponds)."""
    import s2_water, shapely; from rasterio.features import rasterize
    g, k = s2_water.load(); I = np.nonzero((k >= 3) & (shapely.area(g) > 50))[0]; g = g[I]; I = I[np.argsort(-shapely.area(g))]; g, k = s2_water.load(); g = g[I]; lab = rasterize(((q, i+1) for i, q in enumerate(g)), out_shape=(H, W), transform=T, dtype="i4")
    cop = copm(); land = np.load(RAW+"/land_c30.npy", mmap_mode="r"); m = lab > 0; o = np.argsort(lab[m], kind="stable"); L = lab[m][o]; v = cop[m][o]; st = np.r_[0, np.nonzero(np.diff(L))[0]+1, len(L)]; lev = np.full(len(g)+1, np.nan)
    for a, b in zip(st[:-1], st[1:]): lev[L[a]] = np.percentile(v[a:b], 40) if b-a >= 6 else np.nan
    p = shapely.get_coordinates(shapely.point_on_surface(g)); r = np.clip(((Y1-p[:, 1])/30).astype(int), 0, H-1); c = np.clip(((p[:, 0]-X0)/30).astype(int), 0, W-1); bank = np.asarray(land[r, c]); x = lev[1:]; x = np.where(np.isnan(x), bank-.6, np.minimum(x, bank+3)); x = np.maximum(x, .1)
    return g, x.astype("f4")
def up(a, res, r, n, c, m, order=3, x0=X0, y1=Y1):
    """Sample a 30 m field on rows r..r+n, cols c..c+m of a grid of spacing res with origin x0,y1."""
    y = (Y1-(y1-(np.arange(r, r+n)+.5)*res))/30-.5; x = (x0+(np.arange(c, c+m)+.5)*res-X0)/30-.5; a0, a1 = max(0, int(y[0])-4), min(H, int(y[-1])+6); b0, b1 = max(0, int(x[0])-4), min(W, int(x[-1])+6)
    s = np.asarray(a[a0:a1, b0:b1], "f4"); from scipy.interpolate import RectBivariateSpline as R
    return R(np.arange(a0, a1), np.arange(b0, b1), s, kx=order, ky=order)(np.clip(y, a0, a1-1), np.clip(x, b0, b1-1)).astype("f4")
BW = 3.8                                                 # crest of breakwaters without surveyed level, m msl (typical stone breakwater, estimated)
def bwmask(t, n, m, _c=[]):
    import s2_water, shapely; from rasterio.features import rasterize
    if not _c: g = s2_water.breakwaters(); _c += [g, shapely.STRtree(g)]
    i = _c[1].query(shapely.box(t.c, t.f-n*t.a, t.c+m*t.a, t.f)); return rasterize(((_c[0][j], 1) for j in i), out_shape=(n, m), transform=t, dtype="u1") > 0 if len(i) else np.zeros((n, m), bool)
def merge(kind, land, bed, lev, still, res, hk=None, ease=150, town=None):
    """kind/still at target resolution; bed eases to -0.6 m at the shoreline over `ease` m (deep quays in Hong Kong: 70 m)."""
    d = nd.distance_transform_edt(kind > 0)*res; t = ss(d, 0, ease); g = land if hk is None else np.where(np.isfinite(hk), hk, land)
    n = kind == 2                                        # catchwaters and brooks on slopes: too narrow for the 30 m level field, keep them 1 m below their banks
    if n.any(): n &= ~nd.maximum_filter(d >= 15, int(60/res) | 1) & (g > lev+3); lev = np.where(n, g-1, lev)
    # the 30 m model smears hillsides onto shore roads: on built-up shores (`town` 0..1) at most 3 m above the water at its edge, then no steeper than 45 degrees; fades out 50-100 m from the water; larger misfits (natural cliffs, offset coast) stay
    big = (kind > 0) & ~n
    if town is not None and big.any() and not big.all():
        e, (i, j) = nd.distance_transform_edt(~big, return_indices=True); l = np.where(kind >= 3, still, np.where((kind == 1) | (lev < .15), 0, lev)); cap = l[i, j]+3+np.maximum(e*res-15, 0); x = np.where(kind == 0, np.maximum(g-cap, 0), 0); g = g-x*town*(1-ss(e*res, 50, 100))*(1-ss(x, 25, 40))
    wet = np.where(kind >= 3, still, np.where((kind == 1) | (lev < .15), -.6*(1-t)+bed*t, lev)); return np.where(kind > 0, wet, np.maximum(g, .25)).astype("f4")
def grids():
    from rasterio.features import rasterize; from rasterio.windows import Window; import shapely
    g, x = still_levels(); print(len(g), "levels", flush=True); F = [np.load(RAW+f"/{n}_c30.npy", mmap_mode="r") for n in ("land", "bed", "riverlevel")]; tree = shapely.STRtree(g)
    def still(t, n, m):
        b = shapely.box(t.c, t.f-n*t.a, t.c+m*t.a, t.f); i = np.sort(tree.query(b)); return rasterize(((g[j], float(x[j])) for j in i), out_shape=(n, m), transform=t, dtype="f4") if len(i) else np.zeros((n, m), "f4")
    def town(a, n):                                      # share of built-up land within ~60 m, no official ground
        i, j = a//3, (a+n+2)//3; f = ss(nd.uniform_filter(np.asarray(B[max(i-2, 0):j+2]).astype("f4")/200, 5)[i-max(i-2, 0):][:j-i], .10, .30)*(np.asarray(q[i:j]) != 0); return f.repeat(3, 0).repeat(3, 1)[a%3:a%3+n, :W*3].astype("f4")
    # 10 m full extent
    w, h, _ = grid(10); K = rasterio.open(RAW+"/waterkind_10.tif"); tmp = DER+"/dem_10.tif.tmp.tif"; P = 24; q = np.load(RAW+"/q30.npy", mmap_mode="r"); B = np.load(RAW+"/fbuilt30.npy", mmap_mode="r"); out30 = np.empty((H, W), "f4")
    with rasterio.open(tmp, "w", **profile(10, "float32")) as d:
        for r in range(0, h, 510):
            n = min(510, h-r); a, b = max(0, r-P), min(h, r+n+P); k = K.read(1, window=Window(0, a, w, b-a)); t = from_origin(X0, Y1-a*10, 10, 10)
            z = merge(k, *[up(f, 10, a, b-a, 0, w) for f in F], still(t, b-a, w), 10, town=town(a, b-a)); bw = bwmask(t, b-a, w); z = np.where(bw & (z < BW-.6), BW, z)[r-a:r-a+n]; z = np.round(z*64)/64; d.write(z, 1, window=Window(0, r, w, n)); out30[r//3:(r+n)//3] = z[1::3, 1::3]; print(r, flush=True)
        d.update_tags(units="m above mean sea level", note="crisp 10 m shoreline, terrain detail 30 m, see docs/terrain.md")
    os.replace(tmp, DER+"/dem_10.tif"); write(DER+"/dem_30.tif", out30, 30, tags={"units": "m above mean sea level", "status": "refined"})
    write(DER+"/dem_q_30.tif", np.load(RAW+"/q30.npy"), 30, tags={"legend": "0 HK ground 5 m; 1 surface model/hydro level; 2 de-biased built-up ground; 3 recent reclamation (estimated level); 4 GEBCO interpolated; 5 mapped river depth; 6 placeholder depth"})
def hk5():
    import s2_water, shapely; from rasterio.features import rasterize; from rasterio.windows import Window
    g, k = s2_water.load(); gs, x = still_levels(); F = [np.load(RAW+f"/{n}_c30.npy", mmap_mode="r") for n in ("land", "bed", "riverlevel")]
    with rasterio.open(RAW+"/hk5_clean.tif") as s: t = s.transform; h, w = s.shape; p = s.profile
    box = shapely.box(t.c, t.f-h*5, t.c+w*5, t.f); I = np.nonzero(shapely.intersects(g, box))[0]; ar = shapely.area(g[I]); I = I[np.lexsort((-ar, -k[I]))]; J = np.nonzero(shapely.intersects(gs, box))[0]
    wk = rasterize(((g[i], int(k[i])) for i in I), out_shape=(h, w), transform=t, dtype="u1"); st = rasterize(((gs[i], float(x[i])) for i in J), out_shape=(h, w), transform=t, dtype="f4"); p.update(nodata=None); bw = bwmask(t, h, w); wk[bw] = 0
    # official data stops at the boundary: ease over 60 m
    with rasterio.open(RAW+"/hk5_clean.tif") as s, rasterio.open(DER+"/dem_hk5.tif.tmp.tif", "w", **p) as d:
        for r in range(0, h, 900):
            n = min(900, h-r); a, b = max(0, r-45), min(h, r+n+45); hk = s.read(1, window=Window(0, a, w, b-a)); hk = np.where(hk < .3, np.nan, hk); L = [up(f, 5, a, b-a, 0, w, x0=t.c, y1=t.f) for f in F]; K = wk[a:b]
            m = np.isfinite(hk); other = ~m & (K == 0); f = np.clip(nd.distance_transform_edt(~other)/12, 0, 1).astype("f4") if other.any() else 1.; hk = np.where(m, np.nan_to_num(hk)*f+L[0]*(1-f), np.nan)
            z = merge(K, *L, st[a:b], 5, hk, 70); z = np.where(bw[a:b] & (z < BW-.6), BW, z); d.write(z[r-a:r-a+n], 1, window=Window(0, r, w, n))
        d.update_tags(units="m above mean sea level")
    os.replace(DER+"/dem_hk5.tif.tmp.tif", DER+"/dem_hk5.tif")
STEPS = ["decks30", "base", "ground", "hkclean", "fields", "fields2", "grids", "hk5"]
if __name__ == "__main__":
    # `--run STEP` executes one step in this process and never spawns anything; the driver form `s8_dem.py [STEP ...]` starts one child per step.
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "--run" and a[1] in STEPS: globals()[a[1]](); print(a[1], "done", flush=True)
    else:
        import subprocess, time
        if any(x not in STEPS for x in a): raise SystemExit(f"unknown step in {a}; steps: {STEPS}")
        for f in a or STEPS:
            for k in range(3):                           # at most two retries when the shared machine ran out of memory
                c = subprocess.run([sys.executable, os.path.abspath(__file__), "--run", f]).returncode
                if c != -9: break
                print(f, "killed", flush=True); time.sleep(45)
            if c: raise SystemExit(f"step {f} failed: {c}")
