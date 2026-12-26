"""Bridges with their own model: alignment OpenStreetMap (data/raw/landmarks_hk/bridges_osm.json), deck height of the ground road layer; z in metres above sea level"""
from kit import *
from shapely.geometry import LineString
W_, CO, ROAD, RAIL, GIR = '#eef0ee', '#bdbcb6', '#989a99', '#dcdcd6', '#c9c8c2'
_J = {}
def way(k, o=(0, 0)):
    if not _J: _J.update(json.load(open(D+'bridges_osm.json')))
    return np.array([ll2xy(*q) for q in _J[k]['c']], float)-o
def chain(ks, o):                                             # ways joined end to end, k with '-' runs backwards
    P = [way(k.strip('-'), o)[::-1 if k[0] == '-' else 1] for k in ks]; return np.concatenate([P[0]]+[p[1:] for p in P[1:]])
def along(P, step, a=0., b=None):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]; b = d[-1] if b is None else b; s = np.linspace(a, b, max(2, int(round((b-a)/step))+1)); return np.stack([np.interp(s, d, P[:, i]) for i in range(P.shape[1])], 1), s
def dirs(P): t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return t, np.stack([-t[:, 1], t[:, 0]], 1)
_L = []
def ribz(P, o, r, cls=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 21, 22, 23), zmin=0., zmax=200.):
    """height of the ground road layer along P: mean of the bridge ribbons within r m (nan where none)"""
    if not _L: I = np.load(A+'/data/derived/ln_items.npy', mmap_mode='r'); _L.append((np.array(I[(np.asarray(I['flags']) & 1) > 0]), np.load(A+'/data/derived/ln_verts.npy', mmap_mode='r')))
    I, V = _L[0]; a, b = P.min(0)[:2]+o-r, P.max(0)[:2]+o+r; Q = []
    for i in I[(I['x0'] < b[0]) & (I['x1'] > a[0]) & (I['y0'] < b[1]) & (I['y1'] > a[1]) & np.isin(I['cls'], cls)]:
        v = np.asarray(V[i['v0']:i['v0']+i['nv']]).astype(float); v = v[np.isfinite(v[:, 2])]
        if len(v) > 1: Q.append(along(v, 2.)[0])
    Q = np.concatenate(Q); Q = Q[(Q[:, 2] > zmin) & (Q[:, 2] < zmax)]; z = np.full(len(P), np.nan)
    for i, p in enumerate(P[:, :2]+o):
        k = np.hypot(*(Q[:, :2]-p).T) < r
        if k.any(): z[i] = Q[k, 2].mean()
    return z
def fill(z, w=3): g = np.isfinite(z); q = np.arange(len(z)); z = np.interp(q, q[g], z[g]); return np.convolve(np.pad(z, w, 'edge'), np.ones(2*w+1)/(2*w+1), 'valid')
def strip(m, a, b, c, mat=0): m.quads(np.stack([a[:-1], a[1:], b[1:], b[:-1]], 1), c, mat)    # a right, b left of the direction of travel: faces up
def tube_deck(m, P, n, z, l, r, prof, c, mat=0, road=ROAD):
    """deck with edges l>r (offsets to the left), prof [(k,dz)] cross-section below, k 0..1 from right to left; parapets"""
    f = lambda o, dz: np.c_[P+n*np.broadcast_to(o, len(P))[:, None], z+dz]; X = lambda k: r+(l-r)*k; strip(m, f(r, 0), f(l, 0), road); q = [(0, 0)]+list(prof)+[(1, 0)]
    for (k0, d0), (k1, d1) in zip(q[:-1], q[1:]): strip(m, f(X(k1), d1), f(X(k0), d0), c, mat)
    for e, s in ((l, 1), (r, -1)):
        o, i = f(e, -.5), f(e, 1.1); a, b = f(e-s*.35, 1.1), f(e-s*.35, 0)
        for u, v in ((o, i), (i, a), (a, b)): strip(m, *((v, u) if s > 0 else (u, v)), RAIL)
    for j in (0, -1): sec = [f(X(k), d)[j] for k, d in q]; m.add(np.array(sec[::-1] if j == 0 else sec), [[0, a, a+1] for a in range(1, len(sec)-1)], c, mat)
    return f
