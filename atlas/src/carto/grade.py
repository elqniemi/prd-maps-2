"""Grading of the composed picture for viewing from a distance: the renderer's tiles stay as they are.
grade.py prep overview  reduced mosaic of the whole grid (1/8), night glows, day relief, water -> data/derived/carto_grade/overview (repeat after new tiles)
grade.py mosaic NAME NIGHT out.jpg [k]     graded grid without names at 1/k
grade.py warm            keep the graded overview tiles ready for all editions
In use: tiles.py asks grade.of(NAME) for every picture tile; strength per grid in products/grade.json, city sheets in products/grade_city.json."""
import sys, os, re, json, glob, math, functools, numba, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; OUT = A+'data/derived/carto_grade/'; H = os.path.dirname(os.path.abspath(__file__))+'/'; CFG = json.load(open(H+'products/grade.json')); CFG['city_night'] = json.load(open(H+'products/grade_city.json')); CFG['city'] = CFG['proof'] = 'night'
_a = np.arange(256)/255.; LIN = np.where(_a <= .04045, _a/12.92, ((_a+.055)/1.055)**2.4).astype('f4')
_b = np.arange(65537)/65536.; ENC = (np.where(_b <= .0031308, _b*12.92, 1.055*_b**(1/2.4)-.055)*255).astype('f4')
AMB = .0165; LCFG = json.load(open(H+'products/grade_lines.json'))
def enc(x, seed):
    """linear -> 8 bit with noise of one step, so that dark areas do not band"""
    q = ENC[(np.clip(x, 0, 1)*65536+.5).astype('i4')]; n = np.random.default_rng(seed).random(q.shape[:2], 'f4')[..., None]; return np.clip(q+n, 0, 255).astype('u1')
def light(N): e = np.clip(N-AMB, 0, None); m = e.max(-1, keepdims=True); return e*(m/(m+.012))       # lamps and windows; roofs that are only a little above the ambient count less
def tone(N, w, P):
    """container yards: lamp light dimmed and turned from sodium orange to pale amber; N linear, w weight 0…1"""
    e = np.clip(N-AMB, 0, None); y = (e*np.array([.25, .6, .15], 'f4')).sum(-1, keepdims=True); return N+(y*np.array(P['tint'], 'f4')*P['light']-e)*w[..., None]
def up(F, x, y, b, n):
    """b x b cells of a reduced field from cell x y, at n x n px and one px more on every side; neighbours take part, so tiles join"""
    p = 4; h, w = F.shape[:2]; ix = np.clip(np.arange(x-p, x+b+p), 0, w-1); iy = np.clip(np.arange(y-p, y+b+p), 0, h-1); q = np.asarray(F[iy][:, ix], 'f4'); q = q[..., None] if q.ndim == 2 else q; e = b/n
    return np.dstack([np.asarray(Image.fromarray(q[..., i]).resize((n+2, n+2), Image.BICUBIC, box=(p-e, p-e, p+b+e, p+b+e))) for i in range(q.shape[2])])
@numba.njit(cache=True, fastmath=True)
def _half(F, y, x, k):
    """field given at half size with a rim of one px, read at full size"""
    a = (y+.5)*.5+.5; b = (x+.5)*.5+.5; i = int(a); j = int(b); a -= i; b -= j; return (F[i, j, k]*(1-b)+F[i, j+1, k]*b)*(1-a)+(F[i+1, j, k]*(1-b)+F[i+1, j+1, k]*b)*a
@numba.njit(cache=True, fastmath=True)
def _night(im, day, F, W, lin, moon, surf, enc, P, seed, k, out):
    r = np.uint32(seed*2654435761 & 0xffffffff | 1); x = np.zeros(3, 'f4')
    for i in range(im.shape[0]):
        for j in range(im.shape[1]):
            w = W[i, j]/255.; land = 1-w; e0 = lin[im[i, j, 0]]-AMB; e1 = lin[im[i, j, 1]]-AMB; e2 = lin[im[i, j, 2]]-AMB; m = max(e0, e1, e2, 0.); m = m/(m+.012); R = max(_half(F, i, j, 6), .01); R = R*math.sqrt(R); t = 0.
            for c in range(3):
                N = lin[im[i, j, c]]; D = day[i, j, c]; q = max(_half(F, i, j, c), 0.)*P[0]+max(_half(F, i, j, 3+c), 0.)*P[1]
                x[c] = moon[D]*R*land*P[10+c]+N*(P[13+c]*land+P[16+c]*w)+max(N-AMB, 0.)*m*P[19+c]+q*P[22+c]*(land*(surf[D]+P[2])+w*P[3]); t = max(t, x[c])
            for c in range(3):
                v = x[c]/(1+(x[c]*(1-P[4])+t*P[4])*P[5]); N = lin[im[i, j, c]]; v = N+(v-N)*k
                if c == 0: r ^= np.uint32(r << 13); r ^= np.uint32(r >> 17); r ^= np.uint32(r << 5)
                out[i, j, c] = int(min(255., enc[int(min(max(v, 0.), 1.)*65536+.5)]+r/4294967296.))
