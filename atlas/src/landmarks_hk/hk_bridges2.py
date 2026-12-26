"""Mainland bridges: same helpers as hk_bridges.py. Alignment OpenStreetMap, deck height of the ground road layer, spans from the sources named with each model"""
from hk_bridges import *
from kit import *
class Ax:
    """bridge frame: axis P (local xy), height z along it; p(u, v, z) = u m along from u0, v m to the left"""
    def __init__(a, m, P, u0=0., z=None): a.m, (a.P, a.s) = m, along(P, 5.); a.t, a.n = dirs(a.P); a.u = a.s-u0; a.z = z
    def ip(a, u, X): return np.interp(u, a.u, X)
    def zf(a, u): return a.ip(u, a.z)
    def xy(a, u, v=0.): return np.array([a.ip(u, a.P[:, 0])+a.ip(u, a.n[:, 0])*v, a.ip(u, a.P[:, 1])+a.ip(u, a.n[:, 1])*v])
    def p(a, u, v, z): return np.array([*a.xy(u, v), z])
    def an(a, u): return math.atan2(a.ip(u, a.t[:, 1]), a.ip(u, a.t[:, 0]))
    def sub(a, u0, u1): k = np.arange(np.searchsorted(a.u, u0-.1), np.searchsorted(a.u, u1+.1)); return a.P[k], a.n[k], a.z[k], a.u[k]
    def leg(a, u, v, z0, z1, wa, wb, c=CO, v1=None, u1=None, mat=0): leg(a.m, a.p(u, v, z0), a.p(u if u1 is None else u1, v if v1 is None else v1, z1), wa, wb, c, mat, a.an(u))
    def bx(a, u, v, l, w, z0, z1, c=CO, mat=0): a.m.push(*a.xy(u, v), 0, math.degrees(a.an(u))); a.m.box(0, 0, l, w, z0, z1, c, mat, bottom=True); a.m.pop()
def lanes(m, f, N, L, edges=1.2, w=3.6, both=False, med=True):
    """edge lines and lane dashes for a deck of half width L"""
    for x in (-L+edges, L-edges): dash(m, f, 0, N, x, solid=True)
    for x in (np.arange(-L+edges+w, L-edges-1.5, w) if not both else [q for q in np.arange(-L+edges+w, L-edges-1.5, w) if abs(q) > 1.6]): dash(m, f, 0, N, x)
    if both and med: strip(m, f(-.4, .7), f(.4, .7), '#c9c8c2'); strip(m, f(-.4, 0), f(-.4, .7), '#c9c8c2'); strip(m, f(.4, .7), f(.4, 0), '#c9c8c2')
BOX = [(.06, -.7), (.24, -2.8), (.76, -2.8), (.94, -.7)]
def box(d, a=.22): return [(.04, -.6), (a, -.9), (a, -d), (1-a, -d), (1-a, -.9), (.96, -.6)]
def deck(a, u0, u1, hw, d=2.8, c=GIR, mat=0, both=False, prof=None, mark=True):
    P, n, z, u = a.sub(u0, u1); f = tube_deck(a.m, P, n, z, np.full(len(P), hw), np.full(len(P), -hw), prof or box(d), c, mat); mark and lanes(a.m, f, len(P)-1, hw, both=both); return f
def haunch(a, U, hw, dm, dp, c=GIR):                           # box girder with parabolic haunches over the piers U
    P, n, z, u = a.sub(U[0], U[-1]); d = np.full(len(u), dm)
    for q in U[1:-1]: d = np.maximum(d, dm+(dp-dm)*np.clip(1-abs(u-q)/(.45*min(np.diff(U))+25), 0, 1)**2)
    f = lambda o, h: np.c_[P+n*o, z+h]; strip(a.m, f(-hw, 0), f(hw, 0), ROAD); b = hw*.52
    strip(a.m, f(hw, -.5), f(b, -1.), c); strip(a.m, f(b, -1.), f(b, -d), c); strip(a.m, f(b, -d), f(-b, -d), shade(c, .9)); strip(a.m, f(-b, -d), f(-b, -1.), c); strip(a.m, f(-b, -1.), f(-hw, -.5), c)
    for s in (1, -1):
        o, i, g, h = f(s*hw, -.5), f(s*hw, 1.1), f(s*(hw-.35), 1.1), f(s*(hw-.35), 0)
        for x, y in ((o, i), (i, g), (g, h)): strip(a.m, *((y, x) if s > 0 else (x, y)), RAIL)
    lanes(a.m, f, len(P)-1, hw); return d
