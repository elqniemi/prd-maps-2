"""Decks of piers and crowns of breakwaters that the area table does not hold: snapshot/derived/dk_{items,rings,verts}.npy, same layout as ar_*, `h` = top in m above
sea level. Sources: land side of the surveyed sea wall of Hong Kong harbour (hks_ln class 127) where the land mask has water, pier lines (ln 37) and breakwater lines (38)
with the width of the table, breakwater areas (ar 43, drawn here as three steps instead of one block). Closed lines count as outlines."""
import os, sys, json, math
import numpy as np, shapely, rasterio
from rasterio import features
from scipy.spatial import cKDTree
A = "/home/user/prd-atlas/"; D = A + "data/tmp_renderer/snap/derived/"; H, P = math.radians(12), math.radians(55)
def table(p, c):
    I = np.load(D + p + "ln_items.npy", mmap_mode="r"); V = np.load(D + p + "ln_verts.npy", mmap_mode="r"); return [(int(i), np.asarray(V[I["v0"][i]:I["v0"][i] + I["nv"][i]], float), float(I["width"][i]), int(I["flags"][i])) for i in np.flatnonzero(I["cls"] == c)]
AI = np.load(D + "ar_items.npy"); AR = np.load(D + "ar_rings.npy"); AV = np.load(D + "ar_verts.npy", mmap_mode="r")
def area(i): r = [np.asarray(AV[s:s + c], float) for s, c in AR[AI["ring0"][i]:AI["ring0"][i] + AI["nring"][i]]]; return shapely.make_valid(shapely.Polygon(r[0], [q for q in r[1:] if len(q) > 2]))
def polys(g): return [q for q in shapely.get_parts(shapely.make_valid(g)) if q.geom_type == "Polygon"] if g.geom_type != "GeometryCollection" else [q for x in g.geoms for q in polys(x)]
ms = rasterio.open(D + "land_mask_10.tif"); lc = rasterio.open(D + "landcover_10.tif"); wi = [i for i in np.flatnonzero(np.isin(AI["cls"], (23, 24, 25)))]; wt = shapely.STRtree(shapely.box(AI["x0"][wi], AI["y0"][wi], AI["x1"][wi], AI["y1"][wi]))
def water(b, m=40):
    """water inside a box as the renderer sees it: land mask, land cover class 1 and mapped water areas"""
    o = []; b = (b[0] - m, b[1] - m, b[2] + m, b[3] + m)
    for r, bad in ((ms, 0), (lc, 1)): w = r.window(*b).round_offsets().round_lengths(); a = (r.read(1, window=w, boundless=True, fill_value=9) == bad).astype("u1"); o += [shapely.geometry.shape(s) for s, v in features.shapes(a, mask=a == 1, transform=r.window_transform(w))]
    x = shapely.box(*b); o += [area(wi[k]).intersection(x) for k in wt.query(x)]; return shapely.union_all(o)
dem = [rasterio.open(D + f) for f in ("dem_hk5.tif", "dem_10.tif")]
def ground(p):
    x0, y0, x1, y1 = p.bounds
    for d in dem:
        b = d.bounds
        if x0 > b.left and x1 < b.right and y0 > b.bottom and y1 < b.top:
            q = np.array(p.buffer(-0.5).representative_point().coords); g = shapely.segmentize(p.exterior, 10); c = np.concatenate([q, np.array(shapely.line_interpolate_point(p.exterior, np.arange(0, p.exterior.length, 8)).tolist() and [z.coords[0] for z in shapely.line_interpolate_point(p.exterior, np.arange(0, p.exterior.length, 8))])]); xx, yy = np.meshgrid(np.arange(x0, x1, 5), np.arange(y0, y1, 5)); m = shapely.contains_xy(p, xx, yy); c = np.concatenate([c, np.c_[xx[m], yy[m]]]); v = np.array([z[0] for z in d.sample(c)], float); v = v[np.isfinite(v) & (v > -100) & (v < 60)]
            if len(v): return v
    return np.zeros(1)
out = []; have = [area(i) for i in np.flatnonzero(AI["cls"] == 11)]; tree = shapely.STRtree(have)
def put(p, cls, top, src):
    for q in polys(p):
        if q.area >= 12: out.append((q.simplify(0.1), cls, float(top), src))
