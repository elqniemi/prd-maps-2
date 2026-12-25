"""Secondary high-rises of the Shenzhen cores: mapped footprint + mapped height or floor count; facade, balconies and roof by rule (q 2, rating 2)."""
import re, json, os
from tw import *
from reg import reg, MODELS, A
import geo
RES = re.compile('花园|苑|公寓|小区|栋|家园|居|邸|湾|里|庭|园|村|府|轩|阁|单元|号楼|座$'); OFF = re.compile('大厦|中心|广场|大楼|银行|总部|酒店|塔|办公|创新|科技|金融')
CORE = {'futian': (114.027, 114.09, 22.512, 22.572), 'luohu': (114.09, 114.145, 22.533, 22.585), 'houhai': (113.92, 113.985, 22.495, 22.552), 'chegong': (113.985, 114.027, 22.52, 22.55), 'qianhai': (113.875, 113.905, 22.51, 22.565), 'shekou': (113.895, 113.945, 22.472, 22.495)}
def fresh():
    p = A+'/data/models/'; used = set()
    for k in ('gz', 'hk', 'sz'):
        if os.path.exists(p+f'index_{k}.json'): used |= {r for e in json.load(open(p+f'index_{k}.json')) if not e['slug'].startswith('sz_t_') for r in e['replaces']}
    o = []
    for d, (a, b, s, n) in CORE.items():
        for i, nm, h, fl, lo, la, x, y in geo.con().execute(f"select id,n,h,fl,lon,lat,(x1-x0)*102800,(y1-y0)*110700 from '{geo.C}/sz.parquet' where (h>=100 or fl>=28) and not coalesce(hp,false) and lon>={a} and lon<{b} and lat>={s} and lat<{n}").fetchall():
            if i in used or i[:8] in DUP or max(x, y) > 85: continue
            o.append((i, nm or '', h, fl, lo, la, d))
    return o
WAR = [('#e4dccb', '#b98f70'), ('#ddd9d0', '#8d9aa0'), ('#e9e4d8', '#c4a27c'), ('#d9cdbb', '#a4785c'), ('#e6e6e2', '#6f8794'), ('#dcd3c6', '#94785f'), ('#e2ddd5', '#a9b0ad'), ('#d6c4ad', '#8a6a55')]
def resid(m, g, h, sd, solo):
    """residential point tower: bays, balcony stacks, accent piers, lift-core head"""
    r = np.random.default_rng(sd); w, acc = WAR[int(r.integers(len(WAR)))]; g = max(getattr(g.buffer(0), 'geoms', [g]), key=lambda q: q.area).simplify(.35); R = ring_of(g); hc = 7.5 if h > 100 else 5; hb = round((h-hc)/3)*3.; n = len(R); m.street = True
    m.loft([R, R], [0, hb], w, 6); e = np.roll(R, -1, 0)-R; L = np.hypot(*e.T); b = ring_of(g.buffer(.1, join_style=2, mitre_limit=2)); m.loft([b, b], [0, 6.2], shade(acc, 1.02), 6); m.ledge(R, 6.2, 6.7, .5, w); c0 = cen(R); kind = int(r.integers(3)); dp = [1.5, 1.2, 1.7][kind]
    for i in range(n):
        if L[i] < 2.4: continue
        t = e[i]/L[i]; nr = np.array([t[1], -t[0]]); an = np.degrees(np.arctan2(t[1], t[0])); a = R[i]
        if L[i] > 6.5:                                                   # balcony stacks
            k = max(1, int(L[i]/8.5)); bw = min(5.4, L[i]/k*.62)
            for j in range(k):
                o = a+t*L[i]*(j+.5)/k; z = np.arange(9, hb-1.5, 3.); q0, q1 = o-t*bw/2, o+t*bw/2; P = np.array([q0, q0+nr*dp, q1+nr*dp, q1])
                for zz in z:
                    v = np.vstack([np.column_stack([P, np.full(4, zz-.12)]), np.column_stack([P, np.full(4, zz+1.05)])]); m.add(v[:8], [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6]], shade(w, 1.05) if kind != 1 else '#a9bcc4', MATTE if kind != 1 else GLASS); m.add(v[:4]+[0, 0, .1], [[0, 1, 2], [0, 2, 3]], shade(w, .82)); m.add(v[:4], [[0, 2, 1], [0, 3, 2]], shade(w, .7))
                m.poly(Polygon(rect(bw, .12, *(o+nr*.08), an)), hb, acc); m.loft([rect(bw*.9, .1, *(o+nr*.06), an)]*2, [6.7, hb], '#6d8492', GLASS)
        else: m.box(*(a+e[i]/2+nr*.12), 6.7, hb+1.2, min(1.3, L[i]*.4), .3, an, (acc, MATTE), acc)
    m.loft([R, R], [hb, hb+1.3], shade(w, 1.03)); q = g.buffer(-.4, join_style=2); m.poly(g.difference(q), hb+1.3, shade(w, 1.06)); m.poly(q, hb+.1, '#a7a39a')
    for u in getattr(q, 'geoms', [q]):
        if not u.is_empty: v = ring_of(u); m.loft([v, v], [hb+.1, hb+1.3], shade(w, .85), flip=True)
    G = inset(g, 3); 
    if G.is_empty: G = g.buffer(-1)
    x, y, lx, ly, a = obb(G if not G.is_empty else g); core = Polygon(rect(min(lx*.5, 13), min(ly*.6, 8), x, y, a)); m.prism(core, hb, h-1.2, (w, 6), '#b9b5ac', .4); m.box(x, y, h-1.2, h, 4, 3, a, (shade(w, .95), MATTE), '#c9c5bb')
    if r.random() < .55:                                                 # roof frame over the corners
        for s in (-1, 1):
            p = rot([s*lx*.36, 0], a)+[x, y]; u = rot([0, 1], a); ln = shapely.LineString([p-u*60, p+u*60]).intersection(g.buffer(-.7)); ln = max(getattr(ln, 'geoms', [ln]), key=lambda q: q.length)
            if ln.length < 5: continue
            A_, B_ = np.array(ln.coords[0]), np.array(ln.coords[-1])
            for q in (A_, B_): m.box(*q, hb, hb+5.2, .7, .7, a, (w, MATTE), w)
            m.box(*((A_+B_)/2), hb+4.6, hb+5.3, 1., ln.length+.7, a, (shade(w, 1.05), MATTE), shade(w, 1.05), bottom=True)
    m.plant(g.buffer(-1.5).difference(core.buffer(1)), hb+.1, 0, 2.4, seed=sd)
