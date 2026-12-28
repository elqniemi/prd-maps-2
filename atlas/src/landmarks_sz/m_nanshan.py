"""Houhai / Shenzhen Bay / Super HQ base / Hi-tech park"""
from kit import *
from reg import reg
from tw import *
from m_futian2 import row
CT = 'CTBUH Skyscraper Center'

RES = 1.      # < 1: finer division for the perspective views (src/views/houhai_fine.py)
@reg('sz_cr_tower', '中国华润大厦（春笋）', 'China Resources Tower "Spring Bamboo" (KPF)', '4062db0f', 392.5, 0, [CT, 'KPF', 'OSM building parts'], 'CTBUH', rate=5)
def bamboo(m, c):
    Z = np.array([0, 12, 30, 70, 110, 150, 200, 244, 270, 294, 318, 340, 360, 376, 386, 391.5]); Rr = np.array([30.5, 31.4, 32.6, 33.8, 34.1, 33.6, 31.8, 28.8, 26.7, 24.3, 21.0, 17.0, 12.3, 7.7, 4.1, 1.2])
    from scipy.interpolate import PchipInterpolator as PI
    R = PI(Z, Rr); N = 56; f = F('#7c98a8', '#aebac0', fh=8.6, sp=.2, jit=.08, mech=[(108, 112), (208, 212)]); ring = lambda z: ellipse(R(z)-.9, R(z)-.9, N); zex = tuple(range(20, 390, 20))
    m.wall(ring, 0, 318, f, zex); m.wall(ring, 318, 391, F('#a9c0cb', '#c7d1d5', fh=9, sp=.1, jit=.05), zex); zs = np.r_[np.linspace(24, 330, 18)]
    for i in range(28):                                               # 28 legs → 56 ribs → 28 ribs at the tip (diagrid merge)
        a0 = 2*np.pi*(i+.5)/28; d = np.pi/56
        for s in (-1, 1):
            P = [[(R(z)+.5)*np.cos(a0+s*d*t), (R(z)+.5)*np.sin(a0+s*d*t), z] for z, t in [(0, 0), (12, .45), (24, 1)]+[(z, 1) for z in zs[1:]]+[(346, .55), (360, 0)]]; m.tube(P, np.interp([p[2] for p in P], [0, 24, 300, 360], [1.0, .75, .6, .5]), '#dfe2e2', n=4, cap=False)
        P = [[(R(z)+.5)*np.cos(a0), (R(z)+.5)*np.sin(a0), z] for z in (360, 376, 386, 392.5)]; P[-1][:2] = [0.3*np.cos(a0), .3*np.sin(a0)]; m.tube(P, [.55, .5, .4, .2], '#e6e9e9', n=4, cap=False)
    for z in (14, 24, 330, 360): m.ledge(ellipse(R(z)-.6, R(z)-.6, N), z-.5, z+.5, .8, '#d5dadb')

