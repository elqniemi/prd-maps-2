"""Futian second row: Upperhills, Hon Kwok, CMB, cultural buildings, convention centre, other skyline towers"""
from kit import *
from reg import reg
from tw import *
CT = 'CTBUH Skyscraper Center'

@reg('sz_upperhills', '深业上城', 'Shum Yip Upperhills (T1 388 m, T2 299 m)', 'fea76819', 388.1, 0, [CT, 'SOM', 'OSM'], 'CTBUH', rate=4)
def uh(m, c):
    f = F('#6f8fa3', '#c6ced1', fh=9, sp=.17, jit=.08); ed = '#dfe4e5'
    def one(g, H, st, mech):
        cx, cy, L, W, a = obb(g); o = np.array([cx, cy])
        def rf(z, L=L, W=W):                                         # notched corners; super columns read as two solid piers per face
            k = np.interp(z, [0, H*.55, H], [1, 1, .93]); l, w = L/2*k, W/2*k; n = 3.4; q = []
            for i, (p, q_) in enumerate([(l, w), (w, l), (l, w), (w, l)]): s = q_-n; q += [rot(np.array(v, float), 90*i) for v in [(p, -s), (p, -14.6), (p+.8, -14.2), (p+.8, -11.4), (p, -11.), (p, 11.), (p+.8, 11.4), (p+.8, 14.2), (p, 14.6), (p, s), (p-n, s)]]
            return rot(np.array(q), a)+o
        if min(L, W)/2 < 21:
            def rf(z, L=L, W=W):
                k = np.interp(z, [0, H*.55, H], [1, 1, .93]); return (chamf(L, W, 3.4, cx, cy, a)-o)*k+o
        ov = {i*11+j: (ed, METAL) for i in range(4) for j in (1, 2, 3, 5, 6, 7)} if min(L, W)/2 >= 21 else None
        z1 = H-st*3; m.wall(rf, 0, z1, f.but(mech=mech), [H*.55], ov); m.fins(rf, 0, z1, 3.0, .35, .6, '#e6ebec', METAL, [H*.55], minedge=8)
        m.poly(Polygon(rf(z1)), z1, '#98a3a8'); R = rf(z1)                # crown: three receding lantern tiers with fins
        for i in range(3):
            r = (R-o)*(1-.1*(i+1))+o; za, zb = z1+st*i, z1+st*(i+1); m.wall(r, za, zb, f.but(fh=st/2, sp=.12)); m.fins(r, za-1, zb+(0 if i == 2 else 1.2), 3.0, .5, .8, '#eef1f1', METAL, minedge=8); m.poly(Polygon(r), zb-(3 if i == 2 else 0), '#a3adb1')
    one(c.fp('fea76819'), 388.1, 11, [(92, 97), (186, 191), (282, 287)]); one(c.fp('f240b972'), 299.3, 8, [(96, 101), (196, 201)])
    podium(m, c.fp('0f923413'), 26); podium(m, c.fp('0de74b41'), 24, green=True)

@reg('sz_honkwok', '汉国城市商业中心', 'Hon Kwok City Center (SOM)', '9908a3a9', 329.4, 0, [CT, 'OSM'], 'CTBUH', rate=3)
def honkwok(m, c):
    g = c.fp('9908a3a9'); cx, cy, L, W, a = obb(g); o = np.array([cx, cy])
    def rf(z): ch = np.interp(z, [0, 329], [1.5, 9.5]); k = np.interp(z, [0, 200, 329], [1, 1, .93]); return (chamf(L, W, ch, 0, 0, 0)*k)@np.array([[np.cos(np.radians(a)), np.sin(np.radians(a))], [-np.sin(np.radians(a)), np.cos(np.radians(a))]])+o
    m.wall(rf, 0, 315, F('#7296ac', '#cfd5d6', fh=8.4, sp=.2, mech=[(88, 92), (170, 175), (250, 254)]), [100, 200, 260]); m.fins(rf, 0, 327, 3.4, .5, .75, '#e4e6e3', METAL, [100, 200, 260, 315], minedge=12); m.poly(Polygon(rf(315)), 315, '#98a3a7'); m.box(cx, cy, 315, 324, L*.5, W*.5, a, ('#b0b9bc', MATTE)); m.loft([rf(315), rf(329.4)], [315, 329.4], '#8eabbb', GLASS); m.loft([rf(315), rf(329.4)], [315, 329.4], '#a8b4b9', METAL, flip=True)

