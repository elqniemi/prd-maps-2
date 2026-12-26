"""Procedural mesh kit for landmark models. Local metres, x E, y N, z up from ground. CCW-outward triangles, per-face colour + material."""
import sys, json, os, pickle, math
import numpy as np, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box as sbox
from shapely import affinity
sys.path.insert(0, '/home/user/prd-atlas/src')
from common.proj import ll2xy, xy2ll, A
MATTE, GLASS, METAL, LIGHT, WATER, FOLIAGE = 0, 1, 2, 3, 4, 5
D = A+'/data/raw/landmarks_hk/'
def hexc(c):
    if isinstance(c, str): c = c.lstrip('#'); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
    return tuple(c)
def shade(c, k): return tuple(int(max(0, min(255, x*k))) for x in hexc(c))
def mix(a, b, t): a, b = hexc(a), hexc(b); return tuple(int(x+(y-x)*t) for x, y in zip(a, b))
def ccw(r):
    r = np.asarray(r, float)[:, :2]
    if len(r) > 1 and np.allclose(r[0], r[-1]): r = r[:-1]
    x, y = r[:, 0], r[:, 1]
    return r if (x*np.roll(y, -1)-np.roll(x, -1)*y).sum() > 0 else r[::-1]
def ring(p): return ccw(np.array(p.exterior.coords))
def reg(n, r, a0=0., cx=0, cy=0, ry=None):
    a = a0+np.arange(n)*2*np.pi/n; return np.stack([cx+r*np.cos(a), cy+(r if ry is None else ry)*np.sin(a)], 1)
def rect(w, d, cx=0, cy=0): return np.array([[cx-w/2, cy-d/2], [cx+w/2, cy-d/2], [cx+w/2, cy+d/2], [cx-w/2, cy+d/2]], float)
def chamfer(w, d, c, cx=0, cy=0):
    a, b = w/2, d/2; return np.array([[-a+c, -b], [a-c, -b], [a, -b+c], [a, b-c], [a-c, b], [-a+c, b], [-a, b-c], [-a, -b+c]], float)+[cx, cy]
def roundrect(w, d, r, n=5, cx=0, cy=0):
    o = []
    for k, (sx, sy) in enumerate([(1, -1), (1, 1), (-1, 1), (-1, -1)]):
        for a in np.linspace(-90+90*k, 90*k, n+1): o.append([cx+sx*(w/2-r)+r*math.cos(math.radians(a)), cy+sy*(d/2-r)+r*math.sin(math.radians(a))])
    return np.array(o)
def scale(r, k, ky=None, c=None):
    r = np.asarray(r, float); c = r.mean(0) if c is None else np.asarray(c); return c+(r-c)*[k, k if ky is None else ky]
def inset(r, d):                                             # offset polygon inward (d>0), keeps vertex count (mitre)
    r = ccw(r); e = np.roll(r, -1, 0)-r; e /= np.maximum(np.hypot(*e.T), 1e-9)[:, None]; n = np.stack([-e[:, 1], e[:, 0]], 1)
    p = np.roll(n, 1, 0); k = 1+(n*p).sum(1); return r+d*(n+p)/np.maximum(k, .25)[:, None]
def corners(r, at=(2.5, 7)):                                    # extra points near the ends of long edges (corner strips can take their own light)
    r = ccw(r); P = []
    for a, b in zip(r, np.roll(r, -1, 0)):
        L = np.hypot(*(b-a)); P += [a]+([a+(b-a)*t for t in [q/L for q in at]+[1-q/L for q in at[::-1]]] if L > 2.6*at[-1] else [])
    return np.array(P)
def resample(r, step):                                       # split long edges
    r = ccw(r); o = []
    for a, b in zip(r, np.roll(r, -1, 0)):
        n = max(1, int(round(np.hypot(*(b-a))/step))); o += [a+(b-a)*k/n for k in range(n)]
    return np.array(o)

