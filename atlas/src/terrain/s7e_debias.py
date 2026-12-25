"""Learned bias of the GLO-30 surface model over bare ground (buildings, trees, decks), trained on the 5 m Hong Kong ground (docs/terrain.md)."""
from s8_dem import *
import pickle
NM = ["ch.7", "ch3", "fb1", "fb3", "fb8", "v1", "v2.5", "v6", "bu", "dk", "c-e1", "c-e2", "op3", "op5", "op9", "op17", "c-g1", "c-g3", "c-g8", "rel", "slope", "std"]
def features(r0, r1, c0=0, c1=W):
    s = np.s_[r0:r1, c0:c1]; ld = lambda n: np.array(np.load(RAW+n, mmap_mode="r")[s]); c = np.array(copm()[s]); fw = ld("/fwater30.npy") > 60; fb = ld("/fbld30.npy").astype("f4")/200; dk = ld("/fdeck30.npy").astype("f4")/200; bu = ld("/fbuilt30.npy").astype("f4")/200; ch = ld("/chm30.npy").astype("f4"); v = ld("/vol30.npy").astype("f4")
    f = np.maximum(fb, dk); w = np.where(fw, .6, np.clip(1.02-2.6*G(f, 1.), .03, 1)).astype("f4"); c1_ = c-.6*G(ch, .7); lo = nd.grey_opening(c1_, 5); e1 = als(c1_, w, 6, .04, 8, nconv(np.minimum(c1_, lo+2), w, 6)[0]); rel = G(nd.maximum_filter(e1, 17)-nd.minimum_filter(e1, 17), 4); e2 = als(np.minimum(c1_, e1+3+.35*rel), w, 2.5, .06, 6, e1)
    gy, gx = np.gradient(G(e2, 1.5), 30); m = G(c, 2)
    F = [G(ch, .7), G(ch, 3), G(fb, 1), G(fb, 3), G(fb, 8), G(v, 1), G(v, 2.5), G(v, 6), G(bu, 1), G(dk, .7), c-e1, c-e2]+[c-nd.grey_opening(c, k) for k in (3, 5, 9, 17)]+[c-G(c, 1), c-G(c, 3), c-G(c, 8), rel, np.hypot(gx, gy), np.sqrt(np.maximum(G(c*c, 2)-m*m, 0))]
    return np.stack(F, -1).astype("f4"), c, fw, dict(rel=rel, e1=e1, e2=e2, f=f, v=v)
def bias(r0, r1, m, c0=0, c1=W):
    F, c, fw, X = features(r0, r1, c0, c1); k = ~fw | (c > .5); y = np.zeros(c.shape, "f4"); y[k] = m.predict(F[k]); return y
def shape(c, y, ch, fb, dk, v, fw):
    """Surface model and learned bias -> bare ground. The bias can never exceed what canopy, roofs and decks in and beside the cell can add, so small wooded hills inside cities survive; treeless bumps are taken as buildings missing from the footprints."""
    f = np.maximum(fb, dk*(~fw)).astype("f4"); cap = 2.5+1.2*G(ch, .7)+2.2*nd.maximum_filter(G(v, .5), 3)+12*(nd.maximum_filter(dk, 3) > .02)+8*(nd.maximum_filter(fb, 3) > .05); tree = ss(G(ch, 1.), 1., 2.5); cap += 60*(1-tree); y = np.minimum(y, cap)
    bs = G(y, 1.); z = c-bs; w = np.where(fw, .05, np.clip(1.05-1.6*G(f, 1.), .12, 1)).astype("f4"); fb3 = G(f, 3); med = nd.median_filter(z, 5)
    bare = tree*nd.minimum_filter(np.where(fw, 0, np.clip(1-6*G(f, .8), 0, 1)), 2); hill = G(nd.maximum_filter(np.where((bare > .3) & (z-nconv(z, w, 8)[0] > 5), 1., 0), 5).astype("f4"), 1.5); hill = ss(hill, .1, .6)      # unbuilt ground clearly above the district
    q = nd.percentile_filter(med[::3, ::3], 90, 7)-nd.percentile_filter(med[::3, ::3], 10, 7); rel = nd.map_coordinates(G(q, 1.5), np.meshgrid(np.arange(c.shape[0])/3, np.arange(c.shape[1])/3, indexing="ij"), order=1, mode="nearest")
    urb = ss(fb3, .02, .12)*(1-ss(rel, 30, 80))*(1-hill); flat = (1-ss(rel, 8, 28))*(1-hill); zc = np.where(urb > 0, med+np.clip(z-med, -1.5, 1.), z); s2 = nconv(zc, w, 2.)[0]; z = z*(1-urb)+s2*urb               # streets and blocks
    sm = nconv(z, np.where(fw, .02, 1).astype("f4"), 1.6)[0]; d = z-sm; f2 = flat*(1-urb); z = z*(1-f2)+f2*(sm+np.sign(d)*np.clip(np.abs(d)-1.2, 0, None)*.6)                              # speckle on open plains
    s, k = settle(z.astype("f4"), f, fw, a=7, b=20); z = z*hill+s*(1-hill); t = ss(fb3, .06, .2)*(1-hill); return (z*(1-t)+t*np.where(z < 1.8, 1.8+(z-1.8)*.25, z)).astype("f4"), f       # built-up ground below 1.8 m is a pit or a radar shadow
def up4(a, h, w):
    y, x = (np.arange(h)+.5)/4-.5, (np.arange(w)+.5)/4-.5; return nd.map_coordinates(a, np.meshgrid(y, x, indexing="ij"), order=1, mode="nearest").astype("f4")
def settle(z, f, wat, s1=8, s2=3, lim=1.2, a=5, b=14, soft=.15):
    """Flat city districts: pull single tower blocks onto the level of the district (robust ~250 m and ~90 m means that trust open cells most)."""
    h, w = z.shape; H4, W4 = h//4, w//4; q = np.where(wat, np.nan, z)[:H4*4, :W4*4].reshape(H4, 4, W4, 4).transpose(0, 2, 1, 3).reshape(H4, W4, 16)
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter("ignore"); q = np.nanmedian(q, -1)
    ok = np.isfinite(q); q = fill(np.where(ok, q, 0).astype("f4"), ok, (1, 2, 5, 15, 40)); spread = G(nd.percentile_filter(q, 80, 9)-nd.percentile_filter(q, 20, 9), 2); sp = up4(spread, h, w); flat = 1-ss(sp, a, b)
    fb = G(f, 3); town = ss(fb, .03, .12); wt = np.where(wat, 0, np.clip(1.05-1.8*G(f, .8), .05, 1)).astype("f4"); lv = nconv(z, wt, s1)[0]
    for _ in range(5): r = z-lv; lv = nconv(z, wt/(1+(np.where(r > 0, r/1.5, r/3))**2).astype("f4"), s1)[0]
    l2 = lv+np.clip(z-lv, -2.5, 2.5)*1; r = z-lv; l2 = nconv(lv+np.clip(r, -3, 3), wt/(1+(r/2.5)**2).astype("f4"), s2)[0]; d = z-l2; out = l2+np.clip(d, -lim, lim)+soft*(d-np.clip(d, -lim, lim)); k = flat*town
    return (z*(1-k)+out*k).astype("f4"), k
