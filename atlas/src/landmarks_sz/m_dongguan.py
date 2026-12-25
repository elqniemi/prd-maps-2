"""Dongguan and Huizhou."""
from tw import *
from reg import reg
import geo, re
from m_transport import axes
from m_futian2 import row
from m_culture import pitch, bowl
CT = 'CTBUH Skyscraper Center'
# ---------- pitched roofs over arbitrary plans ---------------------------------------------------------------------------
def inrad(g): return shapely.maximum_inscribed_circle(g).length
def hip(m, g, z, c, slope=1., ov=.6, flat=.96, mans=0, matt=MATTE, seed=0, dorm=None, cap=None):
    """hip roof: face heights = distance to the eaves; mans>0: steep lower part (metres of inset) = mansard. Returns ridge height."""
    g = g.buffer(0); p = g.buffer(ov, join_style=2, mitre_limit=2); r = inrad(p); D = edge_dist(p)
    zf = (lambda d: z+np.where(d < mans, d*2.6, mans*2.6+(d-mans)*slope)) if mans else (lambda d: z+d*slope)
    ds = [0]+([mans] if mans and mans < r*.8 else [])+[r*.5*(1 if r*.5 > mans*1.2 else 1.5), r*flat]; ds = sorted(set(d for d in ds if d <= r*flat)); prev = p
    for a, b in zip(ds[:-1], ds[1:]):
        q = p.buffer(-b, join_style=2, mitre_limit=3); s = prev.difference(q)
        if not s.is_empty: m.poly(s, lambda x, y: zf(np.minimum(D(x, y), b)), shade(c, 1+.03*np.sin(seed+b)), matt)
        prev = q
    if not prev.is_empty: m.poly(prev, float(zf(ds[-1])), cap or shade(c, 1.05), matt)
    m.poly(p.difference(g.buffer(-.3)), z-.05, shade(c, .6), MATTE, up=False); return float(zf(ds[-1]))
def rounds(g):
    """circular bulges in the outline -> (x,y,r) of round towers"""
    r = ring_of(g); n = len(r); e = np.roll(r, -1, 0)-r; L = np.hypot(*e.T); t = np.degrees(np.arctan2(e[:, 1], e[:, 0])); tn = (np.roll(t, -1)-t+180) % 360-180; o = []; i = 0; sh = L < 6.5; idx = [k for k in range(n) if not sh[k]]; st = idx[0] if idx else 0
    k = 1
    while k <= n:
        a = (st+k) % n
        if sh[a]:
            q = [a]; k += 1
            while k <= n and sh[(st+k) % n]: q.append((st+k) % n); k += 1
            if len(q) >= 4 and sum(tn[j] for j in q[:-1]) > 110:
                P = np.array([r[j] for j in q]+[r[(q[-1]+1) % n]]); A = np.column_stack([2*P, np.ones(len(P))]); s = np.linalg.lstsq(A, (P**2).sum(1), rcond=None)[0]; R = np.sqrt(max(s[2]+s[0]**2+s[1]**2, .1))
                if 2 < R < 12: o.append((s[0], s[1], R))
        else: k += 1
    return o
def rtower(m, x, y, r, h, f, rc, cone=1.6, n=14):
    m.wall(ellipse(r, r, n, x, y), 0, h, f); m.ledge(ellipse(r, r, n, x, y), h-1, h, .5, f.s, MATTE); m.cone(ellipse(r+.8, r+.8, n, x, y), h, (x, y, h+r*cone*1.5), rc)
def windows(col, glass='#5f7480', **k): return F(glass, col, **{**dict(fh=4.2, sp=.52, jit=.05, sm=MATTE, fin=3.4, fw=1.5, fd=.12, fc=col, fm=MATTE), **k})
def dormers(m, g, z, c, wall, sp=8.5, off=2.2):
    p = g.buffer(-off, join_style=2)
    if p.is_empty: return
    p = ring_of(max(getattr(p, 'geoms', [p]), key=lambda s: s.area))
    q = np.roll(p, -1, 0); L = np.hypot(*(q-p).T)
    for a, b, l in zip(p, q, L):
        if l < 11: continue
        u = (b-a)/l; an = np.degrees(np.arctan2(u[1], u[0])); k = int((l-3)/sp)
        for i in range(k): m.gable(*(a+u*l*(i+.5)/k), 3.0, 2.0, z+3.0, z+4.2, an+90, c, wall, .2); m.box(*(a+u*l*(i+.5)/k), z+.5, z+3.0, 3.0, 2.0, an+90, ('#6b7f89', GLASS), c)
