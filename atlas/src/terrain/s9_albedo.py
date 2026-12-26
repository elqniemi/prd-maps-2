"""albedo_10.tif: median of three dry-season Sentinel-2 L3 quarters, seams removed by gradient-domain balancing at 320 m, water smoothed.
usage: s9_albedo.py balance | render"""
from s3_s2 import *
from scipy import ndimage as nd
import pickle
QS = ["2025/Q4", "2024/Q4", "2023/Q4"]; BA = ("B04", "B03", "B02"); LR = 320
gw, gh, gt = int(np.ceil((X1-X0)/LR)), int((Y1-Y0)/LR), from_origin(X0, Y1, LR, LR)
def balance():
    import scipy.sparse as sp; from scipy.sparse.linalg import cg
    lo = {}
    for q in QS:
        for n in TILES:
            for i, b in enumerate(BA):
                try: s = rasterio.open(f"{B}{q}/{n}_0_0/{b}.tif", OVERVIEW_LEVEL=4)
                except rasterio.errors.RasterioIOError: print("missing", q, n); break
                with s, WarpedVRT(s, crs=CRS, transform=gt, width=gw, height=gh, resampling=Resampling.bilinear, src_nodata=-32768, nodata=-32768) as v: a = v.read(1).astype("f4")
                a[a < -30000] = np.nan
                if i == 0 and not np.isfinite(a).any(): break
                lo.setdefault((q, n), []).append(np.log(np.clip(a, 60, None)))
        print(q, len(lo), flush=True)
    lo = {k: np.stack(v) for k, v in lo.items() if len(v) == 3}; names = sorted({k[1] for k in lo})
    med = {n: np.nanmedian(np.stack([lo[q, n] for q in QS if (q, n) in lo]), 0) for n in names}
    N = gw*gh; idx = np.arange(N).reshape(gh, gw); target = np.zeros((3, gh, gw), "f4")
    for b in range(3):
        cnt = sum(np.isfinite(med[n][b]) for n in names); base = np.nansum(np.stack([med[n][b] for n in names]), 0)/np.maximum(cnt, 1); base[cnt == 0] = np.median(base[cnt > 0])
        rows = []; rhs = np.zeros(N); D = np.zeros(N)
        for ax in (0, 1):
            s1, s2 = (np.s_[1:, :], np.s_[:-1, :]) if ax == 0 else (np.s_[:, 1:], np.s_[:, :-1])
            g = np.stack([med[n][b][s1]-med[n][b][s2] for n in names]); c = np.isfinite(g).sum(0); g = np.where(c > 0, np.nansum(g, 0)/np.maximum(c, 1), 0); w = np.where(c > 0, 1., .2)
            i, j = idx[s1].ravel(), idx[s2].ravel(); w = w.ravel(); g = g.ravel()
            rows.append(sp.coo_matrix((-w, (i, j)), (N, N))); np.add.at(D, i, w); np.add.at(D, j, w); np.add.at(rhs, i, w*g); np.add.at(rhs, j, -w*g)
        A_ = sum(rows); lam = (LR/70000)**2; A_ = (A_+A_.T+sp.diags(D+lam)).tocsr(); x, info = cg(A_, rhs+lam*base.ravel(), x0=base.ravel(), rtol=1e-6, maxiter=3000, M=sp.diags(1/(D+lam))); print("band", b, "cg", info, flush=True)
        target[b] = x.reshape(gh, gw)
    cor = {}
    for k, v in lo.items():
        c = np.zeros((3, gh, gw), "f4")
        for b in range(3):
            d = target[b]-v[b]; ok = np.isfinite(d); d = np.where(ok, np.clip(d, -1, 1), 0); w = nd.gaussian_filter(ok.astype("f4"), 9); c[b] = nd.gaussian_filter(d, 9)/np.maximum(w, 1e-3)
        cor[k] = np.clip(c, -.7, .7)
    pickle.dump(cor, open(RAW+"/s2_balance.pkl", "wb")); np.save(RAW+"/s2_target.npy", target)