@reg('sz_cmb_tower', '招商银行大厦', 'China Merchants Bank Tower', 'ff9caba6', 237, 0, [CT, 'Lee/Timchula Architects', 'OSM building parts'], 'CTBUH 237 m', rate=4)
def cmb(m, c):
    P = c.parts(); m.prism(P[1]['g'], 0, 34.6, F('#6f8e9e', '#d8d6cd', fh=8, sp=.4, fin=7, fw=1.1, fd=.6), '#c1c3be', 1.5); cx, cy, L, W, a = obb(P[0]['g']); o = np.array([cx, cy]); S = 46.
    def rf(z):                                                        # square base → octagon waist → flared crown
        h = np.interp(z, [0, 34, 60, 150, 200, 237], [23, 23, 22.6, 20.2, 20.4, 25.5]); ch = np.interp(z, [0, 60, 150, 200, 237], [1.5, 2, 10.5, 10.5, 3]); return rot(chamf(2*h, 2*h, ch), a)+o
    f = F('#5f8297', '#d5dadb', fh=8, sp=.26, jit=.07, mech=[(120, 124)]); m.wall(rf, 34, 229, f, [60, 150, 200]); m.fins(rf, 34, 235, 4.6, .8, .6, '#e6e7e4', METAL, [60, 150, 200], minedge=9, edges=[1, 3, 5, 7]); m.poly(Polygon(rf(229)), 229, '#93a1a8'); m.loft([rf(229), rf(237)], [229, 237], '#dfe3e3', METAL); m.loft([rf(229), rf(237)], [229, 237], '#b9c1c4', METAL, flip=True); m.box(cx, cy, 229, 234, 20, 20, a, ('#aab3b7', MATTE))

@reg('sz_bay_smart_plaza', '湾区智慧广场A座', 'Bay Area Smart Plaza Tower A', '05bdc70d', 358.1, 0, [CT, 'OSM'], 'CTBUH; topped out', rate=3, note='façade generic')
def basp(m, c): tower(m, c.fp('05bdc70d'), 358.1, F('#7299b0', '#cfd8db', fh=9, sp=.18, fin=4.2, fw=.5, fd=.7, mech=[(110, 114), (232, 237)]), crown=16, core=(.5, 9), prof=[(0, 1), (240, 1), (358, .9)], zex=(240,))

