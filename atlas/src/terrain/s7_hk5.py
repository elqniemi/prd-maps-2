"""LandsD 5 m DTM (whole metres, HKPD) -> smooth 5 m grid in PRDTM, metres above mean sea level: data/raw/terrain/hk5_land.tif (NaN outside HK land)."""
from grid import *
from scipy import ndimage as nd
from rasterio.warp import reproject, Resampling
import pyarrow.parquet as pq, shapely
from rasterio.features import rasterize
SRC, DIV = RAW+"/hk5/Digital Terrain Model.tif", RAW+"/ov_division_area.parquet"
HKPD_MSL = -1.23
from pyproj import Transformer
with rasterio.open(SRC) as d: z = d.read(1).astype("f4"); st = d.transform
# The product is rounded to 1 m: relax to the smoothest surface that still rounds to the published value.
x = z.copy()
for s in [2.5]*12+[1.5]*12+[.8]*6: x = np.clip(nd.gaussian_filter(x, s, mode="nearest"), z-.499, z+.499)
x[z == 0] = np.minimum(x[z == 0], .0)
tr = Transformer.from_crs("EPSG:2326", PRDTM, always_xy=True); X, Y = np.meshgrid([800000, 863750], [800000, 848000]); ex, ey = tr.transform(X, Y); print(ex, ey)
gx0, gx1 = np.floor(ex.min()/30)*30, np.ceil(ex.max()/30)*30; gy0, gy1 = np.floor(ey.min()/30)*30, np.ceil(ey.max()/30)*30
W, H = int((gx1-gx0)/5), int((gy1-gy0)/5); t = rasterio.transform.from_origin(gx0, gy1, 5, 5); crs = rasterio.CRS.from_proj4(PRDTM)
o = np.full((H, W), np.nan, "f4"); reproject(x, o, src_transform=st, src_crs="EPSG:2326", dst_transform=t, dst_crs=crs, resampling=Resampling.cubic, dst_nodata=np.nan, num_threads=2)
q = np.zeros((H, W), "f4"); reproject((z == 0).astype("f4"), q, src_transform=st, src_crs="EPSG:2326", dst_transform=t, dst_crs=crs, resampling=Resampling.bilinear)
T = pq.read_table(DIV, columns=["subtype", "country", "names", "geometry"]).to_pylist() if "country" in pq.read_schema(DIV).names else pq.read_table(DIV).to_pylist()
c = [r for r in T if r.get("country") == "HK" and r["subtype"] in ("country", "dependency", "region")]; print([(r["subtype"], r["names"]["primary"]) for r in c])
g = shapely.union_all([shapely.make_valid(shapely.from_wkb(r["geometry"])) for r in c]); g = shapely.transform(g, lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1])))
m = rasterize([(g, 1)], out_shape=(H, W), transform=t); o += HKPD_MSL
o[(m == 0) | (q > .5)] = np.nan
p = profile(5, "float32"); p.update(width=W, height=H, transform=t, nodata=np.nan)
with rasterio.open(RAW+"/hk5_land.tif", "w", **p) as d: d.write(o, 1)
px, py = ll2xy(114.1244, 22.4103); r, cc = int((gy1-py)/5), int((px-gx0)/5); print("Tai Mo Shan max", np.nanmax(o[r-60:r+60, cc-60:cc+60]), "valid km2", np.isfinite(o).sum()*25e-6, (H, W), gx0, gy1)
