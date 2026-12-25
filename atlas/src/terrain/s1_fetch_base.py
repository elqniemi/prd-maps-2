"""Copernicus GLO-30 (30 m cubic) and ESA WorldCover 2021 (10 m nearest) warped to PRDTM into data/raw/terrain/."""
from grid import *
from rasterio.warp import reproject, Resampling
from rasterio.vrt import WarpedVRT
def warp_tiles(urls, res, dtype, resampling, out, nodata=0):
    w, h, t = grid(res); dst = np.zeros((h, w), dtype)
    crs = rasterio.CRS.from_proj4(PRDTM)
    for u in urls:
        try: s = rasterio.open(u)
        except rasterio.errors.RasterioIOError as e: print("missing", u.split("/")[-1], str(e)[:80], flush=True); continue
        with s, WarpedVRT(s, crs=crs, transform=t, width=w, height=h, resampling=resampling, src_nodata=-32767, nodata=-32767 if dtype=="float32" else 0,
                          warp_mem_limit=256) as v:
            from rasterio.warp import transform_bounds
            b = transform_bounds(s.crs, crs, *s.bounds, densify_pts=41)
            c0, c1 = max(0, int((b[0]-X0)/res)-2), min(w, int((b[2]-X0)/res)+2); r0, r1 = max(0, int((Y1-b[3])/res)-2), min(h, int((Y1-b[1])/res)+2)
            if c1 <= c0 or r1 <= r0: continue
            for r in range(r0, r1, 2048):
                rr = min(r1, r+2048); a = v.read(1, window=((r, rr), (c0, c1)))
                ok = a != (-32767 if dtype=="float32" else 0); d = dst[r:rr, c0:c1]; d[ok] = a[ok]
        print("ok", u.split("/")[-1], flush=True)
    write(out, dst, res)
if __name__ == "__main__":
    what = sys.argv[1]
    if what == "cop":
        # per-tile warp leaves a hairline at tile borders with cubic: build a mosaic in lon/lat first
        lon0, lon1, lat0, lat1 = 112, 116, 21, 24
        mos = np.zeros(((lat1-lat0)*3600+1, (lon1-lon0)*3600+1), "f4")
        for la in range(lat0, lat1):
            for lo in range(lon0, lon1):
                n = f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM"
                try: s = rasterio.open(f"/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{n}/{n}.tif")
                except rasterio.errors.RasterioIOError as e: print("missing", n, flush=True); continue
                r = (lat1-la-1)*3600; c = (lo-lon0)*3600
                mos[r:r+3600, c:c+3600] = s.read(1); print("ok", n, s.shape, flush=True)
        w, h, t = grid(30); dst = np.zeros((h, w), "f4")
        st = rasterio.transform.from_origin(lon0-.5/3600, lat1+.5/3600, 1/3600, 1/3600)
        reproject(mos, dst, src_transform=st, src_crs="EPSG:4326", dst_transform=t, dst_crs=rasterio.CRS.from_proj4(PRDTM), resampling=Resampling.cubic, num_threads=2)
        write(RAW+"/cop30_dsm.tif", dst, 30)
    if what == "wc":
        u = "/vsicurl/https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_%s_Map.tif"
        warp_tiles([u % n for n in ("N21E111", "N21E114")], 10, "uint8", Resampling.nearest, RAW+"/wc2021_10.tif")
