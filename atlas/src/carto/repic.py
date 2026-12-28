"""Exchanged tiles in finished PDFs of panels: only the picture objects that show them are made anew (docs/carto.md).
repic.py SHEET NIGHT EDITIONS CELLS ROWS NEW.json DIR [COLUMNS]
  EDITIONS: L1,L0,R1,…: mode and with (1) or without (0) planned lines; CELLS: C_R,C_R,… or @FILE; ROWS: letters of the panel rows, as ABC; COLUMNS: first-last panel column, as 10-12
  NEW.json: layers.json whose folders hold the new tiles; the old ones are the present tiles
The blocks of the pages that touch the cells are made twice as sets.py writes them, with the old and with the new tiles. DIR gets the new blocks that differ and index.json: edition, page, sum of the old block -> file of the new one.
relabel.py puts them into the stored files, together with the names: a picture is replaced only when the old block is found in the file byte for byte."""
import sys, os, io, re, json, math, collections, hashlib, pikepdf
import sets, tiles; from sets import *
from relabel import raw
sets.copies = lambda *a: None
_jpeg = sets.jpeg
def both(a, sub):
    """colour at full resolution where a line file touches the block, otherwise at half: a file of a neighbour that is not here may decide it, so without one of its own the block is made in both ways"""
    return (_jpeg(a, 0),) if sub == 0 else (_jpeg(a, 2), _jpeg(a, 0))
sets.jpeg = both
sha = lambda b: hashlib.sha1(b).hexdigest(); pix = lambda b: np.asarray(Image.open(io.BytesIO(b)).convert('RGB'), 'i2')
def make(n, night, eds, cells, rows, new, out, cols='1-99'):
    lo, hi = map(int, cols.split('-'))
    night = int(night); E = [(e[:-1], int(e[-1])) for e in eds.split(',')]; Z = sorted({tuple(map(int, q.split('_'))) for q in re.split(r'[\s,]+', (open(cells[1:]).read() if cells[0] == '@' else cells).strip())})
    S = []
    for src in (None, new):
        s = Sheet(n); keep = tiles.SRC; tiles.SRC = json.load(open(src)) if src else keep; L = s.layers(); s.layers = lambda L=L: L; tiles.SRC = keep; S.append(s)
    s = S[0]; M = s.layers().m; T = M['n']*M['g']; k = s.k; m = 2 if s.layers().far else 1; I = {e: {} for e in eds.split(',')}; os.makedirs(out, exist_ok=True); size = 0; seen = {}
    for c, r in Z:
        u = [round(v) for v in ((M['u0']+c*T-s.u0)/s.S*k, (s.v0-(M['v0']-r*T))/s.S*k)]; u += [u[0]+M['n'], u[1]+M['n']]                       # the cell in px of the picture
        for j in range(s.nr):
            if 'ABCDEFGHIJKLMNOP'[j] not in rows: continue
            for i in range(max(lo-1, 0), min(hi, s.nc)):
                x, y = i*s.pw, j*s.ph; a, b, p, d = max(x-BLEED, s.ox)-s.ox, max(y-BLEED, s.oy)-s.oy, min(x+s.pw+BLEED, s.ox+s.w)-s.ox, min(y+s.ph+BLEED, s.oy+s.h)-s.oy
                box = int(a*k), int(b*k), min(math.ceil(p*k), round(s.w*k)), min(math.ceil(d*k), round(s.h*k)); own = max(box[0], u[0]), max(box[1], u[1]), min(box[2], u[2]), min(box[3], u[3])
                if own[0] >= own[2] or own[1] >= own[3]: continue
                page = 'ABCDEFGHIJKLMNOP'[j]+str(i+1); O, N = (sets.cell(q, c//m, r//m, E, night, own, box) for q in S)
                for e, o, w in zip(I, O, N):
                    assert [q[:4] for q in o] == [q[:4] for q in w] and len(o) == 1, (page, c, r, len(o))
                    O_, N_ = o[0][4], (w[0][4]*2 if len(w[0][4]) < len(o[0][4]) else w[0][4]) if len(o[0][4]) > 1 else (w[0][4][-1],); h, g = sha(O_[0]), sha(N_[0])
                    if h == g: continue
                    I[e].setdefault(page, []).append({sha(p_): sha(q_) for p_, q_ in zip(O_, N_)})
                    for b_ in set(N_):
                        f = f'{out}/{sha(b_)}.jpg'
                        if not os.path.exists(f): open(f, 'wb').write(b_); size += len(b_)
                    if (h, g) not in seen: seen[h, g] = 1; D = np.abs(pix(O_[0])-pix(N_[0])).max(2); v = D > 24; y_, x_ = np.where(v); print(' ', e, page, f'{c}_{r}', 'changed', int((D > 0).sum()), 'visibly', len(x_), 'in', *((int(x_.min())+o[0][0]-u[0], int(y_.min())+o[0][1]-u[1], int(x_.max())+o[0][0]-u[0], int(y_.max())+o[0][1]-u[1]) if len(x_) else ()), flush=True)
    json.dump(I, open(out+'/index.json', 'w')); print('BLOCKS', n, night, eds, rows, 'new', len(os.listdir(out))-1, 'MB', size//10**6, *(f'{e}:{sum(map(len, v.values()))}' for e, v in I.items()), flush=True)
def changes(dirs, e):
    """{page: [{sum of the stored picture: new picture, …}]} of one edition; a block with two entries was made in both ways, one of them is in the file"""
    H = {}
    for d in dirs:
        for p, q in json.load(open(d+'/index.json'))[e].items(): H.setdefault(p, []).extend({h: open(f'{d}/{g}.jpg', 'rb').read() for h, g in v.items()} for v in q)
    return H
def put(p, H, name, f=''):
    """new pictures into a page; every one of them must be there as it was, and only once"""
    was = raw(p); n = collections.Counter(was.values()); miss = [v for v in H if sum(n[h] for h in v) != 1]
    if miss: sys.exit(f'{f}: page {name or 1}: {len(miss)} of {len(H)} old pictures are not once in this file; nothing written')
    H = {h: b for v in H for h, b in v.items() if n[h]}
    for k, v in p.Resources.XObject.items():
        if v.get('/Subtype') == '/Image' and was[k] in H: v.write(H[was[k]], filter=pikepdf.Name.DCTDecode)
    return {k: hashlib.sha1(H[v]).hexdigest() if v in H else v for k, v in was.items()}
if __name__ == '__main__': make(*sys.argv[1:])
