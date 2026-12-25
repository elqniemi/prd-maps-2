"""Futian CBD icons"""
from kit import *
from reg import reg
CT = 'CTBUH Skyscraper Center'
STEEL, STONE, WHITE = '#c9cdcf', '#d6d2c8', '#e6e6e2'

@reg('sz_pingan', '平安金融中心', 'Ping An Finance Centre', '825c9559', 599.1, 0, [CT, 'KPF', 'OSM building parts'], 'CTBUH', rate=5)
def pingan(m, c):
    I = np.interp
    def ring(z):
        b = I(z, [0, 60, 120, 467, 557, 590, 591], [37.9, 34, 31.2, 30.2, 21.6, 7.2, 6.4]); k = I(z, [0, 407, 467, 557, 590, 591], [31.2, 29.2, 27.4, 20.4, 6.2, 5.6])
        w = I(z, [0, 120, 467, 557, 590, 591], [20.4, 17.2, 16.6, 12.6, 4.2, 3.8]); o = I(z, [0, 407, 467, 557, 590, 591], [22.2, 21.4, 19.6, 14.4, 5, 4.6]); p = k-1.6
        q = [(b, -w), (b, w), (k, w+.6), (k, o), (p, o+.2), (o+.2, p), (o, k), (w+.6, k)]; r = []
        for i in range(4): r += [tuple(rot(np.array(x, float), 90*i)) for x in q]
        return np.array(r)
    zex = [30, 60, 120, 200, 300, 407, 467, 500, 530, 557, 575, 590]; g = F('#7d9bb0', '#aebbc2', fh=8.6, sp=.2, jit=.09, mech=[(118, 122), (200, 206), (292, 298), (384, 390), (466, 472)], mc='#66737b')
    solid = {}
    for i in range(4): solid.update({i*8+1: (STEEL, METAL), i*8+2: (STONE, MATTE), i*8+3: (STEEL, METAL), i*8+5: (STEEL, METAL), i*8+6: (STONE, MATTE), i*8+7: (STEEL, METAL)})
    m.wall(ring, 0, 591, g, zex, over=solid); m.cone(ring(591), 591, (0, 0, 599.1), '#dfe3e5', METAL)
    B = [i*8 for i in range(4)]; m.fins(ring, 12, 588, 4.3, .55, .75, '#d9dcdd', METAL, zex, edges=B, dtop=.35)
    m.fins(ring, 6, 560, 3.2, 1.0, 1.0, '#e3e0d8', MATTE, zex, edges=[i*8+j for i in range(4) for j in (2, 6)], dtop=.5)
    m.fins(ring, 12, 545, 3.5, .5, .5, '#cfd4d6', METAL, [120, 407, 467], edges=[i*8+4 for i in range(4)])
    # chevrons linking the paired mega columns at the base bay + mechanical floors
    for i in range(4):
        for z in (40,):
            r = ring(z); a, b = r[i*8], r[i*8+1]; mid = (a+b)/2; n = mid/np.hypot(*mid)
            for e in (a, b): m.beam([*(e+n*.9), z+16], [*(mid+n*.9), z-3], 1.4, 1.0, '#dfe2e3')
    pod = c.fp('92febe09').union(c.fp('e9beb9a7')).buffer(.2); m.prism(pod, 0, 52, F('#8fa7b5', '#d5d3cc', fh=10.4, sp=.35, fin=9, fw=1.2, fd=.8, fc=STONE), '#c3c5c2', 2); m.plant(pod, 52, 5, 5)

@reg('sz_pingan_south', '平安金融中心南塔', 'Ping An Finance Centre South Tower', 'f915213b', 286, 1, [CT, 'OSM building parts'], 'OSM/CTBUH', rate=4)
def pa_s(m, c):
    cx, cy, L, W, a = obb(c.fp('f915213b')); h = 24.6
    P = c.fp('945ce54a'); m.prism(P.buffer(0), 0, 55, F('#8fa7b5', '#d5d3cc', fh=10.4, sp=.35, fin=9, fw=1.2, fd=.8, fc=STONE), '#c3c5c2', 1.5)
    def ring(z):
        k = np.interp(z, [0, 210, 286], [1, 1, .84]); e = h*k; w = e*.5; n = 1.6
        q = [(e, -w), (e, w), (e-n, w), (e-n, e-n), (w, e-n), (w, e)]; r = []
        for i in range(4): r += [tuple(rot(np.array(x, float), 90*i+a)) for x in q]
        return np.array(r)+[cx, cy]
    m.wall(ring, 0, 280, F('#7f9db1', '#c4cacc', fh=8.4, sp=.24, jit=.08, mech=[(96, 101), (188, 193)]), [55, 210]); m.fins(ring, 55, 286, 4., .6, .8, '#dcdedd', METAL, [210], edges=[i*6 for i in range(4)])
    m.fins(ring, 55, 280, 5., 1.1, .6, STONE, MATTE, [210], edges=[i*6+k for i in range(4) for k in (2, 3)]); m.poly(ring(280), 280, '#9aa2a4'); m.loft([ring(280), ring(286)], [280, 286], STEEL, METAL); m.loft([ring(280), ring(286)], [280, 286], '#8d9699', METAL, flip=True)
    m.box(cx, cy, 280, 285, 18, 18, a, ('#a5adb0', MATTE))

