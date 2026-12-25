"""relight.py [slug-regex] [--force]: takes photographed shadow out of the horizontal surfaces (roofs, terraces, lawns) of finished models, page by page.
Same correction as in official.convert, for models whose raw photographs are already deleted. Index field `relit` marks finished models."""
import json, re, sys, glob, time
from kit import *
import official
from lsd_build import IDX, OUT, index_update
from PIL import Image
from scipy import ndimage
def do(e, wall=False):
    s = e['slug']; z = np.load(OUT+s+'.npz')
    if 'uv' not in z.files: return False
    v, f = z['v'].astype(float), z['f']; t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(n, axis=1); flat = abs(n[:, 2]) > .5*a; ch = 0
    for p in range(int(z['ti'].max())+1):
        fn = f'{OUT}{s}_t{p}.jpg'; k = (z['ti'] == p) & flat
        if not k.any(): continue
        im = np.asarray(Image.open(fn).convert('RGB')).astype('f4'); H, W = im.shape[:2]; H4, W4 = H//4+1, W//4+1; q = z['uv'][k].astype(float)*[W, H]; e1, e2 = q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]; tx = np.sqrt(abs(e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]).sum()/max(a[k].sum(), 1e-6))
        G = np.zeros((H4, W4), 'f4'); official._fill(G, q/4, np.ones(len(q), 'f4')); K = np.zeros((H4, W4), 'f4'); k2 = (z['ti'] == p) & ~flat
        if k2.any(): official._fill(K, z['uv'][k2].astype(float)*[W, H]/4, np.ones(int(k2.sum()), 'f4'))
        mk = ((G > 0) & (K == 0)).astype('f4'); sm = np.pad(im, ((0, H4*4-H), (0, W4*4-W), (0, 0)), 'edge').reshape(H4, 4, W4, 4, 3).mean((1, 3)); sg = max(1.6*tx/4, .8); w = np.maximum(ndimage.gaussian_filter(mk, sg, truncate=2.5), 1e-3)
        lo = np.stack([ndimage.gaussian_filter(sm[..., j]/255*mk, sg, truncate=2.5)/w for j in range(3)], -1); ll = official.lum(lo*255); m = mk > 0
        if m.sum() < 50: continue
        T = float(np.clip(np.percentile(ll[m], 65), .42, .56)); d = np.clip((.40-ll)/.17, 0, 1)*m; g = np.clip(T*.92/np.maximum(ll, .05), 1, 4.5)**(.88*d); bl = np.clip(lo[..., 2]/np.maximum(lo[..., 0], .03)-1, 0, .8)*d
        R = np.stack([g*(1+.30*bl), g*(1+.08*bl), g*(1-.30*bl)], -1); R = np.where(m[..., None], R, 1); R = np.stack([ndimage.gaussian_filter(R[..., j], .5) for j in range(3)], -1); R[K > 0] = 1; ch += float((d[m] > .3).mean())
        o = np.clip(im*np.repeat(np.repeat(R, 4, 0), 4, 1)[:H, :W], 0, 255).astype('u1'); Image.fromarray(o).save(fn+'.tmp', 'JPEG', quality=90, subsampling=0); os.replace(fn+'.tmp', fn)
        x = np.nonzero(k)[0]; c = q.mean(1)/4; g_ = R[np.clip(c[:, 1].astype(int), 0, H4-1), np.clip(c[:, 0].astype(int), 0, W4-1)]; e.setdefault('_c', []).append((x, g_))
    if e.get('_c'):
        d = {k: z[k] for k in z.files}; c = d['c'].astype(float)
        for x, g_ in e.pop('_c'): c[x] = np.clip(c[x]*g_, 0, 255)
        d['c'] = c.astype(z['c'].dtype); savez(OUT+s+'.npz', **d)
    return round(ch, 3)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x[0] != '-']; rx = re.compile(a[0] if a else '.')
    for e in json.load(open(IDX)):
        if not e.get('tex') or not rx.search(e['slug']) or e['slug'][:3] != 'hk_' or (e.get('relit') and '--force' not in sys.argv): continue
        t = time.time(); r = do(e); e['relit'] = 1; index_update([e]); print(f"{e['slug']:28s} dark share {r} {time.time()-t:.0f}s", flush=True)