TOWNS = {  # letter: (zh, en, wall, roof, eave h, slope, mansard, dormers, note)
 'A': ('牛津', 'Oxford', '#d9c9a0', '#8d8f8c', 17, .75, 0, 1), 'B': ('布鲁日', 'Bruges', '#a96a50', '#b5583c', 17, 1.25, 0, 1), 'C': ('卢森堡', 'Luxembourg', '#e6d9bd', '#5d666e', 18, .9, 3, 1), 'D': ('温德米尔', 'Windermere', '#bfb39b', '#5b6469', 14, 1.1, 0, 1),
 'E': ('格拉纳达', 'Granada', '#c98f63', '#b9683f', 16, .5, 0, 0), 'F': ('巴黎', 'Paris', '#ded0ad', '#54636e', 19, .5, 4, 1), 'G': ('维罗纳', 'Verona', '#dcb58c', '#c0693f', 17, .5, 0, 0), 'H': ('克伦诺夫', 'Český Krumlov', '#ecd6a2', '#b9543a', 17, 1.1, 0, 1),
 'J': ('弗里堡', 'Fribourg', '#d3c7a9', '#a35a41', 17, 1.2, 0, 1), 'K': ('勃艮第', 'Burgundy', '#dccba6', '#8b6a3e', 16, 1.2, 0, 1), 'L': ('海德堡', 'Heidelberg', '#c58d70', '#8f4a3a', 18, 1.1, 0, 1), 'M': ('博洛尼亚', 'Bologna', '#c9774e', '#b75f3e', 18, .55, 0, 0)}
_T = {}
def campus():
    if _T: return _T
    from shapely import wkb
    R = geo.con().execute(f"select id,n from '{geo.C}/sz.parquet' where lon between 113.8570 and 113.8875 and lat between 22.8755 and 22.8882 and (x1-x0)*102800*(y1-y0)*110700>70").fetchall(); nm = dict(R); B = [b for b in geo.around(113.8722, 22.8815, 1900) if b['id'] in nm]
    lab = [(b, re.match(r'^([A-M])(\d+)', b['n'] or '')) for b in B]; cor = [(b, q.group(1)) for b, q in lab if q]
    for b, l in cor: _T.setdefault(l, []).append(b)
    keep = {b['id'] for b, _ in cor}
    for b in B:
        if b['id'] in keep or b['g'].area < 45 or b['g'].area > 9000 or b['n'] and any(k in b['n'] for k in ('公厕', '箱变', '机房', '栋', '小学')): continue
        d, l = min((q['g'].distance(b['g']), l) for q, l in cor)
        if d < 45: _T[l].append(b)
    return _T
def town(l):
    zh, en, w, rc, eh, sl, mn, dm = TOWNS[l]
    def anchor():
        b = max(campus()[l], key=lambda b: b['g'].area); return b['id']
    def fn(m, c):
        f = windows(w); rg = np.random.default_rng(ord(l)); k = 0
        for b in campus()[l]:
            g = c.fp(b['id'][:13]).buffer(0); g = max(getattr(g, 'geoms', [g]), key=lambda s: s.area); A = g.area; g = g.simplify(.5); k += 1
            h = eh*(1 if A > 700 else .62 if A > 250 else .4)+rg.uniform(-1.2, 1.2); wl = shade(w, rg.uniform(.93, 1.06)) if l not in 'HB' else rgb([w, '#e9e0cc', '#d9b98a', '#c77d5e'][k % 4]) if l == 'H' else rgb([w, '#8f5240', '#cdb594'][k % 3]); ff = f.but(s_=wl, fc=wl)
            T = rounds(g) if A > 250 else []
            for x, y, r in T: rtower(m, x, y, r+.2, h+(9 if A > 700 else 5), ff, rc, 1.3)
            if l == 'E' and A > 900 and k % 2:                                                                  # Alhambra style: flat roof with merlons
                m.prism(g, 0, h+2, ff.but(sp=.7), '#cbb59a', 1.2); r = ring_of(g); q = np.roll(r, -1, 0)
                for a, b_ in zip(r, q):
                    L = np.hypot(*(b_-a)); n = int(L/4)
                    for i in range(n): m.box(*(a+(b_-a)*(i+.5)/n), h+3.2, h+5, 1.7, .8, np.degrees(np.arctan2(*(b_-a)[::-1])), (wl, MATTE), wl)
                continue
            m.prism(g, 0, h, ff, rc); m.ledge(ring_of(g), h-.7, h, .45, shade(wl, 1.06), MATTE); s = min(sl, 11/max(inrad(g), 1)) if not mn else sl*.55
            z = hip(m, g, h, rc if l != 'K' else ['#9a7a3f', '#7f5a38', '#a8623c'][k % 3], s, mans=mn if A > 250 else 0, seed=k)
            if dm and A > 450: dormers(m, g, h-.3, shade(rc, .92), wl)
            if l == 'K' and A > 500:                                                                             # glazed-tile diamonds of the Burgundy roofs
                D = edge_dist(g.buffer(.6, join_style=2)); x0, y0, x1, y1 = g.bounds
                for x in np.arange(x0+3, x1, 5.2):
                    for y in np.arange(y0+3, y1, 5.2):
                        p = Polygon(rect(2.4, 2.4, x, y, 45))
                        if g.buffer(-1.2).contains(p): m.poly(p, lambda X, Y: h+D(X, Y)*s+.25, ['#d8b04a', '#5e7f4d', '#a84a35'][int(x+y) % 3])
            if A > 350 and l not in 'EM':                                                                        # chimneys
                for i in range(int(min(6, A/500))+1):
                    p = g.buffer(-inrad(g)*.55); 
                    if p.is_empty: break
                    q = np.array(p.exterior.interpolate(rg.uniform(), True).coords[0]) if p.geom_type == 'Polygon' else np.array(p.geoms[0].centroid.coords[0]); m.box(*q, z-4, z+2, 1.6, 1.1, rg.uniform(0, 90), ('#a77a62', MATTE), '#7a5a4a')
        SIG.get(l, lambda *a: 0)(m, c, f, rc)
    return anchor, fn