@numba.njit(cache=True, fastmath=True)
def _day(im, F, lin, con, enc, P, seed, k, out):
    r = np.uint32(seed*2654435761 & 0xffffffff | 1)
    for i in range(im.shape[0]):
        for j in range(im.shape[1]):
            R = max(_half(F, i, j, 0), .01)**P[1]; m = (con[im[i, j, 0]]+con[im[i, j, 1]]+con[im[i, j, 2]])/3; r ^= np.uint32(r << 13); r ^= np.uint32(r >> 17); r ^= np.uint32(r << 5)
            for c in range(3):
                v = max(m+(con[im[i, j, c]]-m)*P[0], 0.)*R; v /= 1+max(v-.55, 0.)*P[2]; N = lin[im[i, j, c]]; v = N+(v-N)*k
                out[i, j, c] = int(min(255., enc[int(min(max(v, 0.), 1.)*65536+.5)]+r/4294967296.))
class Grade:
    """the fields of the overview serve every grid: all grids share one page origin, so the fine and the coarse part of the wall map get the same light"""
    def __init__(s, name):
        from tiles import SRC, _dir
        s.k = CFG[name]; d = OUT+'overview/'; s.m = json.load(open(d+'meta.json')); s.glow, s.relief, s.water = (np.load(d+f+'.npy', mmap_mode='r') for f in ('glow', 'relief', 'water')); s.port = np.load(d+'port.npy', mmap_mode='r') if name == 'overview' and os.path.exists(d+'port.npy') else None
        s.dir = _dir(SRC[name]['base']); m = json.load(open(s.dir+'/manifest.json')); s.n = m['tile']; b = s.n*m['m_per_px']/(8*s.m['g']); s.b = round(b); assert abs(b-s.b) < 1e-6
    def wet(s, day, c, r, a):
        """share of open water at full size: the renderer's own mask; without it, land cover and the colour of the day picture"""
        f = f'{s.dir}/base_{c}_{r}_w.png'
        if os.path.exists(f): return np.asarray(Image.open(f))
        if day is None or (s.m.get('masks') and os.path.getmtime(f[:-6]+'.jpg') > s.m['masks']-60): return np.zeros((s.n, s.n), 'u1')                      # renderer writes masks and this tile has no water
        w = up(s.water, *a)[1:-1, 1:-1, 0]/255.; d = day.astype('i2'); g = (d[..., 1]-d[..., 0] > 18) & (d[..., 2]-d[..., 0] > 14) & (abs(d[..., 1]-d[..., 2]) < 26); return (np.clip(np.maximum((w-.8)*5, g*np.clip(w*4, 0, 1)), 0, 1)*255).astype('u1')
    def __call__(s, im, c, r, night, day=None, k=None):
        k = s.k if k is None else k; a = c*s.b-s.m['c0']*s.m['n']//8, r*s.b-s.m['r0']*s.m['n']//8, s.b, s.n//2; out = np.empty_like(im); seed = (c+999)*4000+(r+999)*2+night+1
        if night:
            if s.port is not None and np.any(s.port[max(a[1]-4, 0):a[1]+s.b+4, max(a[0]-4, 0):a[0]+s.b+4]): im = enc(tone(LIN[im], np.clip(up(s.port, *a[:3], s.n)[1:-1, 1:-1, 0]/255., 0, 1), CFG['night']['ports']), seed+7)
            P = CFG['night']; day_ = day if day is not None else np.full_like(im, 148); F = np.dstack([up(s.glow, *a), up(s.relief, *a)])
            # moonlight keeps the mountains readable; the glow lights streets, roofs and trees and hardly lies on them as fog
            q = [P['near'], P['wide'], P['fog'], P['glow_on_water'], P['hue'], P['shoulder'], 0, 0, 0, 0, *P['moon_tint'], *P['ambient_land'], *P['ambient_water'], *(P['gain']*v for v in P['lamp']), *P['warm']]
            _night(im, day_, F, s.wet(day, c, r, (*a[:3], s.n)), LIN, (LIN**.8*P['moon']).astype('f4'), (LIN**P['surface_contrast']*P['surface']).astype('f4'), ENC, np.array(q, 'f4'), seed, k, out)
        else:
            P = CFG['day']; _day(im, up(s.relief, *a), LIN, ((LIN/.36)**P['contrast']*P['mid']).astype('f4'), ENC, np.array([P['saturation'], P['relief'], P['roll']], 'f4'), seed, k, out)
        return out
