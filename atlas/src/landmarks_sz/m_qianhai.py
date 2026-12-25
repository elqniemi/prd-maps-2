"""Qianhai, Bao'an centre, Shekou, OCT, Bantian."""
from tw import *
from reg import reg
from m_futian2 import row
CT = 'CTBUH Skyscraper Center'
def lattice(m, rf, z0, z1, n, rings, w, c, d=None, diag=False):
    """open steel crown: n ribs + horizontal rings (+ diagonals) on a varying ring"""
    zs = np.linspace(z0, z1, rings+1); R = [resample(rf(z), n) for z in zs]; Q = [np.column_stack([r, np.full(n, z)]) for r, z in zip(R, zs)]
    for i in range(n):
        for a in range(rings):
            m.beam(Q[a][i], Q[a+1][i], w, d or w, c)
            if diag: m.beam(Q[a][i], Q[a+1][(i+(1 if (a+i) % 2 else -1)) % n], w*.7, w*.7, c)
    for q in Q[1:]:
        for i in range(n): m.beam(q[i], q[(i+1) % n], w*.8, w*.8, c)

@reg('sz_one_excellence', '前海卓越金融中心', 'One Excellence, Qianhai', '1c0800d1', 283.8, 1, ['OSM', 'CTBUH'], 'OSM', '8-tower cluster; heights of the unlabelled low blocks estimated from levels.', 4)
def oneexc(m, c):
    f = F('#6d8fa6', '#d3dadc', fh=8.4, sp=.18, fin=4.2, fw=.6, fd=.8, mech=[(96, 100), (190, 194)])
    tower(m, c.fp('1c08'), 283.8, f, crown=16, core=(.5, 8), corner=2); tower(m, c.fp('fe50'), 200.4, f, crown=12, core=(.5, 6), corner=2)
    for p in ('0194', '2768', '6886', 'de74'):
        b = next(b for b in c.near(330) if b['id'].startswith(p)); h = b['h'] or (b['fl'] or 3)*4.2; g = c.fp(b['id'][:8])
        tower(m, g, h, f.but(mech=[]), crown=8) if h > 60 else m.prism(g, 0, h, f.but(sp=.4, mech=[], fin=8), '#b9beba', 1.2)
    g = c.fp('8ee2').buffer(0); m.prism(g, 0, 10, F('#8fa8b4', '#d8d8d2', fh=5, sp=.35), '#c6c8c2', 1); m.poly(g.buffer(-5), 10.15, '#8eaa74', FOLIAGE)

@reg('sz_uniway', '前海壹方汇·嘉里前海中心A座', 'Uniway Qianhai Tower A', '019998e3', 299.4, 1, ['OSM', 'CTBUH'], 'OSM', '', 3)
def uniway(m, c):
    tower(m, c.fp('0199'), 299.4, F('#7096ac', '#cfd8db', fh=8.6, sp=.17, fin=4.4, fw=.6, fd=.9, mech=[(98, 103), (200, 205)]), crown=20, core=(.5, 9), corner=3, prof=[(0, 1), (240, 1), (299.4, .93)], zex=(240,))
    g = c.fp('3923'); P = [p for p in c.parts('3923') if p['g'].area > 200]
    podium(m, g.difference(c.fp('fd18')).buffer(0), 18, F('#8fa7b2', '#ddd9cf', fh=6, sp=.35, fin=9, fw=1.2, fd=.6), plant=5); m.poly(P[0]['g'].buffer(-9).intersection(g), 18.2, '#8ba872', FOLIAGE)
    b = next(b for b in c.near(200) if b['id'].startswith('fd18')); tower(m, c.fp('fd18'), b['h'] or (b['fl'] or 25)*4, SILV(fin=4.5), crown=8)

