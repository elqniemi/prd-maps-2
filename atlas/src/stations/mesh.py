"""Semantic station → triangle mesh.  Every vertex carries zb (true elevation of the storey / interpolated along connectors) and
zl (local height above it, true metres) so that a view may stretch storeys (z = zb*E + zl) without distorting trains and walls."""
import numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from lines import HK
def hx(c): c = c.lstrip('#'); return tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
MATTE, GLASS, METAL, LIGHT, GROUND, LEAF, TILE, SOIL, FACADE, RETAIN, MOSAIC, PHOTO, GLAZE = range(13)
NOCAM, NOSHADOW, NOLINE = 1, 2, 4
def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == 'Polygon': return [g] if g.area > 1e-3 else []
    return [q for p in getattr(g, 'geoms', []) for q in polys(p)]
def lns(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [LineString(g.coords)]
    return [q for p in getattr(g, 'geoms', []) for q in lns(p)]
_F = {}
def quads(n):
    if n not in _F: i = np.arange(n-1); _F[n] = np.concatenate([np.stack([i, i+1, n+i+1], 1), np.stack([i, n+i+1, n+i], 1)])
    return _F[n]
def cols(*a):
    """columns side by side (np.c_ without its overhead); numbers are repeated"""
    n = next(len(x) for x in a if np.ndim(x)); w = [x.shape[1] if np.ndim(x) == 2 else 1 for x in a]; o = np.empty((n, sum(w))); j = 0
    for x, k in zip(a, w): o[:, j:j+k] = x if np.ndim(x) == 2 else np.reshape(x, (-1, 1)) if np.ndim(x) else x; j += k
    return o
def fill(x, sh, t=float): o = np.empty(sh, t); o[...] = x; return o
class Mesh:
    def __init__(s): s.v, s.a, s.f, s.c, s.e, s.o, s.m, s.fl, s.nt, s.pt = [[] for _ in range(10)]; s.n = 0; s.obj = 1; s.part = 0
    def new(s): s.obj += 1; return s.obj
    def add(s, v, f, col, mat=MATTE, alpha=1., em=0., fl=0, obj=None, nt=None, part=None):
        v = np.asarray(v, float).reshape(-1, 4); f = np.asarray(f, np.int64).reshape(-1, 3)
        if not len(f): return
        s.v.append(v); s.a.append(fill(alpha, len(v))); s.f.append(f+s.n); s.n += len(v); n = len(f)
        s.c.append(fill(col, (n, 3))); s.e.append(fill(em, n)); s.o.append(fill(obj or s.new(), n, np.int64)); s.m.append(fill(mat, n, np.int64)); s.fl.append(fill(fl, n, np.int64)); s.pt.append(fill(s.part if part is None else part, n, np.uint8)); s.nt.append(fill(0. if nt is None else nt, (n, 3), np.float32))
    def flat(s, poly, zb, zl, col, up=True, **k):
        for p in polys(poly):
            t = [g.exterior.coords[:3] for g in shapely.constrained_delaunay_triangles(p).geoms]
            if not t: continue
            t = np.array(t)[:, :, :2]; cr = np.cross(np.c_[t[:, 1]-t[:, 0], np.zeros(len(t))], np.c_[t[:, 2]-t[:, 0], np.zeros(len(t))])[:, 2]
            w = (cr < 0) == up; t[w] = t[w][:, ::-1]; q = t.reshape(-1, 2); u, inv = np.unique(np.round(q, 4), axis=0, return_inverse=True)
            s.add(np.c_[u, np.full(len(u), zb), np.full(len(u), zl)], inv.reshape(-1, 3), col, **k)
    def strip(s, a, b, col, **k):
        """quad strip between two (N,4) polylines"""
        a, b = np.asarray(a, float), np.asarray(b, float); f = quads(len(a))
        al = k.pop('alpha', 1.); al = np.concatenate([al, al]) if np.ndim(al) else al
        s.add(np.concatenate([a, b]), f, col, alpha=al, **k)
    def wall(s, c, zb, z0, z1, col, **k):
        c = np.asarray(c, float); s.strip(cols(c, zb, z0), cols(c, zb, z1), col, **k)
    def prism(s, poly, zb, z0, z1, top, side, obj=None, **k):
        for p in polys(poly):
            o = obj or s.new(); s.flat(p, zb, z1, top, obj=o, **k)
            for r in [p.exterior, *p.interiors]: s.wall(np.array(r.coords)[:, :2], zb, z0, z1, side, obj=o, **k)
    def ribbon(s, c, w0, w1, zb, zl, col, **k):
        """flat ribbon between lateral offsets w0..w1 (left positive) of polyline c"""
        n = normals(c); s.strip(cols(c+n*w1, zb, zl), cols(c+n*w0, zb, zl), col, **k)
    def beam(s, c, w0, w1, zb, z0, z1, col, caps=True, zz=None, **k):
        """box along a polyline; zz = extra local height per vertex"""
        n = normals(c); m = len(c); o = k.pop('obj', None) or s.new(); zz = np.zeros(m) if zz is None else np.asarray(zz, float); P = lambda w, z: cols(c+n*w, zb, z+zz)
        for a, b in ((P(w1, z1), P(w0, z1)), (P(w0, z1), P(w0, z0)), (P(w1, z0), P(w1, z1)), (P(w0, z0), P(w1, z0))): s.strip(a, b, col, obj=o, **k)
        if caps:
            for i in (0, -1): q = np.array([P(w0, z0)[i], P(w1, z0)[i], P(w1, z1)[i], P(w0, z1)[i]]); s.add(q, [[0, 1, 2], [0, 2, 3]], col, obj=o, **{a: b for a, b in k.items() if a != 'alpha'}, alpha=(k['alpha'][i] if np.ndim(k.get('alpha', 1.)) else k.get('alpha', 1.)))
    def get(s):
        return dict(v=np.concatenate(s.v), a=np.concatenate(s.a), f=np.concatenate(s.f), c=np.concatenate(s.c), e=np.concatenate(s.e), o=np.concatenate(s.o), m=np.concatenate(s.m).astype(np.uint8), fl=np.concatenate(s.fl).astype(np.uint8), nt=np.concatenate(s.nt), pt=np.concatenate(s.pt))
def normals(c):
    c = np.asarray(c, float); d = c[1:]-c[:-1]; d = d/(np.sqrt(d[:, :1]**2+d[:, 1:2]**2)+1e-12)
    if len(d) == 1: return np.array([[-d[0, 1], d[0, 0]]]*2)
    t = np.concatenate([d[:1], d[:-1]+d[1:], d[-1:]]); t /= np.sqrt(t[:, :1]**2+t[:, 1:2]**2)+1e-12
    n = np.stack([-t[:, 1], t[:, 0]], 1); n[1:-1] /= np.clip(t[1:-1, :1]*d[:-1, :1]+t[1:-1, 1:2]*d[:-1, 1:2], .5, 1); return n
_CH = {}
def chain(g):
    """vertices and chainages of a line, kept for repeated use"""
    k = _CH.get(id(g))
    if k is None or k[0] is not g:
        if len(_CH) > 400: _CH.clear()
        p = np.array(g.coords)[:, :2]; k = _CH[id(g)] = (g, p[:, 0], p[:, 1], np.concatenate([[0.], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))]))
    return k