@numba.njit(cache=True, fastmath=True)
def _calm(im, W, F, lin, enc, P, seed, out):
    r = np.uint32(seed*2654435761 & 0xffffffff | 1); night = P[0] > 0
    for i in range(im.shape[0]):
        for j in range(im.shape[1]):
            w = W[i, j]/255.; r ^= np.uint32(r << 13); r ^= np.uint32(r >> 17); r ^= np.uint32(r << 5); d = r/4294967296.
            if night:
                a, b, c = lin[im[i, j, 0]], lin[im[i, j, 1]], lin[im[i, j, 2]]; m = .25*a+.6*b+.15*c
                for k in range(3):
                    v = lin[im[i, j, k]]; q = (m+(v-m)*P[2])*P[1]*P[3+k]; q = q+(v-q)*w; g = max(_half(F, i, j, k), 0.)*P[6]; out[i, j, k] = int(min(255., enc[int(min(q+g*(1-min(q, 1.))/(1+g), 1.)*65536+.5)]+d))
            else:
                m = (.3*im[i, j, 0]+.59*im[i, j, 1]+.11*im[i, j, 2])/255.
                f = min(max(_half(F, i, j, 0), 0.)*1.7, 1.)*(P[4]+(P[5]-P[4])*w)      # light halo that calms the ground beside the lines
                for k in range(3): v = im[i, j, k]/255.; q = P[3]+(m+(v-m)*P[1]-P[3])*P[2]; q = q+(v-q)*w; out[i, j, k] = int(min(255., max(0., (q+(P[6+k]-q)*f)*255+d)))