@reg('sz_convention_center', '深圳会展中心', 'Shenzhen Convention & Exhibition Center (gmp)', '1f002eeb', 60, 1, ['gmp', 'OSM building parts'], 'gmp: 60 m', rate=4)
def szcec(m, c):
    g = c.fp('1f002eeb'); P = c.parts(); cx, cy, L, W, a = obb(g); w = '#e9ebe9'; f = F('#7ea2b5', '#dfe4e4', fh=7, sp=.18, jit=.06)
    m.prism(g, 0, 18, f.but(fin=15, fw=1.2, fd=1, fc=w), '#d9dcda', 0); q = [p for p in P if p['g'].area < 40000]; bar = max(P, key=lambda p: (p['h'] or 0)); G = bar['g']; bx, by, BL, BW, ba = obb(G) if G.area < .5*g.area else (cx, cy+W*.02, L*.68, 58, a)
    # vaulted glazed hall: long shallow glass vault carried by white box girders across the block
    n = 15; t = np.linspace(-1, 1, n); prof = np.column_stack([t*W*.47, 18+16*(1-abs(t)**2.6)]); K = 19; X = np.linspace(-L*.495, L*.495, K); U = np.array([[*(rot([x, y], a)+[cx, cy]), z] for x in X for y, z in prof]).reshape(K, n, 3); keep = shapely.contains_xy(g.buffer(6), U[..., 0], U[..., 1])
    ok = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]; V = U.reshape(-1, 3); F0 = []; C0 = []
    for i in range(K-1):
        for j in range(n-1):
            if ok[i, j]: A = i*n+j; F0 += [[A, A+n, A+n+1], [A, A+n+1, A+1]]; C0 += [rgb('#b8d0db' if 3 <= j < n-4 else '#d6dddd')]*2
    m.add(V, F0, np.array(C0, float), GLASS)
    for x in np.linspace(-L*.49, L*.49, 19):
        L_ = [np.array([*(rot([x, y], a)+[cx, cy]), z+1.6]) for y, z in prof]; L_ = [p for p in L_ if shapely.contains_xy(g.buffer(4), p[0], p[1])]
        for u, v in zip(L_[:-1], L_[1:]):
            if np.hypot(*(u-v)[:2]) < W*.1: m.beam(u, v, 1.6, 2.2, w)
    m.wall(rect(BL, BW, bx, by, ba), 34, 60, f.but(fh=5.2, sp=.3)); m.poly(Polygon(rect(BL, BW, bx, by, ba)), 34, '#a8b2b5', up=False); m.poly(Polygon(rect(BL, BW, bx, by, ba)), 60, '#cdd3d3'); m.fins(rect(BL, BW, bx, by, ba), 34, 60, 15, .9, .8, w)
    for x in np.linspace(-BL*.46, BL*.46, 10):
        for s in (-1, 1): p = rot([x, s*BW*.44], ba)+[bx, by]; m.tube([[*p, 0], [*p, 34]], 1.4, w)
    m.plant(Polygon(rect(BL, BW, bx, by, ba)), 60, 6, 3)

def glass_wave(m, x0, ys, ye, zt, amp, xf, n=26, flip=False):         # undulating glass curtain on the Hongli side
    t = np.linspace(0, 1, n); P = np.array([[[xf(y)+amp*np.sin(u*np.pi*4.2)*(1-k)*1., y, zt*k] for u, y in zip(t, ys+(ye-ys)*t)] for k in (0, .33, .66, 1)]); return P
@reg('sz_library_concert', '深圳图书馆·深圳音乐厅', 'Shenzhen Library & Concert Hall (Isozaki)', '7450db31', 44, 1, ['Arata Isozaki', 'OSM building parts'], 'OSM parts', rate=4)
def libmus(m, c):
    c.fp('43657aa1'); c.fp('ba060000'[:4])
    for pre, tree in (('7450', '#e3b64a'), ('4365', '#d9a634')):
        g = c.fp(pre); cx, cy, L, W, a = obb(g); P = c.parts(pre)
        for p in P:
            q = p['g']; h = p['h'] or 14; z0 = p['h0'] or 0; st = q.area/ max(1, q.convex_hull.area); ql = obb(q); slim = ql[3] < 16
            if p['rs'] == 'skillion' and (p['rh'] or 0) > 2:
                r = ring_of(q); rh = min(p['rh'], h-3); u = np.array([1., 0]); t = lambda x, y: np.clip((x-q.bounds[0])/(q.bounds[2]-q.bounds[0]), 0, 1); slopewall(m, r, z0, lambda x, y: h-rh*t(x, y), F('#93b9c9', '#d3dcdf', fh=6, sp=.15)); m.poly(q, lambda x, y: h-rh*t(x, y), '#a9c8d4', GLASS)
            else: m.prism(q, z0, h, ('#43494d', MATTE) if slim and W and ql[2] > 90 else F('#84a9ba', '#c9d2d5', fh=8, sp=.2, cell=9), '#c6cac8' if h < 30 else '#555b5e', 1)
        # crystal polyhedra entrances (gold trees = concert hall, silver = library)
        s = 1 if pre == '7450' else -1; p = np.array([cx+4, cy+s*(L/2-10)]); r = ring_of(Polygon(rot(np.array([[-15, -13], [14, -15], [17, 6], [2, 15], [-14, 9]]), 0)+p)); m.loft([r, scale(r, .8, o=p)+[2, 0]], [0, 21], '#a5c9d6', GLASS); m.cone(scale(r, .8, o=p)+[2, 0], 21, (*(p+[-3, 2]), 31), '#b8d6e0', GLASS)
        for i in range(4): m.tube([[*(p+[-6+4*i, -4]), 0], [*(p+[-7+4.5*i, -3]), 24]], .5, tree if pre == '4365' else '#d8dcdd')
    m.prism(c.fp('ba06'), 0, 8, ('#cfcfc8', MATTE), '#c4c4bd')

