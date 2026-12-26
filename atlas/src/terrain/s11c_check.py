"""s11c_check.py [names]: data/staging_edge against data/derived: header, old cells identical, step across the old edge compared with ordinary neighbours beside it."""
import sys
from grid import *
from rasterio.windows import Window
OUT = A+"/data/staging_edge"
for n in sys.argv[1:] or ["land_mask_10", "landcover_10", "dem_10", "dem_30", "dem_q_30", "canopy_4", "albedo_10"]:
    with rasterio.open(f"{DER}/{n}.tif") as o, rasterio.open(f"{OUT}/{n}.tif") as s:
        r = o.res[0]; c0, h0, w = round(8520/r), o.height, o.width; assert (s.bounds.left, s.bounds.bottom, s.bounds.right, s.bounds.top) == (-158520, -135540, 135000, 120000) and s.res == o.res
        assert (s.dtypes, s.count, s.crs, s.compression, s.block_shapes, s.interleaving, s.nodata) == (o.dtypes, o.count, o.crs, o.compression, o.block_shapes, o.interleaving, o.nodata) and {k: v for k, v in s.tags().items()} == {k: v for k, v in o.tags().items()}; bad = 0
        for a in range(0, h0, 1024): m = min(1024, h0-a); bad += int((o.read(window=Window(0, a, w, m)) != s.read(window=Window(c0, a, w, m))).sum())
        print(f"{n}: {s.width} x {s.height}, old cells that differ: {bad}", flush=True); assert bad == 0
        if n in ("landcover_10", "land_mask_10", "dem_q_30", "canopy_4"):
            for nm, v in (("west", s.read(1, window=Window(c0-6, 0, 12, h0))), ("south", s.read(1, window=Window(c0, h0-6, w, 12)).T)): print("  ", nm, "share of cells with another class than the neighbour, steps", (v[:, 1:] != v[:, :-1]).mean(0).round(4).tolist(), "(old edge = 6th)")
            continue
        L = s if n == "land_mask_10" else rasterio.open(f"{OUT}/dem_30.tif" if r == 30 else f"{OUT}/land_mask_10.tif")
        for nm, win, tr in (("west", Window(c0-6, 0, 12, h0), 0), ("south", Window(c0, h0-6, w, 12), 1)):
            m = L.read(1, window=win); m = (m > 0) if r < 30 else (m > .2); m = m.T if tr else m
            for b in range(s.count):
                v = s.read(b+1, window=win).astype("f4"); v = v.T if tr else v; d = np.abs(np.diff(v, axis=1))
                for q, k in (("land", m[:, :-1] & m[:, 1:]), ("water", ~m[:, :-1] & ~m[:, 1:])):
                    if k[:, 5].sum() > 50: f = lambda i: [round(float(x), 2) for x in np.percentile(d[:, i][k[:, i]], (50, 95, 99))]+[round(float(np.diff(v, axis=1)[:, i][k[:, i]].mean()), 3)]; print("  ", nm, "band", b+1, q, "median/95/99 %/mean signed: 30 m outside", f(1), "edge", f(5), "30 m inside", f(9))
