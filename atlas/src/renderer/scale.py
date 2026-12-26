"""Thread scaling: scale.py BIN [threads ...] renders 16 units of 1024 px (2 x 2 tiles of 2048 px, day + night + network layers) of
dense city at 0.4 and of mixed land at 1.6 m/px, and prints wall time, CPU time, peak memory and tiles per hour."""
import json, os, re, resource, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from bench import A, T, U0, V0, tile
b = sys.argv[1]; th = [int(a) for a in sys.argv[2:]] or [1, 4]; G = 2048
for n, m, S, ll in (("city", 0.4, 5, (114.1700, 22.3185)), ("wall", 1.6, 20, (114.0560, 22.5350))):
    c, r = [q // 2 for q in tile(*ll, m)]
    for k in th:
        d = f"{T}/scale/{n}{k}"; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); json.dump({"grids": {n: dict(folder=n, m_per_px=m, S=S, runs=[[r, c, c + 1], [r + 1, c, c + 1]])}}, open(f"{d}/tiles.json", "w"))
        s = json.load(open(f"{T}/ref/{n}/scene.json")); s["tile"] = int(os.environ.get("SCALE_UNIT", 1024)); s["out"].update(dir=d, grid=G, tiles=f"{d}/tiles.json", set=[n]); json.dump(s, open(f"{d}/scene.json", "w"))
        u0 = resource.getrusage(resource.RUSAGE_CHILDREN); l0 = os.getloadavg()[0]; w = time.time(); q = subprocess.run([b, "render", f"{d}/scene.json", "--threads", str(k)], capture_output=True, text=True, env=dict(os.environ, ATLASR_MEM="1", ATLASR_MAXMB=os.environ.get("SCALE_MB", "2800"), MALLOC_ARENA_MAX="4")); w = time.time() - w; u = resource.getrusage(resource.RUSAGE_CHILDREN)
        if q.returncode: print(q.stderr[-1500:]); sys.exit(1)
        cpu = u.ru_utime + u.ru_stime - u0.ru_utime - u0.ru_stime; op = re.search(r"open ([\d.]+)", q.stderr); peak = max([int(a) for a in re.findall(r"mem +(\d+) MB", q.stderr)] or [0]); mp = 4 * G * G / 1e6
        print(f"{n} {k} threads: wall {w:.0f} s, CPU {cpu:.0f} s incl. start-up, {cpu / mp:.2f} CPU s/Mpx, {w / mp:.2f} wall s/Mpx, cores used {cpu / w:.1f}, peak {peak} MB, {4 * 3600 / w:.0f} tiles/h, other load before {l0:.0f}", flush=True)
print("SCALE_DONE")