def _heid(m, c, f, rc):                                                                                        # Heidelberg castle + old-bridge gate towers
    g = c.fp('462ede41'); 
    for p in ('e738a22f', '0999ca89'):
        x, y = c.fp(p).centroid.coords[0]; m.wall(ellipse(3, 3, 14, x, y), 0, 17, windows('#ece7da', sp=.8)); m.revolve([(3.6, 17), (3.4, 19), (2.4, 22), (.9, 24), (.9, 26), (.1, 29)], '#5d5a58', MATTE, 14, x, y)
SIG = {'L': _heid}
def _reg():
    for l, t in TOWNS.items():
        a, fn = town(l)
        reg(f'dg_oxhorn_{l.lower()}', f'华为溪流背坡村 {l}区·{t[0]}', f'Huawei Ox Horn campus - {t[1]}', a, t[4]+10, 2, ['OSM footprints/block names', 'Huawei campus pages'], 'estimated (3-5 storeys + pitched roof)', 'Block outlines and town names mapped; elevations stylised after the named town.', 4)(fn)

row('dg_itc_t3', '东莞国贸中心T3', 'Dongguan ITC T3', '71828914', 210, F('#7395a7', '#d8dcda', fh=8.2, sp=.24, fin=4.5, fw=.7, fd=.7), crown=10)
row('dg_itc_t1', '东莞国贸中心T1', 'Dongguan ITC T1', 'dd1e9245', 210, F('#7395a7', '#d8dcda', fh=8.2, sp=.24, fin=4.5, fw=.7, fd=.7), crown=10)
row('dg_metro', '轨道交通大厦', 'Dongguan Rail Transit Tower', 'd11ede44', 249, F('#6f92a6', '#d2d9da', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(120, 124)]), crown=14, core=(.5, 7))
row('dg_9a', '东莞国际商务区9A塔楼（256米）', 'Dongguan International Business District 9A', '725f12f6', 256, F('#7095a9', '#d2d9da', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(122, 126)]), crown=14, core=(.5, 7))
row('dg_rcb', '东莞农商银行大厦', 'Dongguan Rural Commercial Bank', 'dbecb144', 173.5, F('#76909c', '#d9cfba', fh=8, sp=.32, fin=4.4, fw=1, fd=.6), crown=10)
row('dg_changan', '长安万科中心8号楼', "Vanke Chang'an Center", '93b434f4', 262, F('#7095aa', '#d5dada', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(126, 130)]), crown=14, core=(.5, 7))
@reg('dg_itc', '东莞国贸中心T2（民盈国贸中心）', 'Minying International Trade Center T2', 'f260060d', 422.6, 0, [CT, '5+design', 'OSM'], 'CTBUH 422.6 m (opening report 426.9 m)', 'Louvre-screen lantern crown.', 4)
def itc(m, c):
    g = c.fp('f260'); x, y, L, W, a = obb(g); H = 422.6; k = lambda z: np.interp(z, [0, 60, 220, 330, 392, 422.6], [1.03, 1, .98, .93, .84, .74]); rf = lambda z: rrect(L*k(z), W*k(z), np.interp(z, [0, 220, 422], [4, 6, 10]), 4, x, y, a); ex = (60, 140, 220, 280, 330, 362, 380)
    m.wall(rf, 0, 380, F('#6f97ae', '#cfd8db', fh=8.6, sp=.17, jit=.07, mech=[(94, 98), (190, 194), (286, 290)])); m.fins(rf, 0, 380, 4.2, .55, .9, '#e6ebeb', METAL, ex, minedge=12); m.poly(Polygon(rf(380)), 380, '#a4adaf'); i = lambda z: (rf(z)-[x, y])*.72+[x, y]; m.wall(i, 380, 408, ('#f3e2b0', LIGHT)); m.poly(Polygon(i(408)), 408, '#d9d5c6')
    m.loft([rf(z) for z in (380, 400, H)], [380, 400, H], '#a9c0c9', GLASS, flip=True); m.loft([rf(z) for z in (380, 400, H)], [380, 400, H], '#b5cad2', GLASS); m.fins(rf, 380, H, 2.1, .5, 1., '#f1f3f1', METAL, (400,), minedge=8); m.ledge(rf(H), H-1.4, H, .5, '#f1f3f1')
    mall = c.fp('d6ae').buffer(0).difference(unary([c.fp(p) for p in ('f260',)])); m.prism(mall, 0, 42, F('#8fa7b2', '#ddd8cb', fh=6, sp=.4, fin=9, fw=1.2, fd=.6), '#c6c6be', 1.4); m.plant(mall.buffer(-10), 42, 8, 5)
