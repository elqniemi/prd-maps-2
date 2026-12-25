"""Generic high-rise helper used by the secondary towers."""
from kit import *
def cen(r): return np.array(Polygon(r).centroid.coords[0]) if isinstance(r, np.ndarray) else np.array(r.centroid.coords[0])
def tower(m, g, h, f, z0=0, crown=5, prof=None, zex=(), roof='#9aa3a5', plant=2, core=None, over=None, corner=0, slope=None, seed=1, open_=True, lob=True):
    """g polygon/ring · h total height incl. crown parapet · prof [(z,k)] plan scale · slope (angle deg, drop m) slanted top · core (frac,height) lift overrun"""
    r = ring_of(g) if not isinstance(g, np.ndarray) else ccw(g); o = cen(r)
    if corner: r = ring_of(Polygon(r).buffer(-corner, join_style=2).buffer(corner, quad_segs=3))
    pz, pk = zip(*prof) if prof else ((0, 1), (1, 1)); rf = lambda z: (r-o)*np.interp(z, pz, pk)+o; ex = tuple(zex)+tuple(pz)
    zt = h-crown; fin = isinstance(f, F) and f.fin and not slope; m.wall(rf, z0, zt, f.but(fin=0) if fin else f, ex, over)
    if fin: m.fins(rf, z0, h, f.fin, f.fw, f.fd, f.fc, f.fm, ex+(zt,))
    c = f.s if isinstance(f, F) else f[0]; R = rf(zt); T = rf(h)
    if not slope: m.tw.append((rf, h, zt, ex, crown))
    if slope:
        a, dr = slope; d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]); t = (R-o)@d; t = (t-t.min())/np.ptp(t); zz = zt+(crown)*(1-t); m.loft([R, R], [np.full(len(R), zt), zz], f.g if isinstance(f, F) else c, f.gm if isinstance(f, F) else METAL)
        tt = (R-o)@d; lo, sp = tt.min(), np.ptp(tt); m.poly(Polygon(R), lambda x, y: zt+crown*(1-(((x-o[0])*d[0]+(y-o[1])*d[1])-lo)/sp), shade(c, .9), METAL)
        return rf
    if crown > .2:
        q = Polygon(T).buffer(-.6, join_style=2); m.loft([R, T], [zt, h], mix(f.g, f.s, .45) if isinstance(f, F) else c, GLASS); m.ledge(T, h-1, h, .15, c); m.poly(Polygon(T).difference(q), h, c, METAL)
        for u in getattr(q, 'geoms', [q]): v = ring_of(u); m.loft([v, v], [zt, h], shade(c, .8), METAL, flip=True)
    m.poly(Polygon(R), zt, roof)
    if lob and z0 == 0 and h > 60: m.lobby(rf(0) if not over else rf(0), 8.4 if h > 110 else 6.3, frame=mix(c, '#e6e8e5', .6))
    G = Polygon(R); q_ = obb(G)
    if h > 120 and crown >= 3 and q_[3] > 18: m.bmu(*(np.array(q_[:2])+rot([q_[2]*.1, q_[3]*.36], q_[4])), zt, q_[4], min(11, q_[2]*.3))
    if core: k = core[0]; m.prism(Polygon((R-o)*k+o), zt, zt+core[1], (shade(c, .92), MATTE), shade(roof, 1.05), .4); m.plant(Polygon((R-o)*k+o), zt+core[1], 0, 3, seed=seed); m.plant(Polygon(R).difference(Polygon((R-o)*k+o).buffer(1)), zt, 0, 3.4, seed=seed+3)
    elif plant: m.plant(Polygon(R), zt, plant, min(4.2, max(1.6, crown*.62)), seed=seed)
    return rf
def podium(m, g, h, f=None, roof='#bdbfba', par=1.2, plant=3, green=False, seed=2):
    f = f or F('#8ba1ad', '#d2d2cc', fh=5.5, sp=.4, fin=8, fw=.9, fd=.5)
    g = g if not isinstance(g, np.ndarray) else Polygon(g); m.prism(g, 0, h, f, '#8aa673' if green else roof, par, rm=FOLIAGE if green else MATTE)
    for q in getattr(g, 'geoms', [g]):
        m.plant(q, h, plant, 4, seed=seed); q = q.buffer(0)
        if h > 12 and q.geom_type == 'Polygon': shop(m, ring_of(q))
def shop(m, r, h=4.6):
    """retail street front: glazing, pilasters, fascia band and awning lip"""
    m.street = True; q = ring_of(Polygon(r).buffer(.12, join_style=2, mitre_limit=2.5)); m.loft([q, q], [0, h], '#566871', GLASS); m.fins(q, 0, h, 2., .12, .1, '#c9cdca', METAL, minedge=2, cap=False); m.fins(q, 0, h+1.3, 8, .8, .4, '#d9d7cf', MATTE, minedge=5); m.ledge(q, h, h+1.3, .25, '#e2e0d8', MATTE); m.ledge(q, h-.15, h, 1.5, '#cfd3d1')
# reusable façades
BLUE = lambda **k: F('#6f93ad', '#b9c6cd', **{**dict(fh=8.4, sp=.2, jit=.09), **k})
SILV = lambda **k: F('#8ea6b4', '#d3d8d9', **{**dict(fh=8.4, sp=.3, jit=.07), **k})
DARK = lambda **k: F('#526b7b', '#7d8a90', **{**dict(fh=8.4, sp=.22, jit=.1), **k})
GREEN = lambda **k: F('#6d9a94', '#c3d0cb', **{**dict(fh=8.4, sp=.25, jit=.07), **k})
BRNZ = lambda **k: F('#7b7f80', '#b59f85', **{**dict(fh=8.4, sp=.3, jit=.07), **k})
WHITE = lambda **k: F('#7f95a1', '#e4e3dd', **{**dict(fh=7.5, sp=.42, jit=.06), **k})
