"""LED screens on the buildings of a plate, night editions only. Place and size: signs.npy (kind 3, position from the official signboard register). The picture on them is an abstract colour field."""
import numpy as np
from dress import *
P = '/home/user/prd-atlas/data/derived/signs.npy'
PAL = [((.10, .22, .95), (.10, .85, .95), (.95, .95, 1.)), ((.95, .16, .30), (1., .55, .14), (1., .92, .62)), ((.38, .10, .85), (.95, .20, .62), (1., .78, .85)), ((.02, .45, .42), (.30, .90, .45), (.90, 1., .80))]
# screens that the official photo model shows and the register does not: easting, northing (PRDTM), height of the middle above ground, normal, width, height, name
SEEN = [(49888.85, -68549.7, 19.75, .044, -.999, 27.0, 20.8, 'SOGO Causeway Bay')]
def add(M, S, I, face=.45, power=1.9):
    """one emissive panel per screen on a building that is drawn at that height -> number of screens"""
    if not I: return 0
    s = np.load(P, mmap_mode='r'); by = {int(q[0]): q for q in I}; xy = np.array([q[7].bounds for q in I]); lo = xy[:, :2].min(0)+(S['ox'], S['oy'])-5; hi = xy[:, 2:].max(0)+(S['ox'], S['oy'])+5
    m = np.flatnonzero((np.asarray(s['kind']) == 3) & (np.asarray(s['x']) > lo[0]) & (np.asarray(s['x']) < hi[0]) & (np.asarray(s['y']) > lo[1]) & (np.asarray(s['y']) < hi[1])); n = 0
    J = [(int(i), *(float(s[i][k]) for k in ('x', 'y', 'z', 'nx', 'ny', 'w', 'h')), int(s[i]['bld'])) for i in m]; X_ = []
    for k, v in enumerate(SEEN):
        t = next((t for t in I if t[7].distance(Point(v[0]-S['ox'], v[1]-S['oy'])) < 2.5), None)
        if t is not None and t[5] > v[2]: X_.append((v[0], v[1], v[5], v[3], v[4])); J.append((-1-k, v[0], v[1], t[3]+v[2], *v[3:7], int(t[0])))
    J = [k for k in J if k[0] < 0 or not any(np.hypot(k[1]-a, k[2]-b) < (e+k[6])/2 and k[4]*c_+k[5]*d_ > .9 for a, b, e, c_, d_ in X_)]
    for i, x_, y_, z, nx, ny, w, h, bl in sorted(J, key=lambda k: -k[6]*k[7]):
        q = by.get(bl); c = np.array([x_-S['ox'], y_-S['oy']])
        if w*h < 12: continue
        n_ = [t for t in I if t[7].distance(Point(c)) < 2.5 and z+h/2 < t[3]+t[5]]; q = q if q is not None and any(t is q for t in n_) else n_[0] if n_ else None      # the wall behind it may belong to a tower above the base
        if q is None: continue
        zg, zm = float(q[3]), z-float(q[3])                            # houses stand unstretched on the stretched ground
        d = np.array([nx, ny]); d = d/max(np.linalg.norm(d), 1e-6); t = np.array([-d[1], d[0]]); wall = unary_union([t[1] for t in n_]); on = [k for k in np.linspace(-.5, .5, 41) if wall.distance(Point(c+t*w*k)) < 1.5]       # only as wide as the wall that is drawn
        if len(on) < 6: continue
        c, w = c+t*w*(on[0]+on[-1])/2, w*(on[-1]-on[0]); c = c+d*face; obox(M, c-d*.16, t, w+.3, .30, zg, zm-h/2-.15, zm+h/2+.15, hx('#202326'), mat=METAL)
        cell = max(.20, (w*h/9000)**.5)
        a, b = max(4, int(round(w/cell))), max(3, int(round(h/cell))); u, v = np.meshgrid(np.arange(a), np.arange(b)); u, v = u.ravel(), v.ravel(); X = [c+t*w*(k/a-.5) for k in range(a+1)]; X = np.array(X)+d*.02
        V = np.stack([np.c_[X[u+k], np.full(len(u), zg), zm+h*((v+l)/b-.5)] for k, l in ((0, 0), (1, 0), (1, 1), (0, 1))], 1); j = np.arange(len(u))*4; F = np.concatenate([np.c_[j, j+1, j+2], np.c_[j, j+2, j+3]], 1).reshape(-1, 3)
        g = np.random.default_rng(abs(int(i))); A, B, C = [np.array(k) for k in PAL[int(g.integers(4))]]; x, y = u/a*w/max(h, 4.), v/b; r = g.uniform(0, 6, 5)
        f = .5+.5*np.sin(1.6*x+1.9*np.sin(2.2*y+r[0])+r[1]); K = A*(1-f[:, None])+B*f[:, None]; K = K*(.35+.65*(.5+.5*np.sin(3.1*x-2.4*y+r[2])))[:, None]                                   # colour fields, a bright band and a few discs
        for q_ in range(3): e = np.exp(-((y-.5-.34*np.sin((.9+.4*q_)*x+r[2+q_]))/(.05+.03*q_))**2)[:, None]; K = K*(1-.8*e)+C*.8*e*(1. if q_ == 0 else .6)
        for q_ in range(max(1, int(w/max(h, 4.)))): cx, cy, r_ = g.uniform(0, w/max(h, 4.)), g.uniform(.25, .75), g.uniform(.14, .30); e = ((x-cx)**2+(y-cy)**2 < r_**2)[:, None]; K = np.where(e, C*.9 if q_ % 2 else B*1.1, K)
        K = np.repeat(K*power*min(1., 110/(w*h))**.28, 2, 0)      # a very large screen is run darker
        M.add(V.reshape(-1, 4), F, np.repeat(np.array([hx('#26282B')]), len(F), 0), nt=K, fl=NOLINE, mat=LIGHT); n += 1
    return n