def calm(im, W, glow, night, seed):
    """ground of the Lines edition of the overview: quieter, so that the network comes first; water keeps its colour. glow: light of the ribbons (linear, half size with a rim of one px)"""
    P = LCFG['night' if night else 'day']; out = np.empty_like(im); q = [1, P['light'], P['saturation'], *P['tint'], P['glow']] if night else [0, P['saturation'], P['contrast'], P['centre'], P['halo'], P['halo_water'], *P['halo_colour']]
    _calm(im, W, glow if glow is not None else np.zeros((im.shape[0]//2+2, im.shape[1]//2+2, 3), 'f4'), LIN, ENC, np.array(q, 'f4'), seed, out); return out
@numba.njit(cache=True, fastmath=True)
def _city(im, day, F, W, lin, surf, enc, P, seed, out):
    r = np.uint32(seed*2654435761 & 0xffffffff | 1)
    g = np.zeros(3, 'f4')
    for i in range(im.shape[0]):
        for j in range(im.shape[1]):
            z = min(max(_half(F, i, j, 3), 0.), 1.); t = 0.; gain = P[0]+z*P[11]*(1+P[0])      # z: how dense shops and signs stand here
            for c in range(3): g[c] = max(_half(F, i, j, c), 0.); t += g[c]/3
            land = 1-W[i, j]/255.; m = max(lin[im[i, j, 0]], lin[im[i, j, 1]], lin[im[i, j, 2]])-AMB; m = max(m, 0.); m = m*m/(m*m+P[3]*P[3]); r ^= np.uint32(r << 13); r ^= np.uint32(r >> 17); r ^= np.uint32(r << 5)
            for c in range(3):
                N = lin[im[i, j, c]]; q = max(N-AMB, 0.)*m*gain*(P[4+c]+(1-P[4+c])*z*P[14])+max(t+(g[c]-t)*(1+z*P[13]), 0.)*P[1]*(1+z*P[12])*(P[7+c]+(1-P[7+c])*z*.5)*(surf[day[i, j, c]]+P[2])*(land+(1-land)*P[10]); v = 1-(1-min(N, 1.))/(1+q)      # added like a second exposure: bright signs keep their colour and do not burn out
                out[i, j, c] = int(min(255., enc[int(min(max(v, 0.), 1.)*65536+.5)]+r/4294967296.))
class Dense:
    """how dense shop signs and high office buildings stand, 0 to 1, smoothed over some 300 m: the busiest quarters of the named sheets get more light. Groups of sheets with strengths of their own"""
    G = 51.2; KEY = ('gain', 'glow', 'colour', 'neutral')
    def __init__(s, P):
        s.F = []; P = P if isinstance(P, list) else [P] if P else []
        for q in P if os.environ.get('CARTO_DENSE') != '0' else []: s.F += [(*s.field(n, q), [float(q.get(k, 0.)) for k in s.KEY], bool(q.get('sport')), q.get('sport', 1.)) for n in q['sheets']]
    def field(s, name, P):
        sys.path.insert(0, A+'src/common'); from scipy import ndimage as nd; from proj import Camera, ll2xy; from sheet import Sheet
        q = Sheet(name); c0, r0 = math.floor((q.u0+157286.4)/819.2)-1, math.floor((104857.6-q.v0)/819.2)-1; W, H = (math.ceil(q.w*q.S/819.2)+4)*16, (math.ceil(q.h*q.S/819.2)+4)*16; u0, v0 = -157286.4+c0*819.2, 104857.6-r0*819.2; cam = Camera(12, 55, 1., 1., 0., 0.)
        def lay(x, y, z, w=None): u, v = cam.page(x, y, z); return np.histogram2d((v0-np.asarray(v))/s.G, (np.asarray(u)-u0)/s.G, bins=(H, W), range=((0, H), (0, W)), weights=w)[0]
        a = np.load(A+'data/derived/signs.npy', mmap_mode='r'); n = lay(*(np.asarray(a[k], 'f8') for k in 'xyz'))
        if P.get('offices'):                               # built volume of offices, shops and public buildings over 60 m, in million m³
            b = np.load(A+'data/derived/bld_items.npy', mmap_mode='r'); h = np.asarray(b['h']); k = np.asarray(b['cls']); i = np.nonzero((h > 60) & np.isin(k, (4, 5, 7)))[0]; e = b[i]; x0, y0, x1, y1 = (e[k].astype('f8') for k in ('x0', 'y0', 'x1', 'y1')); n += lay((x0+x1)/2, (y0+y1)/2, h[i]*.5, h[i]*(x1-x0)*(y1-y0)/1e6)*P['offices']
        for lon, lat, w in P.get('spots', ()): x, y = ll2xy(lon, lat); n += lay(np.array([x]), np.array([y]), 60., np.array([w]))
        t = np.clip((nd.gaussian_filter(n, P['radius']/s.G)-P['from'])/(P['to']-P['from']), 0, 1); return c0, r0, nd.gaussian_filter((t*t*(3-2*t)).astype('f4'), 2)
    def at(s, c, r):
        return next((q for q in s.F if 0 <= (c-q[0])*16 < q[2].shape[1] and 0 <= (r-q[1])*16 < q[2].shape[0]), None)
    def __call__(s, c, r, n):
        q = s.at(c, r); return (up(q[2], (c-q[0])*16, (r-q[1])*16, 16, n)[..., 0], q[3]) if q else (np.zeros((n+2, n+2), 'f4'), [0.]*4)
    @functools.lru_cache(1)
    def pitches(s):
        """sports grounds: outlines on the page, m"""
        from proj import Camera; D = A+'data/derived/'; it = np.load(D+'ar_items.npy', mmap_mode='r'); R = np.load(D+'ar_rings.npy', mmap_mode='r'); V = np.load(D+'ar_verts.npy', mmap_mode='r'); cam = Camera(12, 55, 1., 1., 0., 0.); o = []
        for q in it[np.isin(it['cls'], (5, 6, 7))]: a, k = R[q['ring0']]; p = np.asarray(V[a:a+k], 'f8'); z = float(p[:, 2].mean()) if p.shape[1] > 2 else 8.; o.append(np.stack(cam.page(p[:, 0], p[:, 1], z), 1))
        return o, np.array([(*p.min(0), *p.max(0)) for p in o])
    def lawns(s, c, r, n):
        """share of sports grounds in the tile, quarter size, soft edge"""
        from PIL import ImageDraw; from scipy import ndimage as nd
        q = s.at(c, r)
        if not q or not q[4]: return None
        u0, v0 = -157286.4+c*819.2, 104857.6-r*819.2; P, B = s.pitches(); i = np.nonzero((B[:, 0] < u0+840) & (B[:, 2] > u0-20) & (B[:, 1] < v0+20) & (B[:, 3] > v0-840))[0]
        if not len(i): return None
        m = n//4; im = Image.new('L', (m+16, m+16)); d = ImageDraw.Draw(im); [d.polygon([(float((x-u0)/819.2*m+8), float((v0-y)/819.2*m+8)) for x, y in P[k]], fill=255) for k in i]; a = nd.gaussian_filter(nd.grey_dilation(np.asarray(im), 5).astype('f4')/255., 2.5)
        return 1-(1-q[5])*np.asarray(Image.fromarray(a[8:-8, 8:-8]).resize((n, n), Image.BILINEAR)) if a.any() else None
class City:
    """city sheets: night only, more light from lamps, windows and signs and a narrow glow around them; dark land, water and the day picture stay as rendered"""
    def __init__(s, name):
        from tiles import SRC, _dir
        s.k = 0.; s.dir = _dir(SRC[name]['base']); s.dense = Dense(CFG['city_night'].get('dense'))
    @functools.lru_cache(120)
    def low(s, c, r):
        f = f'{s.dir}/basen_{c}_{r}.jpg'
        if not os.path.exists(f): return None
        im = Image.open(f); im.draft('RGB', (im.width//2, im.height//2)); a = LIN[np.asarray(im.convert('RGB'))]; e = np.clip(a-AMB, 0, None); m = e.max(-1, keepdims=True); e *= m*m/(m*m+CFG['city_night']['knee']**2); k = a.shape[0]//256; return e.reshape(256, k, 256, k, 3).mean((1, 3)).astype('f4')
    def __call__(s, im, c, r, night, day=None, k=None):
        if not night: return im
        from scipy import ndimage as nd
        P = CFG['city_night']; e = 16; M = np.zeros((256+2*e, 256+2*e, 3), 'f4')
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                q = s.low(c+i, r+j)
                if q is None: q = s.low(c, r)[::-1 if j else 1, ::-1 if i else 1] if s.low(c, r) is not None else None      # edge of the pictures: mirrored
                if q is None: continue
                X, Y = i*256+e, j*256+e; x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X+256, 256+2*e), min(Y+256, 256+2*e); M[y0:y1, x0:x1] = q[y0-Y:y1-Y, x0-X:x1-X]
        g = np.dstack([sum(w*nd.gaussian_filter(M[..., i], v, truncate=3) for v, w in P['glow']) for i in range(3)]); n = im.shape[0]; z_, p_ = s.dense(c, r, n//2); F = np.dstack([up(g, e, e, 256, n//2), z_]); l_ = s.dense.lawns(c, r, n)
        if l_ is not None: v = LIN[im]; im = enc(np.where(v > AMB, AMB+(v-AMB)*l_[..., None], v), c*7919+r); F[1:-1, 1:-1, 3] *= np.clip((l_-l_.min())/max(1-l_.min(), .05), 0, 1)[::2, ::2]
        f = f'{s.dir}/base_{c}_{r}_w.png'; W = np.asarray(Image.open(f)) if os.path.exists(f) else np.zeros((n, n), 'u1'); out = np.empty_like(im)
        _city(im, day if day is not None else np.full_like(im, 148), F, W, LIN, (LIN**P['surface_contrast']*P['surface']).astype('f4'), ENC, np.array([P['gain'], P['strength'], P['fog'], P['knee'], *P['lamp'], *P['warm'], P['glow_on_water'], *p_], 'f4'), (c+999)*4000+r+1, out); return out
@functools.lru_cache(None)
def of(name):
    if CFG.get(name) == 'night': return City(name)
    return _of(name)
@functools.lru_cache(None)
def _of(name): return Grade(name) if CFG.get(name) and os.path.exists(OUT+'overview/meta.json') else None
def ports(u0, v0, W, H, g):
    """container and port yards of the ground data on the page grid, soft edge"""
    from PIL import ImageDraw; from scipy import ndimage as nd; from proj import Camera
    D = A+'data/derived/'; it = np.load(D+'ar_items.npy', mmap_mode='r'); R = np.load(D+'ar_rings.npy', mmap_mode='r'); V = np.load(D+'ar_verts.npy', mmap_mode='r'); cam = Camera(12, 55, 1., 1., 0., 0.); im = Image.new('L', (W*3, H*3)); d = ImageDraw.Draw(im); n = 0
    for q in it[it['cls'] == 20]:
        a, k = R[q['ring0']]; p = np.asarray(V[a:a+k], 'f8'); u, v = cam.page(p[:, 0], p[:, 1], 4.); x, y = (np.asarray(u)-u0)/g*3, (v0-np.asarray(v))/g*3; n += 1; d.polygon(list(zip(x.tolist(), y.tolist())), fill=255)
    m = np.asarray(im).reshape(H, 3, W, 3).mean((1, 3)); m = nd.gaussian_filter(nd.grey_dilation(m, 3), 1.2); print('port areas', n, 'cells', int((m > 128).sum())); return m.astype('u1')
def prep(name):
    import rasterio; from scipy import ndimage as nd; from proj import Camera; from tiles import SRC, _dir
    d = _dir(SRC[name]['base']); m = json.load(open(d+'/manifest.json')); n, g = m['tile'], m['m_per_px']; T = [tuple(map(int, re.findall(r'-?\d+', os.path.basename(f))[:2])) for f in glob.glob(d+'/base_*_*.jpg')]
    c0, c1, r0, r1 = min(t[0] for t in T), max(t[0] for t in T)+1, min(t[1] for t in T), max(t[1] for t in T)+1; b = n//8; H, W = (r1-r0)*b, (c1-c0)*b; o = OUT+name+'/'; os.makedirs(o, exist_ok=True); print(name, len(T), 'tiles', W, H, flush=True)
    E = np.zeros((H, W, 3), 'f4'); Z = np.zeros((H, W), 'f4'); V = np.zeros((H, W), bool)
    u0, v0 = m['camera']['u0']+c0*n*g, m['camera']['v0']-r0*n*g; port = ports(u0, v0, W, H, 8*g); np.save(o+'port.npy', port)
    red = lambda a, k: a.reshape(a.shape[0]//k, k, a.shape[1]//k, k, -1).mean((1, 3))
    for c, r in T:
        S = np.s_[(r-r0)*b:(r-r0+1)*b, (c-c0)*b:(c-c0+1)*b]; f = f'{d}/basen_{c}_{r}.jpg'; V[S] = 1
        if os.path.exists(f): e_ = LIN[np.asarray(Image.open(f).convert('RGB'))]; p_ = port[S]; E[S] = red(light(tone(e_, np.kron(p_, np.ones((8, 8), 'u1'))/255., CFG['night']['ports']) if p_.any() else e_), 8)
        z = np.asarray(Image.open(f'{d}/base_{c}_{r}_z.png')).astype('f4'); z = np.where(z == 0, 0, z*.1-1000); Z[S] = red(z, z.shape[0]//b)[..., 0]
    bl = lambda q, s: np.dstack([nd.gaussian_filter(q[..., i], s, mode='nearest', truncate=3) for i in range(3)])
    np.save(o+'glow.npy', np.dstack([bl(E, 4*6.4/g), bl(E, 20*6.4/g)]).astype('f2')); del E; print('glow', flush=True)
    dem = next((f for f in sorted(glob.glob(A+'data/staging_edge/dem_30*.tif')) if os.path.getsize(f)), A+'data/derived/dem_30.tif'); lcf = next(iter(sorted(glob.glob(A+'data/staging_edge/landcover_10*.tif'))), A+'data/derived/landcover_10.tif'); print(dem, lcf)      # longer copies reach the corners
    # relief: shading of the smoothed ground on the map, looked up for every point of the page; same light as the renderer
    with rasterio.open(dem) as q: D = np.nan_to_num(q.read(1, out_shape=(q.height//2, q.width//2), resampling=rasterio.enums.Resampling.average), nan=0.).astype('f4'); tx, ty = q.transform.c, q.transform.f; e = 60.
    az, alt = math.radians(m.get('sun', {}).get('az', 232)), math.radians(42); L = np.array([math.sin(az)*math.cos(alt), math.cos(az)*math.cos(alt), math.sin(alt)], 'f4'); sh = np.zeros_like(D)
    for s, ex, wt in CFG['day']['scales']:                                                            # smoothing in m, height factor, weight
        G = nd.gaussian_filter(D, s/e, truncate=3); gy, gx = np.gradient(G, e); gx *= -ex; gy *= ex; sh += wt*((gx*L[0]+gy*L[1]+L[2])/np.sqrt(1+gx*gx+gy*gy)/L[2]-1); del G, gx, gy
    cam = Camera(12, 55, 1., 1., m['camera']['u0'], m['camera']['v0']); R = np.ones((H, W), 'f4'); wt = np.zeros((H, W), 'u1')
    with rasterio.open(lcf) as q: LC = np.zeros((q.height//3, q.width//3), 'u1'); ltx, lty = q.transform.c, q.transform.f
    with rasterio.open(lcf) as q:
        for y in range(0, LC.shape[0], 512):
            k = min(512, LC.shape[0]-y); a = q.read(1, window=((y*3, (y+k)*3), (0, LC.shape[1]*3))); LC[y:y+k] = (((a == 1) | (a == 5)).reshape(k, 3, LC.shape[1], 3).mean((1, 3))*255)
    for y in range(0, H, 512):
        k = min(512, H-y); u, v = np.meshgrid(cam.u0+(np.arange(W)+.5+c0*b)*g*8, cam.v0-(np.arange(y, y+k)+.5+r0*b)*g*8); z = np.clip(Z[y:y+k], -5, None).ravel().astype('f8'); X, Y = cam.ground(u.ravel(), v.ravel(), z); P, Pl = [(ty-Y)/e-.5, (X-tx)/e-.5], [(lty-Y)/30-.5, (X-ltx)/30-.5]
        R[y:y+k] = nd.map_coordinates(sh, P, order=1, mode='constant').reshape(k, W)+1; wt[y:y+k] = nd.map_coordinates(LC, Pl, order=1, mode='constant', cval=255).reshape(k, W)
    print('relief', np.percentile(R[V], [1, 10, 50, 90, 99]), flush=True); lo, hi = CFG['day']['relief_range']; R = 1+(np.clip(R, lo, hi)-1)*(1-np.clip(wt/255.*2, 0, 1)); np.save(o+'relief.npy', R.astype('f2')); np.save(o+'water.npy', wt); json.dump(dict(c0=c0, r0=r0, n=n, g=g, tiles=len(T), masks=min([os.path.getmtime(f) for f in glob.glob(d+'/*_w.png')], default=0)), open(o+'meta.json', 'w'))
def mosaic(name, night, out, k=8):
    from tiles import SRC, _dir
    d = _dir(SRC[name]['base']); G = of(name); T = [tuple(map(int, re.findall(r'-?\d+', os.path.basename(f))[:2])) for f in glob.glob(d+'/base_*_*.jpg')]; c0, r0 = G.m['c0'], G.m['r0']; b = G.n//k; im = Image.new('RGB', ((max(t[0] for t in T)+1-c0)*b, (max(t[1] for t in T)+1-r0)*b))
    for c, r in T:
        D = np.asarray(Image.open(f'{d}/base_{c}_{r}.jpg').convert('RGB')); t = G(np.asarray(Image.open(f'{d}/basen_{c}_{r}.jpg').convert('RGB')) if night else D, c, r, night, D); q = LIN[t].reshape(b, k, b, k, 3).mean((1, 3)); im.paste(Image.fromarray(enc(q, c*99+r)), ((c-c0)*b, (r-r0)*b))
    im.save(out, quality=93); print(out, im.size)
if __name__ == '__main__':
    sys.path.insert(0, A+'src/common'); a = sys.argv[1:]
    if a[0] == 'warm':                                                                             # graded overview tiles for all editions; stops after 10 min, run again until "0 left"
        import time; from tiles import Layers
        L = Layers('overview'); G = of('overview'); t = time.time(); n = 0; T = sorted((r, c) for c, r in (map(int, re.findall(r'-?\d+', os.path.basename(f))[:2]) for f in glob.glob(L.base+'/base_*_*.jpg')))
        for r, c in [t for t in T if (t[1], t[0]) not in L.hold]:
            for l in (0, 1):
                if time.time()-t > 600: n += 1
                else: L.graded(G, L.base, 'base', f"{L.base}/base{'n' if l else ''}_{c}_{r}.jpg", c, r, l)
        print(n, 'left', round(time.time()-t), 's')
    else: prep(a[1]) if a[0] == 'prep' else mosaic(a[1], int(a[2]), a[3], *map(int, a[4:]))
