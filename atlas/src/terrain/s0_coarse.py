"""Quick complete versions of all rasters (superseded in place by the refined steps)."""
from grid import *
from scipy import ndimage as nd
from s3_s2 import tone
WC = {10: 2, 20: 3, 30: 3, 40: 4, 50: 6, 60: 7, 70: 7, 80: 1, 90: 8, 95: 8, 100: 3}
def landcover():
    wc = read(RAW+"/wc2021_10.tif"); wk = read(RAW+"/waterkind_10.tif"); lut = np.zeros(256, "u1")
    for a, b in WC.items(): lut[a] = b
    lc = lut[wc]; lc[(lc == 0)] = 1; lc[(wk > 0)] = 1; lc[wk == 4] = 5
    write(DER+"/landcover_10.tif", lc, 10, nodata=0)
def dem():
    c = read(RAW+"/cop30_dsm.tif"); wk = read(RAW+"/waterkind_10.tif")
    w, h, t = grid(30); sea = nd.zoom((wk[1::3, 1::3] == 1).astype("u1"), 1, order=0)[:h, :w].astype(bool)
    g = np.load(RAW+"/gebco2026.npy").astype("f4")
    xs, ys = X0+(np.arange(w)+.5)*30, Y1-(np.arange(h)+.5)*30
    z = np.empty((h, w), "f4")
    for r in range(0, h, 1000):
        X, Y = np.meshgrid(xs, ys[r:r+1000]); lo, la = xy2ll(X, Y)
        z[r:r+1000] = nd.map_coordinates(g, [(24.25-la)*240-.5, (lo-112)*240-.5], order=1, mode="nearest")
    er = nd.minimum_filter(c, 5); land = np.minimum(c, nd.gaussian_filter(er, 1.5)+4)
    out = np.where(sea, np.minimum(z, -1), np.maximum(land, .3)).astype("f4")
    write(DER+"/dem_30.tif", out, 30, tags={"status": "coarse"})
def albedo():
    a = np.load(RAW+"/s2_2025Q4_40.npy"); w, h, _ = grid(10); p = profile(10, "uint8", 3)
    with rasterio.open(DER+"/albedo_10.tif.tmp.tif", "w", **p) as d:
        v = (tone(np.clip(a[:3], 0, None)/1e4)*255).astype("u1")
        for r in range(0, h, 512):
            n = min(512, h-r); d.write(np.repeat(np.repeat(v, 4, 2)[:, r//4:(r+n)//4+1], 4, 1)[:, r % 4:r % 4+n], window=((r, r+n), (0, w)))
    os.replace(DER+"/albedo_10.tif.tmp.tif", DER+"/albedo_10.tif")
if __name__ == "__main__":
    for f in sys.argv[1:]: globals()[f](); print(f, "ok", flush=True)
