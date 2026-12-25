"""Macau: tower, heritage, civic buildings, bridges (procedural)"""
from kit import *
from mo_casinos import OSM, ellipse, arches, frame
def line(k, o): return np.array(geom(k).coords)[:, :2]-o

@model('mo_macau_tower', '澳門旅遊塔', 'Macau Tower', 'r21176879', 338, ['r21176879', 'r10366309'], src='338 m, main deck 223 m; plan OpenStreetMap parts')
def tower(m, s):
    CO, W_ = '#d9d8d2', '#eef0f0'; m.push(deg=6.9)
    for a in range(3):                                            # three splayed legs at the foot
        t = math.pi/2+a*2*math.pi/3; e = np.array([math.cos(t), math.sin(t)]); n = np.array([-e[1], e[0]]); pts = [(15.5, 0), (11.5, 12), (8.5, 28), (7., 46)]
        for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]): m.loft(ccw([e*5-n*2.6, e*r0-n*2.6, e*r0+n*2.6, e*5+n*2.6]), z0, ccw([e*5-n*2.6, e*r1-n*2.2, e*r1+n*2.2, e*5+n*2.6]), z1, CO)
    m.revolve([(7.6, 0), (6.9, 60), (6.4, 120), (6.1, 200)], CO, 0, 24)
    for z in np.arange(12, 196, 12): m.cyl(0, 0, np.interp(z, [0, 60, 120, 200], [7.75, 7.05, 6.55, 6.25]), z, z+.5, '#bfbeb8', 0, 24)
    m.revolve([(6.1, 196), (9, 204), (14, 212), (16.6, 217)], '#c4ccd1', 2, 36); m.facade(reg(36, 16.6), 217, 222, 5, '#35586e', W_, .25, mat=1); m.revolve([(16.6, 222), (18, 223), (18, 224), (14.4, 224.2)], W_, 2, 36); m.facade(reg(36, 14.4), 224, 231, 3.5, '#35586e', W_, .25); m.revolve([(14.4, 231), (15.6, 232), (15.6, 233), (9, 236.5), (7, 240), (5.2, 244)], '#d5dadd', 2, 36)
    for a in range(12): t = a*math.pi/6; m.beam([17.9*math.cos(t), 17.9*math.sin(t), 224], [17.9*math.cos(t), 17.9*math.sin(t), 226.6], .25, '#c33b2e')
    m.revolve([(4.4, 244), (3.6, 262), (2.6, 280), (2.6, 281)], CO, 0, 16); m.facade(reg(12, 3.4), 262, 268, 3, '#c9cfd2', '#b8433a', .4, mat=2)
    for i, (z0, z1, r0, r1) in enumerate(((281, 293, 1.9, 1.7), (293, 305, 1.6, 1.4), (305, 317, 1.25, 1.05), (317, 328, .9, .7), (328, 338, .5, .15))): m.cyl(0, 0, r0, z0, z1, '#d8433a' if i % 2 else '#f1f1ef', 2, 8, r1)
    m.pop(); r = s.r('r10366309', .5); m.facade(r, 0, 26, 6.5, '#5f7f8c', '#d9dbd6', .35, mull=7, mc='#eceeea', mw=.6, md=.5, smat=0, top='#c6c8c3'); c = obb(r, 17); m.push(c[0], c[1], 0, c[2]); u, v = np.linspace(-62, 62, 13), np.linspace(-28, 28, 7); m.sheet([[[x, y, 31+7*math.cos(x/62*1.45)-3*(y/28)**2] for y in v] for x in u], '#e6e8e6', 2, .9, '#b9bdbb'); m.pop()

