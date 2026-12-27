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
    U, V = np.array([.9649, -.2627]), np.array([.2627, .9649])             # along the two long fronts, out of them
    for i, (z, vn, vs) in enumerate(((42.1, 27.25, -27.3), (77.2, 27.25, -27.3), (108.4, 27.2, -27.25), (135.7, 27.2, -11.15), (159.3, 11.45, -11.55))):     # lower chords of the five hanger trusses in the model: one straight piece per front, on the steel
        for v in (vn, vs): n.line([[*(U*a+V*v), z] for a in (-30.4, 30.4)], .5 if i < 4 else .8, W50 if i % 2 else RED, 4)
@night('hk_sogo', 'plain walls in the stray light of the shopping street, weaker towards the top', ['#ffe9cf'], 'by rule', 3)
def _(n): n.cut(20, 35, 50, 65, 80); k = n.wall & (n.z > 4); n.glow(k, W40, (.012+.034*np.exp(-np.maximum(n.z[k]-8, 0)/34))[:, None])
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
for s_, z_ in (('hk_star_ferry_central', 40), ('hk_city_hall', 25), ('hk_cfa', 45), ('hk_clock_tower', 50), ('hk_cultural_centre', 40), ('hk_peninsula', 45), ('hk_hku_main', 40), ('hk_star_ferry_tst', 30), ('hk_wong_tai_sin', 25), ('hk_big_buddha', 40), ('hk_disney_castle', 60)):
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
for s_ in ('hk_lighthouse_cape_daguilar', 'hk_lighthouse_green_island', 'hk_lighthouse_waglan'): night(s_, 'lantern', ['#ffffff'])(lambda n: (n.glow(n.m == 3, W50, 20), n.flood((n.m != 3) & n.wall, W30, .28)))
DECK = dict(hk_tsing_ma_bridge=86, hk_kap_shui_mun_bridge=66, hk_ting_kau_bridge=88, hk_stonecutters_bridge=96)
def cables(n):
    z = next((v for k, v in DECK.items() if k in n.p), -99); n.flood((n.m != 3) & ~(abs(n.n[:, 2]) > .9) & ((n.z > z) | ((n.m == 2) & (n.d['ti'] < 0) if z > 0 else False)), W50, .33)
for s_ in ('hk_tsing_ma_bridge', 'hk_ting_kau_bridge', 'hk_kap_shui_mun_bridge', 'hk_stonecutters_bridge'): night(s_, 'towers and cables floodlit', ['#fff4e2'])(cables)
night('hk_one_island_east', 'white crown edge', ['#ffffff'])(lambda n: [n.ring(z, .5, W50, 4) for z in (n.top-22, n.top-17)])
night('hk_peak_tower', 'lit viewing terrace and floors', ['#ffe3bd'])(lambda n: (n.cut(.35*n.top), n.glow(n.wall & (n.z > .35*n.top), W40, .22)))
night('hk_two_taikoo_place', 'crown edge', ['#ffffff'])(lambda n: n.ring(n.top-10, .4, W50, 4))
night('hk_exchange_square', 'warm podium', ['#ffe3bd'])(lambda n: (n.cut(12), n.glow(n.wall & (n.z < 12), W40, .22)))
night('hk_xiqu_centre', 'warm light behind the curtain facade', ['#ffd9a8'])(lambda n: (n.cut(28), n.glow(n.wall & (n.z < 28), W40, .13)))
night('hk_palace_museum', 'warm floodlight', ['#ffd9a8'])(lambda n: n.flood(n.wall, W40, .32, 0, 45))
night('hk_standard_chartered', 'crown', ['#ffffff'])(lambda n: (n.cut(n.top-12), n.glow(n.wall & (n.z > n.top-12), W50, .7)))
night('hk_space_museum', 'floodlit dome', ['#ffffff'])(lambda n: n.flood(n.z > 4, W50, .28))
# ---- Macau: the brightest place of the delta. Main fronts .8-1.5 of a lit office window, entrances and podium edges 1.5-3 on small areas, crowns, domes and LED skins 2-4; warm gold base, real accents
S_ = ' (read as search summary)'
AMB, ROSE, WW, CW, GOL = (1, .56, .17), (1, .56, .34), (1, .74, .46), (.86, .93, 1), (1, .63, .19)
SL = lambda n: abs(n.n[:, 2]) < .95                          # not the flat roofs
def stone(n, lev=.62, col=W30, sel=None):                    # floodlit stone: every colour of the wall keeps its own tone
    k = n.wall & (n.m == 0); n.flood(k if sel is None else k & sel, col, lev)
def foot(n, k, col, lev, z0, z1, end=.35):                   # lamps at the foot of a front, fading upwards in steps of 6 m
    f = np.clip((np.floor(n.z[k]/6)*6-z0)/max(z1-z0, 1), 0, 1); n.glow(k, col, (lev*(1-(1-end)*f))[:, None])
def media(n, k, cols, lev, sx=26, sz=17, seed=0):            # LED skin: abstract colour fields over the front, cell by cell
    a = n.x*.8+n.y*.6; u = .5+.5*np.sin(a/sx+1.7*np.sin(n.z/sz+seed)+seed); w = .5+.5*np.sin(n.z/sz*1.3-a/sx*.6+seed*2); C = np.array(cols, float); i = np.clip(u[k]*(len(C)-1), 0, len(C)-1-1e-6); j = i.astype(int); t = (i-j)[:, None]; n.glow(k, (1, 1, 1), (C[j]*(1-t)+C[j+1]*t)*(lev*(.35+.65*w[k]))[:, None])