from shapely.ops import unary_union as unary
@reg('dg_yulan', '东莞玉兰大剧院', 'Dongguan Yulan (Magnolia) Grand Theatre', 'ebfdb7e5', 57, 2, ['Carlos Ott', 'OSM footprint'], 'estimated', 'Spiral-skirt form.', 4)
def yulan(m, c):
    g = c.fp('ebfd').buffer(0); P = np.array([0., 0.]); r0 = ring_of(g); r = np.array(shapely.segmentize(Polygon(r0).exterior, 3.5).coords)[:-1]; o = np.array([-2, -4.]); A = lambda x, y: np.degrees(np.arctan2(np.asarray(y)-o[1], np.asarray(x)-o[0])); zt = lambda x, y: np.interp((A(x, y)-115) % 360, [0, 40, 130, 240, 300, 359], [50, 46, 34, 22, 17, 24])
    slopewall(m, r0, 0, zt, F('#8fb1be', '#e9e7e0', fh=6, sp=.18, jit=.05)); n = len(r)
    for i in range(0, n, 1):
        p, q = r[i-1], r[(i+1) % n]; t = (q-p)/max(np.hypot(*(q-p)), 1e-6); nr = np.array([t[1], -t[0]]); m.beam([*(r[i]+nr*3.6), 0], [*(r[i]+nr*.4), float(zt(*r[i]))], .7, .9, '#f2f1ec')
    D = edge_dist(g); rm = 48.; f2 = lambda x, y: (lambda d: zt(x, y)+(57-zt(x, y))*np.clip(d/rm, 0, 1)**1.3*.75)(D(x, y)); field(m, g, f2, 5.5, '#dfe2df', edge=lambda x, y: zt(x, y)-1, jit=.02)
    m.revolve([(17, 34), (17, 54), (15, 57)], '#e9e7df', MATTE, 28, -4, -2)

@reg('dg_civic', '东莞中心广场文化建筑群', 'Dongguan Central Square civic ensemble', 'ec6c6884', 62, 2, ['OSM footprints'], 'estimated (admin tower 16 levels)', 'Conference hall, exhibition hall, library, administrative centre.', 3)
def civic(m, c):
    st = F('#7f99a4', '#e3dfd2', fh=5, sp=.42, fin=5, fw=1, fd=.7); g = c.fp('ec6c'); x, y, L, W, a = obb(g); m.prism(rect(L-22, W-22, x, y, a), 0, 26, st, '#ccc'); m.prism(rect(L, W, x, y, a), 26, 30, ('#ecebe4', MATTE), '#d5d6d0', 1, bottom=True); m.revolve([(26, 30), (24, 36), (15, 41), (.1, 43)], '#8fb2bf', GLASS, 28, x, y)
    for i in range(10):
        for s in (-1, 1): m.tube([[*(np.array([x, y])+rot([((i+.5)/10-.5)*(L-4), s*(W/2-3)], a)), 0], [*(np.array([x, y])+rot([((i+.5)/10-.5)*(L-4), s*(W/2-3)], a)), 26]], .9, '#eeede6', MATTE, 8, cap=False); m.tube([[*(np.array([x, y])+rot([s*(L/2-3), ((i+.5)/10-.5)*(W-4)], a)), 0], [*(np.array([x, y])+rot([s*(L/2-3), ((i+.5)/10-.5)*(W-4)], a)), 26]], .9, '#eeede6', MATTE, 8, cap=False)
    g = c.fp('f785'); x, y, L, W, a = obb(g); m.prism(g, 0, 28, F('#7f97a1', '#cfc3a8', fh=7, sp=.6, fin=9, fw=2, fd=.8), '#c9c2b0', 1); m.box(x, y, 28, 34, L*.5, W*.5, a, ('#9dbcc8', GLASS), '#b5ccd5')
    g = c.fp('65c7'); x, y, L, W, a = obb(g); m.prism(g, 0, 32, F('#7494a3', '#dcdcd4', fh=5, sp=.3, fin=4, fw=.6, fd=.9), '#c7cbc7', 1.2); m.box(x, y, 32, 37, L*.6, W*.25, a, ('#9dbcc8', GLASS), '#b5ccd5')
    b = c.fp('bd02'); m.prism(b, 0, 62, F('#6f8f9e', '#ded8c8', fh=7.6, sp=.36, fin=5, fw=1.1, fd=.7), '#b6bab6', 1.5); m.plant(b, 62, 3, 3)
    for p in ('a870', '6349'): m.prism(c.fp(p), 0, 22, st, '#c9c8bf', 1)

