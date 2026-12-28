"""Puts the corrected names (names.json, clean.py) into finished label lists without placing anything anew: every other name keeps its place.
rename.py SHEET ...        lists L, R, Q of the sheets; join afterwards with: sheet.py place SHEET X
rename.py FILE.jsonl ...   any other list of labels, as the blocks of the viewer
Prints what changed. A second run changes nothing."""
import sys, os, re, json, math, bisect, functools
import clean, text
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))+'/data/tmp_carto/sheets/'
HAN = re.compile('[\u3400-\u9fff]'); LAT = re.compile('[A-Za-z\u00c0-\u024f]{2}'); HIGH = re.compile(r'^\d[\d ,.]* m$'); SKIP = {'station', 'tag', 'badge', 'exit', 'platform', 'ref', 'arrow', 'leader', 'dot'}
def txt(p): return str(p[6] if p[0] == 't' else p[4]).strip()
def wid(p, t=None): return text.width(t or txt(p), p[3], p[5], p[4])
def glyphs(p, new):
    """new text on the line of the old one: same start, same spacing"""
    old = p[4]; size, w, reg, P = p[1], p[2], p[3], p[8]; lead = old[:len(old)-len(old.lstrip())]; new = lead+new
    a = [size*v for v in text.adv(old, reg, w)]; n = [size*v for v in text.adv(new, reg, w)]; d = [0.]
    for q, r in zip(P, P[1:]): d.append(d[-1]+math.dist(q[:2], r[:2]))
    if lead:       # text along a line: its positions leave out nothing, so the spacing is what the distances have more than the letters
        more = (d[-1]-sum(a[:len(P)-1]))/max(len(P)-1, 1); s = 0.; dx = 0.
    else:          # straight, centred over or under the Chinese name
        more = (d[-1]-sum(a[:len(P)-1]))/max(len(P)-1, 1); L0 = d[-1]+a[-1]; L1 = sum(n)+more*(len(new)-1); dx = (L0-L1)/2; s = dx
    def at(s):
        if len(P) < 2: return [P[0][0]+s*math.cos(P[0][2]), P[0][1]+s*math.sin(P[0][2]), P[0][2]]
        if s >= d[-1] or s < 0: q, e = (P[-1], s-d[-1]) if s > 0 else (P[0], s); return [q[0]+e*math.cos(q[2]), q[1]+e*math.sin(q[2]), q[2]]
        i = min(bisect.bisect_right(d, s)-1, len(P)-2); f = (s-d[i])/max(d[i+1]-d[i], 1e-9); q, r = P[i], P[i+1]; return [q[0]+f*(r[0]-q[0]), q[1]+f*(r[1]-q[1]), q[2]+f*math.remainder(r[2]-q[2], 2*math.pi)]
    out = []
    for v in n: out.append([round(x, 3) for x in at(s)]); s += v+more
    q = list(p); q[4] = new; q[8] = out; return q
def box(o, was):
    B = []
    for p in o['p']:
        if p[0] == 't': B.append((p[1], p[2]-.88*p[3], p[1]+wid(p), p[2]+.22*p[3]))
        elif p[0] == 'g': B += [(x-.5*p[1], y-.5*p[1], x+.5*p[1], y+.5*p[1]) for x, y, _ in p[8]]
        elif p[0] in 'rlc': return was
    return [round(f(b[i] for b in B), 2) for i, f in enumerate((min, min, max, max))] if B else was
@functools.lru_cache(1)
def short():
    """names that had lost all behind a bracket: Chinese name, short second name -> full second name"""
    import pyarrow.parquet as pq
    out = {}
    for r in pq.read_table(A+'../../derived/carto_pts.parquet', columns=['zh', 'en', 'reg']).to_pylist():
        if r['zh'] and re.search('[(（]', r['en'] or ''):
            e = clean.name(r['zh'], clean.english(clean.chars(r['en'], r['reg'])), reg=r['reg'])[1]
            if e: a, b = re.sub(r'\s*[(（].*$', '', e), clean.bracket(e); a != b and out.__setitem__((r['zh'].replace('（', '(').replace('）', ')'), a), b)
    return out