class Mesh:
    def __init__(s): s.V, s.F, s.C, s.T, s.n = [], [], [], [], 0; s.X = [np.eye(4)]
    def push(s, dx=0, dy=0, dz=0, deg=0, m=None):
        if m is None:
            a = math.radians(deg); m = np.array([[math.cos(a), -math.sin(a), 0, dx], [math.sin(a), math.cos(a), 0, dy], [0, 0, 1, dz], [0, 0, 0, 1.]])
        s.X.append(s.X[-1]@m); return s
    def pop(s): s.X.pop()
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def add(s, v, f, c, m=0):
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, np.int64).reshape(-1, 3)
        if not len(f): return
        X = s.X[-1]; v = v@X[:3, :3].T+X[:3, 3]
        if np.linalg.det(X[:3, :3]) < 0: f = f[:, ::-1]
        c = np.asarray(hexc(c) if isinstance(c, (str, tuple)) else c, np.uint8)
        s.V.append(v); s.F.append(f+s.n); s.C.append(np.broadcast_to(c, (len(f), 3)).copy()); s.T.append(np.broadcast_to(np.asarray(m, np.uint8), (len(f),)).copy()); s.n += len(v)
    def quads(s, q, c, m=0):                                 # q [k,4,3] CCW
        q = np.asarray(q, float).reshape(-1, 4, 3); k = len(q); i = np.arange(k)[:, None]*4
        if not isinstance(c, (str, tuple)): c = np.repeat(np.asarray(c), 2, 0)
        s.add(q.reshape(-1, 3), np.stack([i+[0, 1, 2], i+[0, 2, 3]], 1).reshape(-1, 3), c, m)
    def tris(s, t, c, m=0): t = np.asarray(t, float).reshape(-1, 3); s.add(t, np.arange(len(t)).reshape(-1, 3), c, m)
    def mesh(s, o, **k):                                     # instance another Mesh
        s.push(**k); v, f, c, t = o.arrays(); X = s.X[-1]; v = v@X[:3, :3].T+X[:3, 3]
        s.V.append(v); s.F.append((f[:, ::-1] if np.linalg.det(X[:3, :3]) < 0 else f)+s.n); s.C.append(c); s.T.append(t); s.n += len(v); s.pop()
    def cap(s, p, z, c, m=0, down=False):                    # polygon (ring | shapely) at height z (scalar or callable(xy)->z)
        for g in (p.geoms if isinstance(p, MultiPolygon) else [p]):
            if isinstance(g, Polygon):
                if g.is_empty or g.area < 1e-6: continue
                rs = [np.array(q.coords)[:-1, :2] for q in [g.exterior, *g.interiors]]
            else: rs = [np.asarray(g, float)[:, :2]]
            v = np.concatenate(rs); f = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rs]).astype(np.uint32)).reshape(-1, 3).astype(int)
            if not len(f): continue
            a = v[f]; d1, d2 = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; cr = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; f[cr < 0] = f[cr < 0][:, ::-1]
            if down: f = f[:, ::-1]
            zz = z(v) if callable(z) else np.full(len(v), float(z)); s.add(np.c_[v, zz], f, c, m)
    def loft(s, r0, z0, r1, z1, c, m=0, closed=True):
        r0, r1 = np.asarray(r0, float), np.asarray(r1, float); n = len(r0); j = np.roll(np.arange(n), -1); i = np.arange(n)
        if not closed: i, j = i[:-1], j[:-1]
        z0, z1 = np.broadcast_to(z0, n), np.broadcast_to(z1, n); a, b = np.c_[r0, z0], np.c_[r1, z1]
        s.quads(np.stack([a[i], a[j], b[j], b[i]], 1), c, m)
    def prism(s, p, z0, z1, c, m=0, top=None, tm=None, bottom=False):
        for g in (p.geoms if isinstance(p, MultiPolygon) else [p]):
            if isinstance(g, Polygon):
                if g.is_empty: continue
                g = shapely.geometry.polygon.orient(g); rs = [np.array(q.coords)[:-1, :2] for q in [g.exterior, *g.interiors]]
            else: g = ccw(g); rs = [g]
            for r in rs: s.loft(r, z0 if not callable(z0) else z0(r), r, z1 if not callable(z1) else z1(r), c, m)
            s.cap(g, z1, c if top is None else top, (0 if m == 1 else m) if tm is None else tm)
            if bottom: s.cap(g, z0, c, m, down=True)
    def box(s, cx, cy, w, d, z0, z1, c, m=0, deg=0, top=None, bottom=False):
        with s.push(cx, cy, 0, deg): s.prism(rect(w, d), z0, z1, c, m, top, bottom=bottom)
    def cyl(s, cx, cy, r, z0, z1, c, m=0, n=16, r1=None, top=None, a0=0., bottom=False):
        r1 = r if r1 is None else r1; a, b = reg(n, max(r, 1e-3), a0, cx, cy), reg(n, max(r1, 1e-3), a0, cx, cy); s.loft(a, z0, b, z1, c, m)
        if r1 > .01: s.cap(b, z1, top or c, m)
        if bottom: s.cap(a, z0, c, m, down=True)
    def revolve(s, prof, c, m=0, n=24, cx=0, cy=0, a0=0., ky=1.):    # prof [(r,z)...] bottom->top
        for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
            s.loft(reg(n, max(r0, 1e-3), a0, cx, cy, max(r0, 1e-3)*ky), z0, reg(n, max(r1, 1e-3), a0, cx, cy, max(r1, 1e-3)*ky), z1, c, m)
    def dome(s, cx, cy, r, z, h, c, m=0, n=24, k=6, ky=1.):
        s.revolve([(r*math.cos(t), z+h*math.sin(t)) for t in np.linspace(0, math.pi/2, k+1)], c, m, n, cx, cy, ky=ky)
    def sphere(s, cx, cy, cz, r, c, m=0, n=16, k=8, rz=None):
        rz = rz or r; s.revolve([(r*math.cos(t), cz+rz*math.sin(t)) for t in np.linspace(-math.pi/2, math.pi/2, k+1)], c, m, n, cx, cy)
    def tube(s, pts, r, c, m=2, n=5, closed=False, r1=None):
        p = np.asarray(pts, float); k = len(p); t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0)-np.roll(p, 1, 0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
        up = np.tile([[0, 0, 1.]], (k, 1))
        if np.abs(t[:, 2]).max() > .95:                      # near-vertical somewhere: fixed horizontal reference normal to the mean plane
            w = np.cross(t[0], t[k//2]); up = np.tile(w/np.linalg.norm(w) if np.linalg.norm(w) > .1 else [0.94, 0.34, 0.], (k, 1))
        x = np.cross(up, t); x /= np.maximum(np.linalg.norm(x, axis=1), 1e-9)[:, None]; y = np.cross(t, x); a = np.arange(n)*2*np.pi/n+np.pi/n
        rr = np.linspace(r, r if r1 is None else r1, k)[:, None, None]
        R = p[:, None]+rr*(x[:, None]*np.cos(a)[None, :, None]+y[:, None]*np.sin(a)[None, :, None]); i = np.arange(k if closed else k-1); j = (i+1) % k; b = (np.arange(n)+1) % n
        s.quads(np.stack([R[i], R[i][:, b], R[j][:, b], R[j]], 2).reshape(-1, 4, 3), c, m)
        if not closed and r > .4:
            for e, o in ((0, -1), (-1, 1)): s.add(R[e][::o], [[0, q, q+1] for q in range(1, n-1)], c, m)
    def beam(s, a, b, w, c, m=2, h=None):                    # square bar a->b
        a, b = np.asarray(a, float), np.asarray(b, float); t = (b-a)/np.linalg.norm(b-a); u = np.array([0, 0, 1.]) if abs(t[2]) < .95 else np.array([1., 0, 0]); x = np.cross(u, t); x /= np.linalg.norm(x); y = np.cross(t, x); h = h or w
        k = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; A0 = [a+x*w/2*i+y*h/2*j for i, j in k]; B0 = [b+x*w/2*i+y*h/2*j for i, j in k]
        s.quads([[A0[i], A0[(i+1) % 4], B0[(i+1) % 4], B0[i]] for i in range(4)]+[A0[::-1], B0], c, m)
    def sheet(s, P, c, m=0, th=0., under=None):              # P [nu,nv,3] height-field like surface; double sided
        P = np.asarray(P, float); q = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], 2).reshape(-1, 4, 3)
        if np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]).sum(0)[2] < 0:
            if not isinstance(c, (str, tuple)): c = np.asarray(c).reshape(P.shape[0]-1, P.shape[1]-1, 3)[:, ::-1].reshape(-1, 3)
            P = P[:, ::-1]; q = np.stack([P[:-1, :-1], P[1:, :-1], P[1:, 1:], P[:-1, 1:]], 2).reshape(-1, 4, 3)
        s.quads(q, c, m); d = np.array([0, 0, th]); s.quads(q[:, ::-1]-d, under or c, m)
        if th:
            e = np.concatenate([P[:, 0], P[-1, 1:], P[::-1, -1][1:], P[0, ::-1][1:]]); s.quads(np.stack([e[:-1]-d, e[1:]-d, e[1:], e[:-1]], 1), under or (c if isinstance(c, (str, tuple)) else tuple(int(x) for x in c[0])), m)
    def facade(s, sec, z0, z1, fl=4., glass='#5f7f93', span=None, sf=.3, mull=0, mc=None, mw=.35, md=.35, mat=1, smat=None, top=None, topmat=0, corner=False, edges=None, vary=0., seed=1, K=None):
        """curtain wall: every storey = glass strip + spandrel strip; optional projecting mullion fins (spacing mull). sec: ring or callable z->ring"""
        f = sec if callable(sec) else (lambda z, r=ccw(sec): r)
        n = max(1, int(round((z1-z0)/fl))); zs = np.linspace(z0, z1, n+1); rng = np.random.default_rng(seed); smat = mat if smat is None else smat
        for a, b in zip(zs[:-1], zs[1:]):
            ra, rb = f(a), f(b); t = 1-sf if span else 1.; rm = ra+(rb-ra)*t; g = glass
            if vary: g = np.clip(np.array(hexc(glass))[None]*rng.uniform(1-vary, 1+vary, (len(ra), 1)), 0, 255)
            s.loft(ra, a, rm, a+(b-a)*t, g, mat)
            if span: s.loft(rm, a+(b-a)*t, rb, b, span, smat)
        if mull:
            r0 = f(z0); K = K or (1 if not callable(sec) else max(1, n//4)); Z = np.linspace(z0, z1, K+1); L = np.hypot(*(np.roll(r0, -1, 0)-r0).T); Q = []
            for ka, kb in zip(Z[:-1], Z[1:]):
                A_, B_ = f(ka), f(kb)
                for i in range(len(r0)):
                    if L[i] < mull*.7 or (edges is not None and i not in edges): continue
                    k = int(round(L[i]/mull)); us = np.arange(0 if corner else 1, k+(1 if corner else 0))/k
                    if not len(us): continue
                    a0, a1, b0, b1 = A_[i], A_[(i+1) % len(r0)], B_[i], B_[(i+1) % len(r0)]; e = (a1-a0)/max(np.hypot(*(a1-a0)), 1e-6); nn = np.array([e[1], -e[0]])
                    p, q = a0+(a1-a0)*us[:, None], b0+(b1-b0)*us[:, None]
                    P = lambda c_, z, si, o: np.c_[c_+e*si*mw/2+nn*o, np.full(len(c_), z)]
                    l0, l1, r_0, r_1 = P(p, ka, -1, md), P(q, kb, -1, md), P(p, ka, 1, md), P(q, kb, 1, md); L0, L1, R0, R1 = P(p, ka, -1, 0), P(q, kb, -1, 0), P(p, ka, 1, 0), P(q, kb, 1, 0)
                    Q += [np.stack([l0, r_0, r_1, l1], 1), np.stack([L0, l0, l1, L1], 1), np.stack([r_0, R0, R1, r_1], 1)]
            if Q: s.quads(np.concatenate(Q), mc or span or glass, 2 if mat == 1 else mat)
        if top: s.cap(f(z1), z1, top, topmat)
    def windows(s, r, z0, z1, fl, bay, wall, win, ww=.6, wh=.6, sill=.25, edges=None, d=.06, mat=0, wmat=1, top=None, walls=True, split=False):
        """punched windows: wall + window quads slightly proud"""
        r = ccw(r)
        if walls: q = corners(r) if split else r; s.loft(q, z0, q, z1, wall, mat)
        nf = max(1, int(round((z1-z0)/fl))); h = (z1-z0)/nf; Q = []
        for i in range(len(r)):
            if edges is not None and i not in edges: continue
            a, b = r[i], r[(i+1) % len(r)]; L = np.hypot(*(b-a))
            if L < bay*.6: continue
            k = max(1, int(round(L/bay))); w = L/k; e = (b-a)/L; nn = np.array([e[1], -e[0]])*d; u = (np.arange(k)+.5)*w; z = z0+h*np.arange(nf)
            U, Z = [x.ravel() for x in np.meshgrid(u, z)]; p = a+e*(U-w*ww/2)[:, None]+nn; q = a+e*(U+w*ww/2)[:, None]+nn; lo, hi = Z+h*sill, Z+h*(sill+wh)
            Q.append(np.stack([np.c_[p, lo], np.c_[q, lo], np.c_[q, hi], np.c_[p, hi]], 1))
        if Q: s.quads(np.concatenate(Q), win, wmat)
        if top: s.cap(r, z1, top, 0)
    def bands(s, r, z0, z1, fl, th, out, c, m=0, lo=0.):       # projecting horizontal slabs per floor
        r = ccw(r); o = inset(r, -out); n = max(1, int(round((z1-z0)/fl))); h = (z1-z0)/n
        for k in range(n):
            z = z0+h*k+lo; s.loft(o, z, o, z+th, c, m); s.capring(o, r, z+th, c, m); s.capring(o, r, z, c, m, True)
    def capring(s, o, i, z, c, m=0, down=False):              # annulus between equal-count rings
        n = len(o); j = np.roll(np.arange(n), -1); a, b = np.c_[o, np.full(n, z)], np.c_[i, np.full(n, z)]; q = np.stack([a, a[j], b[j], b], 1)
        s.quads(q[:, ::-1] if down else q, c, m)
    def parapet(s, r, z, h, w, c, m=0): r = ccw(r); i = inset(r, w); s.loft(r, z, r, z+h, c, m); s.capring(r, i, z+h, c, m); s.loft(i[::-1], z, i[::-1], z+h, c, m)
    def plant(s, r, z, h, c='#8d9296', seed=0, n=5):          # roof plant boxes inside ring
        rng = np.random.default_rng(seed); p = Polygon(r).buffer(-2)
        if p.is_empty: return
        a, b, c1, d = p.bounds
        for _ in range(n*8):
            if n <= 0: break
            x, y, w, q = rng.uniform(a, c1), rng.uniform(b, d), rng.uniform(3, 8), rng.uniform(3, 8)
            if p.contains(sbox(x-w/2, y-q/2, x+w/2, y+q/2)): s.box(x, y, w, q, z, z+h*rng.uniform(.4, 1), shade(c, rng.uniform(.85, 1.1))); n -= 1
    def tree(s, x, y, z, h, seed=0):
        g = shade('#5d7f45', .85+.3*((seed*37) % 10)/10); s.cyl(x, y, h*.04, z, z+h*.4, '#6b5a45', n=4); s.revolve([(h*.1, z+h*.3), (h*.32, z+h*.5), (h*.3, z+h*.75), (h*.12, z+h*.97), (0, z+h)], g, 5, 7, x, y)
    def arrays(s): return np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.C), np.concatenate(s.T)
    def clean(s): return weld(*s.arrays())
def weld(v, f, c, t, tol=3):
    p = v[f]; a = np.linalg.norm(np.cross(p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]), axis=1); k = a > 1e-5; f, c, t = f[k], c[k], t[k]
    q, inv = np.unique(np.round(v, tol), axis=0, return_inverse=True); f = inv.ravel()[f]; k = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); f, c, t = f[k], c[k], t[k]
    used = np.unique(f); mp = np.zeros(len(q), int); mp[used] = np.arange(len(used)); return q[used].astype('f4'), mp[f].astype('u4'), c.astype('u1'), t.astype('u1')