def rib(m, C, side, w, h, c, mat=2, k=None):
    """box rib along the 3-D line C; side [k,3] = width direction, w and h scalars or arrays"""
    t = np.gradient(C, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; s = side-(side*t).sum(1)[:, None]*t; s /= np.linalg.norm(s, axis=1)[:, None]; u = np.cross(s, t); u *= np.where(u[:, 2:].mean() < 0, -1, 1); w = np.broadcast_to(w, len(C))[:, None]/2; h = np.broadcast_to(h, len(C))[:, None]/2
    R = np.stack([C+s*w-u*h, C+s*w+u*h, C-s*w+u*h, C-s*w-u*h], 1); q = np.concatenate([np.stack([R[:-1, j], R[1:, j], R[1:, (j+1) % 4], R[:-1, (j+1) % 4]], 1) for j in range(4)]); ce = np.concatenate([(C[:-1]+C[1:])/2]*4); g = np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]); fl = (g*(q.mean(1)-ce)).sum(1) < 0; q[fl] = q[fl][:, ::-1]; m.quads(q, c, mat)
    for j, i in ((0, 1), (-1, -2)): e = R[j]; e = e if np.dot(np.cross(e[1]-e[0], e[2]-e[0]), C[j]-C[i]) > 0 else e[::-1]; m.quads([e], c, mat)
def leg(m, a, b, wa, wb, c, mat=0, ang=0.):                    # tapered pier a (foot) -> b (head), (length along, width across)
    A0, B0 = [np.array([[-x/2, -y/2], [x/2, -y/2], [x/2, y/2], [-x/2, y/2]]) for x, y in (wa, wb)]; R = np.array([[math.cos(ang), math.sin(ang)], [-math.sin(ang), math.cos(ang)]]); m.loft(A0@R+a[:2], a[2], B0@R+b[:2], b[2], c, mat); m.cap(B0@R+b[:2], b[2], c, mat)
def dash(m, f, i0, i1, o, c='#e9e8e0', w=.16, solid=False):      # lane marking on the deck
    a, b = f(o-w/2, .04), f(o+w/2, .04); k = range(i0, i1, 1 if solid else 2); m.quads([[a[i], a[i+1], b[i+1], b[i]] for i in k], c)
def hanger(m, a, b, r=.12, c='#e4e8ea'): m.tube([a, b], r, c, 2, 3)

@model('hk_cross_bay_bridge', '將軍澳跨灣大橋', 'Tseung Kwan O Cross Bay Bridge', (114.25795, 22.29386), 62, [], absz=True,
       src='AECOM, CEDD, HKIE (search summaries): twin outward-leaning steel arches, main span 200 m, deck 35.8 m, steel side spans 100 m, arches over 40 m high, 75 m concrete viaduct spans; plan OpenStreetMap; lean, rib section and hanger spacing estimated')
