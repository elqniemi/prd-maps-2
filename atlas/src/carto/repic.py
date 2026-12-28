"""Exchanged tiles in finished PDFs: only the picture objects that show them are made anew (docs/carto.md).
repic.py make SHEET MODE NIGHT PLANNED one|set CELLS OUT.pkl      the blocks of the pages that touch the cells, as sheet.py and sets.py write them; once with the old tiles, once with the new (CARTO_LAYERS). CELLS: C_R,C_R,… or @FILE
repic.py test STORED.pdf OLD.pkl      are the old blocks in the file?
relabel.py puts them into the file, together with the names: a stored picture is replaced only when it equals the old block byte for byte"""
import sys, os, io, re, math, collections, pickle, hashlib, pikepdf
import sets; from sets import *
from relabel import raw
DPI = 158
def make(n, mode, night, pl, kind, cells, out):
    s = Sheet(n); L = s.layers(); M = L.m; g = M['g']; k = s.k; T = M['n']*g; m = 2 if L.far else 1; O = []
    Z = sorted({tuple(map(int, q.split('_'))) for q in re.split(r'[\s,]+', (open(cells[1:]).read() if cells[0] == '@' else cells).strip())})
    U = [((M['u0']+c*T-s.u0)/s.S, (s.v0-(M['v0']-r*T))/s.S, (M['u0']+(c+1)*T-s.u0)/s.S, (s.v0-(M['v0']-(r+1)*T))/s.S) for c, r in Z]      # cells in mm of the picture
    touch = lambda x0, y0, x1, y1, e=0: [u for u in U if x0 < u[2]+e and x1 > u[0]-e and y0 < u[3]+e and y1 > u[1]-e]; where = lambda q, X, Y: [[u[0]*k-X, u[1]*k-Y, u[2]*k-X, u[3]*k-Y] for u in q]
    if kind == 'one':
        kq = min(1., DPI/25.4/k); k *= kq; w, h = round(s.w*k), round(s.h*k); q = int(os.environ.get('CARTO_Q', 91)); N = 2048
        for y in range(0, min(math.ceil(s.h*k), h), N):
            for x in range(0, min(math.ceil(s.w*k), w), N):
                xb, yb = min(x+N+2, w), min(y+N+2, h); e = 4
                if not (t := touch(x/k, y/k, xb/k, yb/k, e/k)): continue
                a = s.u0+x*s.S/k, s.v0-y*s.S/k, xb-x, yb-y, s.S/k, mode; im = L.window(*a, night, pl, VOID[night]); f = io.BytesIO(); Image.fromarray(im).save(f, 'JPEG', quality=q, subsampling=0 if L.ribbons(*a, pl) else 2, optimize=True)
                O.append((None, where(t, x, y), f.getvalue()))
    else:
        for j in range(s.nr):
            for i in range(s.nc):
                x, y = i*s.pw, j*s.ph; a, b, c_, d = max(x-BLEED, s.ox)-s.ox, max(y-BLEED, s.oy)-s.oy, min(x+s.pw+BLEED, s.ox+s.w)-s.ox, min(y+s.ph+BLEED, s.oy+s.h)-s.oy
                box = int(a*k), int(b*k), min(math.ceil(c_*k), round(s.w*k)), min(math.ceil(d*k), round(s.h*k))
                for C, R in sorted({(c//m, r//m) for (c, r), v in zip(Z, U) if v in touch(a, b, c_, d)}):
                    for X, Y, w, h, e in sets.cell(s, C, R, [(mode, pl)], night, box)[0]:
                        if t := touch(X/k, Y/k, (X+w)/k, (Y+h)/k): O.append(('ABCDEFGHIJKLMNOP'[j]+str(i+1), where(t, X, Y), e))
    pickle.dump(O, open(out, 'wb')); print('BLOCKS', n, mode, night, pl, kind, len(O), *sorted({p for p, *_ in O}), flush=True)
def changes(old, new, pages, f=''):
    """{page: {sum of the stored picture: new picture}} for the pages of this file; the pixels may differ inside the cells only"""
    O, N = (pickle.load(open(v, 'rb')) for v in (old, new)); assert [q[:2] for q in O] == [q[:2] for q in N]; H = {}
    for (p, c, a), (_, _, b) in zip(O, N):
        if a == b or p not in pages: continue
        A_, B_ = (np.asarray(Image.open(io.BytesIO(v)).convert('RGB'), 'i2') for v in (a, b)); assert A_.shape == B_.shape
        d = np.abs(A_-B_).max(2) > 0; n = int(d.sum())
        for u in c: x0, y0, x1, y1 = (max(int(round(v))+e, 0) for v, e in zip(u, (-20, -20, 20, 20))); d[y0:y1, x0:x1] = False
        if d.any(): sys.exit(f'{f}: page {p}: {int(d.sum())} pixels outside the cells have changed; nothing written')
        print(' page', p or 1, 'pixels changed', n, 'of', d.size, flush=True); H.setdefault(p, {})[hashlib.sha1(a).hexdigest()] = b
    return H
def put(p, H, name, f=''):
    """new pictures into a page; every one of them must be there as it was, and only once"""
    was = raw(p); n = collections.Counter(was.values()); miss = [h for h in H if n[h] != 1]
    if miss: sys.exit(f'{f}: page {name or 1}: {len(miss)} of {len(H)} old pictures are not once in this file; nothing written')
    for k, v in p.Resources.XObject.items():
        if v.get('/Subtype') == '/Image' and was[k] in H: v.write(H[was[k]], filter=pikepdf.Name.DCTDecode)
    return {k: hashlib.sha1(H[v]).hexdigest() if v in H else v for k, v in was.items()}
def test(src, old):
    """are the blocks of this list in the file?"""
    H = {hashlib.sha1(e).hexdigest() for _, _, e in pickle.load(open(old, 'rb'))}
    with pikepdf.open(src) as a: W = {v for p in a.pages for v in raw(p).values()}
    print(os.path.basename(src), 'blocks', len(H), 'found', len(H & W), flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]; c = a.pop(0)
    if c == 'make': make(a[0], a[1], int(a[2]), int(a[3]), *a[4:7])
    else: test(*a)