class Bal(Quarter):
    """Quarter whose tiles carry the balancing gain and feather by true distance to missing data."""
    def __init__(s, q, cor, **k):
        super().__init__(q, 10, BA, **k); s.q, s.cor = q, {**{(q, n): np.zeros((3, gh, gw), "f4") for n, *_ in s.t}, **cor}; s.w = {}      # a tile with too little data for a gain keeps its values
        for n, *_ in s.t:
            with rasterio.open(f"{B}{q}/{n}_0_0/B04.tif", OVERVIEW_LEVEL=4) as d, WarpedVRT(d, crs=CRS, transform=gt, width=gw, height=gh, resampling=Resampling.nearest, src_nodata=-32768, nodata=-32768) as v: m = v.read(1) > -30000
            s.w[n] = np.clip(nd.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]/25, .002, 1).astype("f4")
    def read(s, r0, r1, c0, c1):
        H, W_ = r1-r0, c1-c0; acc = np.zeros((3, H, W_), "f4"); ws = np.zeros((H, W_), "f4"); bx = (X0+c0*10, Y1-r1*10, X0+c1*10, Y1-r0*10)
        for n, v, b, crs, sb in s.t:
            i0, i1 = max(c0, int((b[0]-X0)/10)), min(c1, int((b[2]-X0)/10)+1); j0, j1 = max(r0, int((Y1-b[3])/10)), min(r1, int((Y1-b[1])/10)+1)
            if i1-i0 < 2 or j1-j0 < 2: continue
            y = (np.arange(j0, j1)+.5)*10/LR-.5; x = (np.arange(i0, i1)+.5)*10/LR-.5
            def up(a):
                r_ = nd.map_coordinates(a, np.meshgrid(y[::16].tolist()+[y[-1]], x[::16].tolist()+[x[-1]], indexing="ij"), order=1, mode="nearest")
                yi = np.interp(np.arange(len(y)), np.r_[np.arange(0, len(y), 16), len(y)-1], np.arange(r_.shape[0])); xi = np.interp(np.arange(len(x)), np.r_[np.arange(0, len(x), 16), len(x)-1], np.arange(r_.shape[1]))
                y0 = np.minimum(yi.astype(int), r_.shape[0]-2); x0 = np.minimum(xi.astype(int), r_.shape[1]-2); fy = (yi-y0)[:, None].astype("f4"); fx = (xi-x0)[None].astype("f4"); r_ = r_.astype("f4")
                R0 = r_[y0]*(1-fy)+r_[y0+1]*fy; return R0[:, x0]*(1-fx)+R0[:, x0+1]*fx
            wt = up(s.w[n]); a = np.stack([q.read(1, window=Window(i0, j0, i1-i0, j1-j0)) for q in v]).astype("f4"); ok = (a > -30000).all(0)
            if not ok.any(): continue
            wt = wt*ok; sl = np.s_[j0-r0:j1-r0, i0-c0:i1-c0]
            for k in range(3): acc[k][sl] += np.where(ok, a[k], 0)*np.exp(up(s.cor[s.q, n][k]))*wt
            ws[sl] += wt
        with np.errstate(all="ignore"): return np.where(ws > 0, acc/ws, np.nan)
def water():
    """Smooth water colour at 160 m from the balanced target + 40 m data of the clearest quarter."""
    a = np.load(RAW+"/s2_2024Q4_40.npy", mmap_mode="r"); f = 4; h, w = a.shape[1]//f, a.shape[2]//f
    m = read(RAW+"/waterkind_10.tif")[8::16, 8::16][:h, :w] > 0; core = nd.binary_erosion(m) ; out = np.zeros((3, h, w), "f4")
    d = nd.distance_transform_edt(m)*160; t = np.clip((d-500)/4000, 0, 1).astype("f4")
    for b in range(3):
        v = np.median(np.asarray(a[b, :h*f, :w*f]).reshape(h, f, w, f).transpose(0, 2, 1, 3).reshape(h, w, -1), -1).astype("f4")
        base = np.exp(np.load(RAW+"/s2_target.npy", mmap_mode="r")[b]); v2 = nd.zoom(base, 2, order=1)[:h, :w]; v2 = np.pad(v2, ((0, h-v2.shape[0]), (0, w-v2.shape[1])), mode="edge")
        # keep detail of the clear quarter, low frequencies of the balanced mosaic
        M = core & (v > 0); W_ = M.astype("f4"); g = lambda x, s: nd.gaussian_filter(np.where(M, x, 0), s)/np.maximum(nd.gaussian_filter(W_, s), 1e-4)
        v *= np.clip(g(v2, 30)/np.maximum(g(v, 30), 1), .7, 1.4); out[b] = g(v, 1.2)*(1-t)+g(v, 7)*t; bad = nd.gaussian_filter(W_, 1.2) < .02; out[b][bad] = np.nan
    return out, m
