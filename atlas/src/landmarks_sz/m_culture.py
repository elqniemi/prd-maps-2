"""Stadia, museums, cultural buildings, theme park."""
from tw import *
from reg import reg
from m_transport import axes
def crystal(m, rings, cols, edge=None, w=.5, jit=.09, close=None):
    """rings: list of [n,3], alternate rings shifted by half a bay -> folded triangular facets"""
    n = len(rings[0]); r = m.rng
    for k in range(len(rings)-1):
        X, Y = rings[k], rings[k+1]; V = np.vstack([X, Y]); i = np.arange(n); j = (i+1) % n
        T = np.vstack([np.stack([i, j, n+i], 1), np.stack([j, n+j, n+i], 1)]) if k % 2 == 0 else np.vstack([np.stack([i, n+j, n+i], 1), np.stack([i, j, n+j], 1)])
        c = np.array(rgb(cols[k]), float)[None]*(1+r.uniform(-jit, jit, (len(T), 1))); m.facets(V, T, c, GLASS)
        if k >= len(rings)-4: m.add(V, T[:, ::-1], c*.85, MATTE)
        if edge:
            for a, b in {tuple(sorted(e)) for t in T for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}: m.beam(V[a], V[b], w, w, edge)
def pitch(m, a=0, L=105, W=68, z=1.2, cx=0, cy=0):
    m.poly(ellipse(92, 50, 56, cx, cy, a, 3), z-.1, '#b5533f'); m.poly(ellipse(80, 39, 56, cx, cy, a, 3), z, '#5f9a49', FOLIAGE)
    for i in range(10): m.poly(rect(L/10, W, *(np.array([cx, cy])+rot([(i-4.5)*L/10, 0], a)), a), z+.12, '#6aa852' if i % 2 else '#5b9345', FOLIAGE)
def bowl(m, ro, ri, z0, z1, tiers=5, cols=('#cfd3d2', '#7fa7b8')):
    n = len(ro); K = np.linspace(0, 1, tiers*2+1); m.loft([ro+(ri-ro)*k for k in K], [z1+(z0-z1)*k for k in K], np.array([rgb(cols[i % 2]) for i in range(len(K)-1)], float), MATTE, flip=False)

@reg('sz_universiade', '大运中心体育场', 'Universiade Center Stadium (gmp)', 'cee17877', 53, 1, ['gmp Architekten', 'OSM footprint'], 'gmp project data (53 m; not re-verified)', 'Crystal-like folded polycarbonate facets.', 5)
def uni(m, c):
    g = c.fp('cee1'); o = cen(Polygon(ring_of(g))); R0 = np.hypot(*(ring_of(g)-o).T).max(); hole = np.array(g.interiors[0].coords)[:-1] if g.interiors else ellipse(60, 85, 40); N = 20; th = lambda k: 2*np.pi*(np.arange(N)+k)/N+np.pi/2
    rad = lambda t, ring: np.array([shapely.LineString([o, o+400*np.array([np.cos(a), np.sin(a)])]).intersection(shapely.LinearRing(ring)).distance(Point(o)) for a in t]); outer = Polygon(ring_of(g)).exterior.coords
    P = lambda t, r, z: np.column_stack([o[0]+r*np.cos(t), o[1]+r*np.sin(t), np.full(N, z)]); t0, t1 = th(0), th(.5); r0, r1 = rad(t0, outer), rad(t1, outer); h0, h1 = rad(t0, hole), rad(t1, hole)
    crystal(m, [P(t0, np.minimum(r0, r1)*.965, 0), P(t1, np.maximum(r0, r1), 20), P(t0, np.minimum(r0, r1)*.985, 42), P(t1, r1*.80, 53), P(t0, h0*1.16, 47), P(t1, h1, 45)], ['#86aab4', '#a9cbd2', '#c3dde0', '#d3e6e7', '#dbeaea'], '#f3f6f5', .8)
    it = resample(hole, 48); io = o+(it-o)*1.55; m.loft([o+(it-o)*1.02, o+(it-o)*1.02], [40, 45], '#e9efee', METAL, flip=True); bowl(m, io, o+(it-o)*1.0, 3, 34); L = obb(Polygon(hole)); m.poly(Polygon(hole), .6, '#c6c2b4'); pitch(m, L[4], 105, 66, 1.6, *o)

