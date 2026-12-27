"""nightset.py PRODUCT[,…] [MIN]   Night-only scenes for tiles that lose lamps (data/derived/lights_rural_tiles.json), base and openings -> data/tmp_renderer/n_<product>_{b,c}.json, pictures to out/tiles/night_new/<product>/{base,cut}.
Tiles that lose more than MIN (3) lamps, and every further tile into which the light of a lamp removed on one of them reaches (30 m), so that no half pool of light stays at a border. Keys of the list are row_col, tile files col_row.
nightswap.py puts the finished pictures in place. Night alone gives the same bytes as day and night together."""
import json, math, os, sys
import numpy as np
A = '/home/user/prd-atlas/'; T = A+'data/tmp_renderer/'; h, f = math.radians(12), math.radians(55); R = 30.; SEC = {'1': (6, 22), '2': (20, 38), '3': (36, 53), '4': (51, 69), '5': (67, 83)}
def scenes(p): return [(k, x) for k, x in (('b', f'src/renderer/scenes/{p}_base.json'), ('c', f'src/renderer/scenes/{p}_cut.json')) if os.path.exists(A+x)] if p[:4] in ('wall', 'over') else [(k, f'data/tmp_renderer/s2_{p}_{k}.json') for k in 'bc' if os.path.exists(f'{T}s2_{p}_{k}.json')]
def folder(p): return A+'out/tiles/'+(p.split('_s')[0] if p[:4] in ('wall', 'over') else 'city')+'/'
def make(p, least=3):
    J = json.load(open(A+'data/derived/lights_rural_tiles.json')); far = p[:9] == 'wall_far_'; n = 'wall_far' if far else p
    G = json.load(open(A+('src/renderer/scenes/tiles_wall.json' if p[:6] == 'wall_s' else 'src/carto/products/tiles.json')))['grids'][n]; own = {(c, r) for r, a, b in G['runs'] for c in range(a, b+1)}; g = G['m_per_px']*2048; m = R/g
    L = np.load(A+'data/tmp_ground/lights_before_rural/edge_lights.npy', mmap_mode='r')[np.load(A+'data/derived/lights_rural_dropped_rows.npy')]; x, y, z = (L[k].astype(float) for k in 'xyz'); u = (x*math.cos(h)-y*math.sin(h)+157286.4)/g; v = (104857.6-(x*math.sin(h)+y*math.cos(h))*math.sin(f)-z*math.cos(f))/g
    at = [{(c, r) for c in {math.floor(a-m), math.floor(a+m)} for r in {math.floor(b-m), math.floor(b+m)}} & own for a, b in zip(u, v)]; S = {(int(k.split('_')[1]), int(k.split('_')[0])) for k, q in J[n].items() if q > least}
    if far: a, b = SEC[p[-1]]; S = {t for t in S if a//2 <= t[0] <= b//2}
    n0 = len(S)
    while True:
        N = set().union(*[t for t in at if len(t) > 1 and t & S])
        if N <= S: break
        S |= N
    o = {}
    for k, sc in scenes(n):
        s = json.load(open(A+sc)); d = 'base' if k == 'b' else 'cut'; l = sorted((t for t in S if k == 'b' or os.path.exists(f'{folder(n)}cut/cut_{t[0]}_{t[1]}.jpg')), key=lambda t: t[::-1])
        if not l: continue
        t = T+f'n_{p}_{k}_t.json'; json.dump(dict(grids=dict(part=dict(G, runs=[[r, c, c] for c, r in l], tiles=len(l)))), open(t, 'w')); s['out'].update(tiles=t, set=['part'], dir=A+f'out/tiles/night_new/{p}/{d}', symbols=[]); s['look']['light'] = ['night']; json.dump(s, open(T+f'n_{p}_{k}.json', 'w')); o[d] = len(l)
    print(f'{p}: listed {n0}, with neighbours {len(S)}, drawn {o}')
if __name__ == '__main__':
    for p in sys.argv[1].split(','): make(p, int(sys.argv[2]) if len(sys.argv) > 2 else 3)