@model('mo_ruins_st_pauls', '大三巴牌坊', "Ruins of St. Paul's", 'w192183185', 27, ['w192183185', 'w192573692'], src='facade about 23 m wide, 25.5 m high on 68 steps; '+OSM)
def pauls(m, s):
    ST, SH, DK = '#cbb797', '#b39f80', '#5d5346'; c = obb(big(s.g('w192183185'))); m.push(c[0], c[1], 0, c[2]); y0, y1 = -1.3, 1.3
    for i in range(12): m.box(0, -3-i*2.2, 26+i*.5, 2.2, -2-i*.0, 4.2-i*.35, '#b9b0a0', top='#cfc7b8')
    m.box(0, 0, 25, 3.4, 0, 4.4, ST); z = 4.4; tiers = ((11.6, 6.6), (11.6, 6.2), (8.2, 4.9), (6.2, 3.3))
    for i, (hw, h) in enumerate(tiers):
        m.box(0, 0, 2*hw, 2.4, z, z+h, ST); m.box(0, 0, 2*hw+.9, 3.3, z+h-.7, z+h, shade(ST, 1.08)); n = (10, 10, 6, 4)[i]
        for x in np.linspace(-hw+.7, hw-.7, n): m.cyl(x, y0-.35, .36, z, z+h-.7, '#ddcaa9', 0, 8); m.cyl(x, y1+.35, .36, z, z+h-.7, SH, 0, 6)
        ops = {0: ((0, 1.7, 4.8), (-6.2, 1.1, 3.8), (6.2, 1.1, 3.8)), 1: ((0, .95, 4.), (-4.4, .8, 3.7), (4.4, .8, 3.7), (-8.4, .8, 3.7), (8.4, .8, 3.7)), 2: ((0, 1., 3.4),), 3: ((0, .8, 2.2),)}[i]
        for x, w, hh in ops:
            for yy, sg in ((y0-.02, 1), (y1+.02, -1)): q = [[x-w, yy, z+.05], [x+w, yy, z+.05], [x+w, yy, z+hh], [x-w, yy, z+hh]]; m.quads([q if sg > 0 else q[::-1]], '#7fa0b8' if i < 2 else DK, 0)
        if i == 1:
            for sx in (-1, 1): m.loft(ccw([[sx*8.2, -1], [sx*12, -1], [sx*12, 1], [sx*8.2, 1]]), z+h, ccw([[sx*8.2, -1], [sx*8.6, -1], [sx*8.6, 1], [sx*8.2, 1]]), z+h+4.2, SH); [m.loft(rect(.9, .9, x, 0), z+h, rect(.05, .05, x, 0), z+h+(4.6 if x*sx > 10 else 5.5), ST) for x in (sx*11.3,)]
        z += h
    m.tris([[[-6.8, -1.4, z], [6.8, -1.4, z], [0, -1.4, z+3.6]], [[6.8, 1.4, z], [-6.8, 1.4, z], [0, 1.4, z+3.6]]], ST); m.quads([[[6.8, -1.4, z], [6.8, 1.4, z], [0, 1.4, z+3.6], [0, -1.4, z+3.6]], [[-6.8, 1.4, z], [-6.8, -1.4, z], [0, -1.4, z+3.6], [0, 1.4, z+3.6]]], shade(ST, 1.1)); m.beam([0, 0, z+3.4], [0, 0, z+5.6], .3, '#e9e2d0', 0); m.beam([-.7, 0, z+4.8], [.7, 0, z+4.8], .3, '#e9e2d0', 0); m.pop()
    m.prism(s.g('w192573692'), 0, 4.5, '#b3a892', 0, '#a89d88')

@model('mo_guia', '東望洋燈塔', 'Guia Lighthouse & Chapel', 'w230576208', 15, ['w230576208', 'w230576209'], src='lighthouse 91 m asl, about 13.5 m tall; '+OSM)
def guia(m, s):
    W_, Y = '#f6f4ec', '#e0b54e'; m.cyl(0, 0, 3.9, 0, 10.2, W_, 0, 20, 3.0)
    for z in (0, 9.6): m.cyl(0, 0, 4.1 if z == 0 else 3.6, z, z+.9, Y, 0, 20)
    for a, z in ((-1.6, 4), (-1.6, 7), (1.2, 5.5)): m.push(3.5*math.cos(a), 3.5*math.sin(a), z, math.degrees(a)); m.box(0, 0, .5, .9, 0, 1.3, '#46525c'); m.pop()
    m.cyl(0, 0, 4.0, 10.5, 10.8, Y, 0, 20)
    for a in range(16): t = a*math.pi/8; m.beam([3.8*math.cos(t), 3.8*math.sin(t), 10.8], [3.8*math.cos(t), 3.8*math.sin(t), 11.9], .1, '#ffffff', 0)
    m.tube([[3.8*math.cos(t), 3.8*math.sin(t), 11.9] for t in np.linspace(0, 6.283, 17)[:-1]], .08, '#ffffff', 0, 4, True); m.cyl(0, 0, 1.7, 10.8, 13.2, '#fff2bf', 3, 12); m.revolve([(2.1, 13.2), (1.6, 14.2), (.5, 14.9), (.1, 15.6)], '#b03a2e', 0, 14)
    c = obb(big(s.g('w230576209')), 90); r = loc(s.r('w230576209'), *c[:3]); m.push(c[0], c[1], 0, c[2]); m.prism(r, -1, 4.6, W_, 0, '#d8cfbb'); x0, x1, y0, y1 = r[:, 0].min(), r[:, 0].max(), r[:, 1].min(), r[:, 1].max()
    L = np.array([[x0, -4.6], [x1, -4.6], [x1, 4.6], [x0, 4.6]]); m.quads([[[x0, -5, 4.5], [x1, -5, 4.5], [x1, 0, 7.6], [x0, 0, 7.6]], [[x1, 5, 4.5], [x0, 5, 4.5], [x0, 0, 7.6], [x1, 0, 7.6]]], '#a9533c'); m.tris([[[x1, -5, 4.5], [x1, 5, 4.5], [x1, 0, 7.6]], [[x0, 5, 4.5], [x0, -5, 4.5], [x0, 0, 7.6]]], W_); m.pop()

