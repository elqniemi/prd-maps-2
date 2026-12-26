"""surveyed Hong Kong streets around a station: pavements, lane paint, railings, trees, lamp posts, signals, footbridges and road decks (module ground, docs/ground.md)"""
import numpy as np, shapely, os, functools
from mesh import *; import dress as D, text3d as X3
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
A = '/home/user/prd-atlas/data/derived/'
COL = {101: '#8E9092', 102: '#B2B1AC', 103: '#C5C2BB', 104: '#C7A390', 105: '#BCB9B2', 106: '#CECAC2', 107: '#BBB9B2', 108: '#B27F73', 109: '#BEBBB2', 110: '#A8A59E', 111: '#DDBF66', 112: '#D9BE62', 113: '#BFA17B'}
ROAD = (101, 102, 110); DASH = {101: (2, 4), 102: (3, 6), 103: (4, 8), 104: (4, 2), 105: (6, 3), 7: (1, 1), 48: (1, 1), 106: (1, 1), 107: (1, 1), 108: (1, 3.5), 178: (.72, .64), 54: (.53, .51), 55: (.53, .51), 58: (.53, .51), 161: (.53, .51), 13: (.6, .3), 15: (.6, .3)}; DUAL = {1, 2, 3, 12, 13, 14, 15, 40}
@functools.lru_cache(None)
def arr(n): p = A+n+'.npy'; return np.load(p, mmap_mode='r') if os.path.exists(p) else None
@functools.lru_cache(None)
def boxes(n): a = arr(n); return np.stack([a['x0'], a['y0'], a['x1'], a['y1']]).astype(float) if 'x0' in a.dtype.names else np.stack([a['x'], a['y'], a['x'], a['y']]).astype(float)
def pick(n, S, g):
    x0, y0, x1, y1 = g.bounds; B = boxes(n); return np.flatnonzero((B[0] < x1+S['ox']) & (B[2] > x0+S['ox']) & (B[1] < y1+S['oy']) & (B[3] > y0+S['oy']))
def polygons(S, g):
    """{class: polygon in local coordinates, clipped to g}"""
    I, R, V = arr('hks_ar_items'), arr('hks_ar_rings'), arr('hks_ar_verts'); out = {}
    if I is None: return out
    for i in pick('hks_ar_items', S, g):
        it = I[i]; r = [np.array(V[int(a):int(a)+int(n)], float)-(S['ox'], S['oy']) for a, n in R[int(it['ring0']):int(it['ring0'])+int(it['nring'])]]
        if len(r[0]) < 3: continue
        q = Polygon(r[0], [h for h in r[1:] if len(h) > 2]); out.setdefault(int(it['cls']), []).append(q if q.is_valid else q.buffer(0))
    return {k: MultiPolygon(polys(shapely.intersection(unary_union(v), g, grid_size=.005))) for k, v in out.items()}
def lines(n, S, g, z=False):
    I, V = arr(n+'_items'), arr(n+'_verts')
    if I is None: return
    for i in pick(n+'_items', S, g):
        it = I[i]; v = np.array(V[int(it['v0']):int(it['v0'])+int(it['nv'])], float)-(S['ox'], S['oy'], 0)
        if len(v) > 1 and np.ptp(v[:, 0])+np.ptp(v[:, 1]) > .05: yield i, it, v
def points(n, S, g):
    I, T = arr(n+'_items'), arr(n+'_attr')
    if I is None: return
    k = pick(n+'_items', S, g); P = np.c_[np.array(I['x'][k], float)-S['ox'], np.array(I['y'][k], float)-S['oy']]; w = shapely.contains_xy(g, P[:, 0], P[:, 1]) if len(k) else np.zeros(0, bool)
    for i, p in zip(k[w], P[w]): yield i, I[i], T[i], p
