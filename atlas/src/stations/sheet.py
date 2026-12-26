"""contact sheets of the in-map cut-aways from the atlas camera (12/55), true scale per tile width. usage: sheet.py out.jpg cols tile_px slug,slug,… | hk | osm"""
import sys, os, json, glob, numpy as np, shapely
A = '/home/user/prd-atlas'; sys.path[:0] = [__file__.rsplit('/', 1)[0], A+'/src/common']
import view as vw
from mesh import *; from ground import dem
from shapely.geometry import shape
from PIL import Image, ImageDraw, ImageFont
D_ = os.environ.get('STN_DATA', A+'/data/stations/')+'mesh/'
def poly(P): return unary_union([Polygon(p[0], p[1:]).buffer(0) for p in P]) if P else Polygon()
def tile(s, w):
    d = np.load(D_+s+'.npz'); j = json.load(open(D_+s+'_cut.json')); o = d['o']; M = Mesh(); v = d['v'].astype(float); mm = np.array([MATTE, GLASS, METAL, LIGHT, 0, LEAF], np.uint8)[np.minimum(d['m'], 5)]; P0 = np.c_[v[:, :2], v[:, 2], np.zeros(len(v))]; g = d['part'] == 13; M.add(P0, d['f'][~g].astype(np.int64), d['c'][~g].astype(float), mat=mm[~g], fl=NOLINE, nt=d['e'][~g].astype(np.float32))
    if g.any(): V = vw.View(12, 55, 1.); k = float(v[:, 2].max()-v[:, 2].min())+30; M.add(P0+np.r_[-V.fh[:2]*k/np.tan(np.radians(55)), k, 0], d['f'][g].astype(np.int64), d['c'][g].astype(float), fl=NOLINE|NOSHADOW, alpha=.55)      # ghost passages, moved along the view ray
    lip = shapely.affinity.translate(poly(j['lip']), -o[0], -o[1])
    # ground around the cut, 5 m grid, so that a floating or buried edge is visible
    x0, y0 = v[:, :2].min(0)-25; x1, y1 = v[:, :2].max(0)+25; c = 5.; X, Y = np.meshgrid(np.arange(x0, x1, c), np.arange(y0, y1, c)); Z = dem(A+f"/data/derived/{j['ground_ref']}.tif", X.ravel()+o[0], Y.ravel()+o[1]).reshape(X.shape); Z = np.nan_to_num(Z, nan=0.)
    for g in j.get('grade', []):
        p = shapely.affinity.translate(poly(g['poly']), -o[0], -o[1]); r = shapely.distance(p, shapely.points(X, Y)); k = np.clip(1-r/max(g['feather'], 1e-3), 0, 1); k = k*k*(3-2*k); Z = Z*(1-k)+np.minimum(Z, g['z'])*k
    n, m = X.shape; i = np.arange((n-1)*m).reshape(n-1, m)[:, :-1].ravel(); f = np.r_[np.c_[i, i+1, i+m+1], np.c_[i, i+m+1, i+m]]; P = np.c_[X.ravel(), Y.ravel()]; q = P[f].mean(1); near = shapely.dwithin(lip.boundary, shapely.points(q), 4.5) if not lip.is_empty else np.zeros(len(q), bool); keep = ~shapely.contains_xy(lip, q[:, 0], q[:, 1]) & ~near; G = np.c_[P, Z.ravel(), np.zeros(X.size)]; M.add(G, f[keep], hx('#B4B8B0'), fl=NOLINE)
    for t in f[near]:
        for p in polys(Polygon(P[t]).difference(lip)):
            for a in shapely.constrained_delaunay_triangles(p).geoms: a = np.array(a.exterior.coords[:3]); u, r = a[1]-a[0], a[2]-a[0]; a = a if u[0]*r[1]-u[1]*r[0] > 0 else a[::-1]; e = np.linalg.solve(np.c_[P[t], np.ones(3)], Z.ravel()[t]); M.add(np.c_[a, a@e[:2]+e[2], np.zeros(3)], [[0, 1, 2]], hx('#B4B8B0'), fl=NOLINE)
    R, im = vw.render(M, vw.View(12, 55, 1.), w, threads=1, margin=.01); b = Image.new('RGB', im.size, (255, 255, 255)); b.paste(im, (0, 0), im); return b, R['px']*w
if __name__ == '__main__':
    out, cols, w, sel = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; L = sorted(os.path.basename(p)[:-9] for p in glob.glob(D_+'*_cut.json')); ref = {s: json.load(open(D_+s+'_cut.json'))['ground_ref'] for s in L}; L = [s for s in L if (ref[s] == 'dem_hk5') == (sel == 'hk')] if sel in ('hk', 'osm') else sel.split(','); T = []; F = ImageFont.truetype(sorted(glob.glob(A+'/data/raw/stations/fonts/*HK*'))[0], max(13, w//26))
    for s in L:
        try: im, wm = tile(s, w); ImageDraw.Draw(im).text((5, 2), f'{s}  {wm:.0f} m', (20, 20, 20), F); T.append(im); print(s, flush=True)
        except Exception as e: print('FAIL', s, repr(e), flush=True)
    R = [T[i:i+cols] for i in range(0, len(T), cols)]; H = [max(t.height for t in r) for r in R]; S = Image.new('RGB', (w*cols, sum(H)), (255, 255, 255)); y = 0
    for r, h in zip(R, H): [S.paste(t, (i*w, y)) for i, t in enumerate(r)]; y += h
    S.save(out, quality=88); print(S.size)
