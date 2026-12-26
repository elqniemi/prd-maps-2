"""s11b_merge.py WORKDIR heights|colour: joins the edge strips of s11_edge.py to the finished rasters -> data/staging_edge (origin -158520, 120000).
Old cells are copied unchanged. New cells take the strip value plus the difference old minus strip found at the old edge, which fades out with distance."""
import sys, os
from grid import *
from scipy import ndimage as nd
from rasterio.windows import Window
OUT = A+"/data/staging_edge"; NX, NY = -158520., -135540.
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def src(wd, n, name):
    with rasterio.open(f"{wd}/{n}/{name}") as d: return d.read()
def put(name, res, W_, S_):
    """W_: [bands, all rows of the new raster, new columns]; S_: [bands, new rows, old columns]."""
    os.makedirs(OUT, exist_ok=True); c0, h0 = round((X0-NX)/res), round((Y1-Y0)/res); w, h = round((X1-NX)/res), round((Y1-NY)/res); t = f"{OUT}/{name}.tmp.tif"
    with rasterio.open(DER+"/"+name) as o:
        p = profile(res, o.dtypes[0], o.count, o.nodata); p.update(width=w, height=h, transform=from_origin(NX, Y1, res, res))
        with rasterio.open(t, "w", **p) as d:
            for r in range(0, h, 512):
                n = min(512, h-r); a = np.empty((o.count, n, w), o.dtypes[0]); a[:, :, :c0] = W_[:, r:r+n]; m = max(0, min(n, h0-r))
                if m: a[:, :m, c0:] = o.read(window=Window(0, r, w-c0, m))
                if m < n: a[:, m:, c0:] = S_[:, r+m-h0:r+n-h0]
                d.write(a, window=Window(0, r, w, n))
            d.update_tags(**{k: v for k, v in o.tags().items() if k != "AREA_OR_POINT"})
    os.replace(t, f"{OUT}/{name}"); print(name, w, h, os.path.getsize(f"{OUT}/{name}"), flush=True)
def cut(w, s, res, blend):
    """New cells of both strips; around the corner they are blended by direction (numbers; pure west strip along the west half, pure south strip along the south half) or switched (classes). The south strip starts 6 km north of the old edge."""
    c0, h0, ms, m = round((X0-NX)/res), round((Y1-Y0)/res), round(6000/res), w.shape[2]; x = (np.arange(m)-c0+.5)*res; y = (np.arange(w.shape[1]-h0)+.5)*res; f = ss(np.degrees(np.arctan2(y[:, None], -x[None])), 0, 105).astype("f4"); f = f if blend else f > .5
    a, b = w[:, h0:], s[:, ms:, :m]; j = a*(1-f)+b*f if blend else np.where(f, b, a); W_ = w[:, :, :c0].copy(); W_[:, h0:] = j[:, :, :c0]; S_ = s[:, ms:, c0:].copy(); S_[:, :, :m-c0] = j[:, :, c0:]; return W_, S_
def split(e, kd):
    """edge differences of land and of flowing or sea water, in parts that fade in 3 km (water, smoothed over 1 km), 300 m or 600 m (smoothed over 100 m) and 60 m (the rest)."""
    def sm(x, q, sg): v = nd.gaussian_filter1d(q.astype("f4"), sg); return nd.gaussian_filter1d(np.where(q, x, 0), sg)/np.maximum(v, 1e-3)*np.minimum(1, v*20)
    for q, S in (((kd == 1) | (kd == 2), ((100., 3000.), (10., 300.))), (kd == 0, ((10., 600.),))):
        r = np.where(q, e, 0); P = []
        for sg, L in S: a = sm(r, q, sg); r = np.where(q, r-a, 0); P.append((a, L))
        yield P+[(r, 60.)]
def add(z, kd, F, d):
    for P, q in zip(F, ((kd == 1) | (kd == 2), kd == 0)): z = np.where(q, z+sum(a[:, None]*(1-ss(d, 0, L)) for a, L in P), z)
    return z
