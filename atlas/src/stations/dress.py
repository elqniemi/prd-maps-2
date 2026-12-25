"""Schematic dressing that follows the surveyed rooms: columns, light fixtures, benches, fare gates, machines, plant, people, tunnel lining, exit kiosks.
Positions of gates, machines and rooms come from the data; columns, benches, fixtures, plant and people are drawn by rule (q 2)."""
import numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union
from mesh import *
STEEL, DARK, PALE = hx('#A9B0B5'), hx('#3A4147'), hx('#E9E8E4')
NT_CEIL, NT_SIGN = (5.5, 5.2, 4.6), (2.4, 2.4, 2.3)
def obox(M, xy, d, L, W, zb, z0, z1, col, **k):
    """box centred at xy, L along unit direction d, W across"""
    d = np.asarray(d, float); M.beam(np.array([xy-d*L/2, xy+d*L/2]), -W/2, W/2, zb, z0, z1, col, **k)
def inst(M, tv, tf, tc, X, A, zb, col=None, mat=MATTE, nt=None, fl=0, al=None, sc=None):
    """instances of a template (tv local x,y,z) at positions X with rotation A; tc per-face colours, or an index into the rows of col"""
    n = len(X)
    if not n: return
    tv = np.broadcast_to(tv[None], (n, len(tv), 3)) if sc is None else tv[None]*np.asarray(sc, float)[:, None]; m = tv.shape[1]; c, s = np.cos(A), np.sin(A); x = X[:, None, 0]+c[:, None]*tv[:, :, 0]-s[:, None]*tv[:, :, 1]; y = X[:, None, 1]+s[:, None]*tv[:, :, 0]+c[:, None]*tv[:, :, 1]
    v = np.stack([x, y, np.broadcast_to(np.broadcast_to(zb, n)[:, None], x.shape), tv[:, :, 2]], -1).reshape(-1, 4); f = (tf[None]+np.arange(n)[:, None, None]*m).reshape(-1, 3)
    cc = np.broadcast_to(np.asarray(tc, float)[None], (n, len(tf), 3)) if col is None else col[np.arange(n)[:, None], np.asarray(tc)[None]]; o = M.new(); M.obj += n
    M.add(v, f, cc.reshape(-1, 3), mat=mat, nt=nt, fl=fl, obj=o, alpha=1. if al is None else np.repeat(al, m)); M.o[-1] = o+np.repeat(np.arange(n), len(tf))
def cube(x0, x1, y0, y1, z0, z1, tx=1., ty=1.):
    cx, cy = (x0+x1)/2, (y0+y1)/2; b = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; v = [[*p, z0] for p in b]+[[cx+(p[0]-cx)*tx, cy+(p[1]-cy)*ty, z1] for p in b]
    return np.array(v), np.array([[4, 5, 6], [4, 6, 7]]+[t for i in range(4) for t in ([i, (i+1) % 4, 4+(i+1) % 4], [i, 4+(i+1) % 4, 4+i])])
def merge(parts):
    V, F, T, n = [], [], [], 0
    for (v, f), t in parts: V.append(v); F.append(f+n); T += [t]*len(f); n += len(v)
    return np.concatenate(V), np.concatenate(F), np.array(T)
def ngon(r, z0, z1, n=12, r1=None):
    a = np.arange(n)*2*np.pi/n; r1 = r if r1 is None else r1; v = np.r_[np.c_[r*np.cos(a), r*np.sin(a), np.full(n, z0)], np.c_[r1*np.cos(a), r1*np.sin(a), np.full(n, z1)]]; i = np.arange(n); j = (i+1) % n
    return v, np.r_[np.c_[i, j, n+j], np.c_[i, n+j, n+i], np.c_[np.full(n-2, n), n+np.arange(1, n-1), n+np.arange(2, n)]]
