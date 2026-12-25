"""night.py [slug-regex]: adds the night emission `e` (f2[M,3], linear, 1 = lit office window) to landmark meshes + index "night" entries.
Everyday state about 20:30, not the show. LED lines are thin real tubes appended at the end of the mesh (`nx` = number of appended faces; removed on re-run)."""
import re, json
from kit import *
from lsd_build import OUT, IDX, index_update
W50, W40, W30, W27, GOLD, COOL, RED = (1, .93, .84), (1, .80, .58), (1, .62, .30), (1, .52, .20), (1, .70, .28), (.85, .93, 1), (1, .05, .04)
class N:
    def __init__(s, slug):
        s.p = OUT+slug+'.npz'; z = np.load(s.p); d = {k: z[k] for k in z.files}; nx = int(d.pop('nx', 0)); d.pop('e', None)
        if nx:
            M = len(d['f'])-nx; vk = int(d['f'][M:].min())
            for k in ('f', 'c', 'm', 'uv', 'ti'):
                if k in d: d[k] = d[k][:M]
            d['v'] = d['v'][:vk]
        s.d = d; s.prep()
    def prep(s):
        d = s.d; t = d['v'][d['f']].astype(float); s.x, s.y, s.z = t.mean(1).T; e = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); s.A = np.linalg.norm(e, axis=1)/2; s.n = e/np.maximum(2*s.A[:, None], 1e-9); s.c = d['c'].astype(int); s.m = d['m']; s.top = float(d['v'][:, 2].max()); s.wall = abs(s.n[:, 2]) < .5; s.e = np.zeros((len(t), 3)); s.L = Mesh(); s.le = []
    def cut(s, *Z):
        """split wall triangles at heights Z, so that light starts on a level line and not on triangle edges (same surface, same texture)"""
        d = s.d
        for h in Z:
            v, f = d['v'].astype(float), d['f'].astype(int); z = v[f][..., 2]; k = np.nonzero((z.min(1) < h-.05) & (z.max(1) > h+.05))[0]
            if not len(k): continue
            t = v[f[k]]; tx = d['uv'][k].astype(float) if 'uv' in d else np.zeros((len(k), 3, 2)); ab = t[..., 2] > h; odd = np.where(ab.sum(1) == 1, ab.argmax(1), (~ab).argmax(1)); I = np.arange(len(k)); i, j, l = odd, (odd+1) % 3, (odd+2) % 3; A = np.concatenate([t, tx], 2)
            a, b, c = A[I, i], A[I, j], A[I, l]; p = a+(b-a)*((h-a[:, 2])/np.where(abs(b[:, 2]-a[:, 2]) < 1e-9, 1e9, b[:, 2]-a[:, 2]))[:, None]; q = a+(c-a)*((h-a[:, 2])/np.where(abs(c[:, 2]-a[:, 2]) < 1e-9, 1e9, c[:, 2]-a[:, 2]))[:, None]
            T = np.concatenate([np.stack(x, 1) for x in ((a, p, q), (p, b, c), (p, c, q))]); n = len(v); keep = np.setdiff1d(np.arange(len(f)), k); r = np.r_[k, k, k]; g = np.linalg.norm(np.cross(T[:, 1, :3]-T[:, 0, :3], T[:, 2, :3]-T[:, 0, :3]), axis=1) > 1e-5; T, r = T[g], r[g]
            d['v'] = np.r_[v, T[..., :3].reshape(-1, 3)].astype('f4'); d['f'] = np.r_[f[keep], n+np.arange(3*len(T)).reshape(-1, 3)].astype('u4')
            for x in ('c', 'm', 'ti'):
                if x in d: d[x] = np.r_[d[x][keep], d[x][r]]
            if 'uv' in d: d['uv'] = np.r_[d['uv'][keep], T[..., 3:].astype('f4')]
        s.prep()
    def glow(s, k, col, lev): s.e[k] = np.maximum(s.e[k], np.array(col)*lev)
    def flood(s, k, col, lev, z0=0, z1=None):                    # lamps at the foot: albedo coloured, fading upwards
        a = (s.c[k]/255.)**2.2; w = s.A[k][:, None]; a = .5*a+.5*(a*w).sum(0)/max(w.sum(), 1e-9); fade = 1 if z1 is None else np.clip(1-(s.z[k]-z0)/(z1-z0)*.6, .25, 1)[:, None]; s.e[k] = np.maximum(s.e[k], a*np.array(col)*lev*1.8*fade)
    def like(s, col, tol=10): return abs(s.c-hexc(col)).max(1) <= tol
    def line(s, P, w, col, lev, closed=False):
        n = sum(len(x) for x in s.L.F); s.L.tube(np.asarray(P, float), w/2, '#d9dcdc', 3, 4, closed); s.le.append((sum(len(x) for x in s.L.F)-n, np.array(col)*lev))
    def ring(s, z, w, col, lev, sel=None, off=.25):              # line around the building at height z (convex outline of the section)
        t = s.d['v'][s.d['f']]; k = (t[..., 2].min(1) <= z) & (t[..., 2].max(1) >= z); k = k & sel if sel is not None else k
        if k.sum() < 3: return
        q = t[k]; P = []; G = []
        for a, b in ((0, 1), (1, 2), (2, 0)): u = (z-q[:, a, 2])/np.where(abs(q[:, b, 2]-q[:, a, 2]) < 1e-6, 1e9, q[:, b, 2]-q[:, a, 2]); g = (u >= 0) & (u <= 1); w_ = q[:, a]+(q[:, b]-q[:, a])*u[:, None]; P.append(w_[g]); G.append((g, w_))
        c = sum(g.astype(int) for g, _ in G) >= 2; i1 = np.where(G[0][0], 0, 1)[c]; i2 = np.where(G[2][0], 2, 1)[c]; W = np.stack([x[c][:, :2] for _, x in G]); r = np.arange(c.sum()); S = [((x[0], x[1]), (y[0], y[1])) for x, y in zip(W[i1, r], W[i2, r]) if abs(x-y).sum() > 1e-3]
        P = np.concatenate(P)[:, :2]; h = shapely.MultiPoint(P).convex_hull
        if S:                                                    # real outline of the section (terraces, notches), not its convex hull
            u = shapely.MultiLineString(S).buffer(2.2, join_style=2, cap_style=3); u = shapely.union_all([Polygon(p.exterior) for p in polys(u)]).buffer(-2.2, join_style=2); u = [p for p in polys(u) if p.area > .15*h.area]; h = max(u, key=lambda p: p.area) if u else h
        if getattr(h, 'geom_type', '') == 'Polygon': r = np.array(h.buffer(off, join_style=2).simplify(.3).exterior.coords)[:-1]; s.line(np.c_[r, np.full(len(r), z)], w, col, lev, True)
    def save(s):
        d = dict(s.d); M = len(d['f']); e = s.e
        if s.L.F:
            v, f, c, m = s.L.arrays(); k = len(f); d['f'] = np.r_[d['f'], f+len(d['v'])].astype('u4'); d['v'] = np.r_[d['v'], v].astype('f4'); d['c'] = np.r_[d['c'], np.clip(c, 0, 255).astype('u1')]; d['m'] = np.r_[d['m'], m.astype('u1')]; e = np.r_[e, np.concatenate([np.tile(q, (n, 1)) for n, q in s.le])]; d['nx'] = np.array(k)
            if 'uv' in d: d['uv'] = np.r_[d['uv'], np.zeros((k, 3, 2), 'f4')]; d['ti'] = np.r_[d['ti'], np.full(k, -1, 'i2')]
        d['e'] = e.astype('f2'); savez(s.p, **d); return len(d['f'])
