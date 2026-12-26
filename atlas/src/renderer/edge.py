"""Second set of frozen inputs for the overview and the wall, whose page corners reach beyond the normal data area:
data/tmp_renderer/snap_edge = the frozen inputs (hard links) with the longer files of data/staging_edge in their place.
python3 edge.py        checks the longer files against the frozen ones (old records and cells must be unchanged), then links
python3 edge.py check  only the check
python3 edge.py tiles  writes tiles_core.json and tiles_edge.json: page tiles inside / touching the outside of the normal area
python3 edge.py merge  data/tmp_renderer/snap_edge takes the place of data/tmp_renderer/snap (after a comparison of tiles from both)
python3 edge.py update after the merge: longer files that were delivered again are checked and exchanged; then run.sh bake NAME"""
import glob, json, math, os, shutil, sys, numpy as np
A = "/home/user/prd-atlas"; O = A + "/data/derived/"; T = A + "/data/tmp_renderer"; S = T + "/snap"; E = T + "/snap_edge"; N = A + "/data/staging_edge/"
def link(a, b):
    if os.path.exists(b + ".new"): os.remove(b + ".new")
    os.link(a, b + ".new"); os.replace(b + ".new", b)
def tiles():
    g = json.load(open(A + "/src/carto/products/tiles.json")); u0, v0 = -157286.4, 104857.6; h = math.radians(12); c, s = math.cos(h), math.sin(h); sp, cp = math.sin(math.radians(55)), math.cos(math.radians(55))
    core, edge = json.loads(json.dumps(g)), json.loads(json.dumps(g))
    for n in ("overview", "wall", "wall_far"):
        q = g["grids"][n]; k = g["tile_px"] * q["m_per_px"]; a, b = [], []
        for r, c0, c1 in q["runs"]:
            for i in range(c0, c1 + 1):
                P = [(u * c + (v - z * cp) / sp * s, -u * s + (v - z * cp) / sp * c) for u in (u0 + i * k, u0 + (i + 1) * k) for v in (v0 - r * k, v0 - (r + 1) * k) for z in (-100, 1100)]
                # 300 m margin: shadows, shading and tree crowns from beyond the old edge
                (b if min(p[0] for p in P) < -149700 or min(p[1] for p in P) < -119700 else a).append([r, i, i])
        core["grids"][n]["runs"], edge["grids"][n]["runs"] = a, b; core["grids"][n + "_whole"] = edge["grids"][n + "_whole"] = q; # same folder: manifest and anchors cover the whole page
        print(n, len(a), "tiles inside,", len(b), "touch the edge")
    for f, g in (("core", core), ("edge", edge)): json.dump(g, open(f"{T}/tiles_{f}.json", "w"))
def same_set(a, b):
    """lamps are sorted by tile, so new ones may stand between old ones: every old lamp must still be there, new ones only outside the old area"""
    x, y = np.load(a), np.load(b); f = lambda q: np.unique(q.view("u1").reshape(len(q), -1), axis=0, return_counts=True)
    o = (y["x"] > -150000) & (y["y"] > -120000) & (y["x"] < 135000) & (y["y"] < 120000); (p, m), (q, n) = f(np.ascontiguousarray(x)), f(np.ascontiguousarray(y[o]))
    return "" if p.shape == q.shape and (p == q).all() and (m == n).all() else f"{len(x)} old lamps, {int(o.sum())} in the old area now, not the same"