def missing(p): k = tree.query(p); return shapely.difference(p, shapely.union_all([have[i].buffer(0.3) for i in k])) if len(k) else p
# sea wall: land lies on its left side
W = table("hks_", 127); L = [shapely.LineString(v[:, :2]) for _, v, _, _ in W]; net = shapely.union_all(L); ext = []
for l in L: # an open end runs on straight to the edge of the strip, so that its two sides are separate
    for a, b in ((l.coords[0], l.coords[1]), (l.coords[-1], l.coords[-2])):
        if not l.is_closed: k = math.hypot(a[0] - b[0], a[1] - b[1]) + 1e-9; ext.append(shapely.LineString([a, (a[0] + (a[0] - b[0]) / k * 17, a[1] + (a[1] - b[1]) / k * 17)]))
faces = shapely.get_parts(shapely.polygonize([shapely.union_all([net, net.buffer(16).boundary] + ext)]))
s0 = np.concatenate([np.c_[v[:-1, :2], v[1:, :2]] for _, v, _, _ in W]); e = s0[:, 2:] - s0[:, :2]; l = np.hypot(*e.T); m = l > 0.3; s0, e = s0[m], e[m] / l[m, None]; mid = (s0[:, :2] + s0[:, 2:]) / 2; nrm = np.c_[-e[:, 1], e[:, 0]] * 0.12
near = net.buffer(15.9); faces = [f for f in faces if f.area >= 1 and f.intersection(near).area > 0.9 * f.area]; T = shapely.STRtree(faces); vote = np.zeros(len(faces))
for sign in (1, -1): q, f = T.query(shapely.points(mid + sign * nrm), predicate="within"); np.add.at(vote, f, sign)
land = [f for f, v in zip(faces, vote) if v > 0]; print("faces", len(faces), "land side", len(land), "unclear", int((np.abs(vote) < 1).sum()))
land = shapely.union_all(land); vz = np.concatenate([v for _, v, _, _ in W]); kt = cKDTree(vz[:, :2]); n = 0
for g in land.geoms if hasattr(land, "geoms") else [land]:
    w = water(g.bounds); dry = shapely.box(*g.buffer(30).bounds).difference(w)
    for p in polys(g.intersection(w).buffer(-1.0).buffer(1.0)):
        if p.area < 20 or max(shapely.distance(dry, shapely.points(np.array(p.exterior.coords)))) < 9: continue
        q = missing(p.buffer(2.5).intersection(g)); c = np.array(p.exterior.coords); d, k = kt.query(c); z = vz[k[d < 1.5], 2]; put(q, 11, max(1.2, np.median(z) if len(z) else 1.8), "sea wall"); n += 1
# and everything on the land side that is narrower than 14 m, also where the water of the masks has other borders
slim = land.difference(land.buffer(-7).buffer(7.05)).buffer(-0.8).buffer(0.8).intersection(land); old = shapely.union_all([o[0] for o in out]) if out else shapely.Point()
for p in polys(slim):
    if p.area < 25: continue
    d, k = kt.query(np.array(p.exterior.coords)); z = vz[k[d < 1.5], 2]; q = missing(p.buffer(0.6).intersection(land)).difference(old.buffer(0.2)); put(q, 11, max(1.2, np.median(z) if len(z) else 1.8), "sea wall"); n += 1
print("sea wall: piers", n)
# pier and breakwater lines
nl = nc = 0; lines = []; done = [o[0] for o in out]; dt = shapely.STRtree(done)
for i, v, wd, fl in table("", 37):
    l = shapely.LineString(v[:, :2])
    if fl & 1: continue
    closed = l.is_closed and len(v) > 3; p = shapely.make_valid(shapely.Polygon(v[:, :2])) if closed else l.buffer((2.4 if wd == 4 and l.length < 26 else min(wd, 12)) / 2, cap_style="flat")
    if p.is_empty or p.area < 12: continue
    q = missing(p); k = dt.query(q); q = shapely.difference(q, shapely.union_all([done[j].buffer(0.3) for j in k])) if len(k) else q; w = water(p.bounds); q = shapely.intersection(q.buffer(-0.4).buffer(0.4), w.buffer(5))
    if q.is_empty or q.intersection(w).area < 12 or q.area < 0.25 * p.area: continue
    if closed: put(q, 11, 1.8, "closed line"); nc += 1
    else: lines.append(q); nl += 1
