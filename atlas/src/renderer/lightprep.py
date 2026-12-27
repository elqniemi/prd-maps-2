"""Prepared lamps and signs for the renderer: snapshot/derived/{lights,signs}.npy -> {lights,signs}_r.npy next to them.
Lamps: at least 18 m between street lamps of one carriageway, none on tunnel sections, tall irregular masts instead of a
close grid on large car parks, floodlights at the edge of a sports ground and not on its lawn.
Signs: only those that hang on their building (wall or roof edge of the drawn shape within 3 m)."""
import os, sys, json, time
import numpy as np, shapely
from scipy.spatial import cKDTree
A = "/home/user/prd-atlas"; sys.path.insert(0, A + "/src/common")
from proj import ll2xy
S = A + "/data/tmp_renderer/snap/"; D = S + "derived/"; t0 = time.time()
def save(n, a): np.save(D + n + ".tmp.npy", a); os.replace(D + n + ".tmp.npy", D + n + ".npy")
def say(*a): print(f"{time.time()-t0:6.0f} s", *a, flush=True)

def lamps():
    L = np.load(D + "lights.npy"); n = len(L); drop = np.zeros(n, bool); add = []; rng = np.random.default_rng(20261226)
    ai = np.load(D + "ar_items.npy"); ar = np.load(D + "ar_rings.npy"); av = np.load(D + "ar_verts.npy", mmap_mode="r")
    def poly(i): s, c = ar[ai["ring0"][i]]; return shapely.make_valid(shapely.Polygon(av[s:s + c]))
    P = np.c_[L["x"], L["y"]].astype(float); k0 = L["kind"] == 0
    # tunnel sections: a street lamp whose only road is in a tunnel
    li = np.load(D + "ln_items.npy"); lv = np.load(D + "ln_verts.npy", mmap_mode="r"); road = np.isin(li["cls"], (1, 2, 3, 4, 5, 6, 7, 8)); tun = (li["flags"] & 2) > 0
    def dense(ix, st=4.0):
        o = []
        for i in ix:
            v = np.asarray(lv[li["v0"][i]:li["v0"][i] + li["nv"][i], :2], float)
            if len(v) < 2: continue
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(v, axis=0).T))]; t = np.linspace(0, d[-1], max(2, int(d[-1] / st) + 1)); o.append(np.c_[np.interp(t, d, v[:, 0]), np.interp(t, d, v[:, 1])])
        return np.concatenate(o)
    tp = dense(np.flatnonzero(road & tun)); c = np.flatnonzero(k0); dt, _ = cKDTree(tp).query(P[c], distance_upper_bound=9.0); c = c[np.isfinite(dt)]; dt = dt[np.isfinite(dt)]
    tr = cKDTree(P[c]); near = [i for i in np.flatnonzero(~tun) if li["nv"][i] > 1]; bx = np.c_[(li["x0"] + li["x1"]) / 2, (li["y0"] + li["y1"]) / 2]
    T = shapely.STRtree(shapely.box(li["x0"][near] - 9, li["y0"][near] - 9, li["x1"][near] + 9, li["y1"][near] + 9)); use = np.unique(T.query(shapely.points(P[c]))[1]); ds, _ = cKDTree(dense(np.asarray(near)[use], 3.0)).query(P[c], distance_upper_bound=12.0)
    m = ~np.isfinite(ds) | (ds > dt + 4.0); drop[c[m]] = True; say("tunnel sections", int(m.sum()), "of", len(c))
    # close street lamps: 18 m apart, except pairs on opposite sides of one road
    c = np.flatnonzero(k0 & ~drop & (L["power"] >= 3000) & ~((L["dirx"] == 0) & (L["diry"] == 0))); o = c[np.lexsort((c, L["q"][c]))]; tr = cKDTree(P[o]); pr = tr.query_pairs(18.0, output_type="ndarray"); a, b = o[pr[:, 0]], o[pr[:, 1]]
    d = P[b] - P[a]; l = np.hypot(*d.T) + 1e-6; da = np.c_[L["dirx"][a], L["diry"][a]]; db = np.c_[L["dirx"][b], L["diry"][b]]; q0 = L["q"][a] + L["q"][b] < 2
    opp = ((da * db).sum(1) < -0.35) & (l > 9) & (np.abs((da * d).sum(1)) > 0.6 * l); m = ~opp & (q0 | (l < 9)); pr = pr[m]; nb = {}
    for i, j in pr: i, j = (i, j) if i < j else (j, i); nb.setdefault(int(j), []).append(int(i))
    gone = set()
    for j in sorted(nb):
        if any(i not in gone for i in nb[j]): gone.add(j)
    drop[o[sorted(gone)]] = True; say("closer than 18 m", len(gone), "of", len(o))
    # car parks and small yards: grid of 25 to 28 m -> tall masts about 55 m apart
    g = np.flatnonzero(np.isin(L["kind"], (0, 3)) & (L["q"] == 2) & (L["dirx"] == 0) & (L["diry"] == 0) & np.isin(L["power"], (4500, 6200))); st = shapely.STRtree(shapely.points(P[g])); nm = 0
    for i in np.flatnonzero(np.isin(ai["cls"], (9, 16)) & (ai["area"] > 7000)):
        p = poly(i); k = g[st.query(p, predicate="contains")]; k = k[~drop[k]]
        if len(k) < 9: continue
        s = 55.0; x0, y0, x1, y1 = p.bounds; nx, ny = max(1, round((x1 - x0) / s)), max(1, round((y1 - y0) / s)); inn = p.buffer(-3); gx, gy = np.meshgrid((np.arange(nx) + .5) / nx * (x1 - x0) + x0, (np.arange(ny) + .5) / ny * (y1 - y0) + y0); gx = gx + (np.arange(ny) % 2)[:, None] * 0.5 * (x1 - x0) / nx - 0.25 * (x1 - x0) / nx
        q = np.c_[gx.ravel(), gy.ravel()] + rng.uniform(-9, 9, (gx.size, 2)); q = q[shapely.contains_xy(inn, q[:, 0], q[:, 1])]
        if not len(q): continue
        dd, jj = cKDTree(P[k]).query(q); q, jj = q[dd < 28], jj[dd < 28]
        if not len(q): continue
        r = L[k[jj]].copy(); hi = 9.0 if r["kind"][0] == 0 else 10.0; r["x"], r["y"] = q[:, 0], q[:, 1]; r["z"] += hi + rng.uniform(-1, 1, len(r)); r["power"] *= 0.75 * len(k) / len(r); add.append(r); drop[k] = True; nm += len(r)
    say("yard masts", nm)
    # sports grounds: masts outside the running track, none on the lawn
    f = np.flatnonzero(L["kind"] == 2); sf = shapely.STRtree(shapely.points(P[f])); nt = 0
    big = np.flatnonzero(np.isin(ai["cls"], (5, 6, 7)) & (ai["area"] > 1500))
    for i in big:
        h = poly(i).convex_hull; inn = h.buffer(-3.0)
        if inn.is_empty: continue
        k = f[sf.query(inn, predicate="contains")]; k = k[~drop[k]]
        if not len(k): continue
        r = np.array(shapely.oriented_envelope(h).exterior.coords)[:4]; e = np.hypot(*(r[1] - r[0])), np.hypot(*(r[2] - r[1])); drop[k] = True
        if ai["cls"][i] != 7 or max(e) < 90: continue
        b = (0, 1, 3, 2) if e[0] >= e[1] else (1, 2, 0, 3); t = np.array([.2, .5, .8])[:, None]; q = np.r_[r[b[0]] + (r[b[1]] - r[b[0]]) * t, r[b[2]] + (r[b[3]] - r[b[2]]) * t]; ce = np.array(h.centroid.coords[0]); dn = ce - q; dn /= np.hypot(*dn.T)[:, None]; q -= dn * 2.5
        z = np.repeat(L[k[:1]], 6); z["x"], z["y"] = q[:, 0], q[:, 1]; z["z"] = np.median(L["z"][k]) - 9 + 20; z["power"] = 60000; z["dirx"], z["diry"] = dn[:, 0], dn[:, 1]; add.append(z); nt += 1
    say("floodlights on a lawn", int(drop[f].sum()), "of", len(f), "; tracks with masts at the edge", nt)
    N = np.concatenate([L[~drop]] + add) if add else L[~drop]; ne = sum(len(a) for a in add); kx = np.floor(N["x"][-ne:] / 2000) if ne else None
    if ne: # the added ones next to their neighbours: blocks of the search stay small
        t = N[-ne:]; N = np.concatenate([N[:-ne], t[np.lexsort((np.floor(t["x"] / 2000), np.floor(t["y"] / 2000)))]])
    N = marks(N); save("lights_r", N); say("lamps", n, "->", len(N), "added", ne)