def landcover(wd): classes(wd, (("landcover_10.tif", 10),))
def classes(wd, L=(("land_mask_10.tif", 10), ("canopy_4.tif", 4), ("dem_q_30.tif", 30), ("landcover_10.tif", 10))):
    for n, r in L: put(n, r, *cut(*(src(wd, k, "lc_b.tif" if n[:5] == "landc" else n) for k in "ws"), r, False))
def heights(wd):
    c0, h0, ms = 852, 24000, 600; k, ks = (src(wd, n, "waterkind_10.tif")[0] for n in "ws"); w, s = (src(wd, n, "dem_10.tif")[0] for n in "ws"); o = rasterio.open(DER+"/dem_10.tif")
    w0, s0 = w[:h0, c0].copy(), s[ms-1, c0:].copy(); ew = o.read(1, window=Window(0, 0, 1, h0))[:, 0]-w0; es = o.read(1, window=Window(0, h0-1, 28500, 1))[0]-s0
    for n, e, q in (("west", ew, k[:h0, c0]), ("south", es, ks[ms-1, c0:])): print("old minus strip at the edge,", n, "land", np.percentile(e[q == 0], (1, 5, 50, 95, 99)).round(2), "water", np.percentile(e[q > 0], (1, 5, 50, 95, 99)).round(2))
    def lakes(z, kd, oe, ke, d):
        """standing water across the edge, one surface at a time: up to 1 m difference it takes the level of its old part, a larger one is evened out within 300 m."""
        for l in np.unique(z[(kd[:, -1] >= 3) & (ke >= 3), -1]):
            lab, _ = nd.label((kd >= 3) & (np.abs(z-l) < .01)); t = np.where(ke >= 3, lab[:, -1], 0)
            for i in np.unique(t[t > 0]):
                e = float(np.median(oe[t == i]))-l; q = lab == i; z[q] = l+e if abs(e) <= 1 else (l+e*(1-ss(np.broadcast_to(d, q.shape), 0, 300)))[q]
                if abs(e) > .5: print("  standing water across the edge:", int(q.sum()), "cells, level", round(float(l), 2), "old part", round(float(l+e), 2))
    dw, ds = np.arange(c0, 0, -1)*10., np.arange(1, 1555)*10.; F, G = list(split(ew, k[:h0, c0])), list(split(es, ks[ms-1, c0:]))
    w[:h0, :c0] = add(w[:h0, :c0], k[:h0, :c0], F, dw); s[ms:, c0:] = add(s[ms:, c0:].T, ks[ms:, c0:].T, G, ds).T
    lakes(w[:h0, :c0], k[:h0, :c0], ew+w0, k[:h0, c0], dw); lakes(s[ms:, c0:][::-1].T, ks[ms:, c0:][::-1].T, es+s0, ks[ms-1, c0:], ds[::-1])
    r = np.hypot(dw[None], ds[:, None])                      # corner: carry the end values on
    for z, kk, H_, i in ((w[h0:, :c0], k[h0:, :c0], F, -1), (s[ms:, :c0], ks[ms:, :c0], G, 0)):
        for P, q in zip(H_, ((kk == 1) | (kk == 2), kk == 0)): z += np.where(q, sum(a[i]*(1-ss(r, 0, L)) for a, L in P[:-1]), 0).astype("f4")
    W_, S_ = cut(w[None], s[None], 10, True); kw, kt = cut(k[None], ks[None], 10, False)
    for z, kk in ((W_, kw), (S_, kt)): z[:] = np.where(kk == 0, np.maximum(z, .25), np.where(kk == 1, np.minimum(z, -.6), z)); z[:] = np.round(z*64)/64
    put("dem_10.tif", 10, W_.astype("f4"), S_.astype("f4")); put("dem_30.tif", 30, W_[:, 1::3, 1::3].astype("f4"), S_[:, 1::3, 1::3].astype("f4"))