@reg('sz_book_city', '深圳书城中心城', 'Shenzhen Book City (Central)', '51c3b4fa', 14, 1, ['OSM building parts'], 'OSM', rate=3)
def bookcity(m, c):
    for p in c.parts():
        g = p['g']; h = max(p['h'] or 10, 9); m.prism(g, 0, h, F('#7e9199', '#cfcabe', fh=5, sp=.5, fin=9, fw=1.1, fd=.7), '#a9bb8c', 1, rm=FOLIAGE); cx, cy, L, W, a = obb(g)
        if g.area > 3000:
            for s in (-1, 1): q = Polygon(rect(L*.9, 9, *(rot([0, s*W*.36], a)+[cx, cy]), a)).intersection(g.buffer(-2)); m.poly(q, h+.2, '#d8d2c4')
            for t in np.linspace(-.35, .35, 4): m.box(*(rot([t*L, 0], a)+[cx, cy]), h, h+4, 12, 16, a, F('#9cc0cf', '#dfe4e4', fh=4, sp=.15), '#a8ccd9')

@reg('sz_mocape', '深圳市当代艺术与城市规划馆', 'MOCAPE (Coop Himmelb(l)au)', 'd6380f1b', 40, 0, ['Coop Himmelb(l)au', 'OSM'], 'OSM 40 m', rate=4)
def mocape(m, c):
    g = c.fp('d6380f1b').simplify(1.); r = ring_of(resample(ring_of(g), 60)); o = cen(r); rnd = m.rng; ang = np.arctan2(*(r-o).T[::-1]); st = '#c9cdce'
    def rf(z): k = 1+.05*np.sin(z/40*2.6+ang*2)*np.sin(z/40*np.pi)-.05*(z/40)**2; return (r-o)*k[:, None]+o
    zs = [0, 5, 12, 20, 28, 35]; m.loft([rf(z) for z in zs], zs, np.array([rgb(x) for x in ('#7f9199', '#a9b6bb', st, '#b5bfc3', st)]), np.array([1, 1, 2, 2, 2])); T = rf(35)
    zz = lambda x, y: 36+4*np.sin((x-o[0])/38)*np.cos((y-o[1])/46); m.loft([T, T], [35, zz(T[:, 0], T[:, 1])], st, METAL)
    X, Y = np.linspace(g.bounds[0], g.bounds[2], 26), np.linspace(g.bounds[1], g.bounds[3], 26); PT = Polygon(T); X, Y = np.meshgrid(X, Y); pts = np.column_stack([X.ravel(), Y.ravel()]); pts = pts[shapely.contains_xy(PT.buffer(-2), pts[:, 0], pts[:, 1])]; A = np.vstack([T, pts]); from scipy.spatial import Delaunay
    D = Delaunay(A).simplices; ce = A[D].mean(1); D = D[shapely.contains_xy(PT, ce[:, 0], ce[:, 1])]; v = A[D]; s = (v[:, 1, 0]-v[:, 0, 0])*(v[:, 2, 1]-v[:, 0, 1])-(v[:, 1, 1]-v[:, 0, 1])*(v[:, 2, 0]-v[:, 0, 0]); D[s < 0] = D[s < 0][:, ::-1]; V = np.column_stack([A, zz(A[:, 0], A[:, 1])]); cc = np.repeat(np.array([rgb('#c4cacc')], float), len(D), 0)*(1+rnd.uniform(-.05, .05, (len(D), 1))); ce = A[D].mean(1); sk = (abs(np.sin(ce[:, 0]/13)) > .93) & (abs(ce[:, 1]-o[1]) < 50); cc[sk] = rgb('#7fa4b6'); m.add(V, D, cc, np.where(sk, GLASS, METAL))
    # the cloud breaking through the west façade
    p = o+[-52, -6]; m.revolve([(3, 6), (9, 9), (13, 15), (13.5, 21), (10, 27), (4, 30)], '#e6eaeb', METAL, 18, *p); m.ledge(rf(20), 19, 21, .6, '#e2e5e5')