def paint(M, S, H, R, G):
    """lane paint, yellow boxes, arrows and lettering on the carriageway"""
    M.part = 13; W = hx('#F0EFEA'); Y = hx('#D9B94E'); RR = unary_union([R, G.buffer(-.1)]) if False else G.buffer(-.1); shapely.prepare(RR)
    def rib(c, a, b, col):
        for t in lns(LineString(c).intersection(RR)):
            if t.length > .15: q = np.array(t.segmentize(3.).coords)[:, :2]; k = len(q); nn = normals(q); z = H(q); M.strip(np.c_[q+nn*b, z, np.full(k, .035)], np.c_[q+nn*a, z, np.full(k, .035)], col, fl=NOLINE|NOSHADOW)
    for i, it, v in lines('hks_ln', S, G):
        c = int(it['cls'])
        if c not in (120, 121, 122): continue
        g = LineString(v[:, :2]); code = int(it['lanes']); col = W if c == 120 else Y; w = max(float(it['width']), .11); L = g.length
        if not g.intersects(RR): continue
        offs = [(-w/2, -w/2+.12), (w/2-.12, w/2)] if code in DUAL else [(-max(w, .14)/2, max(w, .14)/2)]
        if code in DASH and c != 122:
            a, b = DASH[code]; ph = float(it['h']) if np.isfinite(it['h']) else 0.; s = np.arange(-(ph % (a+b)), L, a+b); seg = [(max(x, 0), min(x+a, L)) for x in s if min(x+a, L)-max(x, 0) > .1]
        else: seg = [(0, L)]
        for x, y in seg[:400]:
            q = sub(g, x, y, 4.)
            if len(q) > 1: [rib(q, o0, o1, col) for o0, o1 in offs]
    for i, it, at, p in points('hks_pt', S, RR):
        if int(it['cls']) != 50 or not np.isfinite(at['dir']): continue
        s = int(at['sub']); a = np.radians(float(at['dir'])); d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); T = []
        if 17 <= s <= 30:
            L = 4. if s % 2 else 6.; k = (s-17)//2; st, lf, rt = k in (0, 3, 4, 6), k in (1, 3, 5, 6), k in (2, 4, 5, 6); top = L/2 if st else L*.18; T += [[(-L/2, -.08), (top-(1. if st else 0), -.08), (top-(1. if st else 0), .08)], [(-L/2, -.08), (top-(1. if st else 0), .08), (-L/2, .08)]]
            if st: T.append([(L/2-1.1, -.32), (L/2, 0), (L/2-1.1, .32)])
            for on, e in ((lf, 1), (rt, -1)):
                if on: x = L*.10; T += [[(x-.10, 0), (x+.10, 0), (x+.45, e*.55)], [(x-.10, 0), (x+.45, e*.55), (x+.2, e*.60)], [(x-.12, e*.62), (x+.85, e*.45), (x+.72, e*1.0)]]
        elif s in (33, 47, 135, 136, 34):
            for j, t in enumerate({33: ('BUS', 'LANE'), 34: ('TRAM', 'LANE'), 47: ('BUS', 'STOP'), 135: ('望右', 'LOOK', 'RIGHT'), 136: ('望左', 'LOOK', 'LEFT')}[s]):
                z = (.9 if s < 100 else .42); x = -X3.width(t, z, 'HK', 'B')/2
                for ch in t:
                    q, ad = X3.glyph(ch, 'HK', 'B')
                    if len(q): T += [[(v_*z*(2.2 if s < 100 else 1.)-j*z*(2.6 if s < 100 else 1.15), -(u_*z+x)) for u_, v_ in t_] for t_ in q]
                    x += ad*z
        if not T: continue
        T = np.array(T); q = p+T.reshape(-1, 2)[:, :1]*d+T.reshape(-1, 2)[:, 1:]*n
        if shapely.contains_xy(RR, q[:, 0], q[:, 1]).all(): cr = np.cross(np.c_[T[:, 1]-T[:, 0], np.zeros(len(T))], np.c_[T[:, 2]-T[:, 0], np.zeros(len(T))])[:, 2]; f = np.arange(len(q)).reshape(-1, 3); f[cr < 0] = f[cr < 0][:, ::-1]; M.add(np.c_[q, H(q), np.full(len(q), .04)], f, W, fl=NOLINE|NOSHADOW)
