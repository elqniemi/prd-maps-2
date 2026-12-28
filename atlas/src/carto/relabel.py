"""relabel.py picture STORED.pdf OUT.jpg : 8000 px picture of a whole sheet from its file
relabel.py STORED.pdf OLD.jsonl OUT.pdf [OLD.pkl NEW.pkl] : a finished file with the names of today (SHEET/labels.jsonl), its pictures untouched; with the two block lists of repic.py also with the exchanged tiles.
Names, halos, plates and frame are vector drawing after the last picture of a page. That part alone is written anew; the picture objects are copied byte for byte.
OLD.jsonl: the list the file was made with. Nothing is written unless the part drawn from this list equals the stored one on every page, drawing step for drawing step. A file without a changed name stays as it is."""
import sys, os, re, io, json, zlib, hashlib, tempfile, pikepdf
import sheet; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
from sheet import *
from sheet import _pdf
RAW = dict(compress_streams=False, stream_decode_level=pikepdf.StreamDecodeLevel.none)
class Blank:
    """stands for the picture layers: one small picture instead of each block"""
    m = None
    def window(s, *a): return np.zeros((2, 2, 3), 'u1')
    def ribbons(s, *a): return False
def edition(f):
    """sheet, mode, night, planned from the file name"""
    b = os.path.basename(f); n = max((k for k in C if b.startswith(k+'_')), key=len); r = b[len(n)+1:-4].split('_')
    return n, 'RX' if 'nolabels' in r else r[0], int('night' in r), int('planned' in r), 'panels' in r or any(q.startswith('page') for q in r)
def draw_pages(s, mode, night, pl, L, names):
    """file with the drawing steps of the pages, small pictures in place of theirs; names: pages of a set, None: the whole sheet. One file, so that the pages share their letters"""
    f = tempfile.mktemp('.pdf', dir=TMP_); W, H = (s.W, s.H) if names == [None] else (s.pw+2*MARK, s.ph+2*MARK); st, doc = _pdf(f, W, H, '')
    for name in names:
        cv = doc.beginPage(W*K, H*K); cv.scale(K, K)
        if name is None: s.page(cv, (0, 0, W, H), mode, night, pl, L, .001)
        else:
            x, y = (int(name[1:])-1)*s.pw, 'ABCDEFGHIJKLMNOP'.index(name[0])*s.ph; r = (x-BLEED, y-BLEED, x+s.pw+BLEED, y+s.ph+BLEED)
            cv.save(); cv.translate(MARK-x, MARK-y); cv.clipRect(skia.Rect.MakeLTRB(*r)); s.page(cv, r, mode, night, pl, L, .001); cv.restore(); draw(cv, [marks(W, H, name)])
        doc.endPage()
    doc.close(); st.flush(); del st; return f
_X = re.compile(rb'/X\d+ Do\n'); _N = re.compile(rb'/([FGP])n?(\d+) (gs|[\d.]+ Tf|scn?|SCN?)\b')
def cut(c):
    """steps up to the last picture, steps after it"""
    e = 0
    for m in _X.finditer(c): e = m.end()
    assert e or b'/X' not in c; return c[:e], c[e:]
def plain(c):
    """the same steps with fonts and states numbered by their first use"""
    d = {}
    return _N.sub(lambda m: b'/%s%d %s' % (m[1], d.setdefault((m[1], m[2]), len(d)), m[3]), c)
def page_name(c, s):
    """name of the page from its crop mark line"""
    t = c[c.rfind(b'BT\n'):]; g = b''.join(re.findall(rb'<([0-9A-F]+)> Tj', t)); fo = text_font(); w = {}
    for j in range(s.nr):
        for i in range(s.nc): n = 'ABCDEFGHIJKLMNOP'[j]+str(i+1); w[b''.join(b'%02X' % (fo.unicharToGlyph(ord(q)) & 255) for q in n)] = n
    return w[g]
def text_font():
    from text import font
    return font(0, 'M', 10.)