@model('mo_bank_of_china', '中國銀行大廈(澳門)', 'Bank of China Building Macau', 'w699456294', 166, ['w699456294', 'w356056416'], src='166 m, 38 storeys (OSM); '+OSM)
def boc(m, s):
    P_, G = '#c9a08e', '#50606c'; r = s.r('w699456294'); m.facade(r, 0, 40, 4.2, G, P_, .45, mull=4, mc=P_, mw=1.0, md=.5, smat=0, top='#aca49c')
    r = s.r('w356056416', .2); m.facade(r, 0, 150, 3.9, G, P_, .42, mull=3.4, mc='#dcb9a7', mw=.9, md=.5, smat=0, top='#aca49c'); q = ring(big(Polygon(r).buffer(-4, join_style=2))); m.facade(q, 150, 160, 3.4, G, P_, .4, mull=3.4, mc='#dcb9a7', smat=0, top='#9d958d'); m.parapet(q, 160, 6, 1, '#dcb9a7'); m.plant(q, 160, 5, n=3)

@model('mo_cultural_centre', '澳門文化中心', 'Macao Cultural Centre', 'w192179917', 26, ['w192179917'], src=OSM)
def mcc(m, s):
    c = obb(big(s.g('w192179917')), 32); r = loc(s.r('w192179917'), *c[:3]); m.push(c[0], c[1], 0, c[2]); m.facade(r, 0, 19, 4.7, '#cfd2cf', '#e8e8e3', .3, mat=0, top='#c3c6c2'); u, v = np.linspace(-46, 50, 13), np.linspace(-58, 62, 17); P = Polygon(r).buffer(5)      # ski-jump roof
    m.sheet([[[x, y*(.75+.25*math.cos(x/50)), 19.5+8*((y+58)/120)**2.2*(1-.2*abs(x)/50)] for y in v] for x in u], '#e9ebea', 2, 1., '#b8bcbb'); m.pop()

@model('mo_science_center', '澳門科學館', 'Macao Science Center', 'r2590433', 51, ['r2590433'], src='I. M. Pei / Pei Partnership; cone height approximated; '+OSM)
def msc(m, s):
    g = s.g('r2590433'); c = obb(big(g), 35); r = loc(s.r('r2590433'), *c[:3]); m.push(c[0], c[1], 0, c[2]); m.facade(r, 0, 12, 6, '#93a3ab', '#dfe2e0', .4, top='#c9cbc7'); A_ = '#c9cfd3'; P = Polygon(r); n = 40; x0 = r[:, 0].max()-30
    k = [(b0, z) for b0, z in ((23, 0), (22.5, 12), (20, 24), (16, 38), (12.5, 48))]         # leaning aluminium cone (exhibition centre), planetarium dome, conference rhomboid
    for (a, z0), (b, z1) in zip(k[:-1], k[1:]):
        R0, R1 = reg(n, a, 0, x0-z0*.10, 0), reg(n, b, 0, x0-z1*.10, 0)
        for j in range(4): t0, t1 = j/4, (j+1)/4; m.loft(R0+(R1-R0)*t0, z0+(z1-z0)*t0, R0+(R1-R0)*t1, z0+(z1-z0)*t1, shade(A_, 1.05 if j % 2 else .9), 2)
    T = reg(n, 12.5, 0, x0-4.8, 0); m.cap(T, lambda q: 48-(q[:, 0]-(x0-4.8))*.35, '#7f98a5', 1); m.loft(T, 48, T, 48-(T[:, 0]-(x0-4.8))*.35, A_, 2)
    m.cyl(x0-62, 0, 18, 0, 12, '#dfe2e0', 0, 32); m.dome(x0-62, 0, 18, 12, 14, A_, 2, 32, 7); m.loft(rect(40, 24, x0-115, 0), 0, rect(46, 24, x0-119, 0), 20, A_, 2); m.cap(rect(46, 24, x0-119, 0), 20, '#d5d9db', 2); m.pop()

