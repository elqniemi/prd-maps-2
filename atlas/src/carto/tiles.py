"""Reads the renderer's page grids and stacks picture and network layers for one edition (docs/renderer.md, Compositing)."""
import json, os, sys, math, glob, functools, numpy as np, grade, lift
from PIL import Image, ImageFilter
sys.path.append('/home/user/prd-atlas/src/renderer'); import farseam
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; SRC = json.load(open(os.environ.get('CARTO_LAYERS') or os.path.dirname(os.path.abspath(__file__))+'/products/layers.json'))
# RX: like R, but without any label and without the direction arrows of the renderer
NET = dict(RX=('ghost_planned', 'ghost_uc', 'ghost'), L=('rail', 'planned', 'uc', 'lines'), L0=('rail', 'planned', 'uc', 'lines'), R=('ghost_planned', 'ghost_uc', 'ghost'), R0=('ghost_planned', 'ghost_uc', 'ghost'))
@functools.lru_cache(8)
def plain(g, b):
    """underground lines of picture b (no direction arrows) with the strength and the hiding behind houses of picture g (with arrows); under an arrow the state of the nearest pixel beside it counts"""
    from scipy import ndimage as nd
    B = _png(b).copy(); A = _png(g) if os.path.exists(g) else np.zeros_like(B); a, c = A[..., 3].astype('f4'), B[..., 3].astype('f4'); q = c > 0; r = np.zeros_like(c); r[q] = a[q]/c[q]
    v = q & ((a > 0) & (np.abs(A[..., :3].astype('i2')-B[..., :3]).max(-1) > 6) & (c > 8) | (r > 1.03) & (c > 8) | (r > .25) & (r < .97) & (c > 24)); v = nd.binary_dilation(v, iterations=2) & q; E = 24
    for y, x in nd.find_objects(nd.label(v, np.ones((3, 3)))[0]):
        y = slice(max(y.start-E, 0), y.stop+E); x = slice(max(x.start-E, 0), x.stop+E); k, w = q[y, x] & ~v[y, x] & (c[y, x] > 24), v[y, x]
        if k.any(): i = nd.distance_transform_edt(~k, return_distances=False, return_indices=True); r[y, x][w] = r[y, x][i[0][w], i[1][w]]
    B[..., 3] = np.minimum(c*np.minimum(r, 1)+.5, 255).astype('u1'); return B
def over(im, a):
    q = np.asarray(a); al = q[..., 3:].astype('u2'); m = al[..., 0] > 0
    if m.any(): im[m] = ((q[..., :3][m]*al[m]+im[m]*(255-al[m])+127)//255).astype('u1')
def steel(a, m):
    """by day the grey of high-speed lines not yet open disappears on the grey city: tubes in the dark colour of the line, highlight kept"""
    p = a[m][:, :3].astype('f4'); g = p.max(1)-p.min(1) < 12
    if g.any(): q = p[g]; w = np.clip((q.mean(1)-132)/90, 0, 1)[:, None]; p[g] = np.array([60, 70, 80.])*(1-w)+q*w; b = a[m]; b[:, :3] = p; a[m] = b
def trace(rgb, night):
    """opacity of an underground line: .5 for colours that stand out from the city, up to .76 for those close to its grey; grey railways stay weak"""
    def lab(v): v = v/255.; v = np.where(v > .04045, ((v+.055)/1.055)**2.4, v/12.92)@np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])/[.9505, 1., 1.089]; v = np.cbrt(np.maximum(v, 1e-6)); return np.stack([1.16*v[:, 1]-.16, 5*(v[:, 0]-v[:, 1]), 2*(v[:, 1]-v[:, 2])], 1)*100
    q, i = np.unique(rgb >> 2, axis=0, return_inverse=True); q = q.astype('f8')*4+2; g = lab(np.array([[112, 96, 80.] if night else [178, 173, 164.]])); L = lab(q); d = np.sqrt(((L-g)**2*[.6, 1, 1]).sum(1)); o = np.clip(.76-(d-20)/45*.26, .5, .76); o[np.hypot(L[:, 1], L[:, 2]) < 7] = .5
    return o[i.ravel()].astype('f4')