@reg('sz_spring_cocoon', '深圳湾体育中心（春茧）', 'Shenzhen Bay Sports Center "Spring Cocoon"', '5e17b480', 52, 1, ['AXS Satow', 'OSM'], 'press: 52 m', rate=4)
def cocoon(m, c):
    G = [c.fp(p) for p in ('5e17b480', 'ad91939d', 'b3e8435c', '23354910')]; U = shapely.union_all([g.buffer(.4) for g in G]); U = Polygon(max(getattr(U, 'geoms', [U]), key=lambda g: g.area).exterior); hole = Polygon(ring_of(G[0]) if False else G[0].interiors[0]) if len(G[0].interiors) else Polygon(ellipse(72, 95, 48, 21, 2))
    o = Point(0, 0); D = edge_dist(U); x0, x1 = U.bounds[0], U.bounds[2]
    from scipy.interpolate import PchipInterpolator; hc = PchipInterpolator([x0, x0+60, x0+170, x0+245, x0+300, 0, 112], [36, 45, 52, 38, 41, 51, 45])      # crest height along the building
    def z(x, y): d = D(x, y); H = hc(np.clip(x, x0, 112)); return 7+(H-7)*(1-np.clip(1-d/36, 0, 1)**2)**.6
    ring = U.buffer(-1.2).difference(hole.buffer(5)); step = 3.*RES; W = '#f5f6f4'; org = np.array([-150., 0])
    # glazed gym and pool roofs under the lattice, white skin elsewhere: the surface is cut along the border (a curve 6 m from the edge and the rib at s = -30)
    d = np.array([np.cos(np.radians(88)), np.sin(np.radians(88))]); n = np.array([-d[1], d[0]]); q = org+n*-30; west = Polygon([q-d*600, q+d*600, q+d*600+n*900, q-d*600+n*900])
    P0 = np.array(shapely.segmentize(ring.exterior, step).coords)[:-1]; P0 = P0 if ring.exterior.is_ccw else P0[::-1]; ds = [1.2, 1.35, 1.6, 2., 2.6, 3.5, 4.6, 6.]    # rim band: rings parallel to the edge
    def par(e): o = max(getattr(U.buffer(-e), 'geoms', [U.buffer(-e)]), key=lambda g: g.area).exterior; q = shapely.points(P0); return shapely.get_coordinates(shapely.line_interpolate_point(o, shapely.line_locate_point(o, q)))
    B = [P0]+[par(e) for e in ds[1:]]; m.loft(B, [z(q[:, 0], q[:, 1]) for q in B], '#e4e6e4', METAL); inn = Polygon(B[-1]).buffer(0).difference(hole.buffer(5)); gl = inn.intersection(west); wh = inn.difference(gl)
    field(m, wh, z, step, '#e4e6e4', METAL, ang=8, jit=0, off=(2., 4.6)); field(m, gl, z, step, '#a9c4cf', GLASS, ang=8, jit=0, off=(2., 4.6)); m.loft([P0, P0], [np.zeros(len(P0)), z(P0[:, 0], P0[:, 1])], '#cfd8da', GLASS)
    u = np.array(shapely.segmentize(ring.interiors[0], step).coords)[:-1]; u = u[::-1] if ring.interiors[0].is_ccw else u; m.loft([u, u], [np.zeros(len(u)), z(u[:, 0], u[:, 1])], '#cfd8da', GLASS)
    # woven white steel tubes in three families draped on the shell; they follow the surface closely and stand off along its normal
    def lay(P): g = .3; gx, gy = [(z(P[:, 0]+a, P[:, 1]+b)-z(P[:, 0]-a, P[:, 1]-b))/(2*g) for a, b in ((g, 0), (0, g))]; k = np.column_stack([-gx, -gy, np.ones(len(P))]); return np.column_stack([P, z(P[:, 0], P[:, 1])])+k/np.linalg.norm(k, axis=1)[:, None]*.45
    for an in (32, -28, 88):
        d = np.array([np.cos(np.radians(an)), np.sin(np.radians(an))]); n = np.array([-d[1], d[0]])
        for s in np.arange(-420, 420, 19. if an != 88 else 26.):
            L = LineString([n*s-d*600+org, n*s+d*600+org]).intersection(ring)
            for l in getattr(L, 'geoms', [L]):
                if l.is_empty or l.length < 12: continue
                e = np.array([0, .35, .8, 1.4, 2.2, 3.4, 5, 7, 9.5, 12.5]); e = e[e < l.length/2-1]; t = np.concatenate([e, np.linspace(e[-1], l.length-e[-1], max(2, int((l.length-2*e[-1])/(4.5*RES))+1))[1:-1], (l.length-e)[::-1]]); m.tube(lay(np.array([l.interpolate(q).coords[0] for q in t])), .8, W, n=5, cap=False)
    # stadium: rim, stands, pitch
    hr = ring_of(hole.buffer(5)); zz = z(hr[:, 0], hr[:, 1]); m.tube(np.vstack([np.column_stack([hr, zz]), [[*hr[0], zz[0]]]]), 1.4, W, n=5, cap=False); h0 = hole.centroid; k = lambda s: aff.scale(hole, s, s); A, B, C2 = ring_of(resample(ring_of(hole.buffer(3)), 60)), resample(ring_of(k(.86)), 60), resample(ring_of(k(.66)), 60)
    A = resample(ring_of(hole.buffer(3)), 60); T = [A, B, C2]; Z = [24, 13, 2]; m.loft(T[::-1], Z[::-1], np.array([rgb('#c4473a'), rgb('#b9c6cb')]), MATTE, flip=False); m.poly(Polygon(C2), 1.5, '#b5543f'); cx, cy = h0.x, h0.y; pi = Polygon(rect(68, 105, cx, cy, 1)); m.poly(pi.buffer(3).intersection(Polygon(C2)), 1.8, '#5d9a4a', FOLIAGE)
    for i in range(6): m.poly(Polygon(rect(66, 8.6, cx, cy-43+i*17.2, 1)), 1.95, '#6fae58', FOLIAGE)