GL = ['#6f93a8', '#7b9cab', '#66879b', '#83a0a8', '#5f7c8e', '#7a98a0', '#8aa3ad']; FR = ['#d9dcda', '#c6ccce', '#e3dfd3', '#b9b2a6', '#eceae4', '#a9b3b7', '#d2c6b2']
def office(m, g, h, sd):
    r = np.random.default_rng(sd); g = max(getattr(g.buffer(0), 'geoms', [g]), key=lambda q: q.area).simplify(.3); gl, fr = GL[int(r.integers(7))], FR[int(r.integers(7))]; t = int(r.integers(5)); mz = [(q, q+4.2) for q in (np.array([.5]) if h < 190 else np.array([.34, .67]))*h//4.2*4.2]
    f = [F(gl, fr, fh=4.2, sp=.22, fin=4.2, fw=.55, fd=.55, mech=mz), F(gl, fr, fh=4.2, sp=.45, mech=mz, sm=MATTE), F(gl, mix(gl, fr, .5), fh=4.2, sp=.16, fin=2.8, fw=.22, fd=.4, fc=fr, mech=mz), F(gl, fr, fh=4.2, sp=.36, fin=8.4, fw=1.3, fd=.7, sm=MATTE, fm=MATTE, mech=mz), F(gl, fr, fh=4.2, sp=.3, mech=mz)][t]
    cr = float(r.choice([4.5, 6, 8, 10])) if h > 130 else 4.; rf = tower(m, g, h, f, crown=cr, plant=2, core=(.5, cr*.7 if cr > 5 else 1.6) if g.area > 700 else None, seed=sd)
    if t in (1, 4):
        for z in np.arange(12.6, h-cr, 12.6 if t == 4 else 8.4): m.ledge(rf(z), z, z+.45, .5, fr)
def make(i, res, sd, hh, fl):
    def fn(m, c):
        g = c.fp(i[:13]); q = g.area/g.convex_hull.area; rs = res or (hh and fl and hh/fl < 3.5) or q < .84; H = hh or fl*(3.2 if rs else 4.0); fn.h = round(H, 1)
        (resid(m, g, H, sd, 0) if rs else office(m, g, H, sd))
    return fn
DUP = {'8dbc7b4c'}                                                       # two mapped outlines of one tower
def _go():
    for i, nm, h, fl, lo, la, d in fresh():
        lat = OFF.search(nm); res = not lat and (bool(RES.search(nm)) and not re.fullmatch('[A-Z]座|[AB]塔', nm)); sd = int(i[:6], 16)
        hh = float(h or 0)
        H = hh or fl*(3.2 if res else 4.0)
        if H < 100 or (H < 150 and not lat and d not in ('futian', 'houhai', 'luohu', 'qianhai')) or (res and H < 140): continue
        reg('sz_t_'+i[:8], nm, '', i, H, 2, ['OSM footprint via Overture'], 'OSM height' if h else 'OSM floor count x storey height', 'Facade and roof by rule.', 2)(make(i, res, sd, hh, fl))
_go()
