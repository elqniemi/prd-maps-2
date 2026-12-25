"""Meta/WRI canopy height v2 (~1.1 m, CC-BY-4.0) -> canopy_4.tif, masked by roofs and water. Upper-quartile resampling keeps single tree crowns."""
from grid import *
import pyarrow.parquet as pq
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_bounds
from rasterio.windows import Window
B = "/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/tge-labs/meta-chm-v2/"
T = [x for x in pq.read_table(sys.argv[1], columns=["quadkey", "bbox"]).to_pylist()
     if x["bbox"]["xmax"] > 112.2 and x["bbox"]["xmin"] < 115.1 and x["bbox"]["ymax"] > 21.78 and x["bbox"]["ymin"] < 24.02]
print(len(T), "tiles", flush=True)
crs = rasterio.CRS.from_proj4(PRDTM); w, h, t = grid(4); S = 2048; V = []
for x in T:
    b = x["bbox"]; s = rasterio.open(f"{B}chm/{x['quadkey']}.tif", OVERVIEW_LEVEL=0)
    V.append((WarpedVRT(s, crs=crs, transform=t, width=w, height=h, resampling=Resampling.q3, warp_mem_limit=200), transform_bounds("EPSG:4326", crs, b["xmin"], b["ymin"], b["xmax"], b["ymax"], densify_pts=21)))
wk = rasterio.open(RAW+"/waterkind_10.tif"); bl = rasterio.open(RAW+"/bld_4.tif") if os.path.exists(RAW+"/bld_4.tif") else None
out = DER+"/canopy_4.tif"
with rasterio.open(out+".tmp.tif", "w", **profile(4, "uint8")) as d:
    for r in range(0, h, S):
        n = min(S, h-r); top, bot = Y1-r*4, Y1-(r+n)*4; a = np.zeros((n, w), "u1")
        for v, b in V:
            if b[1] > top or b[3] < bot: continue
            c0, c1 = max(0, int((b[0]-X0)/4)-1), min(w, int((b[2]-X0)/4)+2)
            if c1 <= c0: continue
            a[:, c0:c1] = np.maximum(a[:, c0:c1], v.read(1, window=Window(c0, r, c1-c0, n)))
        a[a > 60] = 0
        k = wk.read(1, window=Window(0, r*4/10, wk.width, n*4/10), out_shape=(n, w)); a[k > 0] = 0
        if bl: a[bl.read(1, window=Window(0, r, w, n)) > 0] = 0
        d.write(a, 1, window=Window(0, r, w, n)); print(r, round(float((a > 2).mean()), 3), flush=True)
    d.update_tags(units="m", source="Meta/WRI Global Canopy Height v2 (ml3), CC-BY-4.0")
os.replace(out+".tmp.tif", out)