@reg('dg_basketball', '东莞篮球中心', 'Dongguan Basketball Center (gmp)', '278ac673', 37, 2, ['gmp Architekten / gooood (157 m roof ring)', 'OSM footprint'], 'estimated', 'Cable-net glass skirt with orange bowl behind.', 4)
def bball(m, c):
    g = c.fp('278a'); o = cen(g); R = 78.5; n = 48; t = lambda k: 2*np.pi*(np.arange(n)+k)/n; zr = lambda a: 33+4*np.cos(2*a); lo = lambda k: np.column_stack([o[0]+(R-7)*np.cos(t(k)), o[1]+(R-7)*np.sin(t(k)), np.full(n, 5.)]); mid = lambda k: np.column_stack([o[0]+(R-4.5)*np.cos(t(k)), o[1]+(R-4.5)*np.sin(t(k)), 5+(zr(t(k))-5)*.5]); hi = lambda k: np.column_stack([o[0]+R*np.cos(t(k)), o[1]+R*np.sin(t(k)), zr(t(k))])
    m.prism(Polygon(ellipse(R+9, R+9, 64, *o)), 0, 5, ('#cbc6b8', MATTE), '#d6d1c3')
    from m_culture import crystal
    crystal(m, [lo(0), mid(.5), hi(0)], ['#c9a184', '#d9b497'], '#eef0ee', .45, jit=.05); q = hi(0); m.tube(np.vstack([q, q[:2]]), 1.5, '#f2f3f0', METAL, 6, cap=False)
    fz = lambda x, y: (lambda d, a: zr(a)*(d/R)**2+(1-(d/R)**2)*37)(np.hypot(x-o[0], y-o[1]), np.arctan2(y-o[1], x-o[0])); field(m, Polygon(q[:, :2]), fz, 7, '#e8eae7', colf=lambda x, y, i, j, col, mm: ((lambda d: (np.where((d < 20)[:, None], np.array(rgb('#a9c4ce'), float), col), np.where(d < 20, GLASS, mm)))(np.hypot(x-o[0], y-o[1]))), jit=.01); m.revolve([(R-14, 5), (R-9, 20), (R-5, 32)], '#d9762f', MATTE, 40, *o, cap=False)

@reg('dg_csns', '中国散裂中子源', 'China Spallation Neutron Source', '2c91a276', 32, 2, ['OSM footprints (B7 target station hall; ring building)', 'CSNS'], 'estimated', 'Accelerator ring itself is underground.', 3)
def csns(m, c):
    f = F('#6f8b99', '#e6e6e0', fh=7, sp=.6, fin=8, fw=.6, fd=.4); g = c.fp('2c91'); m.prism(g, 0, 24, f, '#cdd2d0', 1.2); x, y, L, W, a = obb(g); m.prism(Polygon(rect(L*.55, W*.45, x, y, a)).intersection(g), 24, 32, ('#3f6f9f', METAL), '#c3cccd', 1); g = c.fp('c439'); m.prism(g, 0, 11, f, '#a9b9a0', .8); q = g.buffer(-9); m.prism(q, 11, 15, ('#dfe1dc', MATTE), '#c7d0d2', .6)
    for b in c.near(330):
        if b['id'][:4] in ('2c91', 'c439') or b['g'].area < 180: continue
        m.prism(c.fp(b['id'][:8]), 0, 9+5*(b['g'].area > 900), f.but(fin=0), '#d2d3cd', .8)