def render():
    cor = pickle.load(open(RAW+"/s2_balance.pkl", "rb")); Q = [Bal(q, cor) for q in QS]; w, h, _ = grid(10); S = 512; wat, _m = water(); fb = [np.where(np.isfinite(x), x, np.nanmedian(x)) for x in wat]
    kind = rasterio.open(RAW+"/waterkind_10.tif"); out = Strips("alb", 10, 3, S)
    if True:
        for r in out.todo():
            n = min(S, h-r); row = np.empty((3, n, w), "f4")
            for c in range(0, w, 4750):
                c1 = min(w, c+4750); st = np.stack([q.read(r, r+n, c, c1) for q in Q]); s0 = np.isnan(st[:, 0]).sum(0)
                for k in range(3):
                    a, b_, e = st[0, k], st[1, k], st[2, k]; md = np.maximum(np.minimum(a, b_), np.minimum(np.maximum(a, b_), e)); row[k, :, c:c1] = np.where(s0 > 0, np.nanmedian(st[:, k], 0) if (s0 > 0).any() else md, md)
            km = kind.read(1, window=Window(0, r, w, n)) > 0; soft = nd.uniform_filter(km.astype("f4"), 3)
            y = (np.arange(r, r+n)+.5)/16-.5; x = (np.arange(w)+.5)/16-.5
            for k in range(3):
                a = fb[k]; y0 = np.clip(np.floor(y).astype(int), 0, a.shape[0]-2); x0 = np.clip(np.floor(x).astype(int), 0, a.shape[1]-2); fy = np.clip(y-y0, 0, 1)[:, None].astype("f4"); fx = np.clip(x-x0, 0, 1)[None].astype("f4")
                R0 = a[y0]*(1-fy)+a[y0+1]*fy; u = R0[:, x0]*(1-fx)+R0[:, x0+1]*fx; big = np.where(soft > 0, soft, 0); row[k] = np.nan_to_num(row[k], nan=600)*(1-big)+u*big
            out.put(r, (tone2(row/1e4)*255+.5).astype("u1"))
    out.finish(DER+"/albedo_10.tif", dict(source="Contains modified Copernicus Sentinel data 2023-2025"))
def fillnear(x, bad, p=6):
    """Fill cells by distance-weighted colour of the nearest water cells with an estimate."""
    x = np.where(bad, 0, x).astype("f4"); w = (~bad).astype("f4"); o = x.copy(); todo = bad.copy()
    for s in (1.5, 3, 6, 12, 25, 60):
        W = nd.gaussian_filter(w, s, truncate=3); k = todo & (W > .01); o[k] = nd.gaussian_filter(x, s, truncate=3)[k]/W[k]; todo &= ~k
    if todo.any(): i = nd.distance_transform_edt(todo, return_distances=False, return_indices=True); o = np.where(todo, nd.gaussian_filter(o, 3)[tuple(i)], o)
    return o
def ease_x(y):
    """x of the two brightness seams inside the source tiles: constant easting in UTM zone 49."""
    from pyproj import Transformer
    f, g = Transformer.from_crs(PRDTM, 32649, always_xy=True), Transformer.from_crs(32649, PRDTM, always_xy=True); out = []
    for pts in SEAMS:
        E = np.median(f.transform(*np.array(pts, float).T)[0]); yy = np.array([-120000., -60000, 0, 60000, 120000]); n = f.transform(np.full(5, pts[0][0]), yy)[1]; a, b = g.transform(np.full(5, E), n); out.append(np.interp(y, b, a))
    return out
SEAMS = [[(34787, 118000), (34655, 110000), (34513, 102000), (34401, 94000), (33875, 70000), (33793, 62000), (33611, 54000), (33499, 46000), (33277, 38000)], [(-65100, 118000), (-65240, 112000), (-65320, 106000)]]
LUT0 = np.linspace(0, 1, 4097)
def inv(u):
    """display value 0..1 -> reflectance (inverse of tone2)."""
    y = LUT0*1.; c = np.maximum.accumulate(np.clip(y+.10*(y-.42)*(1-np.abs(2*y-1)), 0, 1)); y = np.interp(u, c, y); l = .3*y[0]+.59*y[1]+.11*y[2]; y = np.clip(l+(y-l)/1.18, 0, 1)
    g = np.linspace(0, 1.2, 8001); return np.interp(y, tone(g), g).astype("f4")
