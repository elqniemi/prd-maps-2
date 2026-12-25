"""30 m helper layers for de-biasing the surface model: mean canopy height (dm), roof fraction, built fraction, water kind."""
from grid import *
import pyarrow.parquet as pq
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_bounds
from rasterio.windows import Window
crs = rasterio.CRS.from_proj4(PRDTM); w, h, t = grid(30)
def canopy(idx):
    B = "/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/tge-labs/meta-chm-v2/chm/"; out = np.zeros((h, w), "f4")
    for x in pq.read_table(idx, columns=["quadkey", "bbox"]).to_pylist():
        b = x["bbox"]
        if not (b["xmax"] > 112.2 and b["xmin"] < 115.1 and b["ymax"] > 21.78 and b["ymin"] < 24.02): continue
        e = transform_bounds("EPSG:4326", crs, b["xmin"], b["ymin"], b["xmax"], b["ymax"], densify_pts=21)
        c0, c1, r0, r1 = max(0, int((e[0]-X0)/30)-1), min(w, int((e[2]-X0)/30)+2), max(0, int((Y1-e[3])/30)-1), min(h, int((Y1-e[1])/30)+2)
        if c1 <= c0 or r1 <= r0: continue
        with rasterio.open(f"{B}{x['quadkey']}.tif", OVERVIEW_LEVEL=1) as s:
            n = s.width; a = s.read(1).astype("f4"); a[a > 60] = 0
            from rasterio.warp import reproject
            d = np.zeros((r1-r0, c1-c0), "f4")
            reproject(a, d, src_transform=s.transform, src_crs=s.crs, dst_transform=rasterio.transform.from_origin(X0+c0*30, Y1-r0*30, 30, 30), dst_crs=crs, resampling=Resampling.average)
        out[r0:r1, c0:c1] = np.maximum(out[r0:r1, c0:c1], d); print(x["quadkey"], flush=True)
    np.save(RAW+"/chm30.npy", out.astype("f2"))
def frac(path, out, f, res):
    k = 30/res
    with rasterio.open(path) as d:
        o = np.zeros((h, w), "u1"); S = 1000 if k == 3 else 100
        for r in range(0, h, S):
            S = min(S, h-r); n = int(S*k); a = f(d.read(1, window=Window(0, int(r*k), d.width, n))).astype("f4")
            if k == 7.5:                       # 4 m -> 30 m via box sums on a cumulative grid
                c = np.pad(a, ((1, 0), (1, 0))).cumsum(0, dtype="f8").cumsum(1)
                yi = np.arange(S+1)*7.5; xi = np.arange(w+1)*7.5
                from scipy.ndimage import map_coordinates
                Y, X = np.meshgrid(yi, xi, indexing="ij"); q = map_coordinates(c, [Y, X], order=1); v = (q[1:, 1:]-q[:-1, 1:]-q[1:, :-1]+q[:-1, :-1])/56.25
            else: v = a.reshape(S, 3, w, 3).mean((1, 3))
            o[r:r+S] = np.round(np.clip(v, 0, 1)*200)
    np.save(out, o)
if __name__ == "__main__":
    a = sys.argv[1]
    if a == "chm": canopy(sys.argv[2])
    if a == "frac":
        frac(RAW+"/bld_4.tif", RAW+"/fbld30.npy", lambda x: x > 0, 4); frac(RAW+"/wc2021_10.tif", RAW+"/fbuilt30.npy", lambda x: x == 50, 10)
        frac(RAW+"/waterkind_10.tif", RAW+"/fwater30.npy", lambda x: x > 0, 10); frac(RAW+"/waterkind_10.tif", RAW+"/fsea30.npy", lambda x: x == 1, 10)
