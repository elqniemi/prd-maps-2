"""Hillshade / bathymetry quick-looks. usage: preview.py name x0 y0 x1 y1 [raster]"""
from grid import *
from PIL import Image
def shade(z, res, az=232, alt=42, ve=1.6):
    gy, gx = np.gradient(z*ve, res); a, e = np.radians(az), np.radians(alt); n = np.sqrt(gx*gx+gy*gy+1)
    return np.clip((-gx*np.sin(a)*np.cos(e)+gy*np.cos(a)*np.cos(e)+np.sin(e))/n, 0, 1)
def ramp(v, st): x = [s[0] for s in st]; return np.stack([np.interp(v, x, [s[1][i] for s in st]) for i in range(3)], -1)
LAND = [(0, (186, 200, 160)), (30, (205, 210, 165)), (150, (190, 180, 130)), (500, (150, 125, 95)), (1200, (235, 230, 225))]
SEA = [(-60, (10, 30, 80)), (-30, (25, 75, 140)), (-20, (45, 110, 170)), (-12, (80, 150, 195)), (-6, (130, 190, 215)), (-2, (180, 220, 228)), (0, (205, 235, 235))]
def render(name, x0, y0, x1, y1, src="dem_30.tif", px=1700):
    with rasterio.open(DER+"/"+src) as d:
        r = d.res[0]; t = d.transform; w = rasterio.windows.Window((x0-t.c)/r, (t.f-y1)/r, (x1-x0)/r, (y1-y0)/r)
        f = max(1, (x1-x0)/r/px); s = (int((y1-y0)/r/f), int((x1-x0)/r/f)); z = d.read(1, window=w, out_shape=s, resampling=rasterio.enums.Resampling.average if f > 1.5 else rasterio.enums.Resampling.nearest)
    with rasterio.open(DER+"/land_mask_10.tif") as d: m = d.read(1, window=rasterio.windows.Window((x0-X0)/10, (Y1-y1)/10, (x1-x0)/10, (y1-y0)/10), out_shape=s)
    c = np.where(((m > 0) | (z > 0))[..., None], ramp(z, LAND), ramp(z, SEA)); c = np.where(((m == 0) & (z > 0))[..., None], np.array([120, 175, 205.]), c)
    im = Image.fromarray(np.clip(c*(.35+.95*shade(z, r*f)[..., None]), 0, 255).astype("u1"))
    if im.width < 1100: im = im.resize((im.width*2, im.height*2), Image.NEAREST)
    im.save(f"{PREV}/terrain_{name}.png"); print(name, im.size, z.min(), z.max())
if __name__ == "__main__": render(sys.argv[1], *map(float, sys.argv[2:6]), *sys.argv[6:7])