def lingnan(m, g, h, seed=0, gz='#8c9396', rf='#5f6668'):
    x, y, L, W, a = obb(g); m.prism(rect(L, W, x, y, a), 0, h, windows(gz, fin=0, sp=.7, fh=3.6), rf); m.gable(x, y, L, W, h, h+W*.28, a, rf, gz, .5)
    for s in (-1, 1): m.gable(*(np.array([x, y])+rot([s*(L/2-.2), 0], a)), .7, W+.6, h, h+W*.36, a, '#4c5254', gz, 0)
@reg('dg_keyuan', '可园·可园博物馆', 'Keyuan garden & museum', 'cee10bf7', 17, 2, ['OSM footprint (museum)'], 'museum estimated; Keyuan tower 15.6 m (literature)', 'Grey-brick Lingnan volumes; garden buildings only where mapped.', 3)
def keyuan(m, c):
    g = c.fp('cee1').buffer(0); m.prism(g, 0, 9, windows('#a9aaa3', fin=5, fw=1.8, sp=.6), '#6b7072', .6); hip(m, g.buffer(-1), 9.6, '#5f6668', .45)
    for b in c.near(120):
        if b['id'][:4] == 'cee1' or not 25 < b['g'].area < 900 or b['fl'] and b['fl'] > 4: continue
        q = obb(b['g']); 
        if b['g'].area/(q[2]*q[3]) > .8 and np.hypot(b['g'].centroid.x+20, b['g'].centroid.y-60) < 75: lingnan(m, c.fp(b['id'][:8]), 6.5)

def hall_station(m, c, pre, hall_len, h, cano, col='#e2e5e3', body='#7f9dab', wave=0, frac=.92, along=None, ribs=24):
    """big vaulted waiting hall over the wide middle part + low platform canopies along the footprint axis"""
    g = c.fp(pre).buffer(0); x, y, L, W, a = obb(g); ex, ey = axes(a); s = lambda X, Y: (np.asarray(X)-x)*ex[0]+(np.asarray(Y)-y)*ex[1]; t = lambda X, Y: (np.asarray(X)-x)*ey[0]+(np.asarray(Y)-y)*ey[1]; s0, s1 = hall_len; B = Polygon(rect(s1-s0, W*3, *(np.array([x, y])+ex*(s0+s1)/2), a)); H = g.intersection(B); C = g.difference(B.buffer(3)); H = max(getattr(H, 'geoms', [H]), key=lambda q: q.area); hx, hy, hl, hw, ha = obb(H); w = np.ptp(np.array(H.exterior.coords)@ey)
    ct = cen(H)@ey; tt = lambda X, Y: (np.asarray(X)*ey[0]+np.asarray(Y)*ey[1]-ct)/(w/2); D = edge_dist(H); m.poly(g, .4, '#b0b0aa')
    m.prism(H.buffer(-7, join_style=2), 0, h*.62, F(body, '#e0e0da', fh=7, sp=.2, fin=9, fw=1, fd=1), '#ccc'); zf = lambda X, Y: h*.70+h*.30*np.sqrt(np.clip(1-.85*tt(X, Y)**2, 0, 1))+wave*np.cos((s(X, Y)-(s0+s1)/2)/(s1-s0)*np.pi*3); P = 6.2; hh = P*.8660254
    cf = lambda X, Y, i, j, cl, mm: ((lambda k: (np.where(k[:, None], np.array(rgb('#8fb0bf'), float), cl), np.where(k, GLASS, mm)))((np.floor(j+1e-6) % 5 == 0) & (abs(tt(X, Y)) < .82))); field(m, H, zf, P, col, edge=lambda X, Y: zf(X, Y)-2.2, edge_c=('#f3f4f2', METAL), colf=cf, ang=a+90, under=True, jit=.012)
    for q in getattr(C, 'geoms', [C]):
        if q.geom_type != 'Polygon' or q.area < 200: continue
        q = q.buffer(-1); zc = lambda X, Y: cano+1.5*abs(np.sin(t(X, Y)*np.pi/21)); field(m, q, zc, 10.5/3/.8660254*1.0, '#dfe2df', edge=lambda X, Y: zc(X, Y)-1.2, edge_c=('#eef0ee', METAL), ang=a, colf=lambda X, Y, i, j, cl, mm: ((lambda k: (cl*np.where(k, .88, 1)[:, None], mm))(np.floor(j+1e-6) % 3 == 0)), under=True, jit=.012); 
        for i in np.arange(-L/2+8, L/2, 26):
            for j in np.arange(-W, W, 21):
                p = np.array([x, y])+ex*i+ey*j
                if q.contains(Point(p)): m.tube([[*p, 0], [*p, cano]], .55, '#d8dbd9', METAL, 5, cap=False)
