"""Grading of the composed picture for viewing from a distance: the renderer's tiles stay as they are.
grade.py prep overview  reduced mosaic of the whole grid (1/8), night glows, day relief, water -> data/derived/carto_grade/overview (repeat after new tiles)
grade.py mosaic NAME NIGHT out.jpg [k]     graded grid without names at 1/k
In use: tiles.py asks grade.of(NAME) for every picture tile; strength per grid in products/grade.json."""
import sys, os, re, json, glob, math, functools, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; OUT = A+'data/derived/carto_grade/'; CFG = json.load(open(os.path.dirname(os.path.abspath(__file__))+'/products/grade.json'))
_a = np.arange(256)/255.; LIN = np.where(_a <= .04045, _a/12.92, ((_a+.055)/1.055)**2.4).astype('f4')
_b = np.arange(65537)/65536.; ENC = (np.where(_b <= .0031308, _b*12.92, 1.055*_b**(1/2.4)-.055)*255).astype('f4')
AMB = .0165
def enc(x, seed):
    """linear -> 8 bit with noise of one step, so that dark areas do not band"""
    q = ENC[(np.clip(x, 0, 1)*65536+.5).astype('i4')]; n = np.random.default_rng(seed).random(q.shape[:2], 'f4')[..., None]; return np.clip(q+n, 0, 255).astype('u1')
def light(N): e = np.clip(N-AMB, 0, None); m = e.max(-1, keepdims=True); return e*(m/(m+.012))       # lamps and windows; roofs that are only a little above the ambient count less
def up(F, x, y, b, n):
    """b x b cells of a reduced field from cell x y, at n x n px; neighbours take part, so tiles join"""
    p = 4; h, w = F.shape[:2]; ix = np.clip(np.arange(x-p, x+b+p), 0, w-1); iy = np.clip(np.arange(y-p, y+b+p), 0, h-1); q = np.asarray(F[iy][:, ix], 'f4'); q = q[..., None] if q.ndim == 2 else q
    return np.dstack([np.asarray(Image.fromarray(q[..., i]).resize((n, n), Image.BICUBIC, box=(p, p, p+b, p+b))) for i in range(q.shape[2])])
class Grade:
    """the fields of the overview serve every grid: all grids share one page origin, so the fine and the coarse part of the wall map get the same light"""
    def __init__(s, name):
        from tiles import SRC, _dir
        s.k = CFG[name]; d = OUT+'overview/'; s.m = json.load(open(d+'meta.json')); s.glow, s.relief, s.water = (np.load(d+f+'.npy', mmap_mode='r') for f in ('glow', 'relief', 'water'))
        s.dir = _dir(SRC[name]['base']); m = json.load(open(s.dir+'/manifest.json')); s.n = m['tile']; b = s.n*m['m_per_px']/(8*s.m['g']); s.b = round(b); assert abs(b-s.b) < 1e-6
    def wet(s, day, c, r, a):
        """share of open water at full size: the renderer's own mask; without it, land cover and the colour of the day picture"""
        f = f'{s.dir}/base_{c}_{r}_w.png'
        if os.path.exists(f): return (np.asarray(Image.open(f), 'f4')/255.)[..., None]
        if day is None or (s.m.get('masks') and os.path.getmtime(f[:-6]+'.jpg') > s.m['masks']-60): return np.zeros((s.n, s.n, 1), 'f4')                      # renderer writes masks and this tile has no water
        w = up(s.water, *a)[..., 0]/255.; d = day.astype('i2'); g = (d[..., 1]-d[..., 0] > 18) & (d[..., 2]-d[..., 0] > 14) & (abs(d[..., 1]-d[..., 2]) < 26); return np.clip(np.maximum((w-.8)*5, g*np.clip(w*4, 0, 1)), 0, 1)[..., None].astype('f4')
    def __call__(s, im, c, r, night, day=None, k=None):
        k = s.k if k is None else k; N = LIN[im]; a = c*s.b-s.m['c0']*s.m['n']//8, r*s.b-s.m['r0']*s.m['n']//8, s.b, s.n
        if night:
            P = CFG['night']; w = s.wet(day, c, r, a); g = up(s.glow, *a); land = 1-w; B = LIN[day] if day is not None else np.full_like(N, .3); v = lambda q: np.array(P[q], 'f4')
            M = B**.8*up(s.relief, *a)**1.5*land*P['moon']*v('moon_tint')                              # moonlight keeps the mountains readable
            q = (g[..., :3]*P['near']+g[..., 3:]*P['wide'])*v('warm')*(land*(B**P['surface_contrast']*P['surface']+P['fog'])+w*P['glow_on_water'])      # the glow lights streets, roofs and trees and hardly lies on them as fog
            x = M+N*(v('ambient_land')*land+v('ambient_water')*w)+light(N)*P['gain']*v('lamp')+q; x /= 1+(x*(1-P['hue'])+x.max(-1, keepdims=True)*P['hue'])*P['shoulder']
        else:
            P = CFG['day']; x = (N/.36)**P['contrast']*P['mid']; m = x.mean(-1, keepdims=True); x = np.clip(m+(x-m)*P['saturation'], 0, None)*up(s.relief, *a)**P['relief']; x /= 1+np.clip(x-.55, 0, None)*P['roll']
        if k < 1: x = N+(x-N)*k
        return enc(x, (c+999)*4000+(r+999)*2+night)
@functools.lru_cache(None)
def of(name): return Grade(name) if CFG.get(name) and os.path.exists(OUT+'overview/meta.json') else None
def prep(name):
    import rasterio; from scipy import ndimage as nd; from proj import Camera; from tiles import SRC, _dir
    d = _dir(SRC[name]['base']); m = json.load(open(d+'/manifest.json')); n, g = m['tile'], m['m_per_px']; T = [tuple(map(int, re.findall(r'-?\d+', os.path.basename(f))[:2])) for f in glob.glob(d+'/base_*_*.jpg')]
    c0, c1, r0, r1 = min(t[0] for t in T), max(t[0] for t in T)+1, min(t[1] for t in T), max(t[1] for t in T)+1; b = n//8; H, W = (r1-r0)*b, (c1-c0)*b; o = OUT+name+'/'; os.makedirs(o, exist_ok=True); print(name, len(T), 'tiles', W, H, flush=True)
    E = np.zeros((H, W, 3), 'f4'); Z = np.zeros((H, W), 'f4'); V = np.zeros((H, W), bool)
    red = lambda a, k: a.reshape(a.shape[0]//k, k, a.shape[1]//k, k, -1).mean((1, 3))
    for c, r in T:
        S = np.s_[(r-r0)*b:(r-r0+1)*b, (c-c0)*b:(c-c0+1)*b]; f = f'{d}/basen_{c}_{r}.jpg'; V[S] = 1
        if os.path.exists(f): E[S] = red(light(LIN[np.asarray(Image.open(f).convert('RGB'))]), 8)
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
    prep(a[1]) if a[0] == 'prep' else mosaic(a[1], int(a[2]), a[3], *map(int, a[4:]))
