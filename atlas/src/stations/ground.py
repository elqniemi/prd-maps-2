"""Excavation around a station and the city on top of it.
The soil is taken away storey by storey, only as deep as each storey needs; towards the camera it is removed along the view ray (map) or up to the front of the block (plate)."""
import numpy as np, pickle, os, json, functools, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from mesh import *
CACHE = {}
def ctx(path):
    if path not in CACHE:
        F = pickle.load(open(path, 'rb')); G = []
        for f in F:
            k, g = f['g']; t = f['tags']
            if k == 'l': closed = f['closed'] and len(g) > 3 and 'highway' not in t; q = Polygon(g) if closed else LineString(g)
            elif k == 'a': q = MultiPolygon([Polygon(o, [h for h in hs if len(h) > 3]) for o, hs in g if len(o) > 3])
            else: continue
            if q.is_empty: continue
            if not q.is_valid and q.geom_type != 'LineString': q = q.buffer(0)
            G.append((q, t))
        CACHE[path] = (G, STRtree([g for g, _ in G]))
    return CACHE[path]
def bheight(t):
    for k, m in (('height', 1.), ('building:height', 1.), ('building:levels', 3.2)):
        try: return float(str(t[k]).split(';')[0].replace('m', '').strip())*m
        except Exception: pass
    return None
RW = dict(motorway=14, trunk=14, primary=13, secondary=11, tertiary=9, residential=7.5, unclassified=7.5, motorway_link=7, trunk_link=7, primary_link=7, secondary_link=7, tertiary_link=7, living_street=6, service=4.5, pedestrian=6)
A = '/home/user/prd-atlas/data/'
# depth bands of 5 m; colours are illustrative, not a geological record
STRATA = [hx(c) for c in ('#D2C9BC', '#CABFB0', '#C3B7A7', '#BCB0A1', '#B7ACA0', '#B2A9A0', '#AEA7A0', '#AAA5A0', '#A6A3A0', '#A3A1A0')]
def dem(path, x, y):
    import rasterio
    with rasterio.open(path) as d:
        t = ~d.transform; c, r = t*(np.asarray(x, float), np.asarray(y, float)); c = np.asarray(c)-.5; r = np.asarray(r)-.5; w = rasterio.windows.Window(int(c.min())-1, int(r.min())-1, int(np.ptp(c))+4, int(np.ptp(r))+4)
        a = d.read(1, window=w, boundless=True, fill_value=np.nan).astype(float); nd = d.nodata; a[a == nd if nd is not None else np.zeros_like(a, bool)] = np.nan; c -= w.col_off; r -= w.row_off
    i, j = np.floor(r).astype(int), np.floor(c).astype(int); u, v = r-i, c-j; return a[i, j]*(1-u)*(1-v)+a[i+1, j]*u*(1-v)+a[i, j+1]*(1-u)*v+a[i+1, j+1]*u*v
