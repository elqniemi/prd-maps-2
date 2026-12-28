"""Regression tests: (1) projection agrees with src/common/proj.py, (2) tiles are seam-free: the same window rendered with
different tile sizes and window offsets gives identical pixels. Run: python3 src/renderer/tests/test_renderer.py"""
import json, os, subprocess, sys, tempfile, numpy as np
from PIL import Image
A = "/home/user/prd-atlas"; sys.path.insert(0, A + "/src"); from common.proj import Camera, ll2xy
R = os.environ.get("ATLASR_BIN", A + "/data/tmp_renderer/atlasr_final"); T = tempfile.mkdtemp(dir=A + "/data/tmp_renderer"); import shutil; R = shutil.copy(R, T + "/atlasr")
S = os.environ.get("ATLASR_SNAP", A + "/data/tmp_renderer/snap")  # frozen inputs (snapshot.py): other modules may write new files during the test
LIVE = dict(dir=A + "/data/derived", models=A + "/data/models", stations=A + "/data/stations/mesh", cache=A + "/data/tmp_renderer/livecache") if "ATLASR_LIVE" in os.environ else None  # earthworks windows on the current data
def scene(name, **k):
    k["data"] = LIVE if LIVE and name.startswith(EARTH) else dict(dir=S + "/derived", models=S + "/models", stations=S + "/mesh", cache=S + "/cache")
    p = f"{T}/{name}.json"; json.dump(k, open(p, "w")); return p
def projection():
    for h, phi, S, ve, u0, v0 in [(12, 55, 100, 1.6, 0, 0), (190, 20, 14, 1.0, 5000, -3000), (300, 75, 30, 2.0, -100, 900)]:
        p = scene("p", camera=dict(heading=h, phi=phi, S=S, ve=ve, u0=u0, v0=v0)); c = Camera(h, phi, S, ve, u0, v0)
        for lon, lat, z in [(114.1585, 22.2855, 0), (113.32, 23.11, 600), (112.4, 21.9, -30), (114.95, 23.9, 900)]:
            q = [float(x) for x in subprocess.run([R, "project", p, str(lon), str(lat), str(z)], capture_output=True, text=True, check=True).stdout.split()]
            x, y = ll2xy(lon, lat); e = np.array(c.page(x, y, z)) - q[:2]; assert abs(e).max() < 2e-4, (h, lon, lat, e); assert abs(np.array([x, y]) - q[2:]).max() < 0.01, (x, y, q)
    print("projection ok")