def signs(L):
    """direction signs of one station with the same line, the same names and the same direction within two widths: one stays"""
    def way(o): P = [p[4] for p in o['p'] if p[0] == 'p']; return [math.atan2(p[0][1]-sum(q[1] for q in p)/len(p), p[0][0]-sum(q[0] for q in p)/len(p)) for p in P]
    seen = {}; out = []
    for o in L:
        if o['k'] == 'tag':
            k = o['id'], o['m'], o['pl'], *(txt(p) for p in o['p'] if p[0] == 't'); b = o['b']; c = (b[0]+b[2])/2, (b[1]+b[3])/2; w = way(o)
            if any(math.dist(c, d) <= 2*max(b[2]-b[0], e) and all(abs(math.remainder(x-y, 2*math.pi)) < .8 for x, y in zip(w, v)) for d, e, v in seen.get(k, ())): continue
            seen.setdefault(k, []).append((c, b[2]-b[0], w))
        out.append(o)
    at = {(o['id'], o['m'], tuple(o['b'])) for o in out if o['k'] == 'tag'}      # a line goes with its sign
    return [o for o in out if o['k'] != 'leader' or o['r'] != 30 or not o.get('id') or (o['id'], o['m'], tuple(o['b'])) in at]
def fix(o):
    """the label with its corrected name; None: it goes; unchanged: the same object"""
    if o['k'] in SKIP: return o
    T = [p for p in o['p'] if p[0] in 'tg']; zh = list(dict.fromkeys(txt(p) for p in T if HAN.search(txt(p)))); lat = [p for p in T if not HAN.search(txt(p)) and LAT.search(txt(p)) and not HIGH.match(txt(p))]
    if not lat and not zh: return o
    names = list(dict.fromkeys(txt(p) for p in lat)); z = ''.join(zh); e = ' '.join(names); kind = o['k']
    reg = max((p[5] if p[0] == 't' else p[3]) == 1 for p in T)      # letter forms of Hong Kong and Macau: their side of the border
    nz, ne = clean.name(z or None, e or None, kind, reg)
    if kind not in ('street', 'river'): ne = short().get((z.replace('（', '(').replace('）', ')'), e), ne)
    if clean.TWIN.search(z) and kind in clean.PLACES and z in GONE: return None
    if nz and nz != z and HAN.search(nz):          # the Chinese name itself: one line, or lines that say the same
        if len(zh) > 1: print('  two lines, by hand', z, nz)
        else:
            P = []; low = [v for v in lat if v[0] == 't']
            for p in o['p']:
                if not (p[0] in 'tg' and txt(p) == z): P.append(p); continue
                if p[0] == 'g': P.append(glyphs(p, nz)); continue
                q = list(p); q[6] = nz; w0, w1 = wid(p), wid(q); q[1] = round(p[1] if low and abs(low[0][1]-p[1]) < .05 else p[1]+w0-w1 if low and abs(low[0][1]+wid(low[0])-p[1]-w0) < .05 else p[1]+(w0-w1)/2, 3); P.append(q)
            o = dict(o, p=P); o['b'] = box(o, o['b']); z = nz; T = [p for p in P if p[0] in 'tg']; lat = [p for p in T if not HAN.search(txt(p)) and LAT.search(txt(p)) and not HIGH.match(txt(p))]
    if (ne or '') == e: return o
    out = []; gone = []; first = {}
    each = {n: clean.name(None, n, 'part')[1] for n in names}      # word by word, line by line
    if ne and ' '.join(v or '' for v in each.values()) != ne:
        each = {n: ne if i == 0 else None for i, n in enumerate(names)}; f = next(p for p in lat if txt(p) == names[0])
        if f[0] == 't' and (h := max([p[3] for p in T if p[0] == 't'])) and wid(f, ne) > (M := max(h*8, 21)) and ' ' in ne:      # as place.py breaks its lines
            from place import wrap
            each[names[0]] = wrap(ne, min(3, math.ceil(wid(f, ne)/(M*1.12))), lambda t: wid(f, t))
    if not ne: each = dict.fromkeys(names)
    seen = set(); each = {n: None if str(v) in seen else (seen.add(str(v)), v)[1] for n, v in each.items()}
    hanb = [p for p in T if p[0] == 't' and HAN.search(txt(p))]
    for p in o['p']:
        if not any(p is q for q in lat): out.append(p); continue
        n = each[txt(p)]
        if n is None: gone.append(p); continue
        if n == txt(p): out.append(p); continue
        if p[0] == 'g': out.append(glyphs(p, n)); continue
        if isinstance(n, list): c = p[1]+wid(p)/2; out += [[*p[:1], round(c-wid(p, t)/2, 3), round(p[2]+i*p[3]*1.12, 3), *p[3:6], t, *p[7:]] for i, t in enumerate(n)]; continue
        q = list(p); q[6] = n; ref = hanb[0] if hanb else next((r for r in lat if r[0] == 't' and txt(r) != txt(p)), None); w0, w1 = wid(p), wid(q)
        c = p[1]+w0/2; a, b = (ref[1], ref[1]+wid(ref)) if ref else (c, c)
        q[1] = round(p[1] if ref and abs(p[1]-a) < .05 else p[1]+w0-w1 if ref and abs(p[1]+w0-b) < .05 else c-w1/2, 3); out.append(q)
    t = [p for p in gone if p[0] == 't']
    if t:          # what stood below moves up
        y0 = min(p[2] for p in t); low = [p for p in out if p[0] == 't' and p[2] > max(q[2] for q in t)+.01]
        if low: d = min(p[2] for p in low)-y0; out = [p[:2]+[round(p[2]-d, 3)]+p[3:] if any(p is q for q in low) else p for p in out]
    r = dict(o, p=out)
    if not any(p[0] in 'tg' for p in out): return None
    r['b'] = box(r, o['b']); return r