@reg('sz_childrens_palace', '深圳市少年宫', "Shenzhen Children's Palace", '9e8da844', 40, 1, ['OSM building parts'], 'OSM', rate=4)
def cpal(m, c):
    for p in c.parts():
        g, h = p['g'], p['h'] or 12; f = F('#6fa0b5', '#d6dcdc', fh=7, sp=.25, cell=10)
        if p['rs'] == 'dome': r = obb(g)[2]/2; o = cen(g); rh = min(p['rh'] or r, h-.5); m.wall(ring_of(g), 0, h-rh, f); m.revolve([(r*np.cos(t), h-rh+rh*np.sin(t)) for t in np.linspace(0, np.pi/2, 9)], '#a9cad6', GLASS, 32, *o)
        elif p['rs'] == 'skillion' and (p['rh'] or 0) > 1:
            r = ring_of(g); b = g.bounds; t = lambda x, y: np.clip((x-b[0]+y-b[1])/(b[2]-b[0]+b[3]-b[1]), 0, 1); rh = p['rh']; slopewall(m, r, 0, lambda x, y: h-rh*t(x, y), f); m.poly(g, lambda x, y: h-rh*t(x, y), '#cdd5d6', METAL)
        else: m.prism(g, p['h0'] or 0, h, f, '#c3c9c8', 1)

# ---- towers of the central axis ------------------------------------------------------------------------------------
def row(slug, zh, en, anchor, h, f, src='OSM', rate=3, pod=(), **k):
    def fn(m, c):
        g = c.fp(anchor)
        for p, ph in pod: podium(m, c.fp(p), ph)
        tower(m, g, h, f, **k)
    reg(slug, zh, en, anchor, h, 1, ['OSM'] if src == 'OSM' else [src, 'OSM'], src, rate=rate)(fn)
