"""Macau towers added for the night edition (procedural): StarWorld, L'Arc, Four Seasons with Grand Suites. Outlines and heights: OSM building parts; form after published descriptions."""
from kit import *
from mo_casinos import OSM, dress
def arches(m, a, b, z0, z1, n, wall, dark):                      # row of round arched openings on a wall segment a->b
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b-a)); e = (b-a)/L; nn = np.array([e[1], -e[0]])*.12; w = L/n; h = min(w*.34, (z1-z0)*.8); T = []; A_ = [(-h, z0), (h, z0)]+[(h*math.cos(t), z1-h+h*math.sin(t)) for t in np.linspace(0, math.pi, 9)]
    for i in range(n): o = a+e*(i+.5)*w+nn; q = [[*(o+e*u), z] for u, z in A_]; T += [[q[0], q[j], q[j+1]] for j in range(1, len(q)-1)]
    m.tris(T, dark, 0)

@model('mo_starworld', '星際酒店', 'StarWorld Hotel', 'w422413329', 162, ['w422413329', 'w422413327'], q=2, src='161.8 m, Rocco Design Architects (Skyscraper Center); podium with two towers of interlocking glass blocks (Macao News; read as search summary); block divisions estimated; '+OSM)
def starworld(m, s):
    G, G2, FR = '#5f8ba0', '#3f6478', '#e3e9ec'; c = obb(big(s.g('w422413329')), -70); m.push(c[0], c[1], 0, c[2]); L = lambda k, q=.4: Polygon(loc(s.r(k, q), *c[:3])); P, T = L('w422413329', 1.), L('w422413327'); x0, y0, x1, y1 = P.bounds   # x along the long side
    r = ring(P); m.facade(r, 0, 34, 5.6, G2, FR, .22, mull=5.5, mc=FR, mw=.4, md=.5, vary=.12, top='#9aa3a6'); m.parapet(r, 34, 1.6, .6, FR); dress(m, r, 34, 11, [ring(big(T))], roof='#9aa3a6')
    def block(p, z0, z1, gl, sd, mw=3.3):                     # one glass box with a white frame
        p = big(p) if not p.is_empty else p
        if p.is_empty or p.area < 40: return
        q = ring(p.simplify(.2)); m.prism(p, z0, z0+.9, FR, 2, bottom=True); m.facade(q, z0+.9, z1-1.1, 3.75, gl, shade(gl, 1.5), .2, mull=mw, mc=FR, mw=.22, md=.3, vary=.14, seed=sd); m.prism(p, z1-1.1, z1, FR, 2, '#9aa3a6')
        for a in q: m.box(a[0], a[1], .7, .7, z0, z1, FR, 2)
    t0, _, t1, _ = T.bounds; w = (t1-t0)/3; cut = lambda a, b, g=T, d=0: g.buffer(d, join_style=2).intersection(sbox(a, y0-5, b, y1+5)).intersection(P)
    for i, (a, b, Z) in enumerate(((t0, t0+w, (34, 74, 118, 150)), (t0+w, t0+2*w, (34, 58, 104, 162)), (t0+2*w, t1, (34, 88, 132, 156)))):    # tall tower: three bays, their blocks shifted against each other
        for k, (z0, z1) in enumerate(zip(Z[:-1], Z[1:])): d = (0, 1.5, -1.6)[(i+k) % 3]; block(cut(a+.25, b-.25, d=d), z0, z1, (G, G2)[(i+k) % 2], 10*i+k)
    R_ = P.difference(T.buffer(1.2, join_style=2)).buffer(-1.5, join_style=2)
    for g in sorted(polys(R_), key=lambda q: -q.area)[:2]:       # lower tower, 88 m
        if g.area < 150: continue
        a, _, b, _ = g.bounds
        for k, (z0, z1) in enumerate(((34, 60), (60, 88.3))): block(g.buffer((0, 1.2)[k], join_style=2).intersection(P), z0, z1, (G2, G)[k], 40+k)
    q = big(cut(t0+w+4, t0+2*w-4, d=-5)); m.prism(q, 150, 165, '#8c979c', 2) if q.area > 30 else None; m.pop()

