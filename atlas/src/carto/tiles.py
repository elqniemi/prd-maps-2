"""Reads the renderer's page grids and stacks picture and network layers for one edition (docs/renderer.md, Compositing)."""
import json, os, math, glob, functools, numpy as np, grade
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; SRC = json.load(open(os.environ.get('CARTO_LAYERS') or os.path.dirname(os.path.abspath(__file__))+'/products/layers.json'))
NET = dict(L=('planned', 'uc', 'lines'), L0=('planned', 'uc', 'lines'), R=('ghost_planned', 'ghost_uc', 'ghost'), R0=('ghost_planned', 'ghost_uc', 'ghost'))
def over(im, a):
    q = np.asarray(a); al = q[..., 3:].astype('u2'); m = al[..., 0] > 0
    if m.any(): im[m] = ((q[..., :3][m]*al[m]+im[m]*(255-al[m])+127)//255).astype('u1')
class Layers:
    def __init__(s, name, strength=None):
        s.name, s.strength = name, strength; q = SRC[name]; s.hold = {tuple(t) for t in q.get('hold', ())}; s.net = q.get('net') and _dir(q['net'], 0); s.tracks = q.get('tracks') and _dir(q['tracks'], 0); s.far = Layers(q['far']) if q.get('far') else None; s.base = _dir(q.get('base')); s.cut = _dir(q.get('cut')); m = json.load(open((s.base or s.cut)+'/manifest.json')) if s.base or s.cut else None
        s.m = m and dict(u0=m['camera']['u0'], v0=m['camera']['v0'], g=m['m_per_px'], n=m['tile'])
    @functools.lru_cache(12)
    def tile(s, c, r, mode, night, pl):
        """finished tile as RGB, None if not rendered"""
        if (c, r) in s.hold: return None                             # rendered, but not final yet
        for d, p in ([(s.cut, 'cut')] if mode in 'LR' else [])+[(s.base, 'base')]:
            f = d and f"{d}/{p}{'n' if night else ''}_{c}_{r}.jpg"
            if f and os.path.exists(f):
                G = grade.of(s.name) if s.strength != 0 else None; im = s.graded(G, d, p, f, c, r, night) if G else np.array(Image.open(f).convert('RGB'))
                e = s.net if s.net and mode[0] == 'L' else d                # the overview has wider ribbons of its own
                if s.net and mode[0] == 'L' and G: im = grade.calm(im, G.wet(None, c, r, None), s.lights(c, r, mode, pl, im.shape[0]) if night else None, night, (c+999)*4000+r+3)
                if G and night and mode[0] == 'L' and G.k*(1 if s.strength is None else s.strength) > .2: s.edge(im, e, c, r, NET[mode], pl)
                if s.tracks and mode[0] == 'R': s.real(im, c, r, pl, night); return im
                for y in NET[mode]:
                    if 'planned' in y and not pl: continue
                    g = f'{e}/{y}_{c}_{r}.png'
                    if os.path.exists(g): over(im, Image.open(g).convert('RGBA'))
                return im
    @functools.lru_cache(60)
    def _low(s, c, r, mode, pl):
        a = np.zeros((256, 256, 3), 'f4')
        for y in NET[mode]:
            f = f'{s.net}/{y}_{c}_{r}.png'
            if ('planned' in y and not pl) or not os.path.exists(f): continue
            q = np.asarray(Image.open(f).convert('RGBA')); k = q.shape[0]//256; al = q[..., 3:]/255.; v = grade.LIN[q[..., :3]]; t = v.max(-1, keepdims=True); v = v*(.15+.85*np.clip((t-v.min(-1, keepdims=True))/np.maximum(t, 1e-3)*1.6, 0, 1))*al      # grey railways shine less
            al, v = (z.reshape(256, k, 256, k, -1).mean((1, 3)) for z in (al, v)); a = a*(1-al)+v
        return a.astype('f4')
    def lights(s, c, r, mode, pl, n):
        """soft light of the ribbons in their own colour"""
        from scipy import ndimage as nd
        v = grade.LCFG['night']['sigma_px']*256/n; e = math.ceil(3*v)+4; M = np.zeros((256+2*e, 256+2*e, 3), 'f4')
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                X, Y = i*256+e, j*256+e; x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X+256, 256+2*e), min(Y+256, 256+2*e); M[y0:y1, x0:x1] = s._low(c+i, r+j, mode, pl)[y0-Y:y1-Y, x0-X:x1-X]
        return grade.up(np.dstack([nd.gaussian_filter(M[..., k], v, truncate=3) for k in range(3)]), e, e, 256, n//2) if M.any() else None
    def graded(s, G, d, p, f, c, r, night):
        """graded picture; those of the overview are kept in data/tmp_carto/graded, because every edition needs them"""
        k = f"{A}data/tmp_carto/graded/{s.name}/{os.path.basename(f)}" if s.name == 'overview' and s.strength is None else None; e = f"{d}/{p}_{c}_{r}.jpg"
        if k and os.path.exists(k) and os.path.getmtime(k) > max(os.path.getmtime(q) for q in (f, grade.OUT+'overview/meta.json', grade.H+'products/grade.json')): return np.array(Image.open(k))
        im = np.array(G(np.asarray(Image.open(f).convert('RGB')), c, r, night, np.asarray(Image.open(e).convert('RGB')) if night and os.path.exists(e) else None, s.strength))
        if k: os.makedirs(os.path.dirname(k), exist_ok=True); Image.fromarray(im).save(k+'.part', 'JPEG', quality=96, subsampling=0); os.replace(k+'.part', k)
        return im
    def edge(s, im, d, c, r, layers, pl, tone=0, k=.8, e=2):
        """thin edge around ribbons, dark on the night picture, light on the day picture; the rim of the neighbours takes part"""
        n = im.shape[0]; a = np.zeros((n+2*e, n+2*e), 'u1')
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                for y in layers:
                    f = f'{d}/{y}_{c+i}_{r+j}.png'
                    if ('planned' in y and not pl) or not os.path.exists(f): continue
                    b = Image.open(f).convert('RGBA'); X, Y = i*n+e, j*n+e; x0, y0, x1, y1 = max(-X, 0), max(-Y, 0), min(n+2*e-X, n), min(n+2*e-Y, n); q = np.asarray(b.getchannel('A').crop((x0, y0, x1, y1))); v = a[Y+y0:Y+y1, X+x0:X+x1]; np.maximum(v, q, out=v)
        if a.any():
            q = np.asarray(Image.fromarray(a).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.BoxBlur(1)))[e:-e, e:-e]; m = q > 0; w = k*(q[m]/255.)[:, None]; im[m] = (im[m]*(1-w)+tone*w).astype('u1')
    def real(s, im, c, r, pl, night):
        """overview without the line ribbons: thin tracks, translucent where they run underground, solid on the surface, followable everywhere"""
        for g, op, ed in (('ghost', .66, .55), ('track', 1., .8)):
            ls = [f'{g}{y}' for y in ('_planned', '_uc', '') if pl or 'planned' not in y]; s.edge(im, s.tracks, c, r, ls, pl, 8 if night else 255, ed)
            for y in ls:
                f = f'{s.tracks}/{y}_{c}_{r}.png'
                if not os.path.exists(f): continue
                a = np.array(Image.open(f).convert('RGBA')); a[..., 3] = (a[..., 3]*op).astype('u1')
                if night: t = a[..., :3].astype('f4'); a[..., :3] = t+(255-t)*.16      # a little lighter, so that dark blue and brown stay readable
                over(im, a)
    def there(s, c, r): return any(d and os.path.exists(f'{d}/{p}_{c}_{r}.jpg') for d, p in ((s.base, 'base'), (s.cut, 'cut')))
    def ribbons(s, u0, v0, w, h, g, mode, pl):
        """does the window hold ribbons or tracks of the network layers"""
        if not s.m: return False
        M = s.m; e = M['n']*M['g']; a = [y for y in NET[mode] if pl or 'planned' not in y]
        return any(d and os.path.exists(f'{d}/{y}_{c}_{r}.png') for c in range(math.floor((u0-M['u0'])/e), math.ceil((u0+w*g-M['u0'])/e)) for r in range(math.floor((M['v0']-v0)/e), math.ceil((M['v0']-v0+h*g)/e)) for d in (s.base, s.cut, s.net, s.tracks) for y in a)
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
def _dir(d, need=1):
    if not d: return None
    d = d if d.startswith('/') else A+d; return d if os.path.exists(d+'/manifest.json') or not need and glob.glob(d+'/*.png') else None