def gl(n):
    g = (n.m == 1) & (n.z < 54); r = np.hypot(n.x-n.x[g].mean(), n.y-n.y[g].mean()); dome = g & (r < 44) & ((n.A > 2) | (r < 14)); n.flood(n.wall & n.like('#b08a4a', 4), W30, 1.3); n.glow(dome, GOL, (.35+6*(n.c[dome].mean(1)/255)**3.2)[:, None]); base = g & ~dome & n.wall; media(n, base, [GOL, AMB, (1, .85, .5), GOL], 1.5, 14, 7); n.glow(n.wall & n.like('#e8c476', 6), GOL, 1.1)
    n.glow((n.m == 2) & (n.z > 100), GOL, (.55+.6*np.clip(1-((n.z[(n.m == 2) & (n.z > 100)]-100) % 78)/78, 0, 1))[:, None]); n.glow(n.like('#ffe19a', 14), GOL, 5); foot(n, n.wall & (n.z > 30) & (n.z < 222) & (n.like('#efc96a', 6) | n.like('#e0b04a', 6)), GOL, 2., 30, 222, .6); n.glow((n.m == 2) & (n.z > 240), GOL, 3.)
night('mo_grand_lisboa', 'LED skin on dome and base in gold, thin gold lines up the shaft, floodlit petals', ['#ffcf6a'], 'ledsmagazine.com 16700431; livedesignonline.com: 59,000 LED elements on the podium; Media Architecture Biennale 174'+S_, 1)(gl)
night('mo_hotel_lisboa', 'neon ribs of the drum, white bands of the wings', ['#ffb45a', '#ffe2b0'])(lambda n: (n.glow(n.like('#f0c860') | n.like('#ffd977'), W27, 6), n.glow(n.like('#c9852c', 12), GOL, 1.2), n.glow(n.wall & n.like('#f4efe2', 16), WW, 1.35), foot(n, n.wall & (n.like('#e3b24c', 6) | n.like('#e9c67a', 6)), AMB, .85, 0, 77), n.glow(n.wall & n.like('#d9c9a0', 6), W30, .8)))
def wynn(n):
    cr = n.like('#ead9b8', 6) | n.like('#efdcb6', 6); t = float(n.z[cr].max()); n.glow(cr & n.wall & (n.z > 24), W30, 1.05); n.glow(n.like('#9b6a3f', 6) | n.like('#c99c63', 6), AMB, .8); n.glow((n.m == 1) & n.wall & (n.z > 24), AMB, .15)      # bronze glass between lit floor lines
    n.glow(n.wall & (n.like('#f6ead0', 6) | n.like('#f0e3c6', 6)), WW, 1.05); n.glow(n.wall & n.like('#f1e2c2', 6), WW, 1.3); n.glow(cr & n.wall & (n.z > t-6), WW, 1.15); n.flood(n.wall & (n.like('#d8c39a', 6) | n.like('#e6d6b2', 6) | n.like('#caa873', 6)), W30, .75); n.glow(n.like('#caa24f', 8) | n.like('#e8d3a2', 6), GOL, 2.2); n.glow(n.like('#e9dfc8', 6), WW, 1.4); n.glow((n.like('#e8f5f8', 4) | n.like('#dff0f4', 4)) & (n.m == 3), (1, .78, .50), 9)
for s_ in ('mo_wynn_macau', 'mo_wynn_palace'): night(s_, 'bronze glass between warm floor lines, bright roof band, lit fountains', ['#ffc36b', '#ffe0b4'])(wynn)
def mgm(n):
    for a, b, c, e in ((18, 62, GOL, (1, .78, .40)), (62, 106, (.80, .90, 1), (.92, .96, 1)), (106, 151, ROSE, (1, .68, .50))):
        k = n.wall & (n.z > a) & (n.z < b); q = k & (n.m == 1) & (n.z > 24); foot(n, q, c, .85, a, b, .55); n.glow(k & (n.m == 2) & (n.z > a+3) & (n.z < b-1.7), e, 1.0); n.glow((k & (n.z > b-1.7) & (n.m == 2)) | ((n.z > b-1.7) & (n.z < b+.1) & (n.m == 0) & SL(n)), e, 3)
    n.glow(n.wall & n.like('#e2d3b4', 6), W30, 1.0); n.glow(n.wall & n.like('#6f7f86', 6) & (n.z < 20.5), WW, .45); n.glow(n.like('#f1ead8', 4), WW, 2.); n.glow(n.like('#9fc6d2', 6) & (n.m == 1), WW, .6)
