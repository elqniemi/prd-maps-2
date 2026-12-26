"""Sentinel-2 L3 quarterly cloudless mosaics (Copernicus S2MSI_L3__MCQ, anonymous copy on Source Cooperative) -> strips in PRDTM."""
from grid import *
from rasterio.vrt import WarpedVRT
from rasterio.warp import Resampling, transform_bounds
from rasterio.windows import Window
B = "/vsicurl/https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/tge-labs/sentinel-2-quarterly-cloudless-mosaics/"
TILES = ["49Q"+a+b for a in "FGH" for b in "EFG"]+["50Q"+a+b for a in "KL" for b in "KLM"]+["49QFD", "49QGD", "49QHD", "50QKJ"]      # the last four lie south of y -130000: edge strips only
CRS = rasterio.CRS.from_proj4(PRDTM)
class Quarter:
    """All bands of one quarter; read(window) -> f4 [4,h,w] reflectance*1e4, NaN outside. Overlaps feathered by distance to the tile edge."""
    def __init__(s, q, res=10, bands=("B04", "B03", "B02", "B08"), ovr=None):
        s.res, s.b, s.t = res, bands, []; w, h, t = grid(res)
        for n in TILES:
            try:
                k = {} if ovr is None else dict(OVERVIEW_LEVEL=ovr)
                src = [rasterio.open(f"{B}{q}/{n}_0_0/{b}.tif", **k) for b in bands]
            except rasterio.errors.RasterioIOError as e: print("missing", q, n, str(e)[:60]); continue
            b = transform_bounds(src[0].crs, CRS, *src[0].bounds, densify_pts=41)
            if b[2] < X0 or b[0] > X1 or b[3] < Y0 or b[1] > Y1: continue
            v = [WarpedVRT(d, crs=CRS, transform=t, width=w, height=h, resampling=Resampling.cubic if ovr is None else Resampling.bilinear,
                           src_nodata=-32768, nodata=-32768, warp_mem_limit=128) for d in src]
            s.t.append((n, v, b, src[0].crs, src[0].bounds))
    def read(s, r0, r1, c0, c1):
        from pyproj import Transformer
        res = s.res; H, W = r1-r0, c1-c0; acc = np.zeros((len(s.b), H, W), "f4"); ws = np.zeros((H, W), "f4")
        bx = (X0+c0*res, Y1-r1*res, X0+c1*res, Y1-r0*res)
        for n, v, b, crs, sb in s.t:
            if b[2] < bx[0] or b[0] > bx[2] or b[3] < bx[1] or b[1] > bx[3]: continue
            i0, i1 = max(c0, int((b[0]-X0)/res)), min(c1, int((b[2]-X0)/res)+1); j0, j1 = max(r0, int((Y1-b[3])/res)), min(r1, int((Y1-b[1])/res)+1)
            if i1-i0 < 2 or j1-j0 < 2: continue
            a = np.stack([x.read(1, window=Window(i0, j0, i1-i0, j1-j0)) for x in v]).astype("f4"); ok = (a > -30000).all(0)
            # feather weight from native tile coordinates (coarse grid, bilinear)
            gx = np.linspace(X0+(i0+.5)*res, X0+(i1-.5)*res, 24); gy = np.linspace(Y1-(j0+.5)*res, Y1-(j1-.5)*res, 24)
            X, Y = np.meshgrid(gx, gy); e, no = Transformer.from_crs(PRDTM, crs, always_xy=True).transform(X, Y)
            d = np.minimum.reduce([e-sb.left, sb.right-e, no-sb.bottom, sb.top-no])
            from scipy.ndimage import map_coordinates
            jj, ii = np.meshgrid(np.linspace(0, 23, j1-j0), np.linspace(0, 23, i1-i0), indexing="ij")
            wt = np.clip(map_coordinates(d.astype("f4"), [jj, ii], order=1)/8000, 1e-3, 1).astype("f4")*ok
            sl = np.s_[j0-r0:j1-r0, i0-c0:i1-c0]
            acc[(slice(None),)+sl] += np.where(ok, a, 0)*wt; ws[sl] += wt
        with np.errstate(all="ignore"): return np.where(ws > 0, acc/ws, np.nan)
def tone(rgb):
    """surface reflectance (0..1, linear RGB) -> u8 sRGB-like, natural contrast, soft shoulder."""
    x = np.clip(rgb-.008, 0, None)*3.1; x = x*(1+x/4.5)/(1+x)          # soft shoulder
    y = np.clip(x*1.42, 0, 1)
    y = np.where(y < .0031308, 12.92*y, 1.055*np.power(np.maximum(y, 1e-6), 1/2.4)-.055)
    return y