@reg('sz_cr_qianhai', '华润前海中心', 'China Resources Qianhai Center (MixC)', '30b68828', 291.5, 1, ['OSM', 'CTBUH'], 'OSM', 'Includes Qianhai Life tower 291.5 m on the same mall block.', 4)
def crqh(m, c):
    f = F('#7297ad', '#d8dedf', fh=8.4, sp=.2, fin=4.2, fw=.7, fd=.9, mech=[(98, 102), (196, 200)])
    g = c.fp('30b6').buffer(0); m.prism(g, 0, 26, F('#90a7b1', '#e0dccf', fh=6.5, sp=.38, fin=10, fw=1.4, fd=.6), '#c9c9c2', 1.4)
    r = g.buffer(-12)
    for k, a in enumerate(np.linspace(-110, 110, 5)): m.poly(Polygon(ellipse(17, 11, 24, a, -8, 15*k)).intersection(r), 26.4, '#89a86f' if k % 2 else '#a9c2cc', FOLIAGE if k % 2 else GLASS)
    m.plant(r, 26, 6, 5, seed=5); m.prism(c.fp('20f3').buffer(0).difference(g), 0, 14, F('#9ab0b8', '#e3dfd4', fh=5, sp=.3), '#cfd0c8', 1)
    tower(m, c.fp('0815'), 291.5, f.but(g='#6d8ea6'), crown=18, core=(.5, 9), corner=3, prof=[(0, 1), (230, 1), (291.5, .92)], zex=(230,)); tower(m, c.fp('8e6f'), 224.3, f, crown=13, core=(.5, 6), corner=2); tower(m, c.fp('6dd0'), 242, f, crown=14, core=(.5, 6), corner=2)
    for p in ('5522', '92f2'):
        b = next(b for b in c.near(350) if b['id'].startswith(p)); tower(m, c.fp(p), b['h'] or (b['fl'] or 25)*4, WHITE(fin=5), crown=6)

@reg('sz_shimao_qianhai', '前海世茂金融中心', 'Shimao Qianhai Center (Gensler)', 'e7e59526', 300, 0, ['Gensler / ArchDaily 992809'], 'architect (~300 m; OSM tag 330 m not followed)', 'Two interlocked volumes, plan twists 45 deg base to roof and tapers.', 5)
def shimao(m, c):
    g = c.fp('e7e5'); cx, cy, L, W, a = obb(g); H = 300; f = F('#6f95ab', '#dfe5e6', fh=7.8, sp=.2, jit=.05, cell=0); n = 13
    def half(s):                                                          # one L/half volume: rectangle side s
        q = []; x0, x1 = (0.9, L/2) if s > 0 else (-L/2, -.9); y = W/2
        for (p0, p1) in (((x0, -y), (x1, -y)), ((x1, -y), (x1, y)), ((x1, y), (x0, y)), ((x0, y), (x0, -y))): q += [np.array(p0)+(np.array(p1)-p0)*t for t in np.arange(6)/6]
        return np.array(q)
    for s, top in ((1, 300), (-1, 286)):
        r0 = half(s); rf = lambda z, r0=r0: rot(r0*np.interp(z, [0, 60, H], [1, .985, .86]), a-45*z/H)+[cx, cy]; ex = tuple(np.linspace(8, top-4, 30)); m.wall(rf, 0, top, f)
        m.fins(rf, 0, top, 4.6, .5, .8, '#e9eeee', METAL, ex, minedge=2.5); m.poly(Polygon(rf(top-9)), top-9, '#9aa3a5'); m.loft([rf(top-9), rf(top)], [top-9, top], '#c3cccf', METAL, flip=True); q = Polygon(rf(top-9)).buffer(-6); m.prism(q, top-9, top-3, ('#a9b0b0', MATTE), '#b5baba')

@reg('sz_kingboard', '建滔总部大厦', 'Kingboard HQ', '13db6201', 220, 1, ['OSM building parts'], 'OSM', '', 3)
def kingb(m, c):
    f = F('#7093a8', '#cfd6d8', fh=8.2, sp=.22, fin=4.4, fw=.6, fd=.7, mech=[(104, 108)]); hs = {0: 220, 1: 204, 2: 196}
    for i, p in enumerate(sorted(c.parts(), key=lambda p: -p['g'].area)): tower(m, p['g'], hs.get(i, 196), f, crown=8)
