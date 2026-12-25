"""which Scope B buildings get their full facade photos: prio.json {sheet: {id: [class, height, bytes]}}; class 0 skyline rows, 1 rest"""
import json, sys, numpy as np, rasterio
from scipy import ndimage
from kit import *
import fetch3d as F
from select3d import pos
import lsd_build
r = rasterio.open('/home/user/prd-atlas/data/raw/terrain/hk5_land.tif'); w = r.window(*(lambda a, b: (a[0], a[1], b[0], b[1]))(ll2xy(114.10, 22.255), ll2xy(114.26, 22.345))); z = r.read(1, window=w); sea = ~np.isfinite(z); lb, n = ndimage.label(sea); k = np.bincount(lb.ravel())[1:].argmax()+1; dist = ndimage.distance_transform_edt(lb != k)*5; T = r.window_transform(w)
S = json.load(open(F.R+'sizes_b.json')); sel = json.load(open(F.R+'select.json')); skip = {q[1] for l in sel.values() for q in l}; ld = lsd_build.ld(); P = {}
for jb, bb, sh, i in S:
    if i in skip or len(i) != 18: continue
    x, y = pos(i); c, ro = ~T*(x, y); c, ro = int(c), int(ro); d = dist[ro, c] if 0 <= ro < dist.shape[0] and 0 <= c < dist.shape[1] else 9999; R = ld.get(i[1:11], []); h = max([(q[5] or 0)-(q[4] or 0) for q in R], default=0)
    P.setdefault(sh, {})[i] = [0 if (d < 450 and h > 18) or (h > 110 and d < 1600) else 1, round(h, 1), jb, round(float(d))]
json.dump(P, open(F.R+'prio.json', 'w')); A = np.array([v[:3]+[v[3]] for t in P.values() for v in t.values()], float)
for n, m in (('row', A[:, 0] == 0), ('rest h>60', (A[:, 0] == 1) & (A[:, 1] > 60)), ('rest', (A[:, 0] == 1) & (A[:, 1] <= 60))):
    b = A[m, 2]; print(n, m.sum(), 'GB', round(b.sum()/1e9, 2), 'cap3', round(np.minimum(b, 3e6).sum()/1e9, 2), '<=3MB', (b <= 3e6).sum(), round(b[b <= 3e6].sum()/1e9, 2), '<=6', (b <= 6e6).sum(), round(b[b <= 6e6].sum()/1e9, 2), '<=.7', (b <= 7e5).sum(), round(b[b <= 7e5].sum()/1e9, 2))
