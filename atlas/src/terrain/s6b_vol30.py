"""Mean built height per 30 m cell (building volume / cell area, m) from the footprint layer -> data/raw/terrain/vol30.npy (f2)."""
from grid import *
W, H, T = grid(30); B = np.load(DER+"/bld_items.npy", mmap_mode="r"); v = np.zeros(H*W, "f4")
for s in range(0, len(B), 400000):
    b = B[s:s+400000]; x0, x1, y0, y1, h, h0 = (np.array(b[k], "f4") for k in ("x0", "x1", "y0", "y1", "h", "h0")); V = (x1-x0)*(y1-y0)*.7*np.clip(h-h0, 0, 350)/900; n = np.clip(np.ceil(np.maximum(x1-x0, y1-y0)/20), 1, 8).astype(int)
    for m in np.unique(n):
        k = n == m
        for i in range(m):
            for j in range(m):
                X = x0[k]+(x1[k]-x0[k])*(i+.5)/m; Y = y0[k]+(y1[k]-y0[k])*(j+.5)/m; c = ((X-X0)/30).astype(int); r = ((Y1-Y)/30).astype(int); o = (c >= 0) & (c < W) & (r >= 0) & (r < H); np.add.at(v, r[o]*W+c[o], V[k][o]/(m*m))
np.save(RAW+"/vol30.npy", v.reshape(H, W).astype("f2")); print("max", v.max())