def at(g, x): _, X, Y, s = chain(g); x = np.asarray(x, float); return np.stack([np.interp(x, s, X), np.interp(x, s, Y)], -1)
def sub(g, a, b, step=6.):
    """piece of a LineString between chainages, resampled"""
    s = chain(g)[3]; a, b = max(a, 0.), min(b, float(s[-1])); k = sorted({round(float(x), 3) for x in [a, b, *s[np.searchsorted(s, a):np.searchsorted(s, b, 'right')]]}); r = [k[0]]
    for x in k[1:]:
        p = r[-1]; n = int(np.ceil((x-p)/step)); r += [p+(x-p)*i/n for i in range(1, n)]+[x]
    return at(g, [r[0]]+[x for i, x in enumerate(r[1:], 1) if x-r[i-1] > .02])
def extend(edge, T, far=30., off=1.62):
    """track centre line: platform edge offset, then followed through the track area T at constant clearance to its far side, then `far` m beyond.
    returns LineString, chainage of the edge start, chainages where the track leaves T"""
    c = np.array(edge.coords)[:, :2]; q = c+normals(c)*off; B = T.boundary
    def march(p, d):
        out = []; n = np.array([-d[1], d[0]]); 
        def clear(p, d, s):
            n = np.array([-d[1], d[0]])*s; l = LineString([p, p+n*14]).intersection(B); return min((Point(p).distance(x) for x in getattr(l, 'geoms', [l]) if not x.is_empty), default=None)
        r0 = [clear(p, d, 1), clear(p, d, -1)]
        for _ in range(120):
            best = None
            for a in np.radians(np.arange(-5, 5.1, .5)):
                e = np.array([d[0]*np.cos(a)-d[1]*np.sin(a), d[0]*np.sin(a)+d[1]*np.cos(a)]); z = p+e*4.; 
                if not T.contains(Point(z)): continue
                k = [clear(z, e, 1), clear(z, e, -1)]; w = min(k[0] or 9, 9), min(k[1] or 9, 9); cost = abs(a)*8+max(0, 1.75-min(w))*6
                if side is not None and k[side] and r0[side] and r0[side] < 5: cost += min(abs(k[side]-r0[side]), 2.)*1.2
                if best is None or cost < best[0]: best = (cost, z, e)
            if best is None: break
            _, p, d = best; out.append(p)
        return out, d
    d0 = q[0]-q[1]; d0 /= np.linalg.norm(d0); d1 = q[-1]-q[-2]; d1 /= np.linalg.norm(d1)
    side = 1; a, da = march(q[0], d0); side = 0; b, db = march(q[-1], d1)
    pa = a[-1] if a else q[0]; pb = b[-1] if b else q[-1]
    full = [pa+da*far]+a[::-1]+list(q)+b+[pb+db*far]; g = LineString(full); g = LineString(sub(g, 0, g.length, 4.))
    return g, g.project(Point(q[0])), g.project(Point(q[-1])), g.project(Point(pa)), g.project(Point(pb))