def raw(p): return {k: hashlib.sha1(v.read_raw_bytes()).hexdigest() for k, v in p.Resources.XObject.items() if v.get('/Subtype') == '/Image'}
def run(src, old, out, was_=None, now_=None):
    global TMP_; TMP_ = os.path.dirname(os.path.abspath(out)); n, mode, night, pl, panels = edition(src); s = Sheet(n); s.layers = lambda b=Blank(): b
    new_ = s.labels(mode, pl); keep = s.lab; O = [o for o in sel([json.loads(l) for l in open(old)], mode, pl)] if mode != 'RX' else []
    ks = {json.dumps(o, sort_keys=True) for o in new_}; ko = {json.dumps(o, sort_keys=True) for o in O}; D = [o for o in O if json.dumps(o, sort_keys=True) not in ks]+[o for o in new_ if json.dumps(o, sort_keys=True) not in ko]
    done = []; stop = []; todo = []
    with pikepdf.open(src) as a:
        N = len(a.pages)
        for i, p in enumerate(a.pages):
            tail = cut(p.Contents.read_bytes())[1]; nm = page_name(tail, s) if panels else None; box = (0, 0, s.w, s.h)
            if nm: x, y = (int(nm[1:])-1)*s.pw-s.ox, 'ABCDEFGHIJKLMNOP'.index(nm[0])*s.ph-s.oy; box = (max(x-BLEED, 0), max(y-BLEED, 0), min(x+s.pw+BLEED, s.w), min(y+s.ph+BLEED, s.h))
            hit = [o for o in D if o['b'][0] < box[2]+2 and o['b'][2] > box[0]-2 and o['b'][1] < box[3]+2 and o['b'][3] > box[1]-2]
            todo.append((i, nm, len(hit)))
        H = {}
        if was_: import repic; H = repic.changes(was_, now_, {t[1] for t in todo}, os.path.basename(src))
        if not any(t[2] for t in todo) and not H: print(os.path.basename(src), 'NO CHANGE'); return 0
        f = draw_pages(s, mode, night, pl, O, [t[1] for t in todo])
        with pikepdf.open(f) as b:
            for (i, nm, _), r in zip(todo, b.pages):
                q, tail = (plain(cut(v.Contents.read_bytes())[1]) for v in (r, a.pages[i]))
                if q != tail: stop.append(nm or 1); open(f'{out}.{nm}.stored', 'wb').write(tail); open(f'{out}.{nm}.drawn', 'wb').write(q)
        os.remove(f)
        if stop: sys.exit(f'{os.path.basename(src)}: pages {stop} were not made with this list; nothing written')
        f = draw_pages(s, mode, night, pl, new_, [t[1] for t in todo]); b = pikepdf.open(f)
        for (i, nm, n_), r in zip(todo, b.pages):
            p = a.pages[i]; was = raw(p); head = cut(p.Contents.read_bytes())[0]; q = cut(r.Contents.read_bytes())[1]; assert [float(v) for v in r.MediaBox] == [float(v) for v in p.MediaBox]
            q = _N.sub(rb'/\g<1>n\g<2> \g<3>', q); R = p.Resources; E = pikepdf.Dictionary(); F = pikepdf.Dictionary()
            for k, v in R.ExtGState.items():
                if k.encode()+b' gs' in head: E[k] = v
            for k, v in r.Resources.get('/ExtGState', {}).items(): E['/'+k[1]+'n'+k[2:]] = a.copy_foreign(v) if v.is_indirect else v
            for k, v in r.Resources.get('/Font', {}).items(): F['/'+k[1]+'n'+k[2:]] = a.copy_foreign(v)
            assert not set(r.Resources.keys())-{'/ExtGState', '/Font', '/XObject', '/ProcSet'}, r.Resources.keys()
            p.Resources = a.make_indirect(pikepdf.Dictionary(ExtGState=E, Font=F, XObject=R.XObject, ProcSet=R.ProcSet)); st = a.make_stream(zlib.compress(head+q, 6)); st['/Filter'] = pikepdf.Name.FlateDecode; p.Contents = st
            assert raw(p) == was
            if H.get(nm): was = repic.put(p, H[nm], nm, os.path.basename(src))      # expected from here on: the new pictures in their places, all others as before
            done.append((nm, n_, was)); n_ and print(' page', nm or 1, 'names changed', n_, flush=True)
        a.save(out+'.part', **RAW); b.close(); os.remove(f)
    with pikepdf.open(out+'.part') as a:
        assert len(a.pages) == N; W = {nm: was for nm, _, was in done}
        for p in a.pages:
            nm = page_name(cut(p.Contents.read_bytes())[1], s) if panels else None
            if nm in W: assert raw(p) == W[nm], 'a picture has changed'
    os.replace(out+'.part', out); print('FILE', os.path.basename(out), os.path.getsize(src), '->', os.path.getsize(out), 'pages with changes', *(d[0] or 1 for d in done if d[1] or d[0] in H), 'pictures', sum(map(len, H.values())), flush=True); return len(done)
def picture(src, out, w=8000):
    """picture of a whole sheet from its finished file, longest side w"""
    import subprocess
    t = tempfile.mktemp(dir=os.path.dirname(os.path.abspath(src))); subprocess.run(['pdftoppm', '-r', '72', '-scale-to', str(2*w), '-singlefile', src, t], check=True); im = Image.open(t+'.ppm'); im = im.reduce(2); os.remove(t+'.ppm')
    im.save(out+'.part', 'JPEG', quality=93); os.replace(out+'.part', out); print('PICTURE', os.path.basename(out), im.size, flush=True)
if __name__ == '__main__': picture(*sys.argv[2:4]) if sys.argv[1] == 'picture' else run(*sys.argv[1:6])
