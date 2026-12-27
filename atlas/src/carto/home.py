"""Where a name may stand: outline (or point, or line) of every bay, channel, island and administrative area.
home.py FILE.geojsonseq -> data/derived/carto_home.pkl      (osmium tags-filter ... nwr/natural=bay,strait wr/place=island,islet,archipelago r/boundary=administrative; osmium export -f geojsonseq)"""
import json, math, os, pickle, re, sys, collections, numpy as np, shapely
from shapely.geometry import shape, Point, box
from proj import ll2xy
from gather import region as _region
def region(x, y): return bool(_region(x, y)[0])
A = os.path.dirname(os.path.abspath(__file__))+'/../../'; F = A+'data/derived/carto_home.pkl'
WET = ('bay', 'strait'); BIG = {'伶仃洋': 6e3, '珠江口': 8e3, '南海': 1e4, '深圳湾': 2500., '后海灣': 2500., '狮子洋': 4e3, '虎门': 2e3, '磨刀门': 3e3, '崖门': 3e3, '黄茅海': 5e3, '九洲洋': 3e3, '大鹏湾': 6e3}      # wide waters without an outline: metres round their point
SELF = {'九龍': '九龍', '香港島': '香港島', '珠海': '香洲', '珠江口': '珠江口'}      # names set by hand: area they belong to
PEN = ('花地瑪堂區', '花王堂區', '望德堂區', '大堂區', '風順堂區'); BANKS = {'濠江': (('湾仔', '拱北', '南屏', '前山'), PEN), '十字門水道': (('横琴',), ('嘉模堂區', '聖方濟各堂區', '路氹填海區', '路氹')), '珠江': (('海珠', '芳村', '荔湾'), ('越秀', '天河', '荔湾', '黄埔'))}      # rivers and arms: the name stands on water between these banks
def base(z): z = z or ''; return re.sub('(街道|堂區|社区|社區|[区區镇鎮市县縣乡鄉])$', '', z) if len(z) > 2 else z
def build(f):
    O = []
    for l in open(f):
        q = json.loads(l.strip('\x1e\n')); p = q['properties']; n = p.get('name') or p.get('name:zh'); t = q['geometry']['type']; k = 'wet' if p.get('natural') in WET else 'isle' if p.get('place') in ('island', 'islet', 'archipelago') else 'adm' if p.get('boundary') == 'administrative' else None
        if not n or not k or k != 'wet' and t != 'MultiPolygon' or (p.get('admin_level') or '') in ('2', '3', '4'): continue
        g = shapely.make_valid(shapely.transform(shape(q['geometry']), lambda a: np.stack(ll2xy(a[:, 0], a[:, 1]), 1))); g = g.simplify(8.)
        if not g.is_empty: O.append((k, tuple(dict.fromkeys(re.findall('[\u3400-\u9fff]+', n+' '+(p.get('name:zh') or '')+' '+(p.get('name:zh-Hant') or '')))), g, int(p.get('admin_level') or 0)))
    pickle.dump(O, open(F, 'wb')); print(len(O), collections.Counter(o[0] for o in O))