@model('mo_kun_iam', '觀音蓮花苑', 'Kun Iam Statue', 'w231068755', 20, ['w231068755'], src='20 m bronze statue on lotus dome; '+OSM)
def kun(m, s):
    B = '#8f7a4e'; m.cyl(0, 0, 9.5, 0, 1.5, '#cfcac0', 0, 32); m.revolve([(9, 1.5), (8.4, 3.6), (6.4, 5.6), (3.4, 6.8), (2.6, 7)], '#a9a08a', 0, 16)
    for a in range(16): t = a*math.pi/8; e = np.array([math.cos(t), math.sin(t)]); n = np.array([-e[1], e[0]]); m.tris([[[*(e*9.2-n*1.6), 1.5], [*(e*9.2+n*1.6), 1.5], [*(e*7.6), 5.4]]], '#c2b8a0')
    m.revolve([(2.4, 6.8), (2.1, 9), (1.75, 13), (1.95, 17), (2.05, 19.2), (1.5, 21.2), (.8, 22)], B, 2, 14, ky=.8); m.sphere(0, 0, 23.3, 1.05, '#a28c5c', 2, 12, 8, 1.4); m.revolve([(1.4, 21.5), (1.35, 24), (.8, 25.6), (.1, 26.4)], B, 2, 12, 0, .3)

@model('mo_penha', '西望洋聖堂', 'Chapel of Our Lady of Penha', 'w655240811', 24, ['w655240811', 'w655240802'], src=OSM)
def penha(m, s):
    ST, SH, RF = '#c9c0ae', '#aea591', '#a3583f'; c = obb(big(s.g('w655240802')), -41); m.push(c[0], c[1], 0, c[2]); m.windows(rect(29, 10.5), 0, 9, 9, 4, ST, '#5a5a56', .3, .55, .25); m.quads([[[-14.5, -5.6, 9], [14.5, -5.6, 9], [14.5, 0, 12.5], [-14.5, 0, 12.5]], [[14.5, 5.6, 9], [-14.5, 5.6, 9], [-14.5, 0, 12.5], [14.5, 0, 12.5]]], RF); m.tris([[[14.5, -5.25, 9], [14.5, 5.25, 9], [14.5, 0, 12.5]], [[-14.5, 5.25, 9], [-14.5, -5.25, 9], [-14.5, 0, 12.5]]], ST)
    m.box(-13, 0, 5.4, 5.4, 0, 19, ST); m.box(-13, 0, 6, 6, 15, 15.7, SH); m.box(-13, 0, 6, 6, 18.6, 19.3, SH); m.dome(-13, 0, 2.6, 19.3, 3.4, SH, 0, 12, 5); m.beam([-13, 0, 22], [-13, 0, 25], .25, '#efe9da', 0); m.beam([-13.7, 0, 24.2], [-12.3, 0, 24.2], .25, '#efe9da', 0); m.pop()
    m.prism(s.g('w655240811').difference(s.g('w655240802')), -2, 6.5, ST, 0, RF)

# ---- bridges: z relative to mean sea level ------------------------------------------------------------------------------------
def deck(m, P, z, w, d, col='#c9c8c2', road='#6d6f70', rail='#dcdcd6'):
    """P centre line [n,2], z heights; box girder with parapets"""
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); f = lambda o, dz: np.c_[P+n*o, z+dz]
    L, R = f(w/2, 0), f(-w/2, 0); l, r = f(w*.28, -d), f(-w*.28, -d); q = lambda a, b: np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1)
    m.quads(q(R, L), road); m.quads(q(r, f(-w/2, -.6)), col); m.quads(q(f(-w/2, -.6), f(-w/2, 1.1)), rail); m.quads(q(f(w/2, 1.1), f(w/2, -.6)), rail); m.quads(q(f(w/2, -.6), l), col); m.quads(q(l, r), col); m.quads(q(f(-w/2+.4, 1.1), R+[0, 0, 0]), rail); m.quads(q(f(-w/2, 1.1), f(-w/2+.4, 1.1)), rail); m.quads(q(f(w/2-.4, 1.1), f(w/2, 1.1)), rail)
    m.quads(q(f(-.15, .03), f(.15, .03)), '#e8e6dc'); return t, n
