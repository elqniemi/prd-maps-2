"""Freeze all renderer inputs, so that a long render never mixes old and new data.
python3 snapshot.py [target]   copies changed files only. Files that belong together (all bld_*, all ln_*, ...) are
copied as a group and repeated until none of them changed during the copy.
File times are kept, so tile fingerprints stay valid. Scenes use it with data = dict(dir=<target>/derived, models=<target>/models,
stations=<target>/mesh, cache=<target>/cache)."""
import glob, os, shutil, subprocess, sys, time
A = "/home/user/prd-atlas"; S = sys.argv[1] if len(sys.argv) > 1 else A + "/data/tmp_renderer/snap"
D, M, H = A + "/data/derived/", A + "/data/models/", A + "/data/stations/mesh/"
GROUPS = [[D + "bld_*.npy", D + "bld_lm.json"], [D + "bridge_nopier.json"], [D + "ln_*.npy"], [D + "ar_*.npy"], [D + "pt_*.npy"], [D + "hks_*.npy"], [D + "rail*"], [D + "lights*"], [D + "signs*"], [D + "dem_hk5.tif", D + "dem_10.tif", D + "dem_30.tif"],
    [D + "landcover_10.tif", D + "land_mask_10.tif"], [D + "canopy_4.tif"], [D + "albedo_10.tif"], [D + "night_30.tif"], [M + "*"], [H + "*"]]
def key(f): s = os.stat(f); return s.st_size, s.st_mtime_ns
def state(g): return {f: key(f) for p in g for f in sorted(glob.glob(p)) if os.path.isfile(f) and not f.endswith((".part", ".tmp", ".new"))}
def dst(f): return S + ("/derived/" if f.startswith(D) else "/models/" if f.startswith(M) else "/mesh/") + os.path.basename(f)
def copy(f, t): shutil.copy2(f, t + ".new"); os.replace(t + ".new", t)
for d in ("derived", "models", "mesh", "cache"): os.makedirs(f"{S}/{d}", exist_ok=True)
keep = set(); bad = 0
for g in GROUPS:
    for k in range(20):
        try:
            a = state(g); n = 0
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
            if f"{S}/{d}/{f}" not in keep: os.remove(f"{S}/{d}/{f}")
    print(time.strftime("snapshot complete %F %T"))
sys.exit(bad)