night('mo_mgm_macau', 'three wave tiers in gold, platinum and rose gold with light edges', ['#ffd27a', '#e9eef2', '#f0b08a'], 'livedesignonline.com, chauvetprofessional.com: MGM Macau'+S_, 1)(mgm)
def mgmc(n):
    for g, e, c, l in (('#b8862f', '#f1d083', GOL, 1.), ('#7c5a35', '#d8b27a', AMB, .8), ('#8f9aa0', '#e6e9ea', (.95, .95, 1), .8), ('#a36a3c', '#eab98a', ROSE, .9), ('#5f6c74', '#c6ced2', (.80, .88, 1), .65)):      # boxes glow in the colour of their metal, seams between them brighter
        E_ = n.like(e, 2) & (n.m == 2); n.glow(n.like(g, 2) & (n.m == 1), c, .42*l); n.glow(E_ & n.wall, c, 1.05*l); n.glow(E_ & (abs(n.n[:, 2]) > .5), c, 1.5*l); n.glow(E_ & n.wall & (np.abs(((n.z-24) % 18.5)-18.1) < .6), c, 2.4*l)
    n.glow(n.like('#d9b36a', 6), GOL, 1.9); n.flood(n.wall & n.like('#8f7a5a', 6), W30, 1.6)
night('mo_mgm_cotai', 'boxes glowing in gold, silver and copper, bright seams between them', ['#ffd27a', '#e9eef2', '#f0b08a'], 'architectmagazine.com, acclaimlighting.com: metal finishes in silver, gold and copper made to glow, about 60,000 LED fixtures'+S_, 1)(mgmc)
def galaxy(n):
    stone(n, .62, W30, n.like('#e6d3a8', 4) & (n.z < 24)); n.glow(n.wall & n.like('#f7ecd0', 4) & (n.z < 26), WW, 1.05)
    n.glow((n.m == 0) & n.wall & n.like('#fbf6e8', 8) & (n.z < n.top-40), (1, .76, .44), .95); n.glow(n.like('#e5c77a', 8), GOL, 1.7); foot(n, (n.m == 1) & n.wall, AMB, .2, 0, 186); n.glow((n.m == 2) & (n.c[:, 0] > 190) & (n.c[:, 2] < 130) & ~n.like('#e5c77a', 8), GOL, 2.6); n.glow(n.like('#fdf8ea', 4), W50, 2.)
    for h in (115.2, 186): n.glow(n.wall & (n.m == 0) & (n.z > h) & (n.z < h+3), WW, 1.2)
night('mo_galaxy', 'gold floodlit front, white and gold cupolas', ['#ffcf6a', '#ffffff'], 'arc-magazine.com 11888: crests and top features lit, sodium tone of the lower front matched with LED'+S_, 1)(galaxy)
def cod(n):
    la = n.like('#eef1f2', 6) & (n.m == 2); n.glow(la, W50, (1.5+1.3*(n.z[la] > 150))[:, None]); n.glow((n.m == 1) & n.wall & n.like('#a8b2b8', 3), WW, .28)
    for sp, c, l in (('#c9d2d6', (.72, .86, 1), .95), ('#9fb0bb', (.62, .80, 1), .95), ('#d5dadb', (.95, .95, 1), .85)): foot(n, n.like(sp, 3) & n.wall & (n.z > 33), c, l, 33, 139, 1.25); n.glow(n.like(sp, 3) & (n.z > 124) & (n.n[:, 2] > .5), c, .7)
    n.glow(n.like('#e2e8ea', 3), (.85, .93, 1), 1.3); k = n.wall & (n.z < 33) & n.like('#6d7f8b', 3); w = np.sin((n.x*.8+n.y*.6)/11) > 0; n.glow(k & w, W30, 1.15); n.glow(k & ~w, CW, .95); n.glow(n.wall & (n.z < 35) & n.like('#c5ccd0', 3), W50, 1.0); n.flood(n.wall & n.like('#a9b3b8', 3), WW, .45); n.glow(n.like('#f4ecda', 3), W30, 1.5); n.glow(n.like('#eef2f6', 3) & (n.m == 0) & (n.z < 21), CW, 1.05); n.glow(n.wall & n.like('#f7f8f6', 3) & (n.z < 21), W50, 2.4)      # light boxes of the curving colonnade
night('mo_city_of_dreams', 'white lattice of Morpheus, pixel lines on the towers, light boxes in very warm and cool white along the front', ['#ffffff', '#ffc58a', '#b8dcff'], 'arc-magazine.com 11881, illuminationphysics.com (light boxes, very warm and cool white), lumascape.com (3,000 RGBW fixtures on Morpheus), standardvision.com (pixel lights on the towers)'+S_, 1)(cod)
def studio(n):
    ST, S2 = n.like('#d8c29a', 4), n.like('#efe0bf', 4); hi = n.wall & (n.z > 28); foot(n, hi & (ST | S2) & (n.z < 145), (1, .66, .24), 1.05, 28, 145, .7); n.glow(n.wall & (ST | S2) & (n.z > 145), GOL, 2.3); n.glow((n.m == 1) & hi & n.like('#6e5a44', 4), AMB, .22); n.flood(n.wall & n.like('#cdb68c', 4), WW, .85); n.glow(S2 & n.wall & (n.z < 28.5), WW, 1.2)
    n.glow(n.like('#d9a93f', 4), GOL, 4.); n.glow(n.like('#f0cf78', 4) | n.like('#b98a2f', 4), GOL, 2.4); n.glow(n.like('#6b4a2a', 4), W50, 3.); n.glow(n.like('#b9c4cb', 4) & n.wall, (.80, .88, 1), .55); n.glow(n.like('#dfe5e8', 4), (1, .86, .62), .9); n.glow(n.like('#c9d2d6', 4) & n.wall, WW, 1.1)
