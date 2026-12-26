"""Cable cars along the OpenStreetMap lines (data/raw/landmarks_hk/aerialway.geojson): ropes with sag, masts at the mapped pylons, cabins at true size and spacing; z in metres above sea level"""
from kit import *
from hk_bridges import leg
import rasterio
_A = {}; _T = []
def aw():
    if not _A:
        for f in json.load(open(D+'aerialway.geojson'))['features']:
            c = f['geometry']['coordinates']; t = f['geometry']['type']; c = [c] if t == 'Point' else c[0][0] if t == 'MultiPolygon' else c[0] if t == 'Polygon' else c; _A[f['id']] = (t, f['properties'], np.array([ll2xy(*q) for q in c], float))
    return _A
def dem(P):
    """ground as in the renderer: 5 m grid in Hong Kong, otherwise 10 m"""
    if not _T: _T.extend(rasterio.open(A+'/data/derived/'+n) for n in ('dem_hk5.tif', 'dem_10.tif'))
    P = np.atleast_2d(P); z = np.full(len(P), np.nan)
    for d in _T:
        q = np.array([v[0] for v in d.sample(P[:, :2])], float); q[(q < -50) | (q == d.nodata) | (q == 0)] = np.nan; z = np.where(np.isfinite(z), z, q)
    return np.nan_to_num(z)
def cabin_round(m, p, u, c, r=.95, arm=2.7):                   # sphere cabin on a hanger, dark window band
    x, y, z = p; k = 7; a0 = math.atan2(u[1], u[0]); zc = z-arm-r; th = np.linspace(-math.pi/2, math.pi/2, 7); ring = lambda t: np.c_[x+r*math.cos(t)*np.cos(a0+np.arange(9)*2*math.pi/9), y+r*math.cos(t)*np.sin(a0+np.arange(9)*2*math.pi/9), np.full(9, zc+r*math.sin(t))]
    for i in range(6): A_, B_ = ring(th[i]), ring(th[i+1]); j = (np.arange(9)+1) % 9; m.quads(np.stack([A_, A_[j], B_[j], B_], 1), '#33414a' if i == 3 else c, 1 if i == 3 else 2)
    m.beam([x, y, z], [x, y, zc+r-.05], .12, '#8d9296')
def cabin_box(m, p, u, c, s=(2.3, 2.0, 2.2), arm=3.2, gl='#33414a'):
    x, y, z = p; L, W, H = s; R = roundrect(L, W, .35, 2); a = math.degrees(math.atan2(u[1], u[0])); m.push(x, y, z-arm-H, a); I = scale(R, .86)
    m.loft(I, 0, R, .3, c, 2); m.loft(R, .3, R, .42*H, c, 2); m.loft(R, .42*H, R, .84*H, gl, 1); m.loft(R, .84*H, I, H, c, 2); m.cap(I, H, c, 2); m.cap(I, 0, c, 2, down=True); m.beam([0, 0, H], [0, 0, H+arm], .14, '#8d9296'); m.pop()
def spans(S, sagk):
    """rope through supports S [(x,y,z)]: dense line with a parabola in every span"""
    o = []
    for a, b in zip(S[:-1], S[1:]):
        L = np.hypot(*(b-a)[:2]); n = max(2, int(L/9)); t = np.linspace(0, 1, n+1)[:-1, None]; q = a+(b-a)*t; q[:, 2] -= (4*t*(1-t))[:, 0]*L*L/sagk; o.append(q)
    return np.concatenate(o+[S[-1:]])
def heights(P, h, fix, sagk, clear):
    """support heights: mapped where given, otherwise raised until the rope clears the ground by `clear`"""
    z = dem(P); h = np.array(h, float)
    for _ in range(60):
        S = np.c_[P, z+h]; worst = 0
        for i in range(len(P)-1):
            q = spans(S[i:i+2], sagk)[1:-1]
            if not len(q): continue
            t = np.linspace(0, 1, len(q)+2)[1:-1]; g = q[:, 2]-dem(q)-clear*np.clip(np.minimum(t, 1-t)*8, .5, 1); j = g.argmin()
            if g[j] < -.1:
                w = (1-t[j], t[j]); e = [k for k in (0, 1) if not fix[i+k]]
                for k in e: h[i+k] += min(4, -g[j])*(.35+.65*w[k])
                worst = min(worst, g[j]) if e else worst
        if worst > -.1: break
    return z, h
