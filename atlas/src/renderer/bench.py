"""Speed and quality gate. bench.py ref BIN: render the reference tiles; bench.py run BIN NAME: render again, compare with the
reference (mean and 99.9 percentile of the largest channel difference), report CPU seconds per tile without start-up, wall time, peak memory."""
import json, os, re, subprocess, sys, time, shutil, numpy as np
from PIL import Image
A = "/home/user/prd-atlas"; T = A + "/data/tmp_renderer/bench"; sys.path.insert(0, A + "/src/common"); from proj import ll2xy
U0, V0, G = -157286.4, 104857.6, 1024
from math import sin, cos, radians
def tile(lon, lat, m):
    x, y = map(float, ll2xy(lon, lat)); h, p = radians(12), radians(55); u = x * cos(h) - y * sin(h); v = (x * sin(h) + y * cos(h)) * sin(p); return int((u - U0) // (G * m)), int((V0 - v) // (G * m))
P = {"city": (0.4, 5, "base", dict(kowloon=(114.1700, 22.3185), futian=(114.0560, 22.5350), znt=(113.3215, 23.1180), hills=(114.1850, 22.3520), estate=(114.2262, 22.3122))),
     "cut": (0.4, 5, "cut", dict(admiralty=(114.1650, 22.2790))),
     "wall": (1.6, 20, "base", dict(kowloon=(114.1700, 22.3185), farm=(113.1500, 22.8000), sea=(113.8000, 22.3000), hills=(114.1850, 22.3520), futian=(114.0560, 22.5350)))}
SNAP = os.environ.get("BENCH_SNAP", "snap")  # frozen inputs below data/tmp_renderer
BRIEF = 'BENCH_BRIEF' in os.environ
SET = os.environ.get('BENCH_SET', '').split()
EX = json.loads(os.environ.get('BENCH_LOOK', '{}'))
TOP = json.loads(os.environ.get('BENCH_TOP', '{}'))
def run(b, out, which, threads):
    R = {}
    for n, (m, S, k, L) in P.items():
        if which and n not in which: continue
        d = f"{T}/{out}/{n}"; os.environ.get("BENCH_KEEP") or shutil.rmtree(d, ignore_errors=True); os.makedirs(d, exist_ok=True); t = {q: tile(*ll, m) for q, ll in L.items()}
        json.dump({"grids": {q: dict(folder=n, m_per_px=m, S=S, runs=[[r, c, c]]) for q, (c, r) in t.items()}}, open(f"{d}/tiles.json", "w"))
        s = dict(camera=dict(S=S, u0=U0, v0=V0), m_per_px=m, ss=2, tile=G, out=dict(dir=d, prefix="t", grid=G, jpeg=97, aux=True, aux_div=4, id=False, symbols=["lines", "uc", "planned", "ghost", "ghost_uc", "ghost_planned"], tiles=f"{d}/tiles.json", set=[q for q in t if not SET or q in SET]),
                 layers=dict(stations=k == "cut"), look=dict(light=["day", "night"], **EX), data=dict(dir=A + "/data/tmp_renderer/" + SNAP + "/derived", models=A + "/data/tmp_renderer/" + SNAP + "/models", stations=A + "/data/tmp_renderer/" + SNAP + "/mesh", cache=A + "/data/tmp_renderer/" + SNAP + "/cache", mesh_cache_mb=600))
        s.update(TOP); json.dump(s, open(f"{d}/scene.json", "w")); w = time.time(); r = subprocess.run([b, "render", f"{d}/scene.json", "--threads", str(threads)], capture_output=True, text=True, env=dict(os.environ, ATLASR_MEM="1", MALLOC_ARENA_MAX="2")); w = time.time() - w
        open(f"{d}/log", "w").write(r.stderr); 
        if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
        q = [(int(a), float(c), g) for a, c, g in re.findall(r"mem +(\d+) MB +([\d.]+) cpu-s +(.*)", r.stderr)]; ends = [c for _, c, g in q if g.startswith("saved") or g.startswith("tile done")]; R[n] = dict(wall=w, peak=max([a for a, _, _ in q] or [0]), cpu=q[-1][1] if q else 0, tiles=t)
        print(f"{n}: wall {w:.1f} s, worker {R[n]['cpu']:.1f} cpu-s for {len(t)} tiles = {R[n]['cpu'] / len(t) / (G * G / 1e6):.2f} cpu-s/Mpx, peak {R[n]['peak']} MB", flush=True)
        phase = {}; last = 0
        for _, c, g in q: g = "models+gather" if g.startswith("gathered") else g.split(",")[0]; phase[g] = phase.get(g, 0) + max(0, c - last); last = c
        print("   ", ", ".join(f"{g} {c:.1f}" for g, c in phase.items()), flush=True)
    return R
def diff(a, b):
    ok = True; tot = {}
    for n, (m, S, k, L) in P.items():
        if not os.path.isdir(f"{T}/{b}/{n}"): continue
        for q, ll in L.items():
            c, r = tile(*ll, m)
            for f in ("t", "tn", "lines", "ghost"):
                e = "jpg" if f[0] == "t" else "png"; x, y = [f"{T}/{s}/{n}/{f}_{c}_{r}.{e}" for s in (a, b)]
                if not os.path.exists(x) and not os.path.exists(y): continue
                if os.path.exists(x) != os.path.exists(y): print("MISSING", n, q, f); ok = False; continue
                i, j = [np.asarray(Image.open(z).convert("RGBA" if e == "png" else "RGB")).astype(int) for z in (x, y)]; d = abs(i - j).max(-1); g = d.mean() < 0.5 and np.percentile(d, 99.9) < 8; ok &= bool(g)
                tot.setdefault((n, f), []).append((d.mean(), np.percentile(d, 99.9), abs(i.mean((0, 1)) - j.mean((0, 1))).max()))
                if not g or not BRIEF: print(f"  {n:5} {q:9} {f:6} mean {d.mean():.3f} p99.9 {np.percentile(d, 99.9):.0f} max {d.max()}{'' if g else '   <-- over the limit'}")
    for (n, f), v in tot.items():
        if f[0] == "t": print(f"  {n:5} {f:3} average: mean {np.mean([a[0] for a in v]):.3f} p99.9 {np.mean([a[1] for a in v]):.1f} shift of the mean colour {np.max([a[2] for a in v]):.2f}")
    print("QUALITY OK" if ok else "QUALITY: differences over the limit")
def lum(a): return a @ np.array([0.2126, 0.7152, 0.0722])
def stats(d, sg, m): return (np.sqrt((sg[m] ** 2).mean()), np.percentile(d[m], 99.9)) if m.any() else (0, 0)
def gate(t, a, b, t2=None):
    """error of the new version b and of the approved version a against converged pictures t, for the whole tile, for edges and window
    patterns, and for smooth areas. Rule set by the project lead: RMSE not larger in any class; p99.9 not larger, or one grey level larger
    if the RMSE of that class is not larger and p99.9 pooled over all tiles of the scale is not larger either; shift of the mean over any
    256 px region at most 0.1 above the approved version's; no 2 x 2 pattern. t2: converged pictures of the new version, where
    what is drawn has changed as well; each version is then measured against its own converged pictures"""
    ok = True; C = ("all", "edges", "smooth"); pool = {}; one = []
    for n, (m, S, k, L) in P.items():
        for q, ll in L.items():
            c, r = tile(*ll, m)
            for f in ("t", "tn"):
                z = [f"{T}/{s}/{n}/{f}_{c}_{r}.jpg" for s in (t, a, b, t2 or t)]
                if not os.path.exists(z[0]) or not os.path.exists(z[2]) or not os.path.exists(z[3]): continue
                x = [np.asarray(Image.open(i).convert("RGB")).astype(float) for i in z]; o = []; AA = []
                for i in (0, 3): gy, gx = np.gradient(lum(x[i])); e = np.hypot(gx, gy) > 6; AA.append((np.ones_like(e), e, ~e))
                for w, v in enumerate(x[1:3]):
                    s = v - x[0 if w == 0 else 3]; A = AA[w]; d = abs(s).max(-1); sm = s.mean(-1); reg = max(abs(s[i:i + 256, j:j + 256].mean((0, 1))).max() for i in range(0, G, 256) for j in range(0, G, 256)); par = np.ptp([abs(sm[i::2, j::2]).mean() for i in (0, 1) for j in (0, 1)])
                    o.append(([stats(d, s, g) for g in A], reg, par)); [pool.setdefault((m, f, h, w), []).append(d[g]) for h, g in zip(C, A)]
                bad = []
                for h, u, v in zip(C, o[0][0], o[1][0]):
                    if v[0] > u[0]: bad.append(h + " RMSE")
                    if v[1] > u[1]:
                        if v[1] <= u[1] + 1 and v[0] <= u[0]: one.append((m, q, f, h))
                        else: bad.append(h + " p99.9")
                if o[1][1] > o[0][1] + 0.1: bad.append("shift")
                if o[1][2] > o[0][2] + 0.05: bad.append("2x2 pattern")
                ok &= not bad; print(f"  {n:5} {q:9} {f:3} " + " | ".join(", ".join(f"{h} {v[0]:.2f}/{v[1]:.0f}" for h, v in zip(C, u)) + f", shift {g:.2f}, 2x2 {p:.2f}" for u, g, p in o) + ("   <-- " + ", ".join(bad) if bad else ""))
    for n, f, h in sorted({k[:3] for k in pool}):
        u, v = [np.percentile(np.concatenate(pool[n, f, h, w]), 99.9) for w in (0, 1)]; need = [z for z in one if (z[0], z[2], z[3]) == (n, f, h)]; bad = need and v > u; ok &= not bad
        print(f"  {n} m/px {f:3} {h:6} p99.9 pooled over {len(pool[n, f, h, 0])} tiles: {u:.1f} -> {v:.1f}" + (f", one level higher in {', '.join(z[1] for z in need)}" if need else "") + ("   <-- pooled value larger" if bad else ""))
    print("GATE OK" if ok else "GATE FAILED")
if __name__ == "__main__":
    if sys.argv[1] == "ref": run(sys.argv[2], "ref", sys.argv[3:], 1)
    elif sys.argv[1] == "only": run(sys.argv[2], sys.argv[3], sys.argv[4:], 1)
    elif sys.argv[1] == "run": run(sys.argv[2], sys.argv[3], sys.argv[5:], int(sys.argv[4]) if len(sys.argv) > 4 else 1); diff("ref", sys.argv[3])
    elif sys.argv[1] == "gate": gate(*sys.argv[2:6])
    else: diff(sys.argv[2], sys.argv[3])
    print("BENCH_DONE")