night('mo_studio_city', 'golden figure of eight, uplit stone towers with bright turrets, warm white podium', ['#ffcf6a', '#fff0d8'], 'illuminationphysics.com, arc-magazine.com 10472: podium in warm white, towers uplit with an amber channel for true gold, turrets picked out'+S_, 1)(studio)
def paris(n):
    k = n.like('#8f7a55', 14) | n.like('#b39a6c', 14) | n.like('#c0a878', 14); n.glow(k & (n.m == 2) & ~n.like('#b39a6c', 8), GOL, 1.65); n.glow(n.like('#b39a6c', 8), AMB, .5); n.glow(n.wall & n.like('#c9b283', 6), GOL, 3); n.glow(n.wall & n.like('#a48c60', 6), GOL, 1.2); stone(n, .72, W30, n.like('#ead9b4', 6)); n.glow(n.wall & n.like('#f6ebd2', 6), WW, 1.05); n.flood(n.like('#5b6772', 6) & SL(n), W50, .7); n.flood(n.like('#cfc3a8', 6), W30, .8)
night('mo_parisian', 'golden lattice tower, floodlit hotel with light cornices', ['#ffc36b', '#ffe0b4'], 'press on the tower light show: more than 6,600 lamps'+S_, 1)(paris)
def venice(n):
    stone(n, .72, W30, ~n.like('#b5654a', 40) & ~n.like('#4f8a78', 20)); n.glow(n.wall & n.like('#fbf4e2', 4), WW, 1.05); n.glow(n.like('#b98a4c', 6), GOL, 1.4); n.glow(n.like('#e8c066', 6) | n.like('#f0c95c', 6), GOL, 3); n.flood(n.wall & (n.like('#b5654a', 8) | n.like('#8d4a36', 8)), WW, .75); n.glow(n.wall & n.like('#f3ead6', 4), WW, 1.7); n.flood(n.like('#4f8a78', 6), WW, 1.); n.glow(n.like('#4a4038', 4) & (n.z > 60), W30, 1.6); n.glow(n.like('#5b4c40', 4) | n.like('#6a5a4c', 4), W30, .9); n.glow(n.like('#fffaf0', 4), WW, 1.7)
night('mo_venetian', 'floodlit stone front with light cornices, campanile with bright belfry', ['#ffc58a', '#ffe0b4'])(venice)
def london(n):
    n.glow(n.m == 3, W50, 3.4); n.flood(n.wall & (n.m == 0) & (n.like('#d9bf8c', 10) | n.like('#f2d59c', 10) | n.like('#e8cc96', 14)), (1, .66, .30), .95); n.glow(n.like('#c9a24a', 4), GOL, 2.4); n.flood(n.wall & n.like('#56636a', 6), WW, 1.2); n.glow(n.like('#f0c95c', 4), GOL, 3)
    n.flood(n.wall & (n.like('#cbb891', 5) | n.like('#b99c69', 5)), W30, .78); n.glow(n.wall & n.like('#e6d8b6', 5), WW, 1.05); foot(n, n.like('#cfd9de', 4) & (n.z > 33), WW, .75, 33, 160, 1.1); n.glow(n.wall & n.like('#a9bac4', 4) & (n.z > 146), WW, 1.1); n.glow(n.wall & n.like('#a9bac4', 4) & (n.z <= 146), WW, .22); n.glow(n.like('#b9c6cd', 4) & n.wall, WW, 1.1)
night('mo_londoner', 'floodlit clock tower with white dials, warm podium front, hotel towers with lit fins and crown', ['#ffc58a', '#fff6dc'], 'ligman.com: facade luminaires and ground uplights for the columns and lower front (2023)'+S_)(london)
night('mo_grand_lisboa_palace', 'floodlit palace front with light cornices, gilded domes', ['#ffc58a', '#ffcf6a'])(lambda n: (stone(n, .70, W30, ~n.like('#5f7680', 6)), n.glow(n.wall & n.like('#fffaf0', 4), WW, 1.05), n.glow(n.like('#d9ab4a', 8) & (n.m == 2), GOL, 2.2), n.flood(n.like('#5f7680', 6) & SL(n), W50, .55), n.glow(n.like('#9ec3cf', 5) & (n.m == 1), WW, .6)))
def mtower(n):
    n.cut(*np.arange(18, 199, 18))
    [n.ring(z, .5, W50, 5) for z in (217, 223.5)]; n.glow((n.z > 281) & n.wall, (1, .5, .4), 1.6); foot(n, n.wall & (n.z < 200) & n.like('#d9d8d2', 2), WW, .40, 0, 200, .7); n.glow(n.wall & n.like('#bfbeb8', 4), WW, 1.2); n.glow((n.z > 217) & (n.z < 232) & n.like('#35586e', 4), WW, .9); n.flood((n.z > 196) & (n.z < 217) & n.like('#c4ccd1', 4), WW, 1.); n.flood((n.z > 231) & (n.z < 281) & n.wall, W50, .9); n.glow(n.like('#c33b2e', 4), RED, 2); n.glow(n.wall & (n.z < 26) & n.like('#d9dbd6', 2), WW, .8); n.glow(n.like('#eceeea', 4), WW, .7)
