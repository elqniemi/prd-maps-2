"""edge_inputs.py WORKDIR [osm|bld]   Inputs of s11_edge.py: w/ and s/ with lc.geojson, riv.geojson, bridge.geojson from the OSM extract (needs osmium-tool),
bld_w.parquet, bld_s.parquet (from src/buildings/edge.py fetch ov, or downloaded by it) and chm_tiles.parquet (index of the canopy tiles, data/work)."""
import os, subprocess, sys, numpy as np
A = "/home/user/prd-atlas"; sys.path.insert(0, A+"/src/common"); from proj import xy2ll
BOX = dict(w=(-158520, -135540, -144000, 120000), s=(-158520, -135540, 135000, -114000)); PBF = A+"/data/raw/osm/prd.osm.pbf"
TAG = dict(lc=["nwr/natural=wetland,beach,shoal,sand,bare_rock,mud", "nwr/landuse=aquaculture,salt_pond,farmland,orchard,paddy", "nwr/water=fishpond,salt_pool", "nwr/wetland", "nwr/place=islet"],
           riv=["w/waterway=river"], bridge=["w/bridge!=no"])
def run(*a): subprocess.run(["nice", "osmium", *a, "--overwrite"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
if __name__ == "__main__":
    W = os.path.abspath(sys.argv[1]); what = sys.argv[2:] or ["osm", "bld"]; os.makedirs(W, exist_ok=True)
    for n, (x0, y0, x1, y1) in BOX.items():
        d = f"{W}/{n}"; os.makedirs(d, exist_ok=True)
        if "osm" in what:
            t = np.linspace(0, 1, 60); X = np.r_[x0+(x1-x0)*t, x0+(x1-x0)*t, 0*t+x0, 0*t+x1]; Y = np.r_[0*t+y0, 0*t+y1, y0+(y1-y0)*t, y0+(y1-y0)*t]; lo, la = xy2ll(X, Y)
            run("extract", "-s", "smart", "-b", f"{lo.min():.4f},{la.min():.4f},{lo.max():.4f},{la.max():.4f}", PBF, "-o", f"{d}/box.osm.pbf")
            for k, q in TAG.items():
                run("tags-filter", f"{d}/box.osm.pbf", *q, "-o", f"{d}/{k}.osm.pbf"); run("export", f"{d}/{k}.osm.pbf", "-f", "geojson", *(["--geometry-types=polygon"] if k == "lc" else ["--geometry-types=linestring"]), "-o", f"{d}/{k}.geojson"); os.remove(f"{d}/{k}.osm.pbf")
            os.remove(f"{d}/box.osm.pbf"); print(n, {k: open(f"{d}/{k}.geojson").read().count('"type":"Feature"') for k in TAG}, flush=True)
        if "bld" in what:
            s = f"{A}/data/raw/buildings_edge/ov_{n}.parquet"
            if not os.path.exists(s): subprocess.run([sys.executable, A+"/src/buildings/edge.py", "fetch", "ov"], check=True)
            b = f"{W}/bld_{n}.parquet"; os.path.lexists(b) or os.symlink(s, b)
    c = f"{W}/chm_tiles.parquet"; os.path.lexists(c) or os.symlink(A+"/data/work/chm_tiles.parquet", c)
