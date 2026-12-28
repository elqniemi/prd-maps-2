"""Label placement for one product (camera, scale, page window). Writes a display list that all modes and editions share:
place.py product.json   ->  <out>/labels.jsonl  one label per line {k, m, pl, id, b:[x0,y0,x1,y1], p:[primitives]} in page mm, origin top left, y down."""
import json, glob, os, sys, math, functools, numpy as np, numba as nb, collections, re, unicodedata
import pyarrow.parquet as pq, pyarrow.compute as pc, rasterio
from rasterio.windows import Window
from PIL import Image
import anneal
from proj import Camera
from text import width, adv, on, full, TOK
import clean
A = '/home/user/prd-atlas/'; D = A+'data/derived/'; HARD, RIB, MESH, OPEN, HC, HB, EV = 1, 2, 4, 8, 16, 32, 64      # HC, HB: taken only while openings are shown / not shown
SC = ((HARD, 113), (HC, 81), (HB, 97), (HARD, 49))       # scope 0 all modes, 1 with openings, 2 without, 3 may push out EV: bit to set, bits that block
# EV: names of stations of one line on small scales; an interchange without room takes the place of one
L, L0, R, R0 = 1, 2, 4, 8; ALL = 15
@nb.njit(cache=True)
def _sum(o, x0, y0, x1, y1, hm=113):
    H, W = o.shape; h = r = m = q = 0
    if x0 < 0 or y0 < 0 or x1 >= W or y1 >= H: return -1, 0, 0, 0
    for y in range(y0, y1+1):
        for x in range(x0, x1+1):
            v = o[y, x]
            if v: h += (v & hm) != 0; r += (v >> 1) & 1; m += (v >> 2) & 1; q += (v >> 3) & 1
    return h, r, m, q
@nb.njit(cache=True)
def _disc(o, x, y, r, bit):
    H, W = o.shape
    for j in range(max(0, int(y-r)), min(H, int(y+r)+2)):
        for i in range(max(0, int(x-r)), min(W, int(x+r)+2)):
            if (i+.5-x)**2+(j+.5-y)**2 <= r*r: o[j, i] |= bit
@nb.njit(cache=True)
def _probe(o, x, y, r, hm=121):
    H, W = o.shape; h = b = m = 0; n = 0
    for j in range(int(y-r), int(y+r)+1):
        for i in range(int(x-r), int(x+r)+1):
            if j < 0 or i < 0 or j >= H or i >= W: return 99, 0, 0
            v = o[j, i]; h += (v & hm) != 0; b += (v >> 1) & 1; m += (v >> 2) & 1; n += 1
    return h, b/n, m/n
@nb.njit(cache=True)
def _line(o, P, r, bit):
    for k in range(len(P)-1):
        d = math.hypot(P[k+1, 0]-P[k, 0], P[k+1, 1]-P[k, 1]); n = max(1, int(d/max(r*.7, 1)))
        for i in range(n+1): _disc(o, P[k, 0]+(P[k+1, 0]-P[k, 0])*i/n, P[k, 1]+(P[k+1, 1]-P[k, 1])*i/n, r, bit)