row('sz_qh_268', '（未命名）桂湾268米塔楼', 'Guiwan tower (268 m, unnamed in sources)', '30e40f3b', 268, F('#7295a9', '#d2dadb', fh=8.6, sp=.18, fin=4.6, fw=.6, fd=.8, mech=[(96, 100), (186, 190)]), crown=16, core=(.5, 8), corner=2, rate=2)
row('sz_qh_ec56', '（未命名）桂湾180米塔楼', 'Guiwan tower (180 m, unnamed in sources)', 'ec569dc2', 180, F('#7b98a7', '#d8dbd6', fh=8.2, sp=.26, fin=4.6, fw=.6, fd=.6), crown=8, rate=2)
row('sz_qh_177c_n', '桂湾北塔（220米）', 'Guiwan North Tower', '177cc106', 220, F('#7095aa', '#d5dbda', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.7, mech=[(108, 112)]), crown=12, core=(.5, 6), rate=2)
row('sz_qh_b081_s', '桂湾南塔（130米）', 'Guiwan South Tower', 'b081332a', 130, F('#7c99a8', '#dadcd6', fh=8, sp=.28, fin=4.6, fw=.7, fd=.6), crown=6, rate=2)
row('sz_qh_54c7_n', '桂湾北塔（230米）', 'Guiwan North Tower (230 m)', '54c7879d', 230, F('#6c91a8', '#d0d8da', fh=8.4, sp=.18, fin=4.4, fw=.6, fd=.8, mech=[(112, 116)]), crown=14, core=(.5, 7), corner=2, rate=2)
row('sz_qh_cf8b_s', '桂湾南塔（168米）', 'Guiwan South Tower (168 m)', 'cf8b8cef', 168, F('#6c91a8', '#d0d8da', fh=8.4, sp=.18, fin=4.4, fw=.6, fd=.8), crown=9, corner=2, rate=2)
row('sz_qh_a_tower', '前湾A塔（238.5米）', 'Qianwan Tower A', '11518696', 238.5, F('#7396a9', '#d6dcda', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(114, 118)]), crown=14, core=(.5, 7), rate=2)
row('sz_qh_talent_a', '前海国际人才港A座', 'Qianhai Talent Hub A', '9c2184ad', 178.2, F('#7798a9', '#dadeda', fh=8.2, sp=.24, fin=4.4, fw=.6, fd=.7), crown=9, corner=6, rate=3)
row('sz_qh_talent_b', '前海国际人才港', 'Qianhai International Talent Hub', '5742f7f6', 137.7, F('#7798a9', '#dadeda', fh=8.2, sp=.24, fin=4.4, fw=.6, fd=.7), crown=8, corner=6, rate=3)
row('sz_oct_baochen', '华侨城·宝辰', "OCT Baochen, Bao'an", 'f9611ba1', 230, F('#7497ab', '#d5dada', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.7, mech=[(112, 116)]), crown=14, core=(.5, 7))
row('sz_baoan_80242', '宝安东座（230米）', "Bao'an East Tower (230 m)", '80242cc2', 230, F('#7497ab', '#d5dada', fh=8.2, sp=.22, fin=4.2, fw=.6, fd=.7), crown=12, rate=2)
row('sz_prince_grand', '太子湾250米塔楼', 'Prince Bay tower (250 m)', '780c128b', 250, F('#87979e', '#dcd6ca', fh=7.2, sp=.36, fin=5, fw=.8, fd=.6, mech=[(120, 124)]), crown=10, pod=[('aa47fc38', 18)], rate=2)

@reg('sz_prince_bay', '太子湾大厦', 'China Merchants Prince Bay Tower', 'e355ac78', 374, 0, [CT, 'news.qq.com 2026-07-09 (topping out)'], 'CTBUH', 'Topped out July 2026; lighthouse crown of exposed steel about 90 m high. Footprint assigned by position/shape (unnamed in OSM).', 4)
def princebay(m, c):
    g = c.fp('e355'); r = resample(ring_of(g), 40); o = cen(r); H, zc = 374, 284; k = lambda z: np.interp(z, [0, 120, 284, 340, 374], [1, 1, .93, .82, .74]); rf = lambda z: (r-o)*k(z)+o
    ex = (60, 120, 180, 230, 284); m.wall(rf, 0, zc, F('#6b93ab', '#d6dee0', fh=8.6, sp=.17, jit=.06, mech=[(94, 98), (186, 190)])); m.fins(rf, 0, zc, 3.4, .55, 1.1, '#eef1ef', METAL, ex, minedge=99); m.poly(Polygon(rf(zc)), zc, '#a7b0b1')
    ci = lambda z: (r-o)*k(z)*.5+o; m.wall(ci, zc, 352, F('#9fb9c4', '#e3e7e5', fh=8, sp=.25)); m.poly(Polygon(ci(352)), 352, '#c9cfce'); lattice(m, rf, zc, H, 20, 6, 1.0, '#f2f4f2', 1.6, diag=True); m.poly(Polygon(rf(H)).difference(Polygon(rf(H)).buffer(-1.6)), H, '#f2f4f2', METAL)
    m.revolve([(6, 352), (6, 362), (3, 366)], '#f6e7b0', LIGHT, 16, *o)

