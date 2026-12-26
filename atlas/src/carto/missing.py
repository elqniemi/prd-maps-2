"""missing.py NAME : stations inside a sheet that have no name on it"""
import json, sys
from sheet import Sheet, T
from proj import Camera
s = Sheet(sys.argv[1]); L = {o['id'] for o in map(json.loads, open(s.lab+'/labels.jsonl')) if o['k'] == 'station'}; r = json.load(open('/home/user/prd-atlas/data/derived/rail.json')); c = Camera(12, 55, s.S, 1, s.u0, s.v0); ln = {l['id']: l for l in r['lines']}; n = 0; out = []
for x in r['stations']:
    u, v = c.uv(*x['xy'], x['ground'])
    if s.u0 < u < s.u0+s.w*s.S and s.v0-s.h*s.S < v < s.v0: n += 1; (x['id'] in L or out.append((x['status'], -len({l['line'] for l in x['lines']}), x['zh'], '+'.join(sorted({l['line'] for l in x['lines']})))))
print(n, 'stations,', len(out), 'without a name'); print(*(f'{b} {-a} {z} {l};' for b, a, z, l in sorted(out, key=lambda q: ('OUP'.index(q[0]), q[1:]))))