def fix():
    """Local corrections after render: seams inside the source tiles, blue cast of shaded forest, colour of small waters."""
    src = rasterio.open(DER+"/albedo_10.tif"); kind = rasterio.open(RAW+"/waterkind_10.tif"); w, h, _ = grid(10); S = 512; out = Strips("albfix", 10, 3, S)
    if not len(out.todo()): return
    wat, _m = water(); old = [np.where(np.isfinite(x), x, np.nanmedian(x)) for x in wat]; bad = ~np.isfinite(wat[0]); new = [fillnear(np.nan_to_num(x), bad) for x in wat]
    # step per seam and band along y, blocks of 4 km, forest and fields only
    yb = np.arange(-20000, 119000, 4000.); st = []
    seams = X1 > 135000-1 and Y1-Y0 > 200000            # the seams lie far from the edge strips
    for i in range(2 if seams else 0):
        r = []
        for y in yb:
            xs = ease_x(y+np.arange(195, -205, -10.)); a = inv(src.read(window=Window(int((xs[i][20]-X0)/10)-60, int((Y1-y)/10)-200, 120, 400))/255.); k = kind.read(1, window=Window(int((xs[i][20]-X0)/10)-60, int((Y1-y)/10)-200, 120, 400)) == 0
            yy = y+np.arange(1995, -2005, -10.); d = (X0+(int((xs[i][20]-X0)/10)-60+np.arange(120)+.5)*10)[None]-ease_x(yy)[i][:, None]; k &= a.max(0) < .12
            m0, m1 = k & (d < -40) & (d > -300), k & (d > 40) & (d < 300); r.append([np.median(b[m1])-np.median(b[m0]) if min(m0.sum(), m1.sum()) > 1500 else np.nan for b in a])
        r = np.array(r); lim = yb > (36000 if i == 0 else 99000); print("seam", i, "step*1e4 median", np.round(np.nanmedian(r[lim], 0)*1e4), flush=True)
        f = np.where(lim[:, None], r, np.nan); f = nd.median_filter(np.where(np.isfinite(f), f, np.nanmedian(f, 0)), (5, 1)); f = nd.gaussian_filter1d(f, 1, axis=0)
        if i == 1: f *= np.clip((yb-90000)/8000, 0, 1)[:, None]
        st.append(f)
    for r in out.todo():
        n = min(S, h-r); u8 = src.read(window=Window(0, r, w, n)); y = Y1-(np.arange(r, r+n)+.5)*10; res = np.empty_like(u8); km = kind.read(1, window=Window(0, max(r-1, 0), w, min(n+2, h-max(r-1, 0)))) > 0; soft = nd.uniform_filter(km.astype("f4"), 3)[(1 if r else 0):][:n]; X = X0+(np.arange(w)+.5)*10
        for c in range(0, w, 4750):
            sl = np.s_[c:c+4750]; a = inv(u8[:, :, sl]/255.); t0 = tone2(a); s = soft[:, sl]; b = a.copy()
            for i, xs in enumerate(ease_x(y) if seams else ()):
                d = X[None, sl]-xs[:, None]
                if np.abs(d).min() > 60000: continue
                g = np.clip(d/40, -1, 1)*.5*np.exp(-np.abs(d)/16000)*(1-s)
                for k in range(3): b[k] -= (g*np.interp(y, yb, st[i][:, k])[:, None]).astype("f4")
            b = np.maximum(b, .0085); G = b[1]; ex = np.maximum(b[2]-.60*G, 0); v = np.clip((G-b[0])/np.maximum(G, .005)/.22, 0, 1)*(1-s); b[2] -= .75*ex*v; b[0] += .10*ex*v
            if s.any():
                yy = np.clip((np.arange(r, r+n)+.5)/16-.5, 0, new[0].shape[0]-1); xx = np.clip((np.arange(c, min(w, c+4750))+.5)/16-.5, 0, new[0].shape[1]-1); y0 = np.minimum(yy.astype(int), new[0].shape[0]-2); x0 = np.minimum(xx.astype(int), new[0].shape[1]-2); fy = (yy-y0)[:, None]; fx = (xx-x0)[None]
                for k in range(3):
                    q = new[k]-old[k]; R0 = q[y0]*(1-fy)+q[y0+1]*fy; b[k] += (s*(R0[:, x0]*(1-fx)+R0[:, x0+1]*fx)/1e4).astype("f4")
            res[:, :, sl] = np.clip(u8[:, :, sl]+(tone2(np.maximum(b, 0))-t0)*255+.5, 0, 255).astype("u1")
        out.put(r, res)
    out.finish(DER+"/albedo_10.tif", dict(source="Contains modified Copernicus Sentinel data 2023-2025", fixed="1"))
def tone2(x):
    y = tone(x); l = .3*y[0]+.59*y[1]+.11*y[2]; y = l+(y-l)*1.18; return np.clip(y+.10*(y-.42)*(1-np.abs(2*np.clip(y, 0, 1)-1)), 0, 1)
if __name__ == "__main__": globals()[sys.argv[1]]()
