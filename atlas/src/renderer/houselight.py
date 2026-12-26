"""Warm light on the forecourts of the large casino hotels of Macau (rule, q 2): lamps of kind 10 along the foot of each house, 7 m in front of
the wall and about 15 m apart, without lamp points where they would stand in another building or in water. The place and number of the real lamps are not known.
Called by portlight.py; the light of the walls themselves is in night.json (`own`, `wash`, `face`)."""
import json, math
import numpy as np, shapely
from scipy import ndimage
MODELS = ("mo_grand_lisboa mo_hotel_lisboa mo_wynn_macau mo_mgm_macau mo_galaxy mo_venetian mo_four_seasons mo_parisian mo_londoner mo_studio_city mo_city_of_dreams mo_wynn_palace mo_mgm_cotai "
          "mo_grand_lisboa_palace mo_starworld mo_sands").split()
ROWS = (187652, 206264, 206268, 207083, 207089, 207092)   # houses without an own model: Lisboeta, Andaz, convention centre and Raffles of the Galaxy, Broadway
GOLD = (1.30, 0.96, 0.56)
def ring(poly):
    """points in front of the outline of a shape"""
    p = shapely.unary_union(poly).buffer(3).buffer(-3); o = []
    for g in getattr(p, "geoms", [p]):
        if g.area < 400: continue
        l = g.buffer(7, join_style="mitre").exterior; n = max(4, round(l.length / 15)); o += [l.interpolate((k + .5) / n, normalized=True).coords[0] for k in range(n)]
    return np.array(o)
def foot(v, f):
    """what stands on the ground: faces that begin below 9 m, as squares of 3 m"""
    t = v[f]; z0 = v[:, 2].min(); t = t[t[:, :, 2].min(1) < max(z0, 0) + 9]; lo = t[:, :, :2].min((0, 1)) - 9; n = np.ceil((t[:, :, :2].max((0, 1)) + 9 - lo) / 3).astype(int); m = np.zeros(n, bool)
    for a in np.linspace(0, 1, 25):
        for b in np.linspace(0, 1 - a, 25): k = ((t[:, 0, :2] * (1 - a - b) + t[:, 1, :2] * a + t[:, 2, :2] * b - lo) / 3).astype(int); m[k[:, 0], k[:, 1]] = 1
    m = ndimage.binary_fill_holes(ndimage.binary_closing(m, iterations=2)); i, j = np.nonzero(m); return [shapely.box(lo[0] + a * 3, lo[1] + b * 3, lo[0] + a * 3 + 3, lo[1] + b * 3 + 3) for a, b in zip(i, j)]
def points(S, D, ll2xy, near_building, b):
    ix = {m["slug"]: m for m in json.load(open(S + "models/index_hk.json"))}; R, V = np.load(D + "bld_rings.npy", mmap_mode="r"), np.load(D + "bld_verts.npy", mmap_mode="r"); o = []
    for s in MODELS:
        q, z = ix[s], np.load(S + f"models/{s}.npz"); x, y = ll2xy(q["lon"], q["lat"]); a = math.radians(q.get("rot", 0)); p = ring(foot(z["v"].astype(float) * (q.get("scale") or 1), z["f"]))
        if len(p): o.append(np.c_[x + p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a), y + p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)])
    for i in ROWS: k, n = R[b["ring0"][i]]; o.append(ring([shapely.Polygon(V[k:k + n]).buffer(0)]))
    o = np.concatenate(o); return o[~near_building(o, b, 1.0)[0]]