@reg('sz_universiade_arena', '大运中心体育馆', 'Universiade Center Arena (gmp)', '48ac4be8', 40, 2, ['gmp Architekten', 'OSM footprint'], 'estimated', '', 4)
def uarena(m, c):
    g = c.fp('48ac'); R = max(np.ptp(ring_of(g), axis=0))/2; o = cen(g); N = 18; P = lambda k, r, z: np.column_stack([o[0]+r*np.cos(2*np.pi*(np.arange(N)+k)/N), o[1]+r*np.sin(2*np.pi*(np.arange(N)+k)/N), np.full(N, z)])
    crystal(m, [P(0, R*.93, 0), P(.5, R, 14), P(0, R*.95, 30), P(.5, R*.72, 38), P(0, R*.42, 40)], ['#86aab4', '#a9cbd2', '#c6dfe1', '#d6e7e7'], '#f3f6f5', .7); m.poly(Polygon(P(0, R*.42, 40)[:, :2]), 40, '#cfe0e2', GLASS); m.poly(Polygon(P(0, R*.16, 40)[:, :2]), 40.2, '#8fb0bb', GLASS)

@reg('sz_universiade_pool', '大运中心游泳馆', 'Universiade Center Aquatics Hall (gmp)', '67b47901', 30, 2, ['gmp Architekten', 'OSM footprint'], 'estimated', '', 4)
def upool(m, c):
    g = c.fp('67b4'); cx, cy, L, W, a = obb(g); n = 9; Q = lambda u, v: np.array([cx, cy])+rot([u*L, v*W], a); r = m.rng
    def tri(p, q, s, col): V = np.array([p, q, s]); f = [[0, 1, 2]]; nz = np.cross(V[1]-V[0], V[2]-V[0]); out = V.mean(0)-[cx, cy, 8]; f = f if (nz[2] > 0 if V[:, 2].min() > 22 else nz@out > 0) else [[0, 2, 1]]; m.add(V, f, np.array([rgb(col)], float)*(1+r.uniform(-.09, .09)), GLASS); [m.beam(V[i], V[(i+1) % 3], .55, .55, '#f3f6f5') for i in range(3)]
    for i in range(n):
        u0, u1 = -.5+i/n, -.5+(i+1)/n; um = (u0+u1)/2; A = lambda u, v, z: np.r_[Q(u, v), z]
        for s in (-1, 1):
            tri(A(u0, .46*s, 0), A(u1, .46*s, 0), A(um, .5*s, 12), '#86aab4'); tri(A(u0, .46*s, 0), A(um, .5*s, 12), A(u0, .44*s, 23), '#a5c8d0'); tri(A(u1, .46*s, 0), A(um, .5*s, 12), A(u1, .44*s, 23), '#a9cbd2'); tri(A(u0, .44*s, 23), A(u1, .44*s, 23), A(um, .5*s, 12), '#bcd8dc'); tri(A(u0, .44*s, 23), A(u1, .44*s, 23), A(um, .0, 30), '#cfe3e4')
        tri(A(u0, .44, 23), A(u0, -.44, 23), A(um, 0, 30), '#d8e8e8'); tri(A(u1, .44, 23), A(u1, -.44, 23), A(um, 0, 30), '#cadfe1')
    for s in (-.5, .5): A = lambda v, z, s=s: np.r_[Q(s, v), z]; tri(A(-.46, 0), A(.46, 0), A(0, 20), '#92b5be'); tri(A(-.46, 0), A(0, 20), A(-.44, 23), '#a5c8d0'); tri(A(.46, 0), A(0, 20), A(.44, 23), '#a5c8d0'); tri(A(-.44, 23), A(.44, 23), A(0, 20), '#bcd8dc')