@reg('sz_stock_exchange', '深圳证券交易所', 'Shenzhen Stock Exchange (OMA)', '4eeb15fb', 245.8, 0, [CT, 'OMA', 'OSM building parts'], 'CTBUH', rate=5)
def szse(m, c):
    P = c.parts(); T, U, B = P[0]['g'], P[1]['g'], P[2]['g']; ex = '#b9c0c1'; g = F('#5f7480', ex, fh=5.3, sp=.3, jit=.1)
    m.poly(c.fp('4eeb15fb').buffer(-2), .3, '#cfcabd'); U = Polygon(rect(*[obb(U)[i] for i in (2, 3)], obb(U)[0], obb(U)[1], obb(U)[4])); T = Polygon(rect(54, 54, T.centroid.x, T.centroid.y, obb(U)[4]))
    m.prism(Polygon(rect(97, 74, B.centroid.x, B.centroid.y, obb(U)[4])).intersection(U.buffer(-8)), 0, 36, F('#7f959f', ex, fh=6, sp=.16, fin=9, fw=1.4, fd=1.2, fc=ex), ex)
    # floating three-storey podium with its deep frame grid
    r = ring_of(U); m.wall(r, 36, 64, g.but(fh=7, sp=.22)); m.fins(r, 36, 64, 6., 1.3, 1.1, ex, METAL)
    for z in (36, 43, 50, 57, 62.8): m.ledge(r, z, z+1.2, 1.1, ex)
    m.poly(U, 36, '#8f989b', METAL, up=False); m.poly(U.difference(T), 64, '#8fa57e', FOLIAGE)
    for k in range(-3, 4):                                            # roof garden carpets on the podium
        q = Polygon(rect(9, 88, U.centroid.x+k*23, U.centroid.y, obb(U)[4])).difference(T.buffer(4)); m.poly(q.intersection(U.buffer(-4)), 64.3, ['#6f9157', '#b7ae95', '#88a56a'][k % 3], FOLIAGE)
    t = ring_of(T); m.wall(t, 64, 245.8, g.but(fh=4.55, sp=.33)); m.fins(t, 64, 245.8, 6., 1.25, 1.0, ex, METAL); m.poly(T, 243, '#8d979a')
    for z in np.arange(82, 245, 18.2): m.ledge(t, z, z+1.1, 1.0, ex)
    m.box(T.centroid.x, T.centroid.y, 243, 249-3.2, 24, 24, obb(U)[4], ('#a7aeb0', MATTE)); m.loft([t, t], [243, 245.8], ex, METAL, flip=True)
    for sx in (-1, 1):                                                # diagonal transfer trusses below podium
        for sy in (-1, 1): p = rot([sx*46, sy*34], obb(U)[4])+[U.centroid.x, U.centroid.y]; m.tube([[*p, 0], [*(p+rot([sx*14, 0], obb(U)[4])), 36]], 1.3, ex, n=6)