@reg('sz_cm_tower', '招商局广场', 'China Merchants Tower, Shekou (SOM)', 'cc10a167', 211, 1, [CT, 'OSM'], 'OSM/CTBUH', '', 4)
def cmt(m, c):
    g = c.fp('cc10a'); cx, cy, L, W, a = obb(g); r = lambda z: chamf(L*np.interp(z, [0, 90, 211], [.93, 1, .9]), W*np.interp(z, [0, 90, 211], [.93, 1, .9]), np.interp(z, [0, 90, 211], [2, 9, 3]), cx, cy, a); f = F('#6d97b0', '#c7d3d8', fh=8.4, sp=.16)
    m.wall(r, 0, 199, f, over=None); m.fins(r, 0, 211, 3.2, .4, .5, '#d9e2e5', METAL, (45, 90, 150, 199), minedge=12); m.poly(Polygon(r(199)), 199, '#9aa3a5'); m.loft([r(199), r(211)], [199, 211], '#a5bfcc', GLASS); m.loft([r(199)*1., r(211)], [199, 211], '#a9b4b8', METAL, flip=True); m.prism(Polygon(r(199)).buffer(-9), 199, 208, ('#a8afb0', MATTE), '#b9bfbf')

@reg('sz_prince_plaza', '太子广场', 'Prince Plaza (OMA)', '4f148f4a', 204.8, 1, ['OSM', 'OMA'], 'OSM', 'Three carved sky terraces; glass-fibre concrete fins.', 4)
def princeplaza(m, c):
    g = c.fp('4f148f'); cx, cy, L, W, a = obb(g); f = F('#7d95a0', '#d9d4c7', fh=8, sp=.3, fin=2.8, fw=.7, fd=.9, fc='#e7e2d6'); T = [(0, 16, .0), (24, 74, 0), (82, 130, 0), (138, 196, 0)]
    for i, (z0, z1, _) in enumerate(T): m.prism(rect(L, W, cx, cy, a), z0, z1, f, '#9fb489' if i < 3 else '#a3abac', 0, bottom=i > 0)
    for i, z in enumerate((16, 74, 130)): m.prism(rect(L-7, W-7, cx, cy, a), z, z+8, ('#8fb0bd', GLASS), '#aaa'); m.poly(rect(L-1, W-1, cx, cy, a), z+.1, '#8aa870', FOLIAGE)
    m.wall(rect(L, W, cx, cy, a), 196, 204.8, (f.s, METAL)); m.wall(rect(L-1, W-1, cx, cy, a)[::-1], 196, 204.8, ('#b7b5ab', MATTE)); m.plant(Polygon(rect(L, W, cx, cy, a)), 196, 3, 6)