def mast(m, p, z0, z1, u, arms, kind='tube', c='#c9cdcc', r=.55):
    """mast at p (xy) from z0 to the rope height z1; arms = sideways offsets of the ropes; u = rope direction"""
    n = np.array([-u[1], u[0]]); lo, hi = min(arms), max(arms); m.box(*p, 3.2, 3.2, z0-3, z0+.5, '#b9b8b2', 0, math.degrees(math.atan2(u[1], u[0]))); H = z1-z0
    if kind == 'lattice':                                      # four legs, rings and diagonals
        b0, b1 = 2.2+H*.075, 1.3; K = max(4, int(H/6)); Z = np.linspace(z0, z1+.6, K+1); W = b0+(b1-b0)*np.linspace(0, 1, K+1)**.8; Q = [[np.r_[p+u*(sx*w)+n*(sy*w), y] for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for w, y in zip(W, Z)]
        for a, b in zip(Q[:-1], Q[1:]):
            for i in range(4): m.beam(a[i], b[i], .42, c); m.beam(b[i], b[(i+1) % 4], .2, c); m.beam(a[i], b[(i+1) % 4], .18, c); m.beam(a[(i+1) % 4], b[i], .18, c)
    else: m.cyl(p[0], p[1], r*(1+H*.012), z0, z1+.5, c, 2, 10, r*.8)
    e = .5 if kind != 'lattice' else 1.; m.beam([*(p+n*(lo-e)), z1+.7], [*(p+n*(hi+e)), z1+.7], .5, c, 2, .7)
    for a in arms:                                              # sheave trains under the rope
        q = p+n*a; m.beam([*(q-u*2.), z1-.22], [*(q+u*2.), z1-.22], .22, '#5d6468', 2, .3); m.beam([*(q+n*.22), z1-.2], [*(q+n*.22), z1+.9], .16, c)
def run(m, S, sagk, every, cab, first=0., r=.03, col='#55595c', skip=(), rail=0.):
    """rope and cabins along the supports S in the direction of travel"""
    C = spans(S, sagk); s = np.r_[0, np.cumsum(np.hypot(*np.diff(C[:, :2], axis=0).T))]; t = np.gradient(C[:, :2], axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    for e in ((0,) if not rail else (-rail/2, rail/2)): m.tube(C+np.c_[-t[:, 1]*e, t[:, 0]*e, 0*s], max(r, .045), col, 2, 3)
    k = 0
    for x in np.arange(first, s[-1], every):
        if any(a < x < b for a, b in skip): continue
        p = np.array([np.interp(x, s, C[:, i]) for i in range(3)]); u = np.array([np.interp(x, s, t[:, i]) for i in (0, 1)]); cab(m, p, u, k); k += 1
    return k
SRC = 'OpenStreetMap (line, pylons, stations); ground: dem_hk5 / dem_10; '

OP = ['#d8433a', '#f0b323', '#2f8f5b', '#2b6cb0', '#e8772e', '#7a4fa3', '#3aa6b9']
@model('hk_ocean_park_cableway', '海洋公園登山纜車', 'Ocean Park Cable Car', (114.17635, 22.24000), 215, [], q=2, absz=True, src=SRC+'252 round cabins for six persons on two ropeways, 1.5 km (search summary); cabin diameter 1.9 m, colours and mast heights estimated')
def ocean(m, s):
    G = aw(); o = s.o; n = 0
    for w in ('w949698608', 'w949698609'):
        P = G[w][2]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; mid = d[-1]/2; py = [q[2][0] for q in G.values() if q[0] == 'Point' and q[1].get('aerialway') == 'pylon']; ix = [i for i, p in enumerate(P) if min(np.hypot(*(p-q)) for q in py) < .5 and abs(d[i]-mid) > 30]
        used = set(); M = []                                    # both ropes of one mast, mapped as neighbouring vertices of the loop
        for i in ix:
            if i in used: continue
            j = [k for k in ix if k != i and abs(k-i) > 2 and np.hypot(*(P[k]-P[i])) < 5]; j = j[0] if j else None; used |= {i, j}; M.append((i, j))
        up = [q for q in M if q[0] < len(P)/2]; up.sort(key=lambda q: q[0]); ends = [int(np.argmin(d)), int(np.argmin(abs(d-(mid-12))))]; X = np.array([P[ends[0]]]+[(P[i]+(P[j] if j is not None else P[i]))/2 for i, j in up]+[P[ends[1]]]); h = [6.2]+[11.]*len(up)+[7.5]; fx = [1]+[0]*len(up)+[1]; z, h = heights(X, h, fx, 15000., 7.5); Z = z+h
        for k, (i, j) in enumerate(up, 1):
            t = X[min(k+1, len(X)-1)]-X[k-1]; t /= np.hypot(*t); nn = np.array([-t[1], t[0]]); g = [(P[a]-X[k])@nn for a in (i, j) if a is not None]; mast(m, X[k]-o, z[k], Z[k], t, g if len(g) > 1 else [-1.45, 1.45], c='#dfe2df', r=.5)
        zi = {ends[0]: Z[0], ends[1]: Z[-1]}; [zi.update({a: Z[k] for a in q if a is not None}) for k, q in enumerate(up, 1)]; K = sorted(zi); a = [k for k in K if d[k] <= mid]; b = [k for k in K if d[k] > mid]
        # up rope, turn in the lower station, down rope, turn in the upper station
        last = len(P)-1; S1 = np.array([[*(P[k]-o), zi[k]] for k in a]); b_ = [int(np.argmin(abs(d-(mid+12))))]+b+[last]; zi[b_[0]] = Z[-1]; zi[last] = Z[0]; S2 = np.array([[*(P[k]-o), zi[k]] for k in dict.fromkeys(b_)]); ev = d[-1]/126
        for S, f in ((S1, 6.), (S2, 9.)): n += run(m, S, 15000., ev, lambda m, p, u, k, w=w: cabin_round(m, p, u, OP[(k*3+int(w[-1])) % 7]), f)
    print('   cabins', n)

@model('hk_ngong_ping_cableway', '昂坪纜車', 'Ngong Ping Cable Car', (113.91960, 22.27200), 600, [], absz=True, src=SRC+'mast heights OpenStreetMap; two track ropes 70 mm and one hauling rope per direction, 108 cabins for 17 persons, longest span 1.5 km (search summaries); cabin size and rope gauge estimated')
def ngong(m, s):
    G = aw(); o = s.o; P = G['w26351045'][2]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; H = {402: 46, 1369: 27, 1637: 44, 2474: 49, 3515: 17, 5004: 50, 5234: 21, 5587: 37}; at = lambda x: np.array([np.interp(x, d, P[:, 0]), np.interp(x, d, P[:, 1])])
    st = {8: 9., 1567: 9., 5139: 22., 5750: 10.}; K = sorted([*H, *st]); X = np.array([at(k) for k in K]); z = dem(X); h = np.array([H.get(k, st.get(k)) for k in K], float); Z = z+h; g = 4.; c = '#d5d8d6'; n = 0
    T = np.array([X[min(i+1, len(K)-1)]-X[max(i-1, 0)] for i in range(len(K))]); T /= np.hypot(*T.T)[:, None]; N_ = np.c_[-T[:, 1], T[:, 0]]
    for k, x, a, b, t in zip(K, X, z, Z, T):
        if k in H: mast(m, x-o, a, b, t, [-g, g], 'lattice', c)
    for sg in (1, -1):
        S = np.c_[X-o+N_*g*sg, Z]; S = S if sg > 0 else S[::-1]; n += run(m, S, 24000., 2*d[-1]/108, lambda m, p, u, k: cabin_box(m, p, u, ('#e9ebe8', '#e9ebe8', '#8fb3c4')[k % 3], (2.7, 2.2, 2.35), 4.2), 40., .04, '#4d5154', (), .8)
        S2 = S.copy(); S2[:, 2] -= 1.1; m.tube(spans(S2, 21000.), .045, '#4d5154', 2, 3)
    print('   cabins', n)

def lane(slug, zh, en, way, src, q=2, n=None, every=60., size=(2.0, 1.9, 2.1), col=('#c8433a',), gauge=2.4, hst=(6., 6.), h0=11., clear=8., mc='#c9cdcc', sk=14000., hall=()):
    """general model for a ropeway mapped as one line"""
    P = aw()[way][2]; lo, la = xy2ll(*P[len(P)//2])
    @model(slug, zh, en, (round(float(lo), 6), round(float(la), 6)), 0, [], q=q, absz=True, src=SRC+src)
    def f(m, s):
        o = s.o; X = P.copy(); py = [v[2][0] for v in aw().values() if v[0] == 'Point' and v[1].get('aerialway') == 'pylon']; k = [i for i in range(len(X)) if i in (0, len(X)-1) or min(np.hypot(*(X[i]-p)) for p in py) < 2] if min(np.hypot(*(p-x)) for p in py for x in X) < 2 else list(range(len(X))); X = X[k]; L = np.hypot(*np.diff(X, axis=0).T); Y = [X[0]]
        for a, b in zip(X[:-1], X[1:]):                         # long lines without mapped masts: one at most every 170 m
            j = 1 if len(k) > 4 else max(1, int(np.ceil(np.hypot(*(b-a))/170))); Y += [a+(b-a)*(i/j) for i in range(1, j+1)]
        X = np.array(Y); z, h = heights(X, [hst[0]]+[h0]*(len(X)-2)+[hst[1]], [1]+[0]*(len(X)-2)+[1], sk, clear); Z = z+h; T = np.array([X[min(i+1, len(X)-1)]-X[max(i-1, 0)] for i in range(len(X))]); T /= np.hypot(*T.T)[:, None]; N_ = np.c_[-T[:, 1], T[:, 0]]; tot = 2*L.sum(); ev = tot/n if n else every; c = 0
        for i in range(1, len(X)-1): mast(m, X[i]-o, z[i], Z[i], T[i], [-gauge, gauge], c=mc)
        for sg in (1, -1): S = np.c_[X-o+N_*gauge*sg, Z]; c += run(m, S if sg > 0 else S[::-1], sk, ev, lambda m, p, u, k: cabin_box(m, p, u, col[k % len(col)], size, 2.6), 10.+ev*.25*(1-sg))
        for i in hall: canopy(m, X[i]-o, z[i], Z[i], T[i])
        print('   cabins', c, 'masts', h[1:-1].round())
def canopy(m, p, z0, z1, u, L=14., W=9.):                       # open station: platform, posts, light roof
    m.push(p[0], p[1], 0, math.degrees(math.atan2(u[1], u[0]))); m.box(0, 0, L, W, z0-3, z0+1, '#bdbab2'); [m.box(x, y, .4, .4, z0+1, z1+1.6, '#d8dad8') for x in (-L/2+.8, 0, L/2-.8) for y in (-W/2+.5, W/2-.5)]; m.box(0, 0, L+1, W+1, z1+1.6, z1+2, '#9fb0a8', 2); m.box(0, 0, L*.6, 3., z1+.1, z1+1.3, '#e3e5e2', 2); m.pop()

@model('mo_guia_cableway', '松山纜車', 'Guia Cable Car', (113.55170, 22.19990), 80, [], q=2, absz=True, src=SRC+'186 m long, nine cabins for four persons (search summary); cabin and mast size estimated')
def guia(m, s):
    P = aw()['w248823039'][2]; o = s.o; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; at = lambda x: np.array([np.interp(x % d[-1], d, P[:, 0]), np.interp(x % d[-1], d, P[:, 1])]); top, bot = 201.5, 429.5
    pr = [(171, 246), (49, 369), (10, 408)]; X = np.array([at(top)]+[(at(a)+at(b))/2 for a, b in pr]+[at(bot)]); z, h = heights(X, [4.4, 8, 9, 8, 4.4], [1, 0, 0, 0, 1], 12000., 6.); Z = z+h
    for i, (a, b) in enumerate(pr, 1): t = X[i+1]-X[i-1]; t /= np.hypot(*t); nn = np.array([-t[1], t[0]]); g = [(at(q)-X[i])@nn for q in (a, b)]; mast(m, X[i]-o, z[i], Z[i], t, g, c='#d7dad7', r=.42)
    V = {171: 1, 49: 2, 10: 3, 246: 1, 369: 2, 408: 3}; A1 = [(189, 0), (171, 1), (49, 2), (10, 3), (-18, 4)]; B1 = [(420, 4), (408, 3), (369, 2), (246, 1), (214, 0)]; n = 0
    for Q, f in ((A1, 20.), (B1[::-1], 32.)): S = np.array([[*(at(a)-o), Z[k]] for a, k in Q]); n += run(m, S, 12000., 46., lambda m, p, u, k: cabin_box(m, p, u, ('#d8433a', '#2b6cb0', '#f0b323')[k % 3], (1.6, 1.4, 1.7), 2.1), f)
    t = X[1]-X[0]; canopy(m, X[0]-o, z[0], Z[0], t/np.hypot(*t), 16, 11); print('   cabins', n, h.round())

@model('mo_skycab_cableway', '觀光纜車', 'SkyCab', (113.56950, 22.14790), 26, [], q=2, absz=True, src=SRC+'cabins for six persons; number, spacing and mast heights estimated')
def skycab(m, s):
    P = aw()['w442794469'][2]; o = s.o; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; py = [v[2][0] for v in aw().values() if v[0] == 'Point' and v[1].get('aerialway') == 'pylon']; k = [i for i in range(len(P)) if min(np.hypot(*(P[i]-p)) for p in py) < 2]; g = dem(P); G0 = float(np.median(g)); zr = np.array([G0+(15. if i in k else 14.5) for i in range(len(P))])
    for i, x in enumerate(P):
        if 335 < d[i] < 345 or 560 < d[i] < 625: zr[i] = G0+8.
    S = np.c_[P-o, zr]
    for i in k: t = P[(i+1) % len(P)]-P[i-1]; t /= np.hypot(*t); mast(m, P[i]-o, float(g[i]), zr[i], t, [0.], c='#d9c27a', r=.6)
    n = run(m, S, 20000., 28., lambda m, p, u, k: cabin_box(m, p, u, '#e9dcc0', (2.1, 1.9, 2.1), 2.6), 5.); print('   cabins', n)

lane('gz_baiyun_cableway', '白云山索道', 'Baiyun Mountain Cable Car', 'w34323880', '39 cabins for eight persons, 1,617 m, drop 198 m (search summary); mast heights estimated', n=39, size=(2.1, 2.0, 2.15), col=('#c8433a', '#e6e8e6'), hst=(9., 7.), mc='#dfe2df')
lane('sz_knight_valley_cableway', '云海索道', 'Knight Valley Cable Car, OCT East', 'w596961633', 'cabins and mast heights estimated', col=('#3f7fb5', '#e8772e'), hst=(8., 8.))
lane('gz_chimelong_cableway', '长隆野生动物世界空中缆车', 'Chimelong Safari Park Cable Car', 'w552501726', 'no pylons mapped: masts placed evenly, at most 170 m apart; cabins estimated', col=('#e8a23a', '#4f9a57', '#d8433a'), hst=(7., 7.), h0=13., every=50.)
lane('zh_jingshan_cableway', '景山观光索道', 'Jingshan Cable Car, Zhuhai', 'w1106498059', 'cabins and mast heights estimated', col=('#3f7fb5',), every=50., size=(1.7, 1.6, 1.9), hall=(0,))
lane('zh_jinzhong_cableway', '金钟山索道', 'Jinzhong Hill Ropeway, Zhuhai', 'w164201764', 'cabins and mast heights estimated', every=50., size=(1.7, 1.6, 1.9), hall=(0, -1))
lane('sz_qiushui_cableway', '宏江求水山索道', 'Qiushui Hill Cable Car', 'w926682807', 'cabins and mast heights estimated', every=50., size=(1.7, 1.6, 1.9), hall=(0, -1))
lane('fs_jiujiang_cableway', '索道', 'Gondola lift, Foshan', 'w565633654', 'unnamed in OpenStreetMap; cabins and mast heights estimated', every=50., size=(1.7, 1.6, 1.9))
lane('hz_luofu_cableway', '罗浮山索道', 'Luofu Mountain Cable Car', 'w595805090', 'cabins and mast heights estimated', every=60., hall=(0, -1))
lane('jm_gudou_cableway', '古兜财神缆车', 'Gudou Cable Car', 'w1323854150', 'cabins and mast heights estimated', every=60.)
lane('jm_feitiancan_cableway', '飞天蚕索道', 'Feitiancan Cable Car', 'w1419097116', 'cabins and mast heights estimated', every=60., hall=(0, -1))
lane('hy_hill_cableway', '索道', 'Gondola lift, Heyuan', 'w1358672918', 'unnamed in OpenStreetMap; cabins and mast heights estimated', every=50., size=(1.7, 1.6, 1.9), hall=(0, -1))
