"""Lists that were placed before the rule in place.py (seats): counties and districts named twice lose the name at the area point; where only that one stands, it moves to the town centre.
seat.py SHEET|DIR …            shows what the rule finds;  seat.py write SHEET …  corrects labels.jsonl of the sheet and of its L, R, Q lists"""
import json, math, os, sys, collections
from place import seats, D
from proj import Camera
from sheet import Sheet
cam = Camera(12, 55, 1., 1., 0., 0.); C = seats()
def name(o): return next((v for p in o['p'] for v in p if isinstance(v, str) and v in C), None)
def mid(b): return (b[0]+b[2])/2, (b[1]+b[3])/2
def moved(o, dx, dy):
    r = lambda v: round(v, 3); q = json.loads(json.dumps(o)); b = q['b']; q['b'] = [round(b[0]+dx, 2), round(b[1]+dy, 2), round(b[2]+dx, 2), round(b[3]+dy, 2)]
    for p in q['p']:
        if p[0] in 'tr': p[1], p[2] = r(p[1]+dx), r(p[2]+dy)
        elif p[0] == 'g': p[8] = [[r(x+dx), r(y+dy), *k] for x, y, *k in p[8]]
        else: raise ValueError(p[0])
    return q
def rule(L, u0, v0, S):
    """(new list, report): L = labels of one file"""
    P = {z: [((lambda u, v: ((u-u0)/S, (v0-v)/S))(*cam.page(r['x'], r['y'], 20.))) for r in v] for z, v in C.items()}; G = collections.defaultdict(list); rep = []; gone = set(); new = {}
    for i, o in enumerate(L):
        z = name(o)
        if z and o['k'] in ('area', 'city', 'district', 'town'): d = [math.dist(mid(o['b']), p) for p in P[z]]; G[z, o['m']].append((i, d[0] > d[1]))
    for (z, m), v in G.items():
        bad = [i for i, a in v if a]; ok = [i for i, a in v if not a]
        for i in bad:
            a = mid(L[i]['b'])
            if ok: gone.add(i); rep.append((z, L[i]['k'], m, 'goes', a, 'stays', mid(L[ok[0]]['b']))); continue
            w, h = L[i]['b'][2]-L[i]['b'][0], L[i]['b'][3]-L[i]['b'][1]; best = None; B = [o['b'] for k, o in enumerate(L) if k != i and o['m'] & m]
            for dx in range(-60, 61, 4):
                for dy in range(-60, 61, 4):
                    x, y = P[z][0][0]+dx, P[z][0][1]+dy; g = 2.
                    if any(b[0] < x+w/2+g and b[2] > x-w/2-g and b[1] < y+h/2+g and b[3] > y-h/2-g for b in B): continue
                    c = math.hypot(dx, dy)
                    if best is None or c < best[0]: best = c, x, y
            if best: new[i] = moved(L[i], best[1]-a[0], best[2]-a[1])
            rep.append((z, L[i]['k'], m, 'moves', a, 'to', best and best[1:]))
    return [new.get(i, o) for i, o in enumerate(L) if i not in gone], rep
if __name__ == '__main__':
    W = sys.argv[1] == 'write'
    for n in sys.argv[1+W:]:
        s = Sheet(n)
        for k in ('', 'L', 'R', 'Q'):
            f = os.path.join(s.lab, k, 'labels.jsonl')
            if not os.path.exists(f): continue
            L = [json.loads(l) for l in open(f)]; N, rep = rule(L, s.u0, s.v0, s.S)
            for r in rep: print(n, k or 'joined', *r[:4], tuple(round(v) for v in r[4]), r[5], r[6] and tuple(round(v) for v in r[6]))
            if W and rep:
                with open(f+'.t', 'w') as h: h.writelines(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n' for o in N)
                os.replace(f+'.t', f)