MARK = dict(red=(1, .06, .03), green=(.05, 1, .25), yellow=(1.45, .95, .15), amber=(1.45, .80, .10), white=(1.1, 1.0, .86), blue=(.15, .4, 1.9))
def marks(N):
    """Sea marks: the lamps of lights.npy (kind 6, 60 cd, 3.5 m) have a colour by chance. They take the mapped one of seamarks.parquet (module lumen). A minor light without
    a colour takes that of its body, else white; buoys, beacons and moorings without a mapped light stay dark. Place, height and strength stay."""
    import pandas as pd
    if not os.path.exists(D + "seamarks.parquet"): return N
    d = pd.read_parquet(D + "seamarks.parquet"); c = [next((q for q in r.light.split(";") if q in MARK), "") or ((next((q for q in r.colour.split(";") if q in MARK), "") or "white") if r.kind.startswith("light") else "") for r in d.itertuples()]
    rgb = np.array([MARK.get(q, (0, 0, 0)) for q in c], float); rgb /= np.maximum(rgb @ [.2126, .7152, .0722], 1e-9)[:, None]; on = np.array(c) != ""; P = np.c_[d.x, d.y]
    k = np.flatnonzero((N["kind"] == 6) & (N["power"] == 60) & (N["z"] == 3.5)); r, i = cKDTree(P).query(np.c_[N["x"][k], N["y"][k]]); ok = r < 1.0; N = N.copy()
    for a, b in enumerate("rgb"): N[b][k[ok]] = rgb[i[ok], a]
    new = np.setdiff1d(np.flatnonzero(on), i[ok]); z = np.zeros(len(new), N.dtype); z["x"], z["y"], z["z"], z["power"], z["kind"], z["q"] = P[new, 0], P[new, 1], 3.5, 60, 6, 2
    for a, b in enumerate("rgb"): z[b] = rgb[new, a]
    gone = k[ok][~on[i[ok]]]; say("sea marks", len(d), "lit", int(on.sum()), "lamps recoloured or kept", int((ok & on[i]).sum()), "dark now", len(gone), "added", len(new), "without a mark", int((~ok).sum())); return np.concatenate([np.delete(N, gone), z])

