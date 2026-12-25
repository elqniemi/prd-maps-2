"""Quick-looks of land cover, canopy and natural colour. usage: quick.py lc|alb|canopy name x0 y0 x1 y1"""
from grid import *
from PIL import Image
LC = np.array([(0, 0, 0), (70, 130, 180), (55, 110, 60), (165, 190, 110), (215, 200, 120), (95, 165, 190), (175, 165, 160), (205, 185, 150), (70, 140, 115), (150, 145, 120)], "u1")
def run(k, name, x0, y0, x1, y1, px=1600):
    with rasterio.open(DER+"/"+dict(lc="landcover_10.tif", alb="albedo_10.tif", canopy="canopy_4.tif")[k]) as d:
        r = d.res[0]; w = rasterio.windows.Window((x0-X0)/r, (Y1-y1)/r, (x1-x0)/r, (y1-y0)/r); f = max(1, (x1-x0)/r/px); s = (int((y1-y0)/r/f), int((x1-x0)/r/f)); a = d.read(window=w, out_shape=(d.count, *s), resampling=rasterio.enums.Resampling.nearest if k == "lc" else rasterio.enums.Resampling.average)
    im = Image.fromarray(LC[a[0]] if k == "lc" else np.moveaxis(a[:3], 0, -1).astype("u1") if k == "alb" else np.clip(a[0].astype("f4")*9, 0, 255).astype("u1"))
    if im.width < 900: im = im.resize((im.width*2, im.height*2), Image.NEAREST)
    im.save(f"{PREV}/terrain_{name}.png"); print(name, im.size)
if __name__ == "__main__": run(sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]))
