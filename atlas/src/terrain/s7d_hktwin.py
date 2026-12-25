"""User's Hong Kong ground (generated-hk-twin-game, EPSG:2326, 5 m, HKPD, structures removed) -> PRDTM, m msl: data/raw/terrain/hk5_twin.tif on the grid of hk5_land.tif.
Sea cells (0 HKPD) and cells outside the official land area become NaN; the join with shoreline and bathymetry stays in s8_dem.hk5."""
from grid import *
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling
from rasterio.windows import Window
SRC = A+"/data/raw/hktwin/hk_ground_5m_hkpd.tif"
def run():
    with rasterio.open(SRC) as s, rasterio.open(RAW+"/hk5_land.tif") as o, WarpedVRT(s, crs=o.crs, transform=o.transform, width=o.width, height=o.height, resampling=Resampling.bilinear, nodata=-9999) as v, rasterio.open(RAW+"/hk5_twin.tif.tmp.tif", "w", **o.profile) as d:
        for r in range(0, o.height, 1024):
            w = Window(0, r, o.width, min(1024, o.height-r)); z = v.read(1, window=w); l = o.read(1, window=w); z = np.where((z < -500) | (z <= .02) | ~np.isfinite(l), np.nan, z-1.23); d.write(z.astype("f4"), 1, window=w)
    os.replace(RAW+"/hk5_twin.tif.tmp.tif", RAW+"/hk5_twin.tif")
SPOTS = [("Nam Cheong D1", 140, 4.0), ("Tin Shui Wai E", 130, 6.2)]    # leftover mounds: radius m, level of the surrounding official bases / DTM (m msl)
CENTRE = {"Nam Cheong D1": ("nam-cheong", "D1"), "Tin Shui Wai E": ("tin-shui-wai", "E2")}
def clean():
    """hk5_clean.tif: this ground; gaps (piers, new quays, slivers, 3.5 km2) from the nearest ground within 60 m, else the official DTM minus its 1.15 m bias."""
    import json
    from s7c_hkground import fl
    from scipy import ndimage as nd
    ex = {(s["slug"], str(e[0])): e[4] for s in json.load(open(A+"/data/raw/rail/hk_exits.json")) for e in s.get("at_exits", [])}
    with rasterio.open(RAW+"/hk5_twin.tif") as a, rasterio.open(RAW+"/hk5_land.tif") as b, rasterio.open(DER+"/land_mask_10.tif") as m, rasterio.open(RAW+"/hk5_clean.tif.tmp.tif", "w", **a.profile) as d:
        T = a.transform; n = 0
        for r in range(0, a.height, 1024):
            p, q = max(0, r-60), min(a.height, r+1084); w = Window(0, p, a.width, q-p); z, l = a.read(1, window=w), b.read(1, window=w)-1.15; ok = np.isfinite(z)
            land = m.read(1, window=Window((T.c-X0)/10, (Y1-T.f+p*5)/10, a.width/2, (q-p)/2), out_shape=z.shape, boundless=True, fill_value=0) > 0; near = nd.distance_transform_edt(~ok) <= 12 if ok.any() else ok
            g = fl(np.where(ok, z, 0).astype("f4"), ok, (1.5, 3, 6, 12)) if ok.any() else np.zeros_like(z); gap = ~ok & near & (land | np.isfinite(l)); n += gap[r-p:r-p+1024].sum()
            z = np.where(gap, np.clip(g, .8, None), np.where(ok, z, np.where(land & (l > .3), l, np.nan)))
            for name, rad, lev in SPOTS:
                X, Y = ex[CENTRE[name]]; c0, r0 = (X-T.c)/5, (T.f-Y)/5-p; yy, xx = np.ogrid[:z.shape[0], :z.shape[1]]; f = np.clip((rad/5-np.hypot(yy-r0, xx-c0))/8, 0, 1); z = np.where(f > 0, np.minimum(z, lev+(z-lev)*(1-f)), z) if f.any() else z
            d.write(z[r-p:r-p+1024].astype("f4"), 1, window=Window(0, r, a.width, min(1024, a.height-r)))
    os.replace(RAW+"/hk5_clean.tif.tmp.tif", RAW+"/hk5_clean.tif"); print("gap km2", n*25/1e6)
if __name__ == "__main__": run(); clean()