@reg('sz_baoan_stadium', '宝安体育场', "Bao'an Stadium \"bamboo forest\" (gmp)", 'd4215618', 55, 1, ['OSM', 'gmp Architekten'], 'OSM', '', 4)
def bst(m, c):
    g = c.fp('d421'); o = cen(Polygon(ring_of(g))); R = np.ptp(ring_of(g), axis=0).mean()/2; r = np.sqrt(np.array(Polygon(g.interiors[0]).area)/np.pi) if g.interiors else R*.53; N = 72; t = 2*np.pi*np.arange(N)/N; w = np.where(np.arange(N) % 2, 1., 0.)
    ring = lambda q: np.column_stack([o[0]+q*np.cos(t), o[1]+q*np.sin(t)]); K = np.linspace(0, 1, 6); m.grid(np.array([np.column_stack([ring(R+(r-R)*k), 47+4*np.sin(k*np.pi*.9)+w*4*(1-k*.4)]) for k in K]), '#eff1ee', MATTE, closed=True, double=True); m.loft([ring(r), ring(r)], [47, 49.5], '#dfe3e2', METAL); m.loft([ring(r), ring(r)], [47, 49.5], '#dfe3e2', METAL, flip=True)
    q = 48; e = lambda k, x=1.: ellipse(k*x, k, q, *o); bowl(m, e(R*.86), e(r*.80, 1.12), 3, 36, 6, ('#d6d8d2', '#8dae78')); m.loft([e(R*.86), e(R*.86)], [4, 36], '#c8ccc6', MATTE); m.loft([e(R*1.0), e(R*.98)], [0, 6], '#c9c6ba', MATTE); m.poly(Polygon(e(R*.98)).difference(Polygon(e(R*.85))), 6, '#d2cfc3')
    for i in range(190): a = m.rng.uniform(0, 2*np.pi); k = m.rng.uniform(.89, .985)*R; p = o+k*np.array([np.cos(a), np.sin(a)]); d = m.rng.uniform(-3.5, 3.5, 2); m.tube([[*p, 5], [*(p+d), 47]], .55, ['#6f9a4c', '#86ad5c', '#5a8743'][i % 3], METAL, 5, cap=False)
    m.poly(Polygon(e(r*.95, 1.1)), .8, '#b5533f'); pitch(m, 90, 105, 66, 1.5, *o)

@reg('sz_science_museum', '深圳科学技术馆（光明）', 'Shenzhen Science & Technology Museum (ZHA)', '3e5b5d38', 45, 2, ['Zaha Hadid Architects', 'OSM footprint (unnamed)'], 'estimated from the 38 m atrium', 'Unnamed OSM footprint assigned by shape and position (rounded head to the city, terraces to the park).', 4)
def scim(m, c):
    g = c.fp('3e5b'); r = resample(smooth(ring_of(g), 2), 110); cx, cy, L, W, a = obb(g); a = a if np.cos(np.radians(a)) > 0 else a+180; o = np.array([cx, cy]); q = rot(r-o, -a); z = 0; f = 7; n = 6; H = 45
    back = [0, .05, .11, .19, .29, .41]; zz, RR = [], []
    def ring(k, bul): u = q.copy(); u = u*[1, 1]+0; u[:, 0] = np.maximum(u[:, 0], -L/2+back[k]*L); s = 1+bul; u = u*[1+bul*.35, s]; return rot(u, a)+o
    prof = [(0, -.10), (.35, -.02), (.7, .02), (1, .03)]
    for k in range(n):
        z0, z1 = H*k/n, H*(k+1)/n; b = [-.13, -.05, .0, .02, -.02, -.11][k]; b2 = [-.05, .0, .02, -.02, -.11, -.27][k]
        for t0, t1, col, mat in ((0, .34, None, GLASS), (.34, 1, 1, METAL)):
            A, B = ring(k, b+(b2-b)*t0), ring(k, b+(b2-b)*t1); um = q[:, 0]/L+.5; mixc = np.clip(um, 0, 1)[:, None]; c1 = np.array(rgb('#c9d0d6'), float)*(1-mixc)+np.array(rgb('#54739f'), float)*mixc; cc = c1 if col else np.tile(np.array(rgb('#7391a3'), float), (len(q), 1)); m.loft([A, B], [z0+(z1-z0)*t0, z0+(z1-z0)*t1], cc[None], mat)
        T = Polygon(ring(k, b2)).buffer(0); m.poly(T, z1, '#c3c9ca' if k < n-1 else '#a9b9cb', METAL if k == n-1 else MATTE)
        if k < n-1: m.poly(T.difference(Polygon(ring(k+1, b2)).buffer(1)), z1+.1, '#cfcabd')
    top = Polygon(ring(n-1, -.27)); D = edge_dist(top); field(m, top, lambda x, y: H+4*(1-(1-np.clip(D(x, y)/25, 0, 1))**2), 5, '#8199b8', ang=a, colf=lambda x, y, i, j, col, mm: ((lambda k: (np.where(k[:, None], np.array(rgb('#a9c4d0'), float), col), np.where(k, GLASS, mm)))((np.floor(j+1e-6) % 4 == 0) & (D(x, y) > 9))))

