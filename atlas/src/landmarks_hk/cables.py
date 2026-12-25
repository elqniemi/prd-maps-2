"""Cables of the four big Hong Kong bridges, added to the official deck and pylon meshes (which have none).
Counts and spans: Highways Department fact sheets (Ting Kau 384 stays, Kap Shui Mun 176); anchor heights and sag are estimated (q 2)."""
from kit import *
CAB = '#d9dcda'
def deckz(d, o, z, hi):
    """callable: official deck surface (HKPD) at PRDTM points"""
    v, f = d['v'].astype(float), d['f']; T = v[f]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); L = np.linalg.norm(n, axis=1); k = (n[:, 2] > .8*np.maximum(L, 1e-9)) & (L > 1.) & (T[:, :, 2].max(1)+z < hi); T = T[k]; tr = shapely.STRtree(shapely.polygons(T[:, :, :2]))
    def at(p, dflt=np.nan):
        i = tr.query(Point(*(np.asarray(p)-o)).buffer(3.), predicate='intersects'); return float(np.percentile(T[i].mean(1)[:, 2], 70))+z if len(i) else dflt
    return at
def fillz(s, h):                                                 # chainage profile: gaps interpolated, spikes (gantries, lamps) removed
    h = np.array(h); g = np.isfinite(h); h = np.interp(s, s[g], h[g]) if g.sum() > 2 else np.full(len(s), 60.); q = np.polyfit(s, h, 2); r = h-np.polyval(q, s); k = abs(r) < 3; q = np.polyfit(s[k], h[k], 2) if k.sum() > 5 else q; return lambda x: np.polyval(q, x)
class Axis:
    def __init__(s, a, b): s.a, b = np.array(a, float), np.array(b, float); s.L = np.linalg.norm(b-s.a); s.u = (b-s.a)/s.L; s.n = np.array([-s.u[1], s.u[0]])
    def __call__(s, t, w=0.): return s.a+s.u*t+s.n*w
def emit(d, o, z, B):
    q = d['c'].reshape(len(d['f']), -1); dk = (d['ti'] < 0) & (q.max(1) < 95) & (d['m'] == 0); q[dk] = [128, 129, 129]    # tiled asphalt texture without own page: map grey
    d = dict(d, c=q.reshape(d['c'].shape))
    m = Mesh()
    for a, b, r, n in B: m.tube([(*(np.array(p[:2])-o), p[2]-z) for p in ([a, b] if b is not None else a)], r, CAB, m=2, n=n)
    v, f, c, k = m.arrays(); N = len(f); print('  cables', len(B), 'tris', N)
    return dict(d, v=np.r_[d['v'], v].astype('f4'), f=np.r_[d['f'], f+len(d['v'])].astype('u4'), c=np.r_[d['c'], c].astype(d['c'].dtype), m=np.r_[d['m'], k].astype(d['m'].dtype), uv=np.r_[d['uv'], np.zeros((N, 3, 2), 'f4')], ti=np.r_[d['ti'], np.full(N, -1, 'i2')])
def fan(B, A, t0, wt, wd, dirn, first, step, n, z0, z1, dz, r=.11, zfix=0.):
    """n stays from the tower (chainage t0) to deck anchors t0+dirn*(first+i*step); tower anchors z0..z1; planes at +-wd"""
    for i in range(n):
        t = t0+dirn*(first+i*step); zt = z0+(z1-z0)*(i/(n-1))**.8
        for w, q in zip(wd, wt): B.append(((*A(t0, q), zt), (*A(t, w), float(dz(t))+zfix), r, 3))
def tsing_ma(d, o, z):
    W, E = np.array([37870.45, -60934.05]), np.array([39188.85, -60535.45]); A = Axis(W, E); L = A.L; at = deckz(d, o, z, 100); s = np.arange(-340, L+280, 20.); dz = fillz(s, [at(A(t, 12)) for t in s]); B = []; top = 206.; low = float(dz(L/2))+5.
    main = lambda t: low+(top-low)*((t-L/2)/(L/2))**2
    west = lambda t: (lambda x: top+(dz(-355)-6-top)*x-4*22*x*(1-x))(-t/355.5)   # suspended Ma Wan side span
    for w in (-18., 18.):
        wt = w*20/18
        B.append(([(*A(t, w), main(t)) for t in np.linspace(0, L, 61)], None, .55, 6)); B.append(([(*A(t, w), west(t)) for t in np.linspace(-355.5, 0, 17)], None, .55, 6)); B.append(([(*A(L+t, w), top+(dz(L+300)-8-top)*t/300-4*5*(t/300)*(1-t/300)) for t in np.linspace(0, 300, 7)], None, .55, 6))
        for t in np.arange(18, L-9, 18.):
            for q in (-.35, .35): B.append(((*A(t+q, w), main(t)), (*A(t+q, w), float(dz(t))-1), .07, 3))
        for t in np.arange(-18, -340, -18.):
            if west(t)-dz(t) > 2:
                for q in (-.35, .35): B.append(((*A(t+q, w), west(t)), (*A(t+q, w), float(dz(t))-1), .07, 3))
    return emit(d, o, z, B)
