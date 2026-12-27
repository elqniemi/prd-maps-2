"""Lines across rivers: takes the jump out of dem_10 / dem_hk5 where water drawn with an estimated bed meets water drawn at its surface level (see docs/terrain.md).
python3 s8d_joints.py calc IN MASK Q NAME   finds the joints of IN and writes WORK/NAME.npz (row, col, old, new) and WORK/NAME.json (every joint with the decision)
python3 s8d_joints.py apply IN OUT NAME     OUT = IN with those cells replaced
WORK = $JOINTS or data/raw/terrain/joints. MASK: land mask 10 m, Q: dem_q_30 of the same extent. barriers.geojsonl: osmium tags-filter of dams, weirs, locks, sluices, falls and dykes from prd.osm.pbf.
Rule: the bed rises to the surface over 500 m (more where it is deeper) before the joint, measured through the water; the level on the other side falls to it over 250 m. Both fade out towards measured depths and towards steps between two levels. Land, the sea, measured depths (q 4, 5) and the sheet hk-harbour stay; only shallow sea (up to 3 m) at a joint is sloped as well.
joints_reviewed.json: places decided by eye, corrected although a rule below would leave them (bed), and steps between two levels where the higher one falls to the lower one over 250 m (levels).
Left alone: joints shorter than 30 m, with a mapped barrier, with land between the polygons, or with a level above 1.5 m (a real step or a wrong level, nothing decides)."""
from grid import *
import json, math, shapely, s2_water
from rasterio.windows import Window
from rasterio.features import rasterize
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
WORK = os.environ.get("JOINTS", A+"/data/raw/terrain/joints"); TOP, NEAR, FAR = 1.5, 500, 250; H_, P_ = math.radians(12), math.radians(55); EPS = 1/64
def ss(t): t = np.clip(t, 0, 1); return t*t*(3-2*t)
class Src:
    """water mask, measured cells and heights on the cells of the terrain grid"""
    def __init__(s, f, mask, q):
        s.d, s.m, s.q = map(rasterio.open, (f, mask, q)); s.T = s.d.transform; s.r = s.T.a; s.h, s.w = s.d.shape
        g = json.load(open(A+"/src/carto/products/tiles.json"))["grids"]["hk-harbour"]; s.sheet = {(c, r) for r, a, b in g["runs"] for c in range(a, b+1)}; s.har = {(c+k, r) for c, r in s.sheet for k in (-1, 0, 1)}; s.har |= {(c, r+k) for c, r in s.har for k in (-1, 1)}
    def near(s, ds, r, c, n, m):
        t = ds.transform; i = np.floor((t.f-(s.T.f-(r+np.arange(n)+.5)*s.r))/t.a).astype(int); j = np.floor((s.T.c+(c+np.arange(m)+.5)*s.r-t.c)/t.a).astype(int); i0, j0 = i[0], j[0]
        a = ds.read(1, window=Window(j0, i0, j[-1]-j0+1, i[-1]-i0+1), boundless=True, fill_value=9); return a[np.ix_(i-i0, j-j0)]
    def get(s, r, c, n, m):
        z = s.d.read(1, window=Window(c, r, m, n)); w = s.near(s.m, r, c, n, m) == 0
        if s.r < 10: w &= z != .25                       # shore cells of the finer grid that the 10 m mask counts as water
        return z, w
    def fixed(s, z, w, r, c, tight=False):
        """measured depths and the harbour sheet with one tile around it (tight: with 60 m around it)"""
        n, m = z.shape; q = s.near(s.q, r, c, n, m); x, y = np.meshgrid(s.T.c+(c+np.arange(m)+.5)*s.r, s.T.f-(r+np.arange(n)+.5)*s.r); u = (x*math.cos(H_)-y*math.sin(H_)+157286.4)/819.2; v = (104857.6-(x*math.sin(H_)+y*math.cos(H_))*math.sin(P_)-z*math.cos(P_))/819.2
        S = [a*4096+b for a, b in (s.sheet if tight else s.har)]; e = 60/819.2 if tight else 0; h = np.zeros(z.shape, bool)
        for a, b in ((-e, -e), (-e, e), (e, -e), (e, e)) if tight else ((0, 0),): h |= np.isin((np.floor(u+a)*4096+np.floor(v+b)).astype("i8"), S)
        return w & (np.isin(q, (4, 5)) & (z < 0)) | h
