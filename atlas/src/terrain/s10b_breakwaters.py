"""s10b_breakwaters.py in.tif out.tif: breakwaters (land since s2_water.py patch) become bare in the land cover; nothing else changes. Run after s10_landcover.py."""
import sys
from grid import *
import s2_water, shapely
from rasterio.features import rasterize
from rasterio.windows import Window
b = s2_water.breakwaters(); b = list(b[0] if isinstance(b, tuple) else b); tr = shapely.STRtree(b); m = rasterio.open(DER+"/land_mask_10.tif"); n = 0
with rasterio.open(sys.argv[1]) as s, rasterio.open(sys.argv[2], "w", **s.profile) as o:
    for r in range(0, s.height, 512):
        h = min(512, s.height-r); w = Window(0, r, s.width, h); a = s.read(1, window=w); i = tr.query(shapely.box(X0, Y1-(r+h)*10, X1, Y1-r*10))
        if len(i):
            k = rasterize(((b[j], 1) for j in i), out_shape=a.shape, transform=from_origin(X0, Y1-r*10, 10, 10), dtype="u1") == 1
            k &= (m.read(1, window=w) == 1) & (a == 1); n += int(k.sum()); a[k] = 7
        o.write(a, 1, window=w)
    o.update_tags(**s.tags())
print(n, "cells")
