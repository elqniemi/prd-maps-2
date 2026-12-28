"""Freeze all renderer inputs, so that a long render never mixes old and new data.
python3 snapshot.py [target]   copies changed files only. Files that belong together (all bld_*, all ln_*, ...) are
copied as a group and repeated until none of them changed during the copy.
File times are kept, so tile fingerprints stay valid. Scenes use it with data = dict(dir=<target>/derived, models=<target>/models,
stations=<target>/mesh, cache=<target>/cache).
python3 snapshot.py --list     prints every input file with size and time (UTC) and copies nothing."""
import glob, os, shutil, subprocess, sys, time
A = "/home/user/prd-atlas"; LIST = "--list" in sys.argv; S = sys.argv[1] if len(sys.argv) > 1 and not LIST else A + "/data/tmp_renderer/snap"
D, M, H = A + "/data/derived/", A + "/data/models/", A + "/data/stations/mesh/"; X = A + "/data/models_map/"; W = A + "/data/tex/"   # W: light walls of models, stand beside their model in the copy
GROUPS = [[D + "bld_*.npy", D + "bld_lm.json"], [D + "bridge_nopier.json"], [D + "docks.json"], [D + "ln_*.npy"], [D + "ar_*.npy"], [D + "pt_*.npy"], [D + "hks_*.npy"], [D + "port_items.npy"], [D + "rail*"], [D + "lights*", D + "seamarks.parquet"], [D + "signs*"], [D + "dem_hk5.tif", D + "dem_10.tif", D + "dem_q_30.tif"],
    [D + "landcover_10.tif", D + "land_mask_10.tif"], [D + "canopy_4.tif"], [D + "albedo_10.tif"], [D + "night_30.tif"], [M + "*"], [W + "*_wall.*"], [H + "*"]]
def key(f): s = os.stat(f); return s.st_size, s.st_mtime_ns
def longer(f):
    """The file that is really read: rasters and tables that reach over the page corners (edge.py), and in data/models_map/ the versions of
    models that the maps are drawn with when a module has made a newer one for its close views."""
    b = os.path.basename(f); e = A + "/data/staging_edge/" + b; m = X + b
    return e if f.startswith(D) and os.path.exists(e) else m if f.startswith(M) and os.path.exists(m) else f
def state(g): return {f: key(f) for p in g for f in map(longer, sorted(glob.glob(p))) if os.path.isfile(f) and not f.endswith((".part", ".tmp", ".new"))}
def dst(f): return S + ("/derived/" if f.startswith((D, A + "/data/staging_edge/")) else "/models/" if f.startswith((M, X, W)) else "/mesh/") + os.path.basename(f)
def copy(f, t):
    """Station meshes and the Hong Kong and Macau models are replaced whole by their modules, so a hard link is safe and costs no space.
    Everything else may be rewritten in place and is copied."""
    if os.path.exists(t + ".new"): os.remove(t + ".new")
    if f.startswith((H, M + "hk_", M + "mo_", A + "/data/staging_edge/")):
        try: os.link(f, t + ".new"); os.replace(t + ".new", t); return
        except OSError: pass
    shutil.copy2(f, t + ".new"); os.replace(t + ".new", t)
def prepared(f):
    """Tables that lightprep.py and decks.py write into the copy. They stay as long as they are not older than their source: the ones in the package belong
    to the delivered tiles, and a new run would not give the same lamps."""
    b = os.path.basename(f)
    if b.startswith("dk_"): return True
    q = {"lights_r.npy": "lights.npy", "port_r.npy": "port_items.npy", "signs_r.npy": "signs.npy"}.get(b)
    if q and os.stat(f).st_mtime_ns < os.stat(f"{S}/derived/{q}").st_mtime_ns: print(b, "is older than", q, "and is removed: run src/renderer/lightprep.py"); return False
    return bool(q)
if LIST:
    tot = 0
    for g in GROUPS:
        a = state(g); tot += sum(v[0] for v in a.values()); print(f"# {os.path.relpath(g[0], A)}: {len(a)} files, {sum(v[0] for v in a.values()) / 1e6:.0f} MB, newest {time.strftime('%d %b %H:%M:%S', time.gmtime(max([v[1] for v in a.values()] or [0]) / 1e9))} UTC")
        for f, (n, t) in a.items(): print(f"{n:>12} {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t / 1e9))} {os.path.relpath(f, A)}")
    print(f"# total {tot / 1e9:.2f} GB"); sys.exit()
for d in ("derived", "models", "mesh", "cache"): os.makedirs(f"{S}/{d}", exist_ok=True)
keep = set(); bad = 0
for g in GROUPS:
    for k in range(20):
        try:
            a = state(g); n = 0
            if any("signs" in p for p in g) and os.path.getmtime(D + "signs_text.npy") < os.path.getmtime(D + "signs.npy"): subprocess.run([sys.executable, A + "/src/renderer/signtext.py"], check=True, capture_output=True)
            if any("bld_" in p for p in g): subprocess.run([sys.executable, A + "/src/renderer/prep.py"], check=True, capture_output=True); copy(A + "/data/tmp_renderer/bld_ids.npy", S + "/cache/bld_ids.npy")
            for f in a:
                if not os.path.exists(dst(f)) or key(dst(f)) != a[f]: copy(f, dst(f)); n += 1
            whole = len(g) == 1 and g[0].endswith("/*")  # models and meshes are written one by one, each file atomically
            if state(g) == a and (whole or not a or max(m for _, m in a.values()) < (time.time() - 5) * 1e9): keep |= {dst(f) for f in a}; print(os.path.basename(g[0]), len(a), "files,", n, "copied", flush=True); break
        except (OSError, subprocess.CalledProcessError) as e: print("retry:", e)
        time.sleep(10)
    else: print("NOT QUIET:", g[0]); bad = 1
if not bad:
    for d in ("derived", "models", "mesh"):
        for f in os.listdir(f"{S}/{d}"):
            if f"{S}/{d}/{f}" not in keep and not prepared(f"{S}/{d}/{f}"): os.remove(f"{S}/{d}/{f}")
    import numpy as np; o, n = np.load(S + "/cache/bld_ids.npy"), len(np.load(S + "/derived/bld_items.npy", mmap_mode="r"))
    if n > len(o): np.save(S + "/cache/bld_ids.npy", np.r_[o, np.zeros((n - len(o), o.shape[1]), o.dtype)])   # buildings of the page corners belong to no model
    subprocess.run([sys.executable, A + "/src/renderer/oldroad.py", S + "/derived", "--go"], check=True)   # old patrol road in the border river
    subprocess.run([sys.executable, A + "/src/renderer/grassroof.py", S + "/derived"], check=True)   # buildings with a lawn as roof
    subprocess.run([sys.executable, A + "/src/renderer/drivesides.py", S + "/derived"], check=True)   # mainland roads along the Macau border
    subprocess.run([sys.executable, A + "/src/renderer/fixpeople.py", "--apply", S + "/mesh"], check=True)   # figures beside their floor
    print(time.strftime("snapshot complete %F %T"))
sys.exit(bad)
