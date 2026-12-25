"""Small procedural modelling kit: coloured triangle meshes in local metres (x E, y N, z up), CCW outward."""
import numpy as np, shapely, shapely.affinity as aff, mapbox_earcut as ec
from shapely.geometry import Polygon, MultiPolygon, box as sbox, LineString, Point
from shapely.geometry.polygon import orient
MATTE, GLASS, METAL, LIGHT, WATER, FOLIAGE = 0, 1, 2, 3, 4, 5
def rgb(c):
    if isinstance(c, str): c = c.lstrip('#'); c = c if len(c) == 6 else ''.join(x*2 for x in c); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
    return tuple(int(max(0, min(255, round(x)))) for x in c)
def mix(a, b, t): a, b = np.array(rgb(a), float), np.array(rgb(b), float); return rgb(a*(1-t)+b*t)
def shade(c, k): return rgb(np.array(rgb(c), float)*k)
# ---------- rings -------------------------------------------------------------------------------------------------
def ring_of(g):
    if isinstance(g, np.ndarray): return ccw(g)
    return np.array(orient(g, 1).exterior.coords)[:-1]
def ccw(r):
    r = np.asarray(r, float)
    if len(r) > 1 and np.allclose(r[0], r[-1]): r = r[:-1]
    a = np.sum(r[:, 0]*np.roll(r[:, 1], -1)-np.roll(r[:, 0], -1)*r[:, 1]); return r if a > 0 else r[::-1]
def rot(p, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); p = np.asarray(p, float); q = p.copy(); q[..., 0] = p[..., 0]*c-p[..., 1]*s; q[..., 1] = p[..., 0]*s+p[..., 1]*c; return q
def rect(lx, ly, cx=0, cy=0, ang=0): return rot(np.array([[-lx, -ly], [lx, -ly], [lx, ly], [-lx, ly]])/2, ang)+[cx, cy]
def rrect(lx, ly, r, n=5, cx=0, cy=0, ang=0):
    """rounded rectangle; r radius; n segments per corner"""
    r = min(r, lx/2-1e-3, ly/2-1e-3); o = []
    for k, (sx, sy) in enumerate([(1, -1), (1, 1), (-1, 1), (-1, -1)]):
        t = np.radians(-90+90*k+np.linspace(0, 90, n+1)); o.append(np.column_stack([sx*(lx/2-r)+r*np.cos(t), sy*(ly/2-r)+r*np.sin(t)]))
    return rot(np.vstack(o), ang)+[cx, cy]
def chamf(lx, ly, c, cx=0, cy=0, ang=0): return rrect(lx, ly, c, 1, cx, cy, ang)
def ellipse(a, b, n=48, cx=0, cy=0, ang=0, p=2.):
    t = np.linspace(0, 2*np.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t)
    return rot(np.column_stack([a*np.sign(c)*abs(c)**(2/p), b*np.sign(s)*abs(s)**(2/p)]), ang)+[cx, cy]
def scale(r, k, ky=None, o=(0, 0)): return (np.asarray(r)-o)*[k, k if ky is None else ky]+o
def resample(ring, n):
    r = np.vstack([ring, ring[:1]]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]; t = np.linspace(0, s[-1], n, endpoint=False)
    return np.column_stack([np.interp(t, s, r[:, k]) for k in (0, 1)])
def smooth(ring, k=2):
    for _ in range(k): q = np.roll(ring, -1, 0); ring = np.stack([.75*ring+.25*q, .25*ring+.75*q], 1).reshape(-1, 2)
    return ring
def obb(g):
    """(cx,cy,long,short,angle deg of long axis) of the minimum rotated rectangle"""
    m = shapely.minimum_rotated_rectangle(g); k = np.array(m.exterior.coords); e = k[1:3]-k[:2]; l = np.hypot(*e.T); i = int(np.argmax(l))
    return m.centroid.x, m.centroid.y, l[i], l[1-i], float(np.degrees(np.arctan2(e[i][1], e[i][0])))
def inset(g, d):
    q = (Polygon(g) if isinstance(g, np.ndarray) else g).buffer(-d, join_style=2)
    if q.geom_type == 'MultiPolygon': q = max(q.geoms, key=lambda a: a.area)
    return q