@nb.njit(cache=True)
def _along(P, vis, blk, rib, W, dens):
    """best start index of a text of W steps on a line resampled to equal steps: blk hard steps, rib ribbon share; returns index, cost"""
    n = len(P); best = -1; bc = 1e9
    if n < W+2: return best, bc
    A = np.empty(n-1)
    for i in range(n-1): A[i] = math.atan2(P[i+1, 1]-P[i, 1], P[i+1, 0]-P[i, 0])
    st = max(1, W//24)
    for s in range(1, n-W-1, st):
        h = 0; v = 0; r = 0.; t = 0.; mx = 0.
        for i in range(s, s+W): h += blk[i]; v += vis[i]; r += rib[i]
        if h > 0 or v < .88*W: continue
        for i in range(s, s+W-1, 1):
            if i+6 < n-1:
                q = abs((A[i+6]-A[i]+math.pi) % (2*math.pi)-math.pi); mx = max(mx, q)
            t += abs((A[i+1]-A[i]+math.pi) % (2*math.pi)-math.pi)
        e = abs((A[s+W-2]-A[s]+math.pi) % (2*math.pi)-math.pi)
        if mx > .55 or e > 1.1 or t > 2.2: continue
        c = t*1.5+e+6*r/W+.8*abs(s+W/2-n/2)/n
        if c < bc: bc = c; best = s
    return best, bc
class Ground:
    """terrain height at points, 5 m model of Hong Kong first"""
    def __init__(s): s.ds = [rasterio.open(D+f) for f in ('dem_hk5.tif', 'dem_10.tif')]
    @functools.lru_cache(200)
    def _b(s, k, r, c): return s.ds[k].read(1, window=Window(c*512, r*512, 512, 512), boundless=True, fill_value=-9999)
    def __call__(s, x, y):
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float)); z = np.full(len(x), np.nan)
        for k, d in enumerate(s.ds):
            c, r = ~d.transform*(x, y); c = np.floor(c).astype(int); r = np.floor(r).astype(int); m = np.isnan(z) & (c >= 0) & (r >= 0) & (c < d.width) & (r < d.height); kk = (r//512)*100000+c//512
            for q in np.unique(kk[m]):
                i = m & (kk == q); b = s._b(k, int(q//100000), int(q % 100000)); v = b[r[i] % 512, c[i] % 512].astype(float); v[(v < -400) | ~np.isfinite(v)] = np.nan; z[i] = v
        return np.maximum(np.nan_to_num(z, nan=0.), 0.)
class ZMap:
    """height and object maps written by the renderer; unknown where a tile is missing"""
    def __init__(s, dirs, mm): s.mm = mm; s.t = [(d, json.load(open(d+'/manifest.json'))) for d in dirs if d and os.path.exists(d+'/manifest.json')]
    @functools.lru_cache(48)
    def _l(s, k, c, r, q):
        d, m = s.t[k]; f = f"{d}/{m['name'].split('_{')[0]}_{c}_{r}_{q}.png"
        if not os.path.exists(f): return None
        a = np.asarray(Image.open(f)); return a*.1-1000. if q == 'z' else a[..., 0] >> 4
    def look(s, x, y, q='z'):                          # x,y page mm of the product; value of the most detailed layer that has the tile
        x = np.atleast_1d(np.asarray(x, float)); y = np.atleast_1d(np.asarray(y, float)); out = np.full(len(x), np.nan)
        for k in range(len(s.t)):
            m = s.t[k][1]; px, py = s.mm(m, x, y); T = m['tile']; c = np.floor(px/T).astype(int); r = np.floor(py/T).astype(int); todo = np.isnan(out)
            for kk in {(a, b) for a, b in zip(c[todo].tolist(), r[todo].tolist())}:
                a = s._l(k, kk[0], kk[1], q)
                if a is None: continue
                i = todo & (c == kk[0]) & (r == kk[1]); out[i] = a[np.clip(((py[i]-kk[1]*T)/m['aux_div']).astype(int), 0, a.shape[0]-1), np.clip(((px[i]-kk[0]*T)/m['aux_div']).astype(int), 0, a.shape[1]-1)]
        out[out <= -999.9] = np.nan; return out
# ---- what appears at which scale: minimum rank at 1:5,000, 1:20,000, 1:100,000 (None = not shown), text size in mm at the same scales, colour, weight
N = None
SCR = dict(city=0, district=20, town=62, airport=40, island=62, peak=70, water=50, strait=45, bay=76, bridge=70, bld=74)      # lowest rank on the coarse screen levels
KIND = dict(
 city=((N, 80, 0), (0, 16, 11), 'place', 'B'), district=((N, 70, 0), (0, 9, 5.2), 'place', 'B'), town=((0, 0, 60), (7, 4.6, 2.9), 'place', 'B'), quarter=((40, 46, 72), (6, 3.6, 2.3), 'place', 'B'), hood=((0, 45, N), (5, 3, 2), 'place', 'M'),
 village=((0, 34, N), (3.8, 2.5, 1.7), 'place', 'M'), hamlet=((0, 24, N), (3, 2, 1.6), 'place', 'M'), locality=((0, 28, N), (2.8, 1.9, 0), 'place', 'M'),
 peak=((0, 24, 52), (2.8, 2.2, 1.7), 'hill', 'M'), saddle=((14, 24, N), (2.4, 1.9, 0), 'hill', 'M'), valley=((0, 30, N), (2.8, 2.2, 0), 'hill', 'M'), cave=((24, N, N), (2.2, 0, 0), 'hill', 'M'),
 strait=((0, 48, 66), (6, 4, 2.4), 'water', 'M'), bay=((0, 45, 55), (4.6, 2.8, 1.8), 'water', 'M'), water=((18, 27, 44), (3.2, 2.3, 1.7), 'water', 'M'),
 island=((0, 40, 58), (6, 4, 2.2), 'place', 'B'), islet=((0, 26, N), (3, 2, 1.6), 'place', 'M'), cape=((0, 32, N), (3, 2, 0), 'ink', 'M'), beach=((0, 32, N), (2.8, 2, 0), 'ink', 'M'),
 park=((14, 36, N), (2.9, 2.2, 1.6), 'park', 'M'), forest=((12, 30, N), (3.2, 2.3, 0), 'park', 'M'), golf=((0, 30, N), (3, 2.1, 0), 'park', 'M'), wetland=((0, 24, N), (3, 2.2, 0), 'park', 'M'), square=((33, 40, N), (2.6, 2, 0), 'ink', 'M'),
 campus=((20, 36, N), (2.6, 2, 0), 'ink', 'M'), hospital=((22, 34, N), (2.6, 2, 0), 'ink', 'M'), venue=((18, 36, N), (2.6, 2, 0), 'ink', 'M'), civic=((18, 47, N), (2.4, 1.9, 0), 'ink', 'M'), museum=((30, 46, N), (2.5, 1.9, 0), 'ink', 'M'),
 attraction=((24, 42, 62), (2.8, 2.1, 1.6), 'ink', 'M'), monument=((18, 34, N), (2.3, 1.9, 0), 'ink', 'M'), temple=((14, 30, N), (2.3, 1.9, 0), 'ink', 'M'), viewpoint=((14, 30, N), (2.2, 1.8, 0), 'ink', 'M'), lighthouse=((0, 24, N), (2.4, 1.9, 0), 'ink', 'M'), tower=((0, 24, N), (2.4, 1.9, 0), 'ink', 'M'),
 cemetery=((12, 30, N), (2.6, 2, 0), 'park', 'M'), estate=((12, 27, N), (2.6, 1.9, 0), 'ink', 'M'), works=((8, 24, N), (2.6, 1.9, 0), 'ink', 'M'), pier=((14, 32, N), (2.3, 1.9, 0), 'ink', 'M'), ferry=((0, 36, N), (2.5, 1.9, 0), 'ink', 'M'),
 port=((20, 40, N), (3.4, 2.6, 1.8), 'ink', 'M'), airport=((40, 58, 74), (4.4, 3.4, 2), 'ink', 'B'), bridge=((40, 48, 74), (3, 2.3, 1.7), 'ink', 'M'), bld=((23, 58, 125), (2.25, 1.9, 1.6), 'ink', 'M'))
PRI = dict(city=300, district=200, strait=62, island=60, airport=90, town=80, quarter=45, bridge=30, peak=30, bay=14, bld=0, estate=4, street=18, museum=4, port=30)
SCL = (5., 20., 100.)
def at(v, S, log=1):
    """value of a (1:5k, 1:20k, 1:100k) triple at scale S; None spreads to the nearer half"""
    t = math.log(S/5)/math.log(4); i, f = (0, t) if t <= 1 else (1, math.log(S/20)/math.log(5)); f = min(max(f, 0), 1); a, b = v[i], v[i+1]
    if a is None or b is None: return (a if f < .5 else b)
    return a+(b-a)*f
FULLW = {0xff10+i: 0x30+i for i in range(10)} | {0xff21+i: 0x41+i for i in range(26)}
GEN = re.compile(r'^(寫字樓|写字楼|辦公樓|办公楼|宿舍|食堂|饭堂|教学楼|教學樓|实验楼|综合楼|行政楼|体育馆|操场|停車場|会所|會所|裙楼|平台|大堂|禮堂|校門|正門|保安室|發射站|发射站|变电站|公园|公園|池塘|水库|鱼塘|无名|学校|工厂|厂房|车间|仓库|村委会|[第]?[一二三四五六七八九十\dA-Za-z]+(座|期|栋|幢|棟|號樓|号楼|楼|樓|号|號)$)')
def wrap(t, n, f):
    """t in at most n lines with the shortest longest line"""
    w = t.split(' '); n = min(n, len(w)); best = {(len(w), 0): (0., [])}
    @functools.lru_cache(None)
    def go(i, k):
        if i == len(w): return 0., ()
        if k == 1: l = ' '.join(w[i:]); return f(l), (l,)
        r = None
        for j in range(i+1, len(w)+1):
            l = ' '.join(w[i:j]); a, b = go(j, k-1); c = max(f(l), a)
            if r is None or c < r[0]-1e-6: r = (c, (l,)+b)
        return r
    return list(go(0, n)[1])
TRIVIA = re.compile('^鳥瞰角$|^龍景樓$|奧林匹克廣場|軍火庫|平台花園|休憩處|前地$')
FIT = (('[峽峡坳脊]$', ('saddle', 'valley', 'peak')), ('[灣湾洋海]$', ('bay', 'strait')), ('[江河溪]$', ('river', 'water')), ('[湖塘潭]$|水[库庫塘]$', ('water',)), ('[島岛洲]$', ('island', 'islet')), ('[橋桥]$', ('bridge',)))
CLS = 'district town quarter airport hospital campus museum port venue attraction village hood estate park golf cemetery wetland forest works civic square ferry pier bridge temple bld hamlet locality islet river water bay peak saddle valley'.split()
def fits(k, t):
    """how well a class suits a name: small is good"""
    if k == 'area': return 0
    for p, c in FIT:
        if k in c and re.search(p, t): return 1+c.index(k)
    if k in ('peak', 'river') and re.search('[山嶺岭峰頂顶崗岗涌坑瀝沥]$', t): return 12.5      # quarters are often called after a hill or stream and are better known than it
    return 10+CLS.index(k) if k in CLS else 90
def plain(s): return unicodedata.normalize('NFC', ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c)))
def rail():
    """rail.json; a stop on an open line where no train stops yet (in_service false) counts as under construction, and a station with nothing but such stops as well"""
    T = clean.stations(json.load(open(D+'rail.json')))
    for x in T['stations']:
        for l in x['lines']:
            if l.get('in_service') is False and l['status'] == 'O': l['status'] = 'U'; l['idle'] = True
        if x['status'] == 'O' and not any(l['status'] == 'O' for l in x['lines']): x['status'] = 'U'; x['idle'] = True
    return T
class Names(collections.defaultdict):
    """places by name; spellings that differ only in marks and spaces count as one"""
    def __getitem__(s, k): return super().__getitem__(clean.key(k))
    def get(s, k, d=None): return super().get(clean.key(k), d)
class Placer:
    def __init__(s, cfg):
        s.c = cfg; c = cfg['camera']; s.S = c['S']; s.cam = Camera(c.get('heading', 12), c.get('phi', 55), s.S, c.get('ve', 1.), c['u0'], c['v0']); s.W, s.H = cfg['size_mm']; s.g = cfg.get('grid_mm', .3); s.k = 1/s.g; s.tx = cfg.get('text', 1.); s.mask = cfg.get('modes', ALL); s.thinned = 0; s.solid = 0; s.rs = max(1., cfg.get('ribbon_mm', 2.4)/2.4) if s.S < 50 else 1.; s.up = cfg.get('station', (1., 1.))      # station names of the lines editions are larger, interchanges most
        os.makedirs(cfg['out'], exist_ok=True); s.o = np.zeros((int(s.H*s.k)+2, int(s.W*s.k)+2), 'u1')      # only touched parts take memory
        s.G = Ground(); s.words = []; s.out = []; s.names = Names(list); y_ = cfg.get('layers', {}); z_ = cfg.get('heights') or []; s.zb = ZMap([y_.get('base')]+z_, s.to_layer); s.zc = ZMap([y_.get('cut'), y_.get('base')]+z_, s.to_layer)      # heights: folders of other sheets that help where this one has no tiles yet
        cs = [(0, 0), (s.W, 0), (0, s.H), (s.W, s.H)]; e = [s.cam.ground(s.cam.u0+x*s.S, s.cam.v0-y*s.S, z) for x, y in cs for z in (0, 900)]; s.bb = min(a[0] for a in e), min(a[1] for a in e), max(a[0] for a in e), max(a[1] for a in e)
        T = rail(); s.rail = T; s.lines = {l['id']: l for l in T['lines']}; s.st = {x['id']: x for x in T['stations']}
    def to_layer(s, m, x, y): c = m['camera']; p = m['m_per_px']; return (s.cam.u0+x*s.S-c['u0'])/p, (c['v0']-s.cam.v0+y*s.S)/p
    def pg(s, x, y, z): u, v = s.cam.uv(x, y, z); return (u-s.cam.u0)/s.S, (s.cam.v0-v)/s.S
    def inside(s, x, y, m=0): return -m <= x <= s.W+m and -m <= y <= s.H+m
    def visible(s, x, y, z, tol=4., cut=0):
        q = (s.zc if cut else s.zb).look(x, y); return ~(q > np.asarray(z)+tol)
    def probe(s, x, y, r, op=1): return _probe(s.o, x, y, r, SC[s.sc][1] | (0 if s.sc == 2 or not op else OPEN))
    def test(s, b, pad=.35):
        k = s.k; x0, y0, x1, y1 = b
        if x0 < 1.2 or y0 < 1.2 or x1 > s.W-1.2 or y1 > s.H-1.2: return -1, 0, 0, 0
        h, r, m, q = _sum(s.o, int(math.floor((x0-pad)*k)), int(math.floor((y0-pad)*k)), int((x1+pad)*k), int((y1+pad)*k), SC[s.sc][1]); q = 0 if s.sc == 2 else q; a = max(1, (x1-x0+2*pad)*(y1-y0+2*pad)*k*k); return h, r/a, m/a, q
    def mark(s, b, pad=.15, bit=0): bit = bit or SC[s.sc][0]; k = s.k; s.o[max(0, int((b[1]-pad)*k)):int((b[3]+pad)*k)+1, max(0, int((b[0]-pad)*k)):int((b[2]+pad)*k)+1] |= bit
    def put(s, kind, prims, box, m=ALL, pl=0, id=None, rank=0): s.out.append(dict(k=kind, m=m, pl=pl, id=id, r=round(rank, 1), b=[round(v, 2) for v in box], p=prims))
    def termini(s, a):
        """where the trains behind an arrow go: every path of the line that leaves this way, and the branches it reaches (THROUGH)"""
        th = THROUGH.get(a['line']); name = lambda z: next((y['zh'], y['en']) for y in s.st.values() if y['zh'] == z and any(v['line'] == a['line'] for v in y['lines']))
        out = []; x = s.st.get(a['station']); l = next((l for l in x['lines'] if l['line'] == a['line']), None) if x else None
        for v in (l or {}).get('leaving') or []:
            if v['next'] != a.get('next') or v['status'] != a['status'] or v.get('ring') or v.get('beyond'): continue
            t = (v['term_zh'] or '', v['term_en'] or '')
            if th and t[0] == th[0] and v['status'] == 'O': t = name(th[3])      # from the branch the trains run on
            if any(t) and t not in out: out.append(t)
        if out and th and a['status'] == 'O' and th[1] in [t[0] for t in out]:
            p = s.rail['paths'][next(v['path'] for v in l['leaving'] if v['next'] == a.get('next') and v['term_zh'] == th[1])]['stations']; q = [s.st[i]['zh'] for i in p]; q = q if q[-1] == th[1] else q[::-1]
            if q.index(x['zh']) < q.index(th[0]): out.append(name(th[2]))
        return out[:3]
    # ---- obstacles
    def network(s):
        V = np.load(D+'rail_verts.npy', mmap_mode='r'); rw = s.c.get('ribbon_mm', 2.4); s.markers = collections.defaultdict(list); s.arrows = []
        for t in s.rail['tracks']:
            a, n = t['v0'], t['nv']; p = np.asarray(V[a:a+n], 'f8')
            if p[:, 0].max() < s.bb[0] or p[:, 0].min() > s.bb[2] or p[:, 1].max() < s.bb[1] or p[:, 1].min() > s.bb[3]: continue
            q = np.stack(s.pg(p[:, 0], p[:, 1], p[:, 2]), 1)*s.k; _line(s.o, q, rw/2*s.k, RIB)
        s.cuts = {}; s.hide = []; own = {l['slug']: i for i, x in s.st.items() for l in x['lines'] if l.get('slug')}; XY = np.array([x['xy'] for x in s.st.values()]); ids = list(s.st)
        for f in sorted(glob.glob(A+'data/stations/mesh/*_cut.json')) if s.S < 30 and not s.c.get('quiet') else []:      # openings are not drawn on smaller scales
            c = json.load(open(f)); sl = os.path.basename(f)[:-9]; rings = [np.array(r) for r in _rings(c.get('lip') or [])]; rings = [r for r in rings if len(r) > 2]
            if not rings or not (s.bb[0]-400 < rings[0][0][0] < s.bb[2]+400 and s.bb[1]-400 < rings[0][0][1] < s.bb[3]+400): continue
            i = own.get(sl)
            if i is None: q = np.concatenate([np.array(r) for r in _rings(c['footprint'])]).mean(0) if c.get('footprint') else rings[0].mean(0); d = np.hypot(*(XY-q).T); i = ids[int(d.argmin())] if d.min() < 200 else None
            pol = []
            for r in rings:
                z = s.st[i]['ground'] if i else float(s.G(*r.mean(0))[0]); p = np.stack(s.pg(r[:, 0], r[:, 1], z), 1); (s.inside(*p.mean(0), 60) and pol.append(p))
            if not pol: continue
            s.hide += c.get('hide_xy') or []
            if i: s.cuts.setdefault(i, dict(slug=sl, pol=[]))['pol'] += pol
            for p in pol: _fill(s.o, p*s.k, OPEN)
        seen = set()
        s.term = collections.defaultdict(list)             # termini behind one arrow: two where the line branches further on
        def two(key, a):
            for t in s.termini(a):
                if t not in s.term[key]: s.term[key].append(t)
            if s.term[key]: return
            t = clean.FULL.get(a.get('term_zh'), (a.get('term_zh') or '', a.get('term_en') or ''))
            if not t[0] and not t[1]:                  # ring line: the next station
                x = s.st.get(a.get('next')); t = (x['zh'], x['en']) if x else t
            if any(t) and t not in s.term[key]: s.term[key].append(t)
        s.acut = {}; y_ = s.c.get('layers', {})                  # cut-aways move arrows to the edge of the opening
        for d, cut in [(d, u) for d, u in ((y_.get('net') or y_.get('base'), 0), (y_.get('net_cut') or y_.get('cut'), 1)) if d]:
            q = f'{os.path.dirname(d)}/anchors_{os.path.basename(d)}.json'; fa = [q] if os.path.exists(q) else sorted(glob.glob(d+'/anchors*.json'))      # one list for the whole wall beside its folders
            if not fa: continue
            m = json.load(open((d if os.path.exists(d+'/manifest.json') else y_['base'])+'/manifest.json')); c = m['camera']; p = m['m_per_px']; f = lambda q: (((q[0]*p+c['u0'])-s.cam.u0)/s.S, (s.cam.v0-(c['v0']-q[1]*p))/s.S)
            for a in (q for g in fa for q in json.load(open(g))):
                if a['type'] == 'marker':
                    if cut: continue
                    A_, B_ = f(a['a']), f(a['b']); key = (a['station'], round(A_[0]), round(A_[1]))
                    if key in seen: continue
                    seen.add(key); s.markers[a['station']].append((A_, B_, a['z'], a['status'], _tree([((u-s.cam.u0)/s.S, (s.cam.v0-v)/s.S) for u, v in a.get('nodes') or []]) or [(A_, B_)]))
                else:
                    if a.get('drawn') is False: continue            # no arrow in the picture, no tag
                    P_ = f(a['px']); key = (a['station'], a['line'], a['dir'], a.get('next')); two(key, a)
                    if cut:
                        s.acut.setdefault(key, P_)
                        if key not in seen: seen.add(key); s.arrows.append(dict(a, key=key, p=P_, only=1, to=[a['to'][0], -a['to'][1]]))      # shown in the opened picture alone
                        continue
                    if key in seen: continue
                    seen.add(key); s.arrows.append(dict(a, key=key, p=P_, to=[a['to'][0], -a['to'][1]]))   # page y runs down
        if s.S < 50:
            got = {a['key'] for a in s.arrows}; ren = {k[0] for k in got} | {k[0] for k in s.acut}
            for i, x in s.st.items():
                if i in ren or x['status'] == 'P' and 0: continue
                for l in x['lines']:
                    if s.lines[l['line']]['cls'] in ('tram', 'lrt') or l.get('in_service') is False: continue
                    for e in l.get('leaving') or []:
                        if not e.get('ahead') or not l.get('stops'): continue
                        a, b = s.pg(*e['xy'], l['stops'][0]['z']), s.pg(*e['ahead']); d = math.hypot(b[0]-a[0], b[1]-a[1]); k = (i, l['line'], e['dir'], e.get('next')); two(k, dict(e, station=i, line=l['line']))
                        if d > .1 and s.inside(*b) and k not in got: got.add(k); s.arrows.append(dict(key=k, station=i, line=l['line'], dir=e['dir'], status=max((x['status'], e['status']), key='OUP'.index), next=e.get('next'), term=e.get('term'), term_zh=e.get('term_zh'), term_en=e.get('term_en'), beyond=e.get('beyond'), z=e['ahead'][2], p=(float(b[0]), float(b[1])), to=[float(b[0]-a[0])/d, float(b[1]-a[1])/d]))
        for i, x in s.st.items():                      # not rendered here: marker at the track points of the lines
            if i in s.markers: continue
            for l in x['lines']:
                q = l.get('stops') or []
                if q: X = np.mean([a['xy'] for a in q], 0); z = np.mean([a['z'] for a in q]); P_ = tuple(float(v) for v in s.pg(X[0], X[1], z)); s.markers[i].append((P_, P_, z, l['status'], [(P_, P_)]))
        if s.S > 140:                                  # small scales: only interchanges of three or more lines, then none
            n_ = {i: len({l['line'] for l in x['lines'] if l['status'] != 'P'}) for i, x in s.st.items()}; s.markers = collections.defaultdict(list, {i: v for i, v in s.markers.items() if s.S < 300 and n_[i] >= 3})
        if s.c.get('thin'):                                # every station as a small dot, names only for the main ones
            s.small = {}; s.o &= 255-RIB
            for i, v in s.markers.items():
                Q = np.array([p for m in v for e in m[4] for p in e]); o = s.pg(*s.st[i]['xy'], s.st[i]['ground']); q = Q[np.hypot(Q[:, 0]-o[0], Q[:, 1]-o[1]).argmin()]
                if s.inside(*q, -1): s.small[i] = (round(float(q[0]), 2), round(float(q[1]), 2)); _disc(s.o, q[0]*s.k, q[1]*s.k, .6*s.k, RIB)
            s.markers = collections.defaultdict(list, {i: v for i, v in s.markers.items() if s.st[i]['zh'] in RAILST or any(s.lines[l['line']]['cls'] == 'hsr' for l in s.st[i]['lines'])})
        k = s.k
        for i, v in s.markers.items():
            q = s.pg(*s.st[i]['xy'], s.st[i]['ground']); n_ = [m for m in v if math.hypot(m[0][0]-q[0], m[0][1]-q[1]) < 3500/s.S]
            if n_: v[:] = n_
        def cap(p):                                    # stops more than 450 m apart are separate places: no common capsule
            t = _tree(p); lim = 450/s.S; e = [q for q in t if math.dist(*q) <= lim]; u = {q for k in e for q in k}; return e+[(q, q) for q in p if q not in u]
        s.core = {}; s.caps = {}                                    # one capsule per station: links between all its stops, without and with the planned ones
        for i, v in s.markers.items():
            q = {}
            for m in sorted(v, key=lambda m: 'OUP'.index(m[3])):
                for e in m[4]:
                    for p in e: q.setdefault((round(float(p[0]), 2), round(float(p[1]), 2)), m[3])
            a = [p for p, t in q.items() if t != 'P']; s.caps[i] = cap(a or list(q)), (cap(list(q)) if a and len(a) < len(q) else None)
            g = []                                     # the name stands at the part with most stops, then at the one nearest to the station point
            for e in s.caps[i][0]: h = [c for c in g if any(p in d for d in c for p in e)]; g = [c for c in g if c not in h]+[[d for c in h for d in c]+[e]]
            o = s.pg(*s.st[i]['xy'], s.st[i]['ground']); s.core[i] = max(g, key=lambda c: (len({p for e in c for p in e}), -min(math.dist(p, o) for e in c for p in e)))
            for t in s.caps[i]:
                for e in t or (): _line(s.o, np.array(e)*k, 1.7*s.rs*k if s.S < 50 else .75*k, HB if i in s.cuts else HARD)      # no marker in an opening
        if s.S < 50:
            for a in s.arrows:
                d = np.array([a['to'][0], a['to'][1]])
                for p in (a['p'], s.acut.get(a['key'])):
                    if p: p = np.array(p); _line(s.o, np.array([p-d*2.6, p+d*2.6])*k, 2.*k, HARD)
    # ---- railway labels
    def badge(s, l, x, y, h, st, reg=0):
        """line badge at x,y (left, top), height h; returns primitives, width"""
        t = l['badge']; c = full(l['colour'])
        if not t: return [], 0
        t, _, t2 = t.partition('|'); fs = h*.76; w1 = width(t, fs, reg, 'B'); w = max(w1+(fs*.3+width(t2, fs*.76, 0, 'M') if t2 else 0)+h*.5, h*1.12); st = {'O': 0, 'U': 1, 'P': 2}[st]; sw = h*.1
        r = ['r', x+(sw/2 if st else 0), y+(sw/2 if st else 0), w-(sw if st else 0), h-(sw if st else 0), h*.16, 'plate' if st else c, c if st else None, sw if st else 0, [h*.22, h*.14] if st == 2 else None]
        x1 = x+h*.25 if t2 else x+(w-w1)/2; k = 'ink' if st else on(c); return [r, ['t', x1, y+h*.5+fs*.365, fs, 'B', reg, t, k, 0, None]]+([['t', x1+w1+fs*.3, y+h*.5+fs*.365, fs*.76, 'M', 0, t2, k, 0, None]] if t2 else []), w
    def exits(s):
        import pyarrow.parquet as pq
        E = pq.read_table(D+'entrances.parquet').to_pylist(); sur = [e for e in E if e.get('ref') and e.get('z') is not None]; tree = {}
        for e in sur: tree.setdefault((round(e['x']/100), round(e['y']/100)), []).append(e)
        h = 2.2*s.tx; done = []
        for i, x in s.st.items():
            L_ = []
            for e in x.get('entrances') or []:
                r = (e.get('ref') or '').strip().upper().replace('出口', '').replace('口', '')
                if not re.fullmatch(r'[A-Z]{0,2}\d{0,2}[A-Z]?', r) or not r: continue
                X, Y = e['xy']; z = None
                for a in range(-1, 2):
                    for b in range(-1, 2):
                        for q in tree.get((round(X/100)+a, round(Y/100)+b), []):
                            if q['ref'].upper() == r and math.hypot(q['x']-X, q['y']-Y) < 45: z = q['z'], q['x'], q['y']
                if z: z, X, Y = z
                else: z = float(s.G(X, Y)[0])
                if any(q[0] == r and math.hypot(q[1]-X, q[2]-Y) < 70 for q in L_): continue
                L_.append((r, X, Y, z))
            sl = next((l['slug'] for l in x['lines'] if l.get('slug')), None); f = A+f'data/stations/{sl}.json'
            if sl and os.path.exists(f):
                q = json.load(open(f)); of = [(str(e['no']).upper(), q['ox']+e['xy'][0], q['oy']+e['xy'][1], v['z']) for v in q.get('levels', []) if not v.get('underground') for e in v.get('exits') or [] if e.get('no')]
                L_ = [e for e in L_ if not any((o[0] == e[0] or o[0].rstrip('0123456789') == e[0]) and math.hypot(o[1]-e[1], o[2]-e[2]) < 90 for o in of)]+[o for o in of if len(o[0]) <= 3]
            for r, X, Y, z in sorted(L_, key=lambda e: (e[0], abs(e[3]-float(s.G(e[1], e[2])[0])))):
                if any(q[0] == r and math.hypot(q[1]-X, q[2]-Y) < 90 for q in done): continue      # several doors or levels of one exit, or an exit of two joined stations
                done.append((r, X, Y)); px, py = map(float, s.pg(X, Y, z))
                if not s.inside(px, py, -h): continue
                fs = h*.72; w = max(width(r, fs, 0, 'B')+h*.42, h); best = None
                for dx, dy in [(0, 0), (0, -1.5), (1.5, 0), (-1.5, 0), (0, 1.5), (2.4, -2.4), (-2.4, -2.4), (0, -3.2), (3.2, 0), (-3.2, 0), (2.4, 2.4), (-2.4, 2.4), (0, 3.4), (4.5, 0), (-4.5, 0), (0, -5)]:
                    b = (px+dx-w/2, py+dy-h/2, px+dx+w/2, py+dy+h/2); t = s.test(b, .1)
                    if t[0]: continue
                    c = math.hypot(dx, dy)
                    if best is None or c < best[0]: best = c, b
                if not best: continue
                c, b = best; s.mark(b, .1); hid = [not bool(s.visible(px, py, z, 6., q)[0]) for q in (0, 1)]
                for hd, md in ([(hid[0], ALL)] if hid[0] == hid[1] else [(hid[0], L0 | R0), (hid[1], L | R)]):
                    C = ('exith', 'exithb', 'whiteh') if hd else ('exit', 'exitb', 'white'); pr = [['l', C[0], .25, [[px, py], [(b[0]+b[2])/2, (b[1]+b[3])/2]]]] if c > 1.6 else []
                    pr += [['r', b[0], b[1], w, h, h*.16, C[0], C[1], .16, None], ['t', b[0]+(w-width(r, fs, 0, 'B'))/2, b[1]+h/2+fs*.365, fs, 'B', 0, r, C[2], 0, None]]
                    s.put('exit', pr, b, m=md, pl=1 if x['status'] == 'P' else 0, id=i, rank=20)
    def platforms(s):
        """two numbers on every platform edge; first one for each platform, then the second"""
        s.sc = 1; n = 61; d = 2.25*s.tx; fs = d*.72; job = []
        for i, x in s.st.items():
            if i not in s.cuts: continue
            tr = s.trains(s.cuts[i]['slug'])
            for l in x['lines']:
                c = full(s.lines[l['line']]['colour']); seen = set()
                for p in l.get('platforms') or []:
                    r = str(p.get('ref') or '')
                    q = p.get('edge') or next((k['line'] for k in p.get('edges') or [] if len(k['line']) > 1), None) if len(p.get('edges') or []) < 2 else None      # one number on an island of two tracks says nothing
                    if not r or len(r) > 3 or not q or r in seen: continue
                    seen.add(r); e = np.array(q, float); t = np.r_[0, np.cumsum(np.hypot(*np.diff(e, axis=0).T))]; q = np.linspace(0, t[-1], n); ex, ey = np.interp(q, t, e[:, 0]), np.interp(q, t, e[:, 1])
                    if p.get('track_centre') and len(e) > 1:       # 3.5 or 6.5 m from the edge onto the platform, away from the train
                        c_ = np.array(p['track_centre'], float); a_, b_ = c_[0], c_[-1]; u_ = (b_-a_)/max(np.hypot(*(b_-a_)), 1e-6); w_ = np.array([-u_[1], u_[0]]); sg = np.sign(((np.array([ex.mean(), ey.mean()])-c_.mean(0))*w_).sum()); ex = ex+w_[0]*sg*3.5; ey = ey+w_[1]*sg*3.5; in_ = w_*sg*3.
                    else: in_ = None
                    px, py = s.pg(ex, ey, p['z']+1.)
                    if not any(s.inside(a, b, -d) for a, b in zip(px, py)): continue
                    if in_ is not None:
                        p2, q2 = s.pg(ex+in_[0], ey+in_[1], p['z']+1.); w2 = np.array([tr(a, b, d/2)+.1 < tr(a2, b2, d/2) for a, b, a2, b2 in zip(p2, q2, px, py)]); px = np.where(w2, p2, px); py = np.where(w2, q2, py)
                    job.append(dict(i=i, r=r, c=c, px=px, py=py, v=s.visible(px, py, p['z']+1., 1.5, 1), len=t[-1]/s.S, at=[], tr=[tr(a, b, d/2) for a, b in zip(px, py)]))
        for rnd in (0, 1):
            for w in sorted(job, key=lambda w: w['v'].sum()):      # the least visible edge chooses first
                if rnd and (w['len'] < 30 or not w['at']): continue
                best = None
                for j in range(n):
                    x, y, f = w['px'][j], w['py'][j], j/(n-1)
                    if not .04 < f < .96 or not s.inside(x, y, -d): continue
                    if rnd and (abs(f-w['at'][0]) < .35 or not w['v'][j]): continue
                    if w['tr'][j] > (.6, .3)[rnd]: continue         # not on a train
                    k = (0 if w['v'][j] else 3)+min(abs(f-.22), abs(f-.78))+2.5*w['tr'][j]
                    if best and k >= best[0]: continue
                    b = (float(x-d/2), float(y-d/2), float(x+d/2), float(y+d/2))
                    if not s.test(b, .1)[0]: best = k, b, f
                if not best: s.lost['platform'] += not rnd; continue
                _, b, f = best; w['at'].append(f); r = w['r']; tw = width(r, fs, 0, 'B'); s.mark(b, .1); s.put('platform', [['c', b[0]+d/2, b[1]+d/2, d/2, w['c'], 'white', .2], ['t', b[0]+(d-tw)/2, b[1]+d/2+fs*.365, fs, 'B', 0, r, on(w['c']), 0, None]], b, m=L | R, id=w['i'], rank=10)
        s.sc = 0
    def trains(s, slug):
        """function: share of a disc at x,y with radius r (page mm) that covers a train of the opened station"""
        try: z = np.load(A+f'data/stations/mesh/{slug}.npz')
        except FileNotFoundError: return lambda x, y, r: 0.
        f = z['f'][z['part'] == 3]
        if not len(f): return lambda x, y, r: 0.
        from PIL import Image, ImageDraw
        v = z['v'][f].reshape(-1, 3).astype('f8'); o = z['o']; x, y = s.pg(v[:, 0]+o[0], v[:, 1]+o[1], v[:, 2]); q = 6.; x0, y0 = x.min()-3, y.min()-3; im = Image.new('L', (int((x.max()-x0+3)*q)+1, int((y.max()-y0+3)*q)+1)); d = ImageDraw.Draw(im); T = np.stack([(x-x0)*q, (y-y0)*q], 1).reshape(-1, 6)
        for t in T.tolist(): d.polygon(t, fill=1)
        a = np.asarray(im)
        def cov(x, y, r):
            i, j = int((x-r-x0)*q), int((y-r-y0)*q); n = int(2*r*q)+1; w = a[max(j, 0):max(j+n, 0), max(i, 0):max(i+n, 0)]; return float(w.sum())/(n*n)
        return cov
    def incut(s, p):
        d = s.c.get('layers', {}).get('cut')
        if d and os.path.exists(f'{os.path.dirname(d)}/anchors_cut.json'):      # wall: its sections are drawn one after the other; a tile has a cut picture when an opening touches it
            m = json.load(open(s.c['layers']['base']+'/manifest.json')); n = m['tile']; t = lambda x, y: [np.floor(v/n).astype(int) for v in s.to_layer(m, np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)))]; c, r = (int(v[0]) for v in t(p[0], p[1]))
            for v in s.cuts.values():
                for q in v['pol']:
                    a, b = t(q[:, 0], q[:, 1])
                    if a.min() <= c <= a.max() and b.min() <= r <= b.max(): return True
            return False
        if not d or not os.path.exists(d+'/manifest.json'): return False
        m = json.load(open(d+'/manifest.json')); x, y = s.to_layer(m, np.array([p[0]]), np.array([p[1]])); return os.path.exists(f"{d}/cut_{int(x[0]//m['tile'])}_{int(y[0]//m['tile'])}_z.png")
    def unlab(s, i):
        """take the name of a small station away again; stations() tries it once more elsewhere"""
        b, o, x = s.slab.pop(i); k = s.k; q = {id(v) for v in o}; s.out = [v for v in s.out if id(v) not in q]; s.pushed.append(x)
        s.o[max(0, int((b[1]-.3)*k)):int((b[3]+.3)*k)+1, max(0, int((b[0]-.3)*k)):int((b[2]+.3)*k)+1] &= 255-EV
        for n in (x['zh'], x['en']): s.stn[n] = [p for p in s.stn[n] if abs(p[0]-(b[0]+b[2])/2) > .01]
        for v in s.slab.values():                      # neighbours keep their margin
            if v[0][0] < b[2]+1 and v[0][2] > b[0]-1 and v[0][1] < b[3]+1 and v[0][3] > b[1]-1: s.mark(v[0], .3, EV)
    def tags(s, part=None):
        """part: 1 the interchanges, before the plates of the stations; 0 all others"""
        h1 = 2.5*s.tx; h2 = 1.85*s.tx; pad = .6*s.tx; OFF = (.3, 1.6, 3.2, 5.5, 8., 11., 14.5, 18.)
        jobs = []; s.arrows = [a for a in s.arrows if s.inside(*a['p'], 4)]
        for a in s.arrows:
            c = s.acut.get(a['key'])
            if a.get('only'): jobs.append((a, R, None))
            elif c and math.hypot(c[0]-a['p'][0], c[1]-a['p'][1]) > 1.2: jobs += [(dict(a, p=c), R, a['p']), (a, R0, None)]
            else: jobs.append((a, R | R0 if c or not s.incut(a['p']) else R0, None))      # no arrow in the opened picture
        if s.c.get('r0names'): jobs = [(a, md & ~R0, None) for a, md, p0 in jobs if md & ~R0]      # the city without lines names its stations and nothing else
        if 14 < s.S < 30: return s.chips([(a, bool(p0) or bool(a.get('only'))) for a, md, p0 in jobs if md & R], part)
        shared = set()
        for a, md, p0 in jobs:
            if md == R0 and a['key'] in shared: continue
            s.sc = 1 if md == R and not (p0 and math.hypot(p0[0]-a['p'][0], p0[1]-a['p'][1]) < 22) else 2 if md == R0 and s.cuts else 0
            l = s.lines[a['line']]; reg = 1 if l['system'] in ('HK', 'MO') else 0; c = full(l['colour']); fg = on(c); tm = s.term[a['key']]; zh, en = (' / '.join(t[k] for t in tm if t[k]) for k in (0, 1))
            if not zh and not en: continue
            x = s.st.get(a['station']); reg = 1 if x and s.reg(x) else 0
            for z_ in (1., .8):                        # without room: a smaller plate, farther away
                h1 = 2.5*s.tx*z_; h2 = 1.85*s.tx*z_; pad = .6*s.tx*z_
                w = max(width(zh, h1, reg, 'B'), width(en, h2, reg, 'M')); H = pad*1.3+h1+h2*1.12; bh = h1*1.2; bt, _, b2 = l['badge'].partition('|'); fs = bh*.76; bw = max(width(bt, fs, reg, 'B')+bh*.5, bh*1.12) if bt else 0; f2 = h2*.86; bw = max(bw, width(b2, f2, 0, 'M')+bh*.5) if b2 else bw; aw = h1*1.05; W = w+2*pad+(bw+pad if bt else 0)+aw+pad; p = np.array(a['p']); d = np.array(a['to'], float); d /= np.hypot(*d)+1e-9; nrm = np.array([-d[1], d[0]]); best = None
                oth = np.array([q['p'] for q in s.arrows if q is not a]) if len(s.arrows) > 1 else np.zeros((0, 2))
                for pd, offs, top in ((.3, OFF, 19), (0., OFF, 19), (.15, (18., 22., 26., 31., 37.) if z_ == 1 else (3., 8., 14., 20., 26., 33., 41., 50., 60.), 50 if z_ == 1 else 75)):      # last try: farther away on a leader
                    for an in range(24):
                        ux = np.array([math.cos(an*math.pi/12), math.sin(an*math.pi/12)]); al = float(ux@d); r0 = 2.2+1.3*abs(al)
                        for off in offs:
                            e = min((W/2)/max(abs(ux[0]), 1e-6), (H/2)/max(abs(ux[1]), 1e-6)); cx, cy = p+ux*(e+r0+off); b = (cx-W/2, cy-H/2, cx+W/2, cy+H/2); T = s.test(b, pd)
                            if T[0] or T[3]: continue
                            gd = lambda Q: np.hypot(np.maximum(np.maximum(b[0]-Q[..., 0], Q[..., 0]-b[2]), 0), np.maximum(np.maximum(b[1]-Q[..., 1], Q[..., 1]-b[3]), 0)); near = len(oth) and gd(oth).min() < gd(p)+.4
                            k = off*.7+(1-al)*.7+T[1]*1.2+T[2]*1.+(5 if near else 0)
                            if best is None or k < best[0]:
                                q = np.array([min(max(p[0], b[0]), b[2]), min(max(p[1], b[1]), b[3])]); dl = math.hypot(*(q-p))
                                if dl > 5.5: k += 1+sum((4 if top > 19 else 0)*(s.probe(*((p+(q-p)*u/dl)*s.k), 1, 0)[0] > 0)+(s.probe(*((p+(q-p)*u/dl)*s.k), 1)[0] > 0)*(.6 if top > 19 else 4) for u in np.arange(4.4, dl-.6, .6))
                            if best is None or k < best[0]: best = k, b
                    if best and best[0] <= top: break
                    best = None
                if best: break
            if not best: s.lost['tag'] += 1; s.losttag = getattr(s, 'losttag', [])+[(a['line'], x and x['zh'], tm[0][0])]; continue
            b = tuple(float(v) for v in best[1]); x0 = b[0]+pad; pr = [['r', b[0], b[1], W, H, .5*s.tx, c, 'white', .18, None]]
            if b2: bh = H-pad*1.2; pr += [['r', x0, b[1]+pad*.6, bw, bh, h1*.19, 'white', None, 0, None], ['t', x0+(bw-width(bt, fs, reg, 'B'))/2, b[1]+pad*.65+h1*.9, fs, 'B', reg, bt, 'black', 0, None], ['t', x0+(bw-width(b2, f2, 0, 'M'))/2, b[1]+pad*.65+h1+h2*.86, f2, 'M', 0, b2, 'black', 0, None]]; x0 += bw+pad
            elif bt: pr += [['r', x0, b[1]+(H-bh)/2, bw, bh, bh*.16, 'white', None, 0, None], ['t', x0+(bw-width(bt, fs, reg, 'B'))/2, b[1]+H/2+fs*.365, fs, 'B', reg, bt, 'black', 0, None]]; x0 += bw+pad
            pr += [['t', x0, b[1]+pad*.55+h1*.88, h1, 'B', reg, zh, fg, 0, None], ['t', x0, b[1]+pad*.55+h1+h2*.93, h2, 'M', reg, en, fg, 0, None]]
            ac = np.array([b[2]-pad-aw/2, (b[1]+b[3])/2]); nd = np.array([-d[1], d[0]]); pr.append(['p', fg, None, 0, [(ac+d*u*aw*.5+nd*v*aw*.5).tolist() for u, v in ((1, 0), (-.8, .75), (-.35, 0), (-.8, -.75))]])
            q = [min(max(a['p'][0], b[0]), b[2]), min(max(a['p'][1], b[1]), b[3])]; dl = math.hypot(q[0]-a['p'][0], q[1]-a['p'][1])
            if dl > 5.5: e = [a['p'][0]+(q[0]-a['p'][0])*2.6/dl, a['p'][1]+(q[1]-a['p'][1])*2.6/dl]; _line(s.o, np.array([e, q])*s.k, .6*s.k, SC[s.sc][0]); s.put('leader', [['l', 'white', .8, [e, q]], ['c', *e, .75, 'white', None, 0], ['l', c, .45, [e, q]], ['c', *e, .55, c, None, 0]], b, m=md, pl=1 if a['status'] == 'P' else 0, id=a['station'], rank=30)
            if p0 and s.sc == 1:                       # was only tested among the names of the opened picture
                s.sc = 2; T = s.test(b, .15); p0 = None if T[0] else p0; s.sc = 0 if p0 else 1
            if p0:                                     # the same plate without cut-aways, when its arrow is near too
                q = [min(max(p0[0], b[0]), b[2]), min(max(p0[1], b[1]), b[3])]; d0 = math.hypot(q[0]-p0[0], q[1]-p0[1])
                if d0 < 5.5: md = R | R0
                elif d0 < 22:
                    e = [p0[0]+(q[0]-p0[0])*2.6/d0, p0[1]+(q[1]-p0[1])*2.6/d0]
                    if sum(s.probe(*((np.array(e)+(np.array(q)-e)*u)*s.k), 1)[0] > 0 for u in np.linspace(.1, .9, 12)) < 2: _line(s.o, np.array([e, q])*s.k, .6*s.k, SC[s.sc][0]); s.put('leader', [['l', 'white', .8, [e, q]], ['c', *e, .75, 'white', None, 0], ['l', c, .45, [e, q]], ['c', *e, .55, c, None, 0]], b, m=R0, pl=1 if a['status'] == 'P' else 0, id=a['station'], rank=30); md = R | R0
                if md != R: shared.add(a['key'])
            if a['status'] != 'O': B0 = next(v for v in pr if v[0] == 'r'); B0[6:8] = ['plate', c]; B0[8] = .4; B0[9] = [1.2, .7] if a['status'] == 'P' else None; [v.__setitem__(7, 'ink') for v in [v for v in pr if v[0] == 't'][2 if b2 else 1 if bt else 0:]]; pr[-1][1] = 'ink' if pr[-1][0] == 'p' else pr[-1][1]
            s.mark(b, .2); s.put('tag', pr, b, m=md, pl=1 if a['status'] == 'P' else 0, id=a['station'], rank=30)
        s.sc = 0
    def chips(s, jobs, part=None):
        """wall, picture without ribbons: line code and arrow right beside the arrow of the picture, at most 5 mm away; one chip with a double arrow where there is no room for both directions"""
        H = 3.2*s.tx; fs = H*.74; pad = H*.26; aw = H*.62; G = {}; A_ = np.array([a['p'] for a, _ in jobs]); n2 = 0; lost = []; jobs = [q for q in jobs if part is None or part == (q[0]['station'] in s.st and nl(s.st[q[0]['station']]) > 1 and s.lines[q[0]['line']]['cls'] not in ('lrt', 'tram'))]; FAR = 14. if part else 5.
        for a, cut in jobs: G.setdefault((a['station'], a['line'], a['status']), []).append((a, cut))
        def look(P, ax, W, near, far):
            """best place of a chip beside one of the points P; ax: direction of the line there"""
            best = None
            for p, d in zip(P, ax):
                nrm = np.array([-d[1], d[0]]); e = (abs(nrm[0])*W+abs(nrm[1])*H)/2
                for sg in (1, -1):
                    for g in (.9, 1.5, 2.2, 3., 4., 5., 6.5, 8., 10., 12.):
                        if g > far: break
                        for u in (0, 1.5, -1.5, 3, -3, 5, -5, 7, -7)+((9, -9, 11, -11) if far > 5 else ()):
                            c = p+nrm*sg*(e+g)+d*u; b = (c[0]-W/2, c[1]-H/2, c[0]+W/2, c[1]+H/2); q = np.array([min(max(p[0], b[0]), b[2]), min(max(p[1], b[1]), b[3])]); dl = math.hypot(*(q-p))
                            if dl > far: continue
                            k = dl+abs(u)*.12
                            if best and k >= best[0]: continue
                            T = s.test(b, .15)
                            if T[0] or T[3]: continue
                            m = np.hypot(np.maximum(np.maximum(b[0]-A_[:, 0], A_[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-A_[:, 1], A_[:, 1]-b[3]), 0)); v = m < .8; u_ = np.linspace(.15, 1, 24)[:, None]; w_ = ((p+(q-p)*u_)*s.k).astype(int); k += 4*(dl > 2.3 and bool((s.o[np.clip(w_[:, 1], 0, s.o.shape[0]-1), np.clip(w_[:, 0], 0, s.o.shape[1]-1)] & OPEN).any()))+3*v.sum()+T[1]*1.2+T[2]      # no arrow of the picture under a chip
                            if best is None or k < best[0]: best = k, b, p, q, dl
            return best
        for (i, li, st), J in sorted(G.items(), key=lambda q: ('OUP'.index(q[0][2]), q[0][0], q[0][1])):
            l = s.lines[li]; c = full(l['colour']); bt = (l['badge'] or clean.BADGE.get(li, '') or l['zh'].split(' ')[0]).partition('|')[0]; op = st == 'O'; ink = on(c) if op else 'ink'; tw = width(bt, fs, 0, 'B'); todo = []; J = sorted(J, key=lambda q: str(q[0]['key'])); used = set(); D = [np.array(a['to'], float)/(np.hypot(*a['to'])+1e-9) for a, _ in J]; P = [np.array(a['p'], float) for a, _ in J]
            for u in range(len(J)):                    # opposite directions belong together
                if u in used: continue
                v = min((v for v in range(u+1, len(J)) if v not in used), key=lambda v: float(D[u]@D[v]), default=None); v = v if v is not None and D[u]@D[v] < -.3 else None; used |= {u, v}; todo.append((u, v))
            def lay(best, d, both, cut):
                k, b, p, q, dl = best; x0 = b[0]+pad; pr = [['r', *(round(z, 2) for z in b[:2]), b[2]-b[0], H, H*.16, c if op else 'plate', None if op else c, 0 if op else .35, [1., .6] if st == 'P' else None], ['t', x0, b[1]+H/2+fs*.362, fs, 'B', 0, bt, ink, 0, None]]
                m = np.array([b[2]-pad*.8-(aw*(1.6 if both else 1))/2, (b[1]+b[3])/2]); nd = np.array([-d[1], d[0]]); L_ = aw*(.8 if both else .55)
                pr.append(['p', ink, None, 0, [(m+d*x*L_+nd*y*aw*.5).tolist() for x, y in (((1, 0), (.25, 1), (.25, .3), (-.25, .3), (-.25, 1), (-1, 0), (-.25, -1), (-.25, -.3), (.25, -.3), (.25, -1)) if both else ((1, 0), (-.8, .9), (-.35, 0), (-.8, -.9)))]])
                if dl > 2.3: e = p+(q-p)*1.2/dl; s.put('leader', [['l', 'white', .7, [e.tolist(), q.tolist()]], ['l', c, .4, [e.tolist(), q.tolist()]]], b, m=R, pl=1 if st == 'P' else 0, id=i, rank=30)
                s.mark(b, .2); s.put('tag', pr, b, m=R, pl=1 if st == 'P' else 0, id=i, rank=30)
            W1, W2 = tw+2*pad+aw+pad*.6, tw+2*pad+aw*1.6+pad*.6
            for u, v in todo:
                s.sc = 1 if J[u][1] else 0; one = look([P[u]], [D[u]], W1, 0, 5. if v is None else 1.8) or v is None and FAR > 5 and (look([P[u]], [D[u]], W1, 0, 9.) or look([P[u]], [D[u]], W1, 0, FAR))
                if v is None:
                    if one: lay(one, D[u], 0, J[u][1])
                    else: lost.append((li, s.st[i]['zh']))
                    continue
                if one:                                # the second direction must find room beside the first
                    keep = s.o[:, :][max(0, int((one[1][1]-.3)*s.k)):int((one[1][3]+.3)*s.k)+1, max(0, int((one[1][0]-.3)*s.k)):int((one[1][2]+.3)*s.k)+1]; old = keep.copy(); s.mark(one[1], .2); two = look([P[v]], [D[v]], W1, 0, 1.8); keep[:] = old
                    if two: lay(one, D[u], 0, J[u][1]); lay(two, D[v], 0, J[v][1]); continue
                d = D[u]-D[v]; d /= np.hypot(*d)+1e-9; M_ = [P[u], P[v]]+([(P[u]+P[v])/2] if np.hypot(*(P[u]-P[v])) < 22 else []); b2 = look(M_, [d]*3, W2, 0, 5.) or FAR > 5 and (look(M_, [d]*3, W2, 0, 9.) or look(M_, [d]*3, W2, 0, FAR))
                if b2: lay(b2, d, 1, J[u][1]); n2 += 1
                else: lost.append((li, s.st[i]['zh']))
        s.sc = 0; print('chips', part, sum(o['k'] == 'tag' for o in s.out), 'double', n2, 'without room', len(lost), lost[:60])
    def reg(s, x):
        from gather import region
        return int(region(*x['xy']))
    def stations(s, part=lambda x: True):
        big = s.S < 50; H1 = at((4.4, 3.5, 2.), s.S)*s.tx; pad = .75*s.tx if big else .15
        allm = [(i, a) for i, v in s.markers.items() for a, *_ in v]; MX = np.array([m[1] for m in allm]) if allm else np.zeros((0, 2)); MI = np.array([m[0] for m in allm])
        todo = [x for i, x in s.st.items() if i in s.markers and part(x) and any(s.inside(*m[0], -.5) for m in s.markers[i])]; lt = lambda x: all(s.lines[l['line']]['cls'] in ('lrt', 'tram', 'apm') for l in x['lines']); todo.sort(key=lambda x: (lt(x), 'OUP'.index(x['status']), -nl(x), x['id'])); rg = {x['id']: s.reg(x) for x in todo}
        def one(x, sc, last, far=0, push=0):
            n0 = len(s.out)
            i = x['id']; h1 = H1*sc*(.86*(s.up[2] if len(s.up) > 2 else s.up[nl(x) > 1]) if lt(x) else s.up[nl(x) > 1]); h2 = h1*(.66 if big else .74); reg = 1 if rg[i] else 0; zh, en = x['zh'], x['en']; T_ = s.core[i]; M = np.array([p for e in T_ for p in e]); LM = np.concatenate([np.linspace(e[0], e[1], max(2, int(math.dist(*e)/1.5)+2)) for e in T_]); main = LM.mean(0)
            order = {'O': 0, 'U': 1, 'P': 2}; ls = sorted(x['lines'], key=lambda l: order[l['status']]); seen = set(); ls = [l for l in ls if not ((s.lines[l['line']]['badge'], s.lines[l['line']]['colour']) in seen or seen.add((s.lines[l['line']]['badge'], s.lines[l['line']]['colour'])))]
            wz = width(zh, h1, reg, 'B'); we = width(en, h2, reg, 'M'); lines_en = [en] if en else []
            if we > max(wz*1.6, 24*s.tx*s.up[0] if big else 14) and ' ' in en:
                ws = en.split(' '); k = min(range(1, len(ws)), key=lambda k: max(width(' '.join(ws[:k]), h2, reg, 'M'), width(' '.join(ws[k:]), h2, reg, 'M'))); lines_en = [' '.join(ws[:k]), ' '.join(ws[k:])]; we = max(width(t, h2, reg, 'M') for t in lines_en)
            bh = h1*.68; gap = bh*.22; bd = []; bx = 0; row = 0; wmax = max(wz, we, 5.6*bh)
            if big:
                for l in ls:
                    pr, w = s.badge(s.lines[l['line']], 0, 0, bh, l['status'], reg)
                    if not w: continue
                    if bx and bx+w > wmax: row += 1; bx = 0
                    bd.append((bx, row, w, l)); bx += w+gap
            nr = row+1 if bd else 0; bw = max([b[0]+b[2] for b in bd], default=0); W = max(wz, we, bw)+2*pad; H = pad*1.5+h1+h2*1.12*len(lines_en)+nr*(bh+gap)+(gap if nr else 0)
            src = [tuple(m) for m in M]; cut = s.cuts.get(i)
            if cut:
                P = np.concatenate([_res(p, 6.) for p in cut['pol']]); src += [tuple(p) for p in P]
            cand = []
            for sx, sy in src:
                for rr in ((.4, 1.6, 3.2, 5.5, 8.5, 12, 16, 21, 27, 34)+((42, 52, 64) if sc < .7 else ()) if big else ((.2, .8, 1.8, 3.2, 5) if sc == 1 else (.2, .8, 1.8, 3.2, 5, 7.5) if sc > .8 else (.8, 1.8, 3.2, 5, 7.5, 10, 13, 16)+((20, 24, 29, 34)+((40, 47, 55) if far > 1 else ()) if far else ()))):
                    r0 = 1.8*s.rs if big else 1.0
                    for ax in range(16 if rr > 1 else 8):
                        an = ax*math.pi/(8 if rr > 1 else 4); ux, uy = math.cos(an), math.sin(an); e = min((W/2)/max(abs(ux), 1e-6), (H/2)/max(abs(uy), 1e-6)); cx = sx+ux*(e+rr+r0); cy = sy+uy*(e+rr+r0); cand.append((rr+(0 if ux > -.3 else .3), cx, cy))
            best = None; cand.sort()
            for c0, cx, cy in cand:
                if best and c0 > best[0] or push and c0 > 26: break
                b = (cx-W/2, cy-H/2, cx+W/2, cy+H/2); T = s.test(b, .3)
                if T[0] or T[3]: continue
                dm = float(np.hypot(np.maximum(np.maximum(b[0]-LM[:, 0], LM[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-LM[:, 1], LM[:, 1]-b[3]), 0)).min()); c = c0+.3*dm+30*T[1]+9.*T[2]
                if push: vic = [k for k, v in s.slab.items() if v[0][0] < b[2]+.3 and v[0][2] > b[0]-.3 and v[0][1] < b[3]+.3 and v[0][3] > b[1]-.3]; c += sum(40 if s.slab[k][2]['zh'] in PIN else 4 if nl(x) > 1 else 12 for k in vic)
                if len(MX):
                    dd = np.hypot(np.maximum(np.maximum(b[0]-MX[:, 0], MX[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-MX[:, 1], MX[:, 1]-b[3]), 0)); own = dd[MI == i].min(); oth = dd[MI != i].min() if (MI != i).any() else 99
                    if oth < own: c += 9 if not cut else 4
                if (best is None or c < best[0]) and dm > (4.2 if big else 2.2):       # the leader must not run through another name
                    n_ = min(LM, key=lambda m: math.hypot(max(b[0]-m[0], 0, m[0]-b[2]), max(b[1]-m[1], 0, m[1]-b[3]))); q_ = (min(max(n_[0], b[0]), b[2]), min(max(n_[1], b[1]), b[3])); L_ = math.hypot(q_[0]-n_[0], q_[1]-n_[1])
                    if cut: s.sc = 2                 # this leader is only drawn where the opening is closed
                    nx = sum(s.probe((n_[0]+(q_[0]-n_[0])*u/L_)*s.k, (n_[1]+(q_[1]-n_[1])*u/L_)*s.k, 1 if big else .4)[0] > 0 for u in np.arange(1.6 if big else 1., L_-.5, .7 if big else .35)) if L_ > 2 else 0
                    if cut: s.sc = 0
                    if nx > (30 if big and sc < .7 else 9 if cut else 1 if big else 2 if not far and not push else 5 if far < 2 else 18 if push and len(x['lines']) > 1 else 11): continue
                    if not big: nx /= 2
                    c += (2 if cut else 6)*nx
                if best is None or c < best[0]: best = c, b, dm
                if best[1] == b and push: s.vic = vic
            if not best:
                if last: s.lost['station'] += 1; s.lostn.append(zh)
                return 0
            c, b, dm = best; b = tuple(map(float, b))
            if push:
                for k in s.vic: s.unlab(k)
                n0 = len(s.out)
            solo = not big and len({l['line'] for l in ls}) < 2; s.mark(b, .3, EV if solo else 0); ph = x['status']; pr = []; ink = 'ink' if ph == 'O' else 'soft'
            near = min(LM, key=lambda m: math.hypot(max(b[0]-m[0], 0, m[0]-b[2]), max(b[1]-m[1], 0, m[1]-b[3]))); q = [min(max(near[0], b[0]), b[2]), min(max(near[1], b[1]), b[3])]; dl = math.hypot(near[0]-q[0], near[1]-q[1])
            if dl > (4.2 if big else 2.2):
                u = [(q[0]-near[0])/dl, (q[1]-near[1])/dl]; _line(s.o, np.array([near, q])*s.k, .5*s.k, HARD); st = [float(near[0]+u[0]*(1.6 if big else .8)), float(near[1]+u[1]*(1.6 if big else .8))]; q = [float(v) for v in q]; s.put('leader', [['l', 'halo', .75 if big else .45, [st, q]], ['l', 'edge', .32 if big else .18, [st, q]]], b, m=L0 | R0 if cut else ALL, pl=1 if ph == 'P' else 0, id=i, rank=40)
            if big:                                    # plate; without the row of planned lines when those are switched off
                rw = max([q[1]+1 for q in bd if q[3]['status'] != 'P'], default=0); H0 = H-(nr-rw)*(bh+gap)-(gap if nr and not rw else 0); pl_ = ['r', b[0], b[1], W, H, .8*s.tx, 'plate', None, 0, None]
                if s.c.get('r0names') and nr:
                    s.put('station', [[*pl_[:4], H-nr*(bh+gap)-gap, *pl_[5:]]], b, m=R0, pl=1 if ph == 'P' else 0, id=i, rank=39)
                    if rw < nr and ph != 'P': s.put('station', [pl_], b, m=ALL & ~R0, pl=1, id=i, rank=39); s.put('station', [[*pl_[:4], H0, *pl_[5:]]], b, m=ALL & ~R0, pl=2, id=i, rank=39)
                    else: s.put('station', [pl_], b, m=ALL & ~R0, pl=1 if ph == 'P' else 0, id=i, rank=39)
                elif rw < nr and ph != 'P': s.put('station', [pl_], b, pl=1, id=i, rank=39); s.put('station', [[*pl_[:4], H0, *pl_[5:]]], b, pl=2, id=i, rank=39)
                else: pr.append(pl_)
            hw = 0 if big else .32; y = b[1]+pad*.6+h1*.88; IW = W-2*pad; al = 0 if big else min((0, .5, 1), key=lambda v: abs(b[0]+pad+v*(IW-wz)+wz/2-q[0]))        # the Chinese name stands next to the marker
            pr.append(['t', b[0]+pad+al*(IW-wz), y, h1, 'B', reg, zh, ink, hw, 'halo']); y = b[1]+pad*.6+h1
            for t in lines_en: pr.append(['t', b[0]+pad+al*(IW-width(t, h2, reg, 'M')), y+h2*.93, h2, 'M', reg, t, ink, hw, 'halo']); y += h2*1.12
            y += gap*1.2; s.put('station', pr, b, pl=1 if ph == 'P' else 0, id=i, rank=40+len(ls))
            for bx, row, w, l in bd: p2, _ = s.badge(s.lines[l['line']], b[0]+pad+bx, y+row*(bh+gap), bh, l['status'], reg); s.put('badge', p2, b, m=ALL & ~R0 if s.c.get('r0names') else ALL, pl=1 if l['status'] == 'P' or ph == 'P' else 0, id=i, rank=40)
            s.stn[zh].append(((b[0]+b[2])/2, (b[1]+b[3])/2)); en and s.stn[en].append(s.stn[zh][-1])
            if solo: s.slab[i] = b, s.out[n0:], x
            return 1
        if s.joint: anneal.place(s, todo, H1, wrap, HARD, RIB); return s.dots(todo, lt)
        allx = todo; rest = [x for x in todo if lt(x) or x['status'] != 'O'] if not big else []; keep = {x['id'] for x in rest}      # small scales: tram, light rail and future stations only take what is left
        for todo in ([x for x in allx if x['id'] not in keep], rest):
            for sc in ((1, .85, .72) if not big else (1, .85, .72, .6, .5)):
                todo2 = [x for x in todo if not one(x, sc, 0)]; todo = todo2
            if not big:
                left = []; Q = collections.deque(todo); tries = collections.Counter()
                while Q:                               # smaller type, longer lines, then in place of a neighbour that finds another place itself
                    x = Q.popleft(); s.pushed = []; metro = not lt(x) and x['status'] == 'O' or x['zh'] in MUST
                    if one(x, .72, 0, 1) or nl(x) < 2 and one(x, .64, 0, 1): continue
                    if metro and tries[x['id']] < (8 if nl(x) > 1 else 4):
                        tries[x['id']] += 1; s.sc = 3; ok = one(x, .72, 0, 1, 1) or one(x, .64, 0, 2, 1); s.sc = 0
                        if ok: Q.extend(s.pushed); continue
                    if one(x, .64, 0, 1) or metro and one(x, .64, 0, 2): continue
                    if metro:                          # last resort: Chinese name alone
                        y = dict(x, en=''); s.pushed = []; ok = one(y, .64, 0, 2)
                        if not ok and tries[x['id']] < 12: tries[x['id']] += 4; s.sc = 3; ok = one(y, .64, 0, 2, 1); s.sc = 0
                        if ok: Q.extend(s.pushed); continue
                    left.append(x)
                todo = left
            s.lost['station'] += len(todo); s.lostn += [f"{x['zh']} {len({l['line'] for l in x['lines']})}{x['status']}" for x in todo]
        s.dots(allx, lt)
    def line(s, a): _line(s.o, np.array(a)*s.k, .4*s.k, HARD)
    def dots(s, todo, lt):
        rw = s.c.get('ribbon_mm', 2.4); q = s.c.get('ribbon_r_mm')      # station markers: circle for one stop, capsule along the stops of a complex; smaller where the real city has thinner tracks than the lines edition
        for x, rw, md in [(x, *v) for x in todo for v in (((rw, L | L0), (q, R | R0)) if q else ((rw, ALL),))] if s.S < 300 else []:
            r = .61*rw*(.8 if lt(x) else 1); e_ = .3*r; mk, mc = ('black', 'white') if x['status'] == 'O' else ('mark', 'markc'); a, b = s.caps[x['id']]; pls = [(a, 1 if x['status'] == 'P' else 2 if b else 0)]+([(b, 1)] if b else [])
            for t, pl in pls:
                ln = [[list(e[0]), list(e[1])] for e in t]; w = [1. if math.dist(*e) < 14 else .55 for e in t]; nd = sorted({p for e in t for p in e}); X = [p[0] for p in nd]; Y = [p[1] for p in nd]; bx = (min(X)-r, min(Y)-r, max(X)+r, max(Y)+r)
                pr = [['l', mk, 2*r*f, e] for e, f in zip(ln, w) if e[0] != e[1]]+[['c', *p, r, mk, None, 0] for p in nd]+[['l', mc, 2*(r*f-e_), e] for e, f in zip(ln, w) if e[0] != e[1]]+[['c', *p, r-e_, mc, None, 0] for p in nd]
                op = bool(s.cuts) and (x['id'] in s.cuts or any(s.test((p[0]-r, p[1]-r, p[0]+r, p[1]+r), 0)[3] for p in nd)); s.put('dot', pr, bx, m=md & (L0 | R0) if op else md, pl=pl, id=x['id'], rank=60)
    # ---- names of places, nature, buildings
    def block(s, zh, en, h, reg, wt, cx, cy, al, color, extra=None, hw=None):
        """two centred (al .5) or aligned lines around cx (alignment point), top cy; returns primitives, box"""
        h2 = max(h*(.72 if zh else .86), 1.45*s.tx); hc = 'placeh' if color == 'place' else {'city': 'cityh', 'hood': 'hoodh', 'hoodx': 'hoodxh', 'hillx': 'halol'}.get(color, 'halo'); hw = .16 if color[:4] == 'hood' else .62 if color == 'city' else hw or min(.36, .1+h*.075)*s.tx; rows = ([(zh, h, wt)] if zh else [])+[(t, h2, 'M' if wt == 'B' else 'M') for t in (en or [])]+([(extra, h2, 'R')] if extra else []); w = max(width(t, q, reg, k) for t, q, k in rows); x0 = cx-al*w; y = cy; pr = []
        if color[:4] == 'hood':
            sp = lambda t, q: q*(.2 if ord(t[0]) > 0x2e80 else .07); w = max(width(t, q, reg, k)+sp(t, q)*(len(t)-1) for t, q, k in rows); x0 = cx-al*w
            for t, q, k in rows:
                a = np.array([0, *np.cumsum([v*q+sp(t, q) for v in adv(t, reg, k)])[:-1]]); e = a[-1]+adv(t, reg, k)[-1]*q; pr.append(['g', q, k, reg, t, color, hw, hc, [[round(float(x0+al*(w-e)+v), 3), round(float(y+q*.88), 3), 0.] for v in a]]); y += q*1.1
            return pr, (x0, cy, x0+w, y)
        for t, q, k in rows: pr.append(['t', x0+al*(w-width(t, q, reg, k)), y+q*.88, q, k, reg, t, color, hw, hc]); y += q*1.1
        return pr, (x0, cy, x0+w, y)
    # full-width letters and digits to normal ones, stray spaces, one spelling mistake of the source; names with a question mark are left out
    FW = {**{c: c-0xFEE0 for r in ((0xFF10, 0xFF1A), (0xFF21, 0xFF3B), (0xFF41, 0xFF5B)) for c in range(*r)}, 0x3000: ' '}
    # descriptions of towers without a known name, and bare block numbers, are not names
    NN = re.compile(r'\d+ ?米|AH\d{4}|\d+层大厦|^T\d+塔楼$|超高层|椭圆|^金田路南塔楼|^桂湾[南北]塔$|^增城东塔$|^(办公塔|主塔|塔楼)$|^[\dA-ZＡ-Ｚ０-９\-~、,]*(号|號)?([栋座楼幢棟塔]|单元|栋[\dA-Z]*(单元|座))?$')
    def tidy(s, t):
        t = clean.points(t); t = [r for r in t if r['kind'] not in ('bld', 'estate') or not (s.NN.search(r['zh'] or '') if r['zh'] else False) and not re.search(r'unnamed|^Tower, ', r['en'] or '')]
        for r in t:
            if r['kind'] == 'bld' and r['en'] and r['zh']: r['en'] = re.sub(r'\s*["“][^"“”]*["”]', '', r['en']) or r['en']
            if r['kind'] == 'bridge' and r['zh']: r['zh'] = re.sub(r'(·.*)?主塔$', '', r['zh']); r['en'] = re.sub(r',.*| towers?( \(.*)?$| \(under construction\)', '', r['en']) if r['en'] else None
            for k in ('zh', 'en'):
                if r[k]: r[k] = ' '.join(r[k].translate(s.FW).split()).replace('Unitied States', 'United States') or None
        return [r for r in t if (r['zh'] or r['en']) and not any(c in (r['zh'] or '')+(r['en'] or '') for c in '?？')]
    def points(s):
        x0, y0, x1, y1 = s.bb; F = pc.field; T = []; t = [r for f in ('pts', 'isl') for r in pq.read_table(D+f'carto_{f}.parquet', filters=(F('x') > x0) & (F('x') < x1) & (F('y') > y0) & (F('y') < y1)).to_pylist()]
        C = seats(); t = [r for r in t if not (r['src'] == 'place=county' and r['zh'] in C)]
        for r in t:
            if r['src'] == 'place=city' and r['zh'] in C: r['rank'] = max(r['rank'], C[r['zh']][1]['rank'])
        for r in s.tidy(t):
            if r['zh'] in SEAS and r['kind'] in ('bay', 'strait', 'island'): r['rank'] = SEAS[r['zh']][0]; r['en'] = r['en'] or SEAS[r['zh']][1]
            if r['kind'] == 'quarter' and r['zh'] in ISLES: r['kind'], r['rank'] = 'island', 74.      # inhabited islands and groups listed as suburbs
            K = KIND.get(r['kind']); mn = at(K[0], s.S) if K else None
            if s.c.get('areas') and r['kind'] == 'district': mn = 0
            if mn is None or r['rank'] < mn-(6 if s.S < 5 else 0) and not (s.S > 14 and r['kind'] == 'bld' and r['zh'] in LAND and r['src'] == 'model'): continue
            if s.c.get('screen') and s.S > 70 and r['rank'] < SCR.get(r['kind'], 101)+(0 if s.S < 150 else 12 if s.S < 300 else 25): continue
            r['z'] = 0.; r['pri'] = r['rank']+PRI.get(r['kind'], 0)+(90 if r['kind'] in ('bay', 'strait') and r['rank'] >= 72 else 0)+(28 if s.S < 12 and r['kind'] == 'park' and r['r'] >= 50 else 0);      # parks have one place, buildings several
            T.append(r)
        z = s.G([r['x'] for r in T], [r['y'] for r in T]) if T else []; T2 = []
        for r, g in zip(T, z):
            if r['kind'] in ('venue', 'square', 'monument', 'viewpoint', 'bld', 'estate') and TRIVIA.search(r['zh'] or '') and s.S < 50: continue
            if not r['zh'] and r['reg'] and r['kind'] in ('monument', 'venue', 'viewpoint', 'square') and r['rank'] < 40: continue     # statues and the like
            if r['zh']: r['zh'] = re.sub(r'（[^）]*）$', '', r['zh']) or r['zh']
            r['g'] = float(g); r['z'] = r['g']+(r['dz'] if r['dz'] == r['dz'] else 0); r['p'] = tuple(float(v) for v in s.pg(r['x'], r['y'], r['z']))
            if s.inside(*r['p']): T2.append(r)
        T2 = [r for r in T2 if not POND.match(r['zh'] or r['en'] or '')]      # numbers of fish ponds say nothing to anybody
        N = collections.defaultdict(list); [N[re.sub('站$', '', x['zh'])].append(x['xy']) for x in s.st.values()]
        def own(r):
            m = STN.match(r['zh'] or ''); return m and any(math.hypot(q[0]-r['x'], q[1]-r['y']) < 1500 for q in N.get(m[1], ()))
        T2 = [r for r in T2 if not own(r)]                              # the station building in the land register repeats the plate of the station
        import home; s.home = home.Home(s, T2); return s.calm(T2) if 14 < s.S < 30 and s.mask & (L | R) and s.thinned else T2
    def calm(s, T):
        """wall: where stations stand close, the names of communities, small settlements and single buildings without a landmark model go; quarters, parks, landmarks, water and roads stay. The names left out are written beside the list"""
        X = np.array([x['xy'][:2] for x in s.st.values() if x['status'] != 'P'], float); i, j = (X//1500).astype(int).T; C = collections.defaultdict(list); [C[a, b].append(n) for n, (a, b) in enumerate(zip(i, j))]
        near = lambda x, y, r: [n for a in range(int((x-r)//1500), int((x+r)//1500)+1) for b in range(int((y-r)//1500), int((y+r)//1500)+1) for n in C.get((a, b), ()) if math.hypot(X[n, 0]-x, X[n, 1]-y) < r]
        close = np.array([any(150 < math.hypot(*(X[m]-X[n])) for m in near(*X[n], 1500)) for n in range(len(X))]); names = {x['zh'] for x in s.st.values()}; K = []; O = []; own = {clean.key(v) for v in _models(1)}
        for r in T:
            k, z = r['kind'], r['zh'] or ''; gone = k in ('hamlet', 'village', 'locality', 'estate') or k == 'bld' and clean.key(z or r['en']) not in own or k in ('hood', 'quarter') and re.search('(社区|社區|小区|小區|花园|花園|坊|邨|苑|公寓|新村|村)$', z) or re.search('(酒店|賓館|宾馆|旅館|旅馆)$', z) and r['src'] != 'model'
            if NUM.match(z or r['en'] or ''): O.append(dict(zh=z, en=r['en'], kind=k, p=[round(v, 1) for v in r['p']], n=1)); continue
            if gone and z not in LAND and not (k == 'quarter' and z in names) and any(close[n] for n in near(r['x'], r['y'], 1200)): O.append(dict(zh=z, en=r['en'], kind=k, p=[round(v, 1) for v in r['p']]))
            else: K.append(r)
        json.dump(O, open(s.c['out']+'/calm.json', 'w'), ensure_ascii=False); print('left out between the stations', collections.Counter(o['kind'] for o in O)); return K
    def sdup(s, zh, en, x, y):
        d = 150 if s.S < 12 else 60 if s.S < 50 else 12
        return any(abs(q[0]-x) < d and abs(q[1]-y) < d for n in (zh, en) if n for q in s.stn.get(n, ()))
    def dup(s, zh, en, x, y, d, kids=0):
        for n in (zh, en):
            if not n: continue
            for q in s.names.get(n, ()):
                if abs(q[0]-x) < d and abs(q[1]-y) < d: return 1
        if kids:
            for n in s.cell.get((int(x//30), int(y//30)), ()):
                if zh and n and len(n) >= 3 and (zh.startswith(n) or n.startswith(zh)): return 1
            w = set(re.findall(r'[a-z\d]+', (en or '').lower()))-WEAK
            if len(w) > 1 and any(abs(q[0]-x) < 20 and abs(q[1]-y) < 20 and w <= q[2] for q in s.words): return 1      # part of a complex that is already named
        return 0
    def gaps(s, e=.35):
        """a leader line stops at a foreign name and goes on behind it"""
        T = [(np.array(o['b']), o) for o in s.out if o['k'] not in ('leader', 'dot') and any(p[0] == 't' for p in o['p'])]
        if not T: return
        B = np.array([b for b, _ in T])
        for o in s.out:
            if o['k'] != 'leader' or not any(p[0] == 'l' and len(p[3]) == 2 for p in o['p']): continue
            (x0, y0), (x1, y1) = next(p[3] for p in o['p'] if p[0] == 'l' and len(p[3]) == 2); d = np.array([x1-x0, y1-y0]); n = float(np.hypot(*d)); cut = []
            if n < 1: continue
            lo, hi = np.minimum((x0, y0), (x1, y1)), np.maximum((x0, y0), (x1, y1))
            for i in np.flatnonzero((B[:, 0] < hi[0]) & (B[:, 2] > lo[0]) & (B[:, 1] < hi[1]) & (B[:, 3] > lo[1])):
                t = T[i][1]
                if not o['m'] & t['m'] or {o['pl'], t['pl']} == {1, 2} or (o['id'] and t['id'] == o['id']): continue
                for p in t['p']:                                                                         # rows of the name one by one: the line is only broken where letters are
                    if p[0] != 't' or p[8] <= 0 and t['k'] != 'station': continue
                    w = width(p[6], p[3], p[5], p[4]); r = (p[1]-e, p[2]-p[3]*.9-e*.5, p[1]+w+e, p[2]+p[3]*.22+e*.5); a, b = 0., 1.
                    for q, v0, v1, dd in ((x0, r[0], r[2], d[0]), (y0, r[1], r[3], d[1])):
                        if abs(dd) < 1e-9: a, b = (a, b) if v0 < q < v1 else (1., 0.); continue
                        u, v = sorted(((v0-q)/dd, (v1-q)/dd)); a, b = max(a, u), min(b, v)
                    if b > a: cut.append((a, b))
            if not cut: continue
            keep = []; at = 0.
            for a, b in sorted(cut)+[(1., 1.)]:
                if (a-at)*n > .5: keep.append((at, a))
                at = max(at, b)
            o['p'] = [z for p in o['p'] for z in ([[*p[:3], [[x0+d[0]*a, y0+d[1]*a], [x0+d[0]*b, y0+d[1]*b]], *p[4:]] for a, b in keep] if p[0] == 'l' and len(p[3]) == 2 else [p])]
    def ground_spot(s, r, W, H):
        """places for the name of a mapped area where the box covers its own open ground, not a building; [(cost, x, y)]"""
        if not hasattr(s, 'ari'): s.ari, s.arr, s.arv = (np.load(D+f'ar_{k}.npy', mmap_mode='r') for k in ('items', 'rings', 'verts'))
        r0, m = s.arr[s.ari[r['ai']]['ring0']][:2]; v = np.asarray(s.arv[int(r0):int(r0)+int(m)], 'f8')[:, :2]; v = v[::max(1, len(v)//400)]
        if len(v) < 3: return []
        g = s.G(v[:, 0], v[:, 1]); px, py = s.pg(v[:, 0], v[:, 1], g); a = max(px.min(), 0), max(py.min(), 0), min(px.max(), s.W), min(py.max(), s.H)
        if a[2] <= a[0] or a[3] <= a[1]: return []
        q = max(math.sqrt((a[2]-a[0])*(a[3]-a[1])/300), 1.2); X, Y = np.meshgrid(np.arange(a[0]+q/2, a[2], q), np.arange(a[1]+q/2, a[3], q)); X, Y = X.ravel(), Y.ravel()
        if not len(X): return []
        def inside(x, y):
            o = np.zeros(len(x), bool); x2, y2 = np.roll(px, -1), np.roll(py, -1)
            for i in range(0, len(x), 4096):
                b = y[i:i+4096, None]; c = (py > b) != (y2 > b); o[i:i+4096] = (c & (x[i:i+4096, None] < (x2-px)*(b-py)/np.where(y2 == py, 1, y2-py)+px)).sum(1) & 1
            return o
        k = inside(X, Y); X, Y = X[k], Y[k]
        if not len(X): return []
        fx, fy = [t.ravel() for t in np.meshgrid(np.linspace(-.47, .47, 7), np.linspace(-.45, .45, 4))]; SX = (X[:, None]+fx*W).ravel(); SY = (Y[:, None]+fy*H).ravel(); ok = inside(SX, SY)
        z = s.zb.look(SX, SY); u, w = s.cam.u0+SX*s.S, s.cam.v0-SY*s.S; gz = np.full(len(SX), r['g'], float); gx, gy = s.cam.ground(u, w, gz); gz = s.G(gx, gy); gx, gy = s.cam.ground(u, w, gz); gz = s.G(gx, gy); h = z-gz
        f = np.where(np.isnan(h), 1., np.where(h < 5, 1., np.where(h < 20, .85 if r['kind'] in ('park', 'golf', 'forest', 'cemetery', 'wetland', 'attraction') else .3, 0.)))*np.where(ok, 1., np.where(h > 20, 0., .35)); f = f.reshape(len(X), -1).mean(1)
        c = 7*(1-f); c -= c.min(); c += .8*np.hypot(X-X.mean(), Y-Y.mean())/max(np.hypot(X-X.mean(), Y-Y.mean()).max(), 6); o = np.argsort(c)[:90]; o = o[c[o] < 3.4]; return [(float(c[i]), float(X[i]), float(Y[i])) for i in o]
    def busy(s, b):
        """how restless the day picture is under a box, 0 (open water) to about 1 (dense town)"""
        if not hasattr(s, '_bz'):
            from scipy import ndimage as nd
            from PIL import Image
            d = s.c['layers']['base']; m = json.load(open(d+'/manifest.json')); g = m['m_per_px']*16; C = s.c['camera']; W, H = (int(v*s.S/g)+1 for v in s.c['size_mm']); L = np.full((H, W), np.nan, 'f4'); n = m['tile']//16; ox, oy = (m['camera']['u0']-C['u0'])/g, (C['v0']-m['camera']['v0'])/g
            for f in glob.glob(d+'/base_*_*.jpg'):
                c, r = map(int, os.path.basename(f)[5:-4].split('_')); im = Image.open(f); im.draft('L', (m['tile']//8,)*2); a = np.asarray(im.convert('L').resize((n, n), Image.BOX), 'f4'); X, Y = round(ox+c*n), round(oy+r*n); x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X+n, W), min(Y+n, H)
                if x1 > x0 and y1 > y0: L[y0:y1, x0:x1] = a[y0-Y:y1-Y, x0-X:x1-X]
            L = np.nan_to_num(L, nan=128.); h = np.abs(L-nd.gaussian_filter(L, 6)); s._bz = np.minimum(nd.uniform_filter(h, 5)/9., 1.2); s._bg = s.S/g
        x0, y0, x1, y1 = (int(max(v, 0)*s._bg) for v in b); a = s._bz[y0:y1+1, x0:x1+1]; return float(a.mean()) if a.size else 1.
    def slant(s, zh, en, reg, x, y, c1, R=520., g=4., hs=(40., 32., 26., 20.)):
        """large river name on one straight line along the water, Chinese and English side by side"""
        n = int(2*R/g); X, Y = np.meshgrid(x-R+g*(np.arange(n)+.5), y-R*.6+g*(np.arange(int(n*.6))+.5)); m = np.zeros(X.shape, bool); ok = (X > 6) & (Y > 6) & (X < s.W-6) & (Y < s.H-6); m[ok] = np.nan_to_num(s.zb.look(X[ok], Y[ok]), nan=99.) < 2.5
        i, j = np.nonzero(ok); m[i, j] &= (s.o[(Y[i, j]*s.k).astype(int), (X[i, j]*s.k).astype(int)] & (SC[s.sc][1] | RIB | MESH | OPEN)) == 0; best = None
        for h in hs:
            h2 = h*.62; sz, se = h*.42, h2*.1; wz = sum(adv(zh, reg, 'B'))*h+sz*(len(zh)-1); we = sum(adv(en, reg, 'B'))*h2+se*(len(en)-1); w = wz+h*.8+we
            for a in np.radians([0, -4, 4, -8, 8, -12, 12, -16, 16, -20, 20, -25, 25, -30, 30, -36, 36]):
                c, q = math.cos(a), math.sin(a); u, v = np.meshgrid(np.linspace(-w/2-3, w/2+3, int(w/g/1.5)+2), np.linspace(-h*.55, h*.55, max(3, int(h*1.1/g)+1))); dx = np.round((u*c-v*q)/g).astype(int).ravel(); dy = np.round((u*q+v*c)/g).astype(int).ravel(); D_ = np.unique(np.stack([dy, dx], 1), axis=0)
                a0, b0 = -D_.min(0); H, W = m.shape; hh, ww = H-a0-D_[:, 0].max(), W-b0-D_[:, 1].max()
                if hh < 1 or ww < 1: continue
                t = np.ones((hh, ww), bool)
                for e, f in D_: t &= m[a0+e:a0+e+hh, b0+f:b0+f+ww]
                for e, f in np.argwhere(t):
                    d = math.hypot((f+b0+.5)*g-R, (e+a0+.5)*g-R*.6)/R+abs(a)*.25
                    if best is None or d < best[0]: best = d, float(X[e+a0, f+b0]), float(Y[e+a0, f+b0]), float(a)
            if best: break
        if not best: return None
        _, cx, cy, a = best; c, q = math.cos(a), math.sin(a); pr = []; T = lambda u, v: [round(cx+u*c-v*q, 2), round(cy+u*q+v*c, 2), round(a, 4)]
        for tx, h_, sp, o in ((zh, h, sz, -w/2), (en, h2, se, -w/2+wz+h*.8)):
            u = np.array([0, *np.cumsum([v*h_+sp for v in adv(tx, reg, 'B')])[:-1]]); G_ = [T(float(o+v), h*.36) for v in u]; pr += [['g', h_, 'B', reg, tx, 'none', h*w_, c1+'g', G_] for w_ in (.17, .12, .08)]+[['g', h_, 'B', reg, tx, c1, h*.045, c1+'h', G_]]
        P = np.array([T(u, v)[:2] for u in (-w/2, w/2) for v in (-h/2, h/2)]); b = [float(v) for v in (*P.min(0), *P.max(0))]
        for u in np.linspace(-w/2, w/2, int(w/h*2)): e = T(float(u), 0.); s.mark((e[0]-h*.45, e[1]-h*.55, e[0]+h*.45, e[1]+h*.55), .3)
        s.put('area', pr, b, rank=90); return 0, b
    def areas(s, P):
        """names for reading at a distance: parts of the city, districts and quarters, main waters; large, spaced, half transparent, clear of stations"""
        J = s.area_list(P)
        done = []; used = []; miss = []; hand = {q[0] for q in AREA.get(s.c['areas'], ())}; import quiet
        lm = np.zeros_like(s.o); print('landmark models', quiet.landmarks(s, lm, 1))
        for r in P:
            if r['zh'] in FAME or r['zh'] in LAND: x, y = r['p']; lm[max(0, int((y-7)*s.k)):int((y+7)*s.k)+1, max(0, int((x-14)*s.k)):int((x+14)*s.k)+1] = 1      # room for the names everybody looks for
        q = 4; n_ = lm.shape[0]//q, lm.shape[1]//q; lm = lm[:n_[0]*q, :n_[1]*q].reshape(n_[0], q, n_[1], q).any((1, 3)); I_ = np.zeros((n_[0]+1, n_[1]+1), 'i4'); I_[1:, 1:] = lm.cumsum(0, dtype='i4').cumsum(1); del lm; g_ = s.g*q
        def over(b):
            x0, y0, x1, y1 = (int(min(max(v/g_, 0), n_[1-i % 2])) for i, v in enumerate(b)); return float(I_[y1, x1]-I_[y0, x1]-I_[y1, x0]+I_[y0, x0])*g_*g_/500
        for t, zh, en, wet, r, x, y in sorted(J, key=lambda q: (q[0], q[1] in AREA_DOWN)):
            if any(zh == q[0] and (math.hypot(q[1]-x, q[2]-y) < 500 or zh in hand) for q in done if r): used.append(id(r)); continue
            reg = 1 if (r['reg'] if r else s.c['areas'][:2] in ('hk', 'ma')) else 0; best = None; c1 = 'areaw' if wet else 'area'; ch = wet and t == 3 and not r; rr = 100 if ch else 520 if wet else (330, 260, 90, 80, 75)[t]; rg = min(rr, s.home.reach(r)) if r else rr; own = [q for n in (zh, en) for q in s.stn.get(n, ())]
            for f in (.72,) if zh == '澳門半島' else (1, .82, .68, .56, .44, .34)[:6 if wet else 4] if t > 1 or wet else (1, .82, .68):      # the whole old town lies under this name
                h = (62, 46 if wet else 40, 25, 19, 12.5)[t]*f; h2 = h*.54; sz, se = h*.42, h2*.1; wz = sum(adv(zh, reg, 'B'))*h+sz*(len(zh)-1); we = sum(adv(en, reg, 'B'))*h2+se*(len(en)-1); w = max(wz, we); H = h*1.0+h2*1.25
                for i in range(-14, 15):
                    for j in range(-14, 15):
                        dx, dy = rg*i/14, rg*j/14*.8; c = math.hypot(dx, dy)/rr*1.5
                        if c > 1.5: continue
                        c += (1-f)*1.6
                        if best and c > best[0]: continue
                        b = (x+dx-w/2, y+dy-H/2, x+dx+w/2, y+dy+H/2)
                        if any(b[0]-h < q[2] and b[2]+h > q[0] and b[1]-h*.6 < q[3] and b[3]+h*.6 > q[1] for *_, q in done): continue
                        if any(max(b[0]-q[0], q[0]-b[2], 0)+max(b[1]-q[1], q[1]-b[3], 0) < (50 if f > .7 else 32) for q in own): continue      # not beside the plate that says the same
                        if b[0] < 16 or b[1] < 16 or b[2] > s.W-16 or b[3] > s.H-16: continue
                        T_ = s.test(b, 1.)
                        if T_[0] or T_[3] or wet and T_[1] > 0: continue
                        if wet:
                            z = s.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(b[0]-8, b[2]+8, 12), np.linspace(b[1]-8, b[3]+8, 5))))
                            if not (z < 2.5).all(): continue
                        c += 5*T_[1]+1.5*over(b)      # a tower in the letters weighs like the whole way to the edge of the quarter
                        if (best is None or c < best[0]) and not (r and s.home.far(r, b, .8)[1]): best = c, b, h, h2, sz, se, wz, we
            if best and zh in NUDGE and s.S < 12:
                b = tuple(v+d for v, d in zip(best[1], NUDGE[zh]*2)); T_ = s.test(b, 1.); print('nudge', zh, 'blocked' if T_[0] or T_[3] else 'done')
                if not (T_[0] or T_[3]): best = (best[0], b, *best[2:])
            if not best and wet and not r: best = s.slant(zh, en, reg, x, y, c1, 240., 3., (19., 15.5, 12.5)) if ch else s.slant(zh, en, reg, x, y, c1)      # ch: a channel keeps its name inside its banks
            if best and len(best) == 2: done.append((zh, x, y, best[1])); used.append(id(r)); s.known(zh, en, best[1]); continue
            if not best: miss.append(zh); continue
            _, b, h, h2, sz, se, wz, we = best; cx = (b[0]+b[2])/2; pr = []
            for tx, q, k, sp, w, yy in ((zh, h, 'B', sz, wz, b[1]+h*.88), (en, h2, 'B', se, we, b[1]+h*1.08+h2*.9)):
                a = np.array([0, *np.cumsum([v*q+sp for v in adv(tx, reg, k)])[:-1]]); G_ = [[round(float(cx-w/2+v), 2), round(float(yy), 2), 0.] for v in a]; pr += [['g', q, k, reg, tx, 'none', round(h*w_*n_, 3), c1+('gs' if t > 3 else 'g')+l_, G_] for n_, l_ in ((.6, ''), (1., 'n')) for w_ in ((.2, .15, .1, .07) if t > 3 else (.17, .12, .08))]+[['g', q, k, reg, tx, c1, h*.045, c1+'h', G_]]
            s.mark(b, .5); s.put('area', pr, b, rank=90); done.append((zh, x, y, b)); used.append(id(r)); s.known(zh, en, b)
        print('areas', len(done), 'without room', miss); q = set(used); have = {v[0] for v in done}; return [r for r in P if id(r) not in q and not (r['kind'] == 'island' and r['zh'] in have)]
    def area_list(s, P):
        """what gets a large name: level, names, on water?, record, place"""
        at_ = {}; heavy = {re.sub('[（(].*', '', x['zh']) for x in s.st.values() if x['status'] == 'O' and -99 < s.pg(*x['xy'], x['ground'])[0] < s.W+99 and -99 < s.pg(*x['xy'], x['ground'])[1] < s.H+99 and any(s.lines[l['line']]['cls'] not in ('tram', 'lrt', 'apm') for l in x['lines'])}
        for r in P: at_.setdefault(r['zh'], r)
        def step(zh, r): return 2 if zh in AREA_UP or zh in heavy and zh not in AREA_DOWN and r['rank'] >= 62 else 3 if r['rank'] >= 70 else 4      # quarters that give a station its name are the known ones
        J = [(0, *q[:3], None, *at_[q[3]]['p'], *q[4:]) for q in AREA.get(s.c.get('areas'), ()) if q[3] in at_]; J = [({2: 1, 3: 3}.get(w, t), zh, en, w > 0, r, x+dx, y+dy) for t, zh, en, w, r, x, y, dx, dy in J]      # water: 1 largest, 2 as a sea, 3 as a quarter
        big = {r['en'] for r in P if r['kind'] in ('district', 'town')}
        for r in P:
            if r['zh'] in AREA_NO or r['kind'] == 'quarter' and (r['en'] in big or len(r['en'] or '') > 24): continue
            if r['kind'] in ('district', 'town') or r['kind'] == 'quarter' and r['rank'] >= 62 or r['kind'] == 'strait' or r['kind'] in ('bay', 'island') and r['rank'] >= 72:
                zh = re.sub('街道$', '', r['zh'] or '') if len(r['zh'] or '') > 3 else r['zh']
                if zh and r['en'] and len(zh) < 7: J.append((step(zh, r) if r['kind'] == 'quarter' else 2 if r['kind'] == 'island' and r['rank'] < 78 and zh not in ('氹仔', '路環', '路氹城') else 3 if zh.endswith('航道') else 1, zh, r['en'], r['kind'] in ('strait', 'bay'), r, *r['p']))      # fairways are lines on the chart, not seas
        return J
    def generic(s, r):
        if s.S < 12 and r.get('ai', -1) >= 0 and r['kind'] == 'park' and r['r'] >= 40:      # own ground is small: smaller type before no name
            n = len(s.out), s.lost['park']; s.plain_name(r)
            if len(s.out) == n[0] and s.lost['park'] > n[1]: s.lost['park'] = n[1]; s.plain_name(r, .78)
        else: s.plain_name(r)
    def plain_name(s, r, f_=1.):
        kd = r['kind']; K = KIND[kd]; reg = 1 if r['reg'] else 0; zh, en = r['zh'], r['en']; h = at(K[1], s.S)*s.tx*f_*(BIG.get(kd, 1.25) if s.c.get('thin') else 1.)
        if getattr(s, 'joint', 0) and K[2] == 'place' and kd != 'city': K = (*K[:2], 'hood', 'M'); h *= .8      # overview: districts and quarters stay behind the stations: smaller, grey, spaced, no heavy outline
        if getattr(s, 'joint', 0):
            if kd == 'city': h *= 1.25; K = (*K[:2], 'city', K[3])
            elif kd in ('bay', 'strait') and r['rank'] >= 72: h *= (3.6 if r['rank'] > 90 else 2.6 if r['rank'] > 85 else 1.9 if r['rank'] > 78 else 1.4)*(1 if kd == 'bay' else .8)
            elif kd == 'island' and r['rank'] >= 72: h *= 2.2 if r['rank'] > 85 else 1.6 if r['rank'] > 75 else 1.2; K = (*K[:2], K[2], 'B')
            elif kd == 'island' and not re.search('半[岛島]$|^(淇澳|海鸥|威远|大铲|潮连)岛$', zh or '') or kd == 'peak' and r['rank'] < 58: K = (*K[:2], K[2]+'x', K[3])      # islets and small hills one step fainter
        if not h: return
        if s.c.get('screen') and s.S > 30: h = min(h, {'city': 4.4, 'district': 2.9, 'town': 2., 'quarter': 1.8, 'peak': 1.55, 'water': 1.55, 'river': 1.6, 'strait': 1.8, 'bay': 1.6}.get(kd, 1.7))
        if en and not r['reg']: en = plain(en)
        if en and len(en) > 6: en = clean.bracket(en)
        if zh and kd in ('quarter', 'hood') and zh.endswith('街道') and len(zh) > 3: zh = zh[:-2]
        if zh: zh = zh.translate(FULLW)
        if zh and len(zh) > 14 and kd in ('estate', 'works', 'bld', 'campus'): return
        if zh and not en and re.fullmatch(r'[\d\W]+', zh): return
        if kd in ('village', 'hamlet', 'locality', 'estate', 'works') and not r['reg'] and s.S > 12: en = None if zh else en
        if zh and GEN.match(zh): return
        x, y = r['p']; S = s.S; R_ = r['r']/S
        D_ = {'bld': 26., 'peak': 40, 'estate': 40}.get(kd, 60. if kd != 'city' else 1e3) if S >= 12 else 130.      # large sheets: one name within 650 m
        if S < 12 and zh and zh.endswith('半島') and s.dup(zh[:-2], None, x, y, D_): return
        if s.sdup(zh, None if getattr(s, 'joint', 0) and (kd == 'district' or kd == 'town' and s.c.get('thin')) else en, x, y): return
        if s.dup(zh, en, x, y, D_, kd in ('bld', 'estate', 'campus', 'hospital', 'venue', 'civic', 'park', 'attraction', 'museum', 'temple', 'square')): return
        if kd in ('town', 'quarter', 'hood', 'village', 'hamlet') and zh and any(abs(q[0]-x) < 45 and abs(q[1]-y) < 45 for w in ('镇', '村', '街', '') for q in s.stn.get(zh.rstrip('镇村')+w, ())): return
        if kd == 'bld' and S < 50: h *= 1+min(max(r['rank']-45, 0), 40)/90
        wmax = max(h*8, 21*s.tx) if kd not in ('city', 'district') else 99; ens = []
        if en:
            h2 = max(h*.72, 1.45*s.tx) if zh else h; ens = [en]
            if width(en, h2, reg, 'M') > wmax and ' ' in en:
                n = min(3, math.ceil(width(en, h2, reg, 'M')/(wmax*1.12))); ens = wrap(en, n, lambda t: width(t, h2, reg, 'M')); mw = max(width(t, h2, reg, 'M') for t in ens)
                if mw > wmax*1.6 and n < 3: ens = wrap(en, n+1, lambda t: width(t, h2, reg, 'M'))
                if max(width(t, h2, reg, 'M') for t in ens) > 2.2*wmax: return
        sym = []; m = .9*s.tx; extra = None
        if kd == 'peak':
            q = .95*s.tx; sym = [['p', K[2], 'halo', .5, [[x-q, y+q*.55], [x+q, y+q*.55], [x, y-q*1.1]]]]
            if r['h'] == r['h'] and abs(r['h']-r['g']) < max(60, .3*r['h']): extra = f"{r['h']:.0f} m"
        elif kd in ('monument', 'temple', 'viewpoint', 'ferry', 'cave', 'lighthouse', 'tower', 'museum', 'civic', 'saddle') or (kd in ('hospital', 'campus', 'venue', 'attraction') and r['src'] == 'poi'): sym = [['c', x, y, .5*s.tx, K[2], 'halo', .35]]
        _, B = s.block(zh, ens, h, reg, K[3], 0, 0, .5, K[2], extra); W = B[2]; H = B[3]; W = B[2]-B[0]; cand = []
        if sym:
            if s.test((x-1, y-1, x+1, y+1), 0)[0]: return
            for c0, cx, ty, al in ((0, x+m+.5, y-H/2, 0), (.2, x, y-m-H, .5), (.3, x-m-.5, y-H/2, 1), (.4, x, y+m, .5), (.6, x+m, y-m*.4-H, 0), (.7, x+m, y+m*.4, 0), (.8, x-m, y-m*.4-H, 1), (.9, x-m, y+m*.4, 1)): cand.append((c0, cx, ty, al))
        elif kd == 'bld':
            up = min(R_, 5)*.55
            for c0, dx, ty in ((0, 0, y-H/2), (.2, 0, y-up-H), (.6, 0, y+up*.6), (.9, 0, y+up+1.5), (1., W/2+R_, y-H/2), (1., -W/2-R_, y-H/2), (1.3, 0, y-up-H-2), (1.5, W*.35, y-up-H-.5), (1.5, -W*.35, y-up-H-.5)): cand.append((c0, x+dx, ty, .5))
        else:
            big = kd in ('city', 'district', 'town', 'quarter', 'hood', 'strait', 'bay', 'island', 'airport'); rr = {'city': 85., 'district': 22.}.get(kd) if S >= 15 and kd in ('city', 'district') else max(R_*.45, 4 if not big else h*2.6)
            for f in ((0, .08, .16, .25, .35, .45, .6, .8, 1.) if kd in ('city', 'district') else (0, .35, .7, 1.)):
                for a in range(1 if f == 0 else 10): an = a*math.pi/5; cand.append((f*1.6, x+rr*f*math.cos(an), y+rr*.8*f*math.sin(an)-H/2, .5))
        if kd == 'city' and getattr(s, 'joint', 0):
            for f in (.03, .05, .11, .2, .3): cand += [(f*1.6, x+rr*f*math.cos(a*math.pi/8), y+rr*.8*f*math.sin(a*math.pi/8)-H/2, .5) for a in range(16)]
            if zh in COAST or s.c.get('thin') and zh in PLACE: p = (s.c.get('thin') and PLACE.get(zh)) or COAST[zh]; cand = [(-1.5+math.hypot(i, j)*.06, p[0]+i*4, p[1]+j*4-H/2, .5) for i in range(-4, 5) for j in range(-4, 5)]+cand
        if S < 30 and r.get('ai', -1) >= 0 and not sym:
            sp = s.ground_spot(r, W, H); cand = [(c, a, b-H/2, .5) for c, a, b in sp] or cand
        land = S > 14 and kd == 'bld' and zh in LAND
        if kd == 'bld' and (r['rank'] >= 62 or land):
            for q in (2.5, 5, 8, 12, 16):
                if q > 5 and S >= 15 and not (land and q < 9): break
                for a in range(16): an = a*math.pi/8; cand.append((1.4+q*.09, x+math.cos(an)*(W/2+q), y+math.sin(an)*(H/2+q)-H/2, .5))
        if kd == 'bld':
            if r['rank'] >= 38 and kd in ('civic', 'museum', 'campus', 'hospital') and s.S < 12:   # stands behind something: aim at the roof
                for up in (0, 12, 25, 40, 60):
                    if bool(s.visible(x, y-up*s.cam.cph/s.S if hasattr(s.cam, 'cph') else y-up*math.cos(math.radians(55))/s.S, r['z']+up, 8.)[0]): y -= up*math.cos(math.radians(55))/s.S; r['z'] += up; break
            if not bool(s.visible(x, y, r['z'], 8.)[0]): return
        elif sym and kd != 'peak':
            if not bool(s.visible(x, y, r['z'], 12.)[0]): return
        gone = s.ghost(r, x, y) if kd == 'bld' and s.cuts else 0
        if gone == 1:                                  # drawn as glass while the station is open: name at the foot of the building
            s.sc = 1; ft = (r['z']-r['g'])*math.cos(math.radians(55))/S; bg = None
            for f in (.75, .85, .67, .95, 1.05, .6, .52, .45):
                yy = y+ft*f; zf = r['z']-(r['z']-r['g'])*min(f, 1)
                if not bool(s.visible(x, yy, zf, 10., 1)[0]): continue
                for dx in (0, .25, -.25, .5, -.5)+((.75, -.75, 1., -1., 1.2, -1.2) if r['rank'] >= 62 and f > .6 else ()):
                    b = (x+dx*W-W/2, yy-H/2, x+dx*W+W/2, yy+H/2); T_ = s.test(b, .3)
                    if T_[0] or T_[3]: continue
                    c = abs(f-.75)*2+abs(dx)*1.5+2*T_[1]+.6*T_[2]
                    if bg is None or c < bg[0]: bg = c, x+dx*W, yy-H/2
            if bg:
                pr, b = s.block(zh, ens, h, reg, K[3], bg[1], bg[2], .5, K[2]+'l', extra); s.mark(b, .25); s.put(kd, [[*v[:9], v[9]+'l'] if v[0] == 't' else v for v in pr], b, m=L | R, rank=r['pri']); s.known(zh, en, b)
        s.sc = 2 if gone else 0; rb = s.solid and kd != 'bld' and not sym      # wall with lines: any place off the ribbons comes first
        best = None; wm = {'bld': .6, 'peak': .5}.get(kd, 2.2); home_ = kd in ('bay', 'strait', 'island', 'islet', 'district', 'town', 'quarter')
        for c0, cx, ty, al in cand:
            bx0 = cx-al*W; b = (bx0, ty, bx0+W, ty+H); T_ = s.test(b, .45 if kd != 'bld' else .3)
            if T_[0] or T_[3] or home_ and s.home.far(r, b)[1]: continue
            c = c0+(40 if K[2][:4] == 'hood' else 4)*T_[1]+wm*T_[2]+(2 if rb and T_[1] > 0 else 0)
            if kd == 'city' and getattr(s, 'joint', 0): c += s.busy(b)*1.2+(.05*sum(b[0] < q[0] < b[2] and b[1] < q[1] < b[3] for q in s.small.values()) if s.c.get('thin') else 0)
            if best is None or c < best[0]: best = c, cx, ty, al
        wide = kd in ('bay', 'strait') and r['rank'] >= 72
        if getattr(s, 'joint', 0) and (wide or not best and kd == 'island' and r['r'] > 0):      # large waters, and islands without room: on open water, over no line
            old = best; best = None; Q = 45 if wide else r['r']/S*1.4+W/2
            for i in np.arange(-Q, Q+.1, .8):
                for j in np.arange(-Q, Q+.1, .8):
                    b = (x+i-W/2, y+j-H/2, x+i+W/2, y+j+H/2); c = math.hypot(i, j)/Q*3
                    if best and c >= best[0]: continue
                    T_ = s.test(b, .35)
                    if T_[0] or T_[1] or T_[3]: continue
                    z = s.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(b[0], b[2], 7), np.linspace(b[1], b[3], 4))))
                    if (z < 2.5).mean() > .9 and not (wide and s.home.far(r, b)[1]): best = c, x+i, b[1], .5
            best = best or old
        if s.c.get('thin') and kd in ('city', 'district', 'town'):       # on no station dot
            v = s.between(r, zh, ens, reg, K, h)
            if v: h, best, W, H = v
        elif kd == 'district' and getattr(s, 'joint', 0) and (not best or best[0] > 3.4 or s.test((best[1]-W/2, best[2], best[1]+W/2, best[2]+H), .3)[1] > 0):
            v = s.between(r, zh, ens, reg, K, h); best = None
            if v: h, best, W, H = v
        if s.solid and kd == 'district' and (not best or s.test((best[1]-best[3]*W, best[2], best[1]-best[3]*W+W, best[2]+H), .5)[1] > 0):
            for f in (1., .86, .74):                   # free ground inside the district, smaller type if need be
                b3 = None; h3 = h*f; e3 = [en] if en else []; _, B = s.block(zh, e3, h3, reg, K[3], 0, 0, .5, K[2], extra); w3, H3 = B[2]-B[0], B[3]
                for i, j in sorted(((i, j) for i in range(-60, 61, 2) for j in range(-60, 61, 2) if i*i+j*j <= 3600), key=lambda q: math.hypot(*q)):
                    b = (x+i-w3/2, y+j-H3/2, x+i+w3/2, y+j+H3/2); T_ = s.test(b, .6)
                    if T_[0] or T_[1] or T_[3] or s.home.far(r, b)[0]: continue
                    b3 = 1., x+i, y+j-H3/2, .5; break
                if b3: best, h, W, H, ens = b3, h3, w3, H3, e3; break
            print('district', zh, 'free of ribbons' if b3 else 'no free place', f, round(math.hypot(best[1]-x, best[2]+H/2-y)) if best else '')
        if not best: s.lost[kd] += 1; s.lostn += [(r['zh'] or r['en'], round(r['rank']))] if r['rank'] > 30 and (s.S < 12 or s.c.get('thin') or kd == 'district') else []; return
        lim = 5.4 if land and S < 30 or rb else 3.4
        if best[0] > lim: s.lost[kd] += 1; s.c.get('thin') and s.lostn.append((zh, 1)); return
        if land and S > 30 and best[0] > 1.55:                    # small scales: no line through other names
            tx = best[1]-best[3]*W; q = (min(max(x, tx), tx+W), min(max(y, best[2]), best[2]+H)); n_ = int(math.hypot(q[0]-x, q[1]-y)/.35)+1
            if sum(s.probe((x+(q[0]-x)*u/n_)*s.k, (y+(q[1]-y)*u/n_)*s.k, .3)[0] > 0 for u in range(3, n_-1)) > 3: s.lost[kd] += 1; return
        pr, b = s.block(zh, ens, h, reg, K[3], best[1], best[2], best[3], K[2], extra); s.mark(b, .25)
        if sym: s.mark((x-1, y-1, x+1, y+1), 0); pr = sym+pr
        if kd == 'bld' and best[0] > 1.55:             # label away from its building: thin line to the roof
            q = [min(max(x, b[0]), b[2]), min(max(y, b[1]), b[3])]; dl = math.hypot(q[0]-x, q[1]-y)
            if dl > 1.2 and (land or not s.probe(x*s.k, y*s.k, .5*s.k)[0]):
                ln = [['l', 'halo', .5, [[x, y], q]], ['l', K[2], .2, [[x, y], q]], ['c', x, y, .42, K[2], 'halo', .25]]
                u = np.linspace(0, 1, 40); iy = np.clip((y+(q[1]-y)*u)*s.k, 0, s.o.shape[0]-1).astype(int); ix = np.clip((x+(q[0]-x)*u)*s.k, 0, s.o.shape[1]-1).astype(int)
                if not gone and (s.o[iy, ix] & OPEN).any(): s.put('leader', ln, b, m=L0 | R0, rank=r['pri'])      # a line never crosses an opening
                else: pr = ln+pr
                _line(s.o, np.array([[x, y], q])*s.k, .4*s.k, SC[s.sc][0])
        s.put(kd, pr, b, m=L0 | R0 if gone else ALL, rank=r['pri']); s.known(zh, en, b)
    def famous(s, P):
        """buildings and squares everybody looks for: named in every edition; where the usual place fails, farther away on a line"""
        T = {}; miss = []
        for r in P:
            if r['kind'] == 'bld' and r['src'] == 'model' and r['rank'] >= 50 and (r['zh'] or r['en']) in _models() or r['zh'] in LAND or r['zh'] in FAME:
                if r['zh'] or r['en']: k = clean.key(r['zh'] or r['en']); T[k] = max(T.get(k, r), r, key=lambda q: (q['src'] == 'model', q['rank']))
        def have(r):
            m = 0; k = {clean.key(v) for v in (r['zh'], r['en']) if v}
            for o in s.out:
                if abs(o['b'][0]-r['p'][0]) < 140 and abs(o['b'][1]-r['p'][1]) < 140 and any(clean.key(p[6]) in k for p in o['p'] if p[0] == 't'): m |= o['m']
            return m & s.mask
        for r in sorted(T.values(), key=lambda r: (-r['rank'], r['zh'] or '')):
            if not have(r): s.generic(r)
            left = s.mask & ~have(r)
            for bits, cut in (((L | R), 1), ((L0 | R0), 0)) if s.cuts else ((ALL, 0),):
                if left & bits:
                    v = s.far(r, bits, cut)
                    if v: miss.append((r, bits, 'open' if cut else 'closed' if s.cuts else '', v))
        s.sc = 0; return len(T), have, miss
    def far(s, r, bits, cut):
        x, y = r['p']; S = s.S; z = r['z']; gone = s.ghost(r, x, y) if cut else 0; dn = lambda f: (z-r['g'])*f*math.cos(math.radians(55))/S
        if gone == 2:                                  # the houses are taken away: the line ends on the ground beside the opening
            y += dn(1.); q = [(math.hypot(u, v), x+u, y+v) for u in range(-45, 46, 3) for v in range(-45, 46, 3) if 0 < x+u < s.W and 0 < y+v < s.H and not s.probe((x+u)*s.k, (y+v)*s.k, 1.5*s.k)[0]]
            if not q: return 'removed'
            _, x, y = min(q)
        else:
          for f in (.6, .75, .45, .9, 1., .3, .15, 0) if gone else (0, .15, .3, .5, .7, .9):       # highest part in sight
            if s.visible(x, y+dn(f), z-(z-r['g'])*f, 9., cut)[0]: y += dn(f); break
          else: return 'hidden'
        zh, en = r['zh'], r['en']; reg = 1 if r['reg'] else 0; s.sc = (1 if cut else 2) if s.cuts else 0; en = en and (clean.bracket(en))
        for f in (1., .85, .72, .62):
            h = 3.*s.tx*f; ens = []
            if en: n = 1 if width(en, h*.72, reg, 'M') < h*9 or ' ' not in en else 2; ens = wrap(en, n, lambda t: width(t, h*.72, reg, 'M'))
            _, B = s.block(zh, ens, h, reg, 'M', 0, 0, .5, 'ink'); W, H = B[2]-B[0], B[3]; best = None
            for q in (1.5, 4, 7, 11, 16, 22, 29, 37, 46, 56, 68):
                for a in range(24):
                    u, v = math.cos(a*math.pi/12), math.sin(a*math.pi/12); e = min((W/2)/max(abs(u), 1e-6), (H/2)/max(abs(v), 1e-6)); cx, cy = x+u*(e+q), y+v*(e+q); b = (cx-W/2, cy-H/2, cx+W/2, cy+H/2); T_ = s.test(b, .35)
                    if T_[0] or T_[3]: continue
                    p = (min(max(x, b[0]), b[2]), min(max(y, b[1]), b[3])); dl = math.dist(p, (x, y)); k = max(2, int(dl/.6)); nx = sum(s.probe((x+(p[0]-x)*i/k)*s.k, (y+(p[1]-y)*i/k)*s.k, .4*s.k)[0] > 0 for i in range(2, k))
                    if nx > (2 if f > .8 else 4): continue
                    c = q*.12+2*T_[1]+.8*T_[2]+nx
                    if best is None or c < best[0]: best = c, b, p, dl
                if best: break
            if best: break
        if not best: return 'no room'
        _, b, p, dl = best; pr, b = s.block(zh, ens, h, reg, 'M', (b[0]+b[2])/2, b[1], .5, 'ink'); s.mark(b, .25)
        if dl > 1.2: pr = [['l', 'halo', .6, [[x, y], list(p)]], ['l', 'ink', .22, [[x, y], list(p)]], ['c', x, y, .45, 'ink', 'halo', .25]]+pr; _line(s.o, np.array([[x, y], p])*s.k, .4*s.k, SC[s.sc][0])
        s.put(r['kind'] if r['kind'] == 'square' else 'bld', pr, b, m=bits, rank=r['pri']); s.known(zh, en, b)
    def once(s, P):
        """districts are mapped at their seat and at their middle: the place with more stations stays"""
        Q = np.array([v[0][0] for v in s.markers.values()] if not s.c.get('thin') else list(s.small.values())); near = lambda r: int((np.hypot(Q[:, 0]-r['p'][0], Q[:, 1]-r['p'][1]) < 30).sum()); best = {}
        for r in P:
            if r['zh'] == '大鹏新区': r['kind'] = 'district'; r['pri'] = r['rank']+PRI['district']
            if not s.c.get('thin') and r['kind'] == 'district' and r['zh'] in SEAT: r['p'] = SEAT[r['zh']]
            if r['kind'] == 'district' and (r['zh'] not in best or near(r) > near(best[r['zh']])): best[r['zh']] = r
        s.seats = [(r['zh'], r['p']) for r in best.values()]; return [r for r in P if r['kind'] != 'district']+list(best.values())
    def between(s, r, zh, ens, reg, K, h):
        """district without room at its place: smaller, between the lines, nearer to its own middle than to that of any other district"""
        x, y = r['p']; oth = [q for n, q in s.seats if n != r['zh']] if r['kind'] == 'district' else []
        for f in (1., .85) if r['kind'] == 'city' else (1., .85, .72) if s.c.get('thin') else (1., .85, .72, .62, .54, .5, .46):
            pr, B = s.block(zh, ens, h*f, reg, K[3], 0, 0, .5, K[2]); W, H = B[2]-B[0], B[3]; best = None; row = [(q[1], q[2]-q[3]*.86-H/2, q[1]+width(q[6], q[3], q[5], q[4]), q[2]+q[3]*.18-H/2) for q in pr if q[0] == 't'] if r['kind'] == 'city' else [(-W/2, -H/2, W/2, H/2)]
            st, rg, mg = (.8, 1., .3) if f > .6 else (.3, .35, .12); rg = .14 if r['zh'] in SEAT and not s.c.get('thin') else rg      # places set by hand: stay there
            for i in np.arange(-42*rg, 42*rg+.1, st):
                for j in np.arange(-34*rg, 34*rg+.1, st):
                    d = math.hypot(i, j)
                    if best and d >= best[0] or any(math.dist((x+i, y+j), q) < d for q in oth): continue
                    if r['kind'] != 'city' and s.home.far(r, (x+i-W/2, y+j-H/2, x+i+W/2, y+j+H/2))[1]: continue
                    if not any(T_[0] or T_[1] or T_[3] for T_ in (s.test((x+i+a, y+j+b, x+i+c, y+j+e), mg) for a, b, c, e in row)): best = d, x+i, y+j-H/2, .5
            if best: return h*f, (0., *best[1:]), W, H
    def massif(s, P, d=9000):
        """one summit per massif: the highest within d metres"""
        top = []
        for r in sorted([r for r in P if r['kind'] == 'peak' and r['zh']], key=lambda r: -max(r['g'], r['h'] if r['h'] == r['h'] else 0)):
            if r['g'] >= 380 and not any(math.hypot(r['x']-q['x'], r['y']-q['y']) < d for q in top): top.append(r)
        return [r for r in P if r['kind'] != 'peak']+top
    def twins(s):
        """the same name in two classes within 1.5 km stays once, in the class that suits it; a summit keeps its mark and height. Stations are not touched"""
        by = collections.defaultdict(list); n = collections.Counter(); ex = []; far = 1500/s.S
        for o in s.out:
            t = next((p[6] if p[0] == 't' else p[4] for p in o['p'] if p[0] in 'tg'), None)
            if t and o['m'] & s.mask and o['k'] not in ('station', 'exit', 'platform', 'badge', 'tag', 'ref', 'leader', 'dot'): by[t].append((fits(o['k'], t), -o['r'], len(by[t]), o))
        for t, v in by.items():
            if len({q[3]['k'] for q in v}) < 2: continue
            v.sort(key=lambda q: q[:3]); c = lambda o: ((o['b'][0]+o['b'][2])/2, (o['b'][1]+o['b'][3])/2)
            for i, (*_, o) in enumerate(v):
                for *_, a in v[:i]:
                    if a['k'] != o['k'] and a['m'] & o['m'] and math.dist(c(a), c(o)) < far:
                        y = [p for p in o['p'] if p[0] == 't' and p[6].endswith(' m')]; z = [p for p in o['p'] if p[0] == 'p']
                        if o['k'] == 'peak' and y and z and a['m'] & o['m'] == o['m']: q = z[0][4]; y = y[0][:]; w = width(y[6], y[3], y[5], y[4]); y[1] = round(q[0][0]-.5-w if o['b'][2] < q[2][0] else q[1][0]+.4, 3); y[2] = round(q[0][1]+.15, 3); o['p'] = [z[0], y]; o['b'] = [round(v_, 2) for v_ in (y[1], y[2]-y[3], y[1]+w, y[2]+.3)]
                        else: o['m'] &= ~a['m']
                        n[a['k'], o['k']] += 1; ex.append(t); break
        s.out = [o for o in s.out if o['m']]; print('same name in two classes, kept once:', len(set(ex)), 'names,', sum(n.values()), 'entries', dict(n), ' '.join(dict.fromkeys(ex)))
    def known(s, zh, en, b):
        c = ((b[0]+b[2])/2, (b[1]+b[3])/2)
        for n in (zh, en):
            if n: s.names[n].append(c)
        for i in range(-1, 2):
            for j in range(-1, 2): s.cell[int(c[0]//30)+i, int(c[1]//30)+j].append(zh or en)
        if en: s.words.append((*c, set(re.findall(r'[a-z\d]+', en.lower()))))
    def ghost(s, r, x, y):
        """while the stations are open: 0 building as usual, 1 drawn as glass, 2 removed"""
        if any(math.hypot(q[0]-r['x'], q[1]-r['y']) < 25 for q in s.hide): return 2
        gx, gy = [v.ravel() for v in np.meshgrid(x+np.linspace(-4, 4, 5), y+np.linspace(-1, 7, 5))]; zc = s.zc.look(gx, gy); zb = s.zb.look(gx, gy); hb = max(12, .3*(r['z']-r['g'])); ok = np.isfinite(zc) & np.isfinite(zb) & (zb < 9e3); m = ok & (zb > r['g']+hb)
        if ok.sum() > 12: return int(m.sum() > 0 and (zc[m] < zb[m]-8).mean() > .5)
        ft = (r['z']-r['g'])*math.cos(math.radians(55))/s.S; f = np.linspace(.03, .5, 8); zc = s.zc.look(np.full(8, x), y+ft*f); m = np.isfinite(zc) & (zc < 9e3)      # no picture without openings here: compare with the height of the roof
        return int(ft > 2 and m.sum() > 4 and (zc[m] < r['z']-(r['z']-r['g'])*f[m]-hb).mean() > .7)
    # ---- names along lines
    def lines_in(s):
        F = pc.field; x0, y0, x1, y1 = s.bb; t = pq.read_table(D+'carto_lines.parquet', filters=(F('x1') > x0) & (F('x0') < x1) & (F('y1') > y0) & (F('y0') < y1)).to_pylist(); t = clean.lines(t); out = []; S = s.S
        for r in t:
            c = r['cls']; mm = r['len']/S
            if r['zh'] == '平洲水道': r['en'] = 'Pingzhou Waterway'
            if s.c.get('thin') and not (r['typ'] == 'river' and mm > (200 if (r['zh'] or '').endswith('水道') else 150) and re.search('江$|水道$|^流溪河$|^深圳河$', r['zh'] or '')): continue
            if r['typ'] == 'river': ok = mm > (12 if S < 8 else 34 if S < 50 else 60); sz = min(1.7+mm/120, at((3.6, 3.2, 2.2), S)); pri = 40+mm/12
            elif r['typ'] == 'bridge': ok = mm > 14 and S < 50; sz = at((2.5, 2., 1.6), S); pri = 34+mm/8
            elif r['typ'] == 'ref': ok = mm > 18 and (S < 50 or c == 1); sz = at((2.1, 1.9, 1.5), S); pri = 26-c
            else:
                lim = 12 if S <= 8 else 5 if S <= 14 else 4 if S <= 25 else 1 if S <= 60 else 0; ok = c <= lim and mm > (9 if S < 8 else 16); sz = at(({1: 2.5, 2: 2.4, 3: 2.3, 4: 2.2, 5: 2.}.get(c, 1.85), {1: 2.2, 2: 2.2, 3: 2.1, 4: 1.9}.get(c, 1.7), 1.6), S); pri = 18+{1: 26, 2: 26, 3: 22, 4: 17, 5: 11, 6: 4, 8: 2}.get(c, 0)+(min(mm/10, 26) if S < 8 and c < 6 else min(mm/40, 8))      # large sheets: the long streets come before ordinary houses
            if ok: r['sz'] = sz*s.tx; r['pri'] = pri; out.append(r)
        return out
    def street(s, r):
        V = s.V[r['v0']:r['v0']+r['nv']].astype('f8'); S = s.S; cb = s.bb; m = (V[:, 0] > cb[0]-50) & (V[:, 0] < cb[2]+50) & (V[:, 1] > cb[1]-50) & (V[:, 1] < cb[3]+50)
        if m.sum() < 2: return
        z = V[:, 2]; n_ = np.isnan(z)
        if n_.any(): z[n_] = s.G(V[n_, 0], V[n_, 1])
        X, Y = s.pg(V[:, 0], V[:, 1], z); st = .5*s.tx; d = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
        if d[-1] < 6: return
        n = int(d[-1]/st)+1; q = np.arange(n)*st; P = np.stack([np.interp(q, d, X), np.interp(q, d, Y)], 1); Z = np.interp(q, d, z); ker = (15 if r['typ'] == 'river' and S > 20 and n > 60 else 9) if n > 30 else 5
        if n > ker*2: pad = ker//2; E = np.concatenate([np.repeat(P[:1], pad, 0), P, np.repeat(P[-1:], pad, 0)]); P = np.stack([np.convolve(E[:, k], np.ones(ker)/ker, 'valid') for k in (0, 1)], 1)
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]          # smoothing shortens the line: even steps again, or letters overlap
        if d[-1] < 6: return
        n = int(d[-1]/st)+1; q = np.arange(n)*st; Z = np.interp(q, d, Z); P = np.stack([np.interp(q, d, P[:, k]) for k in (0, 1)], 1)
        zh, en = r['zh'], r['en']; reg = 1 if r['reg'] else 0; h = r['sz']; color = 'water' if r['typ'] == 'river' else 'ink'
        if en and not r['reg']: en = plain(en)
        if en: en = re.sub(r'\s*[(（].*$', '', en) or en
        if r['typ'] == 'ref': return s.shield(r, P, Z)
        vis = s.visible(P[:, 0], P[:, 1], Z, 5. if r['typ'] != 'river' else 8.).astype('i8'); blk = np.zeros(n, 'i8'); rib = np.zeros(n); off = s.solid and r['typ'] != 'river'
        for i in range(n): a, b, _ = _probe(s.o, P[i, 0]*s.k, P[i, 1]*s.k, h*.62*s.k); blk[i] = a > 0 or off and b > 0; rib[i] = b
        gap = {'river': 170, 'bridge': 1e4}.get(r['typ'], 110 if r['cls'] <= 4 else 200); name = zh or en; hw = min(.34, .1+h*.07)*s.tx; put = 0; full = 0
        two = zh and en and r['typ'] != 'river'
        opts = [(f'{zh}  {en}', 0)]+([(None, 0)] if two and r['cls'] <= 6 else [])+[(zh, 0), (en, 1)] if two else [(f'{zh}  {en}', 0), (zh, 0)] if zh and en else [(name, 0)]
        for text, only in opts:
            if text is None:                           # two lines along the road
                if any(s.stack(r, P, vis, rib, zh, en, h*q, reg, color, hw, name, gap, st) for q in (1, .86, .74)): put += 1; break
                continue
            if only and not put: break
            nm = en if only else name; h0 = h; lat = 1 if only else 0
            nz = 0 if lat else len(zh) if zh and en and text != zh else len(text) if zh else 0; hs = [h if k < nz or not zh else h*.82 for k in range(len(text))]; a = adv(text, reg, 'M'); w = sum(x*y for x, y in zip(a, hs)); Wn = int(w/st)+2
            for rep in range(12):
                i, c = _along(P, vis, blk, rib, Wn, 0)
                if i < 0 or c > 4.5: break
                mid = P[i+Wn//2]
                if any(math.hypot(mid[0]-q[0], mid[1]-q[1]) < gap for q in s.names.get(nm, ())): blk[i+Wn//2-2:i+Wn//2+3] = 1; continue
                seg = P[i:i+Wn+1]
                if s.flip(seg, w): seg = seg[::-1]
                pos = (len(seg)-1)*st/2-w/2; xy = []; tt = np.arange(len(seg))*st
                for ch, aw, hh in zip(text, a, hs):
                    e = aw*hh; A_ = [np.interp(pos+k*e, tt, seg[:, 0]) for k in (-.4, 1.4)]; B_ = [np.interp(pos+k*e, tt, seg[:, 1]) for k in (-.4, 1.4)]; an = math.atan2(B_[1]-B_[0], A_[1]-A_[0]); cx = np.interp(pos+e/2, tt, seg[:, 0]); cy = np.interp(pos+e/2, tt, seg[:, 1]); base = .36*h
                    xy.append([round(float(cx-math.cos(an)*e/2-math.sin(an)*base), 3), round(float(cy-math.sin(an)*e/2+math.cos(an)*base), 3), round(an, 4)]); pos += e
                _line(s.o, seg*s.k, h*.62*s.k, HARD); b = (seg[:, 0].min()-h, seg[:, 1].min()-h, seg[:, 0].max()+h, seg[:, 1].max()+h); s.put(r['typ'], [['g', round(q_, 3), 'M', reg, text[a_:b_], color, round(hw, 3), 'halo', xy[a_:b_]] for a_, b_, q_ in ((0, nz, h), (nz, len(text), h*.82 if zh else h)) if b_ > a_], tuple(map(float, b)), rank=r['pri']); s.names[nm].append(tuple(mid)); put += 1; full = text != zh; blk[max(0, i-int(gap/st)+Wn):i+int(gap/st)] = 1
            if put and (only or not two or full): break
    def glyphs(s, text, h, reg, seg, st, pos, off):
        a = adv(text, reg, 'M'); xy = []; tt = np.arange(len(seg))*st
        for aw in a:
            e = aw*h; A_ = [np.interp(pos+k*e, tt, seg[:, 0]) for k in (-.6, 1.6)]; B_ = [np.interp(pos+k*e, tt, seg[:, 1]) for k in (-.6, 1.6)]; an = math.atan2(B_[1]-B_[0], A_[1]-A_[0]); cx = np.interp(pos+e/2, tt, seg[:, 0]); cy = np.interp(pos+e/2, tt, seg[:, 1])
            xy.append([round(float(cx-math.cos(an)*e/2-math.sin(an)*off), 3), round(float(cy-math.sin(an)*e/2+math.cos(an)*off), 3), round(an, 4)]); pos += e
        return xy
    def stack(s, r, P, vis, rib, zh, en, h, reg, color, hw, name, gap, st):
        h2 = h*.8; wz = width(zh, h, reg, 'M'); we = width(en, h2, reg, 'M'); w = max(wz, we); Wn = int(w/st)+2; n = len(P); blk = np.zeros(n, 'i8'); half = (h+h2)*.55; got = 0
        for i in range(n): a, b, _ = _probe(s.o, P[i, 0]*s.k, P[i, 1]*s.k, half*s.k); blk[i] = a > 0 or s.solid and b > 0
        for rep in range(12):
            i, c = _along(P, vis, blk, rib, Wn, 0)
            if i < 0 or c > 4.6: break
            mid = P[i+Wn//2]
            if any(math.hypot(mid[0]-q[0], mid[1]-q[1]) < gap for q in s.names.get(name, ())): blk[i+Wn//2-2:i+Wn//2+3] = 1; continue
            seg = P[i:i+Wn+1]; seg = seg[::-1] if s.flip(seg, w) else seg; L_ = (len(seg)-1)*st; pr = [['g', round(q, 3), 'M', reg, t, color, round(hw, 3), 'halo', s.glyphs(t, q, reg, seg, st, (L_-u)/2, o)] for t, q, u, o in ((zh, h, wz, -h*.06), (en, h2, we, h2*.95))]
            _line(s.o, seg*s.k, half*s.k, HARD); b = (seg[:, 0].min()-half, seg[:, 1].min()-half, seg[:, 0].max()+half, seg[:, 1].max()+half); s.put(r['typ'], pr, tuple(map(float, b)), rank=r['pri']); s.names[name].append(tuple(mid)); s.names[en].append(tuple(mid)); got += 1; blk[max(0, i-int(gap/st)+Wn):i+int(gap/st)] = 1
        return got
    def flip(s, seg, w): return seg[-1, 0] < seg[0, 0]-(0 if abs(seg[-1, 0]-seg[0, 0]) > .15*w else (1e9 if seg[-1, 1] < seg[0, 1] else -1e9))
    def shield(s, r, P, Z):
        t = r['zh']; g = 130.
        if r['reg'] == 1:
            if not re.fullmatch(r'\d{1,2}', t): return
            f, c, e = 'road_b', 'white', 'white'
        elif re.fullmatch(r'[GS]\d{1,4}', t): n = len(t); f, c, e = ('road_g', 'white', 'white') if (t[0] == 'G' and n != 4) or (t[0] == 'S' and n < 4) else ('road_r', 'white', 'white') if t[0] == 'G' else ('road_y', 'black', 'white')
        else: return
        h = r['sz']*1.35; fs = r['sz']; w = max(width(t, fs, 0, 'B')+h*.5, h*1.1); vis = s.visible(P[:, 0], P[:, 1], Z, 5.); step = max(1, int(6/.5))
        for i in list(range(len(P)//2, len(P), step))+list(range(len(P)//2-step, 0, -step)):
            x, y = map(float, P[i])
            if not vis[i] or any(math.hypot(x-q[0], y-q[1]) < g for q in s.names.get('#'+t, ())): continue
            b = (x-w/2, y-h/2, x+w/2, y+h/2); T_ = s.test(b, .4)
            if T_[0] or T_[3] or T_[1] > .1: continue
            s.mark(b, .2); s.names['#'+t].append((x, y)); s.put('ref', [['r', b[0], b[1], w, h, h*.2, f, e, .16, None], ['t', b[0]+(w-width(t, fs, 0, 'B'))/2, y+fs*.365, fs, 'B', 0, t, c, 0, None]], b, rank=r['pri'])
    def run(s):
        if s.c.get('quiet'): import quiet; return quiet.run(s)
        s.sc = 0; s.lost = collections.Counter(); s.lostn = []; s.slab = {}; s.pushed = []; s.words = []; s.cell = collections.defaultdict(list); s.stn = collections.defaultdict(list); s.network()
        g_ = s.generic
        def generic(r): g_(r); s.sc = 0
        s.thinned = 1; s.solid = 14 < s.S < 30 and bool(s.mask & L)      # wall with lines: names of roads and districts keep off the ribbons
        s.generic = generic; ST = {x['zh'] for x in s.st.values()}; P = [r for r in s.points() if not (r['kind'] == 'bld' and (r['zh'] or '').endswith('站') and {r['zh'], re.sub('(火车|火車|铁路|鐵路|高铁)?站$', '', r['zh'])} & ST)];      # the plate names the station house
        P = s.once(P) if 50 <= s.S < 300 and not s.c.get('screen') else P; P = s.massif([dict(r, p=PLACE.get(r['zh'], r['p'])) for r in P if thin(r) or r['kind'] == 'peak']) if s.c.get('thin') else P; top = 66 if s.S < 12 else 98 if s.S < 30 else 200; isf = lambda r: r['kind'] == 'city' or r['kind'] == 'bld' and (r['rank'] >= top or s.S > 14 and r['zh'] in LAND) and r['src'] == 'model'; first = [r for r in P if isf(r) and r['kind'] != 'city']
        for r in first:                                # keep the station box off the heads of well-known towers
            if s.visible(*r['p'], r['z'], 8.)[0]: _disc(s.o, r['p'][0]*s.k, (r['p'][1]+1.5)*s.k, 3.2*s.k, MESH)
        if s.S <= 10: s.exits(); s.platforms()
        main = lambda x: s.S > 30 and len({l['line'] for l in x['lines'] if l['status'] != 'P'}) > 2 and x['status'] != 'P'
        s.joint = 50 <= s.S < 300 and not s.c.get('screen')
        if s.joint:                                    # overview: the names of the cities leave the interchanges room, then all station names together
            keep = s.o.copy(); n = len(s.out)
            for i, x in s.st.items():
                if i in s.markers and main(x) and s.inside(*s.markers[i][0][0], -.5): p = s.markers[i][0][0]; s.mark((p[0]-9, p[1]-3.5, p[0]+9, p[1]+3.5))
            for r in [r for r in P if r['kind'] == 'city']: s.generic(r)
            s.o = keep; [s.mark(o['b'], .3) for o in s.out[n:]]; s.stations(); P = [r for r in P if r['kind'] != 'city']
        elif s.c.get('areas'): P = [r for r in P if r['kind'] != 'city']
        else:
            if 14 < s.S < 30 and s.mask & R: s.tags(1)
            s.stations(main)                         # small scales: large interchanges before the names of the cities
        for r in [r for r in P if r['kind'] == 'city']: s.generic(r)
        if 14 < s.S < 30: [s.generic(r) for r in first if r['zh'] in LAND]; first = [r for r in first if r['zh'] not in LAND]      # wall map: the best-known towers keep their place
        if not s.joint: s.stations((lambda x: True) if s.c.get('areas') else lambda x: not main(x))
        if s.c.get('areas'): P = s.areas(P)
        for r in sorted(first, key=lambda r: (-r['rank'], r['zh'] or '')): s.generic(r)
        fam = s.famous(P) if s.S < 12 else None
        if s.S < 50 and s.mask & (R | R0): s.tags(0 if 14 < s.S < 30 and s.mask & R else None)
        s.V = np.load(D+'carto_line_verts.npy', mmap_mode='r')
        LN = s.lines_in()
        if s.S < 8:                                    # city sheets: every long street is named once before the houses, smaller if need be
            for r in sorted((r for r in P if r['kind'] == 'quarter' and not isf(r)), key=lambda r: (-r['pri'], r['zh'] or r['en'])): s.generic(r)
            P = [r for r in P if r['kind'] != 'quarter']
            seen = {}; M_ = sorted((r for r in LN if r['typ'] == 'street' and r['cls'] < 6 and r['len'] > 350), key=lambda r: (-r['len'], r['zh'] or r['en']))
            for f in (1., .82, .68):
                for r in M_:
                    k = r['zh'] or r['en']
                    if seen.get(k): continue
                    n = len(s.out); s.street(dict(r, sz=r["sz"]*f)); seen[k] = len(s.out) > n
            print('long streets', len(seen), 'without a gap', [k for k, v in seen.items() if not v])
        for r in sorted([('p', r) for r in P if not isf(r)]+[('l', r) for r in LN], key=lambda q: (-q[1]['pri'], q[1]['zh'] or q[1]['en'] or '', q[1].get('x', q[1].get('x0')))): s.generic(r[1]) if r[0] == 'p' else s.street(r[1])
        s.gaps()
        if fam: print('famous', fam[0], 'without a name', [(r['zh'] or r['en'], c, v) for r, bits, c, v in fam[2] if s.mask & bits & ~fam[1](r)])      # some got one from the register of buildings
        if s.joint:                                    # without the ribbons the buildings speak: in the crowded centres small names other than stations give way
            q = np.array([[(o['b'][0]+o['b'][2])/2, (o['b'][1]+o['b'][3])/2] for o in s.out if o['k'] == 'station']); n = 0
            for o in s.out:
                b = o['b']
                if o['k'] in ('quarter', 'ref', 'water', 'river', 'peak', 'attraction', 'island') and len(q) and (np.hypot(q[:, 0]-(b[0]+b[2])/2, q[:, 1]-(b[1]+b[3])/2) < 25).sum() >= 14: o['m'] &= ~(R | R0); n += 1
            print('left out in the centres without ribbons', n)
        for i, q in (s.small if s.c.get('thin') else {}).items():
            if i not in s.markers: P_, U_ = (s.st[i]['status'] == v for v in 'PU'); s.put('dot', [['c', *q, .5, None if P_ else 'markc' if U_ else 'white', 'mark' if P_ or U_ else 'black', .16 if P_ else .2]], (q[0]-.6, q[1]-.6, q[0]+.6, q[1]+.6), pl=1 if P_ else 0, id=i, rank=20)
        s.twins()
        for o in s.out: o['m'] &= s.mask
        s.out = [o for o in s.out if o['m']]
        Z = dict(area=-1, leader=1, dot=2, exit=3, platform=4, station=5, badge=6, tag=7); s.out.sort(key=lambda o: Z.get(o['k'], 0))
        if s.S < 30:                                   # stations, badges, directions, platforms, districts and quarters keep their brightness at night
            for o in s.out:
                if o['k'] in ('quarter', 'hood'):      # the same rank for the reader: one middle value
                    for p in o['p']:
                        if p[0] == 't' and p[7] == 'place': p[7] = 'placem'
                elif o['k'] not in ('area', 'station', 'badge', 'tag', 'leader', 'dot', 'platform', 'ref', 'city', 'district', 'town', 'quarter', 'island', 'strait'):
                    for p in o['p']:
                        for i in dict(t=(7,), g=(5,), r=(6, 7), c=(4,), l=(1,), p=(1,))[p[0]]:
                            if i < len(p) and str(p[i])+'q' in TOK: p[i] = p[i]+'q'
        bad = collections.Counter()                    # names, boxes and lines over an opening while it is shown
        for o in s.out:
            if not s.cuts or not o['m'] & (L | R) or o['k'] in ('exit', 'platform') or (o['k'], o['r']) == ('leader', 30): continue      # numbers and tag lines belong there
            if o['k'] == 'leader': Q = np.concatenate([np.linspace(v[3][0], v[3][-1], 60) for v in o['p'] if v[0] == 'l'])
            elif any(v[0] == 'g' for v in o['p']): Q = np.array([w[:2] for v in o['p'] if v[0] == 'g' for w in v[8]])
            else: b = o['b']; Q = np.stack([g.ravel() for g in np.meshgrid(np.linspace(b[0], b[2], 24), np.linspace(b[1], b[3], 12))], 1)
            Q = (Q*s.k).astype(int); ok = (Q[:, 0] >= 0) & (Q[:, 1] >= 0) & (Q[:, 0] < s.o.shape[1]) & (Q[:, 1] < s.o.shape[0]); n = int((s.o[Q[ok, 1], Q[ok, 0]] & OPEN > 0).sum())
            if n: bad[o['k']] += 1; print('over opening', o['k'], o['id'], next((v for v in o['p'] if v[0] == 't'), ['']*7)[6], n)
        if s.cuts: print('over openings', dict(bad))
        with open(s.c['out']+'/labels.jsonl', 'w') as f:
            import rename; s.out = rename.signs(s.out)
            for o in s.out: o['p'] = json.loads(json.dumps(o['p'], default=float), parse_float=lambda v: round(float(v), 3)); f.write(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n')
        print(collections.Counter(o['k'] for o in s.out).most_common()); print('tags without room', getattr(s, 'losttag', [])); print('no room', s.lost.most_common(), sorted(s.lostn, key=lambda v: str(v)[-2:], reverse=True)[:60])
# stations of one line in the middle of a centre: they count like an interchange when names compete for room on small scales
# large names of a sheet that are not in the point data: name, water?, reference point, offset in mm
AREA = {'hk-harbour': (('九龍', 'Kowloon', 0, '九龍塘', 130, 140), ('香港島', 'Hong Kong Island', 0, '壽臣山', 60, -60), ('維多利亞港', 'Victoria Harbour', 1, '中環', 0, -260)), 'guangzhou': (('珠江', 'Pearl River', 1, '沙面街道', 0, 70), ('珠江', 'Pearl River', 1, '琶洲街道', 0, -150)),
    'macau': (('澳門半島', 'Macau Peninsula', 0, '新橋', 60, 60), ('珠海', 'Zhuhai', 0, '拱北街道', 30, -200), ('珠江口', 'Pearl River Estuary', 2, '新城A區', 330, 330), ('濠江', 'Hou Kong', 2, '媽閣', 230, 170), ('十字門水道', 'Shizimen Waterway', 3, '海洋', 170, 220))}
SEAS = {'狮子洋': (80., 'Shiziyang'), '虎门': (74., 'Humen'), '磨刀门': (72., 'Modaomen'), '崖门': (72., 'Yamen'), '黄茅海': (88., 'Huangmaohai'), '九洲洋': (74., 'Jiuzhouyang'), '牛尾海': (74., 'Port Shelter'), '大鹏半岛': (80., 'Dapeng Peninsula')}      # large waters and peninsulas whose mapped point carries no size
ISLES = {'南丫島', '長洲', '坪洲', '平洲', '喜靈洲', '索罟群島', '蒲台群島', '蜘洲列岛', '万山列岛', '三门列岛', '佳蓬列岛', '担杆列岛'}
NUDGE = {'將軍澳': (-25., 0.)}      # large names of the 1:5,000 sheets moved by hand, mm; Tseung Kwan O: off the velodrome
THROUGH = {'EAL': ('上水', '羅湖', '落馬洲', '金鐘'), 'GZH': ('小榄', '珠海', '江门', '广州南站')}      # branches mapped as a line of their own, served by trains from the main line: branch-off, terminus of the main line in that direction, terminus of the branch, where its trains end on the main line
WEAK = {'the', 'of', 'and', 'hong', 'kong', 'centre', 'center', 'building', 'tower', 'house'}
FAME = {'金紫荊廣場', '香港體育館', '香港會議展覽中心', '廣華醫院', '星光大道', '尖沙咀鐘樓', '香港摩天輪', '凌霄閣', '黃大仙祠', '嗇色園黃大仙祠', '香港故宮文化博物館', 'M+', '大館', '香港文化中心', '香港太空館', '廟街夜市', '啟德郵輪碼頭', '啟德主場館', '廣州大剧院', '广州大剧院', '广东省博物馆', '广州图书馆', '陈家祠', '沙面', '六榕寺', '中山纪念堂', '圣心大教堂', '镇海楼', '海心沙', '天河体育中心', '广州东站', '广州站', '广州南站', '世界之窗', '深圳湾体育中心', '市民中心', '深圳北站', '深圳站', '莲花山公园', '大三巴牌坊', '澳門旅遊塔', '新葡京酒店', '議事亭前地', '媽閣廟', '祖庙', '岭南天地'}      # besides the models
@functools.lru_cache(None)
def _models(hand=0):
    """landmark models drawn by hand after a real building with a name; without hand also the plain ones from 200 m"""
    n = set()
    for f in ('gz', 'hk', 'sz'):
        for m in json.load(open(A+f'data/models/index_{f}.json')):
            if m.get('kind') == 'tile' or m['slug'].startswith('hk_tile') or (m.get('rating') or 3) < 3 or m.get('auto') and (hand or (m.get('height_m') or 0) < 200): continue
            for z, e in [(m.get('zh'), m.get('en'))]:
                r = clean.points([dict(kind='bld', src='model', reg=1 if f == 'hk' else 0, x=0., y=0., rank=0, zh=re.sub('（.*?）', '', z) if z else None, en=e)]); n |= {v for q in r for v in (q['zh'], q['en']) if v}
    return n
STN = re.compile(r'^(?:港鐵|港铁|地鐵|地铁)?(.+?)(?:地铁站|地鐵站|車站|车站|站)$')
POND = re.compile(r'^第?[\d/、,-]+[a-zA-Z]?(号|號)?(鱼塘|魚塘|塘|水池|池|基圍|基围)$|^(Fish )?Pond ?(No\.? ?)?[\d/]+\w?$')      # numbered ponds, on every sheet
NUM = re.compile(r'^第?([\d０-９/]+[a-zA-Z]?|[a-zA-Z]?\d+|[一二三四五六七八九十]+(?=[号號期座]))(号|號|期|座|#)?(鱼塘|魚塘|塘|水池|池|码头|碼頭|泊位|船坞|船塢|门|門|闸|閘|闸口|閘口|楼|樓|座|栋|幢|棟|停车场|停車場|林地|地块|仓|倉|仓库|倉庫)?$|^(Gate|Block|Pier|Berth|Dock|Car ?park|Pond) ?(No\.? ?)?\w{1,3}$')      # nothing but a number: ponds, blocks, gates, docks, car parks
AREA_NO = {'北京街道', '人民街道', '天水圍市'}      # would mislead or repeat when set large without their suffix
# quarters that count as main ones although no heavy line stops under their name, and the other way round
AREA_UP = {'蛇口', '南头', '华强北', '东门', '沙面', '天河南', '东山', '林和', '石牌', '珠江新城', '前海合作区', '九龍城', '跑馬地', '香港仔', '筲箕灣', '葵涌', '赤柱', '佐敦'}
AREA_DOWN = {'何文田', '天后', '石硤尾', '樂富', '大窩口', '炮台山', '會展', '科學園'}
COAST = {'澳門': (1303., 1250.), '珠海': (1294., 1163.), '深圳': (1549., 834.)}      # overview: Macau and Zhuhai on the water right beside them, Shenzhen on the hills between its districts (mm)
SEAT = {'罗湖区': (1724., 842.), '福田区': (1612., 862.), '越秀区': (801.5, 515.8), '白云区': (819., 495.)}      # overview with lines: room for these inside their district (Futian and Luohu north of bay and border, Yuexiu between two lines west of Luhu Park, Baiyun on the hills above it)
PLACE = {'維多利亞港': (1765.5, 1067.), '深圳': (1600., 864.), '香港': (1739., 1114.), '广州': (814., 485.), '福田区': (1630., 885.), '罗湖区': (1710., 860.)}      # overview without lines: districts whose mapped point lies at their edge
LAND = {'平安金融中心', '京基100', '广州塔', '環球貿易廣場', '國際金融中心二期', '中銀大廈', '澳門旅遊塔', '新葡京酒店', '广州周大福金融中心', '中国华润大厦', '地王大厦'}      # towers named on every scale
PIN = {'体育中心', '尖沙咀', '灣仔', '上環', '北京路', '江南西', '大剧院', '尖東', '旺角東', '东门', '市中心', '香港西九龍', '柯士甸', '佐敦'}
# thinned overview without lines: railway stations that rail.json counts as metro stops, towns of the two cities without districts, islands, limits
RAILST = {'广州火车站', '广州站', '广州东站', '广州东', '罗湖', '深圳站', '深圳东', '紅磡', '珠海', '珠海站', '东莞西', '东莞西站', '东莞站', '东莞火车站', '惠州站', '惠州西'} | {v[0] for v in clean.FULL.values()}
TOWNS = {'虎门镇', '长安镇', '厚街镇', '常平镇', '塘厦镇', '凤岗镇', '樟木头镇', '麻涌镇', '石龙镇', '小榄镇', '古镇镇', '三乡镇', '坦洲镇', '黄圃镇', '沙田', '屯門', '元朗', '荃灣', '大埔', '將軍澳', '東涌', '上水', '西貢', '大鹏新区'}
BIG = dict(city=1.12, district=1.55, town=1.9, airport=2., strait=1.7, bay=1.9, island=1.6, peak=1.3)      # fewer names, larger letters
def thin(r):
    k, v = r['kind'], r['rank']
    if r['zh'] == '平洲' and not r['reg']: return False      # a quarter of Foshan, not the island
    return k in ('city', 'district', 'airport', 'strait') or k == 'town' and r['zh'] in TOWNS or k == 'island' and v >= 74 or k == 'bay' and v >= 76 or k == 'bridge' and v >= 78 or k == 'water' and (r['r'] >= 800 and not re.search('[围圍水道]$', r['zh'] or '') or r['reg'] and (r['zh'] or '').endswith('海'))
MUST = set('文澜 会展中 比亚迪北 自然博物馆西 黄埔图书馆 中山公园西 玉泉路'.split())      # tram, light-rail and future stations that take room like an open metro station
def seats(km=40):
    """{name: (record of the town centre, record of the area point)}: counties and districts stand twice in OpenStreetMap, as place=city and as place=county; the map names them once, at the centre"""
    F = pc.field; O = collections.defaultdict(lambda: ([], [])); out = {}
    for r in pq.read_table(D+'carto_pts.parquet', columns=['kind', 'zh', 'x', 'y', 'rank', 'src'], filters=F('src').isin(['place=city', 'place=county'])).to_pylist(): r['zh'] and O[r['zh']][r['src'] == 'place=county'].append(r)
    for z, (c, a) in O.items():
        q = min(((math.hypot(p['x']-r['x'], p['y']-r['y']), i, k) for i, p in enumerate(c) for k, r in enumerate(a)), default=None)
        if q and q[0] < km*1000: out[z] = c[q[1]], a[q[2]]
    return out
def nl(x): return len({l['line'] for l in x['lines']})+(x['zh'] in PIN and x['status'] == 'O')
def _tree(p):
    """shortest links between the stops of one interchange, as the renderer draws them"""
    if not p: return []
    if len(p) == 1: return [(p[0], p[0])]
    inn, e = [0], []
    while len(inn) < len(p): d, i, k = min((math.dist(p[i], p[k]), i, k) for i in inn for k in range(len(p)) if k not in inn); inn.append(k); e.append((p[i], p[k]))
    return e
def _rings(o):
    if o and isinstance(o[0], (int, float)): return []
    if o and isinstance(o[0][0], (int, float)): return [o]
    # polygon lists: first ring of each polygon is the outline
    if o and isinstance(o[0][0][0], (int, float)): return [o[0]]
    return [r for p in o for r in _rings(p)]
def _res(p, st):
    p = np.concatenate([p, p[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.arange(0, d[-1], st); return np.stack([np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])], 1)
def _fill(o, p, bit):
    from PIL import ImageDraw
    x0, y0 = np.floor(p.min(0)).astype(int)-1; x1, y1 = np.ceil(p.max(0)).astype(int)+2; im = Image.new('L', (int(x1-x0), int(y1-y0))); ImageDraw.Draw(im).polygon([(float(a-x0), float(b-y0)) for a, b in p], fill=1); m = np.asarray(im, bool); H, W = o.shape; a0, b0 = max(0, -y0), max(0, -x0); Y1, X1 = min(H, y1), min(W, x1)
    if Y1 > max(y0, 0) and X1 > max(x0, 0): o[max(y0, 0):Y1, max(x0, 0):X1][m[a0:a0+Y1-max(y0, 0), b0:b0+X1-max(x0, 0)]] |= bit
if __name__ == '__main__': Placer(json.load(open(sys.argv[1]))).run()
