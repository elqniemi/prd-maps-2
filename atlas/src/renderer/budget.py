"""Time budget of the page grids: budget.py BIN [THREADS] [N] renders N tiles spread evenly over every grid of products/tiles.json (base, and cut where
a station opening lies in the tile) and prints CPU seconds per Mpx and CPU hours per product. Samples are not kept."""
import json, os, re, resource, shutil, subprocess, sys, glob, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bench import A, T, U0, V0, ll2xy
from math import sin, cos, radians
B = sys.argv[1]; TH = sys.argv[2] if len(sys.argv) > 2 else "1"; N = int(sys.argv[3]) if len(sys.argv) > 3 else 5; G = json.load(open(A + "/src/carto/products/tiles.json"))["grids"]; SN = A + "/data/tmp_renderer/snap"
def boxes():
    o = []
    for p in glob.glob(SN + "/mesh/*_cut.json"):
        q = json.load(open(p)); P = [c for r in find(q) for c in r]
        if P: o.append((min(a[0] for a in P), max(a[0] for a in P), min(a[1] for a in P), max(a[1] for a in P)))
    return o
def find(q): return [r for p in q.get("lip") or [] for r in p]
S = []; h, ph = radians(12), radians(55)
for x0, x1, y0, y1 in boxes():
    P = [(x * cos(h) - y * sin(h), (x * sin(h) + y * cos(h)) * sin(ph)) for x in (x0, x1) for y in (y0, y1)]; S.append((min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P) - 25, max(p[1] for p in P) + 5))
tot = 0
for n, g in G.items():
    m = g["m_per_px"]; w = 2048 * m; L = [(r, c) for r, a, b in g["runs"] for c in range(a, b + 1)]
    C = [(r, c) for r, c in L if any(U0 + c * w < s[1] and U0 + (c + 1) * w > s[0] and V0 - r * w > s[2] and V0 - (r + 1) * w < s[3] for s in S)] if m <= 1.6 else []
    for k, l in (("base", L), ("cut", C)):
        if not l: continue
        z = [l[int((i + 0.5) * len(l) / min(N, len(l)))] for i in range(min(N, len(l)))]; d = f"{T}/budget"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
        json.dump({"grids": {n: dict(folder=n, m_per_px=m, S=g["S"], runs=[[r, c, c] for r, c in z])}}, open(d + "/tiles.json", "w")); s = json.load(open(f"{T}/ref/{'cut' if k == 'cut' else 'city'}/scene.json"))
        s.update(camera=dict(S=g["S"], u0=U0, v0=V0), m_per_px=m); s["out"].update(dir=d, grid=2048, tiles=d + "/tiles.json", set=[n], ribbon_mm=g["ribbon_mm"], jpeg=90); json.dump(s, open(d + "/scene.json", "w")); t = time.time()
        go = lambda: subprocess.run([B, "render", d + "/scene.json", "--threads", TH], capture_output=True, text=True, env=dict(os.environ, ATLASR_MEM="1", ATLASR_MAXMB=os.environ.get("SCALE_MB", "2800"), MALLOC_ARENA_MAX="4")); cp = lambda: sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2])
        a = cp(); r = go(); b = cp(); t = time.time() - t
        if r.returncode: print(r.stderr[-800:]); sys.exit(1)
        go(); c = (b - a) - (cp() - b)  # the second run finds everything finished: start-up only
        pk = max([int(a) for a in re.findall(r"mem +(\d+) MB", r.stderr)] or [0])
        by = sum(os.path.getsize(f) for f in glob.glob(d + f"/**/*", recursive=True) if f.endswith(("jpg", "png"))) / len(z) / 1e6
        e = c / len(z) / (2048 * 2048 / 1e6); H = e * len(l) * 4.194304 / 3600; tot += H; print(f"{n:11} {k:4} {m} m/px {len(l):5} tiles {len(l) * 4.194304:7.0f} Mpx  {e:5.2f} CPU s/Mpx  {H:5.2f} CPU h  peak {pk} MB  {by:.1f} MB/tile", flush=True)
print(f"total {tot:.1f} CPU h"); shutil.rmtree(d); print("BUDGET_DONE")