@reg('sz_natural_history', '深圳自然博物馆', 'Shenzhen Natural History Museum (B+H / 3XN / Zhubo)', 'd3f0e309', 38, 2, ['OSM footprint (5 levels, meander outline)', '3XN / gooood'], 'estimated (5 storeys)', 'Opened 28 Jul 2026.', 4)
def nathist(m, c):
    g = c.fp('d3f0').buffer(0); D = edge_dist(g); x0, y0, x1, y1 = g.bounds; zf = lambda x, y: np.interp((np.asarray(x)-x0)/(x1-x0), [0, .12, .32, .5, .68, .85, 1], [9, 26, 36, 27, 33, 22, 11])+1.6*np.clip(D(x, y)/12, 0, 1)
    st = F('#6f8894', '#d9d0bf', fh=4.2, sp=.66, jit=.04, gm=GLASS, sm=MATTE)
    for k, (d, zk) in enumerate(((0, 1), )): r = ring_of(g); slopewall(m, r, 0, zf, st)
    def colf(x, y, i, j, col, mm):
        d = D(x, y); p = abs(d-13) < 3.2; e = d < 4.5; s = d > 24; col = col.copy(); col[p] = rgb('#e2d9c6'); col[e] = rgb('#cfc5b2'); col[s] = np.array(rgb('#6f9a56')); mm = mm.copy(); mm[p | e] = MATTE; return col, mm
    field(m, g, zf, 5, '#8bae6c', FOLIAGE, colf=colf, jit=.08, off=(4.6, 9.8, 16.2)); r = ring_of(g.buffer(1.2)); m.poly(g.buffer(6), .3, '#d3cab8')

@reg('sz_qianhai_museum', '前海博物馆', 'Qianhai Museum (He Jingtang)', 'd921d712', 68, 0, ['ourchinastory.com 17537', 'OSM'], 'press (68 m, 7 storeys)', 'Opened 30 Oct 2026; tiered eaves cantilevering outwards.', 4)
def qhm(m, c):
    r = ring_of(c.fp('d921')); o = cen(r); R = lambda k: (r-o)*k+o; w = '#ece8dc'; T = [(0, 14, .60, .74), (18, 28, .70, .84), (32, 42, .78, .93), (46, 57, .86, 1.0)]
    for z0, z1, k, e in T:
        m.wall(R(k), z0, z1, F('#86a5b3', '#d6d0c0', fh=5, sp=.22)); m.fins(R(k), z0, z1, 5, .7, 1.2, '#ddd6c5'); m.loft([R(k), R(e), R(e)], [z1, z1+2.6, z1+4], np.array([rgb('#c9bfa9'), rgb(w)], float), MATTE); m.poly(R(e), z1+4, '#d9d4c5')
    m.wall(R(.9), 61, 64, ('#8fb0bd', GLASS)); q = Polygon(R(1.0)); m.poly(q, 64, w); m.poly(R(.96), 64.1, '#cfc9b9'); m.poly(R(.62), 64.2, '#7fa565', FOLIAGE); m.poly(R(.3), 64.4, '#a7c5d2', GLASS)
    for i in range(8): a, b = R(.94)[i], R(.66)[i]; m.beam([*a, 64.6], [*b, 64.6], 1.2, 1.2, w)
    m.prism(R(.34), 64, 68, ('#a7c5d2', GLASS), '#b9d2dc', rm=GLASS)

