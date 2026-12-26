"""frames.py out.jpg NAME MODE NIGHT PLANNED WIDTH : the band under the picture alone, for checking frame, legend and credits"""
import sys, skia, numpy as np
from PIL import Image
from sheet import Sheet, PAPER
from draw import draw, c4
o, n, m, ni, pl, w = sys.argv[1:7]; s = Sheet(n); ni, pl, w = int(ni), int(pl), int(w); k = w/s.W; h = int((s.H-s.oy-s.h+6)*k); sf = skia.Surface(w, h); cv = sf.getCanvas(); cv.clear(c4(PAPER[ni], 0)); cv.scale(k, k); cv.translate(0, -(s.oy+s.h-6)); draw(cv, [s.frame(ni, m, pl)], ni); Image.fromarray(sf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]).save(o, quality=92); print(n, w, h, 'legend text', round(s.lh, 2), 'mm')
