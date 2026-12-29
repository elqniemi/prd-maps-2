"""list.py   one table of all tiles of this round: newtiles/table_all.tsv with sheets, tile, folder, objects, files. Sheets by their real edges, parts of tiles included."""
import json, os, re, sys
A = '/home/user/prd-atlas/'; T = A + 'data/tmp_renderer/'; N = T + 'newtiles/'; C = json.load(open(A + 'src/carto/products/sheets.json')); E = {}
for n, c in C.items():
    c = dict(margins=[40, 40, 40, 152]) | c; l, t, r, b = c['margins']; S = c['S']; w = c['panels'][0]*c['paper'][0]-l-r; h = c['panels'][1]*c['paper'][1]-t-b; g = c['mpp']; u, v = c['centre']; u0 = round((u*1000-w*S/2)/g)*g; v0 = round((v*1000+h*S/2)/g)*g; q = 2048*g
    E[n] = ((u0+157286.4)/q, (u0+w*S+157286.4)/q, (104857.6-v0)/q, (104857.6-v0+h*S)/q, g)
p = A + 'data/tmp_carto/need/wall.json'; W = json.load(open(p)) if os.path.exists(p) else {}
def sheets(fo, t):
    if fo.startswith('wall'):
        k = 'wall_far' if fo == 'wall_far' else 'wall'; s = {n for n, v in W.items() if t in re.findall(r'\d+_\d+', v[k] if isinstance(v[k], str) else ' '.join(v[k]))}
        if fo != 'wall_far': s.add('section' + fo[-1])
        return ['wall ' + x for x in sorted(s)] or ['wall, below finer tiles (viewer only)']
    c, r = map(int, t.split('_')); g = 6.4 if fo == 'overview' else .4; return [n for n, e in E.items() if e[4] == g and e[0] < c+1 and e[1] > c and e[2] < r+1 and e[3] > r]
R = {}
def add(fo, e, t, q, d):
    if not q['copy']: return
    k = (fo, t); o = R.setdefault(k, [sheets(fo, t), [], [], d]); o[1] += [w for w in q['what'] if w not in o[1]]; o[2] += [f'{e}/{b}' for b in q['copy']]
for fo in ('macau', 'foshan', 'dongguan', 'shenzhen-xl', 'shenzhen', 'guangzhou', 'wall_far', 'wall_s4', 'wall_s3', 'wall_s2', 'wall_s5', 'wall_s1', 'overview'):
    f = N + f'table_{fo}.json'
    if os.path.exists(f):
        for e, v in json.load(open(f)).items():
            for t, q in v.items(): add(fo, e, t, q, f'newtiles/{fo}')
for s, v in json.load(open(T + 'wetland/table_green_city.json')).items():
    for t, q in v.items(): add(s.split('_')[0], s.split('_')[1], t, q, 'wetland/' + s)
B = {}
with open(N + 'table_all.tsv', 'w') as f:
    f.write('sheets\ttile\tfolder\tobjects\tfiles\n')
    for (fo, t), (s, w, l, d) in R.items(): f.write(f"{', '.join(s) or 'none, outside the sheet edges'}\t{t}\t{d}\t{'; '.join(w) or 'see docs/open_renderer.md'}\t{' '.join(l)}\n"); [B.setdefault(x, [0, 0, 0]) for x in s]; [B[x].__setitem__(0, B[x][0]+1) or B[x].__setitem__(1, B[x][1] + any(y.startswith('cut/') for y in l)) or B[x].__setitem__(2, B[x][2]+len(l)) for x in s]
print(len(R), 'tiles'); [print(f'{k:40s} {a:4d} tiles {b:4d} with openings {c:5d} files') for k, (a, b, c) in sorted(B.items())]