@reg('sz_art_museum_new', '深圳美术馆（新馆）·深圳图书馆北馆', 'Shenzhen Art Museum & Library North (KSP Engel)', '41c57d16', 42, 2, ['KSP Engel', 'OSM footprints'], 'estimated', 'Large common cantilevered roof over two stone volumes.', 4)
def artlib(m, c):
    A, B = c.fp('41c5'), c.fp('ad12'); f = F('#7f98a3', '#d5c7ab', fh=5.5, sp=.52, fin=3.2, fw=1.1, fd=.8, fc='#d9ccb2')
    for g, h, k in ((A, 34, 1), (B, 30, 0)):
        x, y, L, W, a = obb(g); m.prism(rect(L-26, W-26, x, y, a), 0, h, f, '#ccc'); m.prism(g, h, h+6, F('#d9ccb2', '#cfc0a2', fh=2, sp=.4, gm=MATTE, sm=MATTE), '#dfd6c3', 1, bottom=True)
        for i in range(12):
            for j in range(7):
                p = np.array([x, y])+rot([((i+.5)/12-.5)*(L-16), ((j+.5)/7-.5)*(W-16)], a); m.poly(ellipse(5.2, 2.0, 8, *p, a+(28 if (i+j) % 2 else -28)), h+6.15, '#8fb2c0', GLASS)

@reg('sz_dafen', '大芬美术馆', 'Dafen Art Museum (Urbanus)', 'c7722fa6', 20, 2, ['Urbanus', 'OSM footprint'], 'estimated', '', 3)
def dafen(m, c):
    g = c.fp('c772'); r = ring_of(g); m.prism(g, 0, 17, ('#b9b5aa', MATTE), '#c9c5b8', 1); n = len(r); P = ['#a59e90', '#cfc9bb', '#8d9a9f', '#d9d3c4', '#7e8a8e', '#c4b79c']
    for i in range(n):
        a, b = r[i], r[(i+1) % n]; L = np.hypot(*(b-a)); u = (b-a)/L; nn = np.array([u[1], -u[0]]); k = max(2, int(L/7))
        for j in range(k):
            for z0, z1 in ((1.5, 5), (6, 9.5), (10.5, 15)):
                s0 = (j+m.rng.uniform(.05, .2))/k*L; s1 = (j+m.rng.uniform(.7, .95))/k*L; q = np.array([a+u*s0+nn*.4, a+u*s1+nn*.4]); m.add([[*q[0], z0], [*q[1], z0], [*q[1], z1], [*q[0], z1]], [[0, 1, 2], [0, 2, 3]], P[m.rng.integers(6)], MATTE if m.rng.random() > .35 else GLASS)
    i = inset(g, 9); m.prism(i.intersection(Polygon(rect(30, 22, *cen(g)))), 17, 20, ('#93b2bd', GLASS), '#bcd0d6', rm=GLASS); m.plant(i, 17, 5, 2.5, '#d6d1c4')

@reg('sz_vanke_center', '万科中心（水平摩天楼）', 'Vanke Center "Horizontal Skyscraper" (Steven Holl)', 'cef0acf0', 35, 2, ['Steven Holl Architects', 'OSM footprint (7 levels)'], 'height limit 35 m (literature)', 'Slab floats up to 15 m above a tropical garden.', 4)
def vanke(m, c):
    g = c.fp('cef0'); m.prism(g, 13, 35, F('#7a97a4', '#e8e7e1', fh=4.4, sp=.4, fin=2.6, fw=.35, fd=.6, fc='#efeee9'), '#9fae90', 1.2, bottom=True); m.poly(g, 12.9, '#d98f3c', MATTE, up=False); q = inset(g, 5); m.poly(q, 35.2, '#4e6277', GLASS); x, y, L, W, a = obb(g); P = [q for q in (g.centroid,)]; D = g.buffer(-9); pts = []
    for s in np.linspace(0, 1, 60):
        p = np.array(D.exterior.interpolate(s, True).coords[0]) if D.geom_type == 'Polygon' else None
        if p is not None and all(np.hypot(*(p-t)) > 48 for t in pts): pts.append(p)
    for p in pts: m.box(*p, 0, 13, 11, 11, a, ('#a9c0c9', GLASS), '#ccc')
    m.poly(Polygon(ring_of(g)).convex_hull.buffer(-8).difference(g), .3, '#7fa864', FOLIAGE)

