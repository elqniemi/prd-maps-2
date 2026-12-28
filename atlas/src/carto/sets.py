"""A0 sets: several editions of one light in one go, each page straight into the joined PDF of its edition (docs/carto.md).
sets.py SHEET NIGHT "L 1,R 1,RX 1,R0 1,L 0,R 0,R0 0" A10,A11,… [SUFFIX]      edition = MODE PLANNED; pages in this order; SUFFIX goes into the file name
Picture blocks follow the tiles: every tile is read, softened and graded once per page, each edition adds its network layers to a copy, equal blocks are encoded once."""
import collections, concurrent.futures as cf, threading, time, made
from sheet import *
from tiles import age
from sheet import _pdf
def jpeg(a, sub, q=int(os.environ.get('CARTO_Q', 91))):
    f = io.BytesIO(); Image.fromarray(a).save(f, 'JPEG', quality=q, subsampling=sub, optimize=True); return f.getvalue()
def cell(s, C, R, E, night, box, page=None):
    """blocks of one tile, on the wall of the 2 × 2 fine tiles in tile C, R of the coarse grid: for every edition [(x, y, w, h in px of the picture, JPEG)]; box: part wanted, page: part of the picture on the page if more than box"""
    L = s.layers(); F = L.far; n = L.m['n']; g = L.m['g']; x0, y0 = round((s.u0-L.m['u0'])/g), round((L.m['v0']-s.v0)/g); m = 2 if F else 1; out = [[] for _ in E]; coarse = {}; page = page or box
    def finished(o, c, r, keys):
        """{key: finished tile}; the ground is made once"""
        held, T = {}, {}
        for (mode, pl), k in zip(E, keys):
            if k is None or k in T: continue
            w = o.found(c, r, mode, night)
            if w[1] not in held: held[w[1]] = o.ground(c, r, night, *w)
            T[k] = o.dress(held[w[1]].copy(), c, r, mode, night, pl, *w[:2])
            if s.name == 'wall': copies(o, T[k], c, r, [e for e, q in zip(E, keys) if q == k], night)
        return T
    for j in range(m):
        for i in range(m):
            c, r = C*m+i, R*m+j; X, Y = c*n-x0, r*n-y0; a, b, p, d = max(X, box[0]), max(Y, box[1]), min(X+n, box[2]), min(Y+n, box[3])
            if p <= a or d <= b: continue
            keys = [L.key(c, r, e, night, pl) for e, pl in E]; T = finished(L, c, r, keys); done = {}
            if F and None in keys:
                far = [F.key(C, R, e, night, pl) for e, pl in E]
                if not coarse: coarse = {k: np.asarray(Image.fromarray(t).resize((2*n, 2*n), Image.LANCZOS)) for k, t in finished(F, C, R, far).items()}
                for e, k in enumerate(far):
                    if keys[e] is None and k is not None: keys[e] = 'far', k; T[keys[e]] = coarse[k][j*n:(j+1)*n, i*n:(i+1)*n]
            for e, k in enumerate(keys):
                if k not in done:
                    if k is None: v = VOID[night]; z = np.empty((d-b, p-a, 3), 'u1'); z[:] = [int(v[u:u+2], 16) for u in (1, 3, 5)]
                    else: z = T[k][b-Y:d-Y, a-X:p-X]
                    sub = 0 if L.ribbons(s.u0+a*g, s.v0-b*g, p-a, d-b, g, *E[e]) else 2; z = np.pad(z, ((0, 2*(d < page[3])), (0, 2*(p < page[2])), (0, 0)), 'edge')      # 2 px more, covered by the next block, so that no viewer shows a hairline
                    done[k] = a, b, z.shape[1], z.shape[0], jpeg(z, sub)
                out[e].append(done[k])
    return out