R = {}
def night(slug, desc, pal, src='module lumen survey; general documentation', q=2):
    def w(fn): R[slug] = (fn, desc, pal, src, q); return fn
    return w
@night('hk_icc', 'crown parapet and dim white floor bands of the LED facade', ['#fff4e2'], 'public descriptions of the ICC LED facade')
def _(n): n.cut(40, n.top-13); n.glow(n.wall & (n.z > n.top-13), W50, 1.1); n.glow(n.wall & (n.z > 40) & (n.z <= n.top-13), W50, .1); [n.ring(z, .5, W50, .8) for z in np.arange(60, n.top-14, 24)]
@night('hk_2ifc', 'white floodlit crown fins, faint setbacks', ['#fff4e2'])
def _(n): n.cut(32, n.top-34, n.top-28, n.top-22, n.top-16); k = n.z > n.top-34; n.glow(k, W50, 1.15*np.clip((n.z[k, None]-(n.top-34))/22, .25, 1)); n.flood(n.wall & (n.z < 32), W40, .3)
@night('hk_1ifc', 'white crown', ['#fff4e2'])
def _(n): n.cut(n.top-13); n.glow(n.z > n.top-13, W50, .8)
@night('hk_boc_tower', 'white LED lines along the structural diagonals and corners, masts lit', ['#ffffff'], 'chinaurbandevelopment.com: illuminating the Bank of China Tower', 1)
def _(n):
    A_, B_, C_, D_, O_ = (-32.5, -19.6), (17.9, -33.8), (32.3, 16.8), (-18.3, 31.1), (-.2, -1.5); Z = [29.5, 80.1, 131.9, 184, 236, 287.9]; H = [105.8, 158.1, 210, 262, 314]
    def ln(p, a, q, b): n.line([[*p, a], [*q, b]], .55, COOL, 7)
    for p, q, k in ((A_, B_, 5), (A_, D_, 2), (B_, C_, 3), (D_, C_, 1)):
        for i in range(k): ln(p, Z[i], q, Z[i+1]); ln(q, Z[i], p, Z[i+1])
    for p, k in ((A_, 5), (B_, 5), (C_, 3), (D_, 2)): ln(p, 20, p, Z[k])
    for p, i0, k in ((A_, 2, 5), (B_, 3, 5), (D_, 1, 2), (C_, 1, 3)):      # setback faces: zigzag between corner and central column
        for i in range(i0, k+1): ln(p, Z[i], O_, H[min(i-1, 4)]); 
        for i in range(i0, k): ln(O_, H[i-1], p, Z[i+1])
    ln(O_, 158, O_, 314); n.glow(n.z > n.top-52, W50, 1.1)