def crossbay(m, s):
    o = s.o; P, sa = along(chain(['w561202261', 'w1117111655', 'w1122667109', 'w1117111652', 'w561312059'], o), 5); t, n = dirs(P); U = shapely.union_all([Polygon(way(k, o)).buffer(.8) for k in ('a29869649', 'a30020335', 'a30026799')])
    L, R_ = np.zeros(len(P)), np.zeros(len(P))
    for i, (p, v) in enumerate(zip(P, n)):
        g = LineString([p-v*45, p+v*45]).intersection(U); g = min(getattr(g, 'geoms', [g]), key=lambda q: q.distance(shapely.Point(p)))
        e = np.array(g.coords); q = (e-p)@v if len(e) > 1 else np.array([-18, 18.]); L[i], R_[i] = q.max()-.8, q.min()+.8
    sm = lambda x: np.convolve(np.pad(np.array([np.median(x[max(0, i-3):i+4]) for i in range(len(x))]), 3, 'edge'), np.ones(7)/7, 'valid'); L, R_ = sm(L), sm(R_)
    C = P+n*((L+R_)/2)[:, None]; hw = (L-R_)/2; z = fill(ribz(C, o, 19, (1, 2, 3, 4, 8), 9.))-.25; at = lambda q: (np.array([np.interp(q, sa, C[:, 0]), np.interp(q, sa, C[:, 1])]), np.interp(q, sa, z), np.array([np.interp(q, sa, t[:, 0]), np.interp(q, sa, t[:, 1])]))
    c1, c2 = [way(k, o)[[0, -1]].mean(0) for k in ('w1117111649', 'w1117111648')]; pr = lambda p: sa[np.argmin(np.hypot(*(C-p).T))]; mid = (pr(c1)+pr(c2))/2; a, b = mid-100, mid+100
    # deck: twin steel boxes on 400 m, twin concrete boxes on the approach spans
    pf = [(0, -.6), (.07, -3.1), (.40, -3.1), (.44, -1.1), (.56, -1.1), (.60, -3.1), (.93, -3.1), (1, -.6)]; se = np.searchsorted(sa, [a-100, b+100])
    for i, j, c, mt in ((0, se[0], GIR, 0), (se[0], se[1], '#e3e6e5', 2), (se[1], len(sa)-1, GIR, 0)): tube_deck(m, C[i:j+1], n[i:j+1], z[i:j+1], hw[i:j+1], -hw[i:j+1], pf, c, mt)
    f = lambda e, dz: np.c_[C+n*np.broadcast_to(e, len(C))[:, None], z+dz]; N = len(sa)-1
    # from the north edge: footway 0-6.2, planter, cycle track to 11, arch/planter 11.6, two carriageways of two lanes
    strip(m, f(hw-6., .06), f(hw-.4, .06), '#b9b4a8'); strip(m, f(hw-11., .06), f(hw-6.8, .06), '#8f6a55'); i0 = se[0]+4
    for x in (11.9, 34.9): dash(m, f, i0, N, hw-x, solid=True)
    for x in (17.7, 28.9): dash(m, f, i0, N, hw-x)
    strip(m, f(hw-23.7, .5), f(hw-22.9, .5), '#c9c8c2'); [strip(m, *q, '#c9c8c2') for q in ((f(hw-23.7, 0), f(hw-23.7, .5)), (f(hw-22.9, .5), f(hw-22.9, 0)))]
    main = (sa > a-6) & (sa < b+6)
    for e, w, k in ((6.4, .9, np.ones(len(sa), bool)), (11.5, .9, ~main)):
        for i, j in ([(0, N)] if k.all() else [(0, int(np.argmax(main))), (len(sa)-1-int(np.argmax(main[::-1])), N)]):
            g = lambda x, dz: f(hw-x, dz)[i:j+1]; strip(m, g(e+w/2, .9), g(e-w/2, .9), '#5f7d4a'); strip(m, g(e+w/2, 0), g(e+w/2, .9), '#c6c3ba'); strip(m, g(e-w/2, .9), g(e-w/2, 0), '#c6c3ba')
    # arches either side of the carriageways, leaning outwards; springing on V piers that narrow towards the water
    ln = math.radians(17); H = 40.
    for sg, off in ((1, 17.9-11.6), (-1, -(17.9-.6))):
        q = np.linspace(a, b, 49); u = (q-mid)/100; h = H*(1-u*u); B = [at(x) for x in q]; X = np.array([p+np.array([-d[1], d[0]])*(off+sg*(math.tan(ln)*y)) for (p, _, d), y in zip(B, h)]); Z = np.array([w for _, w, _ in B])+h-1.2; S = np.array([[-d[1]*math.cos(ln), d[0]*math.cos(ln), sg*0-math.sin(ln)*sg*0] for _, _, d in B]); S[:, 2] = -sg*math.sin(ln)
        rib(m, np.c_[X, Z], S*[1, 1, 1], 2.6+1.2*u*u, 3.+1.4*u*u, W_)
        for x in np.arange(a+15, b-14, 10):
            p, w, d = at(x); y = H*(1-((x-mid)/100)**2); nn = np.array([-d[1], d[0]]); hanger(m, [*(p+nn*off), w-.2], [*(p+nn*(off+sg*math.tan(ln)*(y-2.4))), w+y-2.6], .1)
    for x in (a, b):
        p, w, d = at(x); an = math.atan2(d[1], d[0]); nn = np.array([-d[1], d[0]]); m.push(p[0], p[1], 0, math.degrees(an)); ce = (6.3-17.3)/2; m.box(0, ce, 14, 30, -6, 3.4, CO); m.box(0, ce, 5, 25, w-6.2, w-2.6, W_, 2); m.pop()
        for off in (6.3, -17.3): leg(m, [*(p+nn*(ce+(off-ce)*.62)), 3.4], [*(p+nn*off), w-.05], (4.6, 3.4), (6.4, 4.2), W_, 0, an)
    # approach piers: pairs of leaves under the two boxes, 75 m apart, side spans 100 m
    for x in [a-100-75*k for k in range(4)]+[b+100+75*k for k in range(6)]:
        if x < 14 or x > sa[-1]-14: continue
        p, w, d = at(x); an = math.atan2(d[1], d[0]); nn = np.array([-d[1], d[0]]); k = np.interp(x, sa, hw); m.push(p[0], p[1], 0, math.degrees(an)); m.box(0, 0, 9, 1.5*k, -6, 2.8, CO); m.pop()
        for y in (-.53*k, .53*k): leg(m, [*(p+nn*y*.86), 2.8], [*(p+nn*y), w-3.], (2.6, .30*k), (3.2, .50*k), GIR, 0, an)