night('mo_macau_tower', 'shaft softly lit from the foot (typical, no source), bright pod rings and decks, mast white and red', ['#ffffff', '#ff5a4a'])(mtower)
night('mo_kun_iam', 'warm floodlight', ['#ffc58a'])(lambda n: (n.flood(n.wall & (n.m == 2), (1, .74, .42), 2.4), n.flood(n.wall & (n.m == 0), W30, .8)))
def sands(n):
    n.glow((n.like('#e9c678', 5) | n.like('#ecd08d', 5)) & n.wall, GOL, 1.15); n.glow(n.like('#f3dca0', 5), GOL, 1.7); foot(n, (n.m == 1) & n.wall, AMB, .26, 0, 117, .7)
    for z in (46.7, 100, 116.7): n.glow(n.wall & (n.m == 0) & (n.z > z) & (n.z < z+2.6), GOL, 1.3)
night('mo_sands', 'gold glass front with light floors and roof edges', ['#ffcf6a'])(sands)
night('mo_altira', 'cool white fins and crown', ['#dfeaff'])(lambda n: (foot(n, (n.like('#8fa3b1', 4) | n.like('#a3b1ba', 4)) & n.wall, (.80, .90, 1), .6, 0, 152, .8), n.glow(n.like('#b5c3cc', 4), (.80, .90, 1), .7), n.glow(n.wall & n.like('#cfd8dc', 4), W50, 1.3)))
night('mo_bank_of_china', 'warm uplight between the piers, bright crown', ['#ffd9a8'])(lambda n: (foot(n, n.wall & (n.like('#c9a08e', 4) | n.like('#dcb9a7', 4)) & (n.z < 150), WW, .75, 0, 150, .5), n.glow(n.wall & (n.z > 150) & (n.m != 1), WW, 1.9)))
night('mo_cultural_centre', 'soft white front', ['#fff4e2'])(lambda n: (n.glow(n.wall & n.like('#e8e8e3', 4), WW, .8), n.flood(n.wall & n.like('#cfd2cf', 4), WW, .4)))
night('mo_science_center', 'metal cone lit from the foot, warm ground floor', ['#fff4e2'])(lambda n: (n.flood(n.wall & (n.m == 2), W50, 1.0), n.glow(n.wall & n.like('#dfe2e0', 4), WW, .9)))
def star(n):
    fr = n.like('#e3e9ec', 3); media(n, (n.m == 1) & n.wall & (n.z > 34.5), [(.16, .34, 1), (.25, .75, 1), (1, .72, .30), (1, .45, .22)], 1.05, 15, 24, 1.3); n.glow(fr & n.wall & (n.z > 34), W50, .75); n.glow(fr & (n.z < 34) & n.wall, GOL, 1.5); foot(n, (n.m == 1) & n.wall & (n.z < 34), GOL, .8, 0, 34, .8); n.glow(fr & n.wall & (np.abs(n.z-34.8) < .9), GOL, 2.8)
night('mo_starworld', 'double glass skin with drifting LED colour fields in blue and gold, golden podium', ['#3f8cff', '#ffb84d'], 'macaonews.org, macaulifestyle.com: interlocking glass blocks with LED light, aurora patterns; colours typical'+S_)(star)
night('mo_larc', 'floodlit podium with lit arches, light cornices up the tower', ['#ffc58a', '#ffe0b4'])(lambda n: (stone(n, .78, W30, n.z < 52), stone(n, .42, W30, n.z >= 52), n.glow(n.like('#f0e7d2', 4), WW, 1.45), n.glow(n.wall & (n.z > 197) & (n.m == 0), WW, 1.7), n.glow(n.like('#5a5348', 4) | n.like('#6b5c44', 4), W30, .9), n.glow(n.like('#4a4036', 4), W30, 2.2)))
night('mo_four_seasons', 'floodlit stone, lit arcades and cornices', ['#ffc58a', '#ffe0b4'])(lambda n: (stone(n, .30, W30, n.z < 24.5), stone(n, .52, W30, (n.z >= 24.5) & ~n.like('#8a5f4a', 4) & ~n.like('#6b5a42', 4) & ~n.like('#6a7078', 4)), n.glow(n.wall & n.like('#f6eedb', 4), WW, 1.0), n.glow(n.like('#6b5a42', 4), W30, 2.6), n.glow(n.like('#6a7078', 4), (1, .70, .40), 2.0), n.flood(n.like('#8a5f4a', 4) & SL(n), W30, .7)))
night('mo_ruins_st_pauls', 'warm floodlight on the stone front', ['#ffc58a'])(lambda n: (n.flood(n.wall, (1, .70, .38), .95, 0, 60), n.glow(n.like('#ddcaa9', 6), (1, .72, .40), 1.1), n.flood(n.like('#cfc7b8', 4), W30, .22)))
night('mo_penha', 'warm floodlight', ['#ffc58a'])(lambda n: (n.flood(n.wall, W30, .85, 0, 40), n.glow(n.like('#5a5a56', 4), W30, .9)))
night('mo_guia', 'lantern, white tower floodlit', ['#ffffff', '#ffe0b4'])(lambda n: (n.glow(n.m == 3, W50, 20), n.flood((n.m != 3) & n.wall, WW, .62)))
def beads(n, step=10):                                      # chain of lamps along both railings
    v = n.d['v'][n.d['f'][n.wall & n.like('#dcdcd6', 4)]].astype(float); P = []
    for t in v:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p, q = t[a], t[b]; L = np.hypot(*(q-p)[:2])
            if L > 1 and abs(q[2]-p[2]) < .12*L and min(p[2], q[2]) > t[:, 2].mean(): k = max(1, int(round(L/step))); P += [p+(q-p)*(i+.5)/k for i in range(k)]
    if P:
        P = np.array(P); _, i = np.unique(np.round(P[:, :2]/step*1.4).astype(int), axis=0, return_index=True); [n.line([P[j]+[0, 0, .1], P[j]+[0, 0, .75]], .7, W30, 9) for j in i]