# ---------- façade description --------------------------------------------------------------------------------------
class F:
    """fh floor band height · sp spandrel share · g glass colour · s spandrel colour · jit glass tint jitter · cell split of long edges for
    glass tint variation (0 = none) · fin spacing/width/depth/colour of vertical piers · mech list of (z0,z1) dark bands · ledge horizontal lips"""
    def __init__(s, g='#6f8ea3', s_='#c4ccd0', fh=8., sp=.28, jit=.07, cell=0, fin=0, fw=.6, fd=.5, fc=None, mech=(), mc='#707b80', gm=GLASS, sm=METAL, fm=METAL, ledge=0, lc=None, mul=1.4):
        s.g, s.s, s.fh, s.sp, s.jit, s.cell, s.fin, s.fw, s.fd, s.fc, s.mech, s.mc, s.gm, s.sm, s.fm, s.ledge, s.lc, s.mul = rgb(g), rgb(s_), fh, sp, jit, cell, fin, fw, fd, rgb(fc or s_), list(mech), rgb(mc), gm, sm, fm, ledge, rgb(lc or s_), mul
    def but(s, **k):
        o = F.__new__(F); o.__dict__.update(s.__dict__)
        for a, b in k.items(): setattr(o, 's' if a == 's_' else a, rgb(b) if a in ('g', 's_', 'fc', 'mc', 'lc') else b)
        return o
    def bands(s, z0, z1):
        """list of (za,zb,colour,mat)"""
        o = []; cuts = sorted([(max(a, z0), min(b, z1)) for a, b in s.mech if b > z0 and a < z1]); z = z0; seg = []
        for a, b in cuts: seg += [(z, a, 0)] if a > z+.01 else []; seg.append((a, b, 1)); z = b
        if z < z1-.01: seg.append((z, z1, 0))
        for a, b, m in seg:
            if m: o.append((a, b, s.mc, MATTE)); continue
            fh = s.fh/2 if s.fh > 6.4 and s.gm == GLASS else s.fh
            if 3.85 < fh < 4.65 and s.gm == GLASS: lv = [a]+[q for q in np.arange(np.ceil((a+1)/4.2), np.floor((b-1.5)/4.2)+1)*4.2]+[b]
            else: n = max(1, round((b-a)/fh)); lv = [a+i*(b-a)/n for i in range(n+1)]
            for k, k1 in zip(lv[:-1], lv[1:]):
                h = k1-k
                if s.sp > 0: o.append((k, k+h*s.sp, s.s, s.sm))
                o.append((k+h*s.sp, k+h, s.g, s.gm))
        return o
