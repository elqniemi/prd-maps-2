"""Apron light of the airports (rule, q 2): the masts of the lamp table stand on a grid of 95 m, also in the middle of the stands; no positions are mapped.
snapshot/derived/{lights_r,ar_*,ln_*,bld_*}.npy -> lights_r.npy: these lamps (kind 3, 90,000 lm) become masts of 24 m along the apron edge, about 85 m apart,
at least 62 m from the centre line of taxiways and runways, each with a visible lamp and four pools of light towards the stands (kind 10, see portlight.py)."""
import os, sys
import numpy as np, shapely
A = "/home/user/prd-atlas"; sys.path[:0] = [A + "/src/common", A + "/src/renderer"]
from portlight import thin, near_building
S = os.environ.get("SNAP", A + "/data/tmp_renderer/snap/"); D = S + "derived/"
def run():
    L = np.load(D + "lights_r.npy"); old = (L["kind"] == 3) & (L["power"] > 1e4)
    if not old.any(): print("apron light: done before"); return
    I = np.load(D + "ar_items.npy"); R = np.load(D + "ar_rings.npy", mmap_mode="r"); V = np.load(D + "ar_verts.npy", mmap_mode="r"); G = []
    for i in np.flatnonzero(I["cls"] == 16):
        r = [np.array(V[int(o):int(o) + int(n)], float) for o, n in (R[k] for k in range(int(I["ring0"][i]), int(I["ring0"][i]) + int(I["nring"][i])))]
        if len(r[0]) > 2: G.append(shapely.make_valid(shapely.Polygon(r[0], [h for h in r[1:] if len(h) > 2])))
    U = shapely.unary_union([g.buffer(4) for g in G]).buffer(-4); P = np.c_[L["x"][old], L["y"][old]].astype(float); U = [g for g in (U.geoms if hasattr(U, "geoms") else [U]) if g.area > 8000 and shapely.contains_xy(g.buffer(5), P[:, 0], P[:, 1]).any()]   # only aprons that had lamps
    J = np.load(D + "ln_items.npy", mmap_mode="r"); W = np.load(D + "ln_verts.npy", mmap_mode="r"); b = shapely.unary_union(U).bounds
    way = [shapely.LineString(np.array(W[int(J["v0"][i]):int(J["v0"][i]) + int(J["nv"][i])], float)[:, :2]) for i in np.flatnonzero(np.isin(J["cls"], (20, 21))) if J["nv"][i] > 1]; T = shapely.STRtree(way); out = []
    for g in U:
        for r in [g.exterior] + list(g.interiors):
            if r.length < 60: continue
            s = np.arange(0, r.length, 8.0); q = shapely.line_interpolate_point(r, s); e = shapely.line_interpolate_point(r, (s + 2) % r.length); p, e = shapely.get_coordinates(q), shapely.get_coordinates(e); d = e - p; d /= np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            n = np.c_[-d[:, 1], d[:, 0]]; ins = shapely.contains_xy(g, *(p + 3 * n).T); n[~ins] *= -1; deep = shapely.contains_xy(g, *(p + 40 * n).T); out.append(np.c_[p + 1.5 * n, n][deep])
    m = np.concatenate(out); far = shapely.STRtree(shapely.points(m[:, :2])); near = np.zeros(len(m), bool); near[np.unique(far.query(np.array(way), predicate="dwithin", distance=62.0)[1])] = True; m = m[~near]; b = np.load(D + "bld_items.npy", mmap_mode="r"); m = m[~near_building(m[:, :2], b, 1.0)[0]]; m = thin(m, 85.0, 11)
    from scipy.spatial import cKDTree
    z = L["z"][old][cKDTree(P).query(m[:, :2])[1]]; c = [float(L[k][old][0]) for k in "rgb"]; new = []
    def lamp(x, y, pw, h, dot): r = np.zeros(len(x), L.dtype); r["x"], r["y"], r["z"], r["power"], r["dirx"], r["diry"] = x, y, z, pw, h, dot; r["r"], r["g"], r["b"] = c; r["kind"], r["q"] = 10, 2; new.append(r)
    lamp(m[:, 0], m[:, 1], 1.0, 8.0, 12.0)
    for a, r, w in ((-62, 26, 44000), (62, 26, 44000), (-24, 52, 38000), (24, 52, 38000)): a = np.radians(a); o = m[:, :2] + r * np.c_[m[:, 2] * np.cos(a) - m[:, 3] * np.sin(a), m[:, 2] * np.sin(a) + m[:, 3] * np.cos(a)]; lamp(o[:, 0], o[:, 1], w, 36.0, 0.0)
    # yard masts beside the aprons (grid of 120 m, no visible lamp so far): the same light with its lamp
    y = (L["kind"] == 4) & (L["power"] > 1e5); k = np.flatnonzero(y); k = k[shapely.dwithin(shapely.unary_union(U), shapely.points(np.c_[L["x"][k], L["y"][k]].astype(float)), 400)]; yard = L[k].copy(); yard["kind"] = 10; yard["dirx"] = 33.0; yard["diry"] = 12.0; new.append(yard); old[k] = True
    np.save(A + "/data/tmp_renderer/apron_pos.npy", np.r_[P, m[:, :2]].astype("f4")); L = np.concatenate([L[~old]] + new); np.save(D + "lights_r.tmp.npy", L); os.replace(D + "lights_r.tmp.npy", D + "lights_r.npy"); print("apron light: masts", len(m), "instead of a grid, yard masts with lamp", len(yard), "lamps left out", int(old.sum()), "aprons", len(U), "lamps", len(L))
if __name__ == "__main__": run()
