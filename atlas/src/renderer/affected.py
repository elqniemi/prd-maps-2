"""affected.py ROWS PRODUCT [OUT.json]   Tiles of a page grid that show given buildings, their shadow or their ambient occlusion.
ROWS = .npy or .json with row numbers of bld_items.npy (use a table that still has the old heights), or .json with pairs [row, greater height]. OUT.json = tile list for `out.tiles`
(grid `part` beside all others: set `out.set` to ["part"], see part.py); render it with --force, base and cut, then bring the other signatures up to date with stamp.py."""
import json, math, sys, numpy as np, rasterio
A = '/home/user/prd-atlas/'; f = sys.argv[1]; R = np.load(f) if f.endswith('.npy') else json.load(open(f))
HT = {int(q[0]): q[1] for q in R} if isinstance(R, list) and R and isinstance(R[0], list) else {}; R = np.array([q['row'] if isinstance(q, dict) else q[0] if isinstance(q, list) else q for q in R]).astype(int)
G = json.load(open(A+'src/carto/products/tiles.json')); g = G['grids'][sys.argv[2]]; L = 2048*g['m_per_px']; have = {(c, r) for r, a, b in g['runs'] for c in range(a, b+1)}
I = np.load(A+'data/tmp_renderer/snap/derived/bld_items.npy', mmap_mode='r'); H, P = math.radians(12), math.radians(55); az, ct = math.radians(232), 1/math.tan(math.radians(42)); T = {}
with rasterio.open(A+'data/derived/dem_10.tif') as d: z = [float(v[0]) for v in d.sample([((float(I['x0'][i])+float(I['x1'][i]))/2, (float(I['y0'][i])+float(I['y1'][i]))/2) for i in R])]
for i, z0 in zip(R, z):
    q = I[i]; z0 = z0 if z0 > -50 else 0; h = max(float(q['h']), HT.get(int(i), 0))+3; m = 12+4*g['m_per_px']; l = h*ct; U, V = [], []
    for x in (q['x0']-m, q['x1']+m):
        for y in (q['y0']-m, q['y1']+m):
            for dx, dy, zz in ((0, 0, z0-3), (0, 0, z0+h), (-math.sin(az)*l, -math.cos(az)*l, z0-3), (-math.sin(az)*l, -math.cos(az)*l, z0+3)):
                X, Y = float(x)+dx, float(y)+dy; U.append(X*math.cos(H)-Y*math.sin(H)); V.append((X*math.sin(H)+Y*math.cos(H))*math.sin(P)+zz*math.cos(P))
    for c in range(int((min(U)+157286.4)//L), int((max(U)+157286.4)//L)+1):
        for r in range(int((104857.6-max(V))//L), int((104857.6-min(V))//L)+1):
            if (c, r) in have: T.setdefault((c, r), []).append(int(i))
print(sys.argv[2], len(R), 'buildings,', len({i for v in T.values() for i in v}), 'in this grid,', len(T), 'of', len(have), 'tiles')
if len(sys.argv) > 3:
    n = {}; [n.setdefault(r, []).append([r, c, c]) for c, r in sorted(T)]; G['grids']['part'] = dict(g, runs=[q for r in sorted(n) for q in n[r]]); json.dump(G, open(sys.argv[3], 'w'))
