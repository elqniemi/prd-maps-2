"""Dark line colours at night: a colour with less than CON : 1 to the night ground gets lighter, hue kept (OKLab); brighter colours stay. One rule for ribbons, badges and legend of all sheets except the overview, whose ribbons have a white edge."""
import json, functools, numpy as np
CON, GROUND, NOT = 3., .012, ('overview',)                             # smallest contrast, luminance of the ground, sheets without the rule
ON = False                                                             # set by Sheet
M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]]); M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])
I1, I2 = np.linalg.inv(M1), np.linalg.inv(M2); Y_ = np.array([.2126, .7152, .0722])
def _lin(v): v = np.asarray(v, 'f8')/255; return np.where(v <= .04045, v/12.92, ((v+.055)/1.055)**2.4)
def _srgb(v): v = np.clip(v, 0, 1); return np.where(v <= .0031308, v*12.92, 1.055*v**(1/2.4)-.055)*255
@functools.lru_cache(None)
def colour(rgb):
    """(r, g, b) → lighter (r, g, b), or the same"""
    v = _lin(rgb); need = CON*(GROUND+.05)-.05
    if v@Y_ >= need: return tuple(rgb)
    L, a, b = M2@np.cbrt(M1@v); lo, hi = L, 1.
    def at(l):                                                         # as much of the chroma as the screen can show
        for k in np.arange(1, -.01, -.02):
            q = I1@(I2@[l, a*k, b*k])**3
            if q.min() > -.002 and q.max() < 1.002: break
        return np.clip(q, 0, 1)
    for _ in range(30):
        m = (lo+hi)/2; lo, hi = (lo, m) if at(m)@Y_ >= need else (m, hi)
    return tuple(int(round(x)) for x in _srgb(at(hi)))
@functools.lru_cache(1)
def _lines():
    c = {l['colour'].lstrip('#') for l in json.load(open('/home/user/prd-atlas/data/derived/rail.json'))['lines']}; c = {''.join(x*2 for x in h) if len(h) == 3 else h for h in c}; return {tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) for h in c}
def ribbon(a):
    """RGBA ribbon layer: core, dark rim and soft edge of the lines concerned follow their new colour"""
    m = a[..., 3] > 0
    if not m.any(): return a
    p = a[m][:, :3].astype('i4'); k = p[:, 0]<<16 | p[:, 1]<<8 | p[:, 2]; u, i = np.unique(k, return_inverse=True); U = np.stack([u>>16, u>>8 & 255, u & 255], 1); here = set(map(tuple, U.tolist())); C = [c for c in _lines() if c in here]; N = [colour(c) for c in C]
    if all(c == d for c, d in zip(C, N)): return a
    U = U.astype('f8'); c = np.array(C, 'f8'); d = np.array(N, 'f8'); t = np.clip((U@c.T)/(c**2).sum(1), .34, 1.); e = np.linalg.norm(U[:, None]-t[..., None]*c, axis=2); j = e.argmin(1); r = np.arange(len(U)); w = np.clip(1-(e[r, j]-6)/40, 0, 1)      # nearest line; far from every line (dashes, crossings) = unchanged
    new = U+(t[r, j][:, None]*(d[j]-c[j]))*w[:, None]; b = a.copy(); b[m, :3] = np.clip(np.rint(new), 0, 255).astype('u1')[i.ravel()]; return b
def hexa(h):
    """line colour as hex for badges and legend"""
    if not ON or not isinstance(h, str) or h[:1] != '#': return h
    q = h[1:]; q = ''.join(x*2 for x in q) if len(q) == 3 else q
    if len(q) != 6: return h
    c = tuple(int(q[i:i+2], 16) for i in (0, 2, 4)); return h if c not in _lines() else '#%02X%02X%02X' % colour(c)