@night('hk_hsbc', 'floodlit suspension trusses white-red, abstract media walls', ['#ffffff', '#d01c1c'], 'ArchDaily 790877 (facade lighting)', 1)
def _(n):
    s = (n.y < np.percentile(n.y, 12)) | (n.y > np.percentile(n.y, 88)); g = (abs(n.c.max(1)-n.c.min(1)) < 40) & (n.c.mean(1) > 120) & (n.z > 12); n.glow(g & s, W50, .13)
    for i, z in enumerate((46, 80, 109, 142, 165)): n.ring(z, .5, W50 if i % 2 else RED, 4)
@night('hk_cheung_kong_center', 'grid of white light points on the facade', ['#ffffff'])
def _(n):
    k = n.wall & (n.A > 200) & (n.z > 20)
    for a in range(4):
        d = np.array([math.cos(a*math.pi/2+.0), math.sin(a*math.pi/2)]); 
    h = shapely.MultiPoint(n.d['v'][(n.d['v'][:, 2] > 120) & (n.d['v'][:, 2] < 270)][:, :2]).convex_hull.minimum_rotated_rectangle.buffer(.2, join_style=2); r = resample(np.array(h.exterior.coords)[:-1], 7.8)
    for z in np.arange(30, n.top-4, 8.2):
        for x, y in r: k0 = len(n.L.F); n.L.box(x, y, .7, .7, z, z+.7, '#e8ecec', 3); n.le.append((sum(len(q) for q in n.L.F[k0:]), np.array(COOL)*5))
@night('hk_the_center', 'horizontal light bands between floors, brighter towards the crown', ['#7fd6ff'], 'Wikipedia: The Center (Hong Kong), neon bars')
def _(n):
    for z in np.arange(60, n.top-62, 7.8): n.ring(z, .5, (.35, .8, 1), 1.0+2.2*(z/290)**2)
    n.glow(n.z > n.top-62, (.6, .9, 1), 1.)