def surface(t, st=1.5):
    """points on triangles, at most about `st` apart"""
    n = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; k = np.ceil(n / (st * st) * 1.5).astype(int).clip(0, 4000); i = np.repeat(np.arange(len(t)), k); r = np.random.default_rng(7).random((len(i), 2)); m = r.sum(1) > 1; r[m] = 1 - r[m]
    return np.concatenate([t.reshape(-1, 3), t.mean(1), t[i, 0] + (t[i, 1] - t[i, 0]) * r[:, :1] + (t[i, 2] - t[i, 0]) * r[:, 1:]])

def signs():
    G = np.load(D + "signs.npy"); I = np.load(D + "bld_items.npy", mmap_mode="r"); R = np.load(D + "bld_rings.npy", mmap_mode="r"); V = np.load(D + "bld_verts.npy", mmap_mode="r"); off = np.zeros(len(G), bool); dist = np.full(len(G), np.nan, "f4")
    ids = np.load(S + "cache/bld_ids.npy", mmap_mode="r"); assert len(ids) == len(I), "id table is older than the buildings"; ids = np.frombuffer(np.ascontiguousarray(ids).tobytes(), "V16"); own = {}; lm = {}
    E = []
    for f in ("index_gz.json", "index_hk.json", "index_sz.json"):
        j = json.load(open(S + "models/" + f)); E += j if isinstance(j, list) else j["models"]
    for k, e in enumerate(E):
        if e.get("id"): lm[int(e["id"])] = k
        for r in e.get("replaces") or []:
            h = "".join(c for c in r if c in "0123456789abcdefABCDEF")
            if len(h) == 32: own[bytes.fromhex(h)] = k
    b = G["bld"]; ok = b >= 0; q = np.where(ok, b, 0); mod = np.full(len(G), -1)
    for i in np.flatnonzero(ok): mod[i] = own.get(ids[q[i]].tobytes(), lm.get(int(I["lm"][q[i]]), -1))
    say("signs on a model", int((mod >= 0).sum()), "on a plain building", int((ok & (mod < 0)).sum()), "without building", int((~ok).sum()))
    pts = lambda s: [(s["x"], s["y"], s["z"]), (s["x"], s["y"], s["z"] - s["h"] / 2), (s["x"] - s["ny"] * s["w"] * .4, s["y"] + s["nx"] * s["w"] * .4, s["z"]), (s["x"] + s["ny"] * s["w"] * .4, s["y"] - s["nx"] * s["w"] * .4, s["z"])]
    need = lambda d: min(d[0], d[1], max(d[2], d[3]))
    for k in np.unique(mod[mod >= 0]):
        e = E[k]; f = S + "models/" + (e.get("file") or e["slug"] + ".npz")
        if not os.path.exists(f): continue
        z = np.load(f); v = z["v"].astype(float); t = v[z["f"].astype(int)]; x, y = ll2xy(e["lon"], e["lat"]) if "lon" in e else (e["x"], e["y"]); r = np.radians(e.get("rot") or 0); c, s = np.cos(r), np.sin(r); six = np.flatnonzero(mod == k)
        z0 = e.get("z0"); gz = 0.0 if str(e.get("zref", "")).startswith(("abs", "msl")) else None; z0 = z0 if z0 is not None else gz
        q3 = np.array([pts(G[i]) for i in six], float); dx, dy = q3[:, :, 0] - x, q3[:, :, 1] - y; q3[:, :, 0], q3[:, :, 1] = dx * c + dy * s, -dx * s + dy * c
        lo, hi = q3[:, :, :2].reshape(-1, 2).min(0) - 6, q3[:, :, :2].reshape(-1, 2).max(0) + 6; m = (t[:, :, :2].max(1) >= lo).all(1) & (t[:, :, :2].min(1) <= hi).all(1); u = surface(t[m]) if m.any() else np.full((1, 3), 1e6)
        if z0 is None: u = u[u[:, 2] > min(6.0, u[:, 2].max() - .1)]; u[:, 2] = 0; q3[:, :, 2] = 0  # height of the ground is not in the index: distance in plan
        else: q3[:, :, 2] -= z0
        d = cKDTree(u).query(q3.reshape(-1, 3))[0].reshape(-1, 4); dist[six] = np.minimum(np.minimum(d[:, 0], d[:, 1]), np.maximum(d[:, 2], d[:, 3])); off[six] = dist[six] > 3.8
    say("model signs dropped", int(off.sum()))
    for i in np.flatnonzero(ok & (mod < 0)):
        r0, nr = int(I["ring0"][q[i]]), int(I["nring"][q[i]]); g = G[i]; pp = np.array(pts(g))[:, :2]; d = np.full(4, 99.0)
        for r in range(r0, r0 + nr):
            s, c = R[r]; w = np.asarray(V[s:s + c], float); e = np.roll(w, -1, 0) - w
            for a in range(4): t = np.clip(((pp[a] - w) * e).sum(1) / ((e * e).sum(1) + 1e-9), 0, 1); d[a] = min(d[a], np.hypot(*(pp[a] - w - e * t[:, None]).T).min())
        dist[i] = need(d); off[i] = dist[i] > 3.0 and not (g["kind"] == 4 and dist[i] < 12)
    say("dropped", int(off.sum()), "of", len(G), "distance percentiles 50 90 99", np.nanpercentile(dist, [50, 90, 99]).round(2)); 
    big = np.flatnonzero(off & (G["w"] * G["h"] > 60)); json.dump([dict(i=int(i), x=float(G["x"][i]), y=float(G["y"][i]), z=float(G["z"][i]), kind=int(G["kind"][i]), w=float(G["w"][i]), d=round(float(dist[i]), 1), slug=E[mod[i]]["slug"] if mod[i] >= 0 else None) for i in np.flatnonzero(off)], open(A + "/data/tmp_renderer/signs_off.json", "w")); say("large ones", len(big)); save("signs_r", G[~off])