ST = ['OSM footprint']
@reg('dg_station', '东莞站', 'Dongguan Railway Station', 'e58596f3', 34, 2, ST, 'estimated', '', 3)
def s1(m, c): hall_station(m, c, 'e585', (40, 215), 34, 12)
@reg('dg_humen_station', '虎门站', 'Humen Railway Station', '48caa20a', 36, 2, ST, 'estimated', 'Wave-shaped hall roof following the mapped outline.', 4)
def s2(m, c): hall_station(m, c, '48ca', (-90, 105), 36, 13)
@reg('dg_south_station', '东莞南站', 'Dongguan South Railway Station', 'f9e02c23', 34, 2, ST, 'estimated', '', 3)
def s3(m, c): hall_station(m, c, 'f9e0', (-100, 95), 34, 13)
@reg('dg_east_station', '东莞东站', 'Dongguan East Railway Station', 'f24fa939', 28, 2, ST, 'estimated', '', 2)
def s4(m, c): hall_station(m, c, 'f24f', (-90, 90), 28, 11)
@reg('hz_north_station', '惠州北站', 'Huizhou North Railway Station', 'bbbfb6c5', 36, 2, ST, 'estimated', '', 3)
def s5(m, c): hall_station(m, c, 'bbbf', (-82, 82), 36, 13)
@reg('hz_south_station', '惠州南站', 'Huizhou South Railway Station', 'ca644b51', 30, 2, ST, 'estimated', '', 3)
def s6(m, c): hall_station(m, c, 'ca64', (-128, 128), 30, 12)


@reg('hz_kaisa', '惠州佳兆业中心', 'Kaisa Center Huizhou', '9ab6c63f', 288, 1, ['OSM', CT], 'OSM', 'OSM outline covers tower and podium; tower plan placed on the podium by rule.', 3)
def kaisa(m, c):
    g = c.fp('9ab6'); x, y, L, W, a = obb(g); podium(m, rect(L, W, x, y, a), 26); p = np.array([x, y])+rot([-L*.22, 0], a); tower(m, chamf(44, 42, 4, *p, a), 288, F('#6f94a8', '#d4d9d9', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(96, 100), (190, 194)]), crown=20, core=(.5, 9), prof=[(0, 1), (230, 1), (288, .86)], zex=(230,))
@reg('hz_rongcan', '荣灿惠州中心', 'Rongcan Huizhou Center', '6f2642be', 245, 1, ['OSM'], 'OSM', 'OSM outline covers the whole block; tower plan placed by rule.', 2)
def rongcan(m, c):
    g = c.fp('6f26'); m.prism(g, 0, 28, F('#8fa7b2', '#ddd8cb', fh=6, sp=.4, fin=9, fw=1.2, fd=.6), '#c6c6be', 1.4); m.plant(g.buffer(-14), 28, 8, 5); x, y, L, W, a = obb(g); p = np.array(g.buffer(-38).centroid.coords[0]); tower(m, chamf(46, 44, 5, *p, a), 245, F('#6f94a8', '#d4d9d9', fh=8.4, sp=.2, fin=4.4, fw=.6, fd=.8, mech=[(110, 114)]), crown=16, core=(.5, 8))
@reg('hz_pagoda', '惠州西湖泗洲塔', 'Sizhou Pagoda, Huizhou West Lake', (114.39204, 23.09513), 37.7, 2, ['position: circular footpath on the West Hill in OSM', 'ctrip (octagonal brick, 7 storeys)'], 'literature 37.7 m (not re-verified)', '', 4)
def pagoda(m, c):
    Z = 0; m.poly(ellipse(9.5, 9.5, 24), .25, '#d3cbbb'); hs = [6.4, 5.4, 4.9, 4.5, 4.1, 3.7, 3.3]; r = 5.4
    for i, h in enumerate(hs):
        o = lambda q: rot(ellipse(q, q, 8), 22.5); m.loft([o(r), o(r*.985)], [Z, Z+h-1.1], '#b9694c', MATTE)
        for k in range(8): a = np.radians(45*k); p = np.array([np.cos(a), np.sin(a)])*(r*.9239+.02); m.box(*p, Z+.8, Z+h*.62, .12, 1.25, 45*k, ('#4a3a34', MATTE) if k % 2 == i % 2 else ('#e6dcc6', MATTE), '#b9694c')
        m.loft([o(r), o(r+1.15), o(r+1.05), o(r*.93)], [Z+h-1.5, Z+h-.7, Z+h-.55, Z+h], np.array([rgb('#e0d3b8'), rgb('#8c5a45'), rgb('#6f7a72')], float), MATTE); Z += h; r *= .925
    m.revolve([(r*1.02, Z), (r*.6, Z+1.3), (.7, Z+2.2)], '#6f7a72', MATTE, 8); m.revolve([(.7, Z+2.2), (.9, Z+2.9), (.45, Z+3.5), (.5, Z+4), (.05, 37.7)], '#8c5a45', MATTE, 8, cap=False)
