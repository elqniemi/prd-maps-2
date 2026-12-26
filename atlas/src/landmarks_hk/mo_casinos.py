"""Macau resorts (procedural). Footprints: OSM; heights: published / OSM tags."""
from kit import *
OSM = 'footprint OpenStreetMap (ODbL)'
def ellipse(a, b, n=40, p=2.0):                               # superellipse ring
    t = np.arange(n)*2*np.pi/n; c, s = np.cos(t), np.sin(t); return np.stack([a*np.sign(c)*abs(c)**(2/p), b*np.sign(s)*abs(s)**(2/p)], 1)
def frame(m, s, k, near=0):                                   # push oriented frame of a footprint; returns ring in it, w, d
    q = big(s.g(k)); c = obb(q, near); m.push(c[0], c[1], 0, c[2]); return loc(s.r(k, .4), *c[:3]), c[3], c[4]
def parapet(m, r, h, H, w, c, mt=0): m.parapet(r, h, H, w, c, mt); q = ccw(inset(ccw(r), w+.02)); m.loft(q[::-1], h, q[::-1], h+H, shade(c, .80), mt)      # inner side in its own tone: stays dark at night
def lamp(m, x, y, z, h=4.): m.cyl(x, y, .09, z, z+h, '#6b6f70', 2, 4); m.box(x, y, .7, .7, z+h, z+h+.3, '#fff1d6', 3)
def dress(m, r, h, seed=1, avoid=(), deck=None, roof='#a9a89f'):
    """schematic roof content of wide podiums on a grid along the main axis: chillers, ducts, skylights, stair heads, walkways; keeps clear of towers and pool decks"""
    P = big(Polygon(r).buffer(-4)) if isinstance(r, np.ndarray) else big(r.buffer(-4)); rng = np.random.default_rng(seed); no = [shapely.make_valid(Polygon(a) if isinstance(a, np.ndarray) else a).buffer(4) for a in avoid]+([deck.buffer(3)] if deck is not None else []); F = P.difference(shapely.union_all(no)) if no else P
    a = obb(P); m.push(a[0], a[1], 0, a[2]); F = shapely.transform(F, lambda c: loc(c, *a[:3])); shapely.prepare(F); GX, GY = 27, 21; nx, ny = int(a[3]/GX)+1, int(a[4]/GY)+1
    ok = lambda x, y, w, d: F.contains(sbox(x-w/2, y-d/2, x+w/2, y+d/2))
    free = rng.random((nx//3+1, ny//3+1)) < .34                      # whole areas of plain roof
    for _ in range(int(nx*ny*.16)):                               # few roof fields of different size, almost in the tone of the roof
        w, d = rng.uniform(14, 62), rng.uniform(10, 38); x, y = rng.uniform(-.5, .5)*a[3], rng.uniform(-.5, .5)*a[4]
        if ok(x, y, w, d): m.prism(rect(w, d, x, y), h, h+.06+.02*rng.random(), shade(roof, rng.choice([.965, .98, 1.025])))
    for i in range(nx):
        for j in range(ny):
            x, y = (i-(nx-1)/2)*GX+rng.uniform(-3, 3), (j-(ny-1)/2)*GY+rng.uniform(-2.5, 2.5); k = rng.random()
            if free[i//3, j//3]: continue
            if ok(x, y, GX-3, GY-3):
                if rng.random() < .30: lamp(m, x-GX/2, y-GY/2, h)
                if k < .34:                                       # bank of chillers with fans, screen on two sides
                    nu = rng.integers(3, 6)
                    for q in range(nu):
                        for v in (-1, 1): X, Y = x+(q-(nu-1)/2)*4.4, y+v*3.6; m.box(X, Y, 3.6, 5.4, h, h+2.6, '#cfd1cc', 0, top='#b8bab6'); [m.cyl(X, Y+o, 1.1, h+2.6, h+2.95, '#e2e3df', 2, 8, top='#565a5c') for o in (-1.35, 1.35)]
                    m.box(x, y+8.4, nu*4.4+2, .3, h, h+3.4, '#9ea3a2')
                elif k < .46:                                     # ridged skylights
                    gl = '#8fb0bd' if rng.random() < .3 else '#86a5b1'      # lit | dark at night
                    for v in (-1, 0, 1):
                        X0, X1, Y = x-9.5, x+9.5, y+v*5.6; m.box(x, Y, 19.4, 3.8, h, h+.6, '#d8d8d2'); m.quads([[[X0, Y-1.7, h+.6], [X1, Y-1.7, h+.6], [X1, Y, h+1.9], [X0, Y, h+1.9]], [[X0, Y, h+1.9], [X1, Y, h+1.9], [X1, Y+1.7, h+.6], [X0, Y+1.7, h+.6]]], gl, 1); m.tris([[[X0, Y+1.7, h+.6], [X0, Y-1.7, h+.6], [X0, Y, h+1.9]], [[X1, Y-1.7, h+.6], [X1, Y+1.7, h+.6], [X1, Y, h+1.9]]], gl, 1)
                elif k < .68:                                     # air handling units with ducts
                    m.box(x-6, y, 7, 4.4, h, h+3.2, '#d6d4cb', 0, top='#b7b8b3'); m.box(x+5, y+4, 5, 3.4, h, h+2.4, '#c2c5c3', 0, top='#a9adab'); m.beam([x-2.5, y, h+1.3], [x+11, y, h+1.3], 1.1, '#dfe1de', 2); m.beam([x+5, y, h+1.3], [x+5, y+2.4, h+1.3], 1.1, '#dfe1de', 2); m.beam([x-6, y-2.2, h+1.1], [x-6, y-9, h+1.1], 1., '#dfe1de', 2)
                elif k < .77:                                     # stair head with lit door, tank
                    m.box(x, y, 7, 4.6, h, h+3.4, '#dcd9cf', 0, top='#b4b3ab'); m.quads([[[x-1, y-2.34, h+.1], [x+.2, y-2.34, h+.1], [x+.2, y-2.34, h+2.2], [x-1, y-2.34, h+2.2]]], '#ffe9c2', 0); m.cyl(x+8, y+2, 2.1, h, h+3.2, '#c9cdcc', 2, 14)
            else:
                X, Y = x+rng.uniform(-6, 6), y+rng.uniform(-4, 4)
                if ok(X, Y, 6, 5) and k < .6: m.box(X, Y, rng.uniform(3, 5), rng.uniform(2.6, 4), h, h+rng.uniform(1.8, 3), '#cbcac3', 0, top='#aeb0ab')
    m.pop()
def pooldeck(m, pool, area, h, seed=2):                         # mapped pool on a podium roof: water, edge, timber deck, parasols, trees and lamps
    rng = np.random.default_rng(seed); D_ = area; m.prism(D_, h, h+.3, '#cbb894', 0); m.prism(pool.buffer(1.4), h+.3, h+.7, '#efe9dc', 0); m.cap(pool, h+.74, '#5fc4cc', 0); shapely.prepare(D_)
    for q, st in ((pool.buffer(4.2), 5.), (pool.buffer(8.5), 6.5)):
        for x, y in resample(ring(big(q)).copy(), st):
            if D_.contains(Point(x, y).buffer(1.6)): k = rng.random(); k < .45 and (m.cyl(x, y, 1.5, h+2.3, h+2.9, '#f2efe6', 0, 8, .1), m.cyl(x, y, .06, h+.3, h+2.3, '#8a7a63', 0, 4)); .45 <= k < .7 and lamp(m, x, y, h+.3, 3.2)
    x0, y0, x1, y1 = D_.bounds
    for x in np.arange(x0, x1, 6.5):
        for y in np.arange(y0, y1, 6.5):
            X, Y = x+rng.uniform(-2, 2), y+rng.uniform(-2, 2); p = Point(X, Y)
            if D_.contains(p.buffer(1.5)) and pool.distance(p) > 11 and rng.random() < .62: m.tree(X, Y, h+.3, rng.uniform(4, 8), int(rng.integers(99)))
            elif D_.contains(p.buffer(1.5)) and pool.distance(p) > 11 and rng.random() < .3: lamp(m, X, Y, h+.3)
def pod(m, s, k, h, wall, band, fl=6, glass=None, seed=1, avoid=(), pool=None):      # podium from its mapped outline with cornices, roof edge and roof content
    g = s.g(k)
    for p in polys(g):
        r = ring(p.simplify(.8))
        if p.area < 400: m.prism(p, 0, h, wall, 0, '#b0aca0'); continue
        m.prism(p, 0, h, wall, 0, '#a9a89f'); m.windows(corners(r), 1, h-2, 6.6, 5.2, wall, glass or '#7f7a6c', .56, .66, walls=False); m.bands(r, 0, h, fl*2, .9, .6, band, lo=fl*2-1.4)
    P = big(g); no = [s.g(a) if isinstance(a, str) else a for a in avoid]; dk = None
    if pool: q = big(s.g(pool) if isinstance(pool, str) else pool); dk = big(q.buffer(24).intersection(P.buffer(-5)).difference(shapely.union_all([a.buffer(2) for a in no]))); pooldeck(m, q, dk, h, seed)
    parapet(m, ring(P.simplify(.8)), h, 1.4, .5, band); dress(m, P, h, seed, no, dk)
def podium(m, r, h, wall, roof, band=None, glass=None, fl=6):
    m.facade(r, 0, h, fl, glass or wall, band or shade(wall, 1.15), .35, mat=0 if not glass else 1, smat=0, top=roof); parapet(m, r, h, 1.4, .6, band or shade(wall, 1.1))

def jets(m, s, lake, d, step):                                # fountains of the performance lake: two rows inside its real outline (OSM), water itself comes from the map
    rng = np.random.default_rng(1); q = big(s.g(lake))
    for k, (e, h) in enumerate(((d, 9), (2*d, 16))):
        for x, y in resample(ring(big(q.buffer(-e)).simplify(1.5)), step*(1+k*.4)): z = h*(.8+.4*rng.random()); m.cyl(x, y, .75, -1, z, '#e8f5f8', 3, 6, .22); m.cyl(x, y, 1.3, 0, .4, '#dff0f4', 3, 8, .6)
@model('mo_grand_lisboa', '新葡京酒店', 'Grand Lisboa', 'w192182404', 258, ['w192182404', 'w192182405'], src='height 258 m Skyscraper Center/Wikipedia; AECOM: crown cantilevers >20 m each side; '+OSM)
def grand_lisboa(m, s):
    G, G2, GD = '#d9a63a', '#b57f22', '#7d5517'; r, w, d = frame(m, s, 'w192182404', 45)
    P = Polygon(r); body = P.difference(sbox(-60, -60, 4, 4)).buffer(0); body = big(body); podium(m, ring(body), 30, '#c79a4a', '#a7a298', '#e8c476', '#8a6a34', 5)
    m.prism(P, 0, 9, '#b08a4a', 0, '#a09a90')
    # egg shaped casino dome with a mosaic of gold panels
    cx, cy, R, H = -4, -6, 42., 52.; n, k = 84, 20; rng = np.random.default_rng(3); T = np.linspace(-.18, math.pi/2, k+1); pal = [hexc(c) for c in ('#e9b949', '#c98f2b', '#f3d27a', '#8d5f1e', '#d7a13b', '#a9762a', '#4f6d8a')]
    for i, (a, b) in enumerate(zip(T[:-1], T[1:])):
        p0, p1 = (reg(n, R*math.cos(t), (i+j)*math.pi/n, cx, cy) for j, t in ((0, a), (1, b))); z0, z1 = 9+H*max(0, math.sin(a)) if i else 0, 9+H*.82*math.sin(b); z0 = 9+H*.82*max(0, math.sin(a)) if i else 0
        jn = np.roll(np.arange(n), -1); A0 = np.c_[p0, np.full(n, z0)]; B0 = np.c_[p1, np.full(n, z1)]
        t1 = np.stack([A0, A0[jn], B0], 1); t2 = np.stack([A0[jn], B0[jn], B0], 1); m.tris(t1, np.array([pal[q] for q in rng.integers(0, 7, n)]), 1); m.tris(t2, np.array([pal[q] for q in rng.integers(0, 7, n)]), 1)
    # tower: waisted stem that flares into a lotus crown
    c = loc(s.g('w192182405').centroid.coords[0], *obb(big(s.g('w192182404')), 45)[:3]); ang = obb(big(s.g('w192182405')))[2]-obb(big(s.g('w192182404')), 45)[2]; m.push(c[0], c[1], 0, ang)
    az = lambda z: np.interp(z, [0, 60, 105, 135, 165, 195, 222], [15.5, 15.5, 16.5, 19.5, 24, 29.5, 34]); bz = lambda z: np.interp(z, [0, 110, 170, 222], [13.5, 14, 15, 15.5])
    sec = lambda z: ellipse(az(z), bz(z), 36, 2.5)
    m.facade(sec, 20, 222, 4.0, '#6e4d1b', '#e0b04a', .42, mull=3.2, mc='#efc96a', mw=.5, md=.6, vary=.12)
    def leaf(x0, z0, W, H, lean, sy, col, y0=None, depth=0.):     # pointed petal: x0 centre at base, leaning sideways and out
        u, v = np.linspace(-1, 1, 7), np.linspace(0, 1, 9); L = []
        for q in v:
            hw = W/2*(1-q**2.4)**.8*(.55+.45*min(1, q*3)); xc = x0+lean*q**1.6; z = z0+H*q; yy = (bz(min(z, 222))*math.sqrt(max(.05, 1-(min(abs(xc), az(min(z, 222))*.97)/az(min(z, 222)))**2.5)) if y0 is None else y0)+1.2+5*q**2
            L.append([[xc+hw*t, sy*(yy-1.6*t*t), z-abs(t)*2.0*q] for t in u])
        L = np.array(L); cc = np.array([[shade(col, 1.12 if (j % 2 == 0) else .8) for j in range(6)] for i in range(8)]).reshape(-1, 3); m.sheet(L, cc, 2, .5, shade(col, .7))
        for e in (0, -1): m.tube(L[:, e], .45, '#ffe19a', 2, 4)
    for sy in (-1, 1):
        for x0, z0, W, H, lean in ((-7, 105, 13, 62, -5), (7, 105, 13, 62, 5), (0, 120, 13, 66, 0)): leaf(x0, z0, W, H, lean, sy, G2)
        for x0, z0, W, H, lean in ((-18, 160, 15, 70, -16), (18, 160, 15, 70, 16), (-10, 168, 16, 76, -7), (10, 168, 16, 76, 7), (0, 176, 17, 82, 0)): leaf(x0, z0, W, H, lean, sy, G)
    for sx in (-1, 1):                                            # end petals
        u, v = np.linspace(-1, 1, 7), np.linspace(0, 1, 9); L = np.array([[[sx*(az(min(130+100*q, 222))+1.4+4*q*q), 13*t*(1-q**2.4)**.8, 130+100*q] for t in u] for q in v]); m.sheet(L, G, 2, .5, GD)
    m.cap(sec(222), 222, '#8d7340'); m.loft(ellipse(20, 10, 24), 222, ellipse(9, 6, 24), 240, G2, 2); m.cyl(0, 0, 1.2, 240, 257, '#ffe7ad', 2, 8, .3)

@model('mo_hotel_lisboa', '葡京酒店', 'Hotel Lisboa', 'r13857747', 77, ['r13857747', 'w807699986', 'w807699987', 'w807699988'], src=OSM)
def hotel_lisboa(m, s):
    Y, W_ = '#e3b24c', '#f4efe2'; c = s.g('w807699986').centroid; r = s.r('r13857747'); m.prism(Polygon(r), 0, 12, '#d9c9a0', 0, '#b3ab9a')
    m.push(c.x, c.y)                                              # cylindrical 'birdcage' drum with crown
    m.windows(reg(40, 21), 0, 37, 3.1, 3.3, Y, '#5a4630', .55, .55); m.bands(reg(40, 21), 6, 37, 3.1, .7, .9, W_)
    for a in range(20): t = a*math.pi/10; m.beam([21.8*math.cos(t), 21.8*math.sin(t), 4], [21.8*math.cos(t), 21.8*math.sin(t), 40], .9, W_, 0)
    m.cyl(0, 0, 23.5, 37, 39.5, W_, 0, 40); m.revolve([(20, 39.5), (17, 44), (10, 47.5), (3, 49.5)], '#c9852c', 0, 24)
    for a in range(16): t = a*math.pi/8; m.tube([[22.5*math.cos(t), 22.5*math.sin(t), 39.5], [24*math.cos(t), 24*math.sin(t), 45], [20*math.cos(t), 20*math.sin(t), 51]], .5, '#f0c860', 2, 4); m.sphere(20*math.cos(t), 20*math.sin(t), 51.6, .9, '#ffd977', 2, 6, 4)
    m.cyl(0, 0, 3, 49.5, 55, W_, 0, 12); m.sphere(0, 0, 57, 2.6, '#ffd977', 2, 10, 6); m.pop()
    for k, h, col in (('w807699987', 37.3, Y), ('w807699988', 76.8, '#e9c67a')):
        q = s.r(k); m.windows(q, 0, h, 3.1, 3.4, col, '#4d4438', .6, .5); m.bands(q, 6, h, 3.1, .55, .7, W_); m.cap(q, h, '#aaa294'); parapet(m, q, h, 1.8, .5, W_); m.plant(q, h, 5, seed=2, n=4)

@model('mo_wynn_macau', '永利澳門', 'Wynn Macau & Encore', 'r6279959', 177.5, ['r6279959', 'w192179929', 'w192179934', 'w378721696'], src='heights OSM; '+OSM)
def wynn(m, s):
    B, C = '#7a4a2a', '#ead9b8'; g = s.g('r6279959'); m.prism(g, 0, 23, '#d8c39a', 0, '#b9b1a0')
    q = ring(big(g)); m.bands(q, 3, 23, 6.6, .8, .6, '#f0e3c6'); dress(m, big(g), 23, 1, [s.r('w192179929'), s.r('w192179934'), s.r('w378721696')], roof='#b9b1a0')
    for k, h, z0 in (('w192179929', 94.5, 15), ('w192179934', 177.5, 15)):
        q = resample(s.r(k, .15), 9); m.facade(q, z0, h-4, 3.6, B, C, .28, mull=4.5, mc='#9b6a3f', mw=.35, md=.3, vary=.1); m.facade(q, h-4, h, 4, C, top='#8f8577', mat=0); parapet(m, q, h, 2.2, .6, C)
        i = inset(q, 5); 
        if Polygon(i).is_valid and Polygon(i).area > 100: m.prism(i, h, h+5, '#a58a62', 0, '#8f8577')
    m.prism(s.g('w378721696').difference(s.g('w192179934')), 0, 28, '#caa873', 0, '#a59c8b')
    jets(m, s, 'w192180036', 9, 5)

@model('mo_mgm_macau', '澳門美高梅', 'MGM Macau', 'w192179915', 154, ['w192179915', 'w605485397'], src='three wave tiers gold/platinum/rose gold (Forbes Travel Guide); height 154 m unverified; '+OSM)
def mgm(m, s):
    r = s.r('w192179915', .6); podium(m, r, 20.3, '#b8a27c', '#a8a498', '#e2d3b4', '#6f7f86', 6.5); dress(m, r, 20.3, 2, [s.r('w605485397'), reg(24, 30, 0, *(np.array(obb(r, 23)[:2])))], roof='#a8a498')
    q0 = loc(s.r('w605485397', .1), *obb(big(s.g('w605485397')), 23)[:3]); c = obb(big(s.g('w605485397')), 23); m.push(c[0], c[1], 0, c[2]); x = np.linspace(-60, 60, 41)
    for (z0, z1, ph, amp, gl, sp) in ((18, 62, 0, 4.2, '#b98a2f', '#f0ce7c'), (62, 106, 2.1, 4.2, '#8b98a0', '#dfe5e8'), (106, 150, 4.2, 4.2, '#a8694a', '#ecc0a0')):
        f = -8.5+amp*np.sin(x/60*math.pi*1.55+ph)*-1; b = 8.5+amp*.8*np.sin(x/60*math.pi*1.55+ph+.6); R = np.r_[np.c_[x, f], np.c_[x[::-1], b[::-1]]]; R = ccw(R)
        m.facade(R, z0, z1-1.6, 3.6, gl, sp, .3, mull=3., mc=sp, mw=.25, md=.25, vary=.06); o = inset(R, -1.); m.loft(o, z1-1.6, o, z1, shade(sp, 1.1), 2); m.cap(o, z1, '#a9a294'); m.cap(o, z1-1.6, sp, 0, True)
    m.box(0, 0, 60, 8, 150, 154, '#b9a98a')
    m.pop(); l = np.array([Polygon(r).centroid.x, Polygon(r).centroid.y]); g = obb(r, 23); m.push(g[0], g[1], 0, g[2]); m.push(-40, 40); m.cyl(0, 0, 27, 20.3, 24, '#d9d2c2', 0, 24); m.dome(0, 0, 26, 24, 12, '#9fc6d2', 1, 24, 6)     # Grande Praça glass dome
    for a in range(12): t = a*math.pi/6; m.tube([[26.2*math.cos(t)*math.cos(e), 26.2*math.sin(t)*math.cos(e), 24.1+12.1*math.sin(e)] for e in np.linspace(0, 1.57, 7)], .35, '#f1ead8', 2, 4)
    m.pop(); m.pop()

@model('mo_wynn_palace', '永利皇宮', 'Wynn Palace', 'w498346215', 140, ['w498346215', 'w441917249'], src='hotel height 117 m (OSM); '+OSM)
def wynn_palace(m, s):
    g = s.g('w498346215'); m.prism(g, 0, 21.7, '#e6d6b2', 0, '#c2b9a5'); q = ring(big(g).simplify(1)); m.bands(q, 2, 21, 6.5, .7, .5, '#f6ead0'); dress(m, big(g), 21.7, 3, [s.r('w441917249')], roof='#c2b9a5')
    r = resample(s.r('w441917249', .3), 10); m.facade(r, 15, 113, 3.6, '#8a5a34', '#efdcb6', .32, mull=5, mc='#c99c63', mw=.4, md=.35, vary=.08); m.facade(r, 113, 119, 6, '#f1e2c2', mat=0, top='#a39a88'); parapet(m, r, 119, 2, .8, '#f6ead0')
    c = obb(big(s.g('w441917249'))); m.push(c[0], c[1], 0, c[2])
    for y in (-62, 0, 62): m.cyl(0, y, 8, 119, 124, '#e8d3a2', 0, 24); m.dome(0, y, 8, 124, 7, '#caa24f', 2, 24, 5)
    m.pop()
    jets(m, s, 'w441917246', 14, 7.5)

@model('mo_mgm_cotai', '美獅美高梅', 'MGM Cotai', 'w747484359', 155, ['w747484359', 'w747484368'], q=2, src='jewel-box massing (Architect Magazine); tower height estimated 155 m; '+OSM)
def mgm_cotai(m, s):
    g = s.g('w747484359'); m.prism(g, 0, 27, '#8f7a5a', 0, '#aaa496'); q = ring(big(g).simplify(1)); m.bands(q, 3, 27, 6, 1.0, .8, '#d9b36a', 2); dress(m, big(g), 27, 4, [s.r('w747484368')], roof='#aaa496')
    c = obb(big(s.g('w747484368')), 90); r = loc(s.r('w747484368', .3), *c[:3]); m.push(c[0], c[1], 0, c[2]); P = Polygon(r); rng = np.random.default_rng(8); pal = [('#b8862f', '#f1d083'), ('#7c5a35', '#d8b27a'), ('#8f9aa0', '#e6e9ea'), ('#a36a3c', '#eab98a'), ('#5f6c74', '#c6ced2')]; xs = np.linspace(-116, 116, 9); z = 24
    for lv in range(7):                                           # shuffled, cantilevered boxes
        h = 18.5; sh = rng.uniform(-6, 6)
        for i in range(8):
            a, b = xs[i]+(sh if i else 0), xs[i+1]+(sh if i < 7 else 0); cut = P.intersection(sbox(a, -60, b, 60)); 
            if cut.is_empty or (lv == 6 and rng.random() < .3): continue
            k = rng.integers(0, 5); o = ring(big(cut.buffer(rng.choice([0, 0, 1.6, 3.0, -1.2]), join_style=2))); m.facade(o, z+.4, z+h-.8, 3.6, *pal[k], .3, mull=3.6, mc=pal[k][1], mw=.4, md=.4); m.cap(o, z+.4, pal[k][1], 0, True); m.prism(o, z+h-.8, z+h, pal[k][1], 2, '#a39d90')
        z += h
    m.pop()

@model('mo_galaxy', '澳門銀河', 'Galaxy Macau', 'w348538046', 190, ['w192095893', 'w333975741', 'w333975805'], q=2, src='Galaxy/Banyan/Okura tower 115 m (OSM); phase 2 53 levels (OSM), height estimated 190 m; '+OSM)
def galaxy(m, s):
    pod(m, s, 'w333975805', 23.8, '#e6d3a8', '#f7ecd0', 6, seed=11, avoid=['w192095893', 'w333975741'], pool='w332707313')
    for k, h, near, xs in (('w192095893', 115.2, -30, (-84, 8, 84)), ('w333975741', 186, 17, (-96, -30, 30, 96))):
        r = resample(s.r(k, .3), 12); c = obb(big(s.g(k)), near); m.facade(r, 0, h, 3.6, '#a98242', '#fbf6e8', .5, mull=6, mc='#e5c77a', mw=.9, md=.5, vary=.06, smat=0); m.prism(inset(r, -1), h, h+3, '#fbf6e8', 0, '#c9c1ae'); m.push(c[0], c[1], 0, c[2]); P = Polygon(loc(r, *c[:3]))
        for x in xs:                                              # gilded cupolas
            l = P.intersection(LineString([[x, -200], [x, 200]])); y = l.centroid.y if not l.is_empty else 0; m.cyl(x, y, 9, h+3, h+12, '#fdf8ea', 0, 20); m.cyl(x, y, 10, h+12, h+13.5, '#e2bd62', 2, 20); m.dome(x, y, 9.2, h+13.5, 9.5, '#d9a93f', 2, 20, 6); m.cyl(x, y, .7, h+23, h+31, '#f1d27c', 2, 6, .1)
        m.pop()

def lattice_morph(m, w, d, H):
    """Morpheus: rounded block, three free-form voids, diagrid exoskeleton (52x99 m footprint, 160 m, 42 storeys)"""
    from skimage.measure import marching_cubes
    V = [(0, 40, 13, 24, .25), (3, 86, 15, 15, -.35), (-2, 122, 12, 11, .3)]       # x, z, half width, half height, tilt
    def sdf(x, y, z):
        q = np.stack([abs(x)-(w/2-7), abs(y)-(d/2-7)]); b = np.hypot(np.maximum(q[0], 0), np.maximum(q[1], 0))+np.minimum(np.maximum(*q), 0)-7; b = np.maximum(b, z-H)
        for cx, cz, a, h, t in V:
            u, v = (x-cx)*math.cos(t)+(z-cz)*math.sin(t), -(x-cx)*math.sin(t)+(z-cz)*math.cos(t); fl = 1+.35*(abs(y)/(d/2))**3; e = (np.sqrt((u/(a*fl))**2+(v/(h*fl))**2)-1)*min(a, h); k = 5; hh = np.clip(.5-.5*(b+e)/k, 0, 1); b = b*(1-hh)-e*hh+k*hh*(1-hh)
        return b
    st = 2.; X = np.arange(-w/2-4, w/2+4.1, st); Y = np.arange(-d/2-4, d/2+4.1, st); Z = np.arange(-2, H+4.1, st); G = sdf(*np.meshgrid(X, Y, Z, indexing='ij')); v, f, _, _ = marching_cubes(G, 0); v = v*st+[X[0], Y[0], Z[0]]
    t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); c = t.mean(1); gd = np.stack([sdf(*(c+dv).T)-sdf(*(c-dv).T) for dv in np.eye(3)*.5], 1); fl = (n*gd).sum(1) < 0; f[fl] = f[fl][:, ::-1]; band = ((c[:, 2]/3.8) % 1) < .3; col = np.where(band[:, None], [168, 178, 184], [70, 86, 98]); m.add(v, f, col, 1)
    # diagrid: lines projected on the faces
    def draw(face, a, b, r):
        pts = []; 
        for q in np.linspace(0, 1, int(np.hypot(*(np.array(b)-a))/2.2)+2):
            u, z = np.array(a)*(1-q)+np.array(b)*q; prev = None
            if face in 'sn':
                yy = np.linspace(d/2+2, 0, 45)*(-1 if face == 's' else 1); g = sdf(np.full(45, u), yy, np.full(45, z)); h = np.nonzero(g < 0)[0]; p = [u, yy[h[0]]*1.0+(-.5 if face == 's' else .5), z] if len(h) and h[0] < 26 else None
            else:
                xx = np.linspace(w/2+2, w/2-9, 25)*(1 if face == 'e' else -1); g = sdf(xx, np.full(25, u), np.full(25, z)); h = np.nonzero(g < 0)[0]; p = [xx[h[0]]+(.5 if face == 'e' else -.5), u, z] if len(h) else None
            if p is None:
                if len(pts) > 1: m.tube(pts, r, '#eef1f2', 2, 4)
                pts = []
            else: pts.append(p)
        if len(pts) > 1: m.tube(pts, r, '#eef1f2', 2, 4)
    for face, L in (('s', w/2-2), ('n', w/2-2), ('e', d/2-3), ('w', d/2-3)):
        for sg in (-1, 1):
            z = -2*L*1.9
            while z < H:
                k = (z+2*L)/H; st_ = 11 if z < 40 else (15 if z < 100 else 21); a, b = (-L*sg, z), (L*sg, z+2*L*1.9); lo = max(0, (0-a[1])/(b[1]-a[1])); hi = min(1, (H-a[1])/(b[1]-a[1]))
                if hi > lo: A_, B_ = np.array(a), np.array(b); draw(face, A_+(B_-A_)*lo, A_+(B_-A_)*hi, .55 if z > 40 else .75)
                z += st_
        draw(face, (-L, H-.6), (L, H-.6), .8)

@model('mo_city_of_dreams', '新濠天地・摩珀斯', 'City of Dreams & Morpheus', 'w378848866', 160, ['w609387455', 'w192095897', 'w192095900', 'w667431690', 'w192095890', 'w192095881'], src='Morpheus 160 m, 42 storeys, footprint 52x99 m (Azure); other towers OSM heights; '+OSM)
def cod(m, s):
    c = obb(big(s.g('w609387455'))); m.push(c[0], c[1], 0, c[2]); lattice_morph(m, 99, 52, 160); m.pop()
    for k, h, gl, sp in (('w192095897', 133.9, '#5f7484', '#c9d2d6'), ('w192095900', 125.1, '#40566a', '#9fb0bb'), ('w192095890', 139, '#6a7a86', '#d5dadb')):
        g = s.g(k); r = s.r(k, .3)
        if k == 'w192095897':                                     # twin wave towers above a common podium
            m.prism(g, 0, 33, '#a9b3b8', 0, '#9a9d9b'); o = obb(big(g)); m.push(o[0], o[1], 0, o[2]); P = Polygon(loc(r, *o[:3])); 
            for a, b in ((-108, -10), (-8, 108)):
                q = big(P.intersection(sbox(a, -90, b, 90)).buffer(-6).buffer(3)); y0, y1 = q.bounds[1], q.bounds[3]; x0, x1 = q.bounds[0], q.bounds[2]; xs = np.linspace(x0+4, x1-4, 25); R = ccw(np.r_[np.c_[xs, -14+8*np.sin((xs-x0)/(x1-x0)*6.28)+(0 if a < -50 else -52)], np.c_[xs[::-1], 12+8*np.sin((xs[::-1]-x0)/(x1-x0)*6.28)+(0 if a < -50 else -52)]]); m.facade(R, 33, h, 3.6, gl, sp, .3, mull=4, mc='#e2e8ea', mw=.3, md=.3, top='#9a9d9b', vary=.08); parapet(m, R, h, 2, .6, sp)
            m.pop()
        else: m.facade(r, 0, h, 3.6, gl, sp, .28, mull=3.6, mc=sp, mw=.3, md=.3, top='#93999b', vary=.08); parapet(m, r, h, 3, .7, sp); m.plant(r, h, 5, seed=4, n=4)
    r = s.r('w667431690'); m.facade(r, 0, 33, 5, '#6d7f8b', '#c5ccd0', .3, top='#a2a5a2'); dress(m, r, 33, 15, roof='#a2a5a2')
    pod(m, s, 'w192095881', 32.9, '#a9b3b8', '#c5ccd0', 8, '#6d7f8b', 14, ['w609387455', 'w192095900', 'w192095890'])
    U = big(shapely.union_all([s.g('w192095881').buffer(.4), s.g('w192095897').buffer(.4)])); o = s.g('w192095897').centroid; q = resample(ring(U.buffer(1.1, join_style=2).simplify(.8)), 2.8); n = 0     # curving colonnade of the south front: about 250 m long, 20 m high, light boxes behind the columns (illumination Physics)
    for a, b in zip(q, np.roll(q, -1, 0)):
        l = np.hypot(*(b-a)); e = (b-a)/max(l, 1e-6); nn = np.array([e[1], -e[0]]); c = (a+b)/2-[o.x, o.y]
        if not (-150 < c[0] < 112 and nn[1] < -.35 and c[1] < -20 and l > 1): continue
        n += 1; m.quads([[[*(a+e*.35), .4], [*(b-e*.35), .4], [*(b-e*.35), 18.2], [*(a+e*.35), 18.2]]], '#f4ecda' if (n//3) % 2 else '#eef2f6', 0); m.cyl(*(a+nn*1.1), .32, 0, 18.6, '#dfe3e4', 0, 6)
        m.quads([[[*(a+nn*1.5), 18.6], [*(b+nn*1.5), 18.6], [*(b+nn*1.5), 20.4], [*(a+nn*1.5), 20.4]], [[*(a+nn*1.5), 20.4], [*(b+nn*1.5), 20.4], [*(b-nn*1.2), 20.4], [*(a-nn*1.2), 20.4]]], '#f7f8f6', 0)
    print('   colonnade', n, 'boxes')

@model('mo_studio_city', '新濠影滙', 'Studio City', 'w389178769', 157, ['w389178769', 'w389178768', 'w1585424440', 'w1585424441'], src='Golden Reel top 130 m (Studio City Macau); towers OSM heights 157 m; '+OSM)
def studio(m, s):
    ST, ST2, GLS = '#d8c29a', '#efe0bf', '#6e5a44'; g = s.g('w389178769'); m.prism(g, 0, 28, '#cdb68c', 0, '#b0a898'); q = ring(big(g).simplify(1.2)); m.bands(q, 4, 28, 7.5, 1., .7, ST2); P0 = big(s.g('w389178769')); pq = big(s.g('w1194506328')); dk = big(pq.buffer(22).intersection(P0.buffer(-5)).difference(shapely.union_all([s.g(k).buffer(2) for k in ('w389178768', 'w1585424440', 'w1585424441')]))); pooldeck(m, pq, dk, 28, 5); dress(m, big(g), 28, 5, [s.r('w389178768'), s.r('w1585424440'), s.r('w1585424441')], dk, roof='#b0a898')
    c = obb(big(s.g('w389178768')), -2.6); r = loc(s.r('w389178768', .3), *c[:3]); m.push(c[0], c[1], 0, c[2]); P = Polygon(r); GAP = 21
    def tower(p, z0, z1, crown=True):
        R = resample(ring(big(p)), 7); m.facade(R, z0, z1, 3.7, GLS, ST, .38, mull=3.5, mc=ST2, mw=1.0, md=.7, smat=0, top='#a89f8c')
        if crown:
            for k, (i, h) in enumerate(((3, 5), (6, 5))):
                q = big(p).buffer(-i, join_style=2)
                if not q.is_empty: m.prism(big(q), z1+k*5, z1+k*5+h, ST2 if k else ST, 0, '#b5aa94')
    S_, N_, C_ = P.intersection(sbox(-200, -200, 200, -GAP)), P.intersection(sbox(-200, GAP, 200, 200)), P.intersection(sbox(-200, -GAP, 200, GAP))
    tower(S_, 24, 145); tower(N_, 24, 145); m.prism(C_, 24, 68, ST, 0, '#b5aa94'); m.facade(resample(ring(big(C_)), 7), 24, 68, 3.7, GLS, ST, .38, mull=3.5, mc=ST2, mw=1., md=.7, smat=0)
    a, b = C_.bounds[0], C_.bounds[2]; m.prism(C_, 134, 145, ST, 0, '#b5aa94', bottom=True)
    x = a+3                                                       # Golden Reel: figure-8 wheel in the gap (west face), two rings with spokes and 17 cabins
    for zc in (83.5, 114.5):
        for R_, rr in ((15.2, .9), (12.2, .45)): m.tube([[x+dx, R_*math.cos(t), zc+R_*math.sin(t)] for dx in (0,) for t in np.linspace(0, 2*math.pi, 41)[:-1]], rr, '#d9a93f', 2, 6, True)
        for t in np.linspace(0, 2*math.pi, 17)[:-1]: m.beam([x, 2*math.cos(t), zc+2*math.sin(t)], [x, 15*math.cos(t), zc+15*math.sin(t)], .35, '#f0cf78')
        m.push(m=np.array([[0, 0, 1, x-1.5], [1, 0, 0, 0], [0, 1, 0, zc], [0, 0, 0, 1.]])); m.cyl(0, 0, 3, 0, 3, '#b98a2f', 2, 12); m.pop()
    for i in range(17): t = i/17*2*math.pi; y, z = 17.2*math.sin(2*t)*.95, 99+31*math.cos(t); m.sphere(x-1.6, y, z, 2.1, '#6b4a2a', 2, 8, 6)
    m.pop()
    for k, h in (('w1585424440', 157.3), ('w1585424441', 155.6)):
        R = resample(s.r(k, .3), 8); m.facade(R, 0, h, 3.7, '#5b6d7c', '#b9c4cb', .25, mull=3.7, mc='#dfe5e8', mw=.3, md=.35, vary=.1, top='#969c9e'); parapet(m, R, h, 3, .6, '#c9d2d6')

def arches(m, a, b, z0, z1, n, wall, dark):                      # row of pointed arch openings on a wall segment a->b
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b-a)); e = (b-a)/L; nn = np.array([e[1], -e[0]])*.12; w = L/n; T = []
    for i in range(n):
        o = a+e*(i+.5)*w+nn; hw = w*.34; zs = z0+(z1-z0)*.55; p = [(-hw, z0), (hw, z0), (hw, zs), (hw*.6, zs+(z1-zs)*.6), (0, z1), (-hw*.6, zs+(z1-zs)*.6), (-hw, zs)]; q = [[*(o+e*u), z] for u, z in p]; T += [[q[0], q[j], q[j+1]] for j in range(1, 6)]
    m.tris(T, dark, 0)

@model('mo_venetian', '澳門威尼斯人', 'The Venetian Macao', 'w192095917', 144.7, ['w192095917', 'w192095915', 'w424248221', 'w424248133', 'w1194508209'], src='tower 144.7 m, bell tower 96.5 m (OSM); '+OSM)
def venetian(m, s):
    W_, C, D_ = '#f1e6cd', '#d9c49a', '#7b6a55'; pod(m, s, 'w192095915', 33.1, '#ead9b8', '#fbf4e2', 8, seed=12, avoid=['w192095917', 'w424248221', 'w1194508209']); r = resample(s.r('w192095917', .3), 9)
    m.prism(r, 0, 12, C, 0); m.windows(r, 12, 134, 3.35, 3.6, W_, '#6f7f8a', .55, .55, split=True); m.bands(r, 12, 134, 20.3, 1.2, 1.0, '#fbf4e2'); m.prism(inset(r, -1.4), 134, 137, '#fbf4e2', 0, '#b7ab92'); q = big(Polygon(r).buffer(-4, join_style=2)); m.windows(ring(q), 137, 145, 4, 4.5, W_, '#5d6b75', .5, .6, top='#b7ab92')
    c = obb(big(s.g('w192095917'))); m.push(c[0], c[1], 0, c[2]); m.cyl(-44, -.5, 13, 137, 150, W_, 0, 8, a0=math.pi/8); m.dome(-44, -.5, 13, 150, 14, '#b98a4c', 0, 24, 6); m.cyl(-44, -.5, 1.2, 164, 172, '#e8c066', 2, 8, .1); m.pop()
    p = s.g('w424248221').centroid; m.push(p.x, p.y, 0, -3)                                   # St Mark's campanile
    m.windows(rect(12, 12), 0, 58, 7, 3, '#b5654a', '#8d4a36', .35, .9, 0); m.box(0, 0, 14, 14, 0, 5, '#e6d9c0'); m.box(0, 0, 13.4, 13.4, 58, 60, '#f3ead6'); m.prism(rect(11.6, 11.6), 60, 69, '#f3ead6')
    for i, (a, b) in enumerate(zip(rect(11.6, 11.6), np.roll(rect(11.6, 11.6), -1, 0))): arches(m, a, b, 60.8, 68.2, 4, W_, '#4a4038')
    m.box(0, 0, 13, 13, 69, 71, '#f3ead6'); m.box(0, 0, 11, 11, 71, 78, '#b5654a'); m.box(0, 0, 12, 12, 78, 79, '#f3ead6'); m.loft(rect(11, 11), 79, rect(.2, .2), 94, '#4f8a78', 0); m.cyl(0, 0, .5, 94, 97, '#f0c95c', 2, 6); m.pop()
    k = obb(big(s.g('w1194508209'))); m.push(k[0], k[1], 0, k[2]); R = rect(k[3]-1, k[4]-1); m.prism(R, 0, 20, '#ecd9c4', 0, '#c0a78a'); 
    for a, b in zip(R, np.roll(R, -1, 0)): arches(m, a, b, .5, 6, 12, W_, '#5b4c40'); arches(m, a, b, 7, 12, 18, W_, '#6a5a4c')
    m.bands(R, 6, 20, 14, .6, .5, '#fffaf0'); q = R; 
    for a, b in zip(q, np.roll(q, -1, 0)):
        for t in np.linspace(0, 1, 16): x, y = a+(b-a)*t; m.cyl(x, y, .5, 20, 23, '#fffaf0', 0, 4, .05)
    m.pop()

@model('mo_parisian', '澳門巴黎人', 'The Parisian Macao & Eiffel Tower', 'w442462677', 162, ['w442462677', 'w442462676', 'w424248222', 'w442462674'], src='half-scale Eiffel Tower replica (~162 m); hotel 149.7 m (OSM); '+OSM)
def parisian(m, s):
    c = obb(big(s.g('w442462677'))); K, K2 = '#8f7a55', '#b39a6c'; m.push(c[0], c[1], 0, c[2]); H = 162.; f = H/330. ; W0 = 29.
    zz = np.array([0, 15, 30, 57, 57.01, 80, 115, 115.01, 150, 200, 276, 300])*f; hw = np.array([62.5, 52, 43, 33.5, 32, 25, 18.5, 17.5, 12.2, 8., 4.8, 4.2])*W0/62.5; lw = np.array([25, 21, 18, 15, 13, 11.5, 10, 9.5, 9.5, 8, 4.8, 4.2])*W0/62.5
    A_ = lambda z: np.interp(z, zz, hw); L_ = lambda z: np.minimum(np.interp(z, zz, lw), A_(z))
    zsplit = 135*f; lev = list(np.linspace(1.5, 57*f, 7))+list(np.linspace(60*f, 115*f, 6))+[zsplit]
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box(sx*24, sy*24, 13, 13, 0, 2.2, '#cfc3a8')
            for a, b in zip(lev[:-1], lev[1:]):
                P = lambda z: [np.array([sx*(A_(z)-i*L_(z)), sy*(A_(z)-j*L_(z)), z]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]; p, q = P(a), P(b)
                for i in range(4): m.beam(p[i], q[i], .75, K); j = (i+1) % 4; m.beam(p[i], q[j], .38, K2); m.beam(p[j], q[i], .38, K2); m.beam(q[i], q[j], .45, K)
    up = np.linspace(zsplit, 276*f, 17)
    for a, b in zip(up[:-1], up[1:]):
        p, q = ([np.array([sx*A_(z), sy*A_(z), z]) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (a, b))
        for i in range(4): j = (i+1) % 4; m.beam(p[i], q[i], .7, K); m.beam(p[i], q[j], .32, K2); m.beam(p[j], q[i], .32, K2); m.beam(q[i], q[j], .32, K)
    for z, w, h in ((57*f, 35.5, 3.0), (115*f, 20, 2.4), (276*f, 9.5, 2.6)): m.box(0, 0, w*W0/31.25, w*W0/31.25, z, z+h, '#a48c60', 2, bottom=True); parapet(m, rect(w*W0/31.25+.8, w*W0/31.25+.8), z+h, 1.2, .3, '#c9b283', 2)
    m.cyl(0, 0, 2.2, 279*f, 290*f, K, 2, 12); m.dome(0, 0, 2.2, 290*f, 2.4, K, 2, 12, 4); m.cyl(0, 0, .6, 292*f, H, '#c0a878', 2, 6, .15)
    for a in range(4):                                            # great arches between the legs
        m.push(deg=90*a); m.tube([[17.5*math.cos(t), -A_(4+15*math.sin(t))+.8, 3+17.5*math.sin(t)] for t in np.linspace(0, math.pi, 15)], .7, K2, 2, 4); m.pop()
    m.pop()
    pod(m, s, 'w442462674', 34.8, '#e6d6b4', '#f6ebd2', 8, seed=13, avoid=['w442462676', 'w424248222', 'w442462677'])
    r = s.r('w442462676', .3); ST, RF = '#ead9b4', '#5b6772'; m.windows(r, 0, 136, 3.4, 3.6, ST, '#6c7780', .5, .62, split=True); m.bands(r, 6, 136, 32, 1.4, 1.0, '#f6ebd2'); m.prism(inset(r, -1), 136, 138, '#f6ebd2', 0)
    q = big(Polygon(r)); a = ring(q); b = inset(a, 5.); m.loft(a, 138, b, 148, RF, 0); m.cap(b, 148, shade(RF, .9)); o = obb(q); m.push(o[0], o[1], 0, o[2])   # mansard + pavilions
    for y in (-76, 76): m.box(0, y, 26, 22, 136, 143, ST); m.loft(rect(26, 22, 0, y), 143, rect(12, 9, 0, y), 157, RF); m.cap(rect(12, 9, 0, y), 157, '#4c5761')
    m.box(-8, 0, 26, 26, 136, 144, ST); m.loft(rect(26, 26, -8, 0), 144, rect(10, 10, -8, 0), 160, RF); m.cap(rect(10, 10, -8, 0), 160, '#4c5761'); m.pop()
    r = s.r('w424248222'); m.windows(r, 0, 60.7, 4, 4, ST, '#6c7780', .5, .6); a = r; b = inset(a, 4); m.loft(a, 60.7, b, 67, RF); m.cap(b, 67, RF)

@model('mo_londoner', '澳門倫敦人', 'The Londoner Macao & Elizabeth Tower', 'w747481241', 160, ['w747481241', 'w378286618', 'w378286619', 'w378286620', 'w442794468', 'w1199335490'], src='full-size Elizabeth Tower replica 96 m; hotel towers 157-160 m (OSM); '+OSM)
def londoner(m, s):
    ST, SD, RF = '#d9bf8c', '#b99c69', '#56636a'; g = s.g('w747481241'); m.prism(g, 0, 32.7, '#cbb891', 0, '#aca696'); q = ring(big(g).simplify(1.2)); m.windows(q, 2, 32, 7.5, 5, '#cbb891', '#6a6a66', .45, .7, walls=False); m.bands(q, 8, 32, 12, 1, .6, '#e6d8b6'); dress(m, big(g), 32.7, 6, [s.r(k) for k in ('w378286618', 'w378286619', 'w378286620', 'w442794468')], roof='#aca696')
    for k, h, gl in (('w378286618', 157.3, '#4f6f86'), ('w378286619', 159.5, '#54748a'), ('w378286620', 157.6, '#54748a'), ('w442794468', 159.7, '#4f6f86')):
        r = resample(s.r(k, .3), 14); m.facade(r, 20, h, 3.55, gl, '#a9bac4', .25, mull=3.7, mc='#cfd9de', mw=.3, md=.3, vary=.1, top='#8f979b'); parapet(m, r, h, 3, .6, '#b9c6cd'); m.plant(r, h, 5, seed=5, n=8)
    p = s.g('w1199335490').centroid; m.push(p.x, p.y, 0, -2.7); w = 12.   # Elizabeth Tower
    m.box(0, 0, w+2, w+2, 0, 4, SD); m.prism(rect(w, w), 4, 55, ST)
    for a, b in zip(rect(w, w), np.roll(rect(w, w), -1, 0)):
        e = (b-a)/w; nn = np.array([e[1], -e[0]])
        for t in np.linspace(.1, .9, 6): x, y = a+(b-a)*t+nn*.15; m.box(x, y, .55, .55, 4, 55, shade(ST, 1.12), deg=math.degrees(math.atan2(e[1], e[0])))
        for z in np.arange(6, 52, 5.2):
            for t in (.2, .36, .52, .68, .84): x, y = a+(b-a)*(t-.02)+nn*.1; m.quads([[[*(np.array([x, y])-e*.5), z], [*(np.array([x, y])+e*.5), z], [*(np.array([x, y])+e*.5), z+3.6], [*(np.array([x, y])-e*.5), z+3.6]]], '#5a5145')
    m.box(0, 0, w+1.6, w+1.6, 55, 67, ST); 
    for a in range(4):                                            # dials
        m.push(deg=90*a); y = -(w+1.6)/2; T = np.linspace(0, 2*math.pi, 25)
        for rr, dy, col in ((4.3, .12, '#c9a24a'), (3.7, .2, '#f5f1e2')): m.tris([[[0, y-dy, 61], [rr*math.cos(t0), y-dy, 61+rr*math.sin(t0)], [rr*math.cos(t1), y-dy, 61+rr*math.sin(t1)]] for t0, t1 in zip(T[:-1], T[1:])], col, 3 if rr < 4 else 2)
        m.beam([0, y-.35, 61], [1.2, y-.35, 63.2], .4, '#20242a'); m.beam([0, y-.35, 61], [-.6, y-.35, 64.4], .3, '#20242a'); m.pop()
    m.box(0, 0, w+2.6, w+2.6, 67, 69, shade(ST, 1.1)); m.loft(rect(w+1, w+1), 69, rect(8, 8), 78, RF); m.box(0, 0, 7.4, 7.4, 78, 82.5, '#c9a24a', 2); m.loft(rect(8.6, 8.6), 82.5, rect(.3, .3), 94, RF); m.cyl(0, 0, .35, 93, 96.3, '#f0c95c', 2, 6)
    for sx in (-1, 1):
        for sy in (-1, 1): m.cyl(sx*6.8, sy*6.8, .7, 67, 74, '#c9a24a', 2, 6, .05)
    m.pop()

@model('mo_grand_lisboa_palace', '上葡京綜合度假村', 'Grand Lisboa Palace', 'w908131558', 135, ['w908131558'], q=2, src='massing after published photographs, tower height estimated 135 m; '+OSM)
def glp(m, s):
    c = obb(big(s.g('w908131558')), 14); r = loc(s.r('w908131558', .4), *c[:3]); m.push(c[0], c[1], 0, c[2]); W_, RF, GO = '#f3ead8', '#5f7680', '#d9ab4a'; m.windows(r, 0, 30, 7.5, 5, W_, '#8a8f92', .5, .65); m.bands(r, 7, 30, 11, 1, .8, '#fffaf0'); m.cap(r, 30, '#aeaaa0'); parapet(m, r, 30, 2, .6, '#fffaf0')
    m.pop(); dress(m, s.r('w908131558', .4), 30, 16, [shapely.transform(sbox(*q), lambda P: np.array([[c[0]+a*math.cos(math.radians(c[2]))-b*math.sin(math.radians(c[2])), c[1]+a*math.sin(math.radians(c[2]))+b*math.cos(math.radians(c[2]))] for a, b in P])) for q in ((-140, -54, -44, 42), (44, -54, 140, 42), (-50, -6, 50, 45), (-26, -112, 26, -60))], roof='#aeaaa0'); m.push(c[0], c[1], 0, c[2])
    def block(x, y, w, d, h):
        R = rect(w, d, x, y); m.windows(R, 28, h, 3.5, 3.8, W_, '#76828a', .5, .62, split=True); m.bands(R, 36, h, 24, 1.2, .9, '#fffaf0'); m.box(x, y, w+2, d+2, h, h+1.5, '#fffaf0'); m.loft(rect(w, d, x, y), h+1.5, rect(w-9, max(d-9, 4), x, y), h+10, RF); m.cap(rect(w-9, max(d-9, 4), x, y), h+10, shade(RF, .85))
    for x, w, h in ((-92, 92, 112), (92, 92, 112)): block(x, 8, w, 26, h); block(x-(33 if x < 0 else -33), -28, 26, 48, h)
    block(0, 26, 88, 30, 124)
    for x, y, h, R_ in ((0, 26, 134, 12), (-92, 8, 122, 8), (92, 8, 122, 8)): m.cyl(x, y, R_, h, h+8, W_, 0, 24); m.cyl(x, y, R_+.8, h+8, h+9.2, GO, 2, 24); m.dome(x, y, R_, h+9.2, R_*1.1, GO, 2, 24, 7); m.cyl(x, y, .7, h+9+R_*1.1, h+17+R_*1.1, GO, 2, 6, .1)
    m.push(0, -86); m.cyl(0, 0, 22, 30, 38, W_, 0, 32); m.dome(0, 0, 22, 38, 13, '#9ec3cf', 1, 32, 6)
    for a in range(16): t = a*math.pi/8; m.tube([[22.2*math.cos(t)*math.cos(e), 22.2*math.sin(t)*math.cos(e), 38+13.2*math.sin(e)] for e in np.linspace(0, 1.57, 6)], .35, GO, 2, 4)
    m.pop(); m.pop()

@model('mo_sands', '澳門金沙', 'Sands Macao', 'w164195448', 117, ['w164195448', 'w667429625', 'w1201888817'], src='heights OSM; '+OSM)
def sands(m, s):
    r = s.r('w164195448', .4); m.facade(r, 0, 46.7, 5.8, '#c08a34', '#e9c678', .3, mull=6, mc='#f3dca0', mw=.5, md=.4, vary=.12, top='#aaa08a'); parapet(m, r, 46.7, 2, .8, '#e9c678'); dress(m, r, 46.7, 7, [s.r('w667429625'), s.r('w1201888817')], roof='#aaa08a')
    for k, h in (('w667429625', 100), ('w1201888817', 116.7)): q = s.r(k, .2); m.facade(q, 40, h, 3.6, '#a3742c', '#ecd08d', .3, mull=3.6, mc='#f3dca0', mw=.3, md=.3, vary=.1, top='#a59c88'); parapet(m, q, h, 2.5, .6, '#ecd08d')

@model('mo_altira', '新濠鋒', 'Altira Macau', 'w192095985', 155.2, ['w192095985', 'w192095878'], src='height 155.2 m (OSM); '+OSM)
def altira(m, s):
    r = s.r('w192095878', .3); m.facade(r, 0, 61.9, 4.5, '#4b5a66', '#a3b1ba', .3, mull=4, mc='#c4ced4', top='#9a9f9f'); q = s.r('w192095985', .2); m.facade(q, 0, 152, 3.8, '#3f5566', '#8fa3b1', .25, mull=3.6, mc='#b5c3cc', mw=.3, md=.35, vary=.12); m.facade(q, 152, 155.2, 3.2, '#cfd8dc', mat=2, top='#8f979b'); m.plant(q, 155.2, 5, n=4)