def stay(m, a, b, r=.11, c='#d3d6d7'): m.tube([a, b], r, c, 2, 3)
def zr(P, o, r, w=6, **k): return fill(ribz(P, o, r, **k), w)-.25
def trib(m, X, t, w, h, r, c, step=2):                         # four-tube truss rib around the axis X in a vertical plane
    n = np.array([-t[1], t[0], 0.]); g = np.gradient(X, axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; u = np.cross(g, np.tile(n, (len(X), 1))); u *= np.sign(u[len(u)//2, 2]); Q = {(i, j): X+n*w/2*i+u*h/2*j for i in (1, -1) for j in (1, -1)}
    for q in Q.values(): m.tube(q, r, c, 2, 5)
    for k in range(0, len(X), step):
        for i in (1, -1): m.tube([Q[i, 1][k], Q[i, -1][k]], r*.5, c, 2, 3); k+step < len(X) and m.tube([Q[i, 1 if k//step % 2 else -1][k], Q[i, -1 if k//step % 2 else 1][k+step]], r*.45, c, 2, 3)
        for j in (1, -1): m.tube([Q[1, j][k], Q[-1, j][k]], r*.5, c, 2, 3)
def ll(P): lo, la = xy2ll(*P); return (round(float(lo), 6), round(float(la), 6))
def mid(k, n=.5): c = way(k); d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; return [np.interp(d[-1]*n, d, c[:, i]) for i in (0, 1)]

@model('sz_rainbow_bridge', '彩虹桥', 'Rainbow Bridge', ll(way('w1132020224').mean(0)), 56, [], absz=True, src='Li Yong et al. 2002, Fuzhou University arch bridge list (search summaries): tied arch of concrete-filled steel tubes over 29 tracks, span 150 m, rise 1/4.5, two truss ribs of four 750 mm tubes, deck 23.5 m; plan: OpenStreetMap; hanger spacing, rib depth and colour estimated')
def rainbow(m, s):
    o = s.o; Q = way('w1132020224', o); A0, B0 = (Q[0]+Q[1])/2, (Q[6]+Q[7])/2; a = Ax(m, np.array([A0, B0]), 0.); L = a.u[-1]; a.z = zr(a.P, o, 9, cls=(4,), zmin=12); deck(a, 0, L, 11.75, 1.9, '#d5d9d8', 2, True); c = L/2; H = 33.3; W = '#c9cfd2'
    for v in (10.2, -10.2):
        u = np.linspace(-75, 75, 41); X = np.array([a.p(c+q, v, a.zf(c+q)+H*(1-(q/75)**2)-.4) for q in u]); trib(m, X, a.t[len(a.t)//2], 1.5, 3., .375, W); a.m.beam(a.p(c-75, v, a.zf(c-75)-.9), a.p(c+75, v, a.zf(c+75)-.9), 1.2, W, 2, 1.4)
        for q in np.arange(-66, 67, 6.): stay(m, a.p(c+q, v, a.zf(c+q)), a.p(c+q, v, a.zf(c+q)+H*(1-(q/75)**2)-1.8), .07)
    y = lambda q: a.zf(c+q)+H*(1-(q/75)**2)-.4
    for q in (-58, -44, -16, -6, 6, 16, 44, 58): [m.tube([a.p(c+q, -10.2, y(q)+e), a.p(c+q, 10.2, y(q)+e)], .35, W, 2, 5) for e in (1.4, -1.4)]
    for q0, q1 in ((-16, -6), (16, 6)): m.tube([a.p(c+q0, -10.2, y(q0)), a.p(c+q1, 0, y(q1))], .3, W, 2, 4); m.tube([a.p(c+q0, 10.2, y(q0)), a.p(c+q1, 0, y(q1))], .3, W, 2, 4)
    for q in (-74.5, 74.5): a.bx(c+q, 0, 3.2, 27.5, a.zf(c+q)-4.2, a.zf(c+q)-1.7); [a.leg(c+q, v, 2, a.zf(c+q)-4.2, (3, 4), (3, 4.6)) for v in (-9.5, 9.5)]

@model('sz_futian_lok_ma_chau_bridge', '福田－落马洲通道桥', 'Futian-Lok Ma Chau Passenger Bridge', ll(way('w1130557166').mean(0)), 85, [], absz=True, src='China Railway Engineering Consulting Group; structurae.net (search summaries): enclosed double-deck cable-stayed bridge, one tower 72 m above and 18 m below the girder, lower legs leaning 9.8 degrees towards the main span, two cable planes, spans 32 + 133.65 + 69.65 m, 16.5 m wide, steel frame without diagonals; plan: OpenStreetMap; girder level, cable number and the end with the 32 m span estimated')
def lmc(m, s):
    o = s.o; Q = way('w1130557166', o); A0, B0 = Q[[0, 3]].mean(0), Q[[4, 7]].mean(0); a = Ax(m, np.array([A0, B0]), 0.); a.z = 0*a.u+14.; L = a.u[-1]; h = 9.2; hw = 8.25; W = '#e6e9ea'; e0 = (L-235.3)/2; u1, u2 = e0+32, e0+165.65; u3 = L-e0
    r = np.array([a.xy(0, -hw), a.xy(L, -hw), a.xy(L, hw), a.xy(0, hw)]); m.loft(r, 13., r, 14.1, W, 2); m.cap(r, 13., '#b9bdbd', 2, down=True); m.windows(r, 14.1, 14.1+h, h/2, 4., W, '#5f7f93', .86, .74, .15, mat=2); m.cap(r, 14.1+h, '#cfd5d7', 2)
    for u in np.arange(6, L-4, 8.): a.bx(u, 0, 2.6, 9., 14.1+h, 15.+h, '#b9c1c4', 2)
    k = math.tan(math.radians(9.8)); zb, zt = 13., 85.
    for v in (9.6, -9.6):
        a.leg(u2+k*18, v, zb-18, zb, (4.6, 3.4), (3.8, 2.4), '#dfe1de', u1=u2); m.beam(a.p(u2, v, zb), a.p(u2-6., v*.72, zt), 2.2, '#dfe1de', 0, 3.4)
        q = lambda j, n: a.p(u2-6.*(1-j/n*.42), v*(.72+.28*j/n*.42), zt-3-j*2.9)
        for j in range(9): stay(m, q(j, 9), a.p(u2-128+13.6*j, hw+.1 if v > 0 else -hw-.1, 14.1+h), .09)
        for j in range(8): stay(m, q(j, 9), a.p(u2+66-7.4*j, hw+.1 if v > 0 else -hw-.1, 14.1+h), .09)
    for z, t in ((zb-1.3, 0.), (zb+38, .53), (zt-1.6, .98)): v = 9.6*(1-.28*t); m.beam(a.p(u2-6*t, -v, z), a.p(u2-6*t, v, z), 2.2, '#dfe1de', 0, 2.4)
    a.bx(u2+k*18, 0, 9, 25, -6, 0.6)
    for u in (e0+.5, u1, u3-.5): [a.leg(u, v, -3, 13., (1.8, 1.8), (1.8, 1.8)) for v in (-5.5, 5.5)]; a.bx(u, 0, 2., 14., 11.6, 13.)

def diamond(a, u, zd, zt, hw, c=CO, w=(5., 3.2)):               # tower with legs that spread below the deck and close above it
    for v in (1, -1): a.leg(u, v*(hw*.72), -6, zd-3, (w[0]+1.4, w[1]+.6), w, c, v1=v*(hw+2.6)); a.leg(u, v*(hw+2.6), zd-3, zt-32, w, (w[0], w[1]*.9), c, v1=v*1.6)
    a.leg(u, 0, zt-33, zt, (w[0], 6.2), (w[0]*.8, 4.6), c); a.bx(u, 0, w[0]*.9, 2*hw+4, zd-6.2, zd-3.2, c); a.bx(u, 0, 13, 2*hw+7, -6, 2.6, '#aeada6')
@model('gz_luoxi_bridge', '洛溪大桥', 'Luoxi Bridge', ll(mid('w918665080', .53)), 125, [], absz=True, src='widening: paper on the cable-stayed bridges in the VIP journal database and press 2017-2021 (search summaries): two three-lane bridges 13 m wide, composite deck, 30 + 95 + 305 + 110 + 30 m, diamond towers 125 m; old bridge 1988: haunched concrete girder 65 + 125 + 180 + 110 m (general knowledge); plan: OpenStreetMap; position of the spans fitted to the river, stay spacing estimated')
def luoxi(m, s):
    o = s.o; cw = {k: way(k, o) for k in ('w918665080', 'w918665081', 'w57792697', 'w444754373')}; cw = {k: (c if c[0, 1] < c[-1, 1] else c[::-1]) for k, c in cw.items()}
    def ax(c, u0): a = Ax(m, c, 0.); y = a.s[np.argmin(np.hypot(*(a.P-ref).T))]; a.u = a.s-y; a.z = zr(a.P, o, 7, 10, cls=(2,), zmin=6); return a
    c = cw['w918665080']; d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; ref = np.array([np.interp(1002., d, c[:, i]) for i in (0, 1)])      # middle of the river
    for k in ('w918665080', 'w918665081'): a = ax(cw[k], 0); U = [-240, -175, -50, 130, 240]; dp = haunch(a, U, 7.6, 3., 10., '#bdbbb3'); [a.leg(u, 0, -6, a.zf(u)-(10. if 0 < j < 4 else 3.), (3, 8), (3, 8), '#b3b1a8') for j, u in enumerate(U)]; [a.bx(u, 0, 11, 15, -6, 2.4, '#aeada6') for u in U[1:4]]
    for k in ('w57792697', 'w444754373'):
        a = ax(cw[k], 0); T = (-152.5, 152.5); P0 = -277.5, 292.5; deck(a, *P0, 6.9, 2.6, '#c5c9c9', 2)
        for u in T:
            diamond(a, u, a.zf(u), 125., 6.9)
            for sg in (-1, 1):
                S = (140. if sg*u < 0 else (108. if u > 0 else 93.)); n = 11
                for j in range(n):
                    x = u+sg*(12+(S-12)*j/(n-1))
                    for v in (6.7, -6.7): stay(m, a.p(u, .9 if v > 0 else -.9, 125-28+2.4*j), a.p(x, v, a.zf(x)), .1)
        for u in (-277.5, -247.5, 262.5, 292.5): a.leg(u, 0, -5, a.zf(u)-2.6, (2.4, 6), (2.4, 8))

def tarch(m, a, U, zs, zc, dc, ds, v, c, step=12., brace=True, hang=True, w=1.1, zdk=0., side=True, lower=True):
    """steel truss arch: side pier U0, main piers U1 U2, side pier U3; lower chord springs at zs, crown of the lower chord zc, truss depth dc at the crown and ds over the main piers; over the side spans the upper chord runs down to the deck"""
    uc = (U[1]+U[2])/2; hs = (U[2]-U[1])/2; n = 2*int(round(hs/step)); um = np.linspace(U[1], U[2], n+1); t = (um-uc)/hs; lo = zs+(zc-zs)*(1-t*t); up = lo+dc+(ds-dc)*abs(t)**2.2; N = int(round((U[1]-U[0])/step)); q = np.linspace(0, 1, N+1); e = lambda u: a.zf(u)+zdk
    zu, zl = up[0], lo[0]; A_ = (U[1]-(U[1]-U[0])*q, zu+(e(U[0])-zu)*(1-(1-q)**1.7), zl+(e(U[0])-6.-zl)*(1-(1-q)**1.9)); B_ = (U[2]+(U[3]-U[2])*q, zu+(e(U[3])-zu)*(1-(1-q)**1.7), zl+(e(U[3])-6.-zl)*(1-(1-q)**1.9)); G = (np.r_[A_[0][:0:-1], um, B_[0][1:]], np.r_[A_[1][:0:-1], up, B_[1][1:]], np.r_[A_[2][:0:-1], lo, B_[2][1:]])
    for y in (v, -v):
        tp, bt = [np.array([a.p(u, y, z) for u, z in zip(G[0], g)]) for g in (G[1], G[2])]; S = np.tile([*a.n[len(a.n)//2], 0.], (len(tp), 1)); rib(m, tp, S, w, w*1.15, c); rib(m, bt, S, w, w*1.25, c)
        for i in range(len(tp)): m.beam(tp[i], bt[i], w*.62, c); i+1 < len(tp) and m.beam(*((tp[i], bt[i+1]) if G[0][i]+1 > uc else (bt[i], tp[i+1])), w*.6, c)
        for u, z in zip(G[0], G[2]):
            zd = a.zf(u)
            if z > zd+2: m.beam([*a.xy(u, y), z], [*a.xy(u, y), zd-.6], .28, c)
            elif z < zd-9 and abs(u-uc) < hs+1: pass
    for i, u in enumerate(G[0]):
        for z in (G[1][i], G[2][i]):
            if z > a.zf(u)+7.5 or z < a.zf(u)-3: m.beam(a.p(u, -v, z), a.p(u, v, z), w*.5, c)
        if i+1 < len(G[0]) and min(G[1][i], G[1][i+1]) > a.zf(u)+7.5: x = G[0][i+1]; m.beam(a.p(u, -v, G[1][i]), a.p(x, v, G[1][i+1]), w*.4, c); m.beam(a.p(u, v, G[1][i]), a.p(x, -v, G[1][i+1]), w*.4, c)
    return G
def bankpier(a, u, v, zt, l=6., w=5., c=CO, cap=None): [a.leg(u, y, -6, zt, (l, w), (l, w), c) for y in (v, -v)]; a.bx(u, 0, l*1.7, 2*v+w*2.4, -6, 2.6, '#aeada6')

@model('zh_hengqin2_bridge', '横琴二桥', 'Second Hengqin Bridge', ll((np.array(mid('w396524961'))+mid('w396524963'))/2), 90, [], absz=True, src='IABSE paper, Monash University bridge database, press 2015 (search summaries): steel truss arch 100 + 400 + 100 m, crown about 90 m above the water, 33.5 m wide; plan: OpenStreetMap; truss depth, springing level and colour estimated')
def hengqin2(m, s):
    o = s.o; b, c = way('w396524961', o), way('w396524963', o)[::-1]; a = Ax(m, np.array([(b[0]+c[0])/2, (b[-1]+c[-1])/2]), 0.); a.u = a.s-a.s[-1]/2; a.z = zr(a.P, o, 16, 8, cls=(1,), zmin=6); L = a.s[-1]/2; deck(a, -L, L, 16.75, 2.6, '#c9cfd2', 2, True); U = [-L+.5, -200, 200, L-.5]; tarch(m, a, U, 7., 81., 8.5, 17., 17.9, '#c4ccd1', 12.5, w=1.5)
    for u in (-200, 200): bankpier(a, u, 17.9, 6., 8, 7)
    for u in (U[0], U[3]): bankpier(a, u, 17., a.zf(u)-6., 4, 5)

@model('fs_dongping_rail_bridge', '东平水道特大桥', 'Dongping Waterway Railway Bridge', ll((np.array(mid('w338435734', 1650/6393))+mid('w736856497', 1-1650/6386))/2), 80, [], absz=True, src='China Railway Siyuan papers 2011 and 2015 (search summaries): Guiyang-Guangzhou railway, steel truss arch with double arch rib 85 + 286 + 85 m, upper rib to the side piers, lower rib on the main piers; plan: OpenStreetMap, track height of the rail layer; rise and truss depth estimated')
def dprail(m, s):
    o = s.o; b, c = way('w338435734', o), way('w736856497', o)[::-1]; b, c = along(b, 5.)[0], along(c, 5.)[0]; k = np.hypot(*b.T) < 330; i = np.array([np.argmin(np.hypot(*(c-p).T)) for p in b[k]]); a = Ax(m, (b[k]+c[i])/2, 0.); a.u = a.s-a.s[np.argmin(np.hypot(*a.P.T))]
    T = np.load(A+'/data/derived/rail_phys.npy', mmap_mode='r'); q = np.nonzero((abs(T[:, 0]-o[0]) < 500) & (abs(T[:, 1]-o[1]) < 500))[0]; T = np.array(T[q])[:, :3].astype(float); a.z = fill(np.array([np.median(T[np.hypot(*(T[:, :2]-o-p).T) < 26, 2]) if (np.hypot(*(T[:, :2]-o-p).T) < 26).any() else np.nan for p in a.P]), 6)-.7
    U = [-228, -143, 143, 228]; tarch(m, a, U, 6., 63., 7.5, 14., 7.6, '#b9c4c9', 11., w=1.2); P, n, z, u = a.sub(-228, 228); f = lambda v, h: np.c_[P+n*v, z+h]
    for v in (7.6, -7.6): strip(m, f(v-.5, -.9), f(v+.5, -.9), '#b9c4c9', 2); strip(m, f(v+.5, -.9), f(v+.5, -2.6), '#b9c4c9', 2); strip(m, f(v-.5, -2.6), f(v-.5, -.9), '#b9c4c9', 2)
    for u in U: bankpier(a, u, 7.6, 5. if abs(u) < 200 else a.zf(u)-6, 6 if abs(u) < 200 else 3.5, 5 if abs(u) < 200 else 3.5)

@model('zh_hengqin_bridge', '横琴大桥', 'Hengqin Bridge', ll((np.array(mid('w71232063', 705/1425))+mid('w138846448', 1-705/1425))/2), 78, [], q=2, absz=True, src='maigoo.com encyclopaedia (search summary): single tower, two cable planes, prestressed concrete deck, 2 x 120 m, 31 m wide, 2 m median, six lanes, 1999; OpenStreetMap tags it as suspension bridge; plan: OpenStreetMap; tower height and stay spacing estimated')
def hengqin(m, s):
    o = s.o; b, c = along(way('w71232063', o), 5.)[0], along(way('w138846448', o)[::-1], 5.)[0]; n = min(len(b), len(c)); a = Ax(m, (b[:n]+c[:n])/2, 0.); a.u = a.s-a.s[np.argmin(np.hypot(*a.P.T))]; a.z = zr(a.P, o, 15, 8, cls=(3,), zmin=6); deck(a, -120, 120, 15.5, 2.4, both=True); zt = 78.
    for v in (1, -1): a.leg(0, v*15, -6, a.zf(0)-3, (6, 4), (5, 3.4), CO, v1=v*17.6); a.leg(0, v*17.6, a.zf(0)-3, zt, (5, 3.4), (4, 2.8), '#d2d1ca', v1=v*14.6)
    for z, v in ((a.zf(0)-4.5, 17), (zt-24, 15.4), (zt-3.5, 14.6)): a.bx(0, 0, 3.4, 2*v, z-1.5, z+1.5, '#d2d1ca')
    a.bx(0, 0, 14, 42, -6, 2.6, '#aeada6')
    for sg in (-1, 1):
        for v in (1, -1):
            for j in range(14): x = sg*(14+7.8*j); stay(m, a.p(0, v*14.9, zt-26+1.7*j), a.p(x, v*14.6, a.zf(x)))
    for u in (-119, 119): [a.leg(u, v, -5, a.zf(u)-2.4, (2, 2.4), (2, 2.4)) for v in (-10, -3.4, 3.4, 10)]; a.bx(u, 0, 2.4, 25, a.zf(u)-3.8, a.zf(u)-2.4)

@model('fs_pingsheng_bridge', '平胜大桥', 'Pingsheng Bridge', ll((np.array(mid('w192901986', 1260/2236))+mid('w1268579391', 1-1260/2238))/2), 143, [], q=2, absz=True, src='structurae.net (search summary): self-anchored suspension bridge with one tower of 143.38 m, 39.64 + 5 x 40 + 30 + 350 + 30 + 29.6 m, opened 2006; plan: OpenStreetMap; three tower columns with a cable pair for each carriageway, sag, hanger spacing and the bank of the tower estimated')
def pingsheng(m, s):
    o = s.o; b, c = along(way('w192901986', o), 5.)[0], along(way('w1268579391', o)[::-1], 5.)[0]; n = min(len(b), len(c)); a = Ax(m, (b[:n]+c[:n])/2, 0.); a.u = a.s-a.s[np.argmin(np.hypot(*a.P.T))]; a.z = zr(a.P, o, 24, 8, cls=(1,), zmin=4); e = 13.2; hw = 11.4; ut = -175.; zt = 143.4; W = '#d4d6d2'
    A1 = []
    for v in (e, -e): x = Ax(m, a.P+a.n*v, 0.); x.u, x.z = a.u, a.z; deck(x, ut-269.6, ut, hw, 3.2, GIR); deck(x, ut, ut+409.6, hw, 3.2, '#dfe3e3', 2)
    for v in (-26.4, 0, 26.4): a.leg(ut, v, -6, a.zf(ut)-3, (8, 4.6), (7.4, 3.4), W); a.leg(ut, v, a.zf(ut)-3, zt, (7.4, 3.), (5.6, 2.8), W)
    for z in (a.zf(ut)-5, 78, zt-4): a.bx(ut, 0, 4.6, 53, z-2, z+2, W)
    a.bx(ut, 0, 18, 66, -6, 2.6, '#aeada6')
    for v in (25.4, 1.6, -1.6, -25.4):
        for u0, u1, sag, n_ in ((ut, ut+350, 28., 30), (ut, ut-230, 10., 1)):
            q = np.linspace(0, 1, 41); z0, z1 = zt+.6, a.zf(u1)+.8; C = np.array([a.p(u0+(u1-u0)*x, v, z0+(z1-z0)*x-4*sag*x*(1-x)) for x in q]); m.tube(C, .28, '#d8dbdb', 2, 5)
            if n_ > 1:
                for x in np.linspace(0, 1, n_)[1:-1]: h = z0+(z1-z0)*x-4*sag*x*(1-x); u = u0+(u1-u0)*x; h > a.zf(u)+1.5 and stay(m, a.p(u, v, h), a.p(u, v, a.zf(u)), .06)
    for u in [ut-269.6, *(ut-230+40*k for k in range(6)), ut+350, ut+380, ut+409.6]: [a.leg(u, v, -5, a.zf(u)-3.2, (2.4, 7), (2.4, 9)) for v in (e, -e)]

@model('gz_haixingang_bridge', '海心岗大桥', 'Haixingang Bridge', ll(np.array(way('w1333164797'))[[0, 2]].mean(0)+[-2., 80.]), 62, [], q=2, absz=True, src='Wikipedia list of Pearl River crossings (search summary): 526 m long, main span 250 m, 2004, S73 expressway; OpenStreetMap: arch; drawn as a plain tied arch with two ribs outside the carriageways, rise 1/5 and rib section estimated')
def haixingang(m, s):
    o = s.o; Q = way('w1333164797', o); a = Ax(m, np.array([(Q[0]+Q[1])/2, (Q[2]+Q[3])/2]), 0.); a.u = a.s-555.; a.z = zr(a.P, o, 20, 8, cls=(1,), zmin=6); U = [-263, -125, 125, 263]; deck(a, -263, 263, 16.6, 3., both=True); W = '#c9cfd2'; H = 48.; y = lambda u: a.zf(u)+H*(1-(u/125)**2)-.4
    for v in (17.7, -17.7):
        X = np.array([a.p(u, v, y(u)) for u in np.linspace(-125, 125, 49)]); trib(m, X, a.t[len(a.t)//2], 1.9, 4.2, .5, W); m.beam(a.p(-125, v, a.zf(-125)-1), a.p(125, v, a.zf(125)-1), 1.4, W, 2, 2.)
        for u in np.arange(-112, 113, 8.): stay(m, a.p(u, v, a.zf(u)), a.p(u, v, y(u)-2.2), .08)
    for u in (-88, -62, -36, -12, 12, 36, 62, 88): [m.tube([a.p(u, -17.7, y(u)+e), a.p(u, 17.7, y(u)+e)], .42, W, 2, 5) for e in (1.9, -1.9)]
    for u in U: bankpier(a, u, 15. if abs(u) < 200 else 9., a.zf(u)-3., 4.5, 5 if abs(u) < 200 else 4)

# ---- small arch bridges: one parametric form along the mapped outline ------------------------------------------------------------
def small(slug, zh, en, w, rise=None, foot=False, zg=None):
    @model(slug, zh, en, ll(way(w).mean(0)), 0, [], q=2, absz=True, src='OpenStreetMap: line, outline and arch type; plain deck arch, rise and level estimated')
    def f(m, s):
        from cableways import dem
        o = s.o; Q = way(w, o); r = shapely.minimum_rotated_rectangle(Polygon(Q)) if len(Q) > 3 and np.hypot(*(Q[0]-Q[-1])) < 1 else None
        if r is not None: c = np.array(r.exterior.coords)[:4]; e = [np.hypot(*(c[1]-c[0])), np.hypot(*(c[2]-c[1]))]; c = c if e[0] < e[1] else np.roll(c, -1, 0); A0, B0, W = (c[0]+c[1])/2, (c[2]+c[3])/2, min(e)
        else: A0, B0, W = Q[0], Q[-1], 3.6
        a = Ax(m, np.array([A0, B0]), 0.); a.P, a.s = along(np.array([A0, B0]), 1.5); a.t, a.n = dirs(a.P); a.u = a.s; L = a.u[-1]; q = np.linspace(-1, 1, len(a.u)); ze = dem(np.array([A0, B0])+o)
        try: z = fill(ribz(a.P, o, max(4, W/2)), 3)-.1
        except Exception: z = np.linspace(ze[0], ze[1], len(q))+.4
        if foot: z = np.linspace(ze[0], ze[1], len(q))+.3+min(3.2, .09*L)*(1-q*q)
        hw = W/2; P, n = a.P, a.n; g = lambda v, h: np.c_[P+n*v, z+h]; lo = np.minimum(-.7, -(min(z.min()-ze.min()+1.5, .16*L)+.7)*np.abs(q)**2.2); top = '#b7b3a9' if foot else ROAD; strip(m, g(-hw, 0), g(hw, 0), top)
        strip(m, np.c_[P+n*hw, z+lo], np.c_[P-n*hw, z+lo], shade(GIR, .85)); strip(m, g(hw, 0), np.c_[P+n*hw, z+lo], GIR); strip(m, np.c_[P-n*hw, z+lo], g(-hw, 0), GIR)
        for sg in (1, -1):
            i, j, k, l = g(sg*hw, 0), g(sg*hw, 1.05), g(sg*(hw-.25), 1.05), g(sg*(hw-.25), 0)
            for x, y in ((i, j), (j, k), (k, l)): strip(m, *((y, x) if sg > 0 else (x, y)), RAIL)
        if not foot and W > 9: lanes(m, lambda v, h: np.c_[P+n*v, z+h], len(P)-1, hw, 1.8, both=W > 16)
for q in (('sz_bantian_bridge', '坂田桥', 'Bantian Bridge', 'w700339996'), ('sz_xinzhou_mouth_bridge', '新洲河南桥', 'Bridge at the mouth of the Xinzhou River', 'w1044172849'), ('sz_xinzhou_river_bridge', '新洲河桥', 'Xinzhou River Bridge', 'w687538013'), ('hk_fo_tan_arch_bridge', '拱橋', 'Arch bridge, Sha Tin', 'w1216657470')): small(*q)
small('sz_bay_park_n_footbridge', '深圳湾公园拱桥', 'Shenzhen Bay Park Arch Footbridge', 'w440551643', foot=True)