NT_CAR = (1.9, 1.85, 1.7)                                             # lit car interior behind the windows
S_BODY, S_ROOF, S_DARK, S_DOOR = hx('#D3D7DA'), hx('#AEB4B9'), hx('#1E252C'), hx('#E9ECEE')
LIV = {'mtr': dict(body='#CDD2D6', door='#DDE1E4', front='#C8202B'), 'ktrain': dict(body='#D2D6D9', door='#C3C9CE', front='#C8202B'), 'eal': dict(body='#D7DBDE', door='#C7D3DC', front='#2A3A4A'),
       'tml': dict(body='#D7DBDE', door='#C9CED3', front='#B5222B'), 'tcl': dict(body='#D9DCDF', door='#CDD3D8', front='#27455C'), 'ael': dict(body='#DDE1E4', door='#1F6F78', front='#1F6F78'),
       'drl': dict(body='#E7E3DA', door='#D9C9C9', front='#B7456F'), 'sil': dict(body='#D9DDDD', door='#CBD0CE', front='#2C3A2C'), 'lrt': dict(body='#F2F1EA', door='#E2E2DC', front='#D3A809'),
       'hsr': dict(body='#ECEDEE', door='#D5D8DB', front='#B8252E'), 'gen': dict(body='#DADEE1', door='#CBD1D6', front='#3A4650')}