@reg('sz_tencent_binhai', '腾讯滨海大厦', 'Tencent Seafront Towers (NBBJ)', '636bcbff', 245.8, 0, [CT, 'NBBJ', 'OSM'], 'CTBUH/OSM 245.8 + 194.8 m', rate=4)
def tencent(m, c):
    S, N = c.fp('636bcbff'), c.fp('cceea3a5'); f = F('#6e8c9c', '#cfd6d8', fh=8.2, sp=.24, jit=.1, cell=8)
    def tw_(g, H, br):
        r = ring_of(g.simplify(1.2)); o = cen(r); m.wall(r, 0, H-6, f); m.poly(Polygon(r), H-6, '#93a1a7'); m.loft([r, r], [H-6, H], '#d5dbdc', METAL); m.loft([r, r], [H-6, H], '#aeb8bc', METAL, flip=True); q = Polygon(scale(r, .55, o=o)); m.prism(q, H-6, H-1, ('#b2babd', MATTE), '#c2c9ca')
        for z in np.arange(12, H-4, 8.2): m.ledge(r, z, z+.55, .75, '#e4e8e8')
        m.fins(r, 0, H, 11, .5, .5, '#e4e8e8', minedge=14)
    tw_(S, 245.8, None); tw_(N, 194.8, None)
    for p, a, b in (('e34caa0c', 0, 35), ('3f340a9a', 96, 121.8), ('5f36251b', 152, 175.8)):    # three linking belts: Culture, Health, Knowledge
        g = c.fp(p); q = g.difference(S.buffer(-.3)).difference(N.buffer(-.3)) if a else g; m.prism(q, a, b, F('#89a8b6', '#e3e7e7', fh=6.2, sp=.22, cell=9, fin=6, fw=.5, fd=.7), '#c8cfcf', .8, bottom=True)
        for s in (S, N):
            r = ring_of(s.buffer(.9, join_style=2)); m.ledge(r, a if a else b-1.5, (a if a else b-1.5)+1.3, .5, '#f0f2f2'); m.ledge(r, b-1.3, b, .5, '#f0f2f2')

@reg('sz_hanking', '汉京中心', 'Hanking Center (Morphosis)', '65139032', 358.9, 0, [CT, 'Morphosis', 'OSM building parts'], 'CTBUH/OSM', rate=5)
def hanking(m, c):
    P = c.parts(); T, K = P[0]['g'], P[1]['g']; cx, cy, L, W, a = obb(T); kx, ky, KL, KW, ka = obb(K); o = np.array([cx, cy]); st = '#c4c5c1'; f = F('#6f8a9a', st, fh=8.8, sp=.24, jit=.09)
    pod = c.fp('6513').difference(T.buffer(-1)).difference(K.buffer(-1)); m.prism(pod, 0, 24, F('#87a0ac', st, fh=8, sp=.4, fin=9, fw=.7, fd=.6), '#bfc1bc', 1.5)
    u = rot([1., 0], a); v = np.array([-u[1], u[0]]); v = v if (np.array([kx, ky])-o)@v < 0 else -v                    # v: away from the core → sloping front
    def rf(z):                                                        # floor plate narrows upward in bent facets on E/W and leans on the front
        l = np.interp(z, [0, 60, 200, 330, 359], [L/2, L/2*.93, L/2*.80, L/2*.64, L/2*.60]); w = np.interp(z, [0, 60, 200, 330, 359], [W/2, W/2*.96, W/2*.86, W/2*.76, W/2*.73]); b = W/2*.94; ch = np.interp(z, [0, 200, 359], [2, 6, 8])
        q = [o-u*l+(-v)*b, o+u*l+(-v)*b, o+u*l+v*(w-ch), o+u*(l-ch)+v*w, o-u*(l-ch*1.4)+v*w, o-u*l+v*(w-ch)]; return ccw(np.array(q))
    m.wall(rf, 0, 346, f, [60, 200, 330]); m.fins(rf, 24, 352, 8.5, .8, .6, '#dcdcd8', METAL, [60, 200, 330], minedge=12); R = rf(346); m.poly(Polygon(R), 346, '#98a2a5'); d = lambda x, y: ((np.asarray(x)-o[0])*u[0]+(np.asarray(y)-o[1])*u[1])/L; zt = 352+6.9*np.clip(.5+d(R[:, 0], R[:, 1])*1.6, 0, 1); m.loft([R, R], [np.full(len(R), 346.), zt], st, METAL); m.loft([R, R], [np.full(len(R), 346.), zt], shade(st, .8), METAL, flip=True)
    q = rect(KL*.92, KW*.86, kx, ky, ka); m.wall(q, 0, 346, F('#8b9499', st, fh=17.6, sp=.5, jit=.04)); m.fins(q, 0, 346, 5, .7, .5, '#d8d8d3', METAL); m.poly(Polygon(q), 346, '#a6aaa8')
    # steel links + mega braces bridging the ~9 m gap
    n = (np.array([kx, ky])-o); n = n/np.hypot(*n); g0 = o+n*(W/2*.9); g1 = np.array([kx, ky])-n*(KW/2*.86)
    ud = rot([1., 0], ka)
    for i, z in enumerate(np.arange(28, 340, 17.6)):
        for s in (-.3, 0, .3): p, r = g0+ud*KL*s, g1+ud*KL*s; m.beam([*p, z], [*r, z], 3.2, 1.1, '#cfd0cc')
    for i, z in enumerate(np.arange(28, 330, 35.2)):
        for s in (-1, 1): e = np.array([kx, ky])+ud*s*KL*.46; f0 = e-n*(KW/2*.86+.2); f1 = o+ud*s*KL*.46+n*W/2*.86; m.beam([*f0, z], [*f1, z+17.6], 1.2, 1.2, '#e3e3df'); m.beam([*f1, z+17.6], [*f0, z+35.2], 1.2, 1.2, '#e3e3df')

