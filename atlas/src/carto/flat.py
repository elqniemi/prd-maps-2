"""flat.py product.json k mode night planned out.png [x0 y0 w h mm] : labels and track lines on a plain ground, for checking a placement before the picture exists"""
import json, sys, numpy as np
from PIL import Image, ImageDraw
from place import Placer, D
from draw import raster
from compose import sel
from text import full
f, k, mode, night, pl, out = sys.argv[1:7]; k = float(k); c = json.load(open(f)); W, H = c['size_mm']; w_ = [float(v) for v in sys.argv[7:11]] or [0, 0, W, H]; x0, y0, w, h = w_
class P(Placer):
    def __init__(s, c): from proj import Camera; q = c['camera']; s.cam = Camera(q['heading'], q['phi'], q['S'], q['ve'], q['u0'], q['v0']); s.S = q['S']
p = P(c); T = json.load(open(D+'rail.json')); V = np.load(D+'rail_verts.npy', mmap_mode='r'); L = {l['id']: l for l in T['lines']}
im = Image.new('RGB', (int(w*k), int(h*k)), (28, 34, 38) if int(night) else (176, 188, 170)); d = ImageDraw.Draw(im)
from rasterio.features import shapes
for t in T['tracks']:
    if t.get('status') == 'P' and not int(pl): continue
    v = np.asarray(V[t['v0']:t['v0']+t['nv']], 'f8'); a, b = p.pg(v[:, 0], v[:, 1], v[:, 2]); q = [((x-x0)*k, (y-y0)*k) for x, y in zip(a, b)]; d.line(q, fill=full(L[t['line']]['colour']), width=max(1, int(c.get('ribbon_mm', 2.4)*k)))
O = [json.loads(l) for l in open(c['out']+'/labels.jsonl')]; O = [o for o in sel(O, mode, int(pl)) if o['b'][2] > x0-5 and o['b'][0] < x0+w+5 and o['b'][3] > y0-5 and o['b'][1] < y0+h+5]
a = raster([o['p'] for o in O], x0, y0, *im.size, k, int(night)); im.paste(Image.fromarray(a[..., :3]), (0, 0), Image.fromarray(a[..., 3])); im.save(out); print(len(O), im.size)