def train(M, C, s0, ncar, lcar, w, zb, zt, lcol, liv, doors=None, dpc=5, keep=None, panto=False, dest=None, reg='HK'):
    """ncar cars along track line C from chainage s0; zt = height of the train floor above zb; doors: chainages of platform doors (used when they match)"""
    L = LIV.get(liv, LIV['gen']); body, dcol, front, lc = hx(L['body']), hx(L['door']), hx(L['front']), hx(lcol); h = w/2
    prof = [(-h*.86, -.95), (-h*.97, -.35), (-h, .1), (-h, .85), (-h, 1.78), (-h*.985, 2.12), (-h*.80, 2.55), (-h*.45, 2.70), (h*.45, 2.70), (h*.80, 2.55), (h*.985, 2.12), (h, 1.78), (h, .85), (h, .1), (h*.97, -.35), (h*.86, -.95)]
    band = [S_DARK, body, body, S_DARK, body, S_ROOF, S_ROOF, S_ROOF, S_ROOF, S_ROOF, body, S_DARK, body, body, S_DARK]
    M.part = 3; ok = [keep is None or keep(np.array(C.interpolate(s0+(k+.5)*lcar).coords[0][:2])) for k in range(ncar)]
    for k in range(ncar):
        if not ok[k]: continue
        a, b = s0+k*lcar+.28, s0+(k+1)*lcar-.28; c = sub(C, a, b, 5.5); n = normals(c); o = M.new(); m = len(c); zz = np.full(m, zb)
        P = [cols(c+n*q, zz, z+zt) for q, z in prof]
        for i in range(len(prof)-1): M.strip(P[i], P[i+1], band[i], mat=GLASS if band[i] is S_DARK and .5 < prof[i][1] < 2 else METAL, obj=o, nt=NT_CAR if band[i] is S_DARK and .5 < prof[i][1] < 2 else None)
        for sg in (1, -1):                                         # line-colour waist band
            M.strip(np.c_[c+n*sg*(h+.012), zz, np.full(m, zt+.42)], np.c_[c+n*sg*(h+.012), zz, np.full(m, zt+.72)], lc, obj=o)
        w_ = getattr(M, 'roof', .32); M.ribbon(c, -w_, w_, zb, zt+2.72, lc, obj=o)               # roof line in line colour (map reading aid)
        for ei, i in ((0, 0), (1, -1)):                               # ends
            ring = np.array([p[i] for p in P]); end = (k == 0 and ei == 0) or (k == ncar-1 and ei == 1); d = (c[0]-c[1]) if ei == 0 else (c[-1]-c[-2]); d /= np.linalg.norm(d)
            f = [[0, j, j+1] for j in range(1, len(ring)-1)]
            if end:                                                   # raked cab
                r2 = ring.copy(); sl = np.interp(ring[:, 3]-zt, [-1, .3, 1., 2.7], [.45, .55, .42, -.25]); r2[:, :2] += d*sl[:, None]; ctr = r2[:, :2].mean(0); r2[:, :2] = ctr+(r2[:, :2]-ctr)*.94
                M.strip(ring, r2, body, mat=METAL, obj=o); M.add(r2, f, front, mat=METAL, obj=o)
                q = np.array([-d[1], d[0]]); F = lambda z: float(np.interp(z, [-1, .3, 1., 2.7], [.45, .55, .42, -.25]))+.05; pts = []; Q = lambda us, z0, z1, k=0.: [[*(c[i]+q*u+d*(F(z)+k)), zb, zt+z] for u, z in ((us[0], z0), (us[1], z0), (us[1], z1), (us[0], z1))]; T2 = [[0, 1, 2], [0, 2, 3]]
                for u, z in ((-h*.80, .92), (h*.80, .92), (h*.72, 2.02), (-h*.72, 2.02)): pts.append([*(c[i]+q*u+d*F(z)), zb, zt+z])
                M.add(pts, [[0, 1, 2], [0, 2, 3]], S_DARK, mat=GLASS, obj=M.new(), nt=(.25, .24, .2))
                for u in (-h*.62, h*.62): z = zt+.12; M.add(Q((u-.24, u+.24), z-.07, z+.25), T2, S_DARK, mat=GLASS, obj=o, fl=NOLINE); M.add(Q((u-.19, u+.19), z-.01, z+.18, .015), T2, (255, 246, 214), mat=LIGHT, em=1.6, obj=o, nt=(14., 13., 10.5) if ei else (6., .5, .3))
                M.add(Q((-h*.62, h*.62), 2.06, 2.34, .01), T2, hx('#14181C'), mat=GLASS, obj=M.new(), nt=(.1, .08, .03)); M.add(Q((-.012, .012), .95, 2.0, .01), T2, hx('#8E979E'), obj=o, fl=NOLINE); M.add(Q((-h*.80, h*.80), .78, .84, .01), T2, S_DOOR, obj=o, fl=NOLINE)
                for u0, u1 in ((-.62, -.12), (.62, .12)): M.beam(np.array([c[i]+q*u0+d*(F(.96)+.03), c[i]+q*u1+d*(F(1.5)+.03)]), -.015, .015, zb, zt, zt+.03, hx('#0E1215'), fl=NOLINE, zz=(.96, 1.5))
                M.beam(np.array([c[i]+d*.45, c[i]+d*.98]), -.16, .16, zb, zt-.62, zt-.36, hx('#3B434B'), obj=M.new())
                if dest and (dest[0] or dest[1]):
                    import text3d as X3; r = np.array([-d[1], d[0]]); tx = (dest[0]+' '+dest[1].split('/')[0]).strip(); s_ = min(.155, 1.5/max(X3.width(tx, 1., reg), .1)); X3.label(M, tx, c[i]+d*(F(2.10)+.03), r, zb, zt+2.145, s_, (255, 176, 58), reg, 'M', 1, nt=(5., 2.7, .5))
            else:
                M.add(ring, f, S_DARK, obj=o); e = c[i]+d*.3; M.beam(np.array([c[i], e]), -h*.62, h*.62, zb, zt-.3, zt+2.3, hx('#3B434B'), obj=o)
        ds = [x for x in (doors or []) if a+.5 < x < b-.5]
        if len(ds) != dpc: ds = [a+(b-a)*(j+.5)/dpc for j in range(dpc)]
        for x in ds:
            q = sub(C, x-.72, x+.72, 9); nn = normals(q); zz2 = np.full(len(q), zb)
            for sg in (1, -1):
                qf = sub(C, x-.80, x+.80, 9); w0 = qf+normals(qf)*sg*(h+.017); zf = np.full(len(qf), zb); M.strip(np.c_[w0, zf, np.full(len(qf), zt-.04)], np.c_[w0, zf, np.full(len(qf), zt+2.03)], hx('#4E575E'), obj=o)
                for u0, u1 in ((x-.725, x-.018), (x+.018, x+.725)): qd = sub(C, u0, u1, 9); w1 = qd+normals(qd)*sg*(h+.024); zd = np.full(len(qd), zb); M.strip(np.c_[w1, zd, np.full(len(qd), zt+.0)], np.c_[w1, zd, np.full(len(qd), zt+1.95)], dcol, mat=METAL)
                wl = qf+normals(qf)*sg*(h+.026); M.strip(np.c_[wl, zf, np.full(len(qf), zt+2.06)], np.c_[wl, zf, np.full(len(qf), zt+2.13)], lc, obj=o, fl=NOLINE)
                w2 = q+nn*sg*(h+.03); u = w2.mean(0); t = (w2[-1]-w2[0])/np.linalg.norm(w2[-1]-w2[0])
                for g in (-.36, .36): M.add([[*(u+t*(g-.2)), zb, zt+.95], [*(u+t*(g+.2)), zb, zt+.95], [*(u+t*(g+.2)), zb, zt+1.75], [*(u+t*(g-.2)), zb, zt+1.75]], [[0, 1, 2], [0, 2, 3]], S_DARK, mat=GLASS, fl=NOLINE, nt=NT_CAR)
        gaps = [a+.4]+[x for d in ds for x in (d-.80, d+.80)]+[b-.4]                       # window panes between the doors
        for g0, g1 in zip(gaps[::2], gaps[1::2]):
            if g1-g0 < .7: continue
            for x in ([g0, g1] if g1-g0 < 2.2 else [g0, (g0+g1)/2, g1]):
                q = sub(C, x-.09, x+.09, 9); nn = normals(q)
                for sg in (1, -1): w1 = q+nn*sg*(h+.012); z2 = np.full(len(q), zb); M.strip(np.c_[w1, z2, np.full(len(q), zt+.78)], np.c_[w1, z2, np.full(len(q), zt+1.86)], body, mat=METAL, fl=NOLINE, obj=o)
        if panto and k % 3 == 1:                                      # single-arm pantograph
            x = a+(b-a)*.5; p = sub(C, x-.9, x+.9, 9); M.beam(sub(C, x-.8, x+.8, 9), -.6, .6, zb, zt+2.72, zt+2.84, hx('#8A3A30'), mat=METAL); d = (p[-1]-p[0])/np.linalg.norm(p[-1]-p[0]); m0 = p.mean(0)
            for A, B in (((-.7, 2.84), (.55, 3.12)), ((.55, 3.12), (-.35, 3.40))): M.beam(np.array([m0+d*A[0], m0+d*B[0]]), -.05, .05, np.full(2, zb), 0, .06, hx('#5A6268'), mat=METAL, zz=(zt+A[1], zt+B[1]))
            M.beam(np.array([m0-d*.42, m0-d*.28]), -.8, .8, zb, zt+3.40, zt+3.45, hx('#3C4248'), mat=METAL)
        for x in (a+(b-a)*.25, a+(b-a)*.75):                          # roof air-conditioning units
            M.beam(sub(C, x-1.7, x+1.7, 9), -.95, .95, zb, zt+2.6, zt+2.98, hx('#9BA2A8'), mat=METAL)