OPEN = {'racecourse': (-1,)}                                            # platforms at grade that the rail data does not cover
def site(S, C2s):
    """which storeys stand free, and the ground below them. Evidence: official storey ordinals, mapped structure of the tracks, published street exits.
    The 5 m terrain model contains decks and podiums, so it is not used under open stations. S['grade'] = [(polygon, ground z, feather m)]"""
    S['grade'] = []
    if S.get('op') != 'mtr': return
    try: v = np.load(os.environ.get('STN_RAIL', A+'derived/')+'rail_phys.npy', mmap_mode='r'); at = np.load(os.environ.get('STN_RAIL', A+'derived/')+'rail_phys_attr.npy', mmap_mode='r'); o = np.array([S['ox'], S['oy']]); k = np.flatnonzero(np.abs(v[:, :2]-o).max(1) < 500); p, z, st = v[k, :2]-o, v[k, 2], at[k, 0]
    except Exception as e: print('  no rail structure data', e); p, z, st = np.zeros((0, 2)), np.zeros(0), np.zeros(0)
    for l in S['levels']:
        l['open'] = False
        if not l['edges']: continue
        m = shapely.contains_xy(l['poly'].buffer(4), p[:, 0], p[:, 1]) & (np.abs(z-l['z']) < 6) if len(p) else np.zeros(0, bool); l['open'] = l['ord'] >= 0 or (m.sum() > 3 and (st[m] == 1).mean() < .6) or l['ord'] in OPEN.get(S['slug'], ())
    op = [l for l in S['levels'] if l['open']]
    if not op: return
    zp = min(l['z'] for l in op)
    for l in S['levels']: l['open'] |= l['z'] >= zp-.5 and l['ord'] >= -1 and l['poly'].area > 260
    ex = [l['z'] for l in S['levels'] if l['ord'] == 0 and l['exits']]
    if ex: zg = float(np.median(ex))
    else:                                                              # no street storey published: low part of the terrain around the station
        g = unary_union([l['poly'].buffer(0) for l in op]); a = g.buffer(110).difference(g.buffer(25)); X, Y = np.meshgrid(np.arange(*a.bounds[::2], 9.), np.arange(*a.bounds[1::2], 9.)); w = shapely.contains_xy(a, X.ravel(), Y.ravel()); zg = float(np.nanpercentile(dem(A+'derived/dem_hk5.tif', X.ravel()[w]+S['ox'], Y.ravel()[w]+S['oy']), 12))
    hi = [l for l in S['levels'] if l['open'] and l['z'] > zg+3.2]; lo = [l for l in S['levels'] if l['open'] and l['edges'] and l['z'] <= zg+3.2]; C = lambda L, b: [c.buffer(b, cap_style='flat') for q, c in C2s if any(q is l for l in L)]
    if hi or lo: S['grade'].append((unary_union([l['poly'].buffer(6) for l in S['levels'] if l['open'] or l['ord'] == 0]+C(hi, 6)), zg, 32.))
    for l in lo: S['grade'].append((unary_union([l['poly'].buffer(2)]+[u['g'].buffer(2) for u in l['units'] if u['k'] == 'track']+C([l], 4.5)), l['z']-1.55, float(np.clip(1.6*(zg-l['z']), 9., 36.))))
    X = [(np.asarray(e['xy'], float)[:2], l['z']) for l in S['levels'] for e in l['exits']]; k = np.zeros(len(X), bool)      # an exit on natural ground beside a lower platform: the slope does not carry the hill away
    if X: q = np.array([v for v, _ in X]); k = np.abs(np.array([z for _, z in X])-dem(A+'derived/dem_hk5.tif', q[:, 0]+S['ox'], q[:, 1]+S['oy'])) < 2.5
    for i, (g, z, fe) in enumerate(S['grade']):
        near = [g.distance(Point(v)) for (v, h), ok in zip(X, k) if ok and h > z+6]
        dr = max([h for (v, h), ok in zip(X, k) if ok and h > z+6 and g.distance(Point(v)) < fe] or [z])-z; m_ = max(min(near)+2, 7., .85*dr if dr > 14 else 0.) if near else fe      # not steeper than the grid can carry
        if m_ < fe: S['grade'][i] = (g, z, float(m_), float(fe) if dr > 14 else 0., np.array([v for (v, h), ok in zip(X, k) if ok and h > z+6])); S.setdefault('steep', []).append((round(z, 1), round(fe), round(S['grade'][i][2])))