# ---- footbridges ---------------------------------------------------------------------------------------------------------------
def walk(m, C, n, z, l, r, th=.9, top='#b7b3a9', cov=None, gir='#d9dcda', post=3.6):
    """footway deck; cov (height, colour) = light roof on posts"""
    k = np.linspace(0, len(C)-1, len(C)).astype(int); f = tube_deck(m, C, n, z, l, r, [(.12, -th), (.88, -th)], gir, 2, top)
    if cov:
        h, col = cov; a, b = f(r+.1, h), f(l-.1, h); a1, b1 = f(r+.1, h-.22), f(l-.1, h-.22); strip(m, a, b, col, 2); strip(m, b1, a1, '#c4c8c8', 2); strip(m, a1, a, W_, 2); strip(m, b, b1, W_, 2)
        for i in range(0, len(C), max(1, int(round(post/max(np.hypot(*(C[1]-C[0])), .1))))):
            for q in (f(r+.35, 0)[i], f(l-.35, 0)[i]): m.beam(q, q+[0, 0, h-.2], .16, W_)
    return f
def rib2(m, P0, P1, zs, rise, w, h, c, lean=(0., 0.), n=40):
    """parabolic arch from P0 to P1 (xy) springing at zs, crown shifted sideways by lean (xy); returns the axis"""
    u = np.linspace(0, 1, n+1); y = 4*u*(1-u); X = P0+(P1-P0)*u[:, None]+np.array(lean)*y[:, None]; zs = np.broadcast_to(zs, 2); C = np.c_[X, zs[0]+(zs[1]-zs[0])*u+rise*y]; d = (P1-P0)/np.hypot(*(P1-P0)); s = np.tile([-d[1], d[0], 0.], (n+1, 1)); q = np.array([*lean, rise]); q = q/np.linalg.norm(q); s = np.cross(np.tile(q, (n+1, 1)), np.r_[d, 0]); rib(m, C, s, w*(1+.25*(1-y)), h*(1+.35*(1-y)), c); return C