@reg('sz_oct_tower', '华侨城大厦', 'OCT Tower (KPF)', '1617c03a', 300, 0, [CT, 'KPF'], 'CTBUH', 'Faceted geode form on the pentagonal footprint; exact facet lines approximated.', 4)
def octt(m, c):
    g = c.fp('1617').simplify(1.5); r = ring_of(g); o = cen(r); n = len(r); g0 = '#7597a8'
    def key(kc, km, sh=0): q = []; [q.extend([(r[i]-o)*kc[i % len(kc)]+o, ((r[i]+r[(i+1) % n])/2-o)*km[i % len(km)]+o]) for i in range(n)]; return np.array(q)
    Z = [0, 52, 150, 226, 300]; K = [key([.86], [1.0]), key([1.02], [.93]), key([1.0], [1.0]), key([.95, 1.0], [.98, .94]), key([.80, .70], [.80, .74])]
    rf = lambda z: K[max(0, min(3, np.searchsorted(Z, z, 'right')-1))]*(1-(t := np.clip((z-Z[max(0, min(3, np.searchsorted(Z, z, 'right')-1))])/(Z[max(0, min(3, np.searchsorted(Z, z, 'right')-1))+1]-Z[max(0, min(3, np.searchsorted(Z, z, 'right')-1))]), 0, 1)))+K[max(0, min(3, np.searchsorted(Z, z, 'right')-1))+1]*t
    f = F(g0, '#a9bcc4', fh=8.4, sp=.2, jit=.04); B = f.bands(0, 280); zs = sorted({0, *[b[1] for b in B]}); R = [rf(z) for z in zs]; N = 2*n; cc = np.array([b[2] for b in B], float)[:, None].repeat(N, 1); tint = 1+.1*np.sin(np.arange(N)*2.4); cc *= tint[None, :, None]; m.loft(R, zs, cc, np.array([b[3] for b in B]))
    d = r[np.argmin(r[:, 1])]-o; d = d/np.hypot(*d); T = R[-1]; t = (T-o)@d; t = (t-t.min())/np.ptp(t); zt = 300-22*t; U = rf(300); U = T+(U-T)*((zt-280)/20)[:, None]; m.loft([T, U], [np.full(N, 280), zt], '#9db8c5', GLASS); m.loft([T, U], [np.full(N, 280), zt], '#aab4b8', METAL, flip=True); m.poly(Polygon(T), 280, '#9ca5a7'); m.prism(Polygon(T).buffer(-9), 280, 288, ('#a5adae', MATTE), '#b6bcbc')
    for i in range(N): P = [np.r_[rf(z)[i], z] for z in (0, 52, 150, 226, 279.5)]+[np.r_[U[i], zt[i]]]; m.tube(P, .55, '#e4eaeb', METAL, 4, cap=False)

@reg('sz_galaxy_twin', '深圳星河双子塔', 'Shenzhen Galaxy Twin Towers', (114.05659, 22.60746), 356, 0, [CT+' (356 m)', 'AECOM (369 m)', 'OSM footprints'], 'CTBUH 356 m (AECOM/OSM 369 m)', 'Bamboo-shoot profile.', 4)
def galaxy(m, c):
    H = 356
    for p in ('9ffa', '2f02'):
        r = resample(ring_of(c.fp(p)), 56); o = cen(r); k = lambda z: np.interp(z, [0, 25, 90, 180, 260, 310, 340, 356], [.95, .98, 1, .98, .9, .8, .7, .62]); rf = lambda z, r=r, o=o: (r-o)*k(z)+o; ex = (25, 60, 90, 135, 180, 220, 260, 285, 310, 328, 340)
        m.wall(rf, 0, 330, F('#6e95ab', '#c5d1d6', fh=8.6, sp=.16, jit=.06, mech=[(96, 100), (190, 194), (276, 280)])); m.fins(rf, 0, H, 5.6, .7, 1.0, '#e3e9ea', METAL, ex, minedge=99); zs = [330, 340, 356]; m.loft([rf(z) for z in zs], zs, '#9dbac8', GLASS); m.loft([rf(z) for z in zs], zs, '#aab6bb', METAL, flip=True); m.poly(Polygon(rf(330)), 330, '#a2abad'); m.prism(Polygon(rf(330)).buffer(-9), 330, 344, ('#aab1b2', MATTE), '#bcc2c2')