FAIL = []
EARTH = ("portal", "railportal", "cutting", "fill")
def seams(*only):
    for nm, cam, m, ctr in [("map", dict(S=100), 6.4, dict(lon=114.16, lat=22.285, w_mm=70, h_mm=50)), ("wall", dict(S=20), 1.6, dict(lon=114.165, lat=22.288, w_mm=90, h_mm=60)), ("city", dict(S=5), 0.4, dict(lon=114.1695, lat=22.2955, w_mm=90, h_mm=60)), ("hills", dict(S=20), 1.6, dict(lon=114.185, lat=22.352, w_mm=70, h_mm=50)), ("inset", dict(S=12, heading=200, phi=35), 1.0, dict(lon=114.1585, lat=22.284, w_mm=70, h_mm=50)), ("cut", dict(S=5), 0.4, dict(lon=114.165, lat=22.279, w_mm=60, h_mm=48)),
        # large objects seen from small tiles: port cranes and containers, tall chimneys, a suspension bridge, a stadium roof, the wheel
        ("port", dict(S=5), 0.4, dict(lon=114.1235, lat=22.3435, w_mm=110, h_mm=70)), ("stack", dict(S=5), 0.4, dict(lon=113.9195, lat=22.3765, w_mm=90, h_mm=110)), ("bridge", dict(S=5), 0.4, dict(lon=114.0790, lat=22.3515, w_mm=110, h_mm=90)),
        ("stadium", dict(S=5), 0.4, dict(lon=114.1925, lat=22.3250, w_mm=100, h_mm=70)), ("wheel", dict(S=5), 0.4, dict(lon=114.1615, lat=22.2860, w_mm=70, h_mm=50)), ("harbour", dict(S=20), 1.6, dict(lon=114.1500, lat=22.3000, w_mm=110, h_mm=80)),
        # tunnel mouths of a road and a railway, a road cutting, a road on fill
        ("portal", dict(S=5), 0.4, dict(x=-24411.0, y=-42375.0, w_mm=70, h_mm=56)), ("portal_wall", dict(S=20), 1.6, dict(x=-24330.0, y=-42370.0, w_mm=50, h_mm=40)), ("cutting", dict(S=5), 0.4, dict(x=74215.0, y=13092.0, w_mm=70, h_mm=50)), ("fill", dict(S=5), 0.4, dict(x=-81571.0, y=-54790.0, w_mm=70, h_mm=50)),
        # depth lines on almost flat seabed (one follows the mean depth, one changes between both rules)
        ("depth", dict(S=20), 1.6, dict(x=583.0, y=-71844.0, w_mm=110, h_mm=80)), ("depth_step", dict(S=20), 1.6, dict(x=10.0, y=-27565.0, w_mm=110, h_mm=80)),
        # water at many levels: fish ponds in Shunde and Zhongshan, a reservoir
        ("solar", dict(S=20), 1.6, dict(x=-104900.0, y=57600.0, w_mm=90, h_mm=70)),
        ("ponds", dict(S=20), 1.6, dict(x=-76000.0, y=-10000.0, w_mm=110, h_mm=80)), ("ponds_far", dict(S=20), 3.2, dict(x=-94750.0, y=-92200.0, w_mm=200, h_mm=140)), ("reservoir", dict(S=20), 1.6, dict(lon=114.147, lat=22.385, w_mm=110, h_mm=80))]:
        if only and nm not in only: continue
        I = []; full = nm in ("cut", "inset") or nm.startswith(EARTH); K = ["lines", "uc", "planned", "ghost"] if full else []; X = []  # full: also open stations and network layers
        for tile in (700, 190):
            s = scene(f"{nm}{tile}", camera=cam, center=ctr, m_per_px=m, ss=2, tile=tile, out=dict(symbols=K), look=dict(light=["day", "night"]), layers=dict(stations=nm == "cut")); o = f"{T}/{nm}{tile}.png"; subprocess.run([R, "render", s, "--out", o], check=True, capture_output=True); I.append([np.asarray(Image.open(o)).astype(int), np.asarray(Image.open(o[:-4] + "_z.png")).astype(int), np.asarray(Image.open(o[:-4] + "_id.png")).astype(int)])
            X.append({k: np.asarray(Image.open(f"{o[:-4]}_{k}.png")).astype(int) for k in ["night"] + K})
        for k in X[0]:
            e = abs(X[0][k] - X[1][k]).max(-1); print(" ", nm, k, "max diff", e.max(), "pixels>2:", (e > 2).sum()); FAIL.extend([(nm, k)] if (e > 2).mean() >= 1e-4 else []); assert k == "night" or nm != "cut" or k in ("uc", "planned") or X[0][k].any(), ("empty layer", k)
        d = abs(I[0][0] - I[1][0]).max(-1); z = abs(I[0][1] - I[1][1]); i = (I[0][2] != I[1][2]).any(-1)
        print(nm, d.shape, "rgb max diff", d.max(), "pixels>2:", (d > 2).sum(), "z>1:", (z > 1).sum(), "id:", i.sum()); Image.fromarray((np.minimum(d * 20, 255)).astype("u1")).save(f"{T}/{nm}_diff.png"); ys, xs = np.nonzero(d > 2); print("  where", list(zip(xs, ys))[:6])
        bad = (d > 2).mean() >= 1e-4 or i.mean() >= 1e-4; FAIL.extend([nm] if bad else [])
    assert not FAIL, ("seams", FAIL); print("seams ok")
projection()
try: seams(*sys.argv[1:])
finally: os.environ.get("KEEP") or shutil.rmtree(T)