# ---------- mesh ----------------------------------------------------------------------------------------------------
class M:
    mul_on = True
    def __init__(s, seed=1): s.V, s.T, s.C, s.K, s.n, s.rng = [], [], [], [], 0, np.random.default_rng(seed); s.E, s.em, s.tw, s.roofs, s.eq = [], None, [], [], []; s.flats = []
    def add(s, v, f, c, m=MATTE):
        v, f = np.asarray(v, float).reshape(-1, 3), np.asarray(f, int).reshape(-1, 3)
        if not len(f): return s
        c = np.broadcast_to(np.asarray(rgb(c) if isinstance(c, (str, tuple)) else c, float), (len(f), 3)); m = np.broadcast_to(np.asarray(m), (len(f),))
        s.V.append(v); s.T.append(f+s.n); s.C.append(np.clip(c, 0, 255)); s.K.append(m); s.n += len(v); s.E.append(np.tile(np.array(s.em or (0, 0, 0), 'f4'), (len(f), 1))); return s
    def facets(s, v, f, c, m=MATTE):
        """like add, but every triangle keeps its own hard edges in the renderer (vertices pulled 12 mm apart, so they are not welded)"""
        t = np.asarray(v, float)[np.asarray(f, int)]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-9); k = (np.arange(len(t)) % 7-3)[:, None]*.012
        d = t.mean(1)[:, None]-t; d /= np.maximum(np.linalg.norm(d, axis=2)[..., None], 1e-9); return s.add((t+d*.014+(n*k)[:, None]).reshape(-1, 3), np.arange(len(t)*3).reshape(-1, 3), c, m)
    def arrays(s):
        v, f, c, k = np.vstack(s.V), np.vstack(s.T), np.vstack(s.C), np.concatenate(s.K)
        a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ok = np.linalg.norm(np.cross(b-a, d-a), axis=1) > 1e-5; s.earr = np.vstack(s.E)[ok]
        return v, f[ok], np.round(c[ok]).astype(np.uint8), k[ok].astype(np.uint8)
    @property
    def ntri(s): return sum(map(len, s.T))
    def equip(s, seed=5, cap=None):
        """plant on every parapet roof that has none yet, keeping clear of whatever stands on it"""
        top = max(float(v[:, 2].max()) for v in s.V); F_ = [(g, z, MATTE) for g, z in s.flats if top-z > 2.2 and not any(abs(z-b) < .3 for _, b, _ in s.roofs)]
        for g, z, rm in list(s.roofs)+F_:
            if g.is_empty or g.area < 180 or rm != MATTE or any(abs(z-b) < .3 and a.intersection(g).area > .2*g.area for a, b in s.eq if not a.is_empty): continue
            for o in s.slice(z+2.2, 15): g = g.difference(o.buffer(1.5))
            for q in getattr(g, 'geoms', [g]):
                if q.geom_type == 'Polygon' and q.area > 120: s.plant(q, z, 1 if q.area > 700 else 0, float(np.clip(((cap or top)-z)*.8-.5, 1.5, 3.6)), seed=seed+int(q.area) % 97)
    def slice(s, z=5., amin=260):
        """outline of the model at height z without fins and small parts"""
        v, f = np.vstack(s.V), np.vstack(s.T); t = v[f]; d = t[..., 2]-z; k = (d.min(1) < 0) & (d.max(1) > 0); t, d = t[k], d[k]
        if not len(t): return []
        S = []
        for q, e in zip(t, d):
            p = [q[i, :2]+(q[(i+1) % 3, :2]-q[i, :2])*e[i]/(e[i]-e[(i+1) % 3]) for i in range(3) if (e[i] < 0) != (e[(i+1) % 3] < 0)]
            if len(p) == 2 and np.hypot(*(p[0]-p[1])) > 1e-3: S.append(np.round(p, 2))
        P = list(shapely.polygonize([shapely.unary_union(shapely.multilinestrings(S))]).geoms); g = shapely.unary_union([Polygon(p.exterior) for p in P if p.area > 1]).buffer(-1.3, join_style=2).buffer(1.3, join_style=2, mitre_limit=2.5)
        return [p.simplify(.12) for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > amin]
    def join(s, o, dx=0, dy=0, dz=0, ang=0, k=1., mirror=False):
        v, f, c, m = np.vstack(o.V)*k, np.vstack(o.T), np.vstack(o.C), np.concatenate(o.K)
        if mirror: v = v*[-1, 1, 1]; f = f[:, ::-1]
        s.add(np.column_stack([rot(v[:, :2], ang), v[:, 2]])+[dx, dy, dz], f, c, m); s.E[-1] = np.vstack(o.E); return s
    # -- caps / plates
    def poly(s, g, z, c, m=MATTE, up=True):
        if isinstance(g, np.ndarray): g = Polygon(g)
        if g.is_empty: return s
        if up and not callable(z) and z > 60 and g.area > 200 and np.ndim(m) == 0 and m in (MATTE, METAL): s.flats.append((g, float(z)))
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type != 'Polygon' or p.area < .05: continue
            p = orient(p, 1); R = [np.array(p.exterior.coords)[:-1]]+[np.array(i.coords)[:-1] for i in p.interiors]; v = np.vstack(R)
            f = ec.triangulate_float64(v, np.cumsum([len(r) for r in R]).astype(np.uint32)).reshape(-1, 3).astype(int)
            a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; cr = (b[:, 0]-a[:, 0])*(d[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(d[:, 0]-a[:, 0]); f[cr < 0] = f[cr < 0][:, ::-1]
            zz = z(v[:, 0], v[:, 1]) if callable(z) else np.full(len(v), float(z)); s.add(np.column_stack([v, zz]), f if up else f[:, ::-1], c, m)
        return s
    # -- walls
    def loft(s, rings, zs, c, m=MATTE, closed=True, flip=False):
        """rings [k][n,2] with zs[k] scalar or [n]; c,m: per band [k-1], or scalar"""
        n = len(rings[0]); K = len(rings); P = np.empty((K, n, 3))
        for i in range(K): P[i, :, :2] = rings[i]; P[i, :, 2] = zs[i]
        return s.grid(P, c, m, closed, flip)
    def grid(s, P, c, m=MATTE, closed=False, flip=False, double=False):
        """P [K,n,3]; rows go up, columns CCW → outward. c: colour | [K-1,3] | [K-1,n',3]"""
        K, n, _ = P.shape; nn = n if closed else n-1; i, j = np.meshgrid(np.arange(K-1), np.arange(nn), indexing='ij'); jn = (j+1) % n
        a, b, d, e = (i*n+j).ravel(), (i*n+jn).ravel(), ((i+1)*n+jn).ravel(), ((i+1)*n+j).ravel(); f = np.stack([np.stack([a, b, d], 1), np.stack([a, d, e], 1)], 1).reshape(-1, 3)
        if flip: f = f[:, ::-1]
        cc = np.asarray(rgb(c) if isinstance(c, (str, tuple)) else c, float)
        if cc.ndim == 1: cc = np.broadcast_to(cc, (K-1, nn, 3))
        elif cc.ndim == 2: cc = np.broadcast_to(cc[:, None], (K-1, nn, 3))
        else: cc = np.broadcast_to(cc, (K-1, nn, 3))
        mm = np.asarray(m); mm = np.broadcast_to(mm if mm.ndim != 1 else mm[:, None], (K-1, nn)).copy(); cc = np.repeat(cc.reshape(-1, 3), 2, 0); mm = np.repeat(mm.reshape(-1), 2)
        s.add(P.reshape(-1, 3), f, cc, mm)
        if double: s.add(P.reshape(-1, 3), f[:, ::-1], cc, mm)
        return s
    def wall(s, ringf, z0, z1, fs, zex=(), over=None):
        """façade on a closed CCW ring: ringf ndarray or callable z->ring (constant vertex count). fs façade F or (colour,mat)."""
        rf = ringf if callable(ringf) else (lambda z, r=np.asarray(ringf, float): r)
        if not isinstance(fs, F):
            zs = sorted({z0, z1, *[z for z in zex if z0 < z < z1]}); return s.loft([rf(z) for z in zs], zs, rgb(fs[0]), fs[1])
        if fs.cell:
            r0 = rf(z0); r1 = np.roll(r0, -1, 0); L = np.hypot(*(r1-r0).T); k = np.maximum(1, np.round(L/fs.cell).astype(int))
            def cut(r): q = np.roll(r, -1, 0); return np.vstack([a+(b-a)*np.arange(n)[:, None]/n for a, b, n in zip(r, q, k)])
        else: cut = lambda r: r
        B = fs.bands(z0, z1); zs = [B[0][0]]+[b[1] for b in B]; R = [cut(rf(z)) for z in zs]; n = len(R[0])
        cc = np.repeat(np.array([b[2] for b in B], float)[:, None], n, 1); mm = np.array([b[3] for b in B]); gl = mm == fs.gm
        cc[gl] *= 1+s.rng.uniform(-fs.jit, fs.jit, (gl.sum(), n if fs.cell else 1, 1))
        if over:                                             # {edge: (colour,mat)} solid edges (piers)
            own = np.repeat(np.arange(len(k)), k) if fs.cell else np.arange(n); mm = np.repeat(mm[:, None], n, 1)
            for e, (c, q) in over.items(): cc[:, own == e % (own.max()+1)] = rgb(c); mm[:, own == e % (own.max()+1)] = q
        s.loft(R, zs, cc, mm)
        if fs.fin: s.fins(rf, z0, z1, fs.fin, fs.fw, fs.fd, fs.fc, fs.fm, zex)
        if fs.mul and fs.gm == GLASS and z1-z0 > 9 and s.mul_on: s.fins(rf, z0, z1, fs.mul, .11, .07, mix(fs.g, fs.s, .7), METAL, zex, minedge=fs.mul*.95, cap=False)
        if fs.ledge:
            for a, b, c, m in B:
                if m == fs.sm and c == fs.s: s.ledge(rf((a+b)/2), a, b, fs.ledge, fs.lc, fs.sm)
        return s
    def ledge(s, ring, z0, z1, d, c, m=METAL, inner=0):
        """protruding horizontal lip around ring"""
        g = Polygon(ring); o = g.buffer(d, join_style=2, mitre_limit=2.5); r = ring_of(o); s.loft([r, r], [z0, z1], c, m)
        i = g.buffer(-.05-inner, join_style=2); t = o.difference(i); s.poly(t, z1, c, m); s.poly(t, z0, shade(c, .8), m, up=False); return s
    def fins(s, rf, z0, z1, sp, w, d, c, m=METAL, zex=(), edges=None, minedge=None, ends=True, dtop=None, cap=True):
        rf = rf if callable(rf) else (lambda z, r=np.asarray(rf, float): r)
        zs = sorted({z0, z1, *[z for z in zex if z0 < z < z1]}); R = np.array([rf(z) for z in zs]); n = R.shape[1]; P0 = R[0]; E = np.roll(P0, -1, 0)-P0; L = np.hypot(*E.T)
        if minedge is None: minedge = sp*.8
        # arc-length positions over runs of short edges are treated as one polyline; long edges are split evenly
        pos = []
        long = L >= minedge
        for i in range(n):
            if edges is not None and i not in edges: continue
            if long[i]: k = max(1, round(L[i]/sp)); pos += [(i, t) for t in (np.arange(0 if ends else 1, k)/k if long[i-1] and ends else np.arange(1, k)/k if not ends else np.arange(0, k+1)/k)]
        acc = 0.
        for i in range(n):
            if edges is not None and i not in edges: continue
            if long[i]: acc = sp*.5; continue
            while acc < L[i]: pos.append((i, acc/L[i])); acc += sp
            acc -= L[i]
        for i, t in pos:
            a, b = R[:, i], R[:, (i+1) % n]; p = a+(b-a)*t; e = b-a; e = e/np.maximum(np.hypot(*e.T)[:, None], 1e-9); nr = np.column_stack([e[:, 1], -e[:, 0]])
            dd = np.full(len(zs), d) if dtop is None else np.linspace(d, dtop, len(zs)); dd = dd[:, None]
            q = np.stack([p-e*w/2-nr*.1, p-e*w/2+nr*dd, p+e*w/2+nr*dd, p+e*w/2-nr*.1], 1); s.grid(np.dstack([q, np.repeat(np.array(zs)[:, None], 4, 1)]), c, m)
            if cap: s.add(np.column_stack([q[-1], np.full(4, zs[-1])]), [[0, 1, 2], [0, 2, 3]], c, m)
        return s
    def prism(s, g, z0, z1, wall=('#cfcfcb', MATTE), roof='#b9bcbb', parapet=0, bottom=False, rm=MATTE):
        if isinstance(g, np.ndarray): g = Polygon(g)
        if g.is_empty: return s
        for p in getattr(g, 'geoms', [g]):
            if p.geom_type != 'Polygon': continue
            p = orient(p, 1); zt = z1+parapet
            s.wall(np.array(p.exterior.coords)[:-1], z0, zt, wall) if parapet == 0 or not isinstance(wall, F) else (s.wall(np.array(p.exterior.coords)[:-1], z0, z1, wall), s.wall(np.array(p.exterior.coords)[:-1], z1, zt, (wall.s, wall.sm)))
            for i in p.interiors: r = np.array(i.coords)[:-1]; r = ccw(r)[::-1]; s.wall(r, z0, zt, wall)
            if parapet:
                q = p.buffer(-.7, join_style=2); s.roofs.append((q, z1, rm)); s.poly(q, z1, roof, rm); s.poly(p.difference(q), zt, wall.s if isinstance(wall, F) else wall[0], MATTE)
                for u in getattr(q, 'geoms', [q]):
                    if u.is_empty: continue
                    s.loft([np.array(orient(u, 1).exterior.coords)[:-1]]*2, [z1, zt], shade(roof, .9), MATTE, flip=True)
            else: s.poly(p, z1, roof, rm)
            if bottom: s.poly(p, z0, shade(roof, .6), MATTE, up=False)
        return s
    def box(s, cx, cy, z0, z1, lx, ly, ang=0, wall=('#cfcfcb', MATTE), roof='#b9bcbb', parapet=0, bottom=False): return s.prism(rect(lx, ly, cx, cy, ang), z0, z1, wall, roof, parapet, bottom)
    # -- bars, tubes, revolve
    def tube(s, P, r, c, m=METAL, n=6, cap=True, up=None):
        P = np.asarray(P, float); K = len(P); r = np.broadcast_to(np.asarray(r, float), (K,)); T = np.gradient(P, axis=0) if K > 2 else np.repeat((P[1]-P[0])[None], 2, 0); T /= np.maximum(np.linalg.norm(T, axis=1)[:, None], 1e-9)
        u = np.array(up if up is not None else ([0, 0, 1] if abs(T[0][2]) < .9 else [1, 0, 0]), float); X = np.cross(T, u); X /= np.maximum(np.linalg.norm(X, axis=1)[:, None], 1e-9); Y = np.cross(T, X)
        t = np.linspace(0, 2*np.pi, n, endpoint=False)+(np.pi/n); Q = P[:, None]+r[:, None, None]*(np.cos(t)[None, :, None]*X[:, None]+np.sin(t)[None, :, None]*Y[:, None]); s.grid(Q, c, m, closed=True)
        if cap: s.add(Q[-1], [[0, i, i+1] for i in range(1, n-1)], c, m); s.add(Q[0], [[0, i+1, i] for i in range(1, n-1)], c, m)
        return s
    def beam(s, p, q, w, h=None, c='#cccccc', m=METAL):
        """rectangular beam; w horizontal width, h the other dimension"""
        p, q = np.asarray(p, float), np.asarray(q, float); h = h or w; t = q-p; t = t/np.linalg.norm(t); u = np.array([0, 0, 1.]) if abs(t[2]) < .95 else np.array([1., 0, 0]); X = np.cross(t, u); X /= np.linalg.norm(X); Y = np.cross(X, t)
        o = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; A = np.array([p+X*a*w/2+Y*b*h/2 for a, b in o]); B = A+(q-p); v = np.vstack([A, B]); f = [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7]]
        cen = v.mean(0); f = np.array(f); nn = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); fl = np.einsum('ij,ij->i', nn, v[f].mean(1)-cen) < 0; f[fl] = f[fl][:, ::-1]; return s.add(v, f, c, m)
    def revolve(s, prof, c, m=MATTE, n=24, cx=0, cy=0, cap=True, sx=1, sy=1, ang=0):
        prof = np.asarray(prof, float); e = ellipse(1, 1, n); R = [rot(e*max(r, 1e-4)*[sx, sy], ang)+[cx, cy] for r, z in prof]; s.loft(R, prof[:, 1], c, m)
        if cap and prof[-1][0] > .05: s.poly(R[-1], prof[-1][1], c if isinstance(c, (str, tuple)) else tuple(np.asarray(c)[-1].ravel()[:3]), m if np.ndim(m) == 0 else m[-1])
        return s
    def cone(s, ring, z0, apex, c, m=MATTE):
        ring = ccw(ring); n = len(ring); v = np.vstack([np.column_stack([ring, np.full(n, z0)]), [apex]]); return s.add(v, [[i, (i+1) % n, n] for i in range(n)], c, m)
    def gable(s, cx, cy, lx, ly, z0, zr, ang, c, wall='#ddd6c8', over=.6, hip=0, m=MATTE):
        """gable/hip roof, ridge along lx"""
        a, b = lx/2+over, ly/2+over; h = min(hip, a); v = np.array([[-a, -b, z0], [a, -b, z0], [a, b, z0], [-a, b, z0], [-a+h, 0, zr], [a-h, 0, zr]]); v[:, :2] = rot(v[:, :2], ang)+[cx, cy]
        s.add(v, [[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5]], c, m); s.add(v, [[1, 2, 5], [3, 0, 4]], c if hip else wall, m); s.add(v, [[0, 2, 1], [0, 3, 2]], shade(wall, .7), m); return s
    def plant(s, g, z, k=3, h=4., c='#a9aead', seed=0):
        """roof-top plant inside polygon g: louvred plant rooms, cooling towers with fans, condensers, ducts (schematic dressing)"""
        s.eq.append((g, z)); G = inset(g, 1.6); r = np.random.default_rng(seed)
        if G.is_empty or G.area < 12: return s
        cx, cy, L, W, a = obb(G); used = []
        def spot(lx, ly, tries=14, u=.42, v=.42, gap=.7):
            for _ in range(tries):
                p = rot([r.uniform(-u, u)*L, r.uniform(-v, v)*W], a)+[cx, cy]; q = Polygon(rect(lx, ly, *p, a))
                if G.contains(q) and not any(q.distance(o) < gap for o in used): used.append(q); return p, q
            return None, None
        for i in range(k):
            lx, ly = r.uniform(.15, .3)*L, r.uniform(.2, .4)*W; lx, ly = min(lx, 38), min(ly, 26); p, q = spot(lx, ly, u=.32, v=.32)
            if q is None or q.area < 6: continue
            hh = h*r.uniform(.7, 1.15); cc = shade(c, r.uniform(.9, 1.1)); s.prism(q, z, z+hh, (cc, MATTE), shade(c, r.uniform(.95, 1.12)), .35)
            if min(lx, ly) > 3 and hh > 2.4: b = ring_of(q.buffer(.04, join_style=2)); s.loft([b, b], [z+hh*.4, z+hh*.78], '#6d7475', METAL)
            if min(lx, ly) > 5: s.box(*(p+rot([lx*.22, 0], a)), z+hh, z+hh+1.3, 2, 1.6, a, ('#c9cdcb', MATTE), '#d7dad8')
        A = G.area; hv = min(h*.8, 3.4)
        n = int(np.clip(A/260, 0, 9))
        if n and min(L, W) > 9:                                       # cooling towers side by side
            n2 = 1 if n < 4 else 2; n1 = max(1, n//n2); w = 3.7
            for _ in range(3):
                p, q = spot(n1*w, n2*w)
                if q is not None or n1 < 2: break
                n1 -= 1
            if q is not None:
                for i in range(n1):
                    for j in range(n2):
                        o = p+rot([(i-(n1-1)/2)*w, (j-(n2-1)/2)*w], a); s.box(*o, z+.4, z+hv, w-.35, w-.35, a, ('#d9dcda', METAL), '#e3e6e4'); b = rect(w-.3, w-.3, *o, a); s.loft([b, b], [z+.7, z+hv*.45], '#565e61', MATTE)
                        s.revolve([(1.35, z+hv), (1.25, z+hv+.7)], '#c4c9c8', METAL, 10, *o, cap=False); s.poly(ellipse(1.22, 1.22, 10, *o), z+hv+.35, '#3e4548')
        for i in range(int(np.clip(A/150, 1, 7))):                      # condenser rows
            nn = int(r.integers(2, 6)); p, q = spot(nn*1.9, 1.3)
            if q is None: continue
            for j in range(nn): o = p+rot([(j-(nn-1)/2)*1.9, 0], a); s.box(*o, z+.15, z+1.65, 1.6, 1.0, a, ('#dcdeda', METAL), '#8a9293')
        for i in range(int(np.clip(A/500, 0, 4))):                      # ducts
            l = r.uniform(.16, .34)*L; p, q = spot(l, 1.0, gap=.3)
            if q is not None: s.box(*p, z+.5, z+1.3, l, .9, a, ('#c8cdcd', METAL), '#d6dad9')
        return s
    def lobby(s, ring, h=8.4, col='#4f5f68', frame='#dfe2df', canopy=2, bay=8.4, z=0.):
        s.street = True
        """street level: clear tall glazing with portal frame, column rhythm, entrance canopies and doors on the longest sides"""
        g = Polygon(ring) if isinstance(ring, np.ndarray) else ring; q = ring_of(g.buffer(.14, join_style=2, mitre_limit=2.5)); s.loft([q, q], [z, z+h], col, GLASS); s.ledge(q, z+h, z+h+.9, .45, frame); s.ledge(q, z+h*.52, z+h*.52+.22, .08, frame)
        mo = s.mul_on; s.fins(q, z, z+h, 2.1, .12, .1, shade(frame, .8), METAL, minedge=2, cap=False); s.fins(q, z, z+h, bay, .75, .45, frame, MATTE, minedge=5)
        e = np.roll(q, -1, 0)-q; L = np.hypot(*e.T); done = 0
        for i in np.argsort(-L):
            if done >= canopy or L[i] < 11: break
            t = e[i]/L[i]; nr = np.array([t[1], -t[0]]); mid = q[i]+e[i]/2; an = np.degrees(np.arctan2(t[1], t[0])); w = min(16, L[i]*.5); d = 4.2; o = mid+nr*d/2; s.box(*o, z+4.9, z+5.35, w, d, an, (frame, METAL), shade(frame, .96), bottom=True)
            for k in (-1, 1): s.box(*(mid+nr*(d-.5)+t*k*(w/2-.6)), z, z+4.9, .32, .32, an, (shade(frame, .85), METAL), frame)
            s.box(*(mid+nr*.25), z, z+3.3, min(9, w*.7), .5, an, ('#2f3a40', GLASS), frame)
            for k in (-1, 1): s.revolve([(1.4, z), (1.4, z+3.2)], '#7d949f', GLASS, 10, *(mid+nr*.7+t*k*2.2))
            done += 1
        return s
    def bmu(s, cx, cy, z, ang, L=11, c='#c3c8c6'):
        """parked window-cleaning crane"""
        s.box(cx, cy, z, z+.35, L*.9, 2.6, ang, ('#8b9293', METAL), '#8b9293'); s.box(cx, cy, z+.35, z+1.7, 3.2, 2.3, ang, (c, METAL), c); u = rot([1, 0], ang); s.beam([cx, cy, z+2.1], [*(np.array([cx, cy])+u*L*.62), z+2.4], .55, .6, c); s.beam([cx, cy, z+2.1], [*(np.array([cx, cy])-u*2.4), z+2.1], .9, .9, '#7d8586'); return s

# ---------- free-form roofs over arbitrary plans ------------------------------------------------------------------------
from scipy.spatial import Delaunay
def edge_dist(g):
    b = g.boundary
    return lambda x, y: shapely.distance(b, shapely.points(np.asarray(x, float), np.asarray(y, float)))
def field(m, g, zf, step, c, mat=METAL, edge=None, edge_c=None, under=False, jit=.03, colf=None, dens=None, ang=0, off=()):
    """height-field roof: triangular lattice (step) clipped to polygon g, z=zf(x,y). colf(cx,cy,i,j,kind)->(rgb array,mat array). edge: z of the
    skirt bottom (scalar/callable) → vertical fascia. Returns top surface arrays."""
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon' or p.area < step*step*.3: continue
        p = orient(p, 1); R = []
        for q in [p.exterior, *p.interiors]: L = q.length; n = max(4, int(round(L/(dens or step)))); u = np.array(shapely.segmentize(q, dens or step).coords)[:-1]; R.append(u)
        h = step*np.sqrt(3)/2; cc = np.array(p.centroid.coords[0]); ex = max(np.ptp(np.array(p.exterior.coords), axis=0))*.75; ny, nx = int(ex/h)+1, int(ex/step)+1
        J, I = np.meshgrid(np.arange(-ny, ny+1), np.arange(-nx, nx+1), indexing='ij'); X = (I+.5*(J % 2))*step; Y = J*h; P = rot(np.column_stack([X.ravel(), Y.ravel()]), ang)+cc
        k = shapely.contains_xy(p.buffer(-(max(off) if off else 0)-step*.42), P[:, 0], P[:, 1]); P = P[k]; O = []
        for d in off:                                                # extra rings near the rim for steep edges
            for w in getattr(p.buffer(-d), 'geoms', [p.buffer(-d)]):
                if w.is_empty: continue
                for q in [w.exterior, *w.interiors]:
                    if q.length > 3*step: O.append(resample(np.array(q.coords)[:-1], max(6, int(q.length/(dens or step)))))
        A = np.vstack(R+O+[P]); T = Delaunay(A).simplices; e = A[T].mean(1); T = T[shapely.contains_xy(p, e[:, 0], e[:, 1])]; v = A[T]
        s = (v[:, 1, 0]-v[:, 0, 0])*(v[:, 2, 1]-v[:, 0, 1])-(v[:, 1, 1]-v[:, 0, 1])*(v[:, 2, 0]-v[:, 0, 0]); T = T[abs(s) > 1e-3]; s = s[abs(s) > 1e-3]; T[s < 0] = T[s < 0][:, ::-1]
        e = A[T].mean(1); col = np.repeat(np.array([rgb(c)], float), len(T), 0)*(1+m.rng.uniform(-jit, jit, (len(T), 1))); mm = np.full(len(T), mat)
        if colf is not None: q = rot(e-cc, -ang); col, mm = colf(e[:, 0], e[:, 1], q[:, 0]/step, q[:, 1]/h, col, mm)
        z = np.asarray(zf(A[:, 0], A[:, 1]), float); V = np.column_stack([A, z]); m.add(V, T, col, mm)
        if under: m.add(V-[0, 0, 1.2], T[:, ::-1], shade(c, .75), MATTE)
        if edge is not None:
            for i, u in enumerate(R):
                zt = zf(u[:, 0], u[:, 1]); zb = edge(u[:, 0], u[:, 1]) if callable(edge) else np.full(len(u), float(edge)); m.loft([u, u], [zb, zt], edge_c[0] if edge_c else c, edge_c[1] if edge_c else mat)
    return m
def hexmask(i, j):
    """triangle centres (i=x/step, j=y/h of the field lattice) lying in isolated hexagons (sublattice of index 7)"""
    r = np.asarray(j, float); q = np.asarray(i, float)-r/2; r0, q0 = np.floor(r+1e-6), np.floor(q+1e-6); fr, fq = r-r0, q-q0; lo = fr+fq < 1; t = np.where(lo, 1/3, 2/3); ok = (abs(fr-t) < .06) & (abs(fq-t) < .06)
    A = [(q0+1, r0), (q0, r0+1), (np.where(lo, q0, q0+1), np.where(lo, r0, r0+1))]; return ok & np.any([(a+5*b) % 7 == 0 for a, b in A], 0)
def slopewall(m, ring, z0, ztop, f, fins=None):
    """banded façade below a sloping top: ztop(x,y) or array"""
    r = np.asarray(ring, float); q = np.roll(r, -1, 0); L = np.hypot(*(q-r).T); k = np.maximum(1, np.round(L/12).astype(int)); r = np.vstack([a+(b-a)*np.arange(n)[:, None]/n for a, b, n in zip(r, q, k)])
    zt = ztop(r[:, 0], r[:, 1]) if callable(ztop) else np.repeat(ztop, k); n = len(r)
    for a, b, c, mt in f.bands(z0, float(zt.max())):
        lo, hi = np.minimum(a, zt), np.minimum(b, zt)
        if (hi-lo).max() < .05: continue
        P = np.empty((2, n, 3)); P[:, :, :2] = r; P[0, :, 2] = lo; P[1, :, 2] = hi; jn = np.array(c, float)*(1+m.rng.uniform(-f.jit, f.jit) if mt == f.gm else 1); m.grid(P, jn, mt, closed=True)
    return m