@model('hk_tko_south_bridge', '將軍澳海濱南橋', 'Tseung Kwan O Promenade Southern Bridge', (114.263743, 22.301135), 26, [], absz=True, q=2,
       src='CEDD (search summary): steel arch footbridge about 150 m long, 6 m wide, opened 2024; one arch set diagonally over the curved deck, through deck, inclined hangers, plan: OpenStreetMap; arch height, deck camber and sections estimated')
def south(m, s):
    o = s.o; C, sa = along(way('w1068263998', o), 2.5); t, n = dirs(C); U = Polygon(way('w1068263999', o)); q = np.linspace(-1, 1, len(C)); z = np.interp(q, [-1, 1], [3.2, 5.2]) if C[0, 0] > C[-1, 0] else np.interp(q, [-1, 1], [5.2, 3.2]); z = z+3.2*(1-q*q)-.1; f = walk(m, C, n, z, 3., -3., .8)
    L = sa[-1]; at = lambda x: np.array([np.interp(x, sa, C[:, 0]), np.interp(x, sa, C[:, 1])]); nt = lambda x: np.array([np.interp(x, sa, n[:, 0]), np.interp(x, sa, n[:, 1])]); a, b = .13*L, .87*L; A0, A1 = at(a)+nt(a)*4.6, at(b)-nt(b)*4.6; R = rib2(m, A0, A1, 3.4, 22, 1.5, 1.7, W_)
    for i, x in enumerate(np.linspace(a+9, b-9, 20)):
        j = np.interp(x, [a, b], [0, 1]); p = np.array([np.interp(np.clip(j+.02*(j-.5), 0, 1), np.linspace(0, 1, len(R)), R[:, k]) for k in range(3)]); w = np.interp(x, sa, z)
        for e in (2.8, -2.8): hanger(m, [*(at(x)+nt(x)*e), w-.2], p-[0, 0, .7], .05)
    for p in (A0, A1): m.cyl(p[0], p[1], 2.6, -4, 3.6, CO, 0, 16)
    for x in (2., L-2.): p = at(x); m.cyl(p[0], p[1], 1.6, -3, np.interp(x, sa, z)-.8, CO, 0, 12)

@model('hk_hoi_ying_footbridge', '海盈邨－海達邨行人天橋', 'Hoi Ying-Hoi Tat Footbridge', (114.148839, 22.329307), 42, [], absz=True,
       src='Hong Kong Housing Authority (search summary): arch footbridge 145 m long, 37 m high, main span 111 m, 6 m wide, covered; half-through tied arch with truss spandrels and vertical hangers, plan: OpenStreetMap; springing level estimated')