@night('hk_central_plaza', 'gold and white crown, corner lines, light clock in the mast', ['#ffcf7a', '#ffffff'], 'Wikipedia: Central Plaza, light clock')
def _(n): n.glow((n.z > 285) & (n.z < 330), GOLD, 1.1); [n.ring(z, .9, c, 6, off=.6) for z, c in ((338, (1, .25, .1)), (343, (1, .25, .1)), (348, (1, .6, .1)), (353, (1, .6, .1)))]; n.glow(n.z > 330, GOLD, .8)
@night('hk_the_henderson', 'soft white crown and lobby', ['#fff4e2'])
def _(n): n.cut(14, n.top-14); n.glow(n.wall & (n.z > n.top-14), W50, .8); n.glow(n.wall & (n.z < 14), W30, .5)
@night('hk_hkcec', 'roof edge and glowing harbour hall', ['#ffd9a8'])
def _(n): k = n.wall & (n.y > np.percentile(n.y, 55)) & (n.z < 45); n.glow(k & ((n.m == 1) | (n.c.mean(1) < 150)), W30, .16)
for s_, z_ in (('hk_star_ferry_central', 40), ('hk_city_hall', 25), ('hk_cfa', 45), ('hk_clock_tower', 50), ('hk_cultural_centre', 40), ('hk_peninsula', 45), ('hk_hku_main', 40), ('hk_star_ferry_tst', 30), ('hk_wong_tai_sin', 25), ('hk_big_buddha', 40), ('hk_disney_castle', 60), ('mo_penha', 26), ('mo_ruins_st_pauls', 34)):
    night(s_, 'warm floodlight', ['#ffc58a'])(lambda n, z=z_: n.flood(n.wall, W30, .32, 0, z))
night('hk_ifc_mall', 'lit terraces and interior', ['#ffe3bd'])(lambda n: (n.cut(12, 26), n.glow(n.wall & (n.z > 12) & (n.z < 26), W40, .25)))
night('hk_central_piers', 'lit pier halls', ['#ffe3bd'])(lambda n: (n.cut(8), n.glow(n.wall & (n.z < 8), W30, .3)))
night('hk_hopewell_centre', 'ring light at the crown', ['#ffffff'])(lambda n: [n.ring(z, .6, W50, 5, off=.5) for z in (204, 209)])
def wheel(n):
    k = n.z > n.top-20; u = np.linalg.svd(np.c_[n.x[k]-n.x[k].mean(), n.y[k]-n.y[k].mean()], full_matrices=False)[2]; a, b = (np.c_[n.x-n.x[k].mean(), n.y-n.y[k].mean()]@u.T).T; n.glow((abs(b) < 3.5) & (np.hypot(a, n.z-(n.top-30.5)) > 26.5) & (n.z > 3), (.5, .75, 1), 1.6)
night('hk_observation_wheel', 'LED rims', ['#ffffff', '#5aa8ff'])(wheel)
night('hk_m_plus', 'LED media wall in the harbour facade, abstract white pattern', ['#ffffff'], 'M+ facade: LED system in the horizontal louvres', 1)(lambda n: (n.cut(*np.arange(30, 95, 6)), n.glow(n.wall & (n.n[:, 1] < -.6) & (n.z > 30), W50, (.12+.16*(np.sin(np.floor(n.z[n.wall & (n.n[:, 1] < -.6) & (n.z > 30)]/6)*2.4)*.5+.5))[:, None])))
night('hk_k11_musea', 'LED lines along terraces', ['#ffd9a8'])(lambda n: [n.ring(z, .4, W30, 3) for z in (20, 36)])
night('hk_nina_tower', 'white crowns', ['#ffffff'])(lambda n: (n.cut(n.top-22), n.glow(n.z > n.top-22, W50, 1.)))
night('hk_masterpiece', 'crown', ['#ffffff'])(lambda n: (n.cut(n.top-14), n.glow(n.wall & (n.z > n.top-14), W50, .9)))
night('hk_one_peking', 'sail tip', ['#ffffff'])(lambda n: (n.cut(n.top-14), n.glow(n.wall & (n.z > n.top-14), COOL, .8)))
night('hk_kai_tak_stadium', 'LED skin glow', ['#e8f0ff'])(lambda n: n.glow(n.wall & (n.z > 8), COOL, .25))
for s_ in ('hk_lighthouse_cape_daguilar', 'hk_lighthouse_green_island', 'hk_lighthouse_waglan', 'mo_guia'): night(s_, 'lantern', ['#ffffff'])(lambda n: (n.glow(n.m == 3, W50, 20), n.flood((n.m != 3) & n.wall, W30, .28)))
DECK = dict(hk_tsing_ma_bridge=86, hk_kap_shui_mun_bridge=66, hk_ting_kau_bridge=88, hk_stonecutters_bridge=96)
def cables(n):
    z = next((v for k, v in DECK.items() if k in n.p), -99); n.flood((n.m != 3) & ~(abs(n.n[:, 2]) > .9) & ((n.z > z) | ((n.m == 2) & (n.d['ti'] < 0) if z > 0 else False)), W50, .33)
