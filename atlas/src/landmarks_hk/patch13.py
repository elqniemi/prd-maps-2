"""patch13.py SHEET ID...: full facade photographs on single buildings of a finished tile whose raw pack is deleted. Repaints exactly matching faces only (c, m, uv, ti); v and f stay byte-identical, pages are appended"""
import sys; sh, *I = sys.argv[1:]; sys.argv = ['x']
import os, pickle, shutil, json
from kit import *
import fetch3d as F, tiles, official, lsd_build as l
from scipy.spatial import cKDTree
s = 'hk_tile_'+sh.lower().replace('-', '_'); d = {}; ind = f'{F.R}ind/{sh}/'
if '--nofetch' in I: I.remove('--nofetch'); I = [i for i in I if os.path.exists(f'{ind}{i}/.ok')]
else: F.get('ind', sh, I)
for i in I:
    for n in os.listdir(ind+i):
        if n != '.ok': b = open(f'{ind}{i}/{n}', 'rb').read(); d.setdefault(i, {}).setdefault(os.path.splitext(n)[1].lower(), []).append((n, b, len(b)))
tiles.rawpack = lambda f: pickle.dumps(d); P, ids, st, ph = tiles.parts(sh)
J = {e['slug']: e for e in json.load(open(l.IDX))}; e = J[s]; o = np.round(ll2xy(e['lon'], e['lat']), 1); T = f'/tmp/prd/lhk/p_{sh}/'; os.makedirs(T, exist_ok=True)
N, z, te, S = official.convert('n', None, o, T, tmax=3., tmin=1.6, z0=0., parts=P, quality=86, maxpages=3, flat=.55, fsig=9.); A = dict(np.load(l.OUT+s+'.npz'))
def g(q): t = q['v'][q['f']].astype(float); n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(n, axis=1)/2; return t, t.mean(1), a, n/np.maximum(2*a, 1e-9)[:, None]
po = np.argsort(N['ti'] < 0, kind='stable'); N = dict(N, f=N['f'][po], **{q: N[q][po] for q in ('c', 'm', 'uv', 'ti')}); tn, cn, an, nn = g(N); ta, ca, aa, na = g(A)      # photographed copy first
_, u = np.unique(np.round(np.c_[cn*20, nn*4]).astype(np.int64), axis=0, return_index=True); u = u[an[u] > .005]; ds, j = cKDTree(cn[u]).query(ca, distance_upper_bound=.03); h = np.isfinite(ds); j = u[np.where(h, j, 0)]
ok = h & (abs(an[j]-aa) < .03*aa+.02) & ((nn[j]*na).sum(1) > .95); k = np.nonzero(ok)[0]; j = j[k]; D = np.linalg.norm(ta[k][:, :, None]-tn[j][:, None], axis=3); co = D.argmin(2); y = (np.sort(co, 1) == [0, 1, 2]).all(1); k, j, co = k[y], j[y], co[y]
r = len(k)/len(u); ra = aa[k].sum()/an[u].sum(); print(sh, 'buildings', len(ids), 'with photo', len(ph), 'unique faces new', len(u), 'matched', len(k), 'ratio', round(r, 3), 'area', round(ra, 3), 'pages', S, 'texel/m', round(te, 1), 'photo area', round(aa[k][N['ti'][j] >= 0].sum()/aa[k].sum(), 2))
assert .97 < r < 1.03, 'faces do not match'
v0, f0 = A['v'].tobytes(), A['f'].tobytes(); p0 = max(int(A['ti'].max())+1, int(e['tex']))
for q in ('c', 'm'): A[q][k] = N[q][j].astype(A[q].dtype)
A['uv'][k] = N['uv'][j][np.arange(len(j))[:, None], co]; A['ti'][k] = np.where(N['ti'][j] >= 0, N['ti'][j]+p0, -1)
assert A['v'].tobytes() == v0 and A['f'].tobytes() == f0
for q in range(len(S)): shutil.copy(f'{T}n_t{q}.jpg', f'{l.OUT}{s}_t{p0+q}.jpg')
savez(l.OUT+s+'.npz', **A); fa = e['facade']; fa['photo'] = sorted(set(fa['photo']) | set(ph)); fa['sampled'] = sorted(set(fa['sampled'])-set(ph)); e.update(tex=p0+len(S), facade=fa); l.index_update([e]); shutil.rmtree(T); shutil.rmtree(ind); print('patched', s, 'pages', p0+len(S))