def along(P, step):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.linspace(0, d[-1], int(d[-1]/step)+1); return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1), s, d[-1]
_LN = []
def roadz(P, o, r):
    """height of the ground road layer (data/derived/ln_*) along the centre line P (local m, origin o): mean of the parallel bridge ribbons within r m, so that model deck and road meet"""
    if not _LN:
        I = np.load(A+'/data/derived/ln_items.npy', mmap_mode='r'); V = np.load(A+'/data/derived/ln_verts.npy', mmap_mode='r'); k = (np.asarray(I['flags']) & 1 > 0) & np.isin(I['cls'], (1, 2, 3, 4)) & (np.asarray(I['x0']) > -20000) & (np.asarray(I['x1']) < -10000) & (np.asarray(I['y0']) < -77000) & (np.asarray(I['y1']) > -84000); Q = []
        for i in np.nonzero(k)[0]: v = np.asarray(V[I['v0'][i]:I['v0'][i]+I['nv'][i]]).astype('f8'); v = v[np.isfinite(v[:, 2])]; Q += [np.c_[v[:-1], v[1:]]] if len(v) > 1 else []
        _LN.append(np.concatenate(Q))
    S = _LN[0]-np.r_[o, 0, o, 0]; t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; d = S[:, 3:5]-S[:, :2]; L = np.maximum(np.hypot(*d.T), 1e-6); z = np.full(len(P), np.nan)
    for i, p in enumerate(P):
        k = np.clip(((p-S[:, :2])*d).sum(1)/L**2, 0, 1); e = np.hypot(*(S[:, :2]+d*k[:, None]-p).T); g = (e < r) & (np.abs(d@t[i])/L > .95)
        if g.any(): y = S[g, 2]+(S[g, 5]-S[g, 2])*k[g]; z[i] = y[y > y.max()-2.5].mean()     # upper deck
    g = np.isfinite(z); q = np.arange(len(P)); return np.interp(q, q[g], z[g])-.25
def sat(P, sa, o, lat): y = float(np.ravel(ll2xy(113.55, lat)[1])[0])-o[1]; return sa[int(np.argmin(abs(P[:, 1]-y)))]     # station on the centre line at a latitude read from Sentinel-2
def piers(m, P, s, z, every, w, th, d, skip=(), col='#bdbcb6', two=False):
    for q in np.arange(every/2, s[-1], every):
        if any(a < q < b for a, b in skip): continue
        i = int(np.argmin(abs(s-q))); t = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]; a = math.degrees(math.atan2(t[1], t[0])); m.push(P[i, 0], P[i, 1], 0, a)
        for o in ((-w*.28, w*.28) if two else (0,)): m.box(0, o, th, w*.16 if two else w*.4, -6, z[i]-d, col)
        m.box(0, 0, th*1.7, w*.7, -6, 2.5, shade(col, .92)); m.pop()