def hoiying(m, s):
    o = s.o; C, sa = along(way('w1021169188', o), 2.5); t, n = dirs(C); L = sa[-1]; z = np.full(len(C), 31.52); f = walk(m, C, n, z, 3., -3., 1., cov=(3.2, '#dfe4e4')); d = t[len(t)//2]; nn = n[len(n)//2]; c = C.mean(0); at = lambda x: C[0]+d*x; a, b = L/2-55.5, L/2+55.5; g0 = 4.6; zs = 17.; cr = g0+37
    for e in (3.7, -3.7):
        R = rib2(m, at(a)+nn*e, at(b)+nn*e, zs, cr-.6-zs, .8, 1.3, W_, nn*0.); u = lambda x: float(np.interp((x-a)/(b-a), np.linspace(0, 1, len(R)), R[:, 2])); X = np.linspace(a, b, 24)
        for i, x in enumerate(X[1:-1]):
            p = at(x)+nn*e; y = u(x)
            if y > 33.2: hanger(m, [*p, y-.5], [*p, 31.3], .07)
            elif y < 29.6: m.beam([*p, y], [*p, 31.], .35, W_); x2 = X[i+2] if x < L/2 else X[i]; m.beam([*p, 31.], [*(at(x2)+nn*e), max(u(x2), 0)] if u(x2) < 31 else [*(at(x2)+nn*e), 31.], .25, W_)
        m.beam([*(at(a)+nn*e), 31.], [*(at(b)+nn*e), 31.], .55, W_, 2, .9)
        for x, x1 in ((a, 1.5), (b, L-1.5)): m.beam([*(at(x)+nn*e), g0-3], [*(at(x)+nn*e), 31.], 1.3, W_, 2, 1.6); m.beam([*(at(x)+nn*e), zs], [*(at(x1)+nn*e), 30.6], .7, W_)
    for x in np.linspace(a, b, 24)[7:17]: y = u(x); y > 35.6 and m.beam([*(at(x)+nn*3.7), y], [*(at(x)-nn*3.7), y], .4, W_)
    for x in (a, b): p = at(x); m.beam([*(p+nn*3.7), 17], [*(p-nn*3.7), 17], .9, W_); m.beam([*(p+nn*3.7), 29.8], [*(p-nn*3.7), 29.8], .9, W_)
    an = math.degrees(math.atan2(d[1], d[0]))
    for x in (-3.4, L+3.4): p = at(x); m.push(p[0], p[1], 0, an); m.facade(rect(6.4, 7.4), g0-3, 36, 4, '#8fa6ad', '#e3e5e2', .35, mull=2, top='#d2d5d3'); m.pop()   # lift towers at both ends

@model('hk_artist_square_bridge', '藝術廣場天橋', 'Artist Square Bridge', (114.160196, 22.302419), 31, [], absz=True,
       src='CEDD, Gammon, IABSE paper (search summaries): covered footbridge with twin steel arches and Vierendeel truss, clear span about 78 m, deck 8 m, total 94 m, lift tower and stairs at the south end; plan: OpenStreetMap; arch rise estimated')
def artist(m, s):
    o = s.o; Q = way('w1068799351', o); P0, P1 = (Q[8]+Q[7])/2, (Q[2]+Q[1])/2; C, sa = along(np.array([P0, P1]), 2.5); t, n = dirs(C); L = sa[-1]; d, nn = t[0], n[0]; z = np.full(len(C), 19.42); walk(m, C, n, z, 4., -4., 1.1, cov=(4., '#cfd8da')); at = lambda x: P0+d*x
    for e in (4.35, -4.35):
        R = rib2(m, at(2.)+nn*e, at(L-.5)+nn*e, 18.2, 11.5, .7, 1.1, W_, nn*0.); X = np.arange(4, L-2, 3.6)
        for a, h in ((18.5, 1.), (23.5, .5)): m.beam([*(at(0)+nn*e), a], [*(at(L)+nn*e), a], .45, W_, 2, h)
        for x in X: m.beam([*(at(x)+nn*e), 18.6], [*(at(x)+nn*e), 23.4], .3, W_); y = float(np.interp((x-2.)/(L-2.5), np.linspace(0, 1, len(R)), R[:, 2])); y > 24.4 and hanger(m, [*(at(x)+nn*e), 23.5], [*(at(x)+nn*e), y-.4], .07)
    an = math.degrees(math.atan2(d[1], d[0])); p = at(-1.5); m.push(p[0], p[1], 0, an)
    for y in (-3.4, 3.4): m.box(1.5, y, 1.5, 1.5, 1, 18.4, W_, 2)
    m.pop(); p = at(-3.)+nn*(-6.2); m.push(p[0], p[1], 0, an); m.facade(rect(4.6, 4.6), 1, 25, 4, '#8fa6ad', '#e3e5e2', .3, mull=1.5, top='#d2d5d3'); m.pop()
    p = at(L-2.); m.push(p[0], p[1], 0, an); [m.box(0, y, 1.4, 1.4, 2, 18.4, W_, 2) for y in (-3.4, 3.4)]; m.pop()