def cells(b): return [(i, j) for i in range(int(b[0]//60), int(b[2]//60)+1) for j in range(int(b[1]//60), int(b[3]//60)+1)]
def bare(o):
    """the label with its Chinese name alone"""
    out = [p for p in o['p'] if not (p[0] in 'tg' and not HAN.search(txt(p)) and LAT.search(txt(p)) and not HIGH.match(txt(p)))]
    if not any(p[0] in 'tg' for p in out): return o
    r = dict(o, p=out); r['b'] = box(r, o['b']); return r
def run(f, near):
    global GONE
    L = [json.loads(l) for l in open(f)]; GONE = near(L); out = []; n = 0; keep = {id(o) for o in signs(L)}; G = {}
    for o in L:
        if o['k'] != 'area' and id(o) in keep:
            for c in cells(o['b']): G.setdefault(c, []).append(o)
    for o in L:
        r = fix(o) if id(o) in keep else None
        if r and r is not o and (r['b'][0] < o['b'][0]-.5 or r['b'][2] > o['b'][2]+.5 or r['b'][3] > o['b'][3]+.5):      # longer than before: is there room?
            b = r['b']; a = o['b']; meet = lambda q, b: q[0] < b[2] and q[2] > b[0] and q[1] < b[3] and q[3] > b[1]
            hit = [q for c in cells(b) for q in G.get(c, ()) if q is not o and q['m'] & o['m'] and meet(q['b'], b) and not meet(q['b'], a)]
            if min(b[:2]) < 2 and min(b[:2]) < min(a[:2]): r = bare(o); hit = 0
            if hit: r = bare(o); print('  no room for the longer name beside', ' '.join(dict.fromkeys(txt(p) for p in hit[0]['p'] if p[0] in 'tg')))
        if r is not o:
            n += 1; print(os.path.relpath(f, A), o['k'], o['m'], ' '.join(dict.fromkeys(txt(p) for p in o['p'] if p[0] in 'tg')), '->', 'removed' if r is None else ' '.join(dict.fromkeys(txt(p) for p in r['p'] if p[0] in 'tg')), o['b'], sep='|')
        if r is not None: out.append(r)
    if n:
        with open(f+'.part', 'w') as h: h.writelines(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n' for o in out)
        os.replace(f+'.part', f)
    return n
def twins(L):
    """names as 沙田市中心 whose larger name 沙田 stands on the same map"""
    Z = {''.join(dict.fromkeys(txt(p) for p in o['p'] if p[0] in 'tg' and HAN.search(txt(p)))) for o in L if o['k'] in clean.PLACES}
    return {z for z in Z if (m := clean.TWIN.search(z)) and (z[:m.start()] in Z or m[1] != '市' and z[:m.start()]+'市' in Z) and z in clean.TWINS()}
if __name__ == '__main__':
    n = 0
    for a in sys.argv[1:]:
        for f in ([a] if a.endswith('.jsonl') else [f'{A}{a}/{q}/labels.jsonl' for q in ('L', 'R', 'Q', 'R0') if os.path.exists(f'{A}{a}/{q}/labels.jsonl')]): n += run(f, twins)
    print('labels changed', n)
