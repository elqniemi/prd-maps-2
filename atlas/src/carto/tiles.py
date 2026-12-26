"""Reads the renderer's page grids and stacks picture and network layers for one edition (docs/renderer.md, Compositing)."""
import json, os, math, functools, numpy as np, grade
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; SRC = json.load(open(os.environ.get('CARTO_LAYERS') or os.path.dirname(os.path.abspath(__file__))+'/products/layers.json'))
NET = dict(L=('planned', 'uc', 'lines'), L0=('planned', 'uc', 'lines'), R=('ghost_planned', 'ghost_uc', 'ghost'), R0=('ghost_planned', 'ghost_uc', 'ghost'))
def over(im, a):
    q = np.asarray(a); al = q[..., 3:].astype('u2'); m = al[..., 0] > 0
    if m.any(): im[m] = ((q[..., :3][m]*al[m]+im[m]*(255-al[m])+127)//255).astype('u1')
class Layers:
    def __init__(s, name, strength=None):
        s.name, s.strength = name, strength; q = SRC[name]; s.far = Layers(q['far']) if q.get('far') else None; s.base = _dir(q.get('base')); s.cut = _dir(q.get('cut')); m = json.load(open((s.base or s.cut)+'/manifest.json')) if s.base or s.cut else None
        s.m = m and dict(u0=m['camera']['u0'], v0=m['camera']['v0'], g=m['m_per_px'], n=m['tile'])
    @functools.lru_cache(12)
    def tile(s, c, r, mode, night, pl):
        """finished tile as RGB, None if not rendered"""
        for d, p in ([(s.cut, 'cut')] if mode in 'LR' else [])+[(s.base, 'base')]:
            f = d and f"{d}/{p}{'n' if night else ''}_{c}_{r}.jpg"
            if f and os.path.exists(f):
                im = np.array(Image.open(f).convert('RGB')); G = grade.of(s.name)
                if G and s.strength != 0:
                    e = f"{d}/{p}_{c}_{r}.jpg"; im = np.array(G(im, c, r, night, np.asarray(Image.open(e).convert('RGB')) if night and os.path.exists(e) else None, s.strength))
                    if night and mode[0] == 'L' and G.k*(1 if s.strength is None else s.strength) > .2: s.casing(im, d, c, r, mode, pl)
                for y in NET[mode]:
                    if 'planned' in y and not pl: continue
                    g = f'{d}/{y}_{c}_{r}.png'
                    if os.path.exists(g): over(im, Image.open(g).convert('RGBA'))
                return im
    def casing(s, im, d, c, r, mode, pl, e=2):
        """thin dark edge around ribbons in the brighter night picture; the rim of the neighbours takes part"""
        n = im.shape[0]; a = np.zeros((n+2*e, n+2*e), 'u1')
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                for y in NET[mode]:
                    f = f'{d}/{y}_{c+i}_{r+j}.png'
                    if ('planned' in y and not pl) or not os.path.exists(f): continue
                    b = Image.open(f).convert('RGBA'); X, Y = i*n+e, j*n+e; x0, y0, x1, y1 = max(-X, 0), max(-Y, 0), min(n+2*e-X, n), min(n+2*e-Y, n); q = np.asarray(b.getchannel('A').crop((x0, y0, x1, y1))); v = a[Y+y0:Y+y1, X+x0:X+x1]; np.maximum(v, q, out=v)
        if a.any():
            k = np.asarray(Image.fromarray(a).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.BoxBlur(1)))[e:-e, e:-e]; m = k > 0; im[m] = (im[m]*(1-.8*(k[m]/255.)[:, None])).astype('u1')
    def there(s, c, r): return any(d and os.path.exists(f'{d}/{p}_{c}_{r}.jpg') for d, p in ((s.base, 'base'), (s.cut, 'cut')))
    def ribbons(s, u0, v0, w, h, g, mode, pl):
        """does the window hold ribbons or tracks of the network layers"""
        if not s.m: return False
        M = s.m; e = M['n']*M['g']; a = [y for y in NET[mode] if pl or 'planned' not in y]
        return any(d and os.path.exists(f'{d}/{y}_{c}_{r}.png') for c in range(math.floor((u0-M['u0'])/e), math.ceil((u0+w*g-M['u0'])/e)) for r in range(math.floor((M['v0']-v0)/e), math.ceil((M['v0']-v0+h*g)/e)) for d in (s.base, s.cut) for y in a)
    def feather(s, out, t, c, r, x0, y0, e=160):
        """fade the outer e px into the coarser picture where the fine grid ends, so that the change of resolution has no line"""
        n = t.shape[0]; gap = [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if (i or j) and not s.there(c+i, r+j)]
        if not gap: return t
        q = np.arange(n, dtype='f4')+.5; k = np.ones((n, n), 'f4'); d = {-1: q, 0: None, 1: n-q}
        for i, j in gap:
            a, b = d[i], d[j]
            if i and j: m = 1-np.clip((e-np.hypot(a[None, :], b[:, None]))/e, 0, 1)      # corner: distance to it
            else: m = np.clip(a/e, 0, 1)[None, :] if i else np.clip(b/e, 0, 1)[:, None]
            k = np.minimum(k, m)
        k = k*k*(3-2*k); X, Y = c*n-x0, r*n-y0; h, w = out.shape[:2]; a, b, p, z = max(X, 0), max(Y, 0), min(X+n, w), min(Y+n, h)
        if p <= a or z <= b: return t
        o = t.copy(); S_ = (slice(b-Y, z-Y), slice(a-X, p-X)); K = k[S_][..., None]; o[S_] = (t[S_]*K+out[b:z, a:p]*(1-K)+.5).astype('u1'); return o
    def window(s, u0, v0, w, h, g, mode, night, pl, void):
        """w × h px of g metres, top left corner at page position u0,v0 (m)"""
        out = np.empty((h, w, 3), 'u1'); out[:] = [int(void[i:i+2], 16) for i in (1, 3, 5)]
        if s.far: out = s.far.window(u0, v0, w, h, g, mode, night, pl, void)      # land far from every line comes from a coarser grid
        if not s.m: return out
        M = s.m; f = M['g']/g; x0 = (u0-M['u0'])/M['g']; y0 = (M['v0']-v0)/M['g']; n = M['n']; x1 = x0+w/f; y1 = y0+h/f
        for r in range(math.floor(y0/n), math.ceil(y1/n)):
            for c in range(math.floor(x0/n), math.ceil(x1/n)):
                t = s.tile(c, r, mode, night, pl)
                if t is None: continue
                if s.far and abs(f-1) < 1e-6: t = s.feather(out, t, c, r, round(x0), round(y0))
                if abs(f-1) < 1e-6:                                 # same resolution: whole pixels, exact joins
                    X, Y = c*n-round(x0), r*n-round(y0); a, b, p, q = max(X, 0), max(Y, 0), min(X+n, w), min(Y+n, h)
                    if p > a and q > b: out[b:q, a:p] = t[b-Y:q-Y, a-X:p-X]
                else:
                    X0, Y0 = round((c*n-x0)*f), round((r*n-y0)*f); X1, Y1 = round(((c+1)*n-x0)*f), round(((r+1)*n-y0)*f); q = np.asarray(Image.fromarray(t).resize((max(1, X1-X0), max(1, Y1-Y0)), Image.LANCZOS if f < 1 else Image.BICUBIC)); a, b, p, d = max(X0, 0), max(Y0, 0), min(X1, w), min(Y1, h)
                    if p > a and d > b: out[b:d, a:p] = q[b-Y0:d-Y0, a-X0:p-X0]
        return out
def _dir(d):
    if not d: return None
    d = d if d.startswith('/') else A+d; return d if os.path.exists(d+'/manifest.json') else None
