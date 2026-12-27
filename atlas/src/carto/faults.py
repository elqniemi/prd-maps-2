"""faults.py SHEET… : names that stand off their own place (home.py), one line per fault; ends with 1 when there is one. Runs before every composition.
Judged by eye and accepted: data/derived/carto_accept.txt, lines SHEET RUN NAME"""
import json, math, os, re, sys, collections
import place as M, home
KD = {'bay', 'strait', 'water', 'island', 'islet', 'district', 'town', 'quarter', 'area'}; ACC = M.D+'carto_accept.txt'
def text0(o): t = [q[6] if q[0] == 't' else q[4] for q in o['p'] if q[0] in 'tg']; return next((v for v in t if re.search('[\u3400-\u9fff]', v)), t[0] if t else None)
def records(s, P, L):
    """pairs label, nearest mapped point of that name; None for a name set by hand"""
    by = collections.defaultdict(list); hand = {q[1] if len(q) else 0: 0 for q in ()}; O = []
    for r in P:
        for t in {r['zh'], re.sub('街道$', '', r['zh'] or ''), (r['zh'] or '').translate(M.FULLW), r['en']}:
            if t: by[t].append(r)
    H_ = {q[0] for q in M.AREA.get(s.c.get('areas'), ())}
    for o in L:
        if o['k'] not in KD: continue
        z = text0(o); R = [r for r in by.get(z, ()) if (r['kind'] in KD if o['k'] == 'area' else r['kind'] == o['k'])]; c = (o['b'][0]+o['b'][2])/2, (o['b'][1]+o['b'][3])/2
        if o['k'] == 'area' and z in H_ and z not in ('維多利亞港', '香港島') or not R: O.append((o, None)); continue
        O.append((o, min(R, key=lambda r: math.dist(r['p'], c))))
    return O
def check(sh):
    bad = 0; acc = {tuple(l.strip().split(None, 2)) for l in open(ACC) if l.strip()} if os.path.exists(ACC) else set(); s = None
    for d in 'LRQ':
        f = f'{M.A}data/tmp_carto/sheets/{sh}/{d}/'
        if not os.path.exists(f+'labels.jsonl'): continue
        if s is None: s = M.Placer(json.load(open(f+'product.json'))); P = s.points(); H = home.Home(s, P)
        n = u = 0
        for o, r in records(s, P, [json.loads(l) for l in open(f+'labels.jsonl')]):
            z = text0(o); n += 1; q = H.far(r, o['b']) if r and r['kind'] != 'water' else H.hand(z, o['b']) if not r and o['k'] == 'area' else (0, '')
            if q is None or not r and o['k'] != 'area': 
                if (sh, d, z) not in acc: u += 1; print(sh, d, z, 'not known')
                continue
            if r and r['kind'] == 'water': p = r['p']; b = o['b']; e = math.dist(p, (min(max(p[0], b[0]), b[2]), min(max(p[1], b[1]), b[3])))*s.S-r['r']; q = (e, 'off the lake') if e > max(150, 6*s.S) else (0, '')
            if q[1] and (sh, d, z) not in acc: bad += 1; print('FAULT', sh, d, z, r['kind'] if r else 'hand', round(float(q[0])), 'm', q[1], [round(v) for v in o['b']], round(math.dist(r['p'], ((o['b'][0]+o['b'][2])/2, (o['b'][1]+o['b'][3])/2)) if r else 0), 'mm')
        print(sh, d, n, 'names, not known', u, flush=True)
    return bad
if __name__ == '__main__': b = sum(check(n) for n in sys.argv[1:]); print('faults', b); sys.exit(b > 0)