@model('mo_sai_van_bridge', '西灣大橋', 'Sai Van Bridge', (113.53667, 22.17125), 85, [], src='main span 180 m, side spans 110 m, pylons 48 m above deck (Wikipedia); alignment OSM; M-shaped pylons', absz=True)
def saivan(m, s):
    a, b = line('l46510094', s.o), line('l164166938', s.o); b = b if np.hypot(*(b[0]-a[0])) < np.hypot(*(b[-1]-a[0])) else b[::-1]; A_, sa, L = along(a, 10); B_, _, _ = along(b, 10); B_ = np.stack([np.interp(np.linspace(0, 1, len(A_)), np.linspace(0, 1, len(B_)), B_[:, k]) for k in (0, 1)], 1); P = (A_+B_)/2; P, sa, L = along(P, 10); mid = sat(P, sa, s.o, 22.17542)     # pylons at 22.17614 / 22.17470 N
    z = roadz(P, s.o, 16); t, n = deck(m, P, z, 28, 5.5); piers(m, P, sa, z, 60, 26, 3, 5.4, [(mid-205, mid+205)], two=True); at = lambda q: (np.array([np.interp(q, sa, P[:, 0]), np.interp(q, sa, P[:, 1])]), np.interp(q, sa, z))
    W_ = '#eceae2'; th = P[-1]-P[0]; ang = math.degrees(math.atan2(th[1], th[0])); H = 85
    for sg in (-1, 1):
        c, zd = at(mid+sg*90); m.push(c[0], c[1], 0, ang); m.box(0, 0, 14, 40, -6, 4, '#b8b6ae')
        for sy in (-1, 1): m.beam([0, sy*17, 3], [0, sy*17, 26], 4.2, W_, 0, 5); m.beam([0, sy*17, 26], [0, sy*11, H], 3.4, W_, 0, 4.4); m.beam([0, sy*11, H-2], [0, 0, zd+18], 2.6, W_, 0, 3.6)     # M form
        m.beam([0, -17, zd-7], [0, 17, zd-7], 3, W_, 0, 4); m.pop()
        for sy in (-1, 1):
            for k in range(11):
                for dr in (-1, 1):
                    q = mid+sg*90+dr*(14+7.6*k); p, zz = at(q); i = int(np.argmin(abs(sa-q))); e = p+n[i]*sy*13.2; j = int(np.argmin(abs(sa-(mid+sg*90)))); top = c+n[j]*sy*(11+.8*(10-k)/10); m.tube([[*top, H-3-2.6*(10-k)], [*e, zz+1]], .22, '#e9d27a', 2, 3)

@model('mo_friendship_bridge', '友誼大橋', 'Friendship Bridge', (113.56336, 22.18270), 61, [], src='two cable-stayed navigation spans, 112 m each; alignment OSM; pylon height approximated', q=2, absz=True)
def friendship(m, s):
    a, b = line('l241886409', s.o), line('l317670569', s.o); A_, _, _ = along(a, 12); b = b if np.hypot(*(b[0]-a[0])) < np.hypot(*(b[-1]-a[0])) else b[::-1]; B_, _, _ = along(b, 12); u = np.linspace(0, 1, 400); f = lambda X: np.stack([np.interp(u, np.linspace(0, 1, len(X)), X[:, k]) for k in (0, 1)], 1); P, sa, L = along((f(A_)+f(B_))/2, 12)
    # navigation openings from Sentinel-2
    c1, c2 = sat(P, sa, s.o, 22.1804), sat(P, sa, s.o, 22.18998); z = roadz(P, s.o, 14); t, n = deck(m, P, z, 19, 3.2); piers(m, P, sa, z, 35, 18, 2, 3.1, [(c1-95, c1+95), (c2-95, c2+95)], two=True); at = lambda q: (np.array([np.interp(q, sa, P[:, 0]), np.interp(q, sa, P[:, 1])]), np.interp(q, sa, z))
    for c in (c1, c2):
        for sg in (-1, 1):
            p, zd = at(c+sg*56); i = int(np.argmin(abs(sa-(c+sg*56)))); ang = math.degrees(math.atan2(t[i, 1], t[i, 0])); m.push(p[0], p[1], 0, ang); m.box(0, 0, 10, 26, -6, 3.5, '#b8b6ae')
            for sy in (-1, 1): m.box(0, sy*10.6, 3, 2.2, 0, zd+27, '#ece9df')
            m.box(0, 0, 2.4, 22, zd-5, zd-3, '#ece9df'); m.box(0, 0, 2.4, 22, zd+18, zd+20, '#ece9df'); m.pop()
            for sy in (-1, 1):
                for k in range(7):
                    for dr in (-1, 1): q = c+sg*56+dr*(9+6.4*k); e, zz = at(q); j = int(np.argmin(abs(sa-q))); m.tube([[*(p+n[i]*sy*10.6), zd+8+2.8*k], [*(e+n[j]*sy*9.2), zz+1]], .18, '#d9d6c8', 2, 3)

