"""cutborder.py SHEET [CUTDIR BASEDIR]   Does an opening end at the border of a page tile? For every cut tile whose neighbour has none, the border columns and rows of the cut picture are compared
with those of the base picture: they must be equal, otherwise the neighbour needs a cut tile too. Prints the neighbours that are missing, by day and night."""
import json, os, sys
import numpy as np
from PIL import Image
A = '/home/user/prd-atlas/'; g = sys.argv[1]; C, B = (sys.argv[2:4] + [A+'out/tiles/city/cut', A+'out/tiles/city/base'])[:2] if len(sys.argv) > 3 else (A+'out/tiles/city/cut', A+'out/tiles/city/base'); G = json.load(open(A+'src/carto/products/tiles.json'))['grids'][g]['runs']
al = {(c, r) for r, a, b in G for c in range(a, b+1)}; cut = {t for t in al if os.path.exists(f'{C}/cut_{t[0]}_{t[1]}.jpg')}; bad = {}
im = lambda d, k, t: np.asarray(Image.open(f'{d}/{k}_{t[0]}_{t[1]}.jpg').convert('RGB')).astype(int)
for t in sorted(cut):
    N = [(d, n) for d, n in (('l', (t[0]-1, t[1])), ('r', (t[0]+1, t[1])), ('t', (t[0], t[1]-1)), ('b', (t[0], t[1]+1))) if n in al and n not in cut]
    if not N: continue
    for k, q in (('cut', 'base'), ('cutn', 'basen')):
        a, b = im(C, k, t), im(B, q, t); s = dict(l=np.s_[:, :8], r=np.s_[:, -8:], t=np.s_[:8], b=np.s_[-8:])
        for d, n in N:
            m = np.abs(a[s[d]]-b[s[d]]).max(2) > 40; c = int(m.sum())
            if c > 24: bad.setdefault(n, []).append((k, t, d, c))
print(g, 'cut tiles', len(cut), 'neighbours missing', len(bad)); [print(' ', n, q) for n, q in sorted(bad.items())]
# Seams of the base pictures: jumps along the borders between two tiles, against the same count along the middle lines inside the tiles (house edges make such jumps everywhere).
# NEW=folder: tiles there take the place of the old ones.
O = os.environ.get('NEW'); j = lambda p, q: np.abs(p-q).max(1); E = {}; mid = {'base': [], 'basen': []}; bad = []; two = lambda p, q, h: int(((j(p[1], q[0]) > h) & (j(p[0], p[1]) < 12) & (j(q[0], q[1]) < 12)).sum())
H = dict(base=45, basen=30)
for k in H:
    for t in sorted(al):
        f = next(q for q in ((f'{O}/{k}_{t[0]}_{t[1]}.jpg' if O else ''), f'{B}/{k}_{t[0]}_{t[1]}.jpg') if q and os.path.exists(q)); a = np.asarray(Image.open(f).convert('RGB')).astype(np.int16)
        E[t, k] = dict(l=(a[:, 0].copy(), a[:, 1].copy()), r=(a[:, -2].copy(), a[:, -1].copy()), t=(a[0].copy(), a[1].copy()), b=(a[-2].copy(), a[-1].copy())); m = [a[:, i] for i in range(1022, 1026)]; n = [a[i] for i in range(1022, 1026)]; mid[k] += [two(m[:2], m[2:], H[k]), two(n[:2], n[2:], H[k])]
for (t, k), e in E.items():
    for s, o, n in (('r', 'l', (t[0]+1, t[1])), ('b', 't', (t[0], t[1]+1))):
        if (n, k) in E: bad.append((two(e[s], E[n, k][o], H[k]), k, t, n))
for k in H: q = [b[0] for b in bad if b[1] == k]; print(g, k, 'jumps per line: borders mean %.1f p99 %d max %d, middle lines mean %.1f p99 %d max %d' % (np.mean(q), np.percentile(q, 99), max(q), np.mean(mid[k]), np.percentile(mid[k], 99), max(mid[k])))
bad.sort(reverse=True); print(bad[:8])