for s_ in ('hk_tsing_ma_bridge', 'hk_ting_kau_bridge', 'hk_kap_shui_mun_bridge', 'hk_stonecutters_bridge', 'mo_sai_van_bridge', 'mo_friendship_bridge', 'mo_macau_bridge'): night(s_, 'towers and cables floodlit', ['#fff4e2'])(cables)
night('hk_one_island_east', 'white crown edge', ['#ffffff'])(lambda n: [n.ring(z, .5, W50, 4) for z in (n.top-22, n.top-17)])
night('hk_peak_tower', 'lit viewing terrace and floors', ['#ffe3bd'])(lambda n: (n.cut(.35*n.top), n.glow(n.wall & (n.z > .35*n.top), W40, .22)))
night('hk_two_taikoo_place', 'crown edge', ['#ffffff'])(lambda n: n.ring(n.top-10, .4, W50, 4))
night('hk_exchange_square', 'warm podium', ['#ffe3bd'])(lambda n: (n.cut(12), n.glow(n.wall & (n.z < 12), W40, .22)))
night('hk_xiqu_centre', 'warm light behind the curtain facade', ['#ffd9a8'])(lambda n: (n.cut(28), n.glow(n.wall & (n.z < 28), W40, .13)))
night('hk_palace_museum', 'warm floodlight', ['#ffd9a8'])(lambda n: n.flood(n.wall, W40, .32, 0, 45))
night('hk_standard_chartered', 'crown', ['#ffffff'])(lambda n: (n.cut(n.top-12), n.glow(n.wall & (n.z > n.top-12), W50, .7)))
night('hk_space_museum', 'floodlit dome', ['#ffffff'])(lambda n: n.flood(n.z > 4, W50, .28))
def tsing_ma(n):
    cables(n); t = n.d['v'][n.d['f']]; r = np.ptp(t, axis=1); k = (n.m == 2) & (n.d['ti'] < 0) & (np.hypot(r[:, 0], r[:, 1]) > 15) & (r[:, 2] < 45); P = np.unique(np.round(np.c_[n.x[k], n.y[k], n.z[k]]/9), axis=0)*9; Q = []
    for p in P[np.argsort(P[:, 0])]:                                 # single white lamps along the main cables
        if all(np.hypot(*(p-q)[:2]) > 28 for q in Q): Q.append(p)
    for x, y, z in Q: a = len(n.L.F); n.L.box(x, y, .8, .8, z+.4, z+1.2, '#eceeee', 3); n.le.append((sum(len(q) for q in n.L.F[a:]), np.array(W50)*8))
night('hk_tsing_ma_bridge', 'towers floodlit, white lamps along the main cables', ['#fff4e2'])(tsing_ma)
# ---- Macau
def gl(n):
    dome = (n.m == 1) & (n.z < 54) & (np.hypot(n.x-n.x[(n.m == 1) & (n.z < 54)].mean(), n.y-n.y[(n.m == 1) & (n.z < 54)].mean()) < 60) & (n.A > 2); n.glow(dome, GOLD, (.6+4*(n.c[dome].mean(1)/255)**2)[:, None]); n.glow((n.m == 2) & (n.z > 100), GOLD, .55); n.glow(n.like('#ffe19a', 14), GOLD, 5); n.glow((n.m == 0) & (n.z > 20) & (n.z < 222) & n.like('#e0b04a', 30), GOLD, .5); n.glow(n.z > 240, GOLD, 2.5)