@reg('sz_wow_eiffel', '世界之窗埃菲尔铁塔', 'Window of the World - Eiffel Tower replica', 'd0289639', 108, 0, ['Window of the World (1:3 replica, 108 m)', 'OSM footprint (tag 170 m not followed)'], 'operator: 1:3 scale, 108 m', '', 5)
def eiffel(m, c):
    g = c.fp('d028'); x, y, L, W, a = obb(g); a += 0; st = '#7d6a58'; H = 108; Z = np.array([0, 8, 16, 19, 27, 36, 39, 50, 62, 74, 86, 93]); w = np.interp(Z, [0, 8, 16, 27, 38, 50, 62, 74, 86, 93], [20, 16, 13, 9.6, 7.0, 5.0, 3.7, 2.7, 1.9, 1.5]); lw = np.interp(Z, [0, 16, 36, 93], [8, 6, 4.4, 1.5])
    def leg(sx, sy, i): cx, cy = sx*(w[i]-lw[i]/2), sy*(w[i]-lw[i]/2); return [np.r_[rot([cx+u*lw[i]/2, cy+v*lw[i]/2], a)+[x, y], Z[i]] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(len(Z)-1):
        if Z[i] < 39:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    A, B = leg(sx, sy, i), leg(sx, sy, i+1)
                    for k in range(4): m.beam(A[k], B[k], .7, .7, st); m.beam(A[k], B[(k+1) % 4], .35, .35, st); m.beam(A[(k+1) % 4], B[k], .35, .35, st); m.beam(B[k], B[(k+1) % 4], .35, .35, st)
        else:
            q = lambda i: [np.r_[rot([u*w[i], v*w[i]], a)+[x, y], Z[i]] for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; A, B = q(i), q(i+1)
            for k in range(4): m.beam(A[k], B[k], .75, .75, st); m.beam(A[k], B[(k+1) % 4], .4, .4, st); m.beam(A[(k+1) % 4], B[k], .4, .4, st); m.beam(B[k], B[(k+1) % 4], .5, .5, st)
    for z0, z1, s in ((16, 19, 29), (36, 38.5, 16.5), (92, 95, 5)): m.box(x, y, z0, z1, s, s, a, F('#5d5148', '#8a7664', fh=1.5, sp=.5, gm=MATTE), '#93806e', bottom=True)
    for s in range(4):                                                      # arches between the legs
        T = np.linspace(0, np.pi, 11); P = np.column_stack([12.2*np.cos(T), np.full(11, -17.)+4.5*np.sin(T), 3+12.5*np.sin(T)]); P[:, :2] = rot(P[:, :2], a+90*s)+[x, y]; m.tube(P, .45, st, METAL, 4, cap=False)
    m.revolve([(2, 95), (1.6, 98), (.5, 100), (.25, 108)], st, METAL, 8, x, y)
    for p, h in (('b6cbb78b', 13), ('b19df740', 12), ('cb1f90d7', 8)):
        r = ring_of(c.fp(p)); q = obb(c.fp(p)); m.cone(rect(q[2], q[3], q[0], q[1], q[4]), 0, (q[0], q[1], h), '#c9ad7a')
    q = obb(c.fp('74d3b610')); s = M()
    for u in (-1, 1): s.box(u*(q[2]/2-2.6), 0, 0, 12, 5.2, q[3]-1, 0, ('#d8cfba', MATTE), '#d8cfba')
    s.box(0, 0, 9.5, 16.5, q[2]-.2, q[3]-1, 0, ('#ddd4bf', MATTE), '#e2dac8', .6, bottom=True); m.join(s, q[0], q[1], 0, q[4])