row('sz_taiping', '太平金融大厦', 'Taiping Finance Tower', '4447d9e4', 228, F('#6e93a8', '#d9dddc', fh=9, sp=.2, fin=4.5, fw=1.0, fd=1.1, fc='#e8e8e3', mech=[(108, 112)]), crown=9, core=(.5, 6))
row('sz_bosera', '基金大厦', 'Southern Bosera Fund Tower (Hollein)', 'd2bbc239', 208, F('#6b8a99', '#c3c9ca', fh=8, sp=.25, mech=[(58, 64), (100, 106), (146, 152)], mc='#8aa56b'), crown=8, core=(.45, 5))
row('sz_newworld', '新世界中心', 'New World Center', 'e9cc323c', 238, F('#5f86a0', '#cdd6da', fh=8, sp=.2, fin=6, fw=.6, fd=.6, mech=[(110, 114)]), crown=20, prof=[(0, 1), (200, 1), (238, .78)], pod=[('f5061825', 26)], zex=(200,))
row('sz_jiangsu', '江苏大厦', 'Jiangsu Tower', 'f564c924', 208, F('#6b8ea3', '#d5d9d7', fh=7.6, sp=.3, fin=7, fw=1.2, fd=.6), crown=12, prof=[(0, 1), (180, 1), (208, .8)], pod=[('b4e1991c', 40)], zex=(180,))
row('sz_rongchao_a', '荣超中心A座', 'Rongchao Centre A', 'ce11b9ce', 193, SILV(fin=5, fw=.7, fd=.6), crown=7)
row('sz_noble', '诺德中心', 'Noble Center', 'ef67ba25', 193.2, DARK(fin=5, fw=.6, fd=.6, fc='#c9cfd1'), crown=8)
row('sz_anlian', '安联大厦', 'Anlian Tower', '7add0ea3', 162, F('#7f9bab', '#dcdcd4', fh=8, sp=.35, mech=[(40, 44), (76, 80), (112, 116)], mc='#7a9a5e'), crown=6)
row('sz_ccb', '深圳建设银行大厦', 'China Construction Bank Tower', '26944dc0', 214, BLUE(fin=4.5, fw=.7, fd=.8, fc='#dfe4e5', mech=[(104, 108)]), crown=12)
row('sz_guangdian', '广电金融中心', 'Guangdian Financial Centre', '07c5e27b', 230, F('#7c98a8', '#d8d6cd', fh=8.4, sp=.22, fin=3.6, fw=1.0, fd=.9, fc='#e2dfd5', mech=[(112, 116)]), crown=14, core=(.5, 8))
row('sz_kerry2', '嘉里建设广场二期', 'Kerry Plaza II', '0fb59412', 200, BLUE(fin=6, fw=.5, fd=.5), crown=8)
row('sz_pa_pcic', '平安财险大厦', 'Ping An P&C Tower', '79dd6746', 220, F('#6f8fa4', '#cfd5d6', fh=8, sp=.2, fin=4, fw=.6, fd=.8, mech=[(106, 110)]), crown=10, core=(.5, 6))
row('sz_xinxi', '信息枢纽大厦', 'Information Hub Tower', 'f12f72a3', 219, F('#5e85a0', '#c7d0d4', fh=8, sp=.24, fin=8, fw=1, fd=.6), crown=14, prof=[(0, 1), (195, 1), (219, .8)], zex=(195,))
row('sz_shangri_la', '深圳福田香格里拉大酒店', 'Futian Shangri-La', 'a675e252', 191, F('#8b9598', '#d8cdb6', fh=7, sp=.36, fin=5, fw=1.1, fd=.5), crown=10, pod=[('777ec110', 24)])
row('sz_gemdale', '金地中心', 'Gemdale Tower', '6143bc26', 168.9, SILV(fin=6, fw=.8, fd=.6), crown=6)
row('sz_zhongzhou', '中洲大厦', 'Zhongzhou Tower (Marriott)', '611331e0', 200, F('#6b8fa6', '#d8dad5', fh=8, sp=.28, fin=5, fw=.9, fd=.7), crown=12, corner=4)

@reg('sz_great_china', '大中华国际交易广场', 'Great China International Exchange Square', '3449c6c2', 195, 1, ['OSM'], 'OSM', rate=4)
def gchina(m, c):
    f = F('#5e8da3', '#d7dad6', fh=7.8, sp=.26, jit=.07, mech=[(98, 102)]); podium(m, c.fp('3449c6c2'), 36); podium(m, c.fp('1acb'), 14); g = c.fp('822bc038'); m.wall(ring_of(g), 0, 184, f); m.fins(ring_of(g), 36, 184, 7, .8, .6, '#e6e8e4', minedge=9); m.poly(g, 184, '#9aa8ad'); cx, cy, L, W, a = obb(g)
    for x, h in ((-L*.36, 191), (L*.36, 191), (0, 195)): p = rot([x, W*.08], a)+[cx, cy]; q = Polygon(rect(30 if x else 46, 26, *p, a)).intersection(g); m.prism(q, 184, h, f.but(fh=4), '#a9b5b9', 1)
    for p in ('a6c8', 'e278'): t = c.fp(p); podium(m, t, 98, f.but(fin=7, fw=.8, fd=.6))

@reg('sz_huanggang_center', '卓越皇岗世纪中心', 'Excellence Huanggang Century Center', 'ef25a3e7', 280, 0, [CT, 'OSM'], 'CTBUH/OSM', rate=4)
def ehc(m, c):
    f = F('#6b8a9c', '#c8cfd1', fh=8.4, sp=.2, jit=.09, fin=4.2, fw=.5, fd=.8, fc='#dce1e2', mech=[(90, 94), (186, 190)]); podium(m, c.fp('18856000'[:4]) if False else c.fp('ef25'), 5)
    for p, h, s in (('ef25', 280, 90), ('2767', 250, -90)):
        g = c.fp(p); cx, cy, L, W, a = obb(g); r = resample(ring_of(g), 40) if False else ring_of(g); tower(m, r, h, f.but(mech=[(z, z+4) for z in np.arange(88, h-30, 92)]), crown=15, slope=(s, 14))