def hexa(a, b, hx_, hy, z0, z1, k=1.):
    """limb: box from centre a at z0 to centre b at z1"""
    v = [[a[0]+sx*hx_, a[1]+sy*hy, z0] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]+[[b[0]+sx*hx_*k, b[1]+sy*hy*k, z1] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return np.array(v), np.array([[4, 5, 6], [4, 6, 7]]+[t for i in range(4) for t in ([i, (i+1) % 4, 4+(i+1) % 4], [i, 4+(i+1) % 4, 4+i])])
TOP = [(cube(-.12, .12, -.22, .22, .82, 1.46, .8, .92), 1), (ngon(.105, 1.50, 1.62, 7, .12), 2), (ngon(.12, 1.62, 1.74, 7, .06), 3)]; HEAD = TOP[1:]
def pose(k):
    """figure templates, facing +x. face classes: 0 trousers 1 top 2 skin 3 hair 4 accent"""
    leg = lambda x0, x1, s: [(hexa((x0, s*.09), ((x0+x1)/2+.05, s*.09), .055, .065, 0, .46), 0), (hexa(((x0+x1)/2+.05, s*.09), (x1, s*.08), .065, .075, .46, .88), 0), (cube(x0-.05, x0+.17, s*.09-.05, s*.09+.05, 0, .07), 3)]
    arm = lambda s, ex, hxx, hz: [(hexa((ex, s*.27), (0, s*.25), .045, .045, 1.12, 1.42), 1), (hexa((hxx, s*.25), (ex, s*.27), .038, .038, min(hz, 1.12), max(hz, 1.121)) if hz < 1.1 else hexa((ex, s*.27), (hxx, s*.18), .038, .038, 1.12, hz), 2)]
    if k == 'stand': return TOP+leg(0, 0, 1)+leg(.03, 0, -1)+arm(1, -.03, .02, .80)+arm(-1, -.02, .05, .82)
    if k == 'walk': return TOP+leg(.33, 0, 1)+leg(-.30, 0, -1)+arm(1, -.14, -.12, .84)+arm(-1, .10, .24, .88)
    if k == 'walk2': return TOP+leg(-.22, 0, 1)+leg(.24, 0, -1)+arm(1, .08, .18, .86)+arm(-1, -.10, -.10, .84)
    if k == 'phone': return TOP+leg(0, 0, 1)+leg(-.04, 0, -1)+arm(1, .05, .02, .80)+arm(-1, .12, .30, 1.32)+[(cube(.29, .31, -.23, -.15, 1.28, 1.42), 4)]
    if k == 'pack': return TOP+leg(.05, 0, 1)+leg(0, 0, -1)+arm(1, -.03, .06, .82)+arm(-1, .02, .10, .84)+[(cube(-.32, -.11, -.16, .16, .95, 1.42, .8, .85), 4)]
    if k == 'case': return TOP+leg(.24, 0, 1)+leg(-.22, 0, -1)+arm(1, .08, .16, .86)+arm(-1, -.16, -.30, .86)+[(cube(-.62, -.36, -.42, -.10, .06, .66), 4), (cube(-.41, -.38, -.36, -.16, .66, .92), 3)]
    if k == 'skirt': return TOP+[(ngon(.25, .48, .95, 8, .13), 4)]+[(cube(-.05+x, .05+x, s*.08-.045, s*.08+.045, 0, .5), 2) for s, x in ((1, .04), (-1, -.04))]+arm(1, -.03, .03, .82)+arm(-1, .05, .20, 1.05)
    if k == 'sit': return [((v-(0, 0, .40), f), t) for (v, f), t in TOP]+[(hexa((.02, s*.10), (.44, s*.10), .10, .08, .36, .52), 0) for s in (1, -1)]+[(cube(.36, .48, s*.10-.06, s*.10+.06, 0, .46), 0) for s in (1, -1)]+[(hexa((.24, s*.20), (0, s*.25), .05, .045, .55, 1.0), 1) for s in (1, -1)]
POSE = {k: merge(pose(k)) for k in ('stand', 'walk', 'walk2', 'phone', 'pack', 'case', 'skirt', 'sit')}
CLOTH = np.array([hx(c) for c in ('#39434E', '#C9CBCB', '#F0EEE8', '#4A5A6E', '#A79A8B', '#6E8A7A', '#B0564C', '#B9C2C9', '#2C3035', '#D9B65C', '#7FA3BF', '#E8D9C4', '#5A7F9C', '#8E6C8A', '#D98F6A', '#F4F3EF')]); TROU = np.array([hx(c) for c in ('#2B3038', '#4A5A74', '#6B7F96', '#8C7F6A', '#1F2328', '#B9AE9C', '#5B5F63')]); SKIN = np.array([hx(c) for c in ('#E3BFA2', '#D8AE8E', '#EBCBB0', '#C79A78')]); HAIR = np.array([hx(c) for c in ('#1E1C1B', '#2B2624', '#4A3B32', '#8A8580', '#1B1A1A')]); ACC = np.array([hx(c) for c in ('#8D3F3A', '#2F4F6B', '#C9A24B', '#4E6E58', '#3A3F45', '#A9B7C1', '#7A5A86', '#D8D3C8')])
def figures(M, P, A, K, zb, rng, scale=None):
    """P positions, A facing angle, K pose names, zb storey height or a function of the positions"""
    P, A, K = np.asarray(P, float).reshape(-1, 2), np.asarray(A, float), np.asarray(K); m = len(P)
    if not m: return
    M.part = 7; pick = lambda T: T[rng.integers(0, len(T), m)]; col = np.stack([pick(TROU), pick(CLOTH), pick(SKIN), pick(HAIR), pick(ACC)], 1); z = zb(P) if callable(zb) else np.full(m, zb); sc = np.clip(rng.normal(.97, .045, m), .86, 1.07) if scale is None else np.full(m, scale); lv = np.where(sc < .915, 0, np.where(sc < 1., 1, 2))
    for k in np.unique(K):
        v, f, t = POSE[k]
        for j, q in enumerate((.90, .97, 1.03)):
            w = (K == k) & (lv == j)
            if w.any(): inst(M, v*(q*1., q*1., q), f, t, P[w], A[w], z[w], col=col[w])
def people(M, G, area, zb, rng, keepout=None, cap=260):
    """figures clear of walls: walkers, pairs in conversation, people with a phone, a rucksack or a suitcase"""
    g = G.buffer(-.55); g = g if keepout is None else g.difference(keepout); n = min(int(g.area/area), cap)
    if n < 1: return
    x0, y0, x1, y1 = g.bounds; P = rng.uniform((x0, y0), (x1, y1), (int(min(n*1.2*(x1-x0)*(y1-y0)/g.area, 2e5))+20, 2)); P = P[shapely.contains_xy(g, P[:, 0], P[:, 1])][:n]; keep, ang, kind = [], [], []; ok = lambda p, d=.62: all((p[0]-q[0])**2+(p[1]-q[1])**2 > d for q in keep)
    for p in P:
        if not ok(p): continue
        a = rng.uniform(0, 2*np.pi); u = rng.random()
        if u < .26:                                                    # a group of two or three facing each other
            c = p+.42*np.array([np.cos(a), np.sin(a)]); m = 2 if u < .19 else 3
            for i in range(m):
                b = a+np.pi+i*2*np.pi/m; q = c+.42*np.array([np.cos(b), np.sin(b)])
                if (i == 0 or ok(q, .2)) and shapely.contains_xy(g, *q): keep.append(q); ang.append(b+np.pi+rng.normal(0, .15)); kind.append(('stand', 'phone', 'skirt', 'pack')[rng.integers(4)])
        else: keep.append(p); ang.append(a); kind.append(rng.choice(['walk', 'walk2', 'stand', 'phone', 'pack', 'case', 'skirt'], p=[.26, .22, .12, .14, .10, .07, .09]))
    figures(M, keep, ang, kind, zb, rng)
def axis_of(l):
    g = max((e['g'] for e in l['edges']), key=lambda g: g.length, default=None)
    if g is not None: c = np.array(g.coords); d = c[-1]-c[0]; return d[:2]/np.linalg.norm(d[:2])
    ps = polys(l['poly'])
    if not ps: return np.array([1., 0])
    r = np.array(max(ps, key=lambda p: p.area).minimum_rotated_rectangle.exterior.coords); a, b = r[1]-r[0], r[2]-r[1]; d = a if np.linalg.norm(a) > np.linalg.norm(b) else b; return d/np.linalg.norm(d)
def grid(poly, d, dx, dy, o=(0., 0.)):
    """grid points inside poly, rows parallel to d"""
    if poly.is_empty: return np.zeros((0, 2)), np.zeros(0, int)
    n = np.array([-d[1], d[0]]); b = np.array(poly.envelope.exterior.coords)-o; a0, a1 = (b@d).min(), (b@d).max(); c0, c1 = (b@n).min(), (b@n).max()
    I, J = np.meshgrid(np.arange(np.floor(a0/dx), np.ceil(a1/dx)+1), np.arange(np.floor(c0/dy), np.ceil(c1/dy)+1)); P = I.ravel()[:, None]*dx*d+J.ravel()[:, None]*dy*n+o; k = shapely.contains_xy(poly, P[:, 0], P[:, 1]); return P[k], J.ravel()[k].astype(int)
COL_T = merge([(ngon(.36, 0, 3.12, 14), 0), (ngon(.40, 0, .22, 14), 1), (ngon(.375, 1.55, 1.95, 14), 2)])
def columns(M, free, d, zb, o, dx=9., dy=7., col=None):
    P, J = grid(free, d, dx, dy, o); M.part = 6; inst(M, COL_T[0], COL_T[1], np.array([hx('#DAD8D3') if col is None else col, hx('#8E9498'), hx('#F1F0EC')])[COL_T[2]], P, np.zeros(len(P)), zb); return P
def fixtures(M, free, d, zb, o, dx, dy, L=4.2, z=2.92, w=.16):
    """linear ceiling luminaires (their light only: the ceiling itself is cut away, so they are not drawn)"""
    P, J = grid(free, d, dx, dy, o); v, f = cube(-L/2, L/2, -w/2, w/2, z, z+.07); M.part = 6; inst(M, v, f, np.tile(hx('#FBFAF5'), (len(f), 1)), P, np.full(len(P), np.arctan2(d[1], d[0])), zb, nt=NT_CEIL, fl=NOCAM|NOLINE); return P
def benches(M, P, d, zb, rng=None):
    if rng is not None and len(P):
        n = np.array([-d[1], d[0]]); X, F = [], []
        for p in P:
            for o in (-.62, .05, .66):
                if rng.random() < .38: s = 1 if rng.random() < .5 else -1; X.append(p+d*o+n*s*.02); F.append(np.arctan2(n[1]*s, n[0]*s))
        figures(M, X, F, ['sit']*len(X), zb, rng, .96)
    v, f, t = merge([(cube(-1.1, 1.1, -.24, .24, .40, .47), 0), (cube(-.95, -.85, -.2, .2, 0, .40), 1), (cube(.85, .95, -.2, .2, 0, .40), 1)]); M.part = 6; inst(M, v, f, np.array([hx('#B9A88F'), DARK])[t], P, np.full(len(P), np.arctan2(d[1], d[0])), zb)
def gates(M, l, zb, keep):
    """fare-gate banks at their published points, turned with the border between paid and unpaid area"""
    M.part = 6; paid = unary_union([u['g'].buffer(.05) for u in l['units'] if u['paid'] and u['k'] in ('walk', 'other', 'open', 'platform')]); un = unary_union([u['g'].buffer(.3) for u in l['units'] if not u['paid'] and u['k'] in ('walk', 'other', 'open')]); done = []
    if paid.is_empty: return
    B = paid.boundary.intersection(un) if not un.is_empty else paid.boundary; B = B if not B.is_empty else paid.boundary
    G = merge([(cube(-.95, .95, -.11, .11, 0, .98), 0), (cube(-.9, .9, -.09, .09, .98, 1.03), 1), (cube(-.04, .04, .11, .42, .25, 1.45), 2), (cube(.55, .85, -.10, .10, 1.03, 1.07), 3)])
    for q in l['gates']:
        p = Point(q['xy'])
        if any(np.linalg.norm(q['xy']-x) < 1.5 for x in done) or not keep(q['xy']): continue
        done.append(q['xy']); near = [x for x in lns(B.intersection(p.buffer(9))) if x.length > .6]
        if not near: continue
        g = min(near, key=lambda x: x.distance(p))
        if g.distance(p) > 5: continue
        c = np.array(g.coords)[:, :2]; k = np.argmax(np.linalg.norm(np.diff(c, axis=0), axis=1)); t = c[k+1]-c[k]; Lg = np.linalg.norm(t); t = t/Lg; n = np.array([-t[1], t[0]]); s = LineString(c[k:k+2]); m = (c[k]+c[k+1])/2 if Lg < 10 else np.array(s.interpolate(s.project(p)).coords[0])
        num = int(np.clip(round(min(Lg, 9.)/.84), 3, 11)); X = m+t*((np.arange(num)-(num-1)/2)*.84)[:, None]; inst(M, G[0], G[1], np.array([hx('#C3C8CB'), DARK, hx('#B5D4DC'), hx('#7FC3A0')])[G[2]], X, np.full(num, np.arctan2(n[1], n[0])), zb, mat=METAL)
def tactile(M, c, zb, floor, top):
    """warning strip in front of stairs, escalators and lifts"""
    a, b = c['p'][0][:2], c['p'][-1][:2]; d = (b-a)/max(np.linalg.norm(b-a), 1e-6); p = b if top else a; e = d if top else -d
    M.part = 0; M.flat(LineString([p+e*.45, p+e*.9]).buffer(c['w']/2, cap_style='flat').intersection(floor), zb, .012, hx('#D9BE62'), mat=MATTE)
def queue(M, e, zb, keep, rng):
    """people waiting at the platform doors, in line on both sides of the opening"""
    P, F = [], []; g = e['g']
    for a, b in e['doors']:
        if abs(b-a) < .4 or rng.random() < .30: continue
        m = (a+b)/2; p = np.array(g.interpolate(m).coords[0][:2]); q = np.array(g.interpolate(min(m+.5, g.length)).coords[0][:2]); d = q-p; L = np.linalg.norm(d)
        if L < .1 or not keep(p): continue
        d /= L; n = np.array([d[1], -d[0]])                            # away from the track
        for s in (-1, 1):
            for i in range(int(rng.integers(0, 4))): P.append(p+d*s*(.95+rng.normal(0, .06))+n*(1.35+i*.62+rng.normal(0, .06))); F.append(np.arctan2(-n[1], -n[0])+rng.normal(0, .2))
    if P: figures(M, P, F, rng.choice(['stand', 'phone', 'pack', 'skirt', 'phone'], len(P)), zb, rng)
def machines(M, l, zb, keep):
    M.part = 6; W = unary_union([u['g'] for u in l['units'] if u['k'] in ('walk', 'other', 'open', 'platform')]); b = W.boundary if not W.is_empty else None
    for a in l.get('amen', []):
        if b is None or b.is_empty or not keep(a['xy']): continue
        q = Point(a['xy']); w = np.array(b.interpolate(b.project(q)).coords[0][:2]); d = a['xy']-w; r = np.linalg.norm(d); d = d/r if r > .05 else np.array([1., 0]); t = np.array([-d[1], d[0]])
        if a['c'] == 'vendingmachine':
            for i in range(3): p = (w+d*.40 if r < 4 else a['xy'])+t*(i-1)*.95; obox(M, p, t, .85, .7, zb, 0, 1.85, hx('#B9BEC2'), mat=METAL); obox(M, p+d*.36, t, .55, .02, zb, 1.05, 1.55, hx('#4F7E96'), nt=NT_SIGN)
        elif a['c'] in ('information', 'reception.desk'):
            p = a['xy']; obox(M, p, t, 2.4, .7, zb, 0, 1.05, hx('#C9CDCF')); obox(M, p, t, 2.5, .8, zb, 1.05, 1.10, PALE); obox(M, p, t, 2.4, .12, zb, 2.25, 2.6, hx('#F2F2EE'), nt=NT_SIGN)
        elif a['c'] == 'defibrillator': obox(M, w+d*.12, t, .4, .2, zb, 1.1, 1.6, hx('#B9C9BE'), fl=NOLINE)
ROOMC = dict(room=('#9EA4A7', '#C9CCCC'), shop=('#D9D3C6', '#E9E6DF'), toilet=('#B4C5C9', '#D5DEDF'))
PLANT = np.array([hx('#8D969B'), hx('#A9AFAF'), hx('#7B878C'), hx('#9AA39B')])
SHELF = merge([(cube(-.7, .7, -.25, .25, 0, .9), 0), (cube(-.66, .66, -.21, .21, .9, 1.02), 1)])
def rooms(M, g, k, zb, vf, doors, rng):
    """open-topped room: floor, cut walls with door openings, contents by kind"""
    f, w = [hx(c) for c in ROOMC[k]]; M.part = 0; M.flat(g, zb, .02, f, mat=TILE if k != 'room' else MATTE); M.part = 1; hw = 1.35 if k != 'shop' else 1.05
    D = [LineString(d) for d in doors]; skip = unary_union([d.buffer(.12) for d in D if g.distance(d) < .4]); o = M.new()
    for p in polys(g):
        M.part = 1
        for r in [p.exterior, *p.interiors]:
            ln = LineString(np.array(r.coords)[:, :2])
            for t in (lns(ln.difference(skip)) if not skip.is_empty else [ln]):
                if t.length > .15: M.beam(np.array(t.simplify(.02).coords)[:, :2], -.06, .06, zb, 0, hw, w, obj=o)
        M.part = 6
        if p.area < 5: continue
        r = np.array(p.minimum_rotated_rectangle.exterior.coords); a, b = r[1]-r[0], r[2]-r[1]; a, b = (a, b) if np.linalg.norm(a) > np.linalg.norm(b) else (b, a); L, W = np.linalg.norm(a), np.linalg.norm(b); d = a/L; n = np.array([-d[1], d[0]]); inn = p.buffer(-.75); ang = np.arctan2(d[1], d[0]); cen = np.array(p.centroid.coords[0])
        if k == 'room':
            P, J = grid(inn, d, 1.35, 2.3, cen); P = P[rng.random(len(P)) < .62]; h = rng.random(len(P)) < .5
            for j, z in ((False, .95), (True, 1.2)): v, f2 = cube(-.6, .6, -.42, .42, 0, z); Q = P[h == j]; inst(M, v, f2, np.zeros(len(f2), int), Q, np.full(len(Q), ang), zb, col=PLANT[rng.integers(0, 4, len(Q))][:, None], mat=METAL)
        elif k == 'shop':
            P, J = grid(inn, d, 1.9, 1.7, cen); inst(M, SHELF[0], SHELF[1], np.array([hx('#F1EFEA'), hx('#A8937B')])[SHELF[2]], P, np.full(len(P), ang), zb)
            P, J = grid(p.buffer(-.9), d, 2.6, 2.6, cen); v, f2 = cube(-.35, .35, -.35, .35, 2.35, 2.40); inst(M, v, f2, np.tile(hx('#FFFDF6'), (len(f2), 1)), P, np.full(len(P), ang), zb, nt=(6., 5.4, 4.4), fl=NOLINE)
        else:
            q = p.buffer(-.1)
            for x in np.arange(-L/2+1.0, L/2-.6, 1.0):
                y = cen+d*x+n*(W/2-.85)
                if q.contains(Point(y)): obox(M, y, n, 1.3, .05, zb, .1, 1.3, hx('#E8ECEC'))
                y = cen+d*x-n*(W/2-.4)
                if q.contains(Point(y)): obox(M, y, d, .5, .45, zb, .6, .85, hx('#F6F7F7'), fl=NOLINE)
def lining(M, c, zb, vf, r=2.95, zc=.75, fade=None):
    """tunnel beyond the station box: rings of lining segments, opened towards the camera and above; fade: distance from the outer end at which the ring starts to dissolve into the rock"""
    M.part = 4; g = LineString(c); n0 = normals(c)[len(c)//2]; s = 1 if n0@vf > 0 else -1; A = np.radians(np.linspace(-65, 118, 13)); cut = hx('#8C8983')   # angle from the horizontal on the far side: floor .. crown
    for i, x in enumerate(np.arange(0, g.length-.2, 1.5)):
        al = 1. if not fade else float(np.clip((g.length-x-.9)/fade, 0, 1))**.9
        if al < .03: break
        q = sub(g, x+.02, min(g.length, x+1.48), 9); n = normals(q)*s; m = len(q); R = lambda rr: [cols(q+n*rr*np.cos(a), zb, zc+rr*np.sin(a)) for a in A]; P, Q = R(r), R(r+.32); k = dict(alpha=al)
        for a in range(0, 12, 3):                                      # staggered segments, bolt pockets
            b0, b1 = max(0, a-(i % 2)), min(12, a+3-(i % 2)) if a < 9 else 12; o = M.new(); t = 1.-.035*((i*7+a*5) % 4); col = tuple(t*v for v in hx('#C6C4BF'))
            for w in range(b0, b1): a0, a1 = P[w], P[w+1]; M.strip(*((a0, a1) if s > 0 else (a1, a0)), col, obj=o, **k)
            if m >= 2 and b1 > b0:
                for f in (.22, .78):
                    w = (b0+.5) if f < .5 else (b1-.5); an = np.interp(w, np.arange(13), A); p = np.array(g.interpolate(min(x+.75, g.length)).coords[0][:2])+n[0]*(r-.015)*np.cos(an); d = (q[-1]-q[0])/max(np.linalg.norm(q[-1]-q[0]), 1e-6); e = np.array([-np.sin(an), np.cos(an)])*.13; M.add([[*(p-d*.14-n[0]*e[0]), zb, zc+(r-.015)*np.sin(an)-e[1]], [*(p+d*.14-n[0]*e[0]), zb, zc+(r-.015)*np.sin(an)-e[1]], [*(p+d*.14+n[0]*e[0]), zb, zc+(r-.015)*np.sin(an)+e[1]], [*(p-d*.14+n[0]*e[0]), zb, zc+(r-.015)*np.sin(an)+e[1]]], [[0, 1, 2], [0, 2, 3]], hx('#8F8D88'), fl=NOLINE|NOSHADOW, **k)
        o = M.new()
        for j in (0, -1): M.strip(np.array([p[j] for p in P]), np.array([p[j] for p in Q]), cut, obj=o, **k)
        M.strip(P[-1], Q[-1], cut, obj=o, **k); M.strip(P[0], Q[0], cut, obj=o, **k)
        if i % 4 == 2: p = P[8]; M.beam(p[:, :2]-n*.14, -.05, .05, zb, float(p[0, 3])-.06, float(p[0, 3])+.02, hx('#FBFAF5'), nt=tuple(al*v for v in (3., 2.8, 2.4)), fl=NOLINE, **k)
        for h, rr in ((.05, .10), (.35, .07)): M.beam(q+n*(r-.12)*.985, -.03, .03, zb, zc+h, zc+h+rr, hx('#4A5258'), fl=NOLINE, caps=False, **k)       # cable run
def kiosk(M, x, d, zg):
    """street exit: glass canopy over the stairs and a sign mast"""
    M.part = 11; n = np.array([-d[1], d[0]]); L, W = 6.4, 3.6
    for s in (-1, 1):
        q = np.array([x-d*L/2+n*s*W/2, x+d*L/2+n*s*W/2]); M.wall(q, zg, .15, 2.6, hx('#CFE3E8'), mat=GLASS, alpha=.35, fl=NOSHADOW); M.beam(q, -.1, .1, zg, 0, .18, hx('#B7B9B8'))
        for i in (-1, 0, 1): obox(M, x+d*i*L*.48+n*s*W/2, d, .12, .12, zg, 0, 2.7, hx('#7E888E'), mat=METAL, fl=NOLINE)
    obox(M, x, d, L+1.0, W+.8, zg, 2.7, 2.86, hx('#E6E8E8')); obox(M, x+d*(L/2+.45), n, W+.4, .10, zg, 2.35, 2.72, hx('#F4F4F1'), nt=NT_SIGN)
    p = x+d*(L/2+1.2)+n*(W/2+.6); obox(M, p, d, .14, .14, zg, 0, 3.4, hx('#7E888E'), mat=METAL); obox(M, p, n, .95, .16, zg, 3.0, 3.95, hx('#F4F4F1'), nt=NT_SIGN)
