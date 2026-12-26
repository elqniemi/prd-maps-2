"""Working light of container terminals, added to the prepared lamps (rule, q 2): snapshot/derived/{port_items,lights_r,bld_*}.npy
-> lights_r.npy (kind 10 instead of the old lamps between the stacks) and port_r.npy (port_items with the masts of these lamps).
kind 10: power as usual, dirx = height that sets the width of the pool (m), diry = strength of the lamp point, z absolute.
Masts of 32 m stand in the lanes, about 85 m apart; quay cranes have lamps under boom, girder and portal; ships of 90 m and more along
both sides of the deck; larger moored vessels an anchor light."""
import json, os, sys
import numpy as np, shapely
from scipy.spatial import cKDTree
A = "/home/user/prd-atlas"; sys.path[:0] = [A + "/src/common", A + "/src/renderer"]
from proj import ll2xy
S = os.environ.get("SNAP", A + "/data/tmp_renderer/snap/"); D = S + "derived/"
WORK, WARM = (1.12, 1.00, 0.80), (1.27, 0.97, 0.60)
CRANES = [("hk", "hk_kwai_tsing_cranes"), ("sz", "sz_yantian_cranes"), ("sz", "sz_shekou_cranes"), ("sz", "sz_dachan_cranes")] + [("gz", f"gz_nansha_port_{i}") for i in (1, 2, 3, 4)]
def thin(p, r, seed=0):
    """points at least r apart, taken in a fixed mixed order"""
    if not len(p): return p[:0]
    p = p[np.random.default_rng(seed).permutation(len(p))]; t = cKDTree(p[:, :2]); on = np.ones(len(p), bool)
    for i in range(len(p)):
        if on[i]: j = t.query_ball_point(p[i, :2], r); on[j] = False; on[i] = True
    return p[on]
def lanes(g, t):
    """free ground between the stacks of one group"""
    lo, hi = np.c_[g["x"], g["y"]].min(0) - 10, np.c_[g["x"], g["y"]].max(0) + 10; X, Y = np.meshgrid(np.arange(lo[0], hi[0], 2.5), np.arange(lo[1], hi[1], 2.5)); q = np.c_[X.ravel(), Y.ravel()]
    d, j = t.query(q, k=8, distance_upper_bound=16.0); q, d, j = q[np.isfinite(d[:, 0])], d[np.isfinite(d[:, 0])], j[np.isfinite(d[:, 0])]; ok = np.isfinite(d).sum(1) >= 5
    for k in range(8):
        f = np.isfinite(d[:, k]); b = g[np.minimum(j[:, k], len(g) - 1)]; ox, oy = q[:, 0] - b["x"], q[:, 1] - b["y"]; ok &= ~(f & (np.abs(ox * b["dx"] + oy * b["dy"]) < b["len"] / 2 + 1.3) & (np.abs(oy * b["dx"] - ox * b["dy"]) < b["wid"] / 2 + 1.3))
    return q[ok]
def near_building(m, b, d=4.0):
    """points in a building or within d m of its outline"""
    R, V = np.load(D + "bld_rings.npy", mmap_mode="r"), np.load(D + "bld_verts.npy", mmap_mode="r"); t = cKDTree(m); lo, hi = m.min(0) - 50, m.max(0) + 50; h = np.zeros(len(m), bool)
    k = np.flatnonzero((b["h"] > 1) & (b["x1"] > lo[0]) & (b["x0"] < hi[0]) & (b["y1"] > lo[1]) & (b["y0"] < hi[1])); c = np.c_[b["x0"][k] + b["x1"][k], b["y0"][k] + b["y1"][k]] / 2.0; r = np.hypot(b["x1"][k] - b["x0"][k], b["y1"][k] - b["y0"][k]) / 2 + d
    n = t.query_ball_point(c, r, return_length=True); k, c, r = k[n > 0], c[n > 0], r[n > 0]
    for i, j in zip(k, t.query_ball_point(c, r)): o, n = R[b["ring0"][i]]; g = shapely.Polygon(V[o:o + n]).buffer(d); h[j] |= shapely.contains_xy(g, m[j, 0], m[j, 1])
    return h, len(k)