row('sz_exc_178', '卓越世纪中心4号楼', 'Excellence Century Center 4', 'd0709a79', 180, DARK(fin=5, fw=.5, fd=.6, fc='#cfd6d8'), crown=6)
row('sz_xiandai', '卓越世纪中心3号楼', 'Excellence Century Center 3', 'e389cf47', 218, DARK(fin=5, fw=.5, fd=.6, fc='#cfd6d8'), crown=10, slope=(0, 8))
row('sz_dinghe', '鼎和大厦', 'Dinghe Tower', 'd30ea134', 230.9, F('#74909f', '#d9d6cc', fh=8, sp=.24, fin=3.8, fw=1.1, fd=.8, fc='#e4e0d5', mech=[(112, 116)]), crown=12, pod=[('318975b4', 22)])

@reg('sz_press_tower', '深圳特区报业大厦', 'Shenzhen Special Zone Press Tower', '6b687102', 262, 0, [CT, 'OSM building parts'], 'CTBUH 262 m (OSM 260)', rate=4)
def press(m, c):
    P = [p for p in c.parts() if p['h']]; f = F('#5f8fa3', '#d3dadb', fh=8, sp=.24, jit=.07, mech=[(100, 104)]); Q = sorted(c.parts(), key=lambda p: -(p['h'] or 0))
    for p in Q:
        h = p['h'] or 26; g = p['g']
        if h > 200:
            r = ring_of(g); o = cen(r); m.wall(r, 0, 196, f); m.fins(r, 26, 200, 7, .7, .6, '#e3e8e8', minedge=9); m.poly(g, 196, '#9db0b7')
            for k, a, b in ((.82, 196, 210), (.6, 210, 222), (.34, 222, 230)): q = scale(r, k, o=o); m.wall(q, a, b, f.but(fh=5)); m.poly(Polygon(q), b, '#aebfc5')
            m.revolve([(5.2, 230), (6.5, 233), (5.2, 236), (1.4, 237), (1.1, 250), (.3, 262)], '#e7ebec', METAL, 14, *o)
        else: m.prism(g, 0, h, f.but(fin=7, fw=.9, fd=.5), '#b9bfbd', 1.2)
row('sz_cmb_sz_branch', '招商银行深圳分行大厦', 'CMB Shenzhen Branch', 'f7c68f72', 178.9, F('#6f8c9c', '#cfd3d1', fh=8, sp=.25, fin=4.5, fw=.8, fd=.8), crown=8)
row('sz_avic', '中航中心', 'AVIC Center', '09a4fd00', 216, F('#7193a8', '#d1d8da', fh=8, sp=.22, fin=5, fw=.6, fd=.7, mech=[(104, 108)]), crown=12, core=(.5, 7), corner=3)
row('sz_bocom', '交通银行大厦', 'Bank of Communications Tower', 'befa1b76', 254, F('#6d8ea2', '#cbd3d6', fh=8.4, sp=.2, fin=4, fw=.6, fd=.8, mech=[(84, 88), (170, 174)]), crown=14, core=(.5, 8))
row('sz_citic', '中信国际大厦', 'CITIC International', 'dbab6743', 248, F('#6b8da6', '#d2d8d9', fh=8.4, sp=.2, fin=5, fw=.6, fd=.7, mech=[(120, 124)]), crown=14, core=(.5, 8))
row('sz_guosen', '国信证券大厦', 'Guosen Securities Tower', '3795f51f', 228, F('#7697a8', '#dde0dc', fh=8, sp=.3, fin=5, fw=.9, fd=.6), crown=16, prof=[(0, 1), (205, 1), (228, .85)], zex=(205,))
row('sz_futian_225', '（未命名）金田路南塔楼', 'Tower, Jintian Rd S (unnamed in sources)', 'c018c2cc', 225, BLUE(fin=5, fw=.5, fd=.6), crown=10, rate=2)
