"""Planted roofs that no source tags: large footprints whose roof is vegetation in the Sentinel-2 mosaic. Roof material 12 (grass) is entered.
planted.py scan            -> data/raw/buildings/planted_scan.npy   footprints over 3,000 m2 without roof material and without a model: colour, NDVI, canopy
planted.py list            -> src/buildings/planted.json            the accepted ones (rules below), with a key that survives a rebuild
planted.py apply FILE...   enters rmat 12 in bld_attr.npy files (needs bld_items.npy beside them); writes a new file and swaps it in, all other bytes unchanged
Run `apply` again after every rebuild of the building layer."""
import json, os, sys, numpy as np
A = '/home/user/prd-atlas/'; D = A+'data/derived/'; SC = A+'data/raw/buildings/planted_scan.npy'; J = A+'src/buildings/planted.json'; cmd = sys.argv[1]
if cmd == 'scan':
    sys.path[:0] = [A+'src/terrain', A+'src']; import rasterio; from rasterio.windows import Window; from matplotlib.path import Path; from s3_s2 import Quarter
    it, rg, ve, at = (np.load(D+f'bld_{k}.npy', mmap_mode='r') for k in ('items', 'rings', 'verts', 'attr')); w = (it['x1']-it['x0'])*(it['y1']-it['y0'])
    I = np.nonzero((w > 3000) & (it['h'] > 3) & (it['lm'] == 0) & (at['rmat'] == 0) & (at['status'] == 0))[0]; print(len(I), 'boxes over 3,000 m2', flush=True)
    s, cn = rasterio.open(D+'albedo_10.tif'), rasterio.open(D+'canopy_4.tif'); R = []
    def cells(src, p, b):
        r0, c0 = src.index(b[0], b[3]); r1, c1 = src.index(b[2], b[1]); r0, c0, r1, c1 = max(r0, 0), max(c0, 0), min(r1, src.height-1), min(c1, src.width-1)
        if r1 < r0 or c1 < c0: return None
        t = src.transform; X = t.c+(np.arange(c0, c1+1)+.5)*t.a; Y = t.f+(np.arange(r0, r1+1)+.5)*t.e; g = np.stack(np.meshgrid(X, Y), -1).reshape(-1, 2)
        return (r0, r1+1, c0, c1+1), Path(p).contains_points(g).reshape(len(Y), len(X))
    for i in I:
        a, n = (int(v) for v in rg[it['ring0'][i]]); p = np.asarray(ve[a:a+n], 'f8'); o = p[0]; q = p-o; ar = .5*abs(np.dot(q[:, 0], np.roll(q[:, 1], 1))-np.dot(q[:, 1], np.roll(q[:, 0], 1)))
        if ar < 3000: continue
        b = [float(it[k][i]) for k in ('x0', 'y0', 'x1', 'y1')]; c = cells(s, p, b)
        if c is None or c[1].sum() < 15: continue
        (r0, r1, c0, c1), m = c; v = s.read(window=Window(c0, r0, c1-c0, r1-r0)).astype(float)[:, m]; g = v[1]-np.maximum(v[0], v[2])
        if (g > 4).mean() < .7: continue
        k = cells(cn, p, b); ch = cn.read(1, window=Window(k[0][2], k[0][0], k[0][3]-k[0][2], k[0][1]-k[0][0]))[k[1]] if k else np.zeros(1); R.append([i, ar, it['h'][i], it['cls'][i], (g > 8).mean(), np.median(g), 0, 0, (ch > 2).mean(), r0, r1, c0, c1, *np.median(v, 1), *b])
    R = np.array(R); print(len(R), 'greenish roofs', flush=True); Q = Quarter('2025/Q4', 10, ('B04', 'B08'))
    def nd(q):
        i, (r0, r1, c0, c1) = int(q[0]), q[9:13].astype(int); a, n = (int(v) for v in rg[it['ring0'][i]]); m = cells(s, np.asarray(ve[a:a+n]), q[16:20])[1]
        for t in range(3):
            try: e, f = Q.read(r0, r1, c0, c1); break
            except rasterio.errors.RasterioIOError: e = f = np.full(m.shape, np.nan)
        with np.errstate(all='ignore'): v = ((f-e)/(f+e))[m]
        return np.nanmean(v > .30), np.nanmedian(v)
    for k in np.lexsort((R[:, 11]//400, R[:, 9]//400)):
        R[k, 6:8] = nd(R[k])
        if k % 50 == 0: np.save(SC, R); print(k, flush=True)
    np.save(SC, R); print('done')
if cmd == 'list':
    R = np.load(SC); it = np.load(D+'bld_items.npy', mmap_mode='r'); m = (R[:, 4] >= .8) & (R[:, 6] >= .8) & (R[:, 8] < .25); R = R[m]; R = R[np.argsort(-R[:, 1])]
    json.dump([dict(row=int(q[0]), key=[int(it['seed'][int(q[0])]), round(float(it['x0'][int(q[0])]), 2), round(float(it['y0'][int(q[0])]), 2)], area=int(q[1]), h=round(float(q[2]), 1), cls=int(q[3]), ndvi=round(float(q[7]), 2)) for q in R], open(J, 'w'), indent=0); print(len(R), 'planted roofs')
if cmd == 'apply':
    L = json.load(open(J))
    for f in sys.argv[2:]:
        it = np.load(os.path.join(os.path.dirname(f), 'bld_items.npy'), mmap_mode='r'); a = np.load(f); assert len(a) == len(it); n = 0; sd = None
        for q in L:
            i = q['row']; ok = lambda i: i < len(it) and int(it['seed'][i]) == q['key'][0] and abs(it['x0'][i]-q['key'][1]) < .05 and abs(it['y0'][i]-q['key'][2]) < .05
            if not ok(i):
                if sd is None: sd = np.asarray(it['seed'])
                c = [k for k in np.nonzero(sd == q['key'][0])[0] if ok(k)]
                if not c: print('not found', q); continue
                i = c[0]
            if a['rmat'][i] != 12: a['rmat'][i] = 12; n += 1
        old = open(f, 'rb').read(); h = len(old)-a.nbytes; new = old[:h]+a.tobytes(); assert len(new) == len(old); d = np.count_nonzero(np.frombuffer(old, 'u1') != np.frombuffer(new, 'u1')); assert d == n
        if n: open(f+'.new', 'wb').write(new); os.replace(f+'.new', f)
        print(f, n, 'entries,', d, 'bytes changed')
