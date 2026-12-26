"""link_check.py DIR [--fix]: footprint layer against the Hong Kong meshes. For every generic footprint near our models: share covered by building faces (not by flyovers/footbridges), its LandsD id, its lm.
overlap = still generic although > 20 % covered; hole = switched off although no mesh stands there. --fix: official id decides first (id in a model -> that model; else covered >= 50 % -> model, covered < 20 % -> generic again)."""
import json, sys
from kit import *
import lsd_build as l, pyarrow.parquet as pq
from PIL import Image, ImageDraw
from scipy import ndimage
Image.MAX_IMAGE_PIXELS = None
D = sys.argv[1].rstrip('/')+'/'; FIX = '--fix' in sys.argv; G = .5; INF = np.array([176*65536+178*256+174, 128*65536+129*256+129, 186*65536+188*256+184])
J = [e for e in json.load(open(l.IDX)) if e['slug'][:3] == 'hk_' and e.get('kind') != 'bridge']; ID = json.load(open(D+'bld_lm.json')); I = np.load(D+'bld_items.npy'); R = np.load(D+'bld_rings.npy', mmap_mode='r'); V = np.load(D+'bld_verts.npy', mmap_mode='r'); cs = np.array([x[:10] if x else '' for x in pq.read_table(D+'bld_ids.parquet', columns=['csuid'])['csuid'].to_pylist()])
own = {}
for e in J:
    for i in (e.get('lsd') or []) if e.get('kind') != 'tile' else e['facade']['photo']+e['facade']['sampled']: own[i[1:11]] = ID[e['slug']]
bb = [(ll2xy(e['lon'], e['lat']), e['bbox']) for e in J]; Bx = np.array([[o[0]+b[0], o[1]+b[1], o[0]+b[3], o[1]+b[4]] for o, b in bb]); g = [shapely.box(*b) for b in Bx]; cl = shapely.get_parts(shapely.union_all([b.buffer(30) for b in g])); clb = [shapely.box(*c.bounds) for c in cl]; clb = list(shapely.get_parts(shapely.union_all(clb)))
hk = (I['x1'] > Bx[:, 0].min()) & (I['x0'] < Bx[:, 2].max()) & (I['y1'] > Bx[:, 1].min()) & (I['y0'] < Bx[:, 3].max()); K = np.nonzero(hk)[0]; ours = {ID[e['slug']]: e['slug'] for e in J if e['slug'] in ID}; cov = np.zeros(len(I), 'f4'); who = np.zeros(len(I), I['lm'].dtype); near = np.zeros(len(I), bool); cova = np.zeros(len(I), 'f4')
for c in clb:
    x0, y0, x1, y1 = c.bounds; w, h = int((x1-x0)/G)+2, int((y1-y0)/G)+2; W = np.zeros((h, w), 'u2'); n = 0; WA = np.zeros((h, w), bool)
    for e, b, gg in zip(J, Bx, g):
        if not c.contains(gg.centroid): continue
        z = np.load(l.OUT+e['slug']+'.npz'); f = z['f']; o = np.array(ll2xy(e['lon'], e['lat'])); k = np.ones(len(f), bool); TA = z['v'][f].astype(float)
        if e.get('kind') == 'tile': k = (z['ti'] >= 0) | ~np.isin(z['c'].astype(int)@[65536, 256, 1], INF)
        for T, all_ in ((TA, True), (TA[k], False)):
          nz = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); T = T[abs(nz[:, 2]) > .2*np.linalg.norm(nz, axis=1)][..., :2]+o; ox, oy = b[0]-2, b[1]-2; im = Image.new('1', (int((b[2]-b[0]+4)/G)+2, int((b[3]-b[1]+4)/G)+2), 0); dr = ImageDraw.Draw(im); [dr.polygon(q, fill=1) for q in ((T-[ox, oy])/G).reshape(-1, 6).tolist()]
          M = np.asarray(im); i0, j0 = int(round((ox-x0)/G)), int(round((oy-y0)/G)); a, d = max(0, -i0), max(0, -j0); S = (WA if all_ else W)[max(j0, 0):j0+M.shape[0], max(i0, 0):i0+M.shape[1]]; M = M[d:d+S.shape[0], a:a+S.shape[1]]; S[M & (S == 0)] = True if all_ else ID.get(e['slug'], 0)
    for k in K[(I['x0'][K] < x1) & (I['x1'][K] > x0) & (I['y0'][K] < y1) & (I['y1'][K] > y0)]:
        r = R[I['ring0'][k]]; q = (np.asarray(V[r[0]:r[0]+r[1]], float)-[x0, y0])/G; a0 = np.floor(q.min(0)).astype(int); a1 = np.ceil(q.max(0)).astype(int)+1; im = Image.new('1', tuple((a1-a0).tolist()), 0); ImageDraw.Draw(im).polygon([tuple(u) for u in (q-a0).tolist()], fill=1); B = np.asarray(im); s0, s1 = np.maximum(a0, 0), np.minimum(a1, [w, h])
        if (s1 <= s0).any(): continue
        v = W[s0[1]:s1[1], s0[0]:s1[0]][B[s0[1]-a0[1]:s1[1]-a0[1], s0[0]-a0[0]:s1[0]-a0[0]]]; near[k] = True; cova[k] = WA[s0[1]:s1[1], s0[0]:s1[0]][B[s0[1]-a0[1]:s1[1]-a0[1], s0[0]-a0[0]:s1[0]-a0[0]]].sum()/max(B.sum(), 1); cov[k] = (v > 0).sum()/max(B.sum(), 1)
        if (v > 0).any(): who[k] = np.bincount(v[v > 0]).argmax()
def rep(t):
    lm = I['lm']; on = near & (lm == 0); off = near & np.isin(lm, list(ours)); ov = on & (cov > .2); ho = off & (cov < .2); A = lambda m: round(float(((I['x1']-I['x0'])*(I['y1']-I['y0']))[m].sum())); print(f'{t}: near our models {near.sum()}, generic {on.sum()}, drawn by meshes {off.sum()}; OVERLAP >20% still generic {ov.sum()} ({A(ov)} m2 bbox), >50% {(on & (cov > .5)).sum()}; HOLES switched off without mesh {ho.sum()} ({A(ho)} m2 bbox)', flush=True); return np.nonzero(ov)[0], np.nonzero(ho)[0]
o, h = rep('now')
if FIX:
    t = np.array([own.get(x, 0) for x in cs[K]], I['lm'].dtype); lm = I['lm']; k = K[(t > 0) & near[K]]; lm[k] = t[(t > 0) & near[K]]; rest = near & ~np.isin(np.arange(len(I)), k); mine = (lm == 0) | np.isin(lm, list(ours)); lm[rest & mine & (cov >= .5)] = who[rest & mine & (cov >= .5)]; lm[rest & np.isin(lm, list(ours)) & (cov < .2)] = 0; big = (I['x1']-I['x0'])*(I['y1']-I['y0']) > 60; lm[near & np.isin(lm, list(ours)) & (cov < .2) & (cova < .2) & (I['h'] >= 5) & big] = 0; I['lm'] = lm; o, h = rep('fixed')
    with open(D+'bld_items.npy.tmp', 'wb') as fo: np.save(fo, I)
    import os; os.replace(D+'bld_items.npy.tmp', D+'bld_items.npy')
np.savez('/tmp/prd/lhk/linkres.npz', o=o, h=h, cov=cov[K], K=K, near=near[K], who=who[K])