def edges(s):
    L = []
    for r in range(0, s.h, 1024):
        n = min(1025, s.h-r); z, w = s.get(r, 0, n, s.w); lo, hi = w & (z <= -.55), w & (z >= .05); e = min(n, 1024)
        tl, th = (nd.binary_dilation(nd.binary_opening(k, np.ones((3, 3)))) for k in (lo, hi))      # no strips along banks
        for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:e, :-1], np.s_[:e, 1:])):
            for p, q, f in ((a, b, 0), (b, a, 1)):
                i, j = np.nonzero(lo[p] & hi[q]); d = (1, 0) if a[0] != np.s_[:e] else (0, 1); il, jl = i+d[0]*f, j+d[1]*f; ih, jh = i+d[0]*(1-f), j+d[1]*(1-f)
                L.append(np.c_[r+il, jl, r+ih, jh, z[il, jl], z[ih, jh], tl[il, jl] & th[ih, jh]])
    return np.concatenate(L)
def calc(f, mask, q, name):
    os.makedirs(WORK, exist_ok=True); s = Src(f, mask, q); E = edges(s); xy = np.c_[s.T.c+((E[:, 1]+E[:, 3])/2+.5)*s.r, s.T.f-((E[:, 0]+E[:, 2])/2+.5)*s.r]; print("cell pairs", len(E), flush=True)
    p = cKDTree(xy).query_pairs(s.r*1.5, output_type="ndarray"); n, l = connected_components(coo_matrix((np.ones(len(p), "u1"), (p[:, 0], p[:, 1])), shape=(len(E),)*2), directed=False); o = np.argsort(l, kind="stable"); st = np.r_[0, np.nonzero(np.diff(l[o]))[0]+1, len(l)]
    from shapely.geometry import shape; g, kind = s2_water.load(); tr = shapely.STRtree(g); B = []; J = []
    for a in open(RAW+"/barriers.geojsonl"):
        a = json.loads(a)
        if a["properties"].get("man_made") != "groyne": B.append(shapely.transform(shape(a["geometry"]), lambda c: np.column_stack(ll2xy(c[:, 0], c[:, 1]))))
    bt = shapely.STRtree(B); out = {}; REV = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "joints_reviewed.json"))); rt = cKDTree(REV["bed"])
    for a, b in zip(st[:-1], st[1:]):
        k = o[a:b]; X = xy[k]; L = float(np.hypot(*np.ptp(X, axis=0)))
        if L < 30: continue
        e = E[k]; hi, lo = float(np.median(e[:, 5])), float(np.median(e[:, 4])); mp = shapely.MultiPoint(X); W = np.unique(tr.query(mp.buffer(1), predicate="intersects")); touch = 0.
        rev = False
        if e[:, 6].mean() < .5: why = "strip along the bank"
        else:
            if len(W): u = shapely.union_all(shapely.buffer(g[W], .6)); shapely.prepare(u); touch = float(shapely.covers(u, shapely.points(X)).mean())
            why = "barrier" if len(bt.query(mp.buffer(35), predicate="intersects")) else "land between the polygons" if touch < .7 else "level above 1.5 m" if hi > TOP else ""
        rev = why in ("", "level above 1.5 m") and bool(rt.query(X)[0].min() < 70); why = "" if rev else why
        J.append(dict(x=round(float(np.median(X[:, 0]))), y=round(float(np.median(X[:, 1]))), length=round(L), bed=round(lo, 2), level=round(hi, 2), polygons=len(W), sea=bool((kind[W] == 1).any()) if len(W) else False, left=why, reviewed=rev, cells=e[:, :4].astype(int).tolist()))
    print("joints", len(J), {w: sum(j["left"] == w for j in J) for w in {j["left"] for j in J}}, flush=True)
    for j in J:
        if j["left"]: continue
        e = np.array(j["cells"]); P = int(1560/s.r); r0, c0 = max(0, e[:, 0].min()-P), max(0, e[:, 1].min()-P); r1, c1 = min(s.h, e[:, 0].max()+P), min(s.w, e[:, 1].max()+P)
        z, w = s.get(r0, c0, r1-r0, c1-c0); fx = s.fixed(z, w, r0, c0, j["reviewed"]); done = 0; low = np.unique(e[:, :2]-[r0, c0], axis=0)
        if (fx & w).any() and not j["reviewed"] and np.mean(far(w & (z <= -.5), np.argwhere(fx & (z <= -.5)), 100, s.r, z)[low[:, 0], low[:, 1]] < 100) > .1: j["left"] = "measured depth or harbour sheet"; continue
        fx |= brink(z, w) | w & (z > TOP+2) & (not j["reviewed"]); d = far(w & (z <= -.5), low, NEAR, s.r, z); deep = -float(np.percentile(z[np.isfinite(d)], 5)); R = float(np.clip(250*deep, NEAR, 1500))
        if j["reviewed"]: R = NEAR
        if j["sea"] and deep > 3 and not j["reviewed"]: j["left"] = "sea deeper than 3 m"; continue
        if not j["sea"]:
            b_ = shapely.box(s.T.c+c0*s.r, s.T.f-r1*s.r, s.T.c+c1*s.r, s.T.f-r0*s.r); i = tr.query(b_, predicate="intersects"); i = i[kind[i] == 1]
            if len(i): fx |= rasterize(((shapely.intersection(shapely.make_valid(g[k_]), b_), 1) for k_ in i), out_shape=z.shape, transform=from_origin(s.T.c+c0*s.r, s.T.f-r0*s.r, s.r, s.r), dtype="u1") > 0
        for side, reach in ((0, R), (1, FAR)):
            k = w & ((z <= -.5) if side == 0 else (z >= .05)); a = np.unique(e[:, 2*side:2*side+2]-[r0, c0], axis=0); D = far(k, a, reach, s.r, z); M_ = far(k, np.argwhere(fx & k), reach, s.r, z) if (fx & k).any() else np.full(z.shape, np.inf)
            f_ = np.where(np.isfinite(D), 1-ss(np.where(np.isfinite(D), D, 0)/reach), 0)*ss(np.minimum(M_, 1e4)/(200 if side == 0 else 100)); f_[fx] = 0; i = np.argwhere(k & (f_ > 0)); done += len(i)
            for r, c in i: q_ = (r+r0, c+c0); v = f_[r, c]; out[q_] = max(out.get(q_, (0, 0)), (v, EPS))
        j["moved"] = done
        if not done: j["left"] = "measured depth or harbour sheet"
    for p in REV["levels"]: J += levels(s, p, out)
    c = np.array(list(out), "i4").reshape(-1, 2); v = np.array(list(out.values()), "f4").reshape(-1, 2); o = np.lexsort((c[:, 1], c[:, 0])); c, v, tg = c[o], v[o, 0], v[o, 1]; old = np.empty(len(c), "f4")
    for r in range(0, s.h, 1024):
        i, j = np.searchsorted(c[:, 0], (r, r+1024))
        if j > i: old[i:j] = s.d.read(1, window=Window(0, r, s.w, min(1024, s.h-r)))[c[i:j, 0]-r, c[i:j, 1]]
    new = np.round((old*(1-v)+np.where(old < 0, -EPS, tg)*v)*64)/64; new = np.where(old < 0, np.minimum(new, -EPS), np.maximum(new, EPS)).astype("f4"); k = new != old
    np.savez_compressed(f"{WORK}/{name}.npz", row=c[k, 0], col=c[k, 1], old=old[k], new=new[k]); [j.pop("cells", 0) for j in J]; json.dump(J, open(f"{WORK}/{name}.json", "w"), ensure_ascii=False); print("corrected", sum(not j["left"] for j in J), "cells", k.sum(), "over 0.02 m", (np.abs(new-old) > .02).sum())