@reg('sz_cmb_hq', '招银环球金融中心（招商银行总部）', 'China Merchants Bank Global HQ (Foster)', '9561ef17', 387.4, 0, [CT, 'Foster + Partners', 'OSM building parts'], 'CTBUH', rate=5)
def cmbhq(m, c):
    f = F('#8aa1ae', '#d5d3cb', fh=8.8, sp=.2, jit=.08); P = c.parts(); mech = [(62, 68), (128, 134), (194, 200), (260, 266), (326, 332)]
    for p in P:
        g = p['g'].simplify(.35); h = p['h']+.4*(p['h'] > 380); r = ring_of(g); m.wall(r, 0, h-6, f.but(mech=[q for q in mech if q[1] < h-20])); m.poly(g, h-6, '#a5aeb0'); m.loft([r, r], [h-6, h], '#e3e1da', METAL); m.loft([r, r], [h-6, h], '#c0c2bf', METAL, flip=True)
        yb = g.bounds[3]
        for i in range(len(r)):                                       # vertical bronze-silver fins at the joints between the bays
            a, b, d = r[i-1], r[i], r[(i+1) % len(r)]; e, k = b-a, d-b; cr = e[0]*k[1]-e[1]*k[0]
            if cr < -.6: m.beam([*b, 0], [*b, h], .9, .9, '#ece9e1')
    m.box(0, 1.5, 381, 386, 14, 16, 0, ('#b6bcbd', MATTE))

@reg('sz_huiyun', '汇云中心', 'Huiyun Center', '21143512', 359.2, 0, [CT, 'OSM'], 'CTBUH 359.2 m', rate=3)
def huiyun(m, c):
    g = c.fp('21143512'); c.fp('70ace191'); podium(m, c.fp('70ac').difference(g), 28, green=True); cx, cy, L, W, a = obb(g); tower(m, chamf(L, W, 5, cx, cy, a), 359.2, F('#6f94ab', '#cfd8db', fh=8.8, sp=.17, fin=4.4, fw=.5, fd=.7, mech=[(112, 117), (232, 237)]), crown=20, core=(.5, 10), prof=[(0, 1), (250, 1), (359, .86)], zex=(250,))
    for p, h in (('b31e', 160), ('62b2', 150)):
        q = c.fp(p); b = c.used[[i for i in c.used if i.startswith(p)][0]]; tower(m, q, b['h'] or (b['fl'] or 38)*3.6, BLUE(fin=6, fw=.6, fd=.5), crown=5)
row('sz_super_312', '（未命名）深圳湾超级总部312米塔楼', 'Tower, Shenzhen Bay Super HQ (312 m, unnamed in sources)', 'cf1243e8', 312, F('#7e9cad', '#d9ddda', fh=8.8, sp=.2, fin=4, fw=.5, fd=.8, fc='#e8eae6', mech=[(100, 105), (205, 210)]), crown=16, core=(.5, 8), rate=2)
row('sz_super_200e', '（未命名）深湾200米塔楼', 'Tower, Shenwan (200 m, unnamed in sources)', 'c0368979', 200, BLUE(fin=5, fw=.5, fd=.6), crown=12, rate=2)
row('sz_super_b88d', '（未命名）深圳湾超级总部200米塔楼', 'Tower, Super HQ S (200 m, unnamed in sources)', 'b88d0c57', 200, SILV(fin=4, fw=.6, fd=.6), crown=8, pod=[('bdfbe44a', 22)], rate=2)

@reg('sz_one_shenzhen_bay', '深圳湾1号', 'One Shenzhen Bay (T7 341.4 m)', 'f62c67c0', 341.4, 0, [CT, 'KPF', 'OSM building parts'], 'CTBUH', rate=4)
def osb(m, c):
    st = '#cdbfae'; f = F('#7f96a3', st, fh=8.8, sp=.18, jit=.08, mech=[(98, 102), (200, 204)]); P = c.parts(); g = c.fp('f62c'); x0, y0, x1, y1 = g.bounds
    # central slab full height, flanks slope back from 91 m to the top
    def rf(z): k = np.interp(z, [0, 91, 341.4], [x1, x1, 12.6]); return np.array([[-k, y0], [-12.5, y0], [12.5, y0], [k, y0], [k, y1], [12.5, y1], [-12.5, y1], [-k, y1]])
    m.wall(rf, 0, 330, f, [91]+list(range(100, 330, 20))); m.fins(rf, 0, 341, 4.2, .7, .6, '#e2d8ca', METAL, [91, 200, 330], edges=[1, 5]); m.fins(rf, 0, 330, 7.5, .5, .4, '#e2d8ca', METAL, [91, 200], edges=[3, 7]); m.poly(Polygon(rf(330)), 330, '#a3a5a1'); m.loft([rf(330), rf(341.4)], [330, 341.4], st, METAL); m.loft([rf(330), rf(341.4)], [330, 341.4], shade(st, .8), METAL, flip=True)
    for p, h, col in (('b7f682c2', 125.4, 0), ('9cceddc2', 136, 0), ('725754d1', 196, 0)): tower(m, c.fp(p), h, F('#839aa5', '#d6cabb', fh=7, sp=.33, fin=7, fw=.9, fd=.5), crown=6)
    podium(m, c.fp('15cd1121').difference(g.buffer(1)), 12, green=True)