def bridge(col, lev, line=None):
    def f(n):
        k = (n.wall | (n.m == 2)) & (n.z > 8)
        for c, t in (('#6d6f70', 4), ('#c9c8c2', 6), ('#dcdcd6', 4), ('#d3d6d7', 4), ('#bdbcb6', 14)): k &= ~n.like(c, t)
        n.flood(k, col, lev); n.glow(n.wall & n.like('#dcdcd6', 4), W30, .4); beads(n); line and n.glow(n.like(line[0], 6), line[1], line[2])
    return f
night('mo_sai_van_bridge', 'towers and cables in warm yellow, lit parapets', ['#ffc36b'], 'Macau Daily Times 2024: steady warm yellow light on towers and sides before the colour show'+S_, 1)(bridge((1, .70, .34), 1.15, ('#e9d27a', (1, .72, .34), 1.6)))
night('mo_friendship_bridge', 'pylons and cables floodlit, lit parapets', ['#fff4e2'], 'gov.mo: decorative lighting under maintenance contract'+S_)(bridge(WW, 1.1, ('#d9d6c8', WW, 1.2)))
night('mo_macau_bridge', 'white truss floodlit, lit parapets', ['#fff4e2'], 'd5mag.com, litawards.com 4525: daily mode with basic light, colour only on holidays'+S_, 1)(bridge(W50, .72))
night('mo_nobre_de_carvalho_bridge', 'line of light along the parapets', ['#ffd9a8'], 'gov.mo: decorative lighting under maintenance contract'+S_)(lambda n: (beads(n), n.glow(n.wall & n.like('#dcdcd6', 4), W30, .7), n.flood(n.wall & n.like('#bdbcb6', 14) & (n.z > 3), W30, .35), n.glow(n.like('#e8e6de', 4) & (n.m == 0), WW, 1.6)))
def roofs(n):                                              # podium roofs: skylights with faint warm light, lamps, lit stair doors, pool decks
    for c in ('#cfd1cc', '#b8bab6', '#e2e3df', '#9ea3a2', '#d8d8d2', '#d6d4cb', '#c2c5c3', '#dcd9cf', '#c9cdcc', '#cbcac3'): n.e[n.like(c, 1) & (n.z > 20) & (n.z < 56)] = 0      # plant is not floodlit
    up = n.n[:, 2] > .5; e0 = n.e.sum(1) == 0; n.glow(e0 & n.like('#8fb0bd', 4) & (n.m == 1) & up, (1, .74, .44), .55); n.glow(n.like('#fff1d6', 2) & (n.m == 3), WW, 9); n.glow(n.like('#ffe9c2', 2), WW, 1.4); n.glow(n.like('#5fc4cc', 3) & up, (.10, .72, .78), 1.5); n.glow(n.like('#efe9dc', 3) & up, WW, .5); n.glow(n.like('#cbb894', 3) & up, (1, .64, .32), .30); n.glow(n.like('#f2efe6', 3) & (n.m == 0) & (n.z > 23) & (n.z < 32), W30, .22)
    k = np.zeros(len(n.z), bool)
    for c in ('#a9a89f', '#aeaaa0', '#a8a498', '#b9b1a0', '#c2b9a5', '#aaa496', '#b0a898', '#aca696', '#b8b09f', '#a2a5a2'): k |= n.like(c, 7)
    t = n.d['v'][n.d['f']][..., 2]; n.e[k & n.wall & (n.z > 20) & (n.z < 56) & (np.ptp(t, axis=1) < .13)] = 0      # edges of the thin roof fields stay dark
    n.glow(k & (n.n[:, 2] > .9) & (n.z < 55), W30, .022)
def rooms(n, k, p=.36):                                      # each window is one room: lit or dark, both triangles alike
    t = n.d['v'][n.d['f'][k]]; q = np.round((t.min(1)+t.max(1))*2.5).astype(np.int64); u, i = np.unique(q, axis=0, return_inverse=True); g = np.random.default_rng(5); a = g.random(len(u)); b = g.random((len(u), 1)); lit = (a < p)[:, None]
    n.e[k] = np.where(lit, (np.array((1, .66, .34))*(1-b)+np.array((1, .82, .60))*b)*(.65+.55*g.random((len(u), 1))), np.array((1, .7, .4))*.035)[i.ravel()]