def levels(s, p, out):
    """step between two water levels near p: the higher level falls to the lower one"""
    P = int(900/s.r); r0, c0 = int((s.T.f-p[1])/s.r)-P, int((p[0]-s.T.c)/s.r)-P
    if r0 < 0 or c0 < 0 or r0+2*P > s.h or c0+2*P > s.w: return []
    z, w = s.get(r0, c0, 2*P, 2*P); k = w & (z >= .05); L = []
    for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])):
        i, j = np.nonzero(k[a] & k[b] & (np.abs(z[a]-z[b]) > .3)); d = (1, 0) if a[1] == np.s_[:] else (0, 1); h = z[a][i, j] > z[b][i, j]; L.append(np.c_[np.where(h, i, i+d[0]), np.where(h, j, j+d[1]), np.where(h, i+d[0], i), np.where(h, j+d[1], j)])
    E = np.concatenate(L); m = (E[:, :2]+E[:, 2:])/2
    if not len(E): return []
    q = cKDTree(m).query_pairs(1.5, output_type="ndarray"); n, l = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), shape=(len(E),)*2), directed=False); d = np.hypot(*(m-P).T)*s.r
    if d.min() > 70: return []
    e = E[l == l[np.argmin(d)]]; low = float(np.median(z[e[:, 2], e[:, 3]])); high = float(np.median(z[e[:, 0], e[:, 1]])); own = np.zeros(z.shape, bool); own[e[:, 0], e[:, 1]] = own[e[:, 2], e[:, 3]] = True
    fx = brink(z, w) & ~own | s.fixed(z, w, r0, c0); D = far(k, np.unique(e[:, :2], axis=0), FAR, s.r, z); M_ = far(k, np.argwhere(fx & k), FAR, s.r, z) if (fx & k).any() else np.full(z.shape, np.inf); f_ = np.where(np.isfinite(D), 1-ss(np.where(np.isfinite(D), D, 0)/FAR), 0)*ss(np.minimum(M_, 1e4)/100); f_[fx | (z <= low)] = 0
    I = np.argwhere(k & (f_ > 0))
    for r, c in I: out[(r+r0, c+c0)] = max(out.get((r+r0, c+c0), (0, 0)), (f_[r, c], low))
    return [dict(x=p[0], y=p[1], length=round(float(np.hypot(*np.ptp(e[:, :2], axis=0)))*s.r), low=round(low, 2), level=round(high, 2), left="", reviewed=True, moved=len(I))]
