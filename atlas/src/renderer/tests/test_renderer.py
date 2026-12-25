"""Regression tests: (1) projection agrees with src/common/proj.py, (2) tiles are seam-free: the same window rendered with
different tile sizes and window offsets gives identical pixels. Run: python3 src/renderer/tests/test_renderer.py"""
import json, os, subprocess, sys, tempfile, numpy as np
from PIL import Image
A = "/home/user/prd-atlas"; sys.path.insert(0, A + "/src"); from common.proj import Camera, ll2xy
R = os.environ.get("ATLASR_BIN", A + "/data/tmp_renderer/target/release/atlasr"); T = tempfile.mkdtemp(dir=A + "/data/tmp_renderer"); import shutil; R = shutil.copy(R, T + "/atlasr")
S = os.environ.get("ATLASR_SNAP", A + "/data/tmp_renderer/snap")  # frozen inputs (snapshot.py): other modules may write new files during the test
def scene(name, **k):
    k["data"] = dict(dir=S + "/derived", models=S + "/models", stations=S + "/mesh", cache=S + "/cache")
    p = f"{T}/{name}.json"; json.dump(k, open(p, "w")); return p
def projection():
    for h, phi, S, ve, u0, v0 in [(12, 55, 100, 1.6, 0, 0), (190, 20, 14, 1.0, 5000, -3000), (300, 75, 30, 2.0, -100, 900)]:
        p = scene("p", camera=dict(heading=h, phi=phi, S=S, ve=ve, u0=u0, v0=v0)); c = Camera(h, phi, S, ve, u0, v0)
        for lon, lat, z in [(114.1585, 22.2855, 0), (113.32, 23.11, 600), (112.4, 21.9, -30), (114.95, 23.9, 900)]:
            q = [float(x) for x in subprocess.run([R, "project", p, str(lon), str(lat), str(z)], capture_output=True, text=True, check=True).stdout.split()]
            x, y = ll2xy(lon, lat); e = np.array(c.page(x, y, z)) - q[:2]; assert abs(e).max() < 2e-4, (h, lon, lat, e); assert abs(np.array([x, y]) - q[2:]).max() < 0.01, (x, y, q)
    print("projection ok")
def seams(*only):
    for nm, cam, m, ctr in [("map", dict(S=100), 6.4, dict(lon=114.16, lat=22.285, w_mm=70, h_mm=50)), ("wall", dict(S=20), 1.6, dict(lon=114.165, lat=22.288, w_mm=90, h_mm=60)), ("city", dict(S=5), 0.4, dict(lon=114.1695, lat=22.2955, w_mm=90, h_mm=60)), ("hills", dict(S=20), 1.6, dict(lon=114.185, lat=22.352, w_mm=70, h_mm=50)), ("inset", dict(S=12, heading=200, phi=35), 1.0, dict(lon=114.1585, lat=22.284, w_mm=70, h_mm=50)), ("cut", dict(S=5), 0.4, dict(lon=114.165, lat=22.279, w_mm=60, h_mm=48))]:
        if only and nm not in only: continue
        I = []; full = nm in ("cut", "inset"); K = ["lines", "uc", "planned", "ghost"] if full else []; X = []  # full: also night, open stations and network layers
        for tile in (700, 190):
            s = scene(f"{nm}{tile}", camera=cam, center=ctr, m_per_px=m, ss=2, tile=tile, out=dict(symbols=K), look=dict(light=["day", "night"] if full else ["day"]), layers=dict(stations=nm == "cut")); o = f"{T}/{nm}{tile}.png"; subprocess.run([R, "render", s, "--out", o], check=True, capture_output=True); I.append([np.asarray(Image.open(o)).astype(int), np.asarray(Image.open(o[:-4] + "_z.png")).astype(int), np.asarray(Image.open(o[:-4] + "_id.png")).astype(int)])
            X.append({k: np.asarray(Image.open(f"{o[:-4]}_{k}.png")).astype(int) for k in (["night"] + K if full else [])})
        for k in X[0]:
            e = abs(X[0][k] - X[1][k]).max(-1); print(" ", nm, k, "max diff", e.max(), "pixels>2:", (e > 2).sum()); assert (e > 2).mean() < 1e-4, ("seams", nm, k); assert k == "night" or nm != "cut" or k in ("uc", "planned") or X[0][k].any(), ("empty layer", k)
        d = abs(I[0][0] - I[1][0]).max(-1); z = abs(I[0][1] - I[1][1]); i = (I[0][2] != I[1][2]).any(-1)
        print(nm, d.shape, "rgb max diff", d.max(), "pixels>2:", (d > 2).sum(), "z>1:", (z > 1).sum(), "id:", i.sum()); Image.fromarray((np.minimum(d * 20, 255)).astype("u1")).save(f"{T}/{nm}_diff.png"); ys, xs = np.nonzero(d > 2); print("  where", list(zip(xs, ys))[:6])
        assert (d > 2).mean() < 1e-4 and i.mean() < 1e-4, "seams"
    print("seams ok")
projection(); seams(*sys.argv[1:]); import shutil; shutil.rmtree(T)