@functools.lru_cache(16)
def _png(f): return np.asarray(Image.open(f).convert('RGBA'))
@functools.lru_cache(8)
def _rib(f): return lift.ribbon(_png(f))      # night: dark line colours lighter
@functools.lru_cache(4000)
def _rims(d, layers, c, r, pl, e):
    """outer e px of the ribbons' opacity: top, bottom, left, right"""
    o = None
    for y in layers:
        f = f'{d}/{y}_{c}_{r}.png'
        if ('planned' in y and not pl) or not os.path.exists(f): continue
        a = _png(f)[..., 3]; q = [a[:e].copy(), a[-e:].copy(), a[:, :e].copy(), a[:, -e:].copy()]; o = q if o is None else [np.maximum(u, v) for u, v in zip(o, q)]
    return o
@functools.lru_cache(None)
def _grid(name): return {(c, r) for r, a, b in json.load(open(os.path.dirname(os.path.abspath(__file__))+'/products/tiles.json'))['grids'][name]['runs'] for c in range(a, b+1)}
def age(f):
    """time at which a file reached its place: a tile drawn elsewhere and moved here keeps the older time of its drawing"""
    q = os.stat(f); return max(q.st_mtime, q.st_ctime)
class Layers:
    def __init__(s, name, strength=None):
        s.name, s.strength, s.store = name, strength, not os.environ.get('CARTO_LEAN'); q = SRC[name]; s.hold = {tuple(t) for t in q.get('hold', ())}; s.final = q.get('final'); s.net = q.get('net') and _dir(q['net'], 0); s.netd = q.get('net_day') and _dir(q['net_day'], 0) or s.net; s.bare = {p: _dir(q[k], 0) for p, k in (('base', 'bare'), ('cut', 'bare_cut')) if q.get(k)}; s.netc = q.get('net_cut') and _dir(q['net_cut'], 0); s.netcd = q.get('net_cut_day') and _dir(q['net_cut_day'], 0) or s.netc; s.calm = 'grade_lines' if name == 'overview' else None; s.tracks = q.get('tracks') and _dir(q['tracks'], 0); s.far = Layers(q['far']) if q.get('far') else None; s.base = _dir(q.get('base')); s.cut = _dir(q.get('cut')); m = json.load(open((s.base or s.cut)+'/manifest.json')) if s.base or s.cut else None
        s.m = m and dict(u0=m['camera']['u0'], v0=m['camera']['v0'], g=m['m_per_px'], n=m['tile'])
    def small(s, c, r, mode, night, pl, T=None):
        """wall: every finished tile leaves a copy at an eighth of its size, from which the picture of the whole wall is put together after the tiles of its sections are gone; T: finished tile to store"""
        f = f"{A}data/tmp_carto/small/{s.name}/{mode}{'n' if night else 'd'}{int(pl)}/{c}_{r}.jpg"
        if T is None: return np.asarray(Image.open(f)) if os.path.exists(f) else None
        os.makedirs(os.path.dirname(f), exist_ok=True); Image.fromarray(T).resize((T.shape[1]//8, T.shape[0]//8), Image.BOX).save(f+'.part', 'JPEG', quality=95, subsampling=0); os.replace(f+'.part', f)
    def parts(s, c, r, mode, night, pl):
        """all files of a finished tile: picture and line layers; empty if not rendered"""
        w = s.found(c, r, mode, night); return [w[2]]+[v for _, a, b in ([] if s.calm or s.tracks else s.nets(c, r, mode, night, pl, *w[:2])[1]) for v in (a, b) if v and os.path.exists(v)] if w else []
    def shrink(s, mode, night, pl, a, b):
        """small() of all tiles in columns a to b whose copy is missing or older"""
        n = 0; J = [(s, c, r) for c, r in sorted(_grid(s.name)) if a <= c <= b]+([(s.far, c, r) for c, r in sorted(_grid(s.far.name)) if a//2 <= c <= b//2] if s.far else [])
        for q, c, r in J:
            f = f"{A}data/tmp_carto/small/{q.name}/{mode}{'n' if night else 'd'}{int(pl)}/{c}_{r}.jpg"; e = q.parts(c, r, mode, night, pl)
            if e and not (os.path.exists(f) and os.path.getmtime(f) > max(map(age, e))): q.small(c, r, mode, night, pl, q.tile(c, r, mode, night, pl)); n += 1
        return n
    def found(s, c, r, mode, night):
        """folder, kind and picture file of a tile, None if not rendered"""
        if (c, r) in s.hold: return None                             # rendered, but not final yet
        for d, p in ([(s.cut, 'cut')] if mode in ('L', 'R', 'RX') else [])+[(s.base, 'base')]:
            f = d and f"{d}/{p}{'n' if night else ''}_{c}_{r}.jpg"
            if f and os.path.exists(f): return d, p, f
    def ground(s, c, r, night, d, p, f):
        """picture with grading and border blend, the same for all editions"""
        G = grade.of(s.name) if s.strength != 0 else None; return s.graded(G, d, p, f, c, r, night) if G else np.array(s.border(np.asarray(Image.open(f).convert('RGB')), c, r, night))
    def nets(s, c, r, mode, night, pl, d, p):
        """network layers of an edition that exist for this tile, in drawing order: folder; (layer, file with arrows, file without arrows or None)"""
        e = (s.ready(c, r) and (s.netc if night else s.netcd) or d if p == 'cut' else s.net if night else s.netd) if s.net and mode[0] == 'L' else d; o = []                # the overview has wider ribbons of its own
        for y in NET[mode]:
            if 'planned' in y and not pl: continue
            g = f'{e}/{y}_{c}_{r}.png'; q = f'{s.bare[p]}/{y}_{c}_{r}.png' if s.bare.get(p) and mode in ('R0', 'RX') else None      # q: without direction arrows; a missing file is an empty layer
            if e == s.netc and s.name == 'city' and not os.path.exists(g) and os.path.exists(f'{s.net}/{y}_{c}_{r}.png'): g = f'{s.net}/{y}_{c}_{r}.png'; print('WARNING no ribbon in net_cut, taken from net:', y, c, r, flush=True)
            if os.path.exists(q or g): o.append((y, g, q))
        return e, o
    def key(s, c, r, mode, night, pl):
        """editions with the same key have the same finished tile; None if not rendered"""
        w = s.found(c, r, mode, night)
        if not w: return None
        if s.calm or s.tracks: return w[1], mode, pl
        e, o = s.nets(c, r, mode, night, pl, *w[:2]); k = (w[1], mode[0] == 'L', tuple(o))
        if s.rim(mode, night): k += tuple(q for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j for y in NET[mode] if pl or 'planned' not in y for q in [f'{e}/{y}_{c+i}_{r+j}.png'] if os.path.exists(q))
        return k
    def rim(s, mode, night):
        G = grade.of(s.name) if s.strength != 0 else None; return bool(G and night and mode[0] == 'L' and G.k*(1 if s.strength is None else s.strength) > .2)
    def dress(s, im, c, r, mode, night, pl, d, p):
        """adds the network layers of an edition to the ground (which is changed)"""
        G = grade.of(s.name) if s.strength != 0 else None; e, o = s.nets(c, r, mode, night, pl, d, p)
        if s.calm and s.net and mode[0] == 'L' and G: im = grade.calm(im, G.wet(None, c, r, None), s.lights(c, r, mode, pl, im.shape[0], night), night, (c+999)*4000+r+3)
        if s.rim(mode, night): s.edge(im, e, c, r, NET[mode], pl)
        if s.tracks and mode[0] == 'R': s.real(im, c, r, pl, night); return im
        for y, g, q in o:
            a = _rib(g) if night and mode[0] == 'L' and lift.ON else _png(g) if not q else _png(q) if s.ready(c, r) else plain(g, q)
            if y[:5] == 'ghost': a = a.copy(); m = a[..., 3] > 0; (y != 'ghost' and not night and steel(a, m)); a[m, 3] = np.minimum(a[m, 3]*(trace(a[m, :3], night)*2), 255)      # tubes close to the grey of the city a little denser
            over(im, a)
        return im
    def have(s, c, r, night): return s.base and (c, r) not in s.hold and os.path.exists(f"{s.base}/base{'n' if night else ''}_{c}_{r}.jpg")
    @functools.lru_cache(20)                                        # a row of blocks of an A0 page touches two rows of tiles; 12.6 MB each
    def tile(s, c, r, mode, night, pl):
        """finished tile as RGB, None if not rendered"""
        w = s.found(c, r, mode, night); return w and s.dress(s.ground(c, r, night, *w), c, r, mode, night, pl, *w[:2])
    @functools.lru_cache(None)
    def _low(s, c, r, mode, pl, night):
        a = np.zeros((256, 256, 3), 'f4')
        for y in NET[mode]:
            f = f'{s.net}/{y}_{c}_{r}.png'
            if ('planned' in y and not pl) or not os.path.exists(f): continue
            q = _png(f); k = q.shape[0]//256
            if not night: a = np.maximum(a, (q[..., 3]/255.).reshape(256, k, 256, k).mean((1, 3))[..., None]); continue
            al = q[..., 3:]/255.; v = grade.LIN[q[..., :3]]; t = v.max(-1, keepdims=True); v = v*(.15+.85*np.clip((t-v.min(-1, keepdims=True))/np.maximum(t, 1e-3)*1.6, 0, 1))*al      # grey railways shine less
            al, v = (z.reshape(256, k, 256, k, -1).mean((1, 3)) for z in (al, v)); a = a*(1-al)+v
        return a.astype('f2')
    def lights(s, c, r, mode, pl, n, night=1):
        """night: soft light of the ribbons in their own colour; day: how close the ribbons are"""
        from scipy import ndimage as nd
        v = (grade.LCFG['night']['sigma_px'] if night else grade.LCFG['day']['halo_px'])*256/n; e = math.ceil(3*v)+4; M = np.zeros((256+2*e, 256+2*e, 3), 'f4')
        for j in (-1, 0, 1):
            for i in (-1, 0, 1):
                X, Y = i*256+e, j*256+e; x0, y0, x1, y1 = max(X, 0), max(Y, 0), min(X+256, 256+2*e), min(Y+256, 256+2*e); M[y0:y1, x0:x1] = s._low(c+i, r+j, mode, pl, night)[y0-Y:y1-Y, x0-X:x1-X]
        return grade.up(np.dstack([nd.gaussian_filter(M[..., k], v, truncate=3) for k in range(3)]), e, e, 256, n//2) if M.any() else None
    def border(s, im, c, r, night):
        """wall: the fine tiles lose their extra sharpness towards the coarse ones, the coarse ones get the brightness of the fine ones (renderer/farseam.py, there with enlargement; here window() enlarges)"""
        if s.name == 'wall': return farseam.soften(im, farseam.sides(c, r, _grid('wall'), _grid('wall_far')))
        if s.name != 'wall_far' or night: return im
        h, w = im.shape[:2]; a = im.astype('f4').mean(2); a = Image.fromarray(np.abs(np.diff(a, axis=1, prepend=a[:, :1]))).resize((w//32, h//32), Image.BOX); k = 1-farseam.DETAIL*np.minimum(np.asarray(a.resize((w, h), Image.BILINEAR)), 20)
        return np.clip(im*k[..., None]+.5, 0, 255).astype('u1')
    def graded(s, G, d, p, f, c, r, night):
        """graded picture; those of the overview and of the city sheets at night are kept in data/tmp_carto/graded, because every edition needs them (delete the folder when a sheet is finished)"""
        k = f"{A}data/tmp_carto/graded/{s.name}/{os.path.basename(f)}" if s.strength is None and s.store and (s.name == 'overview' or s.name == 'city' and night) else None; e = f"{d}/{p}_{c}_{r}.jpg"
        if k and os.path.exists(k) and os.path.getmtime(k) > max(age(q) for q in ((f, grade.OUT+'overview/meta.json', grade.H+'products/grade.json') if s.name == 'overview' else (f, grade.H+'products/grade_city.json'))): return np.array(Image.open(k))
        im = np.array(G(s.border(np.asarray(Image.open(f).convert('RGB')), c, r, night), c, r, night, s.border(np.asarray(Image.open(e).convert('RGB')), c, r, 0) if night and os.path.exists(e) else None, s.strength))
        if k: os.makedirs(os.path.dirname(k), exist_ok=True); Image.fromarray(im).save(k+'.part', 'JPEG', quality=90, subsampling=0); os.replace(k+'.part', k)
        return im
    def edge(s, im, d, c, r, layers, pl, tone=0, k=.8, e=2):
        """thin edge around ribbons, dark on the night picture, light on the day picture; the rim of the neighbours takes part"""
        n = im.shape[0]; a = np.zeros((n+2*e, n+2*e), 'u1'); M = a[e:-e, e:-e]; I = slice(e, -e)
        for y in layers:
            f = f'{d}/{y}_{c}_{r}.png'
            if ('planned' in y and not pl) or not os.path.exists(f): continue
            np.maximum(M, _png(f)[..., 3], out=M)
        R = lambda i, j: _rims(d, tuple(layers), c+i, r+j, pl, e)
        for i, j, t, k_ in ((0, -1, np.s_[:e, I], 1), (0, 1, np.s_[-e:, I], 0), (-1, 0, np.s_[I, :e], 3), (1, 0, np.s_[I, -e:], 2)):
            q = R(i, j)
            if q: a[t] = q[k_]
        for i, j, t in ((-1, -1, np.s_[:e, :e]), (1, -1, np.s_[:e, -e:]), (-1, 1, np.s_[-e:, :e]), (1, 1, np.s_[-e:, -e:])):
            q = R(i, j)
            if q: v = q[1 if j < 0 else 0]; a[t] = v[:, -e:] if i < 0 else v[:, :e]
        if a.any():
            q = np.asarray(Image.fromarray(a).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.BoxBlur(1)))[e:-e, e:-e]; m = q > 0; w = k*(q[m]/255.)[:, None]; im[m] = (im[m]*(1-w)+tone*w).astype('u1')
    def real(s, im, c, r, pl, night):
        """overview without the line ribbons: a quiet trace where a line runs underground, a narrow track structure (deck, edges, core in the line colour) on the surface"""
        for g in ('ghost', 'track'):
            for y in [f'{g}{y}' for y in ('_planned', '_uc', '') if pl or 'planned' not in y]:
                f = f'{s.tracks}/{y}_{c}_{r}.png'
                if not os.path.exists(f): continue
                a = _png(f).copy(); deck = g == 'track' and 'planned' not in y
                if not deck: m = a[..., 3] > 0; a[m, 3] = a[m, 3]*trace(a[m, :3], night)*(.85 if 'planned' in y else 1)
                if night:      # colours a little lighter, so that dark blue and brown stay readable; the light deck turns to dusk
                    t = a[..., :3].astype('f4'); q = t+(255-t)*.16
                    if deck: w = np.clip((t.max(-1)-t.min(-1)-16)/40, 0, 1)[..., None]; q = q*w+t*.36*(1-w)
                    a[..., :3] = q
                over(im, a)
    def split(s, c, r, night):
        """viewer, overview with ribbons of its own: calm picture, ribbon layers and thin tracks (without and with planned lines) as separate pictures"""
        f = f"{s.base}/base{'n' if night else ''}_{c}_{r}.jpg"; G = grade.of(s.name); im = s.graded(G, s.base, 'base', f, c, r, night); e = s.net if night else s.netd; o = {}
        q = grade.calm(im, G.wet(None, c, r, None), s.lights(c, r, 'L', 0, im.shape[0], night), night, (c+999)*4000+r+3)
        if night: s.edge(q, e, c, r, NET['L'], 0)
        o['l'] = q
        for y in NET['L']:
            if os.path.exists(f'{e}/{y}_{c}_{r}.png'): o[y] = _png(f'{e}/{y}_{c}_{r}.png')
        for pl in (0, 1):                                                                   # colour and opacity from the same drawing on black and on white
            a = np.zeros_like(im); b = np.full_like(im, 255); s.real(a, c, r, pl, night); s.real(b, c, r, pl, night)
            t = 255-(b.astype('i2')-a).mean(-1); m = t > 2; v = np.zeros((*t.shape, 4), 'u1'); v[m, :3] = np.clip(a[m]*(255/t[m])[:, None], 0, 255); v[m, 3] = t[m]
            if m.any(): o[f'real{pl}'] = v
        return o
    def ready(s, c, r):
        """tile belongs to a sheet of the last drawing (final in layers.json: first and last column, first and last row): bare and net_cut fit it as they are"""
        return s.final is None or any(a <= c <= b and e <= r <= f for a, b, e, f in s.final)
    def ribbons(s, u0, v0, w, h, g, mode, pl):
        """does the window hold ribbons or tracks of the network layers"""
        if not s.m: return False
        M = s.m; e = M['n']*M['g']; a = [y for y in NET[mode] if pl or 'planned' not in y]
        return any(d and os.path.exists(f'{d}/{y}_{c}_{r}.png') for c in range(math.floor((u0-M['u0'])/e), math.ceil((u0+w*g-M['u0'])/e)) for r in range(math.floor((M['v0']-v0)/e), math.ceil((M['v0']-v0+h*g)/e)) for d in (s.base, s.cut, s.net, s.tracks) for y in a)
    def window(s, u0, v0, w, h, g, mode, night, pl, void):
        """w × h px of g metres, top left corner at page position u0,v0 (m)"""
        out = np.empty((h, w, 3), 'u1'); out[:] = [int(void[i:i+2], 16) for i in (1, 3, 5)]
        if s.m: M = s.m; f = M['g']/g; x0 = (u0-M['u0'])/M['g']; y0 = (M['v0']-v0)/M['g']; n = M['n']; x1 = x0+w/f; y1 = y0+h/f
        if s.far and not (s.m and all(s.have(c, r, night) for r in range(math.floor(y0/n), math.ceil(y1/n)) for c in range(math.floor(x0/n), math.ceil(x1/n)))): out = s.far.window(u0, v0, w, h, g, mode, night, pl, void)      # land far from every line comes from a coarser grid; not needed where fine tiles fill the window
        if not s.m: return out
        for r in range(math.floor(y0/n), math.ceil(y1/n)):
            for c in range(math.floor(x0/n), math.ceil(x1/n)):
                t = s.small(c, r, mode, night, pl) if s.name[:4] == 'wall' and f <= .125 else None
                if t is None:
                    t = s.tile(c, r, mode, night, pl)
                    if t is not None and s.name[:4] == 'wall' and s.strength is None: s.small(c, r, mode, night, pl, t)
                if t is None: continue
                if abs(f-1) < 1e-6:                                 # same resolution: whole pixels, exact joins
                    X, Y = c*n-round(x0), r*n-round(y0); a, b, p, q = max(X, 0), max(Y, 0), min(X+n, w), min(Y+n, h)
                    if p > a and q > b: out[b:q, a:p] = t[b-Y:q-Y, a-X:p-X]
                else:
                    X0, Y0 = round((c*n-x0)*f), round((r*n-y0)*f); X1, Y1 = round(((c+1)*n-x0)*f), round(((r+1)*n-y0)*f); q = np.asarray(Image.fromarray(t).resize((max(1, X1-X0), max(1, Y1-Y0)), Image.LANCZOS if f < 1 or s.name == 'wall_far' else Image.BICUBIC)); a, b, p, d = max(X0, 0), max(Y0, 0), min(X1, w), min(Y1, h)
                    if p > a and d > b: out[b:d, a:p] = q[b-Y0:d-Y0, a-X0:p-X0]
        return out
def _dir(d, need=1):
    if not d: return None
    d = d if d.startswith('/') else A+d; return d if os.path.exists(d+'/manifest.json') or not need and glob.glob(d+'/*.png') else None
def keep(s, d=A+'data/tmp_carto/graded/city/'):
    """clears the graded night tiles of the other city sheets"""
    g = 2048*.4; a, b, c, e = (math.floor(v/g) for v in (s.u0+157286.4, s.u0+157286.4+s.w*s.S, 104857.6-s.v0, 104857.6-s.v0+s.h*s.S))
    for f in os.listdir(d) if os.path.isdir(d) else ():
        q = f.rsplit('.', 1)[0].split('_')[-2:]
        if not (a <= int(q[0]) <= b and c <= int(q[1]) <= e):
            try: os.remove(d+f)
            except OSError: pass
