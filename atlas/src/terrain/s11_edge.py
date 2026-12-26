"""Strips west of x -150000 and south of y -120000 (same sources and steps as the main grid), joined to the finished rasters without touching old cells.
usage: s11_edge.py run WORKDIR w|s [colour]   heights, tree height and land cover of one strip, or its satellite colour (resumes after a stop)
WORKDIR holds bld_w.parquet, bld_s.parquet (Overture buildings of the strips), chm_tiles.parquet (index of the canopy tiles) and w/, s/ with lc.geojson, riv.geojson, bridge.geojson (cut from the OSM extract, see docs/terrain.md). Then s11b_merge.py."""
import os, sys, subprocess, time
A = "/home/user/prd-atlas"; H_ = os.path.dirname(os.path.abspath(__file__)); BOX = dict(w=(-158520, -135540, -144000, 120000), s=(-158520, -135540, 135000, -114000)); NEW = (-158520, -135540)
def env(wd, n): return dict(os.environ, ATLAS_BOX=",".join(map(str, BOX[n])), ATLAS_DIR=f"{wd}/{n}", ATLAS_BLD=f"{wd}/bld_{n}.parquet", OMP_NUM_THREADS="2", SLOT_SHORT="1", SLOT_MEM=os.environ.get("SLOT_MEM", "2000"))
def run(wd, n, colour):
    d = f"{wd}/{n}"; T = f"{wd}/chm_tiles.parquet"; R = A+"/data/raw/terrain/"
    for f in ("ov_water.parquet", "breakwaters.geojson", "osm_ele.geojson", "debias.pkl", "gebco2024.npy", "gebco2025.npy", "gebco2026.npy"):
        if not os.path.exists(f"{d}/{f}"): os.symlink(R+f, f"{d}/{f}")
    S = [("s1_fetch_base", "cop"), ("s1_fetch_base", "wc"), ("s2_water",), ("s2_water", "patch"), ("s4_buildings",), ("s5_canopy", T), ("s6_aux30", "chm", T), ("s6_aux30", "frac"), ("s11_edge", "volume"), ("s7b_osm_depth", d+"/riv.geojson"),
         ("s8_dem", "base", "ground", "fields", "fields2", "grids"), ("s10_landcover", d+"/lc.geojson"), ("s10b_breakwaters", d+"/landcover_10.tif", d+"/lc_b.tif")]
    for s in [("s3b_quarter40", "2024/Q4"), ("s9_albedo", "balance"), ("s9_albedo", "render"), ("s9_albedo", "fix")] if colour else S:
        k = f"{d}/{'_'.join([s[0]]+[a.replace('/', '') for a in s[1:] if not a.startswith('/')])}.done"
        if os.path.exists(k): continue
        for i in range(3):
            t = time.time(); r = subprocess.run(["bash", A+"/src/common/slot.sh", "python3", "-W", "ignore", f"{H_}/{s[0]}.py", *s[1:]], env=env(wd, n)).returncode; print("STEP", n, *s[:1], *[a for a in s[1:] if not a.startswith("/")], "rc", r, round(time.time()-t), "s", flush=True)
            if r == 0: break
        else: sys.exit("failed")
        open(k, "w")
def volume():
    """Built height and bridge share of the strip: finished layers where they exist; outside from roof share (ratio measured in the overlap) and mapped bridges."""
    from grid import np, grid, RAW, X0, Y1, ll2xy, from_origin; import json, shapely; from shapely.geometry import shape; from rasterio.features import rasterize
    W, H, t = grid(30); c = int((-150000-X0)/30); O = A+"/data/raw/terrain/"; r0 = int((120000-Y1)/30); fb = np.load(RAW+"/fbld30.npy").astype("f4")/200; n = min(H, 8000-r0); ov = np.s_[:n, c:]; so = np.s_[r0:r0+n, :W-c]
    a = np.load(O+"vol30.npy", mmap_mode="r")[so].astype("f4"); q = float(a.sum()/max(fb[ov].sum(), 1)); print("built height per roof share", q); v = fb*q; v[ov] = a; np.save(RAW+"/vol30.npy", v.astype("f2"))
    g = [shapely.transform(shape(f["geometry"]), lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1]))).buffer(14) for f in json.load(open(RAW+"/bridge.geojson"))["features"] if f["properties"].get("highway") or f["properties"].get("railway")]
    k = rasterize(((x, 1) for x in g), out_shape=(H*3, W*3), transform=from_origin(X0, Y1, 10, 10), dtype="u1"); d = np.round(k.reshape(H, 3, W, 3).mean((1, 3))*200).astype("u1"); d[ov] = np.load(O+"fdeck30.npy", mmap_mode="r")[so]; np.save(RAW+"/fdeck30.npy", d); print(len(g), "bridges")
if __name__ == "__main__":
    if sys.argv[1] == "volume": volume()
    if sys.argv[1] == "run": run(os.path.abspath(sys.argv[2]), sys.argv[3], "colour" in sys.argv)
