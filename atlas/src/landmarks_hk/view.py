"""software preview renderer (z-buffer, sun shadow map, simple glass) -> numpy RGB"""
import numpy as np, numba as nb, math
from PIL import Image, ImageDraw
@nb.njit(cache=True)
def _z(P, F, W, H, zb, ib):
    for t in range(len(F)):
        a, b, c = P[F[t, 0]], P[F[t, 1]], P[F[t, 2]]
        x0, x1 = max(0, int(min(a[0], b[0], c[0]))), min(W-1, int(max(a[0], b[0], c[0]))+1); y0, y1 = max(0, int(min(a[1], b[1], c[1]))), min(H-1, int(max(a[1], b[1], c[1]))+1)
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d) < 1e-12: continue
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                px, py = x+.5, y+.5
                u = ((b[0]-px)*(c[1]-py)-(b[1]-py)*(c[0]-px))/d; v = ((c[0]-px)*(a[1]-py)-(c[1]-py)*(a[0]-px))/d; w = 1-u-v
                if u >= -1e-6 and v >= -1e-6 and w >= -1e-6:
                    z = u*a[2]+v*b[2]+w*c[2]
                    if z > zb[y, x]: zb[y, x] = z; ib[y, x] = t
def basis(head, el):                                         # right, up, toward-camera
    h, e = math.radians(head), math.radians(el); r = np.array([math.cos(h), -math.sin(h), 0]); f = np.array([math.sin(h), math.cos(h), 0]); up = f*math.sin(e)+np.array([0, 0, math.cos(e)]); return np.stack([r, up, np.cross(r, up)])
def render(v, f, c, m, head=12, el=55, size=700, ss=3, ve=1., crop=None, ground=True, sun=(232, 42), bg=(214, 224, 232), backface=None, wh=None, uv=None, ti=None, pages=None):
    v = np.asarray(v, float)*[1, 1, ve]; f = np.asarray(f, np.int64); c = np.asarray(c, float); m = np.asarray(m); v0 = v
    if ground:
        a, b = v.min(0), v.max(0); p = (b-a)[:2].max()*.6+10; g = np.array([[a[0]-p, a[1]-p, 0], [b[0]+p, a[1]-p, 0], [b[0]+p, b[1]+p, 0], [a[0]-p, b[1]+p, 0]]); n = len(v); v = np.r_[v, g]; f = np.r_[f, [[n, n+1, n+2], [n, n+2, n+3]]]; c = np.r_[c, [[178, 180, 172]]*2]; m = np.r_[m, [0, 0]]
    B = basis(head, el); P = v@B.T; Q = (v0 if crop is None else np.asarray(crop, float)*[1, 1, ve])@B.T; lo, hi = Q.min(0), Q.max(0); W0, H0 = wh or (size, size); W, H = W0*ss, H0*ss; s = min(W/max((hi-lo)[0]*1.05, 1e-6), H/max((hi-lo)[1]*1.05, 1e-6))
    mid = (lo+hi)/2; S = np.stack([(P[:, 0]-mid[0])*s+W/2, H/2-(P[:, 1]-mid[1])*s, P[:, 2]*s], 1); zb = np.full((H, W), -1e30); ib = np.full((H, W), -1, np.int64); _z(S, f, W, H, zb, ib)
    N = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    az, al = map(math.radians, sun); L = np.array([math.sin(az)*math.cos(al), math.cos(az)*math.cos(al), math.sin(al)])
    r = np.cross([0, 0, 1.], L); r /= np.linalg.norm(r); BL = np.stack([r, np.cross(L, r), L]); PL = v@BL.T; Q = v0@BL.T; lo2, hi2 = Q.min(0), Q.max(0); s2 = 1800/max((hi2-lo2)[:2].max(), 1e-6); SW = 1830; o = lo2[:2]*s2-15
    zs = np.full((SW, SW), -1e30); _z(np.stack([PL[:, 0]*s2-o[0], PL[:, 1]*s2-o[1], PL[:, 2]*s2], 1), f, SW, SW, zs, np.full((SW, SW), -1, np.int64))
    y, x = np.nonzero(ib >= 0); t = ib[y, x]; pc = np.stack([(x+.5-W/2)/s+mid[0], (H/2-y-.5)/s+mid[1], zb[y, x]/s], 1); pw = pc@B; n = N[t]; vd = B[2]; back = (n@vd) < 0
    colp = c[t]
    if uv is not None:
        g = t < len(ti); g[g] = ti[t[g]] >= 0; tt = t[g]; q = pw[g]; a_, b_, c_ = v[f[tt, 0]], v[f[tt, 1]], v[f[tt, 2]]; e0, e1, e2 = b_-a_, c_-a_, q-a_; d00, d01, d11, d20, d21 = [(i*j).sum(1) for i, j in ((e0, e0), (e0, e1), (e1, e1), (e2, e0), (e2, e1))]
        dn = d00*d11-d01*d01; dn = np.where(abs(dn) < 1e-12, 1, dn); w1, w2 = np.clip((d11*d20-d01*d21)/dn, 0, 1), np.clip((d00*d21-d01*d20)/dn, 0, 1); w0 = np.clip(1-w1-w2, 0, 1); u_ = uv[tt, 0]*w0[:, None]+uv[tt, 1]*w1[:, None]+uv[tt, 2]*w2[:, None]
        cc = colp[g].astype(float)
        for k, pg in enumerate(pages): j = ti[tt] == k; hh, ww = pg.shape[:2]; cc[j] = pg[np.clip((u_[j, 1]*hh).astype(int), 0, hh-1), np.clip((u_[j, 0]*ww).astype(int), 0, ww-1)]
        colp = colp.astype(float).copy(); colp[g] = cc
    n = np.where(back[:, None], -n, n); pl = (pw+n*1.2/s2)@BL.T*s2; ix, iy = np.clip((pl[:, 0]-o[0]).astype(int), 0, SW-1), np.clip((pl[:, 1]-o[1]).astype(int), 0, SW-1); lit = (pl[:, 2] > zs[iy, ix]-2.0).astype(float)
    nl = np.maximum(n@L, 0)*lit; sky = .5+.5*n[:, 2]; col = (colp/255)**2.2; mm = m[t]
    R = 2*(n@vd)[:, None]*n-vd; rs = np.maximum(R@L, 0); up = np.clip(R[:, 2]*.5+.5, 0, 1)
    out = col*(nl[:, None]*np.array([1.05, 1., .9])+(.32+.28*sky)[:, None]*np.array([.85, .95, 1.1]))
    gl = (mm == 1); F = .12+.55*(1-np.abs(n@vd))**3; env = (np.array([.35, .5, .62])*up[:, None]+np.array([.25, .25, .24])*(1-up[:, None])); out[gl] = (out*(1-F[:, None])*.85+F[:, None]*env+((rs**60)*lit*.7)[:, None])[gl]
    me = (mm == 2); out[me] = (out*.9+(.25*rs**12*lit)[:, None]+.08*env)[me]; li = mm == 3; out[li] = np.maximum(out, col*1.1)[li]
    if backface is not None: out[back & (t < len(m)-2)] = backface
    im = np.ones((H, W, 3))*(np.array(bg)/255)**2.2; im[y, x] = out; im = im.reshape(H0, ss, W0, ss, 3).mean((1, 3)); return (np.clip(im, 0, 1)**(1/2.2)*255).astype(np.uint8)