@reg('sz_raffles', '深圳来福士广场', 'Raffles City Shenzhen', '77767202', 120, 1, ['CapitaLand', 'Benoy', 'OSM'], 'OSM', rate=4)
def raffles(m, c):
    podium(m, c.fp('7776'), 26, F('#8aa5b1', '#d8d4ca', fh=6.5, sp=.4, cell=10), green=True); g = c.fp('1acd7b6d'); r = resample(ring_of(g), 36); o = cen(r)
    k = lambda z: np.interp(z, [0, 60, 120], [.96, 1, .93]); m.wall(lambda z: (r-o)*k(z)+o, 0, 113, F('#7a9bad', '#dfe2df', fh=5, sp=.32), [60]); m.fins(lambda z: (r-o)*k(z)+o, 26, 118, 7, .5, .7, '#f0f0ec', METAL, [60]); m.poly(Polygon((r-o)*k(113)+o), 113, '#a7b1b3'); m.loft([(r-o)*k(113)+o, (r-o)*k(120)+o], [113, 120], '#c9d4d7', GLASS); m.loft([(r-o)*k(113)+o, (r-o)*k(120)+o], [113, 120], '#b0b9bb', METAL, flip=True)
    tower(m, c.fp('8bd68dc5'), 78, F('#84989f', '#ddd6c9', fh=6.4, sp=.4, fin=5, fw=1, fd=.5), crown=4)

@reg('sz_bytedance', '深圳字节跳动后海中心', 'ByteDance Houhai Center (Ennead)', '41fdbe8a', 157.8, 0, [CT, 'Ennead', 'OSM'], 'CTBUH 157.8 m', rate=4)
def byte(m, c):
    P = c.parts(); g = c.fp('41fd'); cx, cy, L, W, a = obb(P[0]['g'] if (P[0]['h'] or P[0]['fl'] or 0) else g); o = np.array([cx, cy]); L = W = 47.; rng = np.random.default_rng(3); H = 151.; w = '#eceeec'; core = rrect(L-7, W-7, 5, 3, cx, cy, a); m.wall(core, 0, H, F('#6b8798', '#aab6bb', fh=4.7, sp=.15, jit=.08)); m.poly(Polygon(core), H, '#9ca9ad')
    for i in range(32):                                               # shifting white terrace slabs
        z = 5+i*4.62; sx, sy = 2.1*np.sin(i*.9), 2.1*np.cos(i*.63+1); p = rot([sx, sy], a)+o; q = Polygon(rrect(L-rng.uniform(0, 2.5), W-rng.uniform(0, 2.5), 6, 3, *p, a)); r = ring_of(q); m.loft([r, r], [z, z+1.0], w, METAL); m.poly(q.difference(Polygon(core).buffer(-.5)), z+1, '#c9d2c4'); m.poly(q.difference(Polygon(core).buffer(-.5)), z, '#aeb4b4', up=False)
    for t in range(4):
        for s in (-.5, 0, .5): p = rot(np.array([L/2+.6, s*W*.8]), a+90*t)+o; m.beam([*p, 0], [*p, 157.8], .9, 1.1, w)
    fr = ring_of(Polygon(rrect(L+2, W+2, 7, 3, cx, cy, a))); m.ledge(Polygon(fr).buffer(-1) and ring_of(Polygon(fr).buffer(-1)), 156, 157.8, 1.1, w); m.prism(P[1]['g'] if len(P) > 1 else Polygon(core), 0, 22, F('#7d97a4', w, fh=5.5, sp=.3), '#b9beb9', 1); m.box(cx, cy, H, 156, 18, 18, a, ('#b4bcbd', MATTE))

