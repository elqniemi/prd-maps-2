"""flat.py product.json k mode night planned out.png [x0 y0 w h mm] : labels and track lines on a plain ground, for checking a placement before the picture exists"""
import json, sys, numpy as np
from PIL import Image
from place import Placer, D
from draw import raster
from compose import sel
from text import full
f, k, mode, night, pl, out = sys.argv[1:7]; k = float(k); c = json.load(open(f)); W, H = c['size_mm']; w_ = [float(v) for v in sys.argv[7:11]] or [0, 0, W, H]; x0, y0, w, h = w_
import collections, skia
p = Placer(c); p.sc = 0; p.network(); T = json.load(open(D+'rail.json')); V = np.load(D+'rail_verts.npy', mmap_mode='r'); L = {l['id']: l for l in T['lines']}; rw = c.get('ribbon_mm', 2.4); on_ = mode in ('L', 'L0')
im = Image.new('RGB', (int(w*k), int(h*k)), (28, 34, 38) if int(night) else (176, 188, 170)); under = []; top = []
if mode in ('L', 'R'): under += [[['p', '#E4E2DA' if not int(night) else '#3A4348', '#5A6166', .3, q.tolist()] for q in u['pol']] for u in p.cuts.values()]
for t in T['tracks']:
    if t.get('status') == 'P' and not int(pl): continue
    v = np.asarray(V[t['v0']:t['v0']+t['nv']], 'f8'); a, b = p.pg(v[:, 0], v[:, 1], v[:, 2])
    if a.max() < x0 or a.min() > x0+w or b.max() < y0 or b.min() > y0+h: continue
    q = np.stack([a, b], 1).tolist(); under.append([['l', full(L[t['line']]['colour']), rw if on_ else rw*.16, q]])
a = raster(under+top, x0, y0, *im.size, k, 0); im.paste(Image.fromarray(a[..., :3]), (0, 0), Image.fromarray(a[..., 3]))
O = [json.loads(l) for l in open(c['out']+'/labels.jsonl')]; O = [o for o in sel(O, mode, int(pl)) if o['b'][2] > x0-5 and o['b'][0] < x0+w+5 and o['b'][3] > y0-5 and o['b'][1] < y0+h+5]
a = raster([o['p'] for o in O], x0, y0, *im.size, k, int(night)); im.paste(Image.fromarray(a[..., :3]), (0, 0), Image.fromarray(a[..., 3])); im.save(out); print(len(O), im.size)