@reg('sz_bay_glory', '湾区之光摩天轮', 'Bay Glory Ferris wheel', 'b86eeb59', 128, 1, ['OSM footprint (湾区之光摩天轮)', 'bendibao / OCT'], 'official (128 m)', '28 capsules; rim diameter and plane direction (parallel to the footprint) estimated.', 4)
def wheel(m, c):
    g = c.fp('b86e'); cx, cy, L, W, a = obb(g); zc, R, w = 68, 57, 3.0; u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0]); nn = np.array([-u[1], u[0], 0]); C = np.array([cx, cy, zc]); wh = '#eef0ee'; T = np.linspace(0, 2*np.pi, 57)
    P = lambda t, rr, s=0: C+u*np.cos(t)*rr+np.array([0, 0, 1.])*np.sin(t)*rr+nn*s
    m.prism(g, 0, 7, F('#9fb4bc', '#e6e4dc', fh=7, sp=.25), '#d9d9d2', .8)
    for s in (-w, w): m.tube([P(t, R-2, s) for t in T], .75, wh, METAL, 6, cap=False)
    m.tube([P(t, R-6.5) for t in T], .6, wh, METAL, 5, cap=False)
    for i in range(56):
        t = T[i]; 
        for s in (-w, w): m.beam(P(t, R-2, s), P(T[i+1], R-6.5), .45, .45, wh)
        m.beam(P(t, R-2, -w), P(t, R-2, w), .4, .4, wh)
    for i in range(28):
        t = 2*np.pi*i/28; m.beam(P(t, 3, 2.5 if i % 2 else -2.5), P(t, R-6.5), .32, .32, '#dfe4e5'); q = P(t, R+.9); e = ellipse(3.9, 2.0, 12); K = [(-1.6, .55), (-1, .9), (0, 1), (1, .88), (1.6, .5)]; ax = np.degrees(np.arctan2(nn[1], nn[0])); m.loft([rot(e*k, ax)+q[:2] for _, k in K], [q[2]+z for z, _ in K], '#a8d0de', GLASS); m.poly(rot(e*.5, ax)+q[:2], q[2]+1.6, '#f4f5f3', METAL)
    m.tube([C-nn*8, C+nn*8], 3, wh, METAL, 12)
    for s in (-1, 1):                                                       # fin shaped A-frames
        for x in (-1, 1):
            b = np.array([cx, cy, 0])+u*x*24+nn*s*13; q = C+nn*s*7; mid = (b+q)/2+u*x*3.5; m.tube([b, b*.55+mid*.45+u*x*1.5, mid, q], [2.6, 2.4, 2.1, 1.4], wh, METAL, 8)

@reg('sz_binhai_arts', '深圳滨海艺术中心（湾区之声）', 'Shenzhen Coastal Arts Center', '361586d6', 50, 1, ['OSM building parts'], 'OSM parts', '', 3)
def binhai(m, c):
    for p in c.parts():
        h = p['h'] or (p['fl'] or 2)*5.8; f = F('#8fabb8', '#e8e6df', fh=6, sp=.45, fin=5, fw=1, fd=.7); m.prism(p['g'], 0, h, f, '#dcdad2' if h > 30 else '#c9cbc4', 1 if p['g'].area > 200 else 0)
    m.poly(c.fp('3615'), .3, '#c9c4b8')

@reg('sz_baoan_culture', '宝安图书馆·青少年宫', "Bao'an Library & Youth Palace", 'b8c46d3c', 26, 2, ['OSM footprints'], 'OSM 24 m + roof', '', 3)
def baolib(m, c):
    f = F('#7f9aa6', '#e9e7e0', fh=6, sp=.34, fin=3, fw=.7, fd=1.2, fc='#efede6')
    for p in ('b8c4', '45d0'): g = c.fp(p); m.prism(g.buffer(-3, join_style=2), 0, 19.5, f, '#ddd'); m.prism(g.buffer(1.5, join_style=2), 19.5, 24, ('#efeee8', MATTE), '#dcdcd5', 1, bottom=True); q = inset(g, 12); m.prism(q, 24, 26, ('#a7c0cb', GLASS), '#a9c3cf', rm=GLASS)