def course(n, z0, H, k, edge=.62, lo=.50, up=True):         # floodlit front: bright just above each cornice, darker between, corners a little darker
    t = ((n.z-z0) % H)/H; g = lo+1.05*np.exp(-3.4*t)+(.22*np.exp(-(1-t)*14) if up else 0); a = np.round(np.degrees(np.arctan2(n.n[:, 1], n.n[:, 0]))/6).astype(int); s_ = -n.x*n.n[:, 1]+n.y*n.n[:, 0]; o = np.round((n.x*n.n[:, 0]+n.y*n.n[:, 1])/3).astype(int); c = np.ones(len(t)); I = np.nonzero(k)[0]; j = np.lexsort((s_[I], o[I], a[I])); I = I[j]
    cut = np.nonzero((np.diff(a[I]) != 0) | (np.diff(o[I]) != 0) | (np.diff(s_[I]) > 12))[0]+1
    for q in np.split(I, cut):
        if len(q) and np.ptp(s_[q]) > 14: d = np.minimum(s_[q]-s_[q].min(), s_[q].max()-s_[q]); c[q] = edge+(1-edge)*np.clip((d+1.5)/9, 0, 1)
    n.e[k] = np.minimum(n.e[k]*(g*c)[k][:, None], np.maximum(1.05, n.e[k]))
ROOFS = ['mo_'+k for k in 'wynn_macau wynn_palace mgm_macau mgm_cotai galaxy city_of_dreams studio_city venetian parisian londoner grand_lisboa_palace sands starworld larc four_seasons grand_lisboa hotel_lisboa bank_of_china'.split()]      # models with roof content
CO = dict(mo_venetian=(12, 20.33, 137), mo_parisian=(6, 32.5, 138), mo_grand_lisboa_palace=(36, 25.3, 126))      # storey zones between two cornices
for s_ in [k for k in R if k.startswith('mo_') and 'bridge' not in k]:
    def post(fn, s_=s_):
        def f(n):
            c = CO.get(s_); z0, H, z1 = c or (0, 1e3, 0)
            if c: n.cut(*[z0+H*(i+t) for i in range(int((z1-z0)/H)+1) for t in (0, .06, .15, .28, .5) if z0+H*(i+t) < z1])
            fn(n); lum = n.e@np.array([.2126, .7152, .0722])
            if c: st = n.wall & (n.m == 0) & (lum > 0) & (lum < 1.1) & (n.z > z0) & (n.z < z1); course(n, z0, H, st); rooms(n, n.wall & (n.m == 1) & (n.z > z0) & (n.z < z1))
            if s_ in ('mo_venetian', 'mo_parisian', 'mo_galaxy', 'mo_londoner', 'mo_grand_lisboa_palace', 'mo_city_of_dreams'): t = n.wall & (n.m == 1) & (n.z < 33) & (n.like('#7f7a6c', 3) | n.like('#6d7f8b', 3) | n.like('#6a6a66', 3) | n.like('#8a8f92', 3)); t.any() and rooms(n, t, .55)
            if s_ in ('mo_four_seasons', 'mo_larc'): rooms(n, n.wall & (n.m == 1) & (n.z > 26))
            if s_ in ('mo_wynn_palace', 'mo_wynn_macau', 'mo_galaxy', 'mo_londoner', 'mo_sands', 'mo_altira', 'mo_four_seasons', 'mo_larc'):      # glass towers: light rises from the foot and falls from the crown
                h = max(n.top-(28 if s_ == 'mo_galaxy' else 10), 60); z = np.clip(n.z, 0, h); k = n.wall & (lum > 0) & (lum < 1.35) & (n.z > 33); course(n, 0, 1e4, k, .66, 0, False); g = (.62+.75*np.exp(-(z-20).clip(0)/26)+.42*np.exp(-(h-z)/16)+.10*np.sin(z/3.6*2.4))/1.05; n.e[k] *= g[k][:, None]
            if s_ in ROOFS: roofs(n)
        return f
    R[s_] = (post(R[s_][0]),)+tuple(R[s_][1:])
# ---- Zhuhai: written into index_gz.json (run as `night.py --gz`)
G = {}
def shells(n):
    k = n.wall & (n.m == 2); w = .5+.5*np.sin(n.z/16+(n.x+n.y)/45); n.glow(k, (1, 1, 1), (np.array(W50)*(1-w[k, None])+np.array(CW)*w[k, None])*(.62+.5*np.clip(1-n.z[k, None]/95, 0, 1))); n.glow(n.wall & (n.m == 1) & (n.z > 1), (1, .84, .62), .30); n.glow(n.like('#cfcabd', 4), WW, .8)
G['zh_opera_house'] = (shells, 'all shell faces glow softly white behind the perforated metal, warm hall between them', ['#fff4e2', '#dbedff'], 'osram.cz: LED facade behind perforated aluminium, full surface of all four faces glows'+S_, 1)
def hqifc(n):
    f, h = n.wall & n.like('#dfe9eb', 6), n.wall & n.like('#bcd0d5', 6); lo = n.z < 66; W_ = (.84, .92, 1)
    n.glow(f & lo, (1, .66, .32), 1.5); n.glow(h & lo, (1, .66, .32), .4); foot(n, f & ~lo, W_, 1.1, 66, 312, 1.4); n.glow(h & ~lo & (n.z < 306), W_, .22); n.glow(n.wall & (n.z >= 306), W_, .85)
