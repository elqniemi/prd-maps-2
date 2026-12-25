"""numpy/numba orthographic preview with z-buffer + sun shadow map. python preview.py slug [slug…] -> out/preview/<name>.png contact sheet"""
import sys, os, numpy as np, numba as nb
from PIL import Image, ImageDraw, ImageFont
A = "/home/user/prd-atlas"
@nb.njit(cache=True, fastmath=True)
def rast(P, W, H, zb, ib):
    for t in range(P.shape[0]):
        x0, y0, z0, x1, y1, z1, x2, y2, z2 = P[t, 0, 0], P[t, 0, 1], P[t, 0, 2], P[t, 1, 0], P[t, 1, 1], P[t, 1, 2], P[t, 2, 0], P[t, 2, 1], P[t, 2, 2]
        d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d) < 1e-9: continue
        xa, xb = max(0, int(np.ceil(min(x0, x1, x2)-.5))), min(W-1, int(np.floor(max(x0, x1, x2)-.5))); ya, yb = max(0, int(np.ceil(min(y0, y1, y2)-.5))), min(H-1, int(np.floor(max(y0, y1, y2)-.5)))
        for y in range(ya, yb+1):
            py = y+.5
            for x in range(xa, xb+1):
                px = x+.5; a = ((x1-px)*(y2-py)-(x2-px)*(y1-py))/d; b = ((x2-px)*(y0-py)-(x0-px)*(y2-py))/d; c = 1-a-b
                if a >= -1e-6 and b >= -1e-6 and c >= -1e-6:
                    z = a*z0+b*z1+c*z2
                    if z > zb[y, x]: zb[y, x] = z; ib[y, x] = t
def basis(h, p):
    h, p = np.radians(h), np.radians(p); r = np.array([np.cos(h), -np.sin(h), 0]); f = np.array([np.sin(h), np.cos(h), 0]); u = f*np.sin(p)+np.array([0, 0, np.cos(p)]); d = -f*np.cos(p)+np.array([0, 0, np.sin(p)]); return np.stack([r, u, d])
SUN = np.array([np.sin(np.radians(232))*np.cos(np.radians(42)), np.cos(np.radians(232))*np.cos(np.radians(42)), np.sin(np.radians(42))])
def render(v, f, c, m, h=12, p=55, W=700, H=700, ve=1., ss=2, pad=1.06, cull=True, box=None, bg=(232, 230, 224), ground=True):
    v = np.asarray(v, float)*[1, 1, ve]; c = np.asarray(c, float); m = np.asarray(m)
    if ground:
        lo, hi = v.min(0), v.max(0); e = max(hi[2]*.35, 15); gv = np.array([[lo[0]-e, lo[1]-e, -.05], [hi[0]+e, lo[1]-e, -.05], [hi[0]+e, hi[1]+e, -.05], [lo[0]-e, hi[1]+e, -.05]]); f = np.vstack([f, [[0, 1, 2], [0, 2, 3]]+np.array(len(v))]); v = np.vstack([v, gv]); c = np.vstack([c, [[205, 203, 194]]*2]); m = np.r_[m, 0, 0]
    B = basis(h, p); q = v@B.T; T = q[f]; N = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1)[:, None], 1e-12); front = N@B[2]
    if cull: k = front > 0; T, N, c, m, fz = T[k], N[k], c[k], m[k], f[k]
    nn = len(v)-(4 if ground else 0); b = q[:nn] if box is None else box; lo, hi = b[:, :2].min(0), b[:, :2].max(0); s = min(W*ss/(hi[0]-lo[0]), H*ss/(hi[1]-lo[1]))/pad; o = (lo+hi)/2
    S = T.copy(); S[..., 0] = (T[..., 0]-o[0])*s+W*ss/2; S[..., 1] = H*ss/2-(T[..., 1]-o[1])*s; zb = np.full((H*ss, W*ss), -1e18); ib = np.full((H*ss, W*ss), -1); rast(S, W*ss, H*ss, zb, ib)
    # shadow map
    sz = np.degrees(np.arcsin(SUN[2]))
    L = basis(232+180, sz); ls = v[f]@L.T; l0 = v@L.T; a, bb = l0[:, :2].min(0), l0[:, :2].max(0); sw = 1600; k = sw/max(bb-a); Q = ls.copy(); Q[..., 0] = (ls[..., 0]-a[0])*k; Q[..., 1] = (ls[..., 1]-a[1])*k; zs = np.full((sw, sw), -1e18); rast(Q, sw, sw, zs, np.full((sw, sw), -1))
    im = np.empty((H*ss, W*ss, 3)); im[:] = bg; y, x = np.nonzero(ib >= 0); t = ib[y, x]; pu = np.column_stack([(x+.5-W*ss/2)/s+o[0], (H*ss/2-(y+.5))/s+o[1], zb[y, x]]); w = pu@B; ln = w@L.T
    i, j = np.clip(((ln[:, 1]-a[1])*k).astype(int), 0, sw-1), np.clip(((ln[:, 0]-a[0])*k).astype(int), 0, sw-1); lit = ln[:, 2] > zs[i, j]-2.5/k*1.2-.4
    n = N[t]; sun = np.clip(n@SUN, 0, 1)*lit; amb = .42+.16*n[:, 2]+.06*(n@np.array([-.3, -.9, 0])); col = c[t]*(amb+.68*sun)[:, None]; R = 2*(n@B[2])[:, None]*n-B[2]; g = m[t] == 1; sky = np.clip(R[:, 2], 0, 1)
    col[g] = col[g]*.8+np.array([150, 175, 195])*.32*(.3+.7*sky[g, None]); mt = m[t] == 2; col[mt] = col[mt]*.95+14*sky[mt, None]; li = m[t] == 3; col[li] = c[t][li]
    im[y, x] = col; im = np.clip(im, 0, 255).reshape(H, ss, W, ss, 3).mean((1, 3)); return Image.fromarray(im.astype(np.uint8))
def load(slug): z = np.load(f"{A}/data/models/{slug}.npz"); return z['v'], z['f'], z['c'], z['m']
FT = ImageFont.load_default(15)
def sheet(names, out, cell=None, cols=4, views=((12, 55, 1.6), (330, 14, 1.)), models=None):
    if cell is None: a = models or [load(s) for s in names]; cell = (430, 560) if np.median([np.ptp(q[0][:, 2])/max(np.ptp(q[0][:, :2], axis=0).max(), 1) for q in a]) > .9 else (640, 430)
    n = len(names); w, h = cell; per = max(1, cols//len(views)); rows = (n+per-1)//per; S = Image.new('RGB', (w*per*len(views), (h+20)*rows), 'white'); d = ImageDraw.Draw(S)
    for i, s in enumerate(names):
        a = models[i] if models else load(s)
        for j, (hd, ph, ve) in enumerate(views): S.paste(render(*a, h=hd, p=ph, W=w, H=h, ve=ve), ((i % per*len(views)+j)*w, i//per*(h+20)+20))
        d.text((i % per*len(views)*w+4, i//per*(h+20)+2), f"{s}  {len(a[1])} tri  H={a[0][:, 2].max():.0f} m", fill='black', font=FT)
    S.save(out)
if __name__ == "__main__":
    ns = sys.argv[1:]; sheet(ns, f"{A}/out/preview/{'sz_sheet_' if len(ns) > 1 else ''}{ns[0]}.png")
