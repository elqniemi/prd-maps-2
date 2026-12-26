"""Overture building footprints -> data/raw/terrain/bld_4.tif (u8, 1 = roof) used to mask canopy and to de-bias the surface model."""
from grid import *
import pyarrow.parquet as pq, shapely
from rasterio.features import rasterize
from rasterio.windows import Window
f = pq.ParquetFile(os.environ.get("ATLAS_BLD", A+"/data/raw/ov_building.parquet")); V, N = [], []
for b in f.iter_batches(batch_size=200000, columns=["geometry"]):
    g = b.column(0); g = g.storage if hasattr(g, "storage") else g
    g = shapely.from_wkb(g.to_numpy(zero_copy_only=False)); p, i = shapely.get_parts(g, return_index=True)
    p = p[shapely.get_type_id(p) == 3]; r = shapely.get_exterior_ring(p); c, idx = shapely.get_coordinates(r, return_index=True)
    x, y = ll2xy(c[:, 0], c[:, 1]); V.append(np.column_stack([x, y]).astype("f4")); N.append(np.bincount(idx, minlength=len(r)).astype("i4"))
V = np.concatenate(V); N = np.concatenate(N); O = np.r_[0, np.cumsum(N)]; print(len(N), "rings", len(V), "verts", flush=True)
y0, y1 = np.minimum.reduceat(V[:, 1], O[:-1]), np.maximum.reduceat(V[:, 1], O[:-1])
w, h, t = grid(4); S = 2048
with rasterio.open(RAW+"/bld_4.tif.tmp.tif", "w", **profile(4, "uint8")) as d:
    for r in range(0, h, S):
        n = min(S, h-r); top = Y1-r*4; I = np.nonzero((y1 >= top-n*4) & (y0 <= top))[0]
        a = np.zeros((n, w), "u1")
        if len(I):
            cnt = N[I]; sel = np.repeat(O[I]-np.r_[0, np.cumsum(cnt)[:-1]], cnt)+np.arange(cnt.sum())
            g = shapely.polygons(shapely.linearrings(V[sel].astype("f8"), indices=np.repeat(np.arange(len(I)), cnt)))
            rasterize(((q, 1) for q in g), out=a, transform=rasterio.transform.from_origin(X0, top, 4, 4))
        d.write(a, 1, window=Window(0, r, w, n)); print(r, len(I), flush=True)
os.replace(RAW+"/bld_4.tif.tmp.tif", RAW+"/bld_4.tif")