# ---- footprints ------------------------------------------------------------------------------------------------------------
_db = None
def db():
    global _db
    if _db is None: _db = {(o[0], o[1]): o for o in pickle.load(open(D+'osm.pkl', 'rb'))}
    return _db
def geom(k): return db()[(k[0], int(k[1:]))][3]              # 'w123' -> shapely in PRDTM
def big(g): return max(g.geoms, key=lambda q: q.area) if isinstance(g, MultiPolygon) else g
def savez(p, **d):                                            # atomic
    t = p[:-4]+f'.{os.getpid()}.tmp.npz'; np.savez_compressed(t, **d); os.replace(t, p)
def polys(g): return [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"]
class Site:
    """origin at centroid of main footprint (or lon/lat); g(key) footprint, r(key) its ring, in local metres (axes E/N)"""
    def __init__(s, k=None, lon=None, lat=None): s.k, s.l = k, (lon, lat); s._o = None
    @property
    def o(s):
        if s._o is None:
            if s.k: c = geom(s.k).centroid; s._o = np.array([c.x, c.y])
            else: s._o = np.array(ll2xy(*s.l), float)
        return s._o
    def g(s, k): return affinity.translate(geom(k) if isinstance(k, str) else k, -s.o[0], -s.o[1])
    def r(s, k, simp=.3): return ring(big(s.g(k)).simplify(simp))
    def ll(s, lon, lat): return np.array(ll2xy(lon, lat), float)-s.o
def obb(p, near=0.):
    """(cx,cy,deg,w,d): deg = direction of the box axis closest to `near` degrees (math angle), w along it"""
    q = np.array((p if not isinstance(p, np.ndarray) else Polygon(p)).minimum_rotated_rectangle.exterior.coords)[:4]; e = q[1]-q[0]; g = q[2]-q[1]; a = math.degrees(math.atan2(e[1], e[0])); w, d = np.hypot(*e), np.hypot(*g)
    best = min(((abs((a+90*k-near+180) % 360-180), a+90*k, (w, d) if k % 2 == 0 else (d, w)) for k in range(4)), key=lambda t: t[0]); c = q.mean(0)
    return c[0], c[1], (best[1]+180) % 360-180, *best[2]
def loc(p, cx, cy, deg):                                     # site coordinates -> frame coordinates (inverse of push)
    a = math.radians(-deg); q = np.asarray(p, float)-[cx, cy]; return np.stack([q[..., 0]*math.cos(a)-q[..., 1]*math.sin(a), q[..., 0]*math.sin(a)+q[..., 1]*math.cos(a)], -1)

# ---- registry ---------------------------------------------------------------------------------------------------------------
REG = {}
def model(slug, zh, en, site, h, repl=(), q=1, src='', absz=False):
    """repl: OSM keys whose Overture twins (and anything lying inside them) are replaced"""
    def d(fn): REG[slug] = dict(fn=fn, slug=slug, zh=zh, en=en, site=Site(site) if isinstance(site, str) else Site(None, *site), h=h, repl=repl, q=q, src=src, absz=absz); return fn
    return d
