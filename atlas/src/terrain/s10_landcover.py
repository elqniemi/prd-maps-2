"""landcover_10.tif: WorldCover 2021 updated with Sentinel-2 Q4/2025 wetness, vector water, OSM land use, mangroves 2025 (GMW), tidal flats 2022 (GWL_FCS30D), roofs and canopy height."""
from s3_s2 import *
from scipy import ndimage as nd
import json, shapely
from shapely.geometry import shape
from rasterio.features import rasterize
WC = {10: 2, 20: 3, 30: 3, 40: 4, 50: 6, 60: 7, 70: 7, 80: 1, 90: 8, 95: 8, 100: 3}
SC = "/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/portolan-mirrors/"
def osmcls(p):
    n, l, we, wa = (p.get(k) for k in ("natural", "landuse", "wetland", "water"))
    if n == "coastline" and not l and not we: return 0
    if we == "mangrove": return 8
    if we == "tidalflat" or n in ("mud", "shoal"): return 9
    if we or n == "wetland": return 8
    if l in ("aquaculture", "salt_pond") or wa in ("fishpond", "salt_pool"): return 5
    if n in ("beach", "sand", "shingle", "bare_rock"): return 7
    if l in ("farmland", "paddy"): return 4
    return 0
if __name__ == "__main__":
    w, h, t = grid(10); S = 384; lut = np.zeros(256, "u1")
    for a, b in WC.items(): lut[a] = b
    M = RAW+"/osm_lc_10.npy"
    sh = []; have = os.path.exists(M+".ok")
    for f in [] if have else json.load(open(sys.argv[1]))["features"]:
        c = osmcls(f["properties"])
        if c: sh.append((shapely.transform(shape(f["geometry"]), lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1]))), c))
    pr = {4: 0, 7: 1, 5: 2, 9: 3, 8: 4}; sh.sort(key=lambda x: pr[x[1]]); osm = np.lib.format.open_memmap(M, "r+" if have else "w+", None if have else "u1", None if have else (h, w)); tr = shapely.STRtree([a for a, _ in sh])
    for r in range(0, 0 if have else h, 2048):
        n = min(2048, h-r); i = np.sort(tr.query(shapely.box(X0, Y1-(r+n)*10, X1, Y1-r*10)))
        if len(i): osm[r:r+n] = rasterize((sh[j] for j in i), out_shape=(n, w), transform=from_origin(X0, Y1-r*10, 10, 10), dtype="u1")
    osm.flush(); open(M+".ok", "w"); print(len(sh), "osm polygons", flush=True); del sh, tr, osm; osm = np.load(M, mmap_mode="r")
    def vrt(u): return WarpedVRT(rasterio.open(u), crs=CRS, transform=t, width=w, height=h, resampling=Resampling.nearest)
    gm = vrt(SC+"global-mangrove-watch/annual-extent/extent-raster/extent-2025/extent-2025.tif"); gw = vrt(SC+"gwl-fcs30d/gwl-fcs30d/2022/E100-E120_N10-N30/E110N25_2022/E110N25_2022.tif")
    Q = Quarter("2025/Q4", 10, ("B03", "B08", "B04")); F = {k: rasterio.open(p) for k, p in dict(wc=RAW+"/wc2021_10.tif", kind=RAW+"/waterkind_10.tif", ch=DER+"/canopy_4.tif", bl=RAW+"/bld_4.tif", dem=DER+"/dem_30.tif").items()}
    st = Strips("lc", 10, 1, S)
    if True:
        for r in st.todo():
            n = min(S, h-r); W_ = Window(0, r, w, n); wc = F["wc"].read(1, window=W_); k = F["kind"].read(1, window=W_); lc = lut[wc]; lc[lc == 0] = 1
            g, i, e = np.concatenate([Q.read(r, r+n, c, min(w, c+4750)) for c in range(0, w, 4750)], 2)
            with np.errstate(all="ignore"): wi = nd.uniform_filter(np.nan_to_num((g-i)/(g+i)), 3); vi = np.nan_to_num((i-e)/(i+e))
            z = F["dem"].read(1, window=Window(0, r/3, w/3, n/3), out_shape=(n, w)); ch = F["ch"].read(1, window=Window(0, r*2.5, w*2.5, n*2.5), out_shape=(n, w), resampling=Resampling.average); bl = F["bl"].read(1, window=Window(0, r*2.5, w*2.5, n*2.5), out_shape=(n, w), resampling=Resampling.average, out_dtype="f4") if 0 else F["bl"].read(1, window=Window(0, r*2.5, w*2.5, n*2.5), out_shape=(n, w), resampling=Resampling.nearest)
            m, gl, o = gm.read(1, window=W_), gw.read(1, window=W_), osm[r:r+n]
            wet = (wi > .02) & (i < 1500); land = k == 0; was = (wc == 80) & land
            dry = was & ~wet; lc[dry] = np.where(vi[dry] > .4, 3, 7)
            pond = land & wet & (was | (nd.uniform_filter(wet.astype("f4"), 5) > .55)) & (vi < .15); lc[pond] = np.where(z[pond] < 40, 5, 1); lc[was & wet & (z < 40)] = 5
            tree = land & (ch >= 5) & np.isin(lc, (3, 4)); lc[tree] = 2
            a = (o > 0) & ~pond & land; a &= ~((o == 4) & ~np.isin(lc, (3, 7))); lc[a] = o[a]
            lc[land & (gl == 186) & np.isin(lc, (3, 4, 7))] = 8
            lc[land & (bl > 0)] = 6
            lc[np.isin(k, (1, 2, 3))] = 1; lc[k == 4] = 5; lc[(k >= 3) & (o == 5)] = 5
            lc[(k == 1) & ((gl == 187) | (o == 9)) & (nd.uniform_filter((gl == 187).astype("f4"), 5) > .3)] = 9
            mg = ((m == 1) | (o == 8) | (wc == 95)) & (vi > .25) & (z < 8); lc[mg & (lc != 6)] = 8
            st.put(r, lc)
    c = st.finish(DER+"/landcover_10.tif", dict(legend="0 nodata 1 water 2 tree 3 shrub/grass 4 crop/paddy 5 fishpond 6 built 7 bare/sand 8 mangrove/wetland 9 tidal flat"), 0); print("km2", (c[:10]*1e-4).round()); os.remove(M); os.remove(M+".ok")