@reg('hz_stadium', '惠州奥林匹克体育场', 'Huizhou Olympic Stadium', '72ca5e74', 50, 2, ['OSM footprint', 'Wikipedia coordinates'], 'estimated', 'Hakka round-house wall with conical-hat roof ring.', 4)
def hzst(m, c):
    g = c.fp('72ca'); o = cen(Polygon(ring_of(g))); x, y, L, W, a = obb(Polygon(ring_of(g))); a0, b0 = L/2*.94, W/2*.94; N = 72; e = lambda k, s=1.: ellipse(a0*k, b0*k*s, N, *o, a); kk = lambda q: .50+(1-.50)*q; hole = lambda k: ellipse(a0*.50*k, b0*.42*k, N, *o, a); lin = lambda q: hole(1)*(1-q)+e(1)*q
    t = np.arange(N); w = np.where(t % 2, .8, -.8); K = [1, .8, .55, .3, .12, 0]; Z = [30, 38, 45, 49, 50, 47]; P = np.array([np.column_stack([lin(q), z+w*(q > .05)]) for q, z in zip(K, Z)]); m.grid(P, np.array([rgb(q) for q in ('#e4e6e2', '#eceee9', '#f1f2ee', '#eceee9', '#d9dedc')], float), METAL, closed=True, double=True)
    m.wall(e(.93), 0, 27, F('#7f8f94', '#c8ad86', fh=6.8, sp=.7, fin=8, fw=2.0, fd=.9, sm=MATTE)); m.wall(e(.97), 0, 9, ('#b99c74', MATTE)); m.poly(Polygon(e(.97)).difference(Polygon(e(.9))), 9, '#cfc3ac'); bowl(m, e(.9), hole(1.02), 3, 33, 6, ('#d2d5d2', '#5f8fb5')); m.poly(Polygon(hole(1.02)), .6, '#c6c2b4'); pitch(m, a, 105, 66, 1.3, *o)
@reg('hz_cbd_culture', '惠州文化场馆群', 'Huizhou civic buildings (science museum, museum, sports halls, arts & exhibition centres)', '13c8e5d3', 36, 2, ['OSM footprints'], 'estimated', '', 3)
def hzc(m, c):
    f = F('#7f9aa6', '#ddd8ca', fh=6, sp=.4, fin=7, fw=1.1, fd=.8); g = c.fp('13c8').buffer(0); x, y, L, W, a = obb(g); ex, ey = axes(a); D = edge_dist(g); m.prism(g, 0, 18, f, '#ccc'); zf = lambda X, Y: 21+11*np.clip(1-(((X-x)*ey[0]+(Y-y)*ey[1])/(W/2))**2, 0, 1); field(m, g, zf, 8, '#dfe3e2', edge=18, edge_c=('#eef0ee', METAL), ang=a, colf=lambda X, Y, i, j, cl, mm: ((lambda k: (np.where(k[:, None], np.array(rgb('#8fb0bf'), float), cl), np.where(k, GLASS, mm)))((np.floor(j+1e-6) % 5 == 0) & (D(X, Y) > 9))))
    g = c.fp('5b37'); m.prism(g, 0, 20, f, '#d3cfc2', 1); x, y, L, W, a = obb(g); m.box(x, y, 20, 36, L*.45, W*.5, a, F('#7f9aa6', '#cbb48c', fh=8, sp=.6), '#d9d2c0', 1)
    for p, h in (('bd56', 24), ('2797', 24)): m.prism(c.fp(p), 0, h, F('#8aa2ad', '#c9bda4', fh=8, sp=.62), '#cfc9ba', 1)
    for p, h in (('1e42', 32), ('5ca2', 22), ('a231', 22), ('97ed', 18), ('3d8a', 18)):
        b = next((q for q in c.near(700) if q['id'].startswith(p)), None)
        if b is None: continue
        g = c.fp(b['id'][:8]).buffer(0); g = max(getattr(g, 'geoms', [g]), key=lambda s: s.area); Dg = edge_dist(g); R = inrad(g); m.prism(g.buffer(-1.5), 0, h*.55, f, '#ccc'); field(m, g, lambda X, Y: h*.55+h*.45*np.sqrt(np.clip(1-(1-np.clip(Dg(X, Y)/R, 0, 1))**2, 0, 1)), 6, '#dde1e0', edge=h*.55-1.5, edge_c=('#eef0ee', METAL), jit=.015)
_reg()