@model('mo_nobre_de_carvalho_bridge', '嘉樂庇總督大橋', 'Governor Nobre de Carvalho Bridge', (113.54631, 22.17601), 35, [], src='2 570 m, high point ~35 m; alignment OSM', absz=True)
def nobre(m, s):
    P, sa, L = along(line('l22988070', s.o), 10); lo = P[0] if P[0, 1] > P[-1, 1] else P[-1]; z = roadz(P, s.o, 9);     # crest 35 m at 22.1801 N (dsop.gov.mo; navigation opening from Sentinel-2)
    t, n = deck(m, P, z, 11.5, 2.2, '#d5d3ca'); piers(m, P, sa, z, 35, 11, 1.2, 2.1, two=True)
    for i in range(0, len(P), 5):
        for sy in (-1, 1): m.beam([*(P[i]+n[i]*sy*5.5), z[i]+1], [*(P[i]+n[i]*sy*5.5), z[i]+8], .2, '#e8e6de', 0)

@model('mo_macau_bridge', '澳門大橋', 'Macau Bridge (fourth crossing)', (113.57336, 22.18110), 53, [], src='steel truss, two 280 m navigation spans, eight lanes (Arup); clearance 30 m, structures below 53 m (dsop.gov.mo); span and truss positions from Sentinel-2, truss outline approximated; alignment OSM', q=2, absz=True)
def fourth(m, s):
    a, b = line('l635696593', s.o), line('l851359758', s.o); P, sa, L = along(a, 10); B_, _, _ = along(b, 2); N = B_[np.array([np.argmin(((B_-p)**2).sum(1)) for p in P])]; g = np.hypot(*(N-P).T); P = P+(N-P)/2*np.clip(1-(g-45)/40, 0, 1)[:, None]; P, sa, L = along(P, 10)     # middle of both carriageways
    z = roadz(P, s.o, 20); W_ = 36.4     # 34.5 m wide (Wikipedia), carriageways 25 m apart (OSM)
    t, n = deck(m, P, z, W_, 3.3, '#d3d6d7'); e0, e1 = sorted((sat(P, sa, s.o, 22.1868), sat(P, sa, s.o, 22.17448))); c1, c2 = sorted((sat(P, sa, s.o, 22.1837), sat(P, sa, s.o, 22.1775))); piers(m, P, sa, z, 60, W_-3, 3, 3.2, [(e0-20, e1+20)], two=True)
    at = lambda q, o, dz: np.r_[np.array([np.interp(q, sa, P[:, 0]), np.interp(q, sa, P[:, 1])])+np.array([np.interp(q, sa, n[:, 0]), np.interp(q, sa, n[:, 1])])*o, np.interp(q, sa, z)+dz]; S_ = [e0, c1-140, c1+140, (c1+c2)/2, c2-140, c2+140, e1]; C = '#eef2f3'; hw = 5.7     # truss planes stand between carriageways and the motorcycle lanes in the middle (gap in OSM, bright strip in Sentinel-2)
    up = lambda q: 7.5+8.6*max(math.exp(-((q-k)/62)**2) for k in (S_[1], S_[2], S_[4], S_[5])); dn = -2.4; lean = lambda h: hw-.14*(h-dn)     # truss planes lean inwards
    Q = np.linspace(e0, e1, int((e1-e0)/14)+1)
    for sg in (-1, 1):
        T_ = [at(q, sg*lean(up(q)), up(q)) for q in Q]; D_ = [at(q, sg*hw, dn) for q in Q]
        for i in range(len(Q)-1): m.beam(T_[i], T_[i+1], 1.6, C); m.beam(D_[i], D_[i+1], 1.4, C); m.beam(D_[i], T_[i], .9, C); m.beam(*((D_[i], T_[i+1]) if i % 2 else (T_[i], D_[i+1])), .8, C)
        m.beam(D_[-1], T_[-1], .9, C)
    for q in Q[::2]: h = up(q); m.beam(at(q, -lean(h), h), at(q, lean(h), h), .9, C)
    for q in S_:
        p = at(q, 0, 0); i = int(np.argmin(abs(sa-q))); m.push(p[0], p[1], 0, math.degrees(math.atan2(t[i, 1], t[i, 0]))); [m.box(0, o, 7, 9, -6, p[2]-3.6, '#bfc1bd') for o in (-10, 10)]; m.box(0, 0, 16, W_+4, -6, 4, '#aeb0ac'); m.pop()
    print('   Macau Bridge: carriageways apart', np.median(g).round(1), 'deck width', round(W_, 1), 'truss', round(e0), round(c1), round(c2), round(e1))
