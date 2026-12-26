"""Common raster grids, GDAL settings and atomic writers for the terrain module."""
import os, sys
os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "6"); os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")
os.environ.setdefault("GDAL_CACHEMAX", "160"); os.environ.setdefault("VSI_CACHE", "TRUE")
os.environ.setdefault("GDAL_HTTP_MERGE_CONSECUTIVE_RANGES", "YES")
import numpy as np, rasterio
from rasterio.transform import from_origin
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "common"))
from proj import PRDTM, EXTENT, A, ll2xy, xy2ll
RAW, DER, PREV = A+"/data/raw/terrain", A+"/data/derived", A+"/out/preview"
if os.environ.get("ATLAS_BOX"):                          # edge strips (s11_edge.py): other extent, own folder for everything read and written
    EXTENT = tuple(map(float, os.environ["ATLAS_BOX"].split(","))); RAW = DER = PREV = os.environ["ATLAS_DIR"]
X0, Y0, X1, Y1 = EXTENT
def grid(res):
    return int(round((X1-X0)/res)), int(round((Y1-Y0)/res)), from_origin(X0, Y1, res, res)
def profile(res, dtype, count=1, nodata=None, bs=512):
    w, h, t = grid(res)
    p = dict(driver="GTiff", width=w, height=h, count=count, dtype=dtype, crs=rasterio.CRS.from_proj4(PRDTM), transform=t,
             tiled=True, blockxsize=bs, blockysize=bs, compress="deflate", zlevel=6, BIGTIFF="IF_SAFER", num_threads=2)
    if nodata is not None: p["nodata"] = nodata
    p["predictor"] = 3 if str(dtype).startswith("float") else (2 if count == 3 or dtype in ("uint16", "int16") else 1)
    if count == 3: p["photometric"] = "RGB"; p["interleave"] = "pixel"
    return p
def write(path, arr, res, nodata=None, overviews=(), desc=None, tags=None, nearest=False):
    """Atomic write; arr [H,W] or [3,H,W]."""
    a = arr if arr.ndim == 3 else arr[None]
    tmp = path+".tmp.tif"
    with rasterio.open(tmp, "w", **profile(res, a.dtype.name, a.shape[0], nodata)) as d:
        for i in range(a.shape[0]): d.write(a[i], i+1)
        if desc: d.set_band_description(1, desc)
        if tags: d.update_tags(**tags)
    if overviews:
        from rasterio.enums import Resampling as R
        with rasterio.open(tmp, "r+") as d: d.build_overviews(overviews, R.nearest if nearest else R.average)
    os.replace(tmp, path)
def read(path, **k):
    with rasterio.open(path) as d: return d.read(1, **k) if d.count == 1 else d.read(**k)
class Strips:
    """Resumable strip writer: raw memmap + progress file, converted to a tiled GeoTIFF at the end (survives being killed on a shared machine)."""
    def __init__(s, name, res, bands, S):
        s.p = RAW+"/"+name; s.w, s.h, _ = grid(res); s.res, s.b, s.S = res, bands, S; f = s.p+".raw"; new = not os.path.exists(f)
        s.m = np.memmap(f, "u1", "w+" if new else "r+", shape=(bands, s.h, s.w)); s.done = set() if new or not os.path.exists(s.p+".ok") else set(map(int, open(s.p+".ok").read().split()))
    def todo(s): return [r for r in range(0, s.h, s.S) if r not in s.done]
    def put(s, r, a):
        s.m[:, r:r+a.shape[-2]] = a; s.m.flush(); open(s.p+".ok", "a").write(f"{r}\n"); print(r, flush=True)
    def finish(s, out, tags, nodata=None):
        with rasterio.open(out+".tmp.tif", "w", **profile(s.res, "uint8", s.b, nodata)) as d:
            for r in range(0, s.h, 512): d.write(np.asarray(s.m[:, r:r+512]), window=rasterio.windows.Window(0, r, s.w, min(512, s.h-r)))
            d.update_tags(**tags)
        os.replace(out+".tmp.tif", out); cnt = np.zeros(256, "i8")
        for r in range(0, s.h, 2048): cnt += np.bincount(np.asarray(s.m[0, r:r+2048]).ravel(), minlength=256)
        os.remove(s.p+".raw"); os.remove(s.p+".ok"); return cnt