@reg('sz_bay_eye', '湾区之眼（深圳书城湾区城）', 'Shenzhen Book City (Bay Area) - Eye of the Bay', '14b7686e', 20, 2, ['OSM footprints', 'eyeshenzhen.com'], 'estimated (2 storeys)', 'Roof garden on two plates with crescent openings and a link bridge.', 3)
def bayeye(m, c):
    f = F('#8fb0bd', '#eceae3', fh=9, sp=.22, fin=6, fw=.7, fd=1.1, fc='#f1efe8')
    for p in ('f3d3', '4dd1'):
        g = c.fp(p).buffer(0); m.prism(g.buffer(-2.5, join_style=2), 0, 15, f, '#ddd'); m.prism(g, 15, 18, ('#f0eee7', MATTE), '#93ae7a', .8, bottom=True, rm=FOLIAGE); h = Polygon(ring_of(g)).difference(g.buffer(.1)).buffer(-1)
        for i, q in enumerate(getattr(h, 'geoms', [h])):
            if not q.is_empty and q.area > 40: m.poly(q, .4, '#d8d2c2')
        cx, cy = cen(Polygon(ring_of(g)))
        for i in range(5): m.poly(LineString(ellipse(30+7*i, 30+7*i, 60, cx, cy)).buffer(.9).intersection(g.buffer(-3)), 18.2, '#e4ddca')
    g = c.fp('14b7686e'); m.prism(g, 8, 13, ('#a9c4cf', GLASS), '#dcdcd4', .8, bottom=True)

@reg('sz_seaworld_cac', '海上世界文化艺术中心', 'Sea World Culture and Arts Center (Maki)', '3bb542cc', 40, 2, ['Maki and Associates', 'OSM building parts'], 'estimated from levels', 'Podium with roof plaza and three cantilevered white volumes.', 4)
def swcac(m, c):
    P = c.parts(); g = c.fp('3bb5').buffer(0); m.prism(g, 0, 12, F('#9fb3ba', '#e9e6dc', fh=6, sp=.45, fin=6, fw=.6, fd=.5), '#d6d0c1', 1); m.poly(g.buffer(-5), 12.2, '#ddd7c8')
    up = [p for p in P if p['fl'] == 4]; sk = [p for p in P if p['roof'] == 'skillion'] if 'roof' in P[0] else []
    for p in sorted(up, key=lambda p: -p['g'].area):
        big = p['g'].area > 700; h = 38 if big else 24; q = p['g']; m.prism(q.buffer(-3, join_style=2) if big else q, 12, 20 if big else h, F('#8fb2c0', '#e6e6e0', fh=8, sp=.12), '#dcdcd6')
        if big: cx, cy, L, W, a = obb(q); m.prism(rect(L+6, W, cx, cy, a), 20, h, F('#eceae4', '#f4f3ee', fh=2.6, sp=.5, jit=.01, gm=MATTE, sm=MATTE), '#efeee9', 1, bottom=True); m.box(*(np.array([cx, cy])+rot([L/2+3.1, 0], a)), 22.5, h-2.5, .4, W-4, a, ('#8db3c3', GLASS))
    x, y, L, W, a = obb(g)
    for i in range(7): m.poly(Polygon(rect(L*.3, 1.2, x+rot([0, -W*.1+i*2.6], a)[0], y+rot([0, -W*.1+i*2.6], a)[1], a)).intersection(g), 12.4, '#b9ae99')

@reg('sz_k11_ecoast', 'K11 ECOAST', 'K11 ECOAST, Prince Bay', 'b257964e', 24, 2, ['OSM building parts'], 'estimated', '', 3)
def k11(m, c):
    for p in ('b257', 'c3cd'):
        g = c.fp(p).buffer(0); f = F('#9db3bb', '#e6dccb', fh=6, sp=.42, jit=.05); m.prism(g, 0, 18, f, '#cfc9ba', 1); D = g.buffer(-8)
        m.prism(D.buffer(-4), 18, 24, f.but(sp=.3), '#8fad78', 1, rm=FOLIAGE); x0, y0, x1, y1 = D.bounds
        for i in range(9): t = i/9; q = Point(x0+(x1-x0)*(t+.05), y0+(y1-y0)*(.5+.3*np.sin(i*2.2))).buffer(6+2*(i % 3)); m.poly(q.intersection(D.buffer(-6)), 24.3, '#d9cfb8' if i % 2 else '#a9c9d6', MATTE if i % 2 else GLASS)