def rails(M, S, H, G):
    """pedestrian railings, crash barriers, planters, estate walls and fences"""
    M.part = 13; g_ = G.buffer(-.15); steel = hx('#9AA4AA')
    for i, it, v in lines('hks_ln', S, G):
        c = int(it['cls'])
        if c not in (123, 124, 125, 126, 129, 130): continue
        for t in lns(LineString(v[:, :2]).intersection(g_)):
            if t.length < .5: continue
            q = np.array(t.segmentize(3.).coords)[:, :2]; z = H(q)
            if c in (123, 130):
                h = 1.1 if c == 123 else 1.9
                for a in (h, h*.52, .16): M.beam(q, -.025, .025, z, a-.05, a, steel, mat=METAL, fl=NOLINE, caps=False)
                P = np.array([t.interpolate(x).coords[0][:2] for x in np.arange(0, t.length, .5 if c == 123 else 1.2)]); k = np.arange(len(P)) % 4 == 0; v0, f0 = D.cube(-.012, .012, -.012, .012, .1, h); D.inst(M, v0, f0, np.tile(steel, (len(f0), 1)), P[~k], np.zeros((~k).sum()), H(P)[~k], mat=METAL, fl=NOLINE); v0, f0 = D.cube(-.04, .04, -.04, .04, 0, h+.05); D.inst(M, v0, f0, np.tile(steel, (len(f0), 1)), P[k], np.zeros(k.sum()), H(P)[k], mat=METAL, fl=NOLINE); [m.fill(13) for m in M.pt[-2:]]
            elif c == 126: k = len(q); nn = normals(q); M.strip(np.c_[q+nn*.14, z, np.full(k, .17)], np.c_[q-nn*.14, z, np.full(k, .17)], hx('#6E7173'), fl=NOLINE)
            else: h, w, col = {124: (.72, .18, '#C9C7C1'), 125: (.65, .15, '#BDB9B0'), 129: (2.1, .12, '#C7C2B8')}[c]; M.beam(q, -w, w, z, 0, h, hx(col))
def crowns():
    import city
    if not hasattr(crowns, 'T'):
        bl = lambda *a: city.blob(*a); T = {}
        T['broad'] = D.merge([(D.ngon(.055, 0, .46, 6), 0)]+[(bl(r, z, x, y, s), 1) for s, (r, z, x, y) in enumerate(((.62, .70, 0, 0), (.50, .60, .46, .10), (.48, .58, -.34, .36), (.46, .60, -.12, -.46), (.40, .78, .16, .22)))])
        fr = []
        for i in range(9):
            a = i*2*np.pi/9; d = np.array([np.cos(a), np.sin(a)]); n = np.array([-d[1], d[0]]); p = [np.r_[d*r, z] for r, z in ((.06, .93), (.45, .99), (.80, .92), (1.02, .76))]
            for j, (u, v) in enumerate(zip(p, p[1:])):
                w0, w1 = (.12, .15, .10)[j], (.15, .10, .02)[j]; V = np.array([np.r_[u[:2]+n*w0, u[2]-.03], np.r_[u[:2]-n*w0, u[2]-.03], np.r_[v[:2]-n*w1, v[2]-.03], np.r_[v[:2]+n*w1, v[2]-.03], u, v]); fr.append(((V, np.array([[4, 0, 3], [4, 3, 5], [1, 4, 5], [1, 5, 2]])), 1))
        T['palm'] = D.merge([(D.ngon(.05, 0, .95, 7, .035), 0)]+fr); T['cone'] = D.merge([(D.ngon(.05, 0, .3, 6), 0)]+[(D.ngon(r, a, b, 9, .05), 1) for r, a, b in ((1., .14, .56), (.78, .36, .78), (.5, .60, 1.)) ]); crowns.T = T
    return crowns.T
def trees(M, S, H, G, occ, rng):
    """surveyed street and park trees with their measured height and crown"""
    M.part = 13; g = G.buffer(-.4).difference(occ); C = crowns(); B = {k: [] for k in C}; n = 0
    for i, it, at, p in points('pt', S, g):
        if int(it['cls']) not in (3, 22): continue
        h = float(it['h']) if np.isfinite(it['h']) and it['h'] > 1.5 else 7.; r = float(at['len'])/2 if np.isfinite(at['len']) and at['len'] > .6 else h*.28; s = int(at['sub']); k = 'palm' if s == 2 else 'cone' if s == 4 else 'broad'; B[k].append((*p, min(h, 24.), np.clip(r, .8, 9.), s)); n += 1
    for k, P in B.items():
        if not P: continue
        P = np.array(P); v, f, t = C[k]; m = len(P); g0 = np.array([hx('#8A7F72')]*m, float); base = np.array([hx('#8A9F72'), hx('#839B6C'), hx('#93A877'), hx('#A3A67C'), hx('#6F8A66'), hx('#9AA986')], float)[np.clip(P[:, 4].astype(int), 0, 5)]; col = np.stack([g0, base*rng.uniform(.88, 1.1, (m, 1))], 1); D.inst(M, v, f, t, P[:, :2], rng.uniform(0, 6.28, m), H(P[:, :2]), col=col, fl=NOLINE, mat=np.tile(np.where(t == 1, LEAF, MATTE), m), sc=np.c_[P[:, 3], P[:, 3], P[:, 2]]); M.pt[-1][:] = 13
    return n