def run():
    P = np.load(D + "port_items.npy"); L = np.load(D + "lights_r.npy"); L = L[L["kind"] != 10]; out = []; post = []
    def lamp(x, y, z, pw, h, dot, c): r = np.zeros(len(x), L.dtype); r["x"], r["y"], r["z"], r["power"], r["dirx"], r["diry"] = x, y, z, pw, h, dot; r["r"], r["g"], r["b"] = c; r["kind"], r["q"] = 10, 2; out.append(r)
    import rasterio
    dem = [rasterio.open(D + n) for n in ("dem_hk5.tif", "dem_10.tif")]
    def ground(x, y):
        z = np.full(len(x), np.nan)
        for q in dem:
            m = np.isnan(z); z[m] = [v[0] if v[0] != q.nodata and abs(v[0]) < 5000 else np.nan for v in q.sample(np.c_[x[m], y[m]])]
        return np.nan_to_num(z)
    # masts between the stacks
    g = P[(P["ref"] == 0) & (P["kind"] == 1)]; G = np.c_[g["x"], g["y"]].astype(float); T = cKDTree(G); n = T.query_ball_point(G, 40, return_length=True); g = g[n >= 12]; G = np.c_[g["x"], g["y"]].astype(float)
    cell = np.floor(G / 1500).astype(int); m = []
    for c in np.unique(cell, axis=0):
        k = np.flatnonzero((np.abs(G - (c + .5) * 1500) < 750 + 20).all(1)); q = lanes(g[k], cKDTree(G[k])); m.append(q[(np.floor(q / 1500).astype(int) == c).all(1)])
    m = np.concatenate(m); b = np.load(D + "bld_items.npy", mmap_mode="r"); m = m[np.random.default_rng(3).permutation(len(m))[:400000]] if len(m) > 400000 else m; q = m[~near_building(m, b)[0]]; m = thin(q, 84.0, 5); z = ground(m[:, 0], m[:, 1])
    old = (L["kind"] == 4) & (cKDTree(m).query(np.c_[L["x"], L["y"]].astype(float), distance_upper_bound=95.0)[0] < 95); say = lambda *a: print("port light:", *a, flush=True); say("masts", len(m), "old lamps replaced", int(old.sum())); L = L[~old]
    lamp(m[:, 0], m[:, 1], z + 32.0, 1.0, 8.0, 12.0, WORK); T = cKDTree(G)
    for a in np.radians([45, 135, 225, 315]):
        o = m + 25.0 * np.c_[np.cos(a), np.sin(a)]; k = T.query(o)[0] < 26; lamp(o[k, 0], o[k, 1], z[k] + 32.0, 56000.0, 27.0, 0.0, WORK)
    for w, a, e in ((0.7, 0.0, 32.0), (2.6, 31.4, 32.2)): r = np.zeros(len(m), P.dtype); r["x"], r["y"] = m.T; r["dx"] = 1; r["len"] = r["wid"] = w; r["z0"], r["z1"], r["kind"], r["q"] = a, e, 5, 2; r["rgb"] = (178, 182, 184); post.append(r)
    # quay cranes
    ix = {f: {q["slug"]: q for q in json.load(open(S + f"models/index_{f}.json"))} for f in ("hk", "sz", "gz")}; nc = 0
    for f, s in CRANES:
        q = ix[f][s]; v = np.load(S + f"models/{s}.npz")["v"].astype(float); x0, y0 = ll2xy(q["lon"], q["lat"]); w = np.c_[v[:, 0] + x0, v[:, 1] + y0, v[:, 2]]; assert q["rot"] == 0
        gz = 0.0 if q["zref"] == "msl" else float(np.median(ground(w[::200, 0], w[::200, 1]))); hi = v[:, 2].min()
        a = thin(w[(v[:, 2] > hi + 38) & (v[:, 2] < hi + 47)], 21.0, 7); lamp(a[:, 0], a[:, 1], a[:, 2] + gz - 1.0, 26000.0, 24.0, 7.0, WORK)
        a = thin(w[(v[:, 2] > hi + 11) & (v[:, 2] < hi + 18)], 13.0, 8); lamp(a[:, 0], a[:, 1], a[:, 2] + gz - 0.6, 3600.0, 11.0, 4.0, WORK); nc += len(a)
    say("crane lamps", nc)
    # ships and anchor lights
    h = P[np.isin(P["kind"], (2, 3)) & (P["ref"] == 1) & (P["len"] >= 90)]; ns = 0
    for q in h:
        a = np.arange(-0.44, 0.40, 34.0 / q["len"]) * q["len"]; a = np.r_[a, a]; o = np.repeat([-1.0, 1.0], len(a) // 2) * q["wid"] * 0.46; lamp(q["x"] + a * q["dx"] - o * q["dy"], q["y"] + a * q["dy"] + o * q["dx"], np.full(len(a), q["z1"] + 2.2), 6400.0, 16.0, 4.0, WARM); ns += len(a)
    a = P[(P["kind"] == 7) & (P["ref"] == 1)]; lamp(a["x"], a["y"], a["z1"], 260.0, 6.0, 2.4, WARM); say("deck lamps", ns, "on", len(h), "ships, anchor lights", len(a))
    # forecourts of the casino hotels
    import houselight; a = houselight.points(S, D, ll2xy, near_building, b); lamp(a[:, 0], a[:, 1], ground(a[:, 0], a[:, 1]) + 5.0, 15000.0, 9.0, 1.6, houselight.GOLD); say("forecourt lamps", len(a))
    L = np.concatenate([L] + out); np.save(D + "lights_r.tmp.npy", L); os.replace(D + "lights_r.tmp.npy", D + "lights_r.npy")
    R = np.concatenate([P] + post); R = R[np.lexsort((np.floor(R["y"] / 512), np.floor(R["x"] / 512)))]; np.save(D + "port_r.tmp.npy", R); os.replace(D + "port_r.tmp.npy", D + "port_r.npy"); say("lamps", len(L), "solids", len(R))
if __name__ == "__main__": run()