def kap_shui_mun(d, o, z):
    W, E = np.array([36447.45, -61634.3]), np.array([36798.75, -61386.45]); A = Axis(W, E); L = A.L; at = deckz(d, o, z, 75); s = np.arange(-160, L+160, 10.); dz = fillz(s, [at(A(t, 8)) for t in s]); B = []; wd = (-17., 17.)
    for t0, sg in ((0, 1), (L, -1)):
        fan(B, A, t0, (-20.5, 20.5), wd, sg, 12, (L/2-18)/21, 22, 92, 146, dz); fan(B, A, t0, (-20.5, 20.5), wd, -sg, 12, 6.6, 22, 92, 146, dz)
    return emit(d, o, z, B)
def ting_kau(d, o, z):
    """official deck; masts above the deck completed; 384 stays, stabilising cables"""
    P = [np.array(p) for p in ((38919.6, -58905.9), (39118.8, -59307.2), (39330.4, -59732.8))]; H = [172., 200., 165.]; B = []; A = Axis(P[0], P[2]); C = [A.u@(p-A.a) for p in P]; wd = (-21.2, -2.9, 2.9, 21.2); wt = (-2.2, -1.2, 1.2, 2.2)
    at = deckz(d, o, z, 95); s = np.arange(-120, A.L+120, 12.); dz = fillz(s, [at(A(t, 12)) for t in s]); m = Mesh()
    for t, h, zb, hu in ((C[0], H[0], 74., 4.), (C[1], H[1], 66., 4.35)):   # masts above the deck: missing in the official pylons of the north and centre tower, shape of the south tower
        q = lambda hn: np.array([A(t+a, b)-o for a, b in chamfer(2*hu, 2*hn, .5)]); zh = h-.36*(h-70)
        for a, b, wn in ((zb, zh, 2.6), (zh, h-3, 4.4), (h-3, h, 2.6)): m.prism(ccw(q(wn)), a-z, b-z, '#a7a49b', 0)
    v, f, c, k = m.arrays(); N = len(f); d = dict(d, v=np.r_[d['v'], v].astype('f4'), f=np.r_[d['f'], f+len(d['v'])].astype('u4'), c=np.r_[d['c'], c].astype(d['c'].dtype), m=np.r_[d['m'], k].astype(d['m'].dtype), uv=np.r_[d['uv'], np.zeros((N, 3, 2), 'f4')], ti=np.r_[d['ti'], np.full(N, -1, 'i2')])
    for k, (t, h) in enumerate(zip(C, H)):
        for sg in (-1, 1):
            far = 118 if (k, sg) in ((0, -1), (2, 1)) else abs(C[k+sg]-t)/2-6; n = 16; fan(B, A, t, wt, wd, sg, 14, (far-14)/15, n, h-62, h-8, dz, r=.1)
        for w in (-26., 26.): B.append(((*A(t, w*.1), h-10), (*A(t, w), float(dz(t))-3), .16, 4)); B.append(((*A(t, w), float(dz(t))-3), (*A(t, w*.16), 16.), .16, 4))   # transverse stabilising cables
    for k in (0, 2):
        for w in (-2.4, -1.4, 1.4, 2.4): B.append(((*A(C[1], w*.5), H[1]-6), (*A(C[k], w), float(dz(C[k]))+2), .14, 3))   # 465 m longitudinal stabilising cables
    return emit(d, o, z, B)
def stonecutters(d, o, z):
    W, E = np.array([42727., -63207.6]), np.array([43513.3, -63854.3]); A = Axis(W, E); L = A.L; at = deckz(d, o, z, 110); s = np.arange(-280, L+280, 20.); dz = fillz(s, [at(A(t, 16)) for t in s]); B = []; wd = (-25.5, 25.5); wt = (-2.5, 2.5)
    for t0, sg in ((0, 1), (L, -1)): fan(B, A, t0, wt, wd, sg, 24, (L/2-33)/27, 28, 178, 288, dz, r=.12); fan(B, A, t0, wt, wd, -sg, 19, 9.8, 28, 178, 288, dz, r=.12)
    return emit(d, o, z, B)
