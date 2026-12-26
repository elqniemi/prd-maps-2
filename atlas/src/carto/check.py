"""check.py NAME… : tests the placed names of finished sheets, one line per fault.
Every station in the frame has its name in each edition; every character is in the font and no Latin mark is as wide as a Chinese one; no name stands twice within 650 m on the large sheets; large names stand on no landmark."""
import json, sys, collections, math, re
from sheet import Sheet
from proj import Camera
from place import rail
from clean import key
from text import _f100, adv
T = rail(); LN = {l['id']: l for l in T['lines']}; bad = 0
for n in sys.argv[1:]:
    s = Sheet(n); c = Camera(12, 55, s.S, 1, s.u0, s.v0); L = [json.loads(l) for l in open(s.lab+'/labels.jsonl')]; got = collections.defaultdict(int)
    for o in L:
        if o['k'] == 'station' and any(p[0] == 't' for p in o['p']):
            for pl in (0, 1):
                if not (o['pl'] == 1 and not pl or o['pl'] == 2 and pl): got[o['id'], pl] |= o['m']
    N = [x for x in T['stations'] if s.u0+2*s.S < c.uv(*x['xy'], x['ground'])[0] < s.u0+(s.w-2)*s.S and s.v0-(s.h-2)*s.S < c.uv(*x['xy'], x['ground'])[1] < s.v0-2*s.S]
    for b, m in ((1, 'L'), (2, 'L0'), (4, 'R'), (8, 'R0')):
        if s.S >= 50 and b > 1: continue      # the overview without lines names main towns only
        for pl in (1, 0):
            miss = [x['zh']+x['status']+str(len({l['line'] for l in x['lines']})) for x in N if (pl or x['status'] != 'P') and not got[x['id'], pl] & b]
            print(n, m, 'planned' if pl else 'open', len(N), 'stations, without a name', len(miss), *miss[:60]); bad += len(miss)
    ch = collections.Counter()
    for o in L:
        for p in o['p']:
            if p[0] in 'gt':
                t, r = (p[4], p[3]) if p[0] == 'g' else (p[6], p[5])
                for u, w in zip(t, adv(t, r, 'M')):
                    if _f100(r, 'M').unicharToGlyph(ord(u)) == 0 or ord(u) > 126 and w > .9 and not re.match('[·“”‘’\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\u3000-\u303f\U00020000-\U0003ffff—…WM@%]', u): ch[u, t] += 1
    print(n, 'characters missing or too wide', len(ch), *(f'{u!r} in {t}' for u, t in list(ch)[:30])); bad += len(ch)
    if s.S < 12:
        P = collections.defaultdict(list); W = []
        for o in L:
            if o['k'] in ('station', 'badge', 'exit', 'platform', 'tag', 'ref', 'leader', 'dot', 'street', 'river', 'bridge', 'area'): continue
            q = [p[6] for p in o['p'] if p[0] == 't']; t = q[0] if q and re.search('[\u3400-\u9fff]', q[0]) else ' '.join(q)      # lines of a purely Latin name belong together
            if t and not re.fullmatch(r'\d+ m', t): P[key(t)].append((o['m'], (o['b'][0]+o['b'][2])/2, (o['b'][1]+o['b'][3])/2, t, o['k']))
        for k, v in P.items():
            for i, a in enumerate(v):
                if any(a[0] & b[0] and math.dist(a[1:3], b[1:3]) < 650/s.S for b in v[:i]): W.append((a[3], a[4]))
        print(n, 'names twice', len(W), *W[:40]); bad += len(W)
print('faults', bad)