@reg('sz_dji_sky_city', '大疆天空之城', 'DJI Sky City (Foster)', '793af7e2', 211.6, 0, [CT, 'Foster + Partners', 'OSM building parts'], 'CTBUH/OSM 211.6 + 193.1 m', rate=5)
def dji(m, c):
    c.fp('c8b41cae'); W = '#f1f2f0'; f = F('#7b97a6', '#c4ced2', fh=4.5, sp=.2, jit=.07)
    for pre in ('793a', 'c8b4'):
        for p in c.parts(pre):
            g, h, h0 = p['g'], p['h'], p['h0'] or 0; cx, cy, L, WW, a = obb(g)
            if p['n'] is None: m.prism(g, 0, h, F('#8e9da4', '#b9c2c5', fh=9, sp=.3), '#aab2b4', 1); continue
            if not h0: m.prism(g, 0, h-2, f, '#a9b3b5', .5); continue
            m.prism(g.buffer(-.7, join_style=2), h0, h, f, '#aeb7b8', 1, bottom=True); r = rect(L+.5, WW+.5, cx, cy, a)   # suspended pod with exposed white V-truss cage
            for i in range(4):
                A, B = r[i], r[(i+1) % 4]; l = np.hypot(*(B-A)); n = max(1, int(round(l/16.5))); m.beam([*A, h0-1], [*A, h+2.5], 1.3, 1.3, W)
                for z in (h0, h+1.5): m.beam([*A, z], [*B, z], 1.2, 1.5, W)
                seg = 27.; k = max(1, int(round((h-h0)/seg))); dz = (h-h0)/k
                for q in range(n):
                    u, v = A+(B-A)*q/n, A+(B-A)*(q+1)/n
                    if q: m.beam([*u, h0], [*u, h+1.5], .7, .7, W)
                    for j in range(k): z = h0+j*dz; mid = (u+v)/2; m.beam([*u, z+dz], [*mid, z], .8, .8, W); m.beam([*v, z+dz], [*mid, z], .8, .8, W)
    b = c.fp('38abae11'); cx, cy, L, WW, a = obb(b); u = rot([1., 0], a); y = 105
    t = np.linspace(-1, 1, 13); dk = [np.array([*(np.array([cx, cy])+u*L/2*1.15*s), y-3*(1-s*s)]) for s in t]; tp = [np.array([*(np.array([cx, cy])+u*L/2*1.15*s), y+14*s*s]) for s in t]
    for i in range(12): m.beam(dk[i], dk[i+1], 3.2, .6, '#e9ebea'); m.beam(tp[i], tp[i+1], .5, .5, W); m.beam(dk[i], tp[i], .2, .2, W)

@reg('sz_baidu', '百度国际大厦', 'Baidu International Building', '94d0e109', 189.3, 1, ['OSM building parts'], 'OSM', rate=3)
def baidu(m, c):
    c.fp('060c33f2'); f = F('#6d8ea0', '#d9dbd6', fh=7.6, sp=.28, jit=.07, fin=6, fw=.8, fd=.6)
    for pre in ('94d0', '060c'):
        for p in c.parts(pre):
            h = p['h'] or 22; g = p['g']; 
            if g.area < 20: continue
            m.prism(g, 0, h, f if h > 60 else f.but(sp=.4), '#d3c9b8' if h > 60 else '#c2c3bd', 1.5 if g.area > 150 else 0)
            if g.area > 900: m.plant(g, h, 3, 4)

@reg('sz_alibaba', '阿里巴巴深圳中心', 'Alibaba Shenzhen Center', (113.9378, 22.5175), 0, 3, [], '', rate=1)
def _ali(m, c): raise RuntimeError('position not confirmed')
import reg as _r; _r.MODELS.pop('sz_alibaba')