if __name__ == "__main__":
    w = sys.argv[1:] or ["lamps", "signs"]
    if w[0] == "marks":   # marks FILE: only the sea marks of a finished lights_r.npy
        N = marks(np.load(w[1])); np.save(w[1] + ".tmp.npy", N); os.replace(w[1] + ".tmp.npy", w[1]); sys.exit()
    if w[0] == "drop":    # drop ROWS.npy OLD_TABLE.npy PREPARED.npy [OUT.npy]: takes the lamps with these row numbers of the old table out of a prepared table and leaves every other lamp where it is (a new run of lamps() would move yard and port masts, because its random numbers shift)
        N = np.load(w[3]); g = np.load(w[2], mmap_mode="r")[np.load(w[1])]; key = lambda q: np.ascontiguousarray(np.c_[q["x"], q["y"]].astype("f4")).view("V8").ravel(); g0 = g[g["kind"] == 0]; k3 = lambda q: np.ascontiguousarray(np.c_[q["x"], q["y"], q["z"], q["kind"]].astype("f4")).view("V16").ravel(); m = np.where(N["kind"] == 0, np.isin(key(N), key(g0)) & (N["q"] == 2), np.isin(k3(N), k3(g[g["kind"] != 0]))); i = np.flatnonzero(m & (N["kind"] != 0)); q = k3(N[i]); u, iv = np.unique(np.r_[q, k3(g[g["kind"] != 0])], return_inverse=True); ask = np.bincount(iv[len(q):], minlength=len(u)); o = np.argsort(iv[:len(q)], kind="stable"); v = iv[:len(q)][o]; nth = np.arange(len(v)) - np.searchsorted(v, v); m[i[o[nth >= ask[v]]]] = False; save("lights_r", N[~m]) if len(w) < 5 else np.save(w[4], N[~m]); print("lamps", len(N), "->", int((~m).sum()), "asked", len(g)); sys.exit()
    if "lamps" in w: lamps()
    if "signs" in w: signs()
import portlight, apronlight; portlight.run(); apronlight.run()   # working light of container terminals: lights_r.npy, port_r.npy
