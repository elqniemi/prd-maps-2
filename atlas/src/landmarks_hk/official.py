"""LandsD textured models -> one mesh: v,f,c,m + uv [M,3,2], ti [M] and texture pages <slug>_t<k>.jpg
Photo light is evened out: facades of one building get a common brightness per orientation and height band, dark photographs are lifted."""
import os, io, glob, math, numpy as np, numba as nb
from PIL import Image, ImageFile
from scipy import ndimage
from kit import *
import gltf
Image.MAX_IMAGE_PIXELS = None; ImageFile.LOAD_TRUNCATED_IMAGES = True; PAGE = 4096
@nb.njit(cache=True)
def _red(a, k, H, W):
    out = np.zeros((H, W, 3), np.uint8); v = np.zeros((H, W), np.uint8); th = k*k*.12
    for y in range(H):
        for x in range(W):
            s0 = s1 = s2 = n = 0
            for j in range(y*k, y*k+k):
                for i in range(x*k, x*k+k):
                    r, g, b = int(a[j, i, 0]), int(a[j, i, 1]), int(a[j, i, 2])
                    if r > 5 or g > 5 or b > 5: s0 += r; s1 += g; s2 += b; n += 1
            if n > 0: out[y, x, 0] = s0//n; out[y, x, 1] = s1//n; out[y, x, 2] = s2//n
            v[y, x] = n < th
    return out, v