night('mo_grand_lisboa', 'gold LED dome and feather crown', ['#ffcf6a'], 'ledsmagazine.com 16700431 (LED facade)', 1)(gl)
night('mo_hotel_lisboa', 'neon ribs', ['#ffb45a'])(lambda n: (n.glow(n.like('#f0c860') | n.like('#ffd977'), W27, 6), n.glow(n.like('#c9852c', 12), GOLD, .8), n.flood(n.wall & n.like('#f4efe2', 16), W27, .5)))
for s_ in ('mo_wynn_macau', 'mo_wynn_palace'): night(s_, 'warm floor lines and crown', ['#ffc36b'])(lambda n: (n.glow((n.m == 0) & n.wall & (n.z > 15) & (n.z < n.top-14) & (n.c[:, 0] > 200), W27, .35), n.glow(n.wall & (n.z > n.top-13), W27, 1)))
night('mo_mgm_macau', 'three wave tiers with light edges', ['#ffd27a', '#e9eef2', '#f0b08a'], 'livedesignonline: MGM Macau', 1)(lambda n: [n.glow(n.wall & (n.m == 1) & (n.z > a) & (n.z < b), c, .4) for a, b, c in ((18, 62, GOLD), (62, 106, COOL), (106, 150, (1, .55, .32)))]+[n.glow(n.wall & (abs(n.z-z) < 1.4) & (n.m == 2), W40, 1.6) for z in (61, 105, 149)])
night('mo_mgm_cotai', 'lit seams between the boxes', ['#ffd9a8'])(lambda n: n.glow((n.m == 2) & n.wall & (n.z > 27) & (n.A < 40), W30, 1))
night('mo_galaxy', 'gold bands, white cupolas', ['#ffcf6a', '#ffffff'])(lambda n: (n.glow((n.m == 0) & n.wall & (n.z < n.top-40), W30, .22), n.glow((n.m == 2) & (n.c[:, 0] > 190) & (n.c[:, 2] < 130), GOLD, 1.5), n.glow(n.like('#fdf8ea', 8), W50, 1.5)))
night('mo_city_of_dreams', 'white floodlit exoskeleton', ['#ffffff'], 'arc-magazine.com 11881', 1)(lambda n: n.glow(n.like('#eef1f2', 8) & (n.m == 2), W50, .45))
night('mo_studio_city', 'Golden Reel rim', ['#ffcf6a'])(lambda n: (n.glow(n.like('#d9a93f', 8), GOLD, 3), n.glow(n.like('#f0cf78', 8), GOLD, .8), n.flood((n.m == 0) & n.wall, W30, .3)))
night('mo_parisian', 'golden lattice tower, floodlit hotel', ['#ffc36b'])(lambda n: (n.glow((n.m == 2) & (n.like('#8f7a55', 14) | n.like('#b39a6c', 14) | n.like('#c0a878', 14)), GOLD, 1.2), n.flood((n.m == 0) & n.wall, W30, .3)))
night('mo_venetian', 'floodlit stone', ['#ffc58a'])(lambda n: n.flood(n.wall & (n.m == 0), W30, .3))
night('mo_londoner', 'floodlit clock tower', ['#ffc58a', '#fff6dc'])(lambda n: (n.glow(n.m == 3, W50, 3), n.flood(n.wall & (n.m == 0), W30, .35)))
night('mo_grand_lisboa_palace', 'warm floodlight, gilded domes', ['#ffc58a'])(lambda n: (n.flood(n.wall & (n.m == 0), W30, .3), n.glow(n.like('#d9ab4a', 8) & (n.m == 2), GOLD, 1)))
night('mo_macau_tower', 'pod ring and mast', ['#ffffff', '#ff5a4a'])(lambda n: ([n.ring(z, .5, W50, 5) for z in (217, 223.5)], n.glow((n.z > 281) & n.wall, (1, .5, .4), 1), n.flood(n.wall & (n.z < 200), W40, .22, 0, 200)))
night('mo_kun_iam', 'warm floodlight', ['#ffc58a'])(lambda n: n.flood(n.wall, W30, .35))
night('mo_sands', 'gold facade light', ['#ffcf6a'])(lambda n: n.glow((n.m != 1) & n.wall & (n.c[:, 0] > 200), GOLD, .4))
def run(rx='.'):
    rx = re.compile(rx); J = {j['slug']: j for j in json.load(open(IDX))}; E = []
    for s, (fn, desc, pal, src, q) in R.items():
        if s not in J or not rx.search(s) or not os.path.exists(OUT+s+'.npz'): continue
        try: n = N(s); fn(n); t = n.save()
        except Exception as x: import traceback; print('FAIL', s, traceback.format_exc(limit=-2)[-300:]); continue
        e = J[s]; e['night'] = dict(mode='static', palette=pal, description=desc, sources=src, q=q); e['tris'] = t; E.append(e); print(f'{s:28s} lit faces {(n.e.max(1) > 0).sum():7d} lines {sum(a for a, _ in n.le):6d}', flush=True)
    index_update(E)
if __name__ == '__main__': run(sys.argv[1] if len(sys.argv) > 1 else '.')
