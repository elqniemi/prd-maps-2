"""seam.py out.png MODE NIGHT c r zoom : 1:1 crop around the change from the fine to the coarse picture (test grids of viewer/dummy.py: tile c r of the 2048 px wall grid)"""
import sys, numpy as np
from PIL import Image
from tiles import Layers
o, m, n, c, r, z = sys.argv[1:7]; L = Layers('wall'); u = -157286.4+int(c)*2048*1.6; v = 104857.6-int(r)*2048*1.6
a = L.window(u, v, 2048, 2048, 1.6, m, int(n), 1, '#ffffff'); Image.fromarray(a[250:1300, 250:1650]).resize((int(1400*float(z)), int(1050*float(z))), Image.LANCZOS).save(o)
# sharpness across the change: mean gradient left and right of it
g = np.abs(np.diff(a.astype('f4').mean(2), axis=1)); print(o, 'gradient fine', g[:900, 200:800].mean().round(2), 'coarse', g[:900, 1300:1900].mean().round(2), 'mean colour', a[:900, 600:1000].mean((0, 1)).round(1), a[:900, 1050:1450].mean((0, 1)).round(1))