def sheet(items, path, size=460, cols=4, ve=1., **k):
    """items: list of (label, arrays, [(head,el),...])"""
    ims = []
    for lab, a, vs in items:
        for h, e in vs:
            im = Image.fromarray(render(*a, h, e, size, 2, ve, **k)); ImageDraw.Draw(im).text((5, 4), f'{lab} h{h:g} e{e:g}', fill=(20, 20, 20)); ims.append(im)
    rows = -(-len(ims)//cols); S = Image.new('RGB', (cols*size, rows*size), 'white')
    for i, im in enumerate(ims): S.paste(im, (i % cols*size, i//cols*size))
    S.save(path)

def load(path):
    """(args, kwargs) for render() from an npz with optional texture pages"""
    z = np.load(path); k = {}
    if 'uv' in z.files:
        import glob; k = dict(uv=z['uv'], ti=z['ti'], pages=[np.asarray(Image.open(p)) for p in sorted(glob.glob(path[:-4]+'_t[0-9].jpg'))])
    return (z['v'], z['f'], z['c'], z['m']), k
def quick(paths, out, views=((12, 55), (12, 18), (190, 18)), size=560, ss=2, cols=None):
    ims = []
    for p in paths:
        a, k = load(p)
        for h, e in views: im = Image.fromarray(render(*a, h, e, size, ss, **k)); ImageDraw.Draw(im).text((5, 4), f"{p.split('/')[-1][:-4]} h{h:g} e{e:g} t{len(a[1])}", fill=(20, 20, 20)); ims.append(im)
    cols = cols or len(views); S = Image.new('RGB', (cols*size, -(-len(ims)//cols)*size), 'white')
    for i, im in enumerate(ims): S.paste(im, (i % cols*size, i//cols*size))
    S.save(out)
