"""patch13.py SHEET ID...: put full facade photographs on single buildings of a finished tile whose raw pack is already deleted (exact face match, then replace)"""
import sys; sh, *I = sys.argv[1:]; sys.argv = ['x']
import os, pickle, shutil, json, glob
from kit import *
import fetch3d as F, tiles, official, lsd_build as l
from scipy.spatial import cKDTree
s = 'hk_tile_'+sh.lower().replace('-', '_'); F.get('ind', sh, I); d = {}
for i in I:
    for n in os.listdir(f'{F.R}ind/{sh}/{i}'): b = open(f'{F.R}ind/{sh}/{i}/{n}', 'rb').read(); d.setdefault(i, {}).setdefault(os.path.splitext(n)[1].lower(), []).append((n, b, len(b)))
tiles.rawpack = lambda f: pickle.dumps(d); P, ids, st, ph = tiles.parts(sh); print(ids, ph, st)
J = {e['slug']: e for e in json.load(open(l.IDX))}; e = J[s]; o = np.round(ll2xy(e['lon'], e['lat']), 1); T = '/tmp/prd/lhk/p13/'; os.makedirs(T, exist_ok=True)
N, z, te, S = official.convert('n', None, o, T, tmax=3., tmin=1.6, z0=0., parts=P, quality=86, maxpages=2, flat=.55, fsig=9.)
A = dict(np.load(l.OUT+s+'.npz')); ce = lambda q: q['v'][q['f']].mean(1); d_, _ = cKDTree(ce(N)).query(ce(A)); rm = d_ < .03; print('faces new', len(N['f']), 'removed', int(rm.sum()), 'pages', S, round(te, 1)); assert .97 < rm.sum()/len(N['f']) < 1.03
k = ~rm; p0 = int(A['ti'].max())+1; n = len(A['v']); R = {'v': np.r_[A['v'], N['v']], 'f': np.r_[A['f'][k], N['f']+n].astype('u4')}
for q in ('c', 'm', 'uv'): R[q] = np.r_[A[q][k], N[q].astype(A[q].dtype)]
R['ti'] = np.r_[A['ti'][k], np.where(N['ti'] >= 0, N['ti']+p0, -1)].astype('i2')
for j in range(len(S)): shutil.copy(f'{T}n_t{j}.jpg', f'{l.OUT}{s}_t{p0+j}.jpg')
savez(l.OUT+s+'.npz', **R); fa = e['facade']; fa['photo'] = sorted(set(fa['photo']) | set(ph)); fa['sampled'] = sorted(set(fa['sampled'])-set(ph)); e.update(tex=p0+len(S), tris=len(R['f']), facade=fa); l.index_update([e]); shutil.rmtree(T); shutil.rmtree(f'{F.R}ind/{sh}'); print('patched', s, 'pages', p0+len(S))
