"""view.py NAME MODE NIGHT PLANNED X Y W H out.jpg [scale] [nolabels] : picture with labels for a window of a sheet, mm of the picture area"""
import sys, skia, numpy as np
from PIL import Image
from sheet import Sheet, VOID
from draw import draw
n, mode, night, pl = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); x, y, w, h = map(float, sys.argv[5:9]); out = sys.argv[9]; f = float(sys.argv[10]) if len(sys.argv) > 10 else 1.
s = Sheet(n); k = s.k*f; W, H = round(w*k), round(h*k); g = s.S/k; im = s.layers().window(round((s.u0+x*s.S)/g)*g, round((s.v0-y*s.S)/g)*g, W, H, g, mode, night, pl, VOID[night])
if 'nolabels' not in sys.argv:
    a = np.ascontiguousarray(np.dstack([im, np.full((H, W), 255, 'u1')])); sf = skia.Surface(W, H); cv = sf.getCanvas(); cv.drawImage(skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType), 0, 0); cv.scale(k, k); cv.translate(-x, -y); draw(cv, [o['p'] for o in s.labels(mode, pl) if o['b'][0] < x+w+3 and o['b'][2] > x-3 and o['b'][1] < y+h+3 and o['b'][3] > y-3], night); im = sf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]
Image.fromarray(im).save(out, quality=92); print(out, W, H)