@reg('sz_cruise', '蛇口邮轮中心', 'Shekou Cruise Home Port (Prince Bay)', '6439f719', 64, 1, ['OSM building parts (64 m)'], 'OSM', 'Layered "manta" volume over the cruise terminal with boarding arms.', 4)
def cruise(m, c):
    P = c.parts(); b = max((p for p in P if (p['h'] or 0) > 30), key=lambda p: p['g'].area)['g']; f = F('#6f93a6', '#eceae3', fh=6.4, sp=.36, jit=.06)
    for p in P:
        if p['h']: continue
        m.prism(p['g'], 5, 12, F('#9ab3bd', '#e4e2da', fh=7, sp=.3), '#d8d8d2', .8, bottom=True)
    r = resample(smooth(ring_of(b), 1), 64); o = cen(r); x, y, L, W, a = obb(b); d = rot([1, 0], a); t = lambda q: ((q-o)@d)/L+.5
    n = 9; z = 0
    for i in range(n):
        k = 1-.028*i-.0025*i*i; q = (r-o)*k+o; h = 64*(i+1)/n; lo = 64*i/n
        cut = np.interp(i, [0, n-1], [-.05, .42]); pl = Polygon(q).intersection(Polygon(rect(L*2, W*3, *(o+d*(cut*L+L*.5+L*.0)), a)) if i > 3 else Polygon(q)); pl = max(getattr(pl, 'geoms', [pl]), key=lambda s: s.area); m.prism(pl, lo, h-2.3, ('#6f93a6', GLASS), '#dcdad3'); m.prism(pl.buffer(2.2, join_style=1, quad_segs=2), h-2.3, h, ('#f3f2ed', METAL), '#e4e3dc', bottom=True)

@reg('sz_minghua', '海上世界·明华轮', 'Minghua liner, Sea World Plaza', 'e86722aa', 40, 2, ['OSM footprint (明华轮)', '168 m former Anceveller, built 1962'], 'estimated', 'White landlocked liner with sun deck and funnel.', 4)
def minghua(m, c):
    g = c.fp('e867'); cx, cy, L, W, a = obb(g); r = ring_of(g); d = rot([1, 0], a); t = (r-[cx, cy])@d; e0 = Polygon(r).intersection(Polygon(rect(20, 60, *(np.array([cx, cy])+d*(L/2-8)), a))).area; e1 = Polygon(r).intersection(Polygon(rect(20, 60, *(np.array([cx, cy])-d*(L/2-8)), a))).area
    if e1 < e0: a += 180
    o = M()
    def hull(k, s): x = np.array([-.5, -.47, -.3, .1, .3, .42, .5])*L*s; y = np.array([.28, .4, .5, .5, .4, .2, .0])*W*k; return np.vstack([np.column_stack([x, -y]), np.column_stack([x, y])[::-1][1:]])
    o.loft([hull(.82, .95), hull(.95, .98), hull(1, 1)], [0, 3, 11], np.array([rgb('#8e3b2f'), rgb('#f2f2ee')], float), METAL); o.poly(hull(1, 1), 11, '#c9b48c')
    for i, (x0, x1, w) in enumerate(((-.40, .27, .82), (-.38, .22, .78), (-.33, .19, .7), (-.2, .16, .6))): z = 11+3.2*i; o.box((x0+x1)/2*L, 0, z, z+3.2, (x1-x0)*L, w*W, 0, F('#5f7f92', '#f6f6f2', fh=3.2, sp=.5), '#cdbb95'); 
    o.box(.15*L, 0, 23.8, 27, 8, W*.6, 0, ('#f4f4f0', MATTE), '#e8e8e2'); o.loft([ellipse(5.5, 3, 16, -.02*L, 0), ellipse(5, 2.7, 16, -.035*L, 0)], [22, 33], '#e9b53a', METAL); o.poly(ellipse(5, 2.7, 16, -.035*L, 0), 33, '#333'); o.tube([[.2*L, 0, 23], [.2*L, 0, 40]], .4, '#eee'); o.tube([[-.3*L, 0, 14], [-.3*L, 0, 30]], .35, '#eee')
    for s in (-1, 1):
        for i in range(6): o.box((-.25+.07*i)*L, s*W*.40, 21, 22.6, 7, 1.8, 0, ('#f0a13a', MATTE), '#f0a13a')
    m.join(o, cx, cy, 0, a)