def furniture(M, S, H, G, R):
    """lamp posts at their surveyed places, traffic signals, bus shelters"""
    M.part = 13; st = hx('#8B949A'); M.lamps = getattr(M, 'lamps', []); g = G.buffer(-.3); n = 0
    for i, it, at, p in points('pt', S, g):
        c = int(it['cls'])
        if c == 10:
            z = float(H(p[None])[0]); a = np.radians(float(at['dir'])) if np.isfinite(at['dir']) else 0.; d = np.array([np.cos(a), np.sin(a)]); L = float(np.clip(at['len'], .4, 4.)) if np.isfinite(at['len']) else 1.6; h = float(it['h']) if np.isfinite(it['h']) and 3 < it['h'] < 14 else (9.5 if L > 1. else 5.5); D.obox(M, p, d, .16, .16, z, .1, h, st, mat=METAL, fl=NOLINE); D.obox(M, p+d*L/2, d, L, .09, z, h-.05, h+.05, st, mat=METAL, fl=NOLINE); q = p+d*L; D.obox(M, q, d, .8, .30, z, h-.09, h+.04, hx('#D8DADB'), nt=(7., 5.9, 4.2)); M.lamps.append([*q, z, h-.4, *(np.array((66., 50., 30.))*(.5 if h < 7 else 1.))]); n += 1
        elif c == 24 and np.isfinite(at['dir']):
            z = float(H(p[None])[0]); a = np.radians(float(at['dir'])); d = np.array([np.cos(a), np.sin(a)]); dk = hx('#2E3438'); D.obox(M, p, d, .10, .10, z, .1, 3.3, hx('#C9CCCD'), mat=METAL, fl=NOLINE); D.obox(M, p+d*.12, d, .20, .32, z, 2.3, 3.25, dk); red = int(it['seed']) % 2; [D.obox(M, p+d*.235, d, .03, .17, z, zz, zz+.17, hx(cc) if on else hx('#3B4145'), nt=nn if on else None, fl=NOLINE) for zz, cc, nn, on in ((2.98, '#C8322B', (5., .5, .3), red), (2.68, '#C99A36', (4., 2.6, .4), 0), (2.38, '#3E9A62', (.4, 4., 1.8), not red))]
        elif c == 28 and int(at['sub']) & 1:
            z = float(H(p[None])[0]); a = np.radians(float(at['dir'])) if np.isfinite(at['dir']) else 0.; d = np.array([-np.sin(a), np.cos(a)]); n_ = np.array([np.cos(a), np.sin(a)]); D.obox(M, p, d, 5.2, 1.5, z, 2.55, 2.68, hx('#C9CED0')); D.obox(M, p-n_*.65, d, 5., .06, z, .4, 2.3, hx('#C9DEE4'), mat=GLASS, alpha=.35, fl=NOSHADOW, nt=(1.6, 1.5, 1.3)); [D.obox(M, p+d*s, d, .1, .1, z, .1, 2.55, st, mat=METAL, fl=NOLINE) for s in (-2.4, 0, 2.4)]
    return n
def cutface(M, q, z, k, w, z0, z1):
    """dark section face where a deck is cut at the edge of the block"""
    d = q[k]-q[1 if k == 0 else -2]; d = d/max(np.linalg.norm(d), 1e-6); M.beam(np.array([q[k]-d*.02, q[k]+d*.10]), -w/2-.03, w/2+.03, float(z[k]), z0-.03, z1+.03, hx('#43484C'), fl=NOLINE)