def colour(wd):
    c0, h0, ms, f = 852, 24000, 600, 16; w, s = (src(wd, n, "albedo_10.tif").astype("f4") for n in "ws"); o = rasterio.open(DER+"/albedo_10.tif")
    def join(z, sl, win, nm):
        """difference old minus strip in the overlap, averaged to 160 m, smoothed over about 1 km and carried outwards."""
        old = o.read(window=win).astype("f4"); e = old-z[(slice(None),)+sl]; print(nm, "old minus strip 5/50/95 %", [np.percentile(x, (5, 50, 95)).round(1).tolist() for x in e]); h, m = z.shape[1:]; ph, pm = -h % f, -m % f
        q = lambda x: np.pad(x, ((0, ph), (0, pm))).reshape((h+ph)//f, f, (m+pm)//f, f).mean((1, 3)); full = np.zeros((h, m), "f4"); full[sl] = 1; v = q(full)
        for b in range(3):
            full[:] = 0; full[sl] = e[b]; g = q(full); r = np.zeros_like(g); todo = np.ones(g.shape, bool)
            for sg in (4, 12, 36, 120): n = nd.gaussian_filter(v, sg, truncate=3); i = todo & (n > .05); r[i] = nd.gaussian_filter(g, sg, truncate=3)[i]/n[i]; todo &= ~i
            r = nd.gaussian_filter(r, 2.)
            for a in range(0, h, 512): z[b, a:a+512] += nd.map_coordinates(r, np.meshgrid((np.arange(a, min(h, a+512))+.5)/f-.5, (np.arange(m)+.5)/f-.5, indexing="ij"), order=1, mode="nearest").astype("f4")
    join(w, np.s_[:h0, c0:], Window(0, 0, w.shape[2]-c0, h0), "west"); join(s, np.s_[:ms, c0:], Window(0, h0-ms, 28500, ms), "south")
    # water: what is left at the old edge itself
    k, ks = (src(wd, n, "waterkind_10.tif")[0] for n in "ws"); dw, ds = np.arange(c0, 0, -1)*10., np.arange(1, 1555)*10.; r = np.hypot(dw[None], ds[:, None])
    ow, os_ = o.read(window=Window(0, 0, 1, h0))[:, :, 0].astype("f4"), o.read(window=Window(0, h0-1, 28500, 1))[:, 0].astype("f4")
    def ponds(z, kd, e, ke, d):
        lab, _ = nd.label(kd >= 3); t = np.where(ke >= 3, lab[:, -1], 0); m = np.zeros(lab.max()+1, "f4")
        for i in np.unique(t[t > 0]): m[i] = np.median(e[t == i])
        z += m[lab]*(1-ss(d, 0, 1500)).astype("f4")
    for b in range(3):
        ew, es = ow[b]-w[b, :h0, c0], os_[b]-s[b, ms-1, c0:]; F, G = list(split(ew, k[:h0, c0]))[:1]+[[]], list(split(es, ks[ms-1, c0:]))[:1]+[[]]
        ponds(w[b, :h0, :c0], k[:h0, :c0], ew, k[:h0, c0], dw); ponds(s[b, ms:, c0:][::-1].T, ks[ms:, c0:][::-1].T, es, ks[ms-1, c0:], ds[::-1])
        w[b, :h0, :c0] = add(w[b, :h0, :c0], k[:h0, :c0], F, dw); s[b, ms:, c0:] = add(s[b, ms:, c0:].T, ks[ms:, c0:].T, G, ds).T
        for z, kk, P, i in ((w[b, h0:, :c0], k[h0:, :c0], F[0], -1), (s[b, ms:, :c0], ks[ms:, :c0], G[0], 0)): z += np.where((kk == 1) | (kk == 2), sum(a[i]*(1-ss(r, 0, L)) for a, L in P[:-1]), 0).astype("f4")
    put("albedo_10.tif", 10, *(np.clip(x+.5, 0, 255).astype("u1") for x in cut(w, s, 10, True)))
if __name__ == "__main__":
    for a in sys.argv[2:]: dict(classes=classes, landcover=landcover, heights=heights, colour=colour)[a](os.path.abspath(sys.argv[1]))