put(shapely.union_all(lines).buffer(0.3, join_style="mitre").buffer(-0.3, join_style="mitre"), 11, 1.7, "line")   # bridges and fingers of a marina become one deck
print("pier lines", nl, "closed", nc)
br = [area(i) for i in np.flatnonzero(AI["cls"] == 43)]; bt = shapely.STRtree(br); nb = 0
for i, v, wd, fl in table("", 38):
    l = shapely.LineString(v[:, :2]); p = shapely.make_valid(shapely.Polygon(v[:, :2])) if l.is_closed and len(v) > 3 else l.buffer(wd / 2, cap_style="round"); k = bt.query(p)
    if len(k) and p.intersection(shapely.union_all([br[j] for j in k])).area > 0.3 * p.area: continue
    br.append(p); nb += 1
for p in br:
    for q in polys(p):
        v = ground(q); top = float(np.clip(np.percentile(v, 97) + 0.4, 2.6, 7.5)); w = 2 * q.area / q.length; st = min(1.7, w / 5)
        for k in range(3): put(q.buffer(-st * k), 43, top - (2 - k) * min(1.0, top / 3), "breakwater")
print("breakwaters", len(br), "of them from lines", nb)
sw = [o for o in out if o[3] == "sea wall"]; out = [o for o in out if o[3] != "sea wall"]; u = shapely.union_all([o[0] for o in sw]).buffer(3).buffer(-3).intersection(land.buffer(0.3)); st = shapely.STRtree([o[0] for o in sw])
for p in polys(u): # parts of one jetty become one deck without slits, at the height of its largest part
    k = [j for j in st.query(p, predicate="intersects")]
    if k: put(p, 11, sw[max(k, key=lambda j: sw[j][0].area)][2], "sea wall")
bu = shapely.STRtree(br); o2 = []
for q, c, h, src in out: # a breakwater keeps its own shape
    k = bu.query(q) if c == 11 else []; r = shapely.difference(q, shapely.union_all([br[j] for j in k])) if len(k) else q; o2 += [(x, c, h, src) for x in polys(r) if x.area >= 12]
out = o2
# write
dt_ = AI.dtype; it = np.zeros(len(out), dt_); rings = []; verts = []; nv = 0
for a, (p, c, h, _) in enumerate(out):
    r = [np.array(p.exterior.coords)[:-1]] + [np.array(q.coords)[:-1] for q in p.interiors]; b = p.bounds; it[a]["x0"], it[a]["y0"], it[a]["x1"], it[a]["y1"] = b; it[a]["ring0"] = len(rings); it[a]["nring"] = len(r); it[a]["cls"] = c; it[a]["area"] = p.area; it[a]["h"] = h; it[a]["seed"] = (a * 2654435761) & 0xffffffff; it[a]["q"] = 2
    for q in r: rings.append((nv, len(q))); verts.append(q); nv += len(q)
for n_, a in (("rings", np.array(rings, "u4")), ("verts", np.concatenate(verts).astype("f4")), ("items", it)): np.save(D + f"dk_{n_}.tmp.npy", a); os.replace(D + f"dk_{n_}.tmp.npy", D + f"dk_{n_}.npy")
# count per sheet
G = json.load(open(A + "src/carto/products/tiles.json"))["grids"]; cnt = {}
for g, q in G.items():
    if g in ("overview", "wall", "wall_far"): continue
    hv = {(c, r) for r, a, e in q["runs"] for c in range(a, e + 1)}; n = {}; tl = set()
    for p, c, h, s in out:
        o = p.representative_point(); u = o.x * math.cos(H) - o.y * math.sin(H); v = (o.x * math.sin(H) + o.y * math.cos(H)) * math.sin(P); t = (int((u + 157286.4) // 819.2), int((104857.6 - v) // 819.2))
        if t in hv: n[s] = n.get(s, 0) + 1; x0, y0, x1, y1 = p.bounds; tl |= {t_ for x in (x0, x1) for y in (y0, y1) for dv in (0, 12) for t_ in [(int((x * math.cos(H) - y * math.sin(H) + 157286.4) // 819.2), int((104857.6 - (x * math.sin(H) + y * math.cos(H)) * math.sin(P) - dv) // 819.2))] if t_ in hv}
    cnt[g] = dict(n, tiles=len(tl)); cnt[g]["list"] = sorted(f"{c}_{r}" for c, r in tl)
json.dump(cnt, open(A + "data/tmp_renderer/deck_tiles.json", "w")); [print(g, {k: v for k, v in c.items() if k != "list"}) for g, c in cnt.items()]
