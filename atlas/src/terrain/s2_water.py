"""Vector water (Overture = OSM + refinements) -> data/raw/terrain/waterkind_10.tif (0 land 1 sea 2 river/canal 3 lake/reservoir/other 4 pond) and land_mask_10.tif."""
from grid import *
import pyarrow.parquet as pq, shapely
from rasterio.features import rasterize
SRC = os.environ.get("ATLAS_WATER", RAW+"/ov_water.parquet")
KIND = {"ocean": 1, "river": 2, "canal": 2, "stream": 2, "lake": 3, "reservoir": 3, "water": 3, "human_made": 4, "pond": 4}
def load():
    t = pq.read_table(SRC, columns=["subtype", "class", "geometry"])
    st, cl = t["subtype"].to_pylist(), t["class"].to_pylist(); ge = t["geometry"].combine_chunks()
    ge = (ge.storage if hasattr(ge, "storage") else ge).to_pylist()
    I = [i for i in range(len(st)) if st[i] in KIND and cl[i] != "swimming_pool"]
    g = shapely.from_wkb([ge[i] for i in I]); k = np.array([KIND[st[i]] for i in I])
    ok = np.isin(shapely.get_type_id(g), (3, 6)); g, k = g[ok], k[ok]
    g = shapely.transform(g, lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1])))
    return g, k
def breakwaters():
    """Mapped breakwaters and groynes (OSM); lines get the usual 10 m width."""
    import json; from shapely.geometry import shape
    o = []
    for f in json.load(open(RAW+"/breakwaters.geojson"))["features"]:
        if f["properties"].get("man_made") not in ("breakwater", "groyne"): continue
        q = shapely.transform(shape(f["geometry"]), lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1]))); ty = q.geom_type
        if ty == "LineString" and not q.is_closed: q = q.buffer(5, cap_style="flat")
        if q.geom_type in ("Polygon", "MultiPolygon"): o.append(q)
    return shapely.get_parts(shapely.union_all(o))
def open_sea():
    """Mapped land that Sentinel-2 shows as open sea in Q4 2023, 2024 and 2025 (checked one by one, see docs/terrain.md)."""
    import json; from shapely.geometry import shape
    return np.array([shapely.transform(shape(f["geometry"]), lambda p: np.column_stack(ll2xy(p[:, 0], p[:, 1]))) for f in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sea_corrections.geojson")))["features"]])
def patch():
    """Breakwaters -> land and open_sea() -> sea in the masks, and the shoreline as vectors: data/derived/water_poly.parquet (kind as in the mask; 0 = breakwater, cut it out of the water)."""
    import pyarrow as pa
    b = breakwaters(); w, h, t = grid(10); m = rasterize(((q, 1) for q in b), out_shape=(h, w), transform=t, dtype="u1") > 0; k = read(RAW+"/waterkind_10.tif"); print("breakwaters", len(b), "cells", (m & (k > 0)).sum()); k[m] = 0; e = open_sea(); m = (rasterize(((q, 1) for q in e), out_shape=(h, w), transform=t, dtype="u1") > 0) & (k == 0) & ~m; print("open sea cells", m.sum()); k[m] = 1
    write(RAW+"/waterkind_10.tif", k, 10); write(DER+"/land_mask_10.tif", (k == 0).astype("u1"), 10, tags={"legend": "1 land, 0 water"}); del k, m
    g, kd = load(); g = np.r_[g, e, b]; kd = np.r_[kd, np.ones(len(e), int), np.zeros(len(b), int)]; bb = shapely.bounds(g).astype("f4")
    pq.write_table(pa.table({"kind": kd.astype("u1"), "x0": bb[:, 0], "y0": bb[:, 1], "x1": bb[:, 2], "y1": bb[:, 3], "geometry": shapely.to_wkb(shapely.set_precision(g, .1, mode="pointwise")).tolist()}), DER+"/water_poly.parquet", compression="zstd")
if __name__ == "__main__" and sys.argv[1:] == ["patch"]: patch(); raise SystemExit
if __name__ == "__main__":
    g, k = load(); a = shapely.area(g)/1e6
    for i in range(1, 5): print("kind", i, (k == i).sum(), "polys", round(a[k == i].sum()), "km2")
    w, h, t = grid(10); out = np.zeros((h, w), "u1")
    o = np.lexsort((-a, -k))      # ponds first, sea last => sea/river win; bigger first inside a kind
    out = rasterize(((g[i], int(k[i])) for i in o if a[i] > 5e-5), out=out, transform=t)
    write(RAW+"/waterkind_10.tif", out, 10); write(DER+"/land_mask_10.tif", (out == 0).astype("u1"), 10, tags={"legend": "1 land, 0 water"})
    print("land km2", (out == 0).sum()*1e-4)
