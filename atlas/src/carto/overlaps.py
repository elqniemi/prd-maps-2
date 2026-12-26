"""overlaps.py NAME… : names of one sheet whose texts or plates cover each other in one mode"""
import json, sys, collections, numpy as np
A = '/home/user/prd-atlas/data/tmp_carto/sheets/'; from text import width
for n in sys.argv[1:]:
    B = []
    for o in map(json.loads, open(A+n+'/labels.jsonl')):
        if o['k'] in ('badge', 'leader', 'dot'): continue
        T = [p for p in o['p'] if p[0] == 't']; R = [p for p in o['p'] if p[0] == 'r']; t = ''.join(p[6] for p in T) or (o['p'][0][4] if o['p'][0][0] == 'g' else '')
        if R: B.append((o, t, R[0][1], R[0][2], R[0][1]+R[0][3], R[0][2]+R[0][4]))
        elif T: B.append((o, t, min(p[1] for p in T), min(p[2]-p[3]*.8 for p in T), max(p[1]+width(p[6], p[3], p[5], p[4]) for p in T), max(p[2]+p[3]*.1 for p in T)))
    G = collections.defaultdict(list); hit = []
    for i, b in enumerate(B):
        for gx in range(int(b[2]//40), int(b[4]//40)+1):
            for gy in range(int(b[3]//40), int(b[5]//40)+1): G[gx, gy].append(i)
    seen = set()
    for L in G.values():
        for a in range(len(L)):
            for c in range(a+1, len(L)):
                p, q = B[L[a]], B[L[c]]; w = min(p[4], q[4])-max(p[2], q[2]); h = min(p[5], q[5])-max(p[3], q[3])
                if w > .25 and h > .25 and p[0]['m'] & q[0]['m'] and {p[0]['pl'], q[0]['pl']} != {1, 2} and (L[a], L[c]) not in seen and not (p[0]['id'] and p[0]['id'] == q[0]['id']): seen.add((L[a], L[c])); hit.append((round(min(w, h), 2), p[0]['k'], p[1][:14], q[0]['k'], q[1][:14], [round(p[2]), round(p[3])], p[0]['m'] & q[0]['m']))
    print(n, len(B), 'names,', len(hit), 'overlaps', sorted(hit, key=lambda v: -v[0])[:12])