@model('mo_larc', '澳門凱旋門', "L'Arc Macau", 'w192179994', 214, ['w192179994', 'w192179913'], q=2, src="213.8 m, 56 storeys (OSM; 217 m Wikipedia); neoclassical podium after the Arc de Triomphe, plain tower with arched windows, balconies and white pillars (Wikipedia, reviews; read as search summary); arch positions estimated; "+OSM)
def larc(m, s):
    ST, S2, HI, GL = '#dccfb2', '#c8b893', '#f0e7d2', '#566673'; r = s.r('w192179913', .5); P = Polygon(r); c = obb(P, -68); m.push(c[0], c[1], 0, c[2]); q = loc(r, *c[:3]); w, d = c[3], c[4]
    m.prism(q, 0, 44, ST, 0, '#aaa28f'); m.bands(q, 8, 40, 32, 1.6, 1.2, HI); m.bands(q, 39, 44, 5, 1.8, 1.6, HI); a_ = inset(q, 2.2); m.prism(a_, 44, 51, ST, 0, '#aaa28f'); m.bands(a_, 50, 52, 2, 1.2, .9, HI); T = loc(s.r('w192179994', .4), *c[:3]); dress(m, a_, 51, 12, [T])
    for a, b in zip(q, np.roll(q, -1, 0)):                       # arch rows between pillars, one wide arch in the middle of each side
        a, b = np.array(a), np.array(b); l = np.hypot(*(b-a)); e = (b-a)/l; nn = np.array([e[1], -e[0]]); n = max(3, int(l/11)|1); u = np.arange(n+1)*l/n
        if l < 20: continue
        k = n//2; W = l/n
        for i in range(n):
            p = a+e*(u[i]); q_ = a+e*(u[i+1])
            if i == k: continue
            arches(m, p, q_, 10.5, 36, 1, ST, '#5a5348'); arches(m, p+nn*.1, q_+nn*.1, .3, 7.4, 1, ST, '#6b5c44')
        mid = a+e*l/2+nn*.35; h = W*.62; arc = [(-h, .2), (h, .2), (h, 25)]+[(h*math.cos(t), 25+h*math.sin(t)) for t in np.linspace(.2, math.pi-.2, 11)]+[(-h, 25)]; V = [[*(mid+e*x), z] for x, z in arc]; m.tris([[V[0], V[j], V[j+1]] for j in range(1, len(V)-1)], '#4a4036')
        m.tube([[*(mid+nn*.3+e*x*1.04), z] for x, z in arc[2:]], .55, HI, 0, 4)
        for x in u: p = a+e*np.clip(x, 1.1, l-1.1)+nn*.7; m.box(p[0], p[1], 1.9, 1.5, 0, 39, HI, deg=math.degrees(math.atan2(e[1], e[0])))
    C_ = Polygon(T); m.windows(T, 44, 196, 3.55, 3.7, ST, GL, .52, .62); m.bands(T, 55, 196, 28.2, 1.1, .9, HI)
    for a, b in zip(T, np.roll(T, -1, 0)):                       # corner piers and pilasters, slim balconies
        a, b = np.array(a), np.array(b); l = np.hypot(*(b-a)); e = (b-a)/l; nn = np.array([e[1], -e[0]]); g = math.degrees(math.atan2(e[1], e[0]))
        if l < 12: continue
        for t in np.linspace(0, 1, max(2, int(l/14)+1)): p = a+e*np.clip(t*l, .9, l-.9)+nn*.45; m.box(p[0], p[1], 1.6, 1.1, 44, 197, S2 if 0 < t < 1 else HI, deg=g)
        for t in np.linspace(0, 1, max(2, int(l/14)+1))[:-1]+.5/max(1, int(l/14)): p = a+e*t*l+nn*.6; [m.box(p[0], p[1], 5.2, 1.2, z, z+1.1, '#8e8a80', 2, deg=g, bottom=True) for z in np.arange(58, 192, 7.1)]
    i1 = inset(T, 1.6); m.bands(T, 196, 198, 2, 1.7, 1.6, HI); m.windows(i1, 198, 207, 4.5, 4.2, ST, GL, .5, .7); m.bands(i1, 206.5, 208.5, 2, 1.4, 1.2, HI); i2 = inset(i1, 4); m.prism(i2, 208, 213.8, S2, 0, '#8f8777'); m.cap(i1, 207.2, '#aaa28f'); m.cap(T, 197.4, '#aaa28f'); m.pop()

@model('mo_four_seasons', '澳門四季酒店・四季名薈', 'Four Seasons & Grand Suites', 'w424248230', 156.3, ['w424248230', 'w424248204', 'w424248227'], q=2, src='tower 156.3 m, hotel 86.5 m, podium 26.7 m (OSM); classical podium with arched openings and balustrades (Aedas; read as search summary); window pattern estimated; '+OSM)
def fseasons(m, s):
    ST, S2, HI, GL, RF = '#e6d8ba', '#d3c199', '#f6eedb', '#5e6c78', '#8a5f4a'; g = s.g('w424248230'); r = s.r('w424248230', .6); m.prism(g, 0, 25, ST, 0, '#b8b09f'); m.bands(r, 11, 25, 14, .9, .8, HI); m.bands(r, 24, 26.7, 3, 1., 1., HI); m.parapet(r, 25, 1.7, .5, HI); dress(m, r, 25, 13, [s.r('w424248204'), s.r('w424248227')], roof='#b8b09f')
    for a, b in zip(r, np.roll(r, -1, 0)):                       # arcade below, tall arched windows above
        l = np.hypot(*(b-a))
        if l > 7: n = max(1, int(l/6.5)); arches(m, a, b, .4, 8.5, n, ST, '#6b5a42'); arches(m, a, b, 13, 22.5, n, ST, '#6a7078')
    for k, h, st in (('w424248204', 156.3, 28.), ('w424248227', 86.5, 28.)):
        q = s.r(k, .35); m.windows(q, 22, h-12, 3.5, 3.6, ST, GL, .55, .62); m.bands(q, 32, h-12, st, 1.2, 1., HI); i = inset(q, 1.8); i = i if Polygon(i).is_valid else ring(big(Polygon(q).buffer(-1.8, join_style=2))); m.bands(q, h-12, h-10, 2, 1.3, 1.3, HI); m.cap(q, h-10.8, '#b8b09f'); m.windows(i, h-11, h-4, 3.5, 3.6, S2, GL, .55, .62)
        t = big(Polygon(i).buffer(-.3, join_style=2)); o = ring(t); j = inset(o, 3.2); ok = Polygon(j).is_valid; m.bands(i, h-4.4, h-3.2, 2, .9, .8, HI)
        if ok: m.loft(o, h-4, j, h, RF); m.cap(j, h, shade(RF, .85))
        else: m.prism(t, h-4, h, RF)