def same(a, b):
    """the longer file must hold the old one unchanged"""
    if a.endswith(".npy"):
        x, y = np.load(a, mmap_mode="r"), np.load(b, mmap_mode="r")
        if x.dtype != y.dtype or x.shape[1:] != y.shape[1:]: return f"type {x.dtype}{x.shape} / {y.dtype}{y.shape}"
        if len(y) < len(x): return "shorter"
        x, y = x.view("u1").reshape(len(x), -1) if x.dtype.names else x, y[:len(x)].view("u1").reshape(len(x), -1) if y.dtype.names else y[:len(x)]
        d = sum(int((~((x[i:i + 2**20] == y[i:i + 2**20]) | ((x[i:i + 2**20] != x[i:i + 2**20]) & (y[i:i + 2**20] != y[i:i + 2**20])))).reshape(min(2**20, len(x) - i), -1).any(1).sum()) for i in range(0, len(x), 2**20)); return f"{d} of {len(x)} old records differ" if d else ""
    if a.endswith(".tif"):
        import rasterio
        from rasterio.windows import Window
        x, y = rasterio.open(a), rasterio.open(b); r = x.res[0]; i, j = round((x.bounds.left - y.bounds.left) / r), round((y.bounds.top - x.bounds.top) / r)
        if x.dtypes != y.dtypes or x.count != y.count or x.nodata != y.nodata or x.res != y.res or abs(y.bounds.left + i * r - x.bounds.left) > 1e-6 or abs(y.bounds.top - j * r - x.bounds.top) > 1e-6: return "other grid or type"
        n = 0
        for v in range(0, x.height, 1024):
            h = min(1024, x.height - v); p, q = x.read(window=Window(0, v, x.width, h)), y.read(window=Window(i, v + j, x.width, h)); n += int(((p != q) & ~((p != p) & (q != q))).any(0).sum())
        return f"{n} old cells differ" if n else ""
    return ""
if sys.argv[1:] == ["tiles"]: tiles(); sys.exit()
if sys.argv[1:] == ["merge"]:
    if os.popen("pgrep -f 'atlasr[^ ]* (render|bake) '").read(): sys.exit("a render is running")
    if not os.path.exists(E + "/cache/bld_ids.npy"): sys.exit("no second set")
    for f in ("COPIED", "READY"): open(f"{E}/{f}", "w").close()
    os.rename(S, T + "/snap_old"); os.rename(E, S); shutil.rmtree(T + "/snap_old"); sys.exit("merged")
new = {os.path.basename(f): f for f in sorted(glob.glob(N + "*")) if os.path.basename(f) in set(os.listdir(S + "/derived"))}; bad = 0
OPEN = ("ln_tiles.npy", "ln_tileidx.npy", "ar_tiles.npy", "ar_tileidx.npy", "bld_tiles.npy", "lights_tiles.npy")   # index files change by design; the renderer does not read them
seen = set(open(T + "/edge_ok.txt").read().split("\n")) if os.path.exists(T + "/edge_ok.txt") else set()   # pairs of files that were compared before
if "update" in sys.argv: new = {n: f for n, f in new.items() if not os.path.samefile(f, f"{S}/derived/{n}")}
for n, f in new.items():
    k = "%s %d %d %d %d" % (n, *(v for q in (f"{O}{n}", f) for v in (os.stat(q).st_size, os.stat(q).st_mtime_ns)))
    e = "" if n in OPEN or k in seen else (same(f"{O}{n}", f) and (same_set(f"{O}{n}", f) if n == "lights.npy" else same(f"{O}{n}", f))); print(n, e or "ok", flush=True); bad |= bool(e)
    if not e and k not in seen: open(T + "/edge_ok.txt", "a").write(k + "\n")
if bad and "--force" not in sys.argv: sys.exit("not linked")
if "check" in sys.argv: sys.exit()
if "update" in sys.argv:
    for n, f in new.items():
        if not os.path.samefile(f, f"{S}/derived/{n}"): link(f, f"{S}/derived/{n}"); print("exchanged", n)
    sys.exit()
for d in ("derived", "models", "mesh", "cache/bake"):
    os.makedirs(f"{E}/{d}", exist_ok=True); l = {f for f in os.listdir(f"{S}/{d}") if ".part" not in f}
    for f in l: link(new.get(f, f"{S}/{d}/{f}") if d == "derived" else f"{S}/{d}/{f}", f"{E}/{d}/{f}")
    for f in set(os.listdir(f"{E}/{d}")) - l:
        if d != "cache/bake": os.remove(f"{E}/{d}/{f}")
shutil.copy2(S + "/cache/mesh_bounds.json", E + "/cache/mesh_bounds.json")
o, n = np.load(S + "/cache/bld_ids.npy"), len(np.load(E + "/derived/bld_items.npy", mmap_mode="r")); np.save(E + "/cache/bld_ids.npy", np.r_[o, np.zeros((n - len(o), o.shape[1]), o.dtype)])
print("linked,", len(new), "longer files")