def brink(z, w):
    """cells beside a step of more than 0.3 m between two water levels: such steps stay as they are"""
    k = w & (z >= .05); o = np.zeros(z.shape, bool)
    for a, b in ((np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, :-1], np.s_[:, 1:])): m = k[a] & k[b] & (np.abs(z[a]-z[b]) > .3); o[a] |= m; o[b] |= m
    return o
def far(k, a, reach, res, z):
    """distance in m through the cells of k from the cells a, not across steps"""
    o = np.full(k.shape, np.inf); a = a[k[a[:, 0], a[:, 1]]]
    if not len(a): return o
    i = np.full(k.shape, -1); i[k] = np.arange(k.sum()); I, J, V = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        p = i[:k.shape[0]-dy, max(0, -dx):k.shape[1]-max(0, dx)]; q = i[dy:, max(0, dx):k.shape[1]-max(0, -dx)]; A_, B_ = z[:k.shape[0]-dy, max(0, -dx):k.shape[1]-max(0, dx)], z[dy:, max(0, dx):k.shape[1]-max(0, -dx)]; m = (p >= 0) & (q >= 0) & ((A_ < 0) | (np.abs(A_-B_) <= .3)); I.append(p[m]); J.append(q[m]); V.append(np.full(m.sum(), res*math.hypot(dy, dx)))
    n = k.sum(); G = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(n, n)).tocsr(); o[k] = dijkstra(G, directed=False, indices=np.unique(i[a[:, 0], a[:, 1]]), min_only=True, limit=reach); return o
def apply(f, out, name):
    p = np.load(f"{WORK}/{name}.npz"); r, c, v, old = p["row"], p["col"], p["new"], p["old"]
    with rasterio.open(f) as a:
        q = a.profile; t = a.tags(); q.update(zlevel=6, num_threads=2, **({"predictor": 3} if a.tags(ns="IMAGE_STRUCTURE").get("PREDICTOR") == "3" else {}))
        with rasterio.open(out, "w", **q) as d:
            for i in range(0, a.height, 512):
                w = Window(0, i, a.width, min(512, a.height-i)); z = a.read(1, window=w); s, e = np.searchsorted(r, (i, i+512)); assert (z[r[s:e]-i, c[s:e]] == old[s:e]).all(), "grid differs from the one calculated"; z[r[s:e]-i, c[s:e]] = v[s:e]; d.write(z, 1, window=w)
            d.update_tags(**{k: x for k, x in t.items() if k != "AREA_OR_POINT"})
if __name__ == "__main__": globals()[{"calc": "calc", "apply": "apply"}[sys.argv[1]]](*sys.argv[2:])