def decks(M, S, H, G, foot, vf, cot, mesh):
    """footbridges, raised walkways, stairs and road decks (surveyed or fitted heights); mesh: area where the official 3D model already has them"""
    import build as Bd; M.part = 13; I, A_ = arr('ln_items'), arr('ln_attr'); con = hx('#C9C7C1'); g_ = G.difference(mesh); n = 0; own = unary_union([l['poly'].buffer(0) for l in S['levels']]+[Polygon()]); L_ = []; rd_ = MultiPolygon([p for p in polys(g_.buffer(-12).buffer(11.5)) if p.area > 900])      # a road deck along the rim would hang in the air
    for i, it, v in lines('ln', S, G):
        fl, c = int(it['flags']), int(it['cls'])
        if not fl & 33 or fl & 2 or c in (24, 25) or not np.isfinite(v[:, 2]).all() or int(A_['sub'][i]) == 33: continue
        ln = LineString(v[:, :2])
        if ln.distance(foot) >= 1. and ln.intersects(g_): L_.append((i, it, v, ln, ln.intersection(g_.buffer(-.4) if int(A_['sub'][i]) in (30, 31, 32) or c in (10, 11, 12, 13) else rd_)))
    pr = []; seen = {}                                                          # connected structures: kept when they belong to the station or stand mostly on the block
    def root(a):
        while seen.setdefault(a, a) != a: a = seen[a]
        return a
    for a in range(len(L_)):
        for b in range(a): 
            if L_[a][3].distance(L_[b][3]) < .8 and abs(float(np.median(L_[a][2][:, 2]))-float(np.median(L_[b][2][:, 2]))) < 5: seen[root(a)] = root(b)
    G_ = {}
    for a, q in enumerate(L_): G_.setdefault(root(a), []).append(a)
    slope = lambda m: float(np.ptp(H(np.concatenate([L_[a][2][:, :2] for a in m]))))
    ok = {a for m in G_.values() if (min(L_[a][3].distance(own) for a in m) < 4 or slope(m) < 4) and sum(L_[a][4].length for a in m) > (.35 if min(L_[a][3].distance(own) for a in m) < 4 else .72)*sum(L_[a][3].length for a in m) for a in m}; P_ = []; near = own.buffer(12); part = {a for m in G_.values() if sum(L_[a][4].length for a in m) < .9*sum(L_[a][3].length for a in m) for a in m}      # networks that go on beyond the block end 12 m from the station
    for a in sorted(ok):
        i, it, v, ln, inn = L_[a]; inn = inn.intersection(near) if a in part and not own.is_empty and int(A_['sub'][i]) in (30, 31, 32) else inn; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(v[:, :2], axis=0), axis=1))]
        for t in lns(inn):
            if t.length < 1.5: continue
            c = np.array(t.coords)[:, :2]; e = [float(ln.project(Point(p))) for p in c]; P_.append((i, it, np.c_[c, np.interp(e, s, v[:, 2])], min(e) > .5, max(e) < ln.length-.5, e[0] > e[-1]))
    pts = [np.array(q[2], float) for q in P_]; m_ = len(P_); lk = np.zeros((m_, m_), bool); hold = np.zeros(m_, bool)     # short pieces that touch neither the ground, the station nor a longer deck are left out
    for a, v in enumerate(pts):
        gz = H(v[:, :2]); hold[a] = (v[:, 2]-gz).min() < 2.2 or LineString(v[:, :2]).length > 25 or any(abs(l['z']-v[:, 2]).min() < 2.5 and l['poly'].distance(LineString(v[:, :2])) < 3 for l in S['levels'])
        for b in range(a): lk[a, b] = lk[b, a] = LineString(v[:, :2]).distance(LineString(pts[b][:, :2])) < 1.5 and v[:, 2].min() < pts[b][:, 2].max()+2.5 and pts[b][:, 2].min() < v[:, 2].max()+2.5
    for _ in range(m_): 
        h2 = hold | lk[:, hold].any(1)
        if (h2 == hold).all(): break
        hold = h2
    P_ = [q for q, k_ in zip(P_, hold) if k_]; up_ = []
    for i, it, v, c0, c1, rv in P_:
        fl, c = int(it['flags']), int(it['cls']); ln = LineString(v[:, :2]); z = v[:, 2]
        zf = float(np.median(z)); shp = shapely.affinity.translate(ln.buffer(max(float(it['width']), 2.)/2), *(vf*max(zf-float(np.median(H(v[:, :2]))), 0)*cot))
        if shp.intersection(foot).area > 6: continue                   # would cover the station
        w = float(np.clip(it['width'], 1.8, 16.)); foot_ = int(A_['sub'][i]) in (30, 31, 32) or c in (10, 11, 12, 13); n += 1; up_.append((ln, w))
        if fl & 32 and c == 12 and np.ptp(z) > .6: a, b = (v[0], v[-1]) if v[0, 2] < v[-1, 2] else (v[-1], v[0]); Bd.add_connector(M, dict(k='stairs', p=np.array([a, b]), w=min(w, 3.2))); M.part = 13; continue
        q = v[:, :2]; nn = normals(q)
        if foot_:
            M.beam(q, -w/2, w/2, z, -.5, 0, con); [cutface(M, q, z, k, w, -.5, 0.) for k, on in ((0, c1 if rv else c0), (-1, c0 if rv else c1)) if on]
            for s in (-1, 1): o = q+nn*s*(w/2-.06); M.beam(o, -.03, .03, z, 1.05, 1.12, hx('#8E989E'), mat=METAL, fl=NOLINE); M.strip(np.c_[o, z, np.zeros(len(o))], np.c_[o, z, np.full(len(o), 1.05)], hx('#C9DEE4'), mat=GLASS, alpha=.35, fl=NOSHADOW|NOLINE)
            if int(A_['covered'][i]) == 1:
                M.beam(q, -w/2-.2, w/2+.2, z, 2.7, 2.86, hx('#D9DAD8')); P = [ln.interpolate(x).coords[0][:2] for x in np.arange(1, ln.length, 4.5)]
                for p in P: j = np.argmin(np.linalg.norm(q-p, axis=1)); [D.obox(M, np.array(p)+nn[j]*s*(w/2-.1), nn[j], .12, .12, float(np.interp(ln.project(Point(p)), [ln.project(Point(x)) for x in q], z)), 0, 2.7, hx('#8E989E'), mat=METAL, fl=NOLINE) for s in (-1, 1)]
        else:
            pr.append((ln, q, z, w)); M.beam(q, -w/2, w/2, z, -1.3, 0, con); [cutface(M, q, z, k, w, -1.3, 0.) for k, on in ((0, c1 if rv else c0), (-1, c0 if rv else c1)) if on]; M.strip(np.c_[q+nn*(w/2-.3), z, np.full(len(q), .02)], np.c_[q-nn*(w/2-.3), z, np.full(len(q), .02)], hx(COL[101]), fl=NOLINE)
            for s0, s1 in ((-w/2, -w/2+.25), (w/2-.25, w/2)): M.beam(q, s0, s1, z, 0, .95, con)
    P = arr('hks_piers'); XY = np.zeros((0, 2))
    if P is not None:
        x, y = np.array(P['x'], float)-S['ox'], np.array(P['y'], float)-S['oy']; k = np.flatnonzero(shapely.contains_xy(g_, x, y) & (P['kind'] < 2)); XY = np.c_[x[k], y[k]]
        for i in k:
            p = np.array([x[i], y[i]]); z0 = float(H(p[None])[0]); zt = float(P['z_top'][i])
            if zt-z0 < 2 or foot.distance(Point(p)) < 2: continue
            if not any(l_.distance(Point(p)) < w_/2+2.5 for l_, w_ in up_): S['bare'] = S.get('bare', 0)+1; continue      # its deck is left out, so the pier is too
            a = np.radians(float(P['dir'][i])); d = np.array([np.cos(a), np.sin(a)]); w = float(np.clip(P['width'][i], .5, 3.)); v0, f0 = D.ngon(w/2, 0, 1, 14); M.add(np.c_[v0[:, :2]+p, np.where(v0[:, 2] > 0, zt, z0), np.zeros(len(v0))], f0, con)
    for ln, q, z, w in pr:                                             # columns at 26 m where the pier list has none (by rule, docs/stations.md)
        m = max(1, round(ln.length/26))
        for f in (np.arange(m)+.5)/m if ln.length > 9 else []:
            p = np.array(ln.interpolate(f, normalized=True).coords[0][:2]); zt = float(np.interp(f*ln.length, [ln.project(Point(a)) for a in q], z))-1.3; z0 = float(H(p[None])[0])
            if zt-z0 < 2.2 or not shapely.contains_xy(G, *p) or foot.distance(Point(p)) < 3 or len(XY) and np.linalg.norm(XY-p, axis=1).min() < 18: continue
            v0, f0 = D.ngon(min(w*.12, .9)+.25, 0, 1, 14); M.add(np.c_[v0[:, :2]+p, np.where(v0[:, 2] > 0, zt, z0), np.zeros(len(v0))], f0, con); XY = np.r_[XY, p[None]]
    return n