def copies(L, T, c, r, E, night):
    """small copies for the picture of the whole wall (Layers.small)"""
    D = f'{A}data/tmp_carto/small/{L.name}/'; F = [f"{D}{m}{'n' if night else 'd'}{int(p)}/{c}_{r}.jpg" for m, p in E]; t = max([age(v) for m, p in E for v in L.parts(c, r, m, night, p)]+[0])
    F = [f for f in F if not (os.path.exists(f) and os.path.getmtime(f) > t)]
    if not F: return
    b = io.BytesIO(); Image.fromarray(T).resize((T.shape[1]//8, T.shape[0]//8), Image.BOX).save(b, 'JPEG', quality=95, subsampling=0)
    for f in F:
        os.makedirs(os.path.dirname(f), exist_ok=True); p = f'{f}.{os.getpid()}.{threading.get_ident()}'; open(p, 'wb').write(b.getvalue()); os.replace(p, f)
def boxes(f):
    """sheet (TrimBox) and bleed (BleedBox) for the print shop, added at the end of the finished file"""
    from pypdf import PdfReader; from pypdf.generic import ArrayObject, FloatObject, NameObject
    r = PdfReader(f)
    with open(f, 'rb') as h: h.seek(-2048, 2); old = int(h.read().split(b'startxref')[1].split()[0])
    O = []; M = MARK*K; B = BLEED*K
    with open(f, 'ab') as h:
        h.write(b'\n')
        for q in r.pages:
            W, H = float(q.mediabox.width), float(q.mediabox.height); box = lambda e: ArrayObject([FloatObject(round(v, 3)) for v in (e, e, W-e, H-e)]); i = q.indirect_reference; d = q.get_object()
            d[NameObject('/TrimBox')] = box(M); d[NameObject('/ArtBox')] = box(M); d[NameObject('/BleedBox')] = box(M-B); O.append((i.idnum, i.generation, h.tell())); h.write(b'%d %d obj\n' % (i.idnum, i.generation)); d.write_to_stream(h); h.write(b'\nendobj\n')
        x = h.tell(); h.write(b'xref\n')
        for n, g, p in sorted(O): h.write(b'%d 1\n%010d %05d n \n' % (n, p, g))
        t = r.trailer; h.write(b'trailer\n<< /Size %d /Prev %d' % (int(t['/Size']), old))
        for k in ('/Root', '/Info', '/ID'):
            if k in t: h.write(b' '+k.encode()+b' '); t.raw_get(k).write_to_stream(h)
        h.write(b' >>\nstartxref\n%d\n%%%%EOF\n' % x)
    return len(PdfReader(f).pages)
def run(s, night, E, P, suffix=''):
    s.nc and ready(s); L = s.layers(); M = L.m; m = 2 if L.far else 1; n = M['n']*m; x0, y0 = round((s.u0-M['u0'])/M['g']), round((M['v0']-s.v0)/M['g']); k = s.k; o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True)
    names = [o+f"{fname(s, a, night, p)}{'_'+suffix if suffix else ''}.pdf" for a, p in E]; D = [_pdf(f+'.part', s.pw+2*MARK, s.ph+2*MARK, s.c['en']) for f in names]; lab = [[(q['b'], q['p']) for q in s.labels(a, p)] for a, p in E]; fr = [s.frame(night, a, p) for a, p in E]; U = [{} for _ in E]; MK = {}
    with cf.ThreadPoolExecutor(int(os.environ.get('SETS_THREADS', 2))) as pool:
        for pg in P:
            j, i = 'ABCDEFGHIJKLMNOP'.index(pg[0]), int(pg[1:])-1; x, y = i*s.pw, j*s.ph; W, H = s.pw+2*MARK, s.ph+2*MARK; CV = []; X0, Y0, X1, Y1 = x-BLEED, y-BLEED, x+s.pw+BLEED, y+s.ph+BLEED
            a, b, c, d = max(X0, s.ox)-s.ox, max(Y0, s.oy)-s.oy, min(X1, s.ox+s.w)-s.ox, min(Y1, s.oy+s.h)-s.oy; clip = skia.Rect.MakeLTRB(a+s.ox, b+s.oy, c+s.ox, d+s.oy)
            for st, doc in D: cv = doc.beginPage(W*K, H*K); cv.scale(K, K); cv.save(); cv.translate(MARK-x, MARK-y); cv.clipRect(skia.Rect.MakeLTRB(X0, Y0, X1, Y1)); cv.drawRect(skia.Rect.MakeLTRB(X0, Y0, X1, Y1), skia.Paint(Color=c4(PAPER[night], 0))); cv.save(); cv.clipRect(clip); CV.append(cv)
            if c > a and d > b:
                box = int(a*k), int(b*k), min(math.ceil(c*k), round(s.w*k)), min(math.ceil(d*k), round(s.h*k)); J = [(C, R) for R in range((box[1]+y0)//n, (box[3]+y0-1)//n+1) for C in range((box[0]+x0)//n, (box[2]+x0-1)//n+1)]; wait = collections.deque(); J = iter(J)
                for (e, p), u in zip(E, U): u[pg] = made.files(s, e, night, p, box); MK |= {f: made.mark(f) for f in u[pg] if f not in MK}
                while True:
                    while len(wait) < 4:
                        q = next(J, None)
                        if q is None: break
                        wait.append(pool.submit(cell, s, *q, E, night, box))
                    if not wait: break
                    im = {}
                    for cv, B in zip(CV, wait.popleft().result()):
                        for X, Y, w, h, e in B:
                            if id(e) not in im: im[id(e)] = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(e))
                            cv.drawImageRect(im[id(e)], skia.Rect.MakeXYWH(s.ox+X/k, s.oy+Y/k, w/k, h/k), skia.SamplingOptions(skia.FilterMode.kLinear))
                for cv, l in zip(CV, lab): cv.translate(s.ox, s.oy); draw(cv, [p for q, p in l if q[0] < c+2 and q[2] > a-2 and q[1] < d+2 and q[3] > b-2], night)
            for cv, (st, doc), f in zip(CV, D, fr):
                cv.restore(); draw(cv, [f], night); cv.restore(); draw(cv, [marks(W, H, pg)]); doc.endPage()
            print(time.strftime('%T'), pg, *(round(os.path.getsize(f+'.part')/1e6) for f in names), flush=True)
    while D: st, doc = D.pop(0); doc.close(); st.flush(); del st, doc
    for f, u in zip(names, U): assert boxes(f+'.part') == len(P); os.replace(f+'.part', f); made.note(os.path.basename(f), u, MK); print('FILE', os.path.basename(f), os.path.getsize(f), flush=True)
if __name__ == '__main__':
    a = sys.argv[1:]; run(Sheet(a[0]), int(a[1]), [(e.split()[0], int(e.split()[1])) for e in a[2].split(',')], a[3].split(','), a[4] if len(a) > 4 else '')