class Home:
    def __init__(s, P, pts):
        """P placer, pts its points"""
        s.P = P; s.by = collections.defaultdict(list); bb = box(*P.bb).buffer(3e3); O = [o for o in pickle.load(open(F, 'rb')) if o[2].intersects(bb)]
        for k, n, g, l in O:
            for z in n: s.by[k, base(z) if k == 'adm' else z].append((g, l))
        s.wet = [(n, g, g.area) for k, n, g, l in O if k == 'wet' and g.area > 1e4]; s.tree = shapely.STRtree([g for _, g, _ in s.wet]); s.memo = {}
        s.C = [r for r in pts if r['kind'] in ('quarter', 'town') and r['rank'] >= 62 and r['zh']]; s.cx = np.array([(r['x'], r['y']) for r in s.C] or [(9e9, 9e9)])
    def own(s, r):
        """outline of the name, or None"""
        k = id(r)
        if k not in s.memo:
            q = Point(r['x'], r['y']); K = 'wet' if r['kind'] in WET else 'isle' if r['kind'] in ('island', 'islet') else 'adm'; di = r['kind'] == 'district'; G = [g for g, l_ in s.by.get((K, base(r['zh']) if K == 'adm' else r['zh']), ()) if g.distance(q) < (600 if K == 'wet' else 1500 if K == 'isle' else 300) and (K != 'adm' or ((l_ < 8) == (di or r['zh'].endswith('堂區'))) and region(*s.mid(g)) == bool(r['reg']))]
            p = [g for g in G if g.area > 0]; l = [g for g in G if not g.area and g.length > 0]; s.memo[k] = (max(p, key=lambda g: g.area) if K == 'wet' or di else min(p, key=lambda g: g.area)) if p else shapely.union_all(l) if l else None
        return s.memo[k]
    def mid(s, g): p = g.representative_point(); return np.array([p.x]), np.array([p.y])
    def reach(s, r):
        """mm on the page round the point within which the name can stand"""
        S = s.P.S; g = s.own(r); d = max(150., 6*S, BIG.get(r['zh'], 0.))/S*1.1+8
        if g is None: return d if r['kind'] in WET+('island', 'islet') else 1e9
        x0, y0, x1, y1 = g.bounds; u, v = s.P.pg(np.array([x0, x0, x1, x1]), np.array([y0, y1, y0, y1]), 0.); return max(d, float(max(abs(u-r['p'][0]).max(), abs(v-r['p'][1]).max())))
    def area(s, *n):
        G = [g for z in n for g, l in s.by.get(('adm', base(z)), ()) if g.area and l < 9] or [g for z in n for g, _ in [*s.by.get(('wet', z), ()), *s.by.get(('isle', z), ())] if g.area]; return shapely.union_all(G) if G else None
    def hand(s, z, b):
        """the same for a name set by hand; None when nothing is known about it"""
        c = Point(*(float(v[0]) for v in s.ground([(b[0]+b[2])/2], [(b[1]+b[3])/2])))
        if z in BANKS:
            A_, B_ = (s.area(*q) for q in BANKS[z])
            if A_ is None or B_ is None: return None
            w = np.nan_to_num(s.P.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(b[0], b[2], 9), np.linspace(b[1], b[3], 5)))), nan=0.) < 4; d = max(c.distance(A_), c.distance(B_))
            return (d, 'not between its banks') if d > 1500 else (0., '') if w.mean() > .6 or max(b[2]-b[0], b[3]-b[1]) > 60 and w.mean() > .3 else (d, f'on land {1-w.mean():.2f}')
        g = s.area(*(PEN if z == '澳門半島' else (SELF.get(z, z),)))
        if g is None: return None
        d = c.distance(g); return (d, 'outside') if d > 75 else (0., '')
    def ground(s, x, y, z=0.): u, v = s.P.cam.u0+np.asarray(x, float)*s.P.S, s.P.cam.v0-np.asarray(y, float)*s.P.S; return s.P.cam.ground(u, v, np.full_like(u, z))
    def room(s, x, y):
        """metres from a point on water to the nearest land, up to 3 km"""
        a = np.arange(16)*np.pi/8
        for d in range(100, 3001, 100):
            z = s.P.zb.look(*s.P.pg(x+d*np.cos(a), y+d*np.sin(a), 0.))
            if (np.nan_to_num(z, nan=0.) > 4).any(): return d-100
        return 3000
    def far(s, r, b, k=1.):
        """metres between the name in box b (page mm) and the place where it may stand (k < 1: closer), and what is wrong; 0 when it stands well"""
        S = s.P.S; gx, gy = s.ground([b[0], b[2], b[2], b[0], (b[0]+b[2])/2], [b[1], b[1], b[3], b[3], (b[1]+b[3])/2], 0. if r['kind'] in WET else r.get('z', 0.)); B = shapely.Polygon(np.stack([gx[:4], gy[:4]], 1)); c = Point(gx[4], gy[4]); q = Point(r['x'], r['y']); g = s.own(r); near = max(150., 6*S)*k
        if r['kind'] in WET:
            if g is not None and g.area: d = c.distance(g); lim = near*.5
            elif g is not None: d = c.distance(g); lim = max(250., (b[3]-b[1])*S*.8)
            else: d = B.distance(q); lim = BIG.get(r['zh'], near)
            if (g is None or not g.area) and lim < d < 3e3: n = shapely.shortest_line(g, c).coords[0] if g is not None else (r['x'], r['y']); lim = max(lim, .8*s.room(*n))
            alien = [s.wet[i][0] for i in s.tree.query(c, 'within') if r['zh'] not in s.wet[i][0] and not s.wet[i][1].covers(q) and not (g is not None and g.area and (g.covers(c) or s.wet[i][1].intersection(g).area > .5*s.wet[i][2]))]
            if alien and d > near*.5: return d, 'in '+'/'.join(alien[0])
            return (d, 'off') if d > lim else (0, '')
        if r['kind'] in ('island', 'islet'): d = c.distance(g) if g is not None and r['r'] > 600 else B.distance(q)-r['r']; return (d, 'off the island') if d > near else (0, '')
        if g is not None and r['kind'] in ('district', 'town', 'quarter'): d = c.distance(g); return (d, 'outside its boundary') if d > (near*.5 if k == 1 else 0) and (k < 1 or B.distance(q) > 2*S or c.distance(q) > 400) else (0, '')      # the point itself may lie at the edge
        if r['kind'] in ('quarter', 'town'):
            d = B.distance(q); X, Y = np.meshgrid(np.linspace(b[0], b[2], 9), np.linspace(b[1], b[3], 4))
            if d > 2*S and (np.nan_to_num(s.P.zb.look(X.ravel(), Y.ravel()), nan=9.) < 1.5).mean() > (.6 if k == 1 else .3): return max(d, 1.), 'on water'
            if d < near: return 0, ''
            if k < 1 and d > (800. if r['kind'] == 'town' else 400.): return d, 'far'
            m = np.hypot(*(s.cx-np.array(c.coords[0])).T); o = c.distance(q)
            for i in np.argsort(m)[:6]:
                if base(s.C[i]['zh']) != base(r['zh']) and m[i] < (.75 if k == 1 else 1.)*o: return d, 'nearer to '+s.C[i]['zh']
            return (d, 'far') if d > 1200 else (0, '')
        return 0, ''
if __name__ == '__main__': build(sys.argv[1])