@reg('sz_civic_center', '深圳市民中心', 'Shenzhen Civic Centre', '9b9ca793', 91.5, 1, ['Li Ming Yi/Timchula', 'OSM building parts'], 'OSM parts', rate=5, note='roof is blue/silver in reality; towers yellow (round) and red (square)')
def civic(m, c):
    R = c.fp('9b9ca793'); P = c.parts(); x0, y0, x1, y1 = R.bounds; a = .5; lo, li, blue = '#e9e7e0', '#8ea6b3', '#5c8fb6'
    for p in P:                                                       # the halls below the wing
        h = p['h']
        if p['h0'] or h > 30: continue
        if h < 4: m.prism(p['g'], 0, h, ('#d9d5ca', MATTE), '#d3cfc4'); continue
        m.prism(p['g'].buffer(-.3), 0, min(h, 24), F(li, lo, fh=4.2, sp=.38, jit=.08, fin=8, fw=.9, fd=.6, fc=lo), '#c9c8c2', 1)
    # roof: smooth section along the wing, plan from the mapped outline without the entrance stair
    S = P[3]['g'].union(shapely.union_all([p['g'] for p in P if p['h0'] and p['h0'] > 20 and p['col'] is None])).buffer(1.5).buffer(-1.5); S = max(getattr(S, 'geoms', [S]), key=lambda g: g.area)
    zt = lambda x: np.interp(abs(x), [0, 30, 60, 78, 100, 124, 150, 177, 205, 230, 250], [66, 65.5, 62.5, 58, 49, 41, 35, 33, 34.5, 38, 42])
    X = np.r_[np.linspace(S.bounds[0]+.6, S.bounds[2]-.6, 73)]; E = []
    for x in X:
        q = S.intersection(LineString([(x, -300), (x, 300)])); E.append((q.bounds[1], q.bounds[3]))
    E = np.array(E); k = np.ones(5)/5; E = np.column_stack([np.convolve(np.pad(E[:, i], 2, 'edge'), k, 'valid') for i in (0, 1)]); nv = 17; T = np.linspace(0, 1, nv); G = np.empty((len(X), nv, 3)); H = G.copy()
    for i, x in enumerate(X): y = E[i, 0]+(E[i, 1]-E[i, 0])*T; G[i] = np.column_stack([np.full(nv, x), y, zt(x)-3.2*(2*T-1)**2]); H[i] = G[i]-[0, 0, 6.5]
    cc = np.empty((len(X)-1, nv-1, 3)); cc[:] = rgb(blue); cc[::6] = rgb('#7fa9c8'); cc[:, ::4] = cc[:, ::4]*.55+np.array(rgb('#9fc0d6'))*.45; cc[:, [0, -1]] = rgb('#d3dadd'); cc[[0, -1]] = rgb('#d3dadd')
    m.grid(G, cc, METAL, flip=True); m.grid(H, '#cfd6d9', METAL)
    for j, fl in ((0, False), (nv-1, True)): m.grid(np.stack([H[:, j], G[:, j]]), '#dfe3e3', METAL, flip=fl)
    for i, fl in ((0, True), (-1, False)): m.grid(np.stack([H[i], G[i]]), '#dfe3e3', METAL, flip=fl)
    # skylights bands, branching columns
    for x in np.r_[np.arange(-236, -70, 27.5), np.arange(72, 240, 27.5)]:
        i = np.argmin(abs(X-x))
        for t in (.12, .88):
            y = E[i, 0]+(E[i, 1]-E[i, 0])*t; z = zt(x)-8.5; m.tube([[x, y, 0], [x, y, z-10]], 1.1, lo, n=6)
            for dx, dy in ((-9, -5), (9, -5), (9, 5), (-9, 5)): m.tube([[x, y, z-10], [x+dx, y+dy, zt(x+dx)-6.5]], .45, lo, n=4, cap=False)
    # towers
    def cyl(z): return ellipse(22.4, 22.4, 40, -54.7, 9.4)
    ye, re = '#eec52c', '#d2331f'; m.wall(cyl, 17, 78, (ye, MATTE)); r = cyl(0); zz = 86.5+5*(r[:, 0]+54.7)/-22.4; m.loft([r, r], [np.full(40, 78.), zz], ye); m.poly(Polygon(r), lambda x, y: 86.5+5*(x+54.7)/-22.4, '#cfd6da', METAL)
    cx, cy, L, W, an = obb(P[0]['g']); q = rect(41, 42, cx, cy, 1); zz = 86.5+5*(q[:, 0]-cx)/20.5; m.wall(q, 17, 78, (re, MATTE)); m.loft([q, q], [np.full(4, 78.), zz], re); m.poly(Polygon(q), lambda x, y: 86.5+5*(x-cx)/20.5, '#cfd6da', METAL)
    for z in np.arange(66, 86, 5):
        m.ledge(cyl(0), z, z+.5, .35, shade(ye, .82), MATTE); m.ledge(q, z, z+.5, .35, shade(re, .8), MATTE)
    m.fins(cyl, 66, 85, 8.8, .5, .4, shade(ye, .85), MATTE); m.fins(q, 66, 84, 6, .5, .4, shade(re, .8), MATTE)

@reg('sz_energy_hq', '深圳能源大厦', 'Shenzhen Energy HQ (BIG)', '5d5dd6e3', 220, 1, [CT, 'BIG'], 'BIG 220/120 m', rate=4)
def energy(m, c):
    N = c.fp('5d5dd6e3')
    def tower(poly, h, ph):
        cx, cy, L, W, a = obb(poly); n = 11; w = 3.1
        def ring(z):                                                 # saw-tooth pleats that swell in places
            o = []; k = np.interp((z/h+ph) % 1, [0, .22, .36, .62, .78, 1], [.35, .35, 1., 1., .35, .35])
            for s, (l, d) in enumerate([(L, W), (W, L), (L, W), (W, L)]):
                nn = max(4, int(round(l/4.8)))
                for i in range(nn): t = -l/2+l*i/nn; q = [(t, -d/2), (t+l/nn*.62, -d/2-w*k*.75)]; o += [tuple(rot(np.array(p), 90*s+a)) for p in q]
            return np.array(o)+[cx, cy]
        R = ring(0); ne = len(R); zs = np.linspace(0, h, int(h/8)+1); m.wall(ring, 0, h, F('#8aa3af', '#6d7a80', fh=7.8, sp=.3, jit=.07), over={i: ('#5e666a', METAL) for i in range(0, ne, 2)}); m.poly(ring(h), h, '#7f8a8c'); m.box(cx, cy, h, h+3, L*.5, W*.4, a, ('#8b9496', MATTE))
    tower(N, 217, .08); tower(c.fp('79828cdd'), 116, .3); m.prism(c.fp('e1802911'), 0, 50, F('#7e949e', '#59666c', fh=7, sp=.3, fin=5, fw=.8, fd=.9, fc='#59666c'), '#a6aca9', 1.5)