@reg('sz_shenzhenbay_culture', '深圳湾文化广场', 'Shenzhen Bay Culture Square (MAD)', '6d2d6375', 30, 2, ['MAD Architects', 'OSM footprints'], 'estimated from 27–30 m interior heights', rate=4)
def madstones(m, c):
    g = c.fp('6d2d6375').buffer(0); N = [b for b in c.near(260) if b['g'].within(g.buffer(4)) and b['id'][:4] != '6d2d' and 60 < b['g'].area < 12000]; sf = '#cfcbc0'; D = edge_dist(g); m.poly(g, .5, '#b9b19f'); m.poly(g.buffer(-6), .8, '#93ab74', FOLIAGE)
    for q in (.25, .5, .75):                                          # meandering plaza paths
        t = np.linspace(0, 1, 24); x0, y0, x1, y1 = g.bounds; P = np.column_stack([x0+(x1-x0)*(q+.12*np.sin(t*7+q*9)), y0+(y1-y0)*t]); m.poly(LineString(P).buffer(3.5).intersection(g.buffer(-3)), 1.0, '#d8d1c0')
    st = [(Polygon(ring_of(b['g'])), np.interp(b['g'].area, [200, 1200, 4500], [9, 20, 29])) for b in N]
    for s, h in st: c.fp([b['id'] for b in N if Polygon(ring_of(b['g'])).equals(s)][0][:8])
    ex = [((-58, 118), 24, 17, 18, 20), ((-10, 92), 17, 12, 13, -15), ((38, 60), 15, 11, 12, 30), ((-30, 40), 11, 8, 8, 0), ((-52, -60), 13, 9, 10, 40), ((5, -5), 10, 7, 7, 10)]
    for (x, y), a, b, h, an in ex:
        e = Polygon(ellipse(a, b, 28, x, y, an, 2.3))
        if e.within(g) and all(e.distance(s) > 2 for s, _ in st): st.append((e, h))
    for s, h in st:
        q = s.buffer(7).buffer(-13).buffer(6); q = q if q.geom_type == 'Polygon' and q.area > .7*s.area else s; r = resample(smooth(ring_of(q), 3), int(round(96/RES**.5))); o = cen(r); a = np.linspace(-.42, np.pi/2, int(round(26/RES**.5))); z = (np.sin(a)-np.sin(a[0]))/(1-np.sin(a[0])); k = np.maximum(np.cos(a), 0)**.72; he = Polygon(r).buffer(2).convex_hull.buffer(-8).buffer(6).exterior; rh = shapely.get_coordinates(shapely.line_interpolate_point(he, shapely.line_locate_point(he, shapely.points(r)))); w = np.clip(z/.38, 0, 1); w = w*w*(3-2*w); R = [(r*(1-b)+rh*b-o)*q+o for q, b in zip(k[:-1], w)]    # mapped outline at the ground, rounded above
        m.loft(R, h*z[:-1], sf, MATTE); m.poly(Polygon(R[-1]), h*z[-2], sf)
        if h > 14: m.revolve([(h*.13, h*.985), (h*.13, h*1.005)], '#a9c4cf', GLASS, 14, *o)
row('sz_excellence_houhai', '卓越后海中心', 'Excellence Houhai Center', 'f9868f8f', 210, F('#6f8d9f', '#d2d7d6', fh=8.2, sp=.24, fin=4.5, fw=.7, fd=.7, mech=[(100, 104)]), crown=8)
row('sz_lenovo_houhai', '联想后海中心', 'Lenovo Houhai Center', 'bf182f3b', 203.5, F('#6b899b', '#cfd5d6', fh=8.2, sp=.22, fin=4, fw=.6, fd=.7), crown=10)
row('sz_icbc', '深圳工商银行大厦', 'ICBC Shenzhen Tower', 'a79cacb9', 188.7, F('#7896a6', '#dbd7cc', fh=8, sp=.3, fin=4.5, fw=1, fd=.7), crown=8)
row('sz_szvc', '深圳湾创业投资大厦', 'Shenzhen Bay Venture Capital Tower', '7a2abf06', 202.4, F('#6f91a5', '#d4d9d9', fh=8.2, sp=.22, fin=4, fw=.6, fd=.7), crown=10)
row('sz_capital_plaza', '深创投广场', 'Shenzhen Capital Plaza', 'eb4fa114', 261, F('#7492a4', '#d0d7d9', fh=8.6, sp=.2, fin=4.2, fw=.6, fd=.8, mech=[(120, 125)]), crown=14, core=(.5, 8))
row('sz_ellipse_houhai', '（未命名）后海椭圆塔楼', 'Oval tower, Houhai (251 m, unnamed in sources)', '31478ee6', 251, F('#7797a8', '#dadedc', fh=8.4, sp=.24, fin=5, fw=.5, fd=.7, mech=[(122, 126)]), crown=12, rate=2)
row('sz_ruifu', '华润瑞府', 'CR Park Lane Manor tower', 'ec04787b', 246, F('#7e8f96', '#cfc3b2', fh=7.6, sp=.34, fin=5.5, fw=.9, fd=.6), crown=8, corner=3)
row('sz_hytera', '海能达全球总部大厦', 'Hytera HQ (SOM)', '65ba8373', 258, F('#7892a1', '#d6d9d6', fh=8.4, sp=.22, fin=4, fw=.6, fd=.8, mech=[(110, 114)]), crown=12)
row('sz_land_314', '（1栋）后海314米塔楼', 'Tower 1, Houhai (314 m)', 'a8884c98', 314, F('#7295a9', '#d2dadb', fh=8.6, sp=.18, fin=5, fw=.6, fd=.8, mech=[(100, 105), (206, 211)]), crown=18, core=(.5, 9), prof=[(0, 1), (250, 1), (314, .92)], rate=2)
row('sz_casc_a', '航天科技广场A座', 'CASC International Center', '3ffc82f3', 232, F('#6a8fa6', '#d0d8da', fh=8.2, sp=.22, fin=5, fw=.6, fd=.7, mech=[(110, 114)]), crown=10, core=(.5, 6))
row('sz_tianyin', '中国储能大厦', 'China Chuneng Tower', '1038b4a9', 289, F('#7298ae', '#d0d9db', fh=8.6, sp=.18, fin=4.5, fw=.6, fd=.8, mech=[(96, 100), (194, 198)]), crown=16, core=(.5, 8))
row('sz_crland_hq', '华润置地总部大厦', 'CR Land HQ (Dachong)', 'b850e3ce', 281, F('#6f91a6', '#d5dad9', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(92, 96), (188, 192)]), crown=16, core=(.5, 8))
row('sz_tencent_building', '腾讯大厦', 'Tencent Building', 'f47c5baf', 193, F('#6b95ae', '#d3dbdd', fh=8, sp=.22, fin=6, fw=.6, fd=.5, mech=[(92, 96)]), crown=14)
row('sz_zte_rd', '中兴通讯研发大楼', 'ZTE R&D Tower', 'ed540b9c', 165, F('#7698a9', '#dbdeda', fh=7.8, sp=.32, fin=6, fw=.9, fd=.5), crown=8)