G['zh_hengqin_ifc'] = (hqifc, 'light strips along the rising lines, warm at the foot, cool white above, crown lit', ['#ffb066', '#dbebff'], 'suntechleds.com: static strip lights on both sides of the vertical structure, orange-yellow at the foot, white and blue above; design BIAD Lighting (Skyscraper Center)'+S_, 2)
def crossbay(n):                                            # both arches and the pier heads washed in colour from the deck, blue in the west to violet in the east
    k = n.like('#eef0ee', 4); u = np.clip((n.x-226)/195, 0, 1)[:, None]; col = np.array([.16, .34, 1.])*(1-u)+np.array([.66, .16, 1.])*u; dz = np.clip((n.z-20)/40, 0, 1)[:, None]; n.e[k] = np.maximum(n.e[k], (col*(.95-.35*dz))[k]); n.glow(n.wall & n.like('#dcdcd6', 4), W30, .4); beads(n, 25)
night('hk_cross_bay_bridge', 'arches and main piers floodlit in slowly changing colour, shown between blue and violet; lit parapets', ['#2957ff', '#a829ff'], 'Ming Pao 2023, HK01 (search summaries): coloured floodlights every evening 19-21 h, fading from blue to violet, yellow, red; blue-violet moment shown', 1)(crossbay)
def footbr(n): n.glow((n.n[:, 2] > .5) & n.like('#b7b3a9', 6), W40, .42); n.flood(n.like('#eef0ee', 4), W50, .34); n.glow(n.wall & n.like('#dcdcd6', 4), W30, .3); n.glow(n.wall & (n.m == 1), W40, .35)
for s_ in ('hk_tko_south_bridge', 'hk_hoi_ying_footbridge', 'hk_artist_square_bridge'): night(s_, 'lit walkway, arch softly floodlit', ['#ffcc94', '#ffedd6'])(footbr)
night('mo_skycab_cableway', 'lit cabins, masts softly lit', ['#ffc58a'])(lambda n: (n.glow(n.like('#33414a', 4), W30, .7), n.flood(n.like('#d9c27a', 6), W30, .3)))
def bigbr(col, lev, step=12):                               # arch ribs, towers and cables floodlit from the deck, falling off with height; lit parapets
    def f(n):
        k = (n.like('#c9cfd2', 3) | n.like('#c4ccd1', 3) | n.like('#d2d1ca', 3) | n.like('#d4d6d2', 3) | n.like('#dfe1de', 3) | n.like('#d8dbdb', 3) | (n.like('#bdbcb6', 6) & (n.z > 24)) | (n.like('#b9c4c9', 3) & (n.z > 20))) & (n.z > 6); d = np.clip((n.z-15)/max(20, n.top-15), 0, 1)[:, None]
        n.e[k] = np.maximum(n.e[k], (np.array(col)*lev*(1-.45*d))[k]); n.glow(n.wall & n.like('#dcdcd6', 4), W30, .4); step and beads(n, step)
    return f
for s_ in ('gz_luoxi_bridge', 'zh_hengqin2_bridge', 'zh_hengqin_bridge', 'fs_pingsheng_bridge', 'gz_haixingang_bridge'): night(s_, 'towers or arch softly floodlit, lit parapets', ['#ffedd6', '#ffc58a'])(bigbr(W50, .55))
night('sz_rainbow_bridge', 'arch softly floodlit, lit parapets', ['#ffedd6', '#ffc58a'])(bigbr(W50, .6))
night('sz_futian_lok_ma_chau_bridge', 'lit walkway behind the glass, tower softly floodlit', ['#fff4e2'])(lambda n: (bigbr(W50, .5, 0)(n), n.glow(n.like('#5f7f93', 6) & n.wall, WW, .75)))
for s_ in ('sz_bantian_bridge', 'sz_xinzhou_mouth_bridge', 'sz_xinzhou_river_bridge', 'hk_fo_tan_arch_bridge', 'sz_bay_park_n_footbridge'): night(s_, 'lit parapets', ['#ffc58a'])(lambda n: n.glow(n.wall & n.like('#dcdcd6', 4), W30, .3))
def run(rx='.', gz=False):
    rx = re.compile(rx); X = OUT+'index_gz.json' if gz else IDX; J = {j['slug']: j for j in json.load(open(X))}; E = []
    for s, (fn, desc, pal, src, q) in (G if gz else R).items():
        if s not in J or not rx.search(s) or not os.path.exists(OUT+s+'.npz'): continue
        try: n = N(s); fn(n); t = n.save()
        except Exception as x: import traceback; print('FAIL', s, traceback.format_exc(limit=-2)[-300:]); continue
        e = J[s]; e['night'] = dict(mode='static', palette=pal, description=desc, sources=src, q=q); e['tris'] = t; E.append(e); print(f'{s:28s} lit faces {(n.e.max(1) > 0).sum():7d} lines {sum(a for a, _ in n.le):6d}', flush=True)
    if not gz: return index_update(E)
    L = json.load(open(X)); D_ = {e['slug']: e for e in E}      # only `night` of these entries changes; same layout as before
    for e in L:
        if e['slug'] in D_: e['night'] = D_[e['slug']]['night']
    raw = open(X).read(); ind = len(raw.split('\n', 2)[1])-len(raw.split('\n', 2)[1].lstrip()) if '\n' in raw else None; json.dump(L, open(X+'.tmp', 'w'), ensure_ascii=False, indent=ind); os.replace(X+'.tmp', X)
if __name__ == '__main__': a_ = [x for x in sys.argv[1:] if x != '--gz']; run(a_[0] if a_ else '.', '--gz' in sys.argv)