def void_reduce(a, k):
    """box downscale by k that ignores the black void texels, then grows colours into the voids"""
    H, W = max(1, a.shape[0]//k), max(1, a.shape[1]//k); a = a if a.shape[0] >= k and a.shape[1] >= k else np.pad(a, ((0, max(0, k-a.shape[0])), (0, max(0, k-a.shape[1])), (0, 0)), 'edge'); out, v = _red(np.ascontiguousarray(a), k, H, W); v = v > 0
    if v.any() and not v.all(): i = ndimage.distance_transform_edt(v, return_distances=False, return_indices=True); out = out[i[0], i[1]]
    return out
@nb.njit(cache=True)
def _fill(G, T, g):                                            # paint face gains into the gain map (triangles in texel space)
    H, W = G.shape
    for t in range(len(T)):
        ax, ay, bx, by, cx, cy = T[t, 0, 0], T[t, 0, 1], T[t, 1, 0], T[t, 1, 1], T[t, 2, 0], T[t, 2, 1]; d = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(d) < 1e-9: continue
        x0, x1 = max(0, int(min(ax, bx, cx))-1), min(W-1, int(max(ax, bx, cx))+1); y0, y1 = max(0, int(min(ay, by, cy))-1), min(H-1, int(max(ay, by, cy))+1); e = .6*(abs(bx-ax)+abs(by-ay)+abs(cx-ax)+abs(cy-ay))/abs(d); e = min(e, .5)
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                px, py = x+.5-ax, y+.5-ay; u = (px*(cy-ay)-(cx-ax)*py)/d; v = ((bx-ax)*py-px*(by-ay))/d
                if u > -e and v > -e and u+v < 1+e: G[y, x] = g[t]
def lum(c): return (c@np.array([.30, .59, .11]))/255.
def gfor(M, lift=1.): T = M+(.30+.55*M-M)*lift; return float(np.clip(math.log(max(T, .02))/math.log(min(max(M, .03), .97)), .45, 1.05))
def tone(a, g, sat=1.05): x = np.clip(np.asarray(a, 'f4')/255., 0, 1)**g; l = x.mean(-1, keepdims=True); return np.clip(l+(x-l)*sat, 0, 1)*255
def load(dirs):
    P = []
    for k, d in enumerate(dirs):
        for p in gltf.compact(gltf.read(d)): p['v'] = gltf.toprd(p['v']); p['uv'] = None if p['uv'] is None else np.nan_to_num(p['uv'], nan=0., posinf=1., neginf=0.); p['grp'] = k; p['src'] = p['img'] if p['img'] and os.path.exists(p['img']) else None; p['miss'] = bool(p['img'] and p['src'] is None); P.append(p)
    return P
B7 = np.array([[1/3, 1/3, 1/3], [.7, .15, .15], [.15, .7, .15], [.15, .15, .7], [.45, .45, .1], [.1, .45, .45], [.45, .1, .45]])
def opn(s): return Image.open(io.BytesIO(s) if isinstance(s, bytes) else s)
def key(p): return p.get('imk') or p['src']
def unwrap(p):
    """repeating textures: move every triangle into the first tile; triangles larger than one tile keep the mean colour"""
    u = p['uv']
    if u is None or p.get('src') is None or p.get('flat') or (u.min() > -.02 and u.max() < 1.02): return [p]
    f = p['f']; q = u[f].astype(float); q = q-np.floor(q.min(1)+1e-4)[:, None]; ok = q.max((1, 2)) < 1.02; out = []
    for k, fl in ((ok, 0), (~ok, 1)):
        if k.any(): d = dict(p); d['v'] = p['v'][f[k]].reshape(-1, 3); d['uv'] = np.clip(q[k], 0, 1).reshape(-1, 2) if not fl else u[f[k]].reshape(-1, 2); d['f'] = np.arange(3*k.sum()).reshape(-1, 3); out.append(d)
    return out
EXACT = False     # set by src/views/view_tiles.py; the tiles of the maps keep the old estimate
def convert(slug, dirs, o, out, tmax=7., tmin=3., keep=None, z0=None, page=PAGE, lift=1., even=.7, parts=None, quality=90, maxpages=2, flat=.6, fsig=9., glass=None, gs=.85):
    """o = local origin (PRDTM). returns dict with arrays, ground height (HKPD)"""
    P = parts if parts is not None else load(dirs)
    if keep: P = [q for q in (keep(p) for p in P) if q is not None]
    P = [q for p in P for q in unwrap(p)]
    zmin = min(p['v'][p['f']][..., 2].min() for p in P) if z0 is None else z0; ims = {}
    for k, p in enumerate(P):
        v, f = p['v'], p['f']; e = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); p['A'] = np.linalg.norm(e, axis=1)/2; p['n'] = e/np.maximum(2*p['A'][:, None], 1e-9); p['tx'] = False; s = p.get('src')
        if s is not None and not p.get('flat') and p['uv'] is not None and str(key(p)).lower().endswith('.jpg') and p['uv'].min() > -.02 and p['uv'].max() < 1.02: p['tx'] = True; ims.setdefault(key(p), []).append(k)
    size = {i: opn(P[ks[0]]['src']).size for i, ks in ims.items()}; dens = {}; A = 0
    for i, ks in ims.items():
        a3 = a2 = 0
        for k in ks: p = P[k]; u = p['uv'][p['f']]*size[i]; e1, e2 = u[:, 1]-u[:, 0], u[:, 2]-u[:, 0]; a2 += abs(e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]).sum()/2; a3 += p['A'].sum()
        dens[i] = max(.05, math.sqrt(a2/max(a3, 1e-6))); A += size[i][0]*size[i][1]/dens[i]**2*P[ks[0]].get('boost', 1.)**2
    t = float(np.clip(math.sqrt(.80*maxpages*page*page/max(A, 1)), tmin, tmax)); red = {}; dim = {}
    if EXACT: # no picture takes more room than its own size; without this a few pictures with hardly any used area push the density of all others down
        w_ = [(size[i][0]*size[i][1], P[ims[i][0]].get('boost', 1.)/dens[i]) for i in ims]; t = max([q for q in np.linspace(tmin, tmax, 60) if sum(a*min(1., (q*b)**2) for a, b in w_) < .80*maxpages*page*page] or [tmin])
    for i in ims:
        k = max(1, int(round(dens[i]/(t*P[ims[i][0]].get('boost', 1.)))))
        while max(size[i])//k > page: k += 1
        red[i] = k; dim[i] = (max(1, size[i][0]//k), max(1, size[i][1]//k))
    pages = []; at = {}
    for i in sorted(ims, key=lambda q: -dim[q][1]):              # shelf packing
        w, h = dim[i]; k = red[i]
        for pi, pg in enumerate(pages):
            for sh in pg['s']:
                if h <= sh[1] and sh[2]+w <= page: at[i] = (pi, sh[2], sh[0], w, h, k); sh[2] += w; break
            else:
                if pg['y']+h <= page: pg['s'].append([pg['y'], h, w]); at[i] = (pi, 0, pg['y'], w, h, k); pg['y'] += h; break
                continue
            break
        else: pages.append(dict(y=h, s=[[0, h, w]])); at[i] = (len(pages)-1, 0, 0, w, h, k)
    S = [(max(a[1]+a[3] for a in at.values() if a[0] == pi), pg['y']) for pi, pg in enumerate(pages)]; PG = [np.full((h, w, 3), 128, 'u1') for w, h in S]; GN = [np.zeros((h//4+1, w//4+1), 'f4') for w, h in S]; TL = [np.zeros((h//4+1, w//4+1), 'f4') for w, h in S]; TC = [[np.zeros((h//4+1, w//4+1), 'f4') for _ in range(3)] for w, h in S]
    for i, ks in ims.items(): pi, x, y, w, h, k = at[i]; r = void_reduce(np.asarray(opn(P[ks[0]]['src']).convert('RGB')), k)[:h, :w]; PG[pi][y:y+r.shape[0], x:x+r.shape[1]] = r
    V, F, C, M, U, T, n = [], [], [], [], [], [], 0; by = {}
    for p in P: by.setdefault(p.get('grp', 0), []).append(p)
    for grp, ps in by.items():
        for p in ps:                                            # raw colours
            f = p['f']; p['u'] = np.zeros((len(f), 3, 2), 'f4'); p['ti'] = np.full(len(f), -1, 'i2'); p['c'] = np.tile(np.array(p['base'])**(1/2.2)*255 if min(p['base']) < 1 else [176, 178, 178], (len(f), 1)).astype(float); p['mt'] = np.zeros(len(f), 'u1')
            if p['tx']:
                pi, x, y, w, h, k = at[key(p)]; W, H = S[pi]; sw, sh = size[key(p)]; q = np.clip(p['uv'][f], 0, 1)*[sw/k, sh/k]; q = np.clip(q, .5, [w-.5, h-.5])+[x, y]; p['u'] = (q/[W, H]).astype('f4'); p['ti'][:] = pi; p['q'] = q
                s = np.einsum('bk,mkd->mbd', B7, q).astype(int); p['c'] = PG[pi][np.clip(s[..., 1], 0, H-1), np.clip(s[..., 0], 0, W-1)].astype(float).mean(1)
            elif p.get('cf') is not None: p['c'] = p['cf'].astype(float); p['mt'] = p['mf']; p['tx'] = None
            elif p.get('src') is not None and not p.get('flat'): a = np.asarray(opn(p['src']).convert('RGBA').resize((32, 32))).astype(float).reshape(-1, 4); al = a[:, 3:]; p['c'][:] = (a[:, :3]*al).sum(0)/max(al.sum(), 1)
        q = [p for p in ps if p['tx'] or p['tx'] is None]
        if q:                                                    # even out sun and shadow of the photographs
            c, a, nn = (np.concatenate([p[k] for p in q]) for k in ('c', 'A', 'n')); zc = np.concatenate([p['v'][p['f']][..., 2].mean(1) for p in q]); L = np.maximum(lum(c), .03); sec = (np.round(np.degrees(np.arctan2(nn[:, 1], nn[:, 0]))/45).astype(int) % 8); wall = abs(nn[:, 2]) < .5; b = np.where(wall, 1+sec*40+np.clip((zc-zmin)//30, 0, 39).astype(int), 1000+np.clip((zc-zmin)//30, 0, 39).astype(int)); g = np.ones(len(L))
            for w in (True, False):
                m = wall == w
                if a[m].sum() < 1: continue
                bb, inv = np.unique(b[m], return_inverse=True); W_ = np.bincount(inv, a[m]); lm = np.bincount(inv, a[m]*L[m])/np.maximum(W_, 1e-9); od = np.argsort(lm); cs = np.cumsum(W_[od]); T_ = lm[od][np.searchsorted(cs, .72*cs[-1])]; g[m] = np.clip((T_/np.maximum(lm, .02))**(even if w else even*.6), .85, 2.3)[inv]
            Lg = np.clip(L*g, 0, 1); ex = gfor(float((Lg[wall]*a[wall]).sum()/max(a[wall].sum(), 1e-6)) if a[wall].sum() > 1 else .5, lift); er = gfor(float((Lg[~wall]*a[~wall]).sum()/max(a[~wall].sum(), 1e-6)) if a[~wall].sum() > 1 else .5, lift*.8)
            Lr = float((Lg[~wall]*a[~wall]).sum()/max(a[~wall].sum(), 1e-6)) if a[~wall].sum() > 1 else .4
            Lm = float((Lg[wall]*a[wall]).sum()/max(a[wall].sum(), 1e-6)) if a[wall].sum() > 1 else 0.
            if glass is not None: gm = np.array(hexc(glass), float); p0 = np.clip(c*g[:, None], 0, 255); p0 = p0+(gm*Lm/max(lum(gm), .05)-p0)*gs; c = np.where(wall[:, None], p0, c); g = np.where(wall, 1., g) if False else g
            wc = np.array([0., 0., 0.]); wl = 0.                 # colour of the sunlit walls: reference against the blue of photographed shadow
            if wall.any() and a[wall].sum() > 1:
                cw, aw = c[wall], a[wall]; lw = lum(cw); o_ = np.argsort(lw); cs = np.cumsum(aw[o_])/aw.sum(); b_ = o_[(cs > .55) & (cs < .97)]
                if len(b_): wc = np.average(cw[b_], axis=0, weights=aw[b_]); wl = float(lum(wc))
            n0 = 0                                               # store as code: gain + 10*exponent
            for p in q:
                k = len(p['f']); gg = g[n0:n0+k]; ee = np.where(wall[n0:n0+k], ex, er); n0 += k; p['c'] = p['c'] if p['tx'] is None else tone(np.clip(p['c']*gg[:, None] if glass is None else np.where(wall[n0-k:n0, None], c[n0-k:n0], p['c']*gg[:, None]), 0, 255), ee[:, None])
                if p['tx']: pi = at[key(p)][0]; _fill(GN[pi], p['q']/4, (np.round(gg*100)+np.round(ee*100)*1000).astype('f4')); _fill(TL[pi], p['q']/4, np.where(wall[n0-k:n0], max(Lm, .01), -max(Lr, .40)).astype('f4')); [_fill(TC[pi][j], p['q']/4, np.where(wall[n0-k:n0], v_, 0).astype('f4')) for j, v_ in enumerate((wc[0]/max(wc[1], 1), wc[2]/max(wc[1], 1), wl))]
        if any(p.get('miss') for p in ps):                       # photo page not loaded: wall and roof colour of the rest of the building
            tq = [p for p in ps if p['tx']]
            for w in (True, False):
                c = np.concatenate([p['c'][(abs(p['n'][:, 2]) < .5) == w] for p in tq]) if tq else np.zeros((0, 3)); a = np.concatenate([p['A'][(abs(p['n'][:, 2]) < .5) == w] for p in tq]) if tq else np.zeros(0); col = np.average(c, axis=0, weights=a) if a.sum() > 1 else np.array([176., 177, 174])
                for p in ps:
                    if p.get('miss'): k = (abs(p['n'][:, 2]) < .5) == w; p['c'][k] = col; p['mt'][k & (abs(p['n'][:, 2]) < .3)] = 6 if w else 0
            for p in ps:
                if p.get('miss'): p['tx'] = None
        for p in ps:
            if not (p['tx'] or p['tx'] is None): p['c'] = tone(p['c'], .85)
            if not p['tx'] and p.get('cf') is None: l_ = np.maximum(lum(p['c']), .03); p['c'] = np.clip(p['c']*np.maximum(1, (.40+.15*l_)/l_)[:, None], 0, 255)   # plain faces: photographs in shade are too dark for the map
            V.append(p['v']-[o[0], o[1], zmin]); F.append(p['f']+n); n += len(p['v']); C.append(p['c']); M.append(p['mt']); U.append(p['u']); T.append(p['ti'])
    for i, a in enumerate(PG):
        c = GN[i]; v = c == 0
        if v.any() and not v.all(): k = ndimage.distance_transform_edt(v, return_distances=False, return_indices=True); c = c[k[0], k[1]]
        e = np.floor(c/1000)/100; g = (c-np.floor(c/1000)*1000)/100; h, w = a.shape[:2]
        R_ = np.ones(c.shape+(3,), 'f4'); tl = TL[i]
        if flat > 0 and (tl > 0).any():                          # flatten large-scale light (shadow edges, reflected surroundings), keep detail
            H4, W4 = c.shape; sm = np.pad(a, ((0, H4*4-h), (0, W4*4-w), (0, 0)), 'edge').reshape(H4, 4, W4, 4, 3).astype('f4').mean((1, 3))*g[..., None]; mk = (tl > 0).astype('f4'); sg = fsig*t/4; wgt = np.maximum(ndimage.gaussian_filter(mk, sg, truncate=2.5), 1e-3)
            if glass is None: lo = ndimage.gaussian_filter(lum(sm).astype('f4')*mk, sg, truncate=2.5)/wgt; r = np.clip((np.maximum(tl, 0)/np.maximum(lo, .02))**flat, .6, 1.8)[..., None]
            else: gm = np.array(hexc(glass), float)/255.; gm = gm/max(lum(gm*255), .05); r = np.stack([np.clip((np.maximum(tl, 0)*gm[j]/np.maximum(ndimage.gaussian_filter(sm[..., j]/255*mk, sg, truncate=2.5)/wgt, .02))**gs, .4, 2.5) for j in range(3)], -1)
            if glass is None:                                    # shaded parts are lit by the blue sky: bring their hue back to that of the sunlit walls
                rw = sm/np.maximum(g, .05)[..., None]; lc = np.stack([ndimage.gaussian_filter(rw[..., j]*mk, sg, truncate=2.5)/wgt for j in range(3)], -1); tr, tb, wl_ = TC[i]; ld_ = lum(lc); dk = np.clip((.88-ld_/np.maximum(wl_, .03))/.25, 0, 1)*(wl_ > 0)
                xr = np.clip(tr/np.maximum(lc[..., 0]/np.maximum(lc[..., 1], 1), .1), 1, 1.8); xb = np.clip(tb/np.maximum(lc[..., 2]/np.maximum(lc[..., 1], 1), .1), .45, 1); q_ = np.stack([xr**(.85*dk), np.ones_like(xr), xb**(.85*dk)], -1); q_ /= np.maximum(lum(lc*q_)/np.maximum(ld_, 1e-3), .3)[..., None]; r = r*q_
            R_ = np.where(mk[..., None] > 0, r, 1).astype('f4')
        if (tl < 0).any():                                       # terraces, lawns, roofs: take the photographed shadow out (the map casts its own)
            H4, W4 = c.shape; sm = np.pad(a, ((0, H4*4-h), (0, W4*4-w), (0, 0)), 'edge').reshape(H4, 4, W4, 4, 3).astype('f4').mean((1, 3))*g[..., None]; mk = (tl < 0).astype('f4'); sg = 1.6*t/4; wgt = np.maximum(ndimage.gaussian_filter(mk, sg, truncate=2.5), 1e-3); lo = np.stack([ndimage.gaussian_filter(sm[..., j]/255*mk, sg, truncate=2.5)/wgt for j in range(3)], -1); ll = lum(lo*255); k = np.clip((.30-ll)/.17, 0, 1); gain = np.clip(np.maximum(-tl, .01)*.85/np.maximum(ll, .035), 1, 6)**(.85*k)
            bl = np.clip(lo[..., 2]/np.maximum(lo[..., 0], .02)-1, 0, .8)*k; R_ = np.where(mk[..., None] > 0, gain[..., None]*np.stack([1+.35*bl, 1+.1*bl, 1-.35*bl], -1), R_ if R_.shape[-1] == 3 else np.repeat(R_, 3, 2)).astype('f4')   # skylight in the shadow is blue
        for y in range(0, h, 1024):
            q = a[y:y+1024]; jj = np.arange(y, y+len(q))//4; G, E_ = np.repeat(g[jj], 4, 1)[:, :w, None], np.repeat(e[jj], 4, 1)[:, :w, None]; rr = np.repeat(R_[jj], 4, 1)[:, :w]; a[y:y+1024] = tone(np.clip(q*G*rr, 0, 255), np.where(E_ > 0, E_, 1))
    V, F, C, M, U, T = map(np.concatenate, (V, F, C, M, U, T)); a = np.linalg.norm(np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]), axis=1); k = a > 2e-4; F, C, M, U, T = F[k], C[k], M[k], U[k], T[k]
    q, inv = np.unique(np.round(V, 2), axis=0, return_inverse=True); F = inv.ravel()[F]; k = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, C, M, U, T = F[k], C[k], M[k], U[k], T[k]
    used = np.unique(F); mp = np.zeros(len(q), int); mp[used] = np.arange(len(used))
    for x in glob.glob(f'{out}{slug}_t[0-9]*.jpg'):
        if int(x.rsplit('_t', 1)[1][:-4]) >= len(PG): os.remove(x)
    for i, a in enumerate(PG): q_ = f'{out}{slug}_t{i}.jpg'; Image.fromarray(a).save(q_+'.tmp', 'JPEG', quality=quality, subsampling=0 if quality > 88 else 1); os.replace(q_+'.tmp', q_)
    return dict(v=q[used].astype('f4'), f=mp[F].astype('u4'), c=C.clip(0, 255).astype('u1'), m=M, uv=U, ti=T), zmin, t, S
