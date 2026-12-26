"""Tiles of a page grid that show given landmark models, their glow or their reflection in water (after a change of night light only).
lit_tiles.py PRODUCT[,PRODUCT] slug|@file ... [--out FILE.json]   FILE = tiles.json with these tiles as grid `part`, see part.py"""
import json, math, sys
A = '/home/user/prd-atlas/'; sys.path.insert(0, A+'src/common'); import proj
a = sys.argv[1:]; out = a.pop(a.index('--out')+1) if '--out' in a else None; a = [q for q in a if q != '--out']
P = a[0].split(','); S = [s for q in a[1:] for s in (open(q[1:]).read().split() if q[0] == '@' else [q])]; J = {}
for f in ('hk', 'sz', 'gz'): J.update({j['slug']: j for j in json.load(open(A+f'data/models/index_{f}.json'))})
if [s for s in S if s not in J]: sys.exit('unknown: '+' '.join(s for s in S if s not in J))
c, s_, sp, cp = math.cos(math.radians(12)), math.sin(math.radians(12)), math.sin(math.radians(55)), math.cos(math.radians(55)); G = json.load(open(A+'src/carto/products/tiles.json'))
import numpy as np
def ext(s): v = np.load(A+'data/models/'+s+'.npz')['v']; return [*map(float, v.min(0)), *map(float, v.max(0))]
def box(j, m):
    x, y = map(float, proj.ll2xy(j['lon'], j['lat'])); r = math.radians(j.get('rot', 0)); b = j.get('bbox') or ext(j['slug']); U, V = [], []; g = 25+6*m
    for px in (b[0], b[3]):
        for py in (b[1], b[4]):                                   # either sense of the turn, so that the list is never too short
            for t in (r, -r): X, Y = x+px*math.cos(t)-py*math.sin(t), y+px*math.sin(t)+py*math.cos(t); U.append(X*c-Y*s_+157286.4); V.append(104857.6-(X*s_+Y*c)*sp)
    h = (b[5]+60)*cp; return min(U)-g, min(V)-h-g, max(U)+g, max(V)+h*.95+g
for p in P:
    q = G['grids'][p]; m = q['m_per_px']; T = 2048*m; R = {(c0, r) for r, a0, a1 in q['runs'] for c0 in range(a0, a1+1)}; H = {}
    for s in S:
        u0, v0, u1, v1 = box(J[s], m)
        for i in range(int(u0//T), int(u1//T)+1):
            for k in range(int(v0//T), int(v1//T)+1):
                if (i, k) in R: H.setdefault((i, k), []).append(s)
    print(p, len(H), 'of', len(R), 'tiles;', len({s for v in H.values() for s in v}), 'models'); print('  '+' '.join('%d_%d' % t for t in sorted(H, key=lambda t: t[::-1])))
    if out: d = dict(G); d['grids'] = dict(G['grids'], part=dict(q, runs=[[r, i, i] for i, r in sorted(H, key=lambda t: t[::-1])], tiles=len(H))); json.dump(d, open(out if len(P) == 1 else out.replace('.json', f'_{p}.json'), 'w'))
