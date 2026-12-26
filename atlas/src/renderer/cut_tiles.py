"""cut_tiles.py PRODUCT[,..] MESH_DIR @FILE|slug ... [--out FILE.json]   Tiles of page grids touched by the openings of these stations (outline `lip` in <slug>_cut.json,
from the floor to 45 m above the ground, 45 m aside for the wall, the shadow into the pit and light at night). Prints which of them have a cut tile already.
--out writes one tile list per product (grid `part`, see part.py)."""
import json, math, os, sys
A = '/home/user/prd-atlas/'; a = sys.argv[1:]; out = a.pop(a.index('--out')+1) if '--out' in a else None; a = [q for q in a if q != '--out']; G = json.load(open(A+'src/carto/products/tiles.json')); H, P = math.radians(12), math.radians(55)
def slugs(q):
    if q[0] != '@': return [q]
    t = open(q[1:]).read(); return json.loads(t) if t[:1] == '[' else t.split()
def pts(q, o):
    if q and isinstance(q[0], (int, float)): o.append(q)
    else: [pts(x, o) for x in q]
    return o
def tiles(c, L, m=45):
    p = pts(c.get('lip') or [], []) or pts(c.get('footprint') or [], []); ox, oy = c['o'][:2]; x, y = [q[0] for q in p], [q[1] for q in p]
    if abs(min(x)) < 5000 and abs(min(x)+ox) > abs(min(x)): x = [q+ox for q in x]; y = [q+oy for q in y]
    U, V = [], []
    for X in (min(x)-m, max(x)+m):
        for Y in (min(y)-m, max(y)+m):
            for z in (c.get('floor_z') or c.get('zmin') or 0, (c.get('zmax') or 5)+45): U.append(X*math.cos(H)-Y*math.sin(H)); V.append((X*math.sin(H)+Y*math.cos(H))*math.sin(P)+z*math.cos(P))
    return {(k, r) for k in range(int((min(U)+157286.4)//L), int((max(U)+157286.4)//L)+1) for r in range(int((104857.6-max(V))//L), int((104857.6-min(V))//L)+1)}
if __name__ == '__main__':
    S = [s for q in a[2:] for s in slugs(q)]; C = {s: json.load(open(f'{a[1]}/{s}_cut.json')) for s in S if os.path.exists(f'{a[1]}/{s}_cut.json')}
    for p in a[0].split(','):
        g = G['grids'][p]; have = {(c, r) for r, x, y in g['runs'] for c in range(x, y+1)}; T, n = set(), 0
        for c in C.values(): t = tiles(c, 2048*g['m_per_px']) & have; T |= t; n += bool(t)
        old = {t for t in T if os.path.exists(f'{A}{g["folder"]}/cut/cut_{t[0]}_{t[1]}.jpg')}; print(f'{p}: {n} stations on {len(T)} of {len(have)} tiles, {len(old)} of them have a cut tile now')
        if out: json.dump(dict(G, grids=dict(G['grids'], part=dict(g, runs=[[r, c, c] for c, r in sorted(T, key=lambda t: t[::-1])], tiles=len(T)))), open(out.replace('.json', f'_{p}.json'), 'w'))
