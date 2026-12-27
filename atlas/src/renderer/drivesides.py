"""drivesides.py [SNAP_DERIVED]  mainland roads along the Macau border that carry the driving side of Macau.

The side comes from a border outline that runs a few metres into the coast road at Gongbei, a ring road in the
Zhuhai port of the Hong Kong-Zhuhai-Macao bridge and the road beside the campus in Hengqin. A stretch that goes on
straight into right-driving road at BOTH ends is mainland; a real crossing has that at one end only. Loops that turn back are left alone; short
links between such stretches follow them. Changes `drive_left` in the frozen copy ln_attr.npy only (called by snapshot.py); a second run changes nothing."""
import sys, os
import numpy as np
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common'))
import proj
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
D = (sys.argv[1] if len(sys.argv) > 1 and sys.argv[1][0] != '-' else R + '/data/tmp_renderer/snap/derived').rstrip('/') + '/'
LONG = 4000.0   # m, longest stretch looked at


def main():
    it = np.load(D + 'ln_items.npy', mmap_mode='r'); at = np.load(D + 'ln_attr.npy'); vv = np.load(D + 'ln_verts.npy', mmap_mode='r')
    (x0, y0), (x1, y1) = proj.ll2xy(113.50, 22.08), proj.ll2xy(113.63, 22.25)
    x = (np.asarray(it['x0'], float) + it['x1']) / 2; y = (np.asarray(it['y0'], float) + it['y1']) / 2
    K = np.nonzero(np.isin(it['cls'], list(range(1, 8)) + [14, 15, 16, 17]) & (x > x0) & (x < x1) & (y > y0) & (y < y1))[0]
    left = {int(k): bool(at['drive_left'][k]) for k in K}; ends = {}; node = defaultdict(list)
    for k in left:
        p = np.asarray(vv[it['v0'][k]:it['v0'][k] + it['nv'][k]], float)[:, :2]
        if len(p) < 2: continue
        L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = lambda d: np.array([np.interp(d, L, p[:, 0]), np.interp(d, L, p[:, 1])])
        a, b = q(min(25, L[-1])) - p[0], q(max(0, L[-1] - 25)) - p[-1]      # directions into the road from its ends
        ends[k] = [(p[0], a / max(np.hypot(*a), 1e-6)), (p[-1], b / max(np.hypot(*b), 1e-6)), L[-1]]
        for e in (0, 1): node[tuple(np.round(ends[k][e][0] * 2).astype(int))].append((k, e))
    def on(k, e):
        """roads that go on straight (within 30 degrees) at end e of road k"""
        p, d = ends[k][e]; n = np.round(p * 2).astype(int); o = []
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for m, f in node.get((n[0] + i, n[1] + j), ()):
                    if m != k and float(ends[m][f][1] @ d) < -.866: o.append((float(ends[m][f][1] @ d), m, f))
        return sorted(o)
    def reach(k, e):
        """does the stretch meet right-driving road beyond end e? returns the roads on the way, or None"""
        s, way = 0.0, []
        while s < LONG:
            o = on(k, e)
            if not o: return None
            if any(not left[m] for _, m, _ in o): return way, ends[k][e][0]
            _, k, f = o[0]
            if k in way: return None
            way.append(k); s += ends[k][2]; e = 1 - f
        return None
    hit = set()
    for k in ends:
        if not left[k]: continue
        a, b = reach(k, 0), reach(k, 1)
        if a is None or b is None: continue
        c = {k, *a[0], *b[0]}; s = sum(ends[m][2] for m in c)
        if s < LONG and np.hypot(*(a[1] - b[1])) > .9 * s: hit |= c     # a loop through a port turns back, a road goes on
    key = lambda q: tuple(np.round(q * 2).astype(int)); main_ = {n for n, l in node.items() if any(m in hit or not left[m] for m, _ in l)}
    hit |= {k for k in ends if left[k] and k not in hit and ends[k][2] < 150 and all(key(ends[k][e][0]) in main_ for e in (0, 1)) and any(m in hit for e in (0, 1) for m, _ in node[key(ends[k][e][0])])}   # short links beside it
    print('drive_left: %d roads near Macau, %d mainland stretches set right, %.1f km' % (sum(left.values()), len(hit), sum(ends[k][2] for k in hit) / 1000), sorted(hit))
    if hit and '--dry' not in sys.argv:
        at['drive_left'][sorted(hit)] = 0; np.save(D + 'ln_attr.tmp.npy', at); os.replace(D + 'ln_attr.tmp.npy', D + 'ln_attr.npy')
    return hit


if __name__ == '__main__': main()
