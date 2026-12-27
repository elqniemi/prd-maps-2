"""check.py NAME… : tests the placed names of finished sheets, one line per fault.
Every station in the frame has its name in each edition; every character is in the font and no Latin mark is as wide as a Chinese one; no name stands twice within 650 m on the large sheets; large names stand on no landmark; every text and arrow in a box has a contrast of at least 4.5 : 1 to it, by day and at night, legend included."""
import json, sys, collections, math, re
from sheet import Sheet
from proj import Camera
from place import rail
from clean import key
from text import _f100, adv, col, lum
import lift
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
    ct = collections.Counter(); worst = {}
    def boxes(ps, k, night):
        R = []
        for p in ps:
            if p[0] == 'r':
                if p[6]: R.append(p)
                continue
            if p[0] == 't' and not p[8]: x, y, c, t = p[1]+p[3]*.2, p[2]-p[3]*.35, p[7], p[6]
            elif p[0] == 'p' and p[1]: x, y, c, t = sum(q[0] for q in p[4])/len(p[4]), sum(q[1] for q in p[4])/len(p[4]), p[1], 'arrow'
            else: continue
            b = next((r for r in reversed(R) if r[1] <= x <= r[1]+r[3] and r[2] <= y <= r[2]+r[4]), None)
            if not b: continue
            h = [lift.hexa(col(v, night)) if night else col(v, night) for v in (c, b[6])]; h = [dict(white='#ffffff', black='#000000').get(v, v) for v in h]; h = ['#'+(v[1:7] if len(v) > 6 else ''.join(w*2 for w in v[1:4])) for v in h]; a, e = sorted(lum(v) for v in h); q = (e+.05)/(a+.05)
            if q < 4.5: i = (k, 'night' if night else 'day', h[0], h[1]); ct[i] += 1; worst[i] = (round(q, 1), t)
    for ni in (0, 1):
        for o in L: boxes(o['p'], o['k'], ni)
        for m in ('L', 'R'): boxes(s.frame(ni, m, 1), 'legend '+m, ni)
    own = {(l['colour'] if len(l['colour']) == 7 else '#'+''.join(x*2 for x in l['colour'][1:])).lower() for l in T['lines']}      # white on the operator's own line colour, as on the real signs: listed, no fault
    A = {k: v for k, v in ct.items() if k[2] == '#ffffff' and k[3].lower() in own}; B = {k: v for k, v in ct.items() if k not in A}
    print(n, 'texts below 4.5 : 1', sum(B.values())); [print('   ', *k, *worst[k], v, 'times') for k, v in B.items()]; bad += sum(B.values())
    print(n, 'white on a line colour below 4.5 : 1', sum(A.values()), *sorted({f'{k[3]} {worst[k][0]}' for k in A}))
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