@reg('sz_metro_tower', '深铁置业大厦', 'Shenzhen Metro Real Estate Tower (Chegongmiao)', 'd3bdd4b6', 268.8, 0, [CT, 'OSM building parts'], 'CTBUH', rate=3)
def szmc(m, c):
    P = c.parts(); T = P[0]['g']
    for p in P[1:]: podium(m, p['g'], 45, SILV(fin=6))
    cx, cy, L, W, a = obb(T); tower(m, chamf(L, W, 4, cx, cy, a), 268.8, F('#7093a8', '#d3d9da', fh=8.4, sp=.2, fin=4.2, fw=.7, fd=.8, mech=[(100, 105), (190, 195)]), crown=14, core=(.5, 8), prof=[(0, 1), (210, 1), (269, .92)], zex=(210,))

@reg('sz_kingkey_timemark', '京基滨河时代广场', 'KK ONE / Kingkey Riverfront Times Square', '58dd7a6e', 293, 0, [CT, 'OSM'], 'CTBUH/OSM', rate=4)
def kkone(m, c):
    g = c.fp('58dd7a6e'); cx, cy, L, W, a = obb(g); f = F('#6b8ea4', '#cfd8db', fh=8.4, sp=.18, jit=.08, mech=[(96, 100), (194, 198)]); o = np.array([cx, cy]); r0 = ring_of(g)
    rf = lambda z: (r0-o)*np.interp(z, [0, 200, 293], [1, 1, .9])+o; tower(m, r0, 293, f.but(fin=5, fw=.6, fd=.8, fc='#e3e8e9'), crown=22, prof=[(0, 1), (200, 1), (293, .9)], zex=(200,), slope=(a, 0))
    for p in ('6993f01c', '3b3c5041'): tower(m, c.fp(p), 200 if False else 292, F('#6d8a9b', '#d3d6d3', fh=8.2, sp=.24, fin=5, fw=.6, fd=.6, mech=[(98, 102), (196, 200)]), crown=12)
row('sz_donghai_a', '东海国际公寓A座', 'East Pacific Center Tower A', 'ac62bf58', 308.6, F('#7f959f', '#dcd9d0', fh=7.4, sp=.36, fin=6, fw=.9, fd=.6, mech=[(100, 104), (204, 208)]), crown=14, src=CT)
row('sz_donghai_b', '东海国际公寓B座', 'East Pacific Center Tower B', '003117c5', 260.9, F('#7f959f', '#dcd9d0', fh=7.4, sp=.36, fin=6, fw=.9, fd=.6, mech=[(100, 104), (180, 184)]), crown=12, src=CT)
row('sz_changfu_jinmao', '长富金茂大厦', 'Changfu Jinmao Tower', '6506552b', 303.8, F('#7195aa', '#cfd7da', fh=8.6, sp=.18, fin=4.4, fw=.6, fd=.9, mech=[(98, 103), (200, 205)]), crown=20, core=(.5, 9), prof=[(0, 1), (240, 1), (304, .88)], src=CT, zex=(240,))
row('sz_gd_landmark', '粤海置地大厦', 'Guangdong Land Tower', '332879b7', 303, F('#7395a8', '#d5dad8', fh=8.6, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(98, 103), (200, 205)]), crown=18, core=(.5, 9), src=CT)
row('sz_xincheng_cbd', '汇德大厦（深圳北站）', 'Huide Tower, Shenzhen North', '1542ad3c', 258, F('#7093a9', '#d2d9da', fh=8.4, sp=.2, fin=4.5, fw=.6, fd=.7, mech=[(120, 124)]), crown=14, core=(.5, 8))
row('sz_nanshan_zhigu', '南山智谷大厦', 'Nanshan Zhigu Tower', 'e6ff2eb0', 259, F('#7295a8', '#d2d8d8', fh=8.4, sp=.2, fin=4.5, fw=.6, fd=.7, mech=[(120, 124)]), crown=14, core=(.5, 8))
