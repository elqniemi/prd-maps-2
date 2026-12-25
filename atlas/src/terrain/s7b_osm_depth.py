"""River depths documented in OSM (depth=* on waterway lines, m) -> data/raw/terrain/osm_river_depth.npy (0 = none)."""
from grid import *
import json, shapely
from rasterio.features import rasterize
from scipy import ndimage as nd
W, H, T = grid(30); sh = []
for f in json.load(open(sys.argv[1]))["features"]:
    p = f["properties"]
    if f["geometry"]["type"] == "LineString" and p.get("waterway") == "river" and "depth" in p:
        c = np.array(f["geometry"]["coordinates"]); x, y = ll2xy(c[:, 0], c[:, 1]); sh.append((shapely.linestrings(np.column_stack([x, y])), float(p["depth"])))
a = rasterize(sh, out_shape=(H, W), transform=T, dtype="f4", all_touched=True); d, i = nd.distance_transform_edt(a == 0, return_indices=True)
o = np.where(d*30 < 900, a[i[0], i[1]], 0); kind = read(RAW+"/waterkind_10.tif")[1::3, 1::3]; o[kind != 2] = 0
o = np.where(o > 0, o, 0).astype("f4"); np.save(RAW+"/osm_river_depth.npy", o); print(len(sh), "lines", (o > 0).sum()*9e-4, "km2")