def hk(S): return S.get('op') == 'mtr' or S.get('reg') == 'HK'
class Ground:
    """street surface in local coordinates: triangulated grid, so that everything laid on it is coplanar. ref='dem_hk5' (Hong Kong) or 'dem_10' for the map, 'best' for plates"""
    def __init__(s, S, bounds, cell=7., ref='best'):
        x0, y0, x1, y1 = bounds; s.x0, s.y0, s.c = np.floor(x0/cell)*cell-cell, np.floor(y0/cell)*cell-cell, cell; s.nx, s.ny = int((x1-s.x0)/cell)+4, int((y1-s.y0)/cell)+4
        X, Y = np.meshgrid(s.x0+np.arange(s.nx)*cell, s.y0+np.arange(s.ny)*cell); px, py = X.ravel()+S['ox'], Y.ravel()+S['oy']; z = dem(A+f"derived/{'dem_30' if hk(S) else 'dem_10'}.tif", px, py)
        if ref == 'best':
            zx = [l['z'] for l in S['levels'] if l['ord'] == 0] if S.get('op') == 'mtr' else []
            if hk(S): q = dem(A+'derived/dem_hk5.tif', px, py); z = np.where(np.isfinite(q) & ~((q-z > 6) & (z < (max(zx) if zx else 0)+6)), q, z)   # podiums out
            ex = [(np.asarray(e['xy']), l['z']) for l in S['levels'] for e in l['exits']]                       # street exits with published levels
            if ex and S.get('op') == 'mtr':
                P = np.array([p for p, _ in ex]); zz = np.array([v for _, v in ex]); r = zz-dem(A+'derived/dem_hk5.tif', P[:, 0]+S['ox'], P[:, 1]+S['oy']); k = np.isfinite(r) & (np.abs(r) < 4.)
                if k.any():
                    P, r = P[k], r[k]; d2 = (X.ravel()[:, None]-P[:, 0])**2+(Y.ravel()[:, None]-P[:, 1])**2; w = 1/(d2+25.); z = z+(w*r).sum(1)/w.sum(1)*np.exp(-d2.min(1)/60.**2)
        if ref == 'dem_hk5': q = dem(A+'derived/dem_hk5.tif', px, py); z = np.where(np.isfinite(q), q, z)
        z = np.where(np.isfinite(z), z, 0.); s.Z = z.reshape(s.ny, s.nx)
        if ref == 'best':                                              # streets are smooth
            for _ in range(2 if S.get('grade') else 1): Q = np.pad(s.Z, 1, mode='edge'); s.Z = (Q[1:-1, 1:-1]*4+Q[:-2, 1:-1]*2+Q[2:, 1:-1]*2+Q[1:-1, :-2]*2+Q[1:-1, 2:]*2+Q[:-2, :-2]+Q[2:, 2:]+Q[:-2, 2:]+Q[2:, :-2])/16
        P = shapely.points(X.ravel(), Y.ravel())
        for g, zg, fe, *ff in S.get('grade', []):
            if ff and ff[0] and 'vf' in S: q = shapely.get_coordinates(shapely.shortest_line(g, P)).reshape(-1, 2, 2); q = q[:, 1]-q[:, 0]; n = np.linalg.norm(q, axis=1); far = np.clip((np.min(np.linalg.norm(np.c_[X.ravel(), Y.ravel()][:, None]-ff[1][None], axis=2), 1)-14)/26, 0, 1); fe = fe+(1.25*ff[0]-fe)*np.maximum(np.clip(-(q@S['vf'])/np.maximum(n, 1e-6)*2+.5, 0, 1), far)      # a hill in front of the platforms is taken away, the one behind them stays at the exits that stand on it
            w = np.clip(1-shapely.distance(g, P)/fe, 0, 1).reshape(s.Z.shape); w = w*w*(3-2*w); s.Z = np.minimum(s.Z, zg)*w+s.Z*(1-w)
    def __call__(s, p):
        p = np.atleast_2d(np.asarray(p, float)); u, v = (p[:, 0]-s.x0)/s.c, (p[:, 1]-s.y0)/s.c; j, i = np.clip(np.floor(u).astype(int), 0, s.nx-2), np.clip(np.floor(v).astype(int), 0, s.ny-2); u, v = np.clip(u-j, 0, 1), np.clip(v-i, 0, 1); Z = s.Z
        return np.where(u >= v, Z[i, j]*(1-u)+Z[i, j+1]*(u-v)+Z[i+1, j+1]*v, Z[i, j]*(1-v)+Z[i+1, j]*(v-u)+Z[i+1, j+1]*u)
    def tess(s, M, G, dz, col, **k):
        """polygon laid on the surface, split at the grid triangles"""
        o = M.new(); V = []
        for p0 in polys(G):
            pr = shapely.prepared.prep(p0); x0, y0, x1, y1 = p0.bounds; j0, j1, i0, i1 = int((x0-s.x0)//s.c), int((x1-s.x0)//s.c), int((y0-s.y0)//s.c), int((y1-s.y0)//s.c)
            for j in range(j0, j1+1):
                for i in range(i0, i1+1):
                    a, b, c, d = [(s.x0+(j+q)*s.c, s.y0+(i+w)*s.c) for q, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
                    for t in ((a, b, c), (a, c, d)):
                        q = Polygon(t)
                        if pr.contains(q): V.append(t); continue
                        if not pr.intersects(q): continue
                        for g in polys(p0.intersection(q)):
                            for h in shapely.constrained_delaunay_triangles(g).geoms: V.append(h.exterior.coords[:3])
        if not V: return
        k['fl'] = k.get('fl', 0) | 8
        q = np.array(V)[:, :, :2]; cr = (q[:, 1, 0]-q[:, 0, 0])*(q[:, 2, 1]-q[:, 0, 1])-(q[:, 1, 1]-q[:, 0, 1])*(q[:, 2, 0]-q[:, 0, 0]); q = q[np.abs(cr) > 1e-4]; w = cr[np.abs(cr) > 1e-4] < 0; q[w] = q[w][:, ::-1]; q = q.reshape(-1, 2)
        M.add(np.c_[q, s(q), np.full(len(q), dz)], np.arange(len(q)).reshape(-1, 3), col, obj=o, **k)
def sweep(g, vf, d):
    """area covered while g moves by d towards the camera"""
    if d <= 0 or g.is_empty: return g
    out = [g]; v = -np.asarray(vf)*d
    for p in polys(g.simplify(.25)):
        c = np.array(p.exterior.coords)[:, :2]
        for a, b in zip(c, c[1:]):
            q = Polygon([a, b, b+v, a+v])
            if q.area > 1e-6: out.append(q if q.is_valid else q.buffer(0))
    return shapely.union_all(out, grid_size=.005)
def bands(z0, z1, zref):
    """soil bands: 5 m steps of true depth below the reference street level"""
    k = [zref-5*i for i in range(-8, 40)]; q = [z0]+sorted(x for x in k if z0+.05 < x < z1-.05)+[z1]; return list(zip(q, q[1:]))
def soil(M, line, z0, top, zref, obj, part=8, normal=None, wall=False):
    """vertical earth face along a polyline from z0 up to top (scalar or one value per vertex)"""
    c = np.array(line.segmentize(1.2 if callable(top) else 3.5).coords)[:, :2]; top = np.broadcast_to(top(c)+.03 if callable(top) else top, len(c)); n = len(c); hi = float(top.max())
    for a, b in bands(z0, hi, zref):
        lo_, hi_ = np.minimum(np.full(n, a), top), np.minimum(np.full(n, b), top); d = min(max(int((zref-(a+b)/2)//5), 0), len(STRATA)-1)
        M.strip(np.c_[c, lo_, np.zeros(n)], np.c_[c, hi_, np.zeros(n)], tuple(getattr(M, 'dim', 1.)*v for v in STRATA[d]), mat=RETAIN if wall and zref-(a+b)/2 < 21 else SOIL, obj=obj+d % 2, part=part)
def fill(g, a=500.):
    """small holes closed; city blocks inside a ring of passages stay"""
    return unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > a]) for p in polys(g)]+[Polygon()])
def footprints(S, H, vf, C2s, pad=2.6, close=9.):
    """excavated storeys: [(floor z, polygon)], deepest first"""
    Q = []
    for l in S['levels']:
        g = unary_union([l['poly'].buffer(0)]+[u['g'] for u in l['units'] if u['k'] == 'track'])
        if g.is_empty: continue
        c = g.representative_point(); z = float(H([[c.x, c.y]])[0]); P = np.array(g.envelope.exterior.coords); hz = np.median(H(np.array([q.representative_point().coords[0][:2] for q in polys(g)])))
        if not l.get('under', l['z'] <= hz-1.6): continue
        tr = [C for lv, C in C2s if lv is l]; f = l['z']-(1.62 if tr else .7); w = l.get('box'); g = unary_union([g.buffer(pad, quad_segs=4)] if w is None else [g.intersection(w).buffer(pad, quad_segs=4), g.difference(w).difference(l['tube']).buffer(.6, quad_segs=4)]+[Polygon()]); g = unary_union([g]+[C.buffer(4.3, cap_style='flat') for C in tr]).buffer(3).buffer(-3).simplify(.1); Q.append([f, fill(g)])
    Q.sort(key=lambda q: q[0]); R = []
    for f, g in Q:
        if R and f-R[-1][0] < .9: R[-1][1] = unary_union([R[-1][1], g])
        else: R.append([f, g])
    out, acc = [], Polygon()                                           # no thin soil fins between neighbouring openings
    for f, g in R: acc = unary_union([acc, g]); c = acc.buffer(close, quad_segs=3).buffer(-close, quad_segs=3); acc = fill(c.union(acc)).simplify(.08); out.append((f, acc))
    return out
def sweep_ray(g, f, vf, cot, H, far=400.):
    """trace of a floor outline at height f on the terrain, followed along the view ray towards the camera"""
    out = [g]; vf = np.asarray(vf)
    for p in polys(g):
        c = np.array(p.exterior.segmentize(5).coords)[:, :2]; d = np.zeros(len(c)); act = np.ones(len(c), bool)
        for s in np.arange(1.5, far, 1.5): z = H(c-vf*s); act &= z > f+s/cot; d[act] = s; act = act if act.any() else act
        for a, b, da, db in zip(c, c[1:], d, d[1:]):
            q = Polygon([a, b, b-vf*(db+1.), a-vf*(da+1.)])
            if q.area > 1e-6: out.append(q if q.is_valid else q.convex_hull)
    return fill(shapely.union_all(out, grid_size=.005).buffer(1.5, join_style=2).buffer(-1.5, join_style=2), 120.)
def excavate(M, F, H, vf, cot, block=None, zref=0., bench=()):
    """cot: horizontal metres towards the camera per metre of height along the view ray; None = cut away up to the block front. Returns the opening at street level"""
    FAR = 3000.
    def op(z, k): return unary_union([sweep(F[j][1], vf, FAR if cot is None else max(z-F[j][0], 0)*cot) for j in range(k)]) if k else Polygon()
    clip = (lambda g: MultiPolygon(polys(g.intersection(block)))) if block is not None else (lambda g: MultiPolygon(polys(g)))
    SW = None if cot is not None else [clip(shapely.difference(sweep(g, vf, FAR), unary_union([b for i, b in bench if i > k]+[Polygon()]), grid_size=.005)) for k, (f, g) in enumerate(F)]
    def O(z, k): return clip(op(z, k)) if cot is not None else MultiPolygon(polys(shapely.union_all(SW[:k], grid_size=.005))) if k else MultiPolygon()
    inner = block.exterior.buffer(.03) if block is not None else Polygon(); regions = []
    def floor(i):
        """floor of a storey, and its thin rims that lie above the terrain: those stay street"""
        f, g = F[i]; o = O(f, i+1); fl = MultiPolygon(polys(shapely.difference(o, O(f, i), grid_size=.005))); fl = MultiPolygon(polys(shapely.intersection(fl, MultiPolygon(polys(g)), grid_size=.005))) if cot is not None else fl
        thin_ = [p for p in polys(fl.difference(fl.buffer(-.6).buffer(.65))) if float(H(np.array(p.exterior.segmentize(2.).coords)[:, :2]).mean()) < f+.05]; rim = unary_union(thin_+[Polygon()]); return o, MultiPolygon(polys(shapely.difference(fl, rim, grid_size=.005))), rim
    FL = [floor(i) for i in range(len(F))]
    for _ in range(3 if cot is None else 0):                           # ledges under a metre wide on a pit wall go to the deeper pit beside them (plates; at map scale they are not seen)
        add = {}
        for i in range(1, len(FL)):
            fl = FL[i][1]
            for p in polys(fl.difference(fl.buffer(-.45, join_style=2).buffer(.5, join_style=2))):
                j = next((j for j in range(i) if FL[j][1].distance(p) < .06 and FL[j][1].buffer(.06).intersection(p.boundary).length > .15*p.length), None) if .01 < p.area < 5. else None
                if j is not None: add.setdefault(j, []).append(p.buffer(.004, join_style=2))
        if not add: break
        F = [(f, unary_union([g, *add[i]]) if i in add else g, *r) for i, (f, g, *r) in enumerate(F)]; SW = [clip(shapely.difference(sweep(g, vf, FAR), unary_union([b for i, b in bench if i > k]+[Polygon()]), grid_size=.005)) for k, (f, g, *_) in enumerate(F)]; FL = [floor(i) for i in range(len(F))]
    for i in range(1, len(FL)):                                        # hair-thin strips of a floor beside a deeper one would stand as a wall in front of it: they belong to the deepest neighbour
        o, fl, rim = FL[i]; hair = [p for p in polys(fl.difference(fl.buffer(-.15, join_style=2).buffer(.2, join_style=2))) if p.area > 1e-6]; gone = []
        for p in hair:
            j = next((j for j in range(i) if FL[j][1].distance(p) < .06 and FL[j][1].buffer(.4).intersection(p).area > .6*p.area), None)
            if j is not None: FL[j] = (FL[j][0], MultiPolygon(polys(unary_union([FL[j][1], p.buffer(.03, join_style=2)]))), FL[j][2]); gone.append(p.buffer(.03, join_style=2))
        if gone: FL[i] = (o, MultiPolygon(polys(shapely.difference(fl, unary_union(gone), grid_size=.005))), rim)
    for i, (f, g) in enumerate(F):
        up = F[i+1][0] if i+1 < len(F) else None; o, fl, _ = FL[i]; obj = M.new(); M.obj += 3
        M.flat(fl, f, 0., tuple(getattr(M, 'dim', 1.)*v for v in STRATA[min(max(int((zref-f)//5), 0), len(STRATA)-1)]), mat=SOIL, part=9); regions.append((f, fl))
        after = FL[i+1][1].buffer(.1) if up is not None else Polygon(); shapely.prepare(after)
        def nxt(q, after=after): d = np.gradient(q, axis=0); m = np.c_[d[:, 1], -d[:, 0]]/np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]*.12; return shapely.contains_xy(after, q[:, 0]+m[:, 0], q[:, 1]+m[:, 1])     # the next floor goes on behind this wall
        for p in polys(o):
            for r in [p.exterior, *p.interiors]:
                c = np.array(r.coords)[:, :2]; c = c if (r.is_ccw) == (r.coords[:] == p.exterior.coords[:]) else c[::-1]; d = np.diff(c, axis=0); nb = np.c_[d[:, 1], -d[:, 0]]@vf/np.maximum(np.linalg.norm(d, axis=1), 1e-9); k = 0
                while k < len(d):
                    if nb[k] < .012: k += 1; continue
                    j = k
                    while j < len(d) and nb[j] >= .012: j += 1
                    for t in lns(LineString(c[k:j+1]).difference(inner)):
                        if t.length > .05: soil(M, t, f, (lambda q, up=up: H(q)) if up is None else (lambda q, up=up: np.where(nxt(q), up, np.minimum(H(q), up))), zref, obj, wall=True)
                    k = j
    if cot is None: lip = O(0, len(F))
    else: lip = MultiPolygon(polys(unary_union([sweep_ray(g, f, vf, cot, H) for f, g in F]))) if F else MultiPolygon()
    rims = unary_union([q[2] for q in FL]+[Polygon()]); lip = lip if rims.is_empty else MultiPolygon(polys(shapely.difference(lip, rims, grid_size=.005))); return lip, regions
def lip_edge(M, lip, H, block=None, ring=False):
    """cut edge of the street: slab of road construction with thickness"""
    M.part = 10; ex = block.exterior.buffer(.05) if block is not None else Polygon()
    for p in polys(lip):
        for r in [p.exterior, *p.interiors]:
            ccw = r.is_ccw == (r.coords[:] == p.exterior.coords[:]); c = LineString(r.coords if ccw else r.coords[::-1])
            for t in lns(c.difference(ex)):
                if t.length < .3: continue
                q = np.array(t.segmentize(3.5).coords)[:, :2]; o = M.new(); z = H(q); n = len(q); nn = normals(q); Z = lambda w, h: np.c_[q-nn*w, z, np.full(n, h)]
                if ring:                                               # map scale: paving, asphalt, sub-base and fill as readable layers under a light kerb
                    for a, b, k in ((-3.0, -1.7, '#A98C63'), (-1.7, -.8, '#8D8A85'), (-.8, -.16, '#3E4042')): M.strip(Z(-.02, a), Z(-.02, b), hx(k), obj=o, fl=NOLINE)
                    M.strip(Z(-.02, -.16), Z(-.02, .3), hx('#F1EFEA'), obj=o); M.strip(Z(0, .3), Z(1.2, .3), hx('#F1EFEA'), obj=o); M.strip(Z(1.2, .3), Z(1.2, 0), hx('#CFCCC4'), obj=o); M.new(); continue
                M.strip(Z(0, -.62), Z(0, -.18), hx('#8D8A85'), obj=o); M.strip(Z(0, -.18), Z(0, .06), hx('#4B4D4F'), obj=o+0); M.strip(Z(0, .06), Z(.32, .06), hx('#DDDBD6'), obj=o); M.new()
def block_faces(M, block, regions, H, G, base, vf, zref):
    """outer faces of the block with the soil section"""
    c = np.array(block.exterior.coords)[:, :2]; c = c if block.exterior.is_ccw else c[::-1]; o = M.new(); M.obj += 3
    for a, b in zip(c, c[1:]):
        d = b-a; n = np.array([d[1], -d[0]])/np.linalg.norm(d)
        if n@vf > -.02: continue
        e = LineString([a, b])
        for top, reg in [(H, G)]+[(f, r) for f, r in regions]:
            for t in lns(e.intersection(reg.buffer(.02))):
                if t.length > .1: soil(M, t if np.dot(np.array(t.coords[-1])-t.coords[0], d) > 0 else LineString(t.coords[::-1]), base, top, zref, o, part=8)
@functools.lru_cache(None)
def bitems(): return np.load(A+'derived/bld_items.npy', mmap_mode='r'), np.load(A+'derived/bld_rings.npy', mmap_mode='r'), np.load(A+'derived/bld_verts.npy', mmap_mode='r')
@functools.lru_cache(None)
def bbox4():
    I = bitems()[0]; return np.stack([np.array(I[k]) for k in ('x0', 'y0', 'x1', 'y1')])
@functools.lru_cache(None)
def tiles():
    """official city tiles that the building list does not know yet: {footprint row: model number (60000+)}, {number: slug}. Cached beside the meshes, renewed when the model index changes"""
    src, out = A+'models/index_hk.json', A+'stations/tiles_hk.json'
    if not os.path.exists(src): return {}, {}
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        import pyarrow.parquet as pq
        ids = json.load(open(A+'derived/bld_lm.json')); T = [m for m in json.load(open(src)) if m.get('kind') == 'tile' and m['slug'] not in ids and m.get('replaces')]; want = {o: 60000+k for k, m in enumerate(T) for o in m['replaces']}; import pyarrow as pa, pyarrow.compute as pc; vs = pa.array(list(want)); rows = {}; n = 0; f = pq.ParquetFile(A+'derived/bld_ids.parquet')
        for b in f.iter_batches(200000, columns=['oid']):
            c = b.column(0); m = pc.is_in(c, value_set=vs.cast(c.type)).to_numpy(zero_copy_only=False)
            for i in np.flatnonzero(m): rows[int(n+i)] = want[c[int(i)].as_py()]
            n += len(b)
        t = f'{out}.{os.getpid()}'; json.dump(dict(rows=rows, slugs={60000+k: m['slug'] for k, m in enumerate(T)}), open(t, 'w')); os.replace(t, out)
    d = json.load(open(out)); return {int(k): v for k, v in d['rows'].items()}, {int(k): v for k, v in d['slugs'].items()}
def buildings(S, area):
    """rows of bld_items whose box meets the area: (row, polygon local, item)"""
    I, R, V = bitems(); B = bbox4(); x0, y0, x1, y1 = area.bounds; k = np.flatnonzero((B[0] < x1+S['ox']) & (B[2] > x0+S['ox']) & (B[1] < y1+S['oy']) & (B[3] > y0+S['oy'])); out = []
    for i in k:
        it = I[i]
        if float(it['h']) <= .3: continue                              # rows switched off: fields and ponds taken for houses
        if hk(S) and not it['lm'] and int(i) in tiles()[0]: it = it.copy(); it['lm'] = tiles()[0][int(i)]
        rr = [np.array(V[int(a):int(a)+int(n)], float)-(S['ox'], S['oy']) for a, n in R[int(it['ring0']):int(it['ring0'])+int(it['nring'])]]
        if len(rr[0]) < 3: continue
        g = Polygon(rr[0], [h for h in rr[1:] if len(h) > 2]); g = g if g.is_valid else g.buffer(0)
        if not g.is_empty and g.intersects(area): out.append((int(i), g, it))
    return out
@functools.lru_cache(None)
def landmarks():
    ids = json.load(open(A+'derived/bld_lm.json')) if os.path.exists(A+'derived/bld_lm.json') else {}; out = {}
    for f in ('hk', 'sz', 'gz', 'dg', 'fs', 'mo', 'zh', 'zs', 'hz'):
        p = A+f'models/index_{f}.json'
        if os.path.exists(p):
            for m in json.load(open(p)):
                if m['slug'] in ids: out[ids[m['slug']]] = m
            if f == 'hk': by = {m['slug']: m for m in json.load(open(p))}; out.update({k: by[v] for k, v in tiles()[1].items() if v in by})
    return out
SEEDC = [hx(c) for c in ('#DDDCD8', '#D3D4D3', '#E3E0D9', '#CBD0D2', '#D8D3CB', '#C9CCCB')]
def edges3(M, g, H, z0, h, col, r=.07):
    """thin edge bars of a glass volume"""
    for p in polys(g):
        c = np.array(p.simplify(.4).exterior.coords)[:, :2]
        for zl in (h,): M.beam(c, -r, r, z0, zl-.1, zl+.04, col, caps=False, fl=NOLINE, mat=METAL)
        for q in c[:-1]: M.beam(np.array([q-(r, 0), q+(r, 0)]), -r, r, z0, 0, h, col, fl=NOLINE, mat=METAL)
