"""Luohu + Huaqiangbei + Sungang towers"""
from kit import *
from reg import reg
from tw import *
CT = 'CTBUH Skyscraper Center'

@reg('sz_kk100', '京基100', 'KK100 (Kingkey 100)', '445951e2', 441.8, 0, [CT, 'Farrells', 'OSM building parts'], 'CTBUH', rate=5)
def kk100(m, c):
    H = 441.8; yN, yS = 26.8, -20.7; yc, D = (yN+yS)/2, (yN-yS)/2
    def yz(z):                                                       # curved N/S skins meeting in the arch
        t = np.clip((z-262)/(H-262), 0, 1); k = (1-t**2.25)**.62; s = 1.0-.0*z; sk = 9.3*np.clip((46-z)/46, 0, 1)**1.8; return yc-D*k*s-sk, yc+D*k*s
    def xh(z): return np.interp(z, [0, 60, 200, 330, 442], [31, 29.5, 28.8, 27.6, 25.6])
    zs = np.r_[np.arange(0, 100)*4.2, 418, 421, 424, 427, 430, 433, 435.5, 437.5, 439, 440.3, 441.2, H]; zs = np.unique(np.round(zs, 2)); g1, g2, rib = '#5d7f94', '#3f5866', '#c5cdd1'; nx = 12; rn = m.rng
    S = np.empty((len(zs), nx+1, 3)); N = S.copy()
    for i, z in enumerate(zs):
        a, b = yz(z); x = np.linspace(-xh(z), xh(z), nx+1); bul = 3.2*np.cos(x/xh(z)*np.pi/2)*np.clip((60-z)/60, 0, 1); S[i] = np.column_stack([x, a-bul, np.full(nx+1, z)]); N[i] = np.column_stack([x[::-1], np.full(nx+1, b), np.full(nx+1, z)])
    # colour with floor lines
    def tint(P):
        K = len(zs)-1; cc = np.empty((K, nx, 3)); cc[:] = rgb(g1); cc *= 1+rn.uniform(-.08, .08, (K, nx, 1)); return cc
    m.grid(S, tint(S), GLASS); m.grid(N, tint(N), GLASS)
    for P, sg in ((S, 1), (N, 1)):                                    # floor spandrels as thin raised lips + vertical ribs
        for i in range(1, 99):
            q = P[i:i+1].repeat(2, 0).copy(); q[1] = P[i]+(P[i+1]-P[i])*.2; nrm = np.cross(P[i, -1]-P[i, 0], P[i+1, 0]-P[i, 0]); nrm /= np.linalg.norm(nrm); m.grid(q+nrm*.25, '#a9bac3', METAL)
        for j in range(nx*3):                                          # hairline mullions following the curve
            t = (j % 3)/3; a = P[:, j//3]*(1-t)+P[:, j//3+1]*t; o = np.gradient(a, axis=0); o = np.column_stack([np.zeros(len(a)), o[:, 2], -o[:, 1]]); o /= np.maximum(np.linalg.norm(o, axis=1)[:, None], 1e-9); o *= np.sign((o@np.array([0, 1 if sg and P is N else -1, .2])).mean()); q = a+o*.3; m.grid(np.stack([q-[.05, 0, 0], q+[.05, 0, 0]], 1), '#93a7b2', METAL, double=True)
        for j in range(0, nx+1, 1): L = P[:, j]; m.tube(np.vstack([L[::3], L[-1:]]), .33 if 0 < j < nx else .75, rib, n=4, cap=False)
    # E / W ends: flat, framed by the curved edge, with a recessed glazed slot
    for sx in (-1, 1):
        prev = None; ny = 7; T = np.linspace(0, 1, ny); G = np.empty((len(zs), ny, 3))
        for i, z in enumerate(zs): a, b = yz(z); G[i] = np.column_stack([np.full(ny, sx*xh(z)), a+(b-a)*T, np.full(ny, z)])
        cc = np.empty((len(zs)-1, ny-1, 3)); cc[:] = rgb(g2); cc *= 1+rn.uniform(-.07, .07, (len(zs)-1, 1, 1)); cc[:, [0, -1]] = rgb('#b7c1c6'); cc[::2, 1:-1] = cc[::2, 1:-1]*.65+np.array(rgb('#9fb0b8'))*.35; m.grid(G, cc, GLASS, flip=sx < 0)
        for j in (2, 4): m.tube(G[:, j][::4], .4, rib, n=4, cap=False)
    for x in np.linspace(-29, 29, 9): m.tube([[x, -30.5, 0], [x, -31.5, 24]], .5, '#dfe3e4', n=4)

@reg('sz_diwang', '地王大厦（信兴广场）', 'Shun Hing Square (Diwang)', '72599a1d', 384, 0, [CT, 'OSM building parts'], 'CTBUH', rate=5)
def diwang(m, c):
    ax = np.array([7.8, -22.3]); ax2 = -ax; f = F('#4f918b', '#d9e3df', fh=8.7, sp=.17, jit=.06, mech=[(172, 177)]); ang = np.degrees(np.arctan2(ax[1], ax[0]))
    R = c.ring('72599a1d'); m.wall(R, 0, 302, f, ()); m.poly(Polygon(R), 302, '#7ea69f')
    u = ax/np.hypot(*ax); v = np.array([-u[1], u[0]])                   # white bands + dark centre slot on the long flanks
    for s in (-1, 1):
        for t in (-14.8, 14.8): p = v*s*19.0+u*t; m.beam([*p, 0], [*p, 306], 1.6, 1.6, '#eef1ee')
        for t in (-5, 0, 5): p = v*s*19.0+u*t; m.beam([*p, 22], [*p, 302], .6, .8, '#dfe8e5')
    for s, a in ((1, ax), (-1, ax2)):
        cy = lambda r, a=a: ellipse(r, r, 28, *a)
        m.wall(cy(12), 302, 310, f); m.poly(Polygon(cy(12)), 310, '#8fb3ac'); m.ledge(cy(12), 309, 310.6, .8, '#eef1ee'); m.wall(cy(9.3), 310, 318, f); m.poly(Polygon(cy(9.3)), 318, '#8fb3ac'); m.wall(cy(5.6), 318, 325, ('#e3eae7', METAL)); m.poly(Polygon(cy(5.6)), 325, '#c9d6d2')
        m.revolve([(1.5, 325), (1.3, 340), (.9, 341), (.8, 360), (.45, 361), (.12, 384)], '#f1f3f2', METAL, 8, *a)
        for z in (334, 349): m.revolve([(2.2, z), (2.2, z+.8)], '#e8ecea', METAL, 8, *a)
        for z in (60, 118, 236, 290): m.ledge(cy(12), z, z+1.6, .45, '#eef1ee')
    m.box(0, 0, 302, 313, 20, 17, ang, F('#4e968d', '#dfe8e5', fh=5, sp=.3), '#a9c2bc'); m.box(0, 0, 313, 317, 10, 9, ang, ('#dfe8e5', METAL))
    # stepped podium link stays as mapped neighbour; entrance canopy
    m.box(*(u*30), 0, 16, 14, 24, ang, f, '#dfe8e5')

@reg('sz_seg_plaza', '赛格广场', 'SEG Plaza', '6489bae8', 291.6, 0, [CT, 'OSM building parts'], 'CTBUH (roof; twin masts dismantled 2021)', rate=4)
def seg(m, c):
    P = c.parts(); T, B = [p['g'] for p in P if p['h']][0], [p['g'] for p in P if not p['h']][0]; f = F('#6e97ad', '#cfd9dd', fh=7.6, sp=.24, jit=.07, mech=[(146, 151)]); r = ring_of(T.simplify(.6)); o = cen(r)
    m.prism(B.union(c.fp('6489bae8').difference(T.buffer(1)).buffer(-.1)), 0, 42, F('#7f9fb0', '#d9ddda', fh=6, sp=.4, fin=7.5, fw=1, fd=.6), '#c3c6c2', 1.5); m.plant(B.difference(T), 42, 4)
    m.wall(r, 0, 278, f); m.fins(r, 42, 278, 5.8, .8, .7, '#dce4e7', METAL); r2 = scale(r, 1.05, o=o); m.wall(lambda z: r+(r2-r)*np.clip((z-278)/4, 0, 1), 278, 284, ('#cfd9dd', METAL), [282]); m.poly(Polygon(r2), 284, '#9fb0b8')
    m.wall(ellipse(16, 16, 24, *o), 284, 289, f.but(fh=5)); m.poly(Polygon(ellipse(16, 16, 24, *o)), 289, '#b7c3c8'); m.revolve([(12, 289), (12, 291), (0.1, 291.6)], '#dde3e5', METAL, 24, *o)
    for a in range(45, 405, 90): p = o+rot(np.array([20., 0]), a); m.beam([*p, 278], [*p, 291], 2.2, 2.2, '#e4e9ea')

@reg('sz_dabaihui', '大百汇广场（深圳中心）', 'Dabaihui Plaza (Shenzhen Center, KPF)', '8788e08f', 375.6, 0, [CT, 'KPF', 'OSM'], 'CTBUH', rate=4)
def dbh(m, c):
    r = c.fp('8788e08f'); cx, cy, L, W, a = obb(r); base = rrect(L, W, 9, 5, cx, cy, a); o = np.array([cx, cy]); k = lambda z: np.interp(z, [0, 60, 160, 260, 330, 376], [.97, 1., 1., .93, .85, .78]); rf = lambda z: (base-o)*k(z)+o
    f = F('#7b9db2', '#c9d3d7', fh=8.6, sp=.18, jit=.09, mech=[(110, 114), (222, 227)]); m.wall(rf, 0, 345, f, [60, 160, 260, 330]); m.poly(Polygon(rf(345)), 345, '#93a0a6'); m.box(cx, cy, 345, 352, 18, 16, a, ('#a9b4b8', MATTE))
    # four overlapping screens rising to curved tips
    for q in range(4):
        n = 13; t = np.linspace(-1, 1, n); zs = np.sort(np.r_[np.arange(0, 330, 9.5), np.arange(7.6, 330, 9.5), 330]); ln, dp = (L, W) if q % 2 == 0 else (W, L); zs = np.unique(zs); G = []
        for z in np.r_[zs, 340, 350, 360, 368, 375.6]:
            top = 336+39.6*np.cos((t+(-.25 if q % 2 else .25))*1.15)**1.6*1.0; zz = np.minimum(z, top); kk = np.array([k(x) for x in zz]); x = t*(ln/2-3.2)*kk; y = -(dp/2+1.1-1.9*np.abs(t)**4)*kk; p = rot(np.column_stack([x, y]), a+90*q)+o; G.append(np.column_stack([p, zz]))
        G = np.array(G); cc = np.empty((len(G)-1, n-1, 3)); cc[:] = rgb('#86a7ba'); cc *= 1+m.rng.uniform(-.06, .06, (len(G)-1, n-1, 1)); cc[1:-6:2] = rgb('#c2ced4'); m.grid(G, cc, GLASS); hi = G[:, :, 2].max(1) > 336; I = np.nonzero(hi)[0]; m.grid(G[I[0]-1:], '#9fb4bf', METAL, flip=True)
        for j in (0, n-1): m.tube(G[::2, j], .7, '#e4e9ea', n=4)
        m.tube(np.column_stack([G[-1][:, :2], G[-1][:, 2]]), .7, '#e4e9ea', n=4)
        for j in range(2, n-2, 2): m.tube(G[::3, j], .25, '#cfd8dc', n=3, cap=False)

@reg('sz_citymark', '城脉中心', 'Citymark Centre (KPF)', '8dcb7c62', 388.3, 0, [CT, 'KPF', 'OSM'], 'CTBUH', rate=4)
def citymark(m, c):
    cx, cy, L, W, a = obb(c.fp('8dcb7c62')); o = np.array([cx, cy]); h0 = 388.3
    def rf(z):
        k = np.interp(z, [0, 30, 120, 240, 340, 389], [1.0, .985, .95, .86, .74, .665]); s = L/2*k; ch = np.interp(z, [0, 120, 389], [3, 5.5, 10.5]); q = []
        for i in range(4): q += [rot(np.array(p, float), 90*i) for p in [(s, -s+ch), (s+np.interp(z, [0, 60, 389], [1.6, .6, .6]), 0), (s, s-ch)]]
        return rot(np.array(q), a)+o
    f = F('#7499b1', '#b4c6cf', fh=8.8, sp=.16, jit=.12, cell=8, mech=[(96, 101), (204, 209), (300, 305)]); m.wall(rf, 0, 366, f, [30, 120, 240, 340], over=None); m.poly(Polygon(rf(366)), 366, '#90a0a7')
    # parapet whose corners rise as blades
    B, T = rf(366), rf(388); zt = np.array([388.3 if i % 3 != 1 else 377 for i in range(12)]); m.loft([B, T], [np.full(12, 366.), zt], '#8fb0c2', GLASS); m.loft([B*1, T], [np.full(12, 366.), zt], '#9db1bb', METAL, flip=True)
    m.box(cx, cy, 366, 374, 12, 12, a, ('#a7b2b6', MATTE))
    zz = [0, 30, 120, 240, 340, 366]
    for i in range(12):
        if i % 3 != 1: P = [[*rf(z)[i], z] for z in zz]+[[*T[i], zt[i]]]; m.tube(P, .55, '#e6ecee', n=4)
    for q in c.near(90):
        if q['id'][:4] not in ('8dcb',) and False: pass

@reg('sz_yuntou', '云投大厦', 'Yuntou Tower (Luohu)', 'db8f8c73', 407, 1, ['OSM', 'cnyes report 407 m / 83 fl'], 'press/OSM 407 m', rate=3, note='goblet-like curved façade; details approximated')
def yuntou(m, c):
    r = c.fp('db8f8c73'); cx, cy, L, W, a = obb(r); o = np.array([cx, cy]); base = ring_of(r) if len(r.exterior.coords) > 20 else rrect(L, W, 14, 6, cx, cy, a); k = lambda z: np.interp(z, [0, 25, 70, 150, 230, 320, 380, 407], [1., .94, .885, .87, .9, .955, .96, .93]); rf = lambda z: (base-o)*k(z)+o
    zex = [25, 70, 150, 190, 230, 275, 320, 380]; m.wall(rf, 0, 392, F('#7ba0b6', '#c8d4d9', fh=8.8, sp=.17, jit=.08, mech=[(104, 109), (212, 217), (318, 323)]), zex); m.fins(rf, 0, 407, 7.5, .5, .6, '#e2e8ea', METAL, zex, minedge=30); m.poly(Polygon(rf(392)), 392, '#93a2a9'); m.loft([rf(392), rf(407)], [392, 407], '#a9c0cc', GLASS); m.loft([rf(392), rf(407)], [392, 407], '#aeb9be', METAL, flip=True); m.ledge(rf(405), 405, 407, .5, '#e8edef'); m.box(cx, cy, 392, 401, 20, 20, a, ('#aab4b8', MATTE))

@reg('sz_baoneng_center', '宝能中心', 'Baoneng Center', '56c8bd02', 327.3, 0, [CT, 'OSM'], 'CTBUH/OSM', rate=3)
def baoneng(m, c):
    g = c.fp('56c8bd02'); cx, cy, L, W, a = obb(g); base = chamf(L, W, 6, cx, cy, a)
    f = F('#6f95ae', '#cdd6da', fh=8.6, sp=.2, mech=[(100, 105), (210, 215)], fin=5, fw=.7, fd=.7, fc='#dfe5e7'); tower(m, base, 327.3, f, crown=16, prof=[(0, 1), (230, 1), (327, .88)], core=(.5, 9), zex=(230,))
    for z in (105, 215, 300): m.ledge((base-[cx, cy])*np.interp(z, [230, 327], [1, .88])+[cx, cy], z, z+2, .8, '#e4e8e9')

@reg('sz_hongling_333', '红岭南路超高层（未命名）', 'Caiwuwei supertall (unnamed in sources)', 'a8d2aa9b', 333, 1, ['OSM height 333 m, 72 fl'], 'OSM', rate=2, note='name not confirmed; plan from OSM, façade generic')
def hl333(m, c):
    r = c.fp('a8d2aa9b'); podium(m, c.fp('6069bec0'), 24); tower(m, r.simplify(.4), 333, SILV(fin=6, fw=.6, fd=.6, mech=[(110, 115), (220, 225)]), crown=14, core=(.5, 8), prof=[(0, 1), (250, 1), (333, .92)])

@reg('sz_guomao', '国贸大厦', 'Guomao (International Trade Centre)', 'f63849a3', 160, 1, ['OSM', 'general knowledge: 160 m, 53 fl, revolving restaurant'], '160 m / 53 fl (1985)', rate=4)
def guomao(m, c):
    g = c.fp('f63849a3'); cx, cy, L, W, a = obb(g); s = 36.; m.prism(c.fp('3e821085').buffer(0).difference(g), 0, 20, F('#7d949c', '#e2dfd5', fh=5, sp=.5, fin=8, fw=1, fd=.5), '#c5c5be', 1); m.plant(c.fp('3e821085'), 20, 4)
    w = '#efeee8'; r = chamf(s, s, 5, cx, cy, a); f = F('#75919c', w, fh=6, sp=.1, jit=.05); m.wall(r, 0, 146, f); m.fins(r, 0, 146, 2.9, 1.25, .7, w, MATTE); m.poly(Polygon(r), 146, '#c9cbc6')
    m.revolve([(17, 146), (17, 148), (20.5, 149.5), (20.5, 153.5), (18.6, 155), (18.6, 156.5)], np.array([rgb(w), rgb(w), rgb('#6e8d9a'), rgb(w), rgb(w)])[:, None], np.array([0, 0, 1, 0, 0]), 32, cx, cy); m.poly(Polygon(ellipse(18.6, 18.6, 32, cx, cy)), 156.5, '#d8d9d3'); m.revolve([(6, 156.5), (6, 160)], w, MATTE, 16, cx, cy); m.tube([[cx, cy, 160], [cx, cy, 160.0]], .1, w)

@reg('sz_grand_theatre', '深圳大剧院', 'Shenzhen Grand Theatre', 'b8f87b0c', 32, 2, ['OSM footprint'], 'estimate', rate=3)
def gtheatre(m, c):
    g = c.fp('b8f87b0c'); m.prism(g, 0, 16, F('#7f8d92', '#cfcac0', fh=8, sp=.5, fin=6, fw=1.2, fd=.8), '#b9bab4', 1.5); cx, cy, L, W, a = obb(g); q = Polygon(rect(L*.62, W*.55, cx, cy, a)).intersection(g.buffer(-4)); m.prism(q, 16, 25, F('#53656d', '#9fb0b6', fh=9, sp=.2, cell=6), '#8fa0a6', 1)
    p = rot([L*.1, 0], a)+[cx, cy]; m.box(*p, 25, 32, 26, 24, a, ('#c7c3b9', MATTE), '#a9aca8')

@reg('sz_mixc', '万象城', 'MixC Shenzhen + CR Building + Grand Hyatt', '992f670f', 139, 1, ['OSM'], 'OSM', rate=3)
def mixc(m, c):
    f = F('#8aa0a8', '#dcd8cd', fh=6, sp=.55, fin=10, fw=1.4, fd=.6, fc='#cfc9bb')
    for p, h in (('992f670f', 27), ('af880cc0', 24), ('5fd40f2d', 22), ('97b7bc00', 22)): m.prism(c.fp(p), 0, h, f, '#c9c8c0', 1.4); m.plant(c.fp(p), h, 5, 4, seed=int(h))
    g = c.fp('992f670f'); cx, cy, L, W, a = obb(g)                       # curved glazed roof lights along the mall spine
    P = [rot([t*L*.42, 5*np.sin(t*4)], a)+[cx, cy] for t in np.linspace(-1, 1, 14)]
    for u, v in zip(P[:-1], P[1:]): d = v-u; m.gable(*((u+v)/2), np.hypot(*d), 13, 28.5, 32.5, np.degrees(np.arctan2(d[1], d[0])), '#9fc0cf', '#9fc0cf', .1, m=GLASS)
    b = c.fp('23957511'); tower(m, b, 139, F('#6e8fa0', '#e1e0da', fh=7.8, sp=.36, fin=5.5, fw=1.1, fd=.6, mech=[(68, 72)]), crown=9, core=(.55, 7)); h = c.fp('d3373933'); tower(m, h, 139, F('#8a9aa0', '#d8cdb8', fh=7, sp=.42, fin=7, fw=1.2, fd=.5), crown=5)

@reg('sz_pab_bank', '平安银行大厦', 'Ping An Bank Building (former SDB)', '701cb7af', 183.8, 0, ['OSM building parts'], 'OSM', rate=4)
def pab(m, c):
    f = F('#5f8aa3', '#c9d4d9', fh=7.6, sp=.22, jit=.07)
    for p in c.parts():
        if not p['h']: continue
        g = p['g']; h = p['h']; rh = p['rh'] or 0
        if p['rs'] == 'skillion' and rh > 3:
            cx, cy, L, W, a = obb(g); d = rot([1., 0], a); t = lambda x, y: ((x-cx)*d[0]+(y-cy)*d[1])/L+.5; r = ring_of(g); zz = h-rh+rh*np.clip(t(r[:, 0], r[:, 1]), 0, 1); slopewall(m, r, 0, lambda x, y: h-rh+rh*np.clip(t(x, y), 0, 1), f); m.poly(g, lambda x, y: h-rh+rh*np.clip(t(x, y), 0, 1), '#8fb0c0', GLASS)
        elif p['rs'] == 'pyramidal': r = ring_of(g); m.wall(r, 0, h-(rh or 6), f); m.cone(r, h-(rh or 6), (*g.centroid.coords[0], h), '#c9d4d9', METAL)
        else: m.prism(g, p['h0'] or 0, h, f, '#a9b6bb', .8 if g.area > 60 else 0)
