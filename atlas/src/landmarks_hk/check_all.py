"""check_all.py: final test of all Hong Kong models. (1) every file loads, finite, pages present; (2) every official building of a tile has mesh inside its outline and no building
triangle lies outside the sheet or far from all outlines; (3) nothing twice: ids, footprints of all index files, and identical triangles between any two models."""
import glob, json, sys
from kit import *
import lsd_build as l, tiles
from PIL import Image
from scipy.spatial import cKDTree
O = l.OUT; J = [e for e in json.load(open(l.IDX)) if e['slug'][:3] == 'hk_']; D = l.ld(); bad = []
INF = {(176, 178, 174), (128, 129, 129), (186, 188, 184)}; CC = []; NN = []; WH = []; ids = {}
def say(*a): bad.append(a); print('PROBLEM', *a, flush=True)
for n, e in enumerate(J):
    s = e['slug']
    try: z = np.load(O+s+'.npz'); v, f, c, m = z['v'], z['f'], z['c'], z['m']; ti = z['ti'] if 'ti' in z.files else np.full(len(f), -1)
    except Exception as x: say(s, 'does not load', x); continue
    if not np.isfinite(v).all() or f.max() >= len(v) or not len(f) == len(c) == len(m) == len(ti): say(s, 'arrays inconsistent')
    for k in range(int(ti.max())+1):
        try:
            with Image.open(f'{O}{s}_t{k}.jpg') as im: im.draft('RGB', (64, 64)); im.load()
        except Exception as x: say(s, f'page {k}', x)
    o = np.array(ll2xy(e['lon'], e['lat'])); o = np.round(o, 1) if e.get('kind') == 'tile' else o; T = v[f].astype(float); T[..., :2] += o; T[..., 2] += e.get('z0') or 0; ce = T.mean(1); nn = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); ar = np.linalg.norm(nn, axis=1)/2; k = ar > 4; NN.append((nn[k]/(2*ar[k, None])).astype('f4')); CC.append(np.c_[ce[k], ar[k]].astype('f4')); WH.append(np.full(k.sum(), n, 'i2'))
    if e.get('kind') == 'tile':
        B = tiles.ll_box(s[8:].upper().replace('_', '-')); fa = e['facade']; own = fa['photo']+fa['sampled']; q = (z['ti'] >= 0) | ~np.isin(c.astype(int)@[65536, 256, 1], [a*65536+b*256+d for a, b, d in INF]); g = ce[q]
        out = np.maximum.reduce([B[0]-g[:, 0], g[:, 0]-B[2], B[1]-g[:, 1], g[:, 1]-B[3]])
        P = [shapely.make_valid(r[7]) for i in own for r in D.get(i[1:11], []) if r[7] is not None]; 
        if P:
            U = shapely.union_all(P).buffer(25); shapely.prepare(U); far = ~shapely.contains_xy(U, g[:, 0], g[:, 1]); a = ar[q]
            if (far & (out > 120)).any(): say(s, 'building triangles outside sheet and outlines', int((far & (out > 120)).sum()), 'max', round(float(out[far].max())), 'm, area', round(float(a[far & (out > 120)].sum())))
            tr = cKDTree(g[:, :2]); miss = []
            for i in own:
                R = [r[7] for r in D.get(i[1:11], []) if r[7] is not None]
                if R: w = shapely.union_all([shapely.make_valid(r) for r in R]); p = w.centroid; d, _ = tr.query([p.x, p.y]); (d > max(60, 1.5*math.sqrt(w.area))) and miss.append((i, round(float(d))))
            if miss: say(s, 'buildings without mesh', miss[:6], len(miss))
        for i in own: ids.setdefault(i, []).append(s)
    else:
        for i in e.get('lsd') or []:
            ids.setdefault(i, []).append(s)
for i, s in ids.items():
    if len(s) > 1: say('id twice', i, s)
own = {}
for p in glob.glob(O+'index*.json'):
    for e in json.load(open(p)):
        for r in set(e.get('replaces') or []): own.setdefault(r, set()).add(e['slug'])
for r, s in own.items():
    if len(s) > 1 and any(x[:3] == 'hk_' for x in s): say('footprint twice', r, s)
C = np.concatenate(CC); N = np.concatenate(NN); W = np.concatenate(WH); tr = cKDTree(C[:, :3]); pr = tr.query_pairs(.04, output_type='ndarray'); k = (W[pr[:, 0]] != W[pr[:, 1]]) & (abs(C[pr[:, 0], 3]-C[pr[:, 1], 3]) < .02*C[pr[:, 0], 3]+.05) & ((N[pr[:, 0]]*N[pr[:, 1]]).sum(1) > .95); pr = pr[k]; t = {}
for a, b in pr: q = tuple(sorted((W[a], W[b]))); t.setdefault(q, [0, 0., None]); t[q][0] += 1; t[q][1] += float(C[a, 3]); t[q][2] = C[a, :3].round().tolist()
for (a, b), (n_, ar_, w) in sorted(t.items(), key=lambda x: -x[1][1]):
    if ar_ > 50: say('same faces in two models', J[a]['slug'], J[b]['slug'], n_, 'triangles', round(ar_), 'm2 at', w)
print('models', len(J), 'tiles', sum(e.get('kind') == 'tile' for e in J), 'official ids', len(ids), 'problems', len(bad))
