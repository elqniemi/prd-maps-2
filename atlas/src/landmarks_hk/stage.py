"""stage.py SHEET build|publish: adds one new sheet without touching the finished ones. build: tile in a staging folder, faces equal to any existing model removed, footprints of other models left out, checks; publish: copy + index entry"""
import json, os, shutil, sys, glob
sh, act = sys.argv[1:3]; sys.argv = ['x']
from kit import *
import lsd_build as l, fetch3d as F
R = l.OUT; RI = l.IDX; ST = f'/tmp/prd/lhk/stage_{sh}/'; s = 'hk_tile_'+sh.lower().replace('-', '_')
def build():
    import tiles, dupfaces as d
    shutil.rmtree(ST, ignore_errors=True); os.makedirs(ST); l.OUT = tiles.OUT = d.O = ST; l.IDX = ST+'index_hk.json'; json.dump([], open(l.IDX, 'w'))
    V = json.load(open(F.R+'visible.json')); X = json.load(open('/tmp/prd/lhk/outside.json')); V.update({i: X[i[1:11]] for i in F.models('ind', sh) if i[1:11] in X}); json.dump(V, open(F.R+'visible.json', 'w'))
    tiles.build(sh); e = json.load(open(l.IDX))[0]; J = [x for x in json.load(open(RI)) if x['slug'] != s]; g = d.geo(e); n = len(g[0]); rm = np.zeros(n, bool)
    q = np.round(np.c_[g[0]*20, g[2]*4]).astype(np.int64); po = np.argsort(~g[3], kind='stable'); _, first = np.unique(q[po], axis=0, return_index=True); k = np.ones(n, bool); k[po[first]] = False; rm = k & (g[1] > .005); print('inside itself', round(g[1][rm].sum()), 'm2')
    lo, hi = g[0].min(0)-.1, g[0].max(0)+.1; d.O = R
    for x in J:
        o = np.array(ll2xy(x['lon'], x['lat'])); b = x['bbox']
        if o[0]+b[0] > hi[0] or o[0]+b[3] < lo[0] or o[1]+b[1] > hi[1] or o[1]+b[4] < lo[1]: continue
        h = d.geo(x); i = np.nonzero(~rm)[0]; w = d.same([a[i] for a in g[:3]], h[:3], .08); m = i[w >= 0]; rm[m] = True; print('neighbour', x['slug'], 'equal faces', len(m), round(g[1][m].sum()), 'm2')
    d.O = ST; e['tris'] = d.drop(e, rm) if rm.any() else e['tris']; own = {r for f in glob.glob(R+'index*.json') for x in json.load(open(f)) if x['slug'] != s for r in x.get('replaces') or []}; n0 = len(e['replaces']); e['replaces'] = [r for r in e['replaces'] if r not in own]; print('footprints', n0, '->', len(e['replaces'])); json.dump([e], open(l.IDX, 'w'))
    # checks
    from PIL import Image
    z = np.load(ST+s+'.npz'); p = [Image.open(f'{ST}{s}_t{i}.jpg').size for i in range(e['tex'])]; b = tiles.ll_box(sh); o = np.round(ll2xy(e['lon'], e['lat']), 1); T = z['v'][z['f']][:, :, :2].mean(1)+o; out = np.maximum.reduce([b[0]-T[:, 0], T[:, 0]-b[2], b[1]-T[:, 1], T[:, 1]-b[3]]); ids = e['facade']['photo']+e['facade']['sampled']; other = {i for x in J for i in (x.get('lsd') or [])+[y for k in ('photo', 'sampled') for y in (x.get('facade') or {}).get(k, [])]}
    print('CHECK finite', bool(np.isfinite(z['v']).all()), 'pages', p, 'max ti', z['ti'].max(), 'uv', bool(np.isfinite(z['uv']).all()), 'faces outside the sheet', int((out > 5).sum()), 'max', round(out.max(), 1), 'm; ids twice', [i for i in ids if i in other], 'buildings', len(ids), 'photo', len(e['facade']['photo']), 'tris', len(z['f']), 'z', z['v'][:, 2].min(), z['v'][:, 2].max(), flush=True)
def publish():
    e = json.load(open(ST+'index_hk.json'))[0]; [shutil.copy(f'{ST}{s}_t{i}.jpg', R) for i in range(e['tex'])]; shutil.copy(ST+s+'.npz', R+s+'.npz.tmp'); os.replace(R+s+'.npz.tmp', R+s+'.npz'); e['id'] = 0; e['facade'] = e['facade']; l.index_update([e]); print('published', s, [x['id'] for x in json.load(open(RI)) if x['slug'] == s])
{'build': build, 'publish': publish}[act]()
