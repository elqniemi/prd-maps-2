"""free.py [write] SHEET …|SHEET:NAME,NAME [far=MM] [page=1189x841] : station names and direction signs that stand on a landmark model get a free place beside it, found by the same functions that placed them (place.py); every other label stays where it is.
Towers must be free from foot to mast; of broad buildings a label may hide up to an eighth. Without `write` it only lists. Runs L and R (R0 has no plates). With write it corrects the lists of the runs; join them afterwards with `sheet.py place SHEET X`."""
import collections, json, math, os, re, sys, numpy as np
import place as M, quiet
from move import taken
from proj import ll2xy
SKIP = re.compile('bridge|cableway|station|footbridge')
def models(s):
    """[(slug, name, box in mm, mask cells, tall)] of the landmark buildings in the picture"""
    out = []; k = s.k
    for f in ('hk', 'gz', 'sz'):
        for m in json.load(open(M.A+f'data/models/index_{f}.json')):
            if m.get('kind') in ('tile', 'bridge') or m['slug'].startswith('hk_tile') or SKIP.search(m['slug']): continue
            x, y = ll2xy(m['lon'], m['lat'])
            if not (s.bb[0]-1500 < x < s.bb[2]+1500 and s.bb[1]-1500 < y < s.bb[3]+1500): continue
            z = m.get('z0'); z = 0. if z is None and m.get('zref') == 'msl' else float(s.G(x, y)[0]) if z is None else z; q = np.load(f"{M.A}data/models/{m['slug']}.npz"); v = q['v'].astype('f8'); X, Y = s.pg(v[:, 0]+x, v[:, 1]+y, v[:, 2]+z)
            if X.max() < 0 or Y.max() < 0 or X.min() > s.W or Y.min() > s.H: continue
            i0, j0 = int(X.min()*k)-1, int(Y.min()*k)-1; o = np.zeros((int(Y.max()*k)-j0+2, int(X.max()*k)-i0+2), s.o.dtype); quiet._tri(o, X*k-i0, Y*k-j0, q['f'].astype('i8'), 1); h, w = o.shape
            out.append((m['slug'], m.get('name_zh') or m.get('zh') or m.get('name') or m['slug'], (i0, j0), o > 0, h > 1.8*w))
    return out
def covered(s, b, W):
    """[(slug, share of the building under the box)] that the rule does not allow"""
    r = []
    for slug, z, (i0, j0), o, tall in W:
        x0, y0, x1, y1 = (int(b[0]*s.k)-i0, int(b[1]*s.k)-j0, int(b[2]*s.k)+1-i0, int(b[3]*s.k)+1-j0)
        if x1 <= 0 or y1 <= 0 or x0 >= o.shape[1] or y0 >= o.shape[0]: continue
        n = int(o[max(0, y0):y1, max(0, x0):x1].sum()); a = n/max(1, int(o.sum()))
        if n > (1. if tall else 2.)*s.k**2 and a > (.0 if tall else .125): r.append((z if isinstance(z, str) else slug, round(a, 2)))
    return r
def belongs(s, i, b):
    """beside its own opening, or drawn with a leader, and nearer to its own station than to any other"""
    gap = lambda P: float(np.hypot(np.maximum(np.maximum(b[0]-P[:, 0], P[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-P[:, 1], P[:, 1]-b[3]), 0)).min())
    G = lambda j: min([gap(M._res(np.asarray(p, float), 1.)) for p in s.cuts[j]['pol']] if j in s.cuts else [gap(np.array([m[0] for m in s.markers[j]], float))])
    own = G(i); return own <= (9. if i in s.cuts else 26.) and all(j == i or not s.markers[j] or G(j) > own for j in s.markers if s.markers[j] and gap(np.array([m[0] for m in s.markers[j]], float)) < 80)
def zh(o): return next((p[6] for p in o['p'] if p[0] == 't' and re.search('[\u4e00-\u9fff]', p[6])), next((p[6] for p in o['p'] if p[0] == 't'), ''))
def same(a, b): return max(abs(u-v) for u, v in zip(a, b)) < .06
def run(sh, k, names, W=None, d=None, pj='product.json', far=None, cuts=(), fix=frozenset()):
    """far: longest move in mm; cuts: (width, height) of the pages, no label may touch a page edge; fix: numbers of labels that found no place in an earlier pass and stay"""
    d = d or f'{M.A}data/tmp_carto/sheets/{sh}/{k}/'; s = M.Placer(json.load(open(d+pj))); s.sc = 0; s.joint = False; s.lost = collections.Counter(); s.lostn = []; s.slab = {}; s.pushed = []; s.words = []; s.cell = collections.defaultdict(list); s.stn = collections.defaultdict(list); s.network()
    L = [json.loads(l) for l in open(d+'labels.jsonl')]; W = W or models(s); todo = []
    for n_, o in enumerate(L):
        o['n'] = n_
        if o['k'] not in ('station', 'tag') or not zh(o) or names and zh(o) not in names or n_ in fix: continue
        c = covered(s, o['b'], W)
        if c: todo.append((o, c))
    ids = set()
    def group(o): ks = ('station', 'badge') if o['k'] == 'station' else ('tag',); rk = o['k'] == 'tag'; return [q for q in L if q['id'] == o['id'] and same(q['b'], o['b']) and (q['k'] in ks or q['k'] == 'leader' and (q['r'] < 35) == rk)]
    G = [(o, c, group(o)) for o, c in todo]; ids = {id(q) for _, _, g in G for q in g}; base = s.o; taken(s, [q for q in L if id(q) not in ids])
    for slug, z, (i0, j0), o, tall in W:
        h, w = s.o.shape; a, b = max(0, j0), max(0, i0); c, e = min(h, j0+o.shape[0]), min(w, i0+o.shape[1])
        if c > a and e > b: s.o[a:c, b:e][o[a-j0:c-j0, b-i0:e-i0]] |= M.HARD
    for i in range(1, 9) if cuts else ():
        s.mark((i*cuts[0]-41.5, 0, i*cuts[0]-38.5, s.H), 0); s.mark((0, i*cuts[1]-41.5, s.W, i*cuts[1]-38.5), 0)
    AR = s.arrows; jobs = [(s.acut.get(a['key']) or a['p'], a) for a in AR if s.inside(*a['p'], 4)]; new = {}; rep = []; stay = []
    for o, c, g in sorted(G, key=lambda q: (q[0]['k'] != 'station', -q[0]['r'])):
        n = len(s.out); keep = s.o.copy(); b = o['b']
        if o['k'] == 'station': s.stations(lambda x: x['id'] == o['id'])
        else:
            t = [(math.hypot(max(b[0]-p[0], 0, p[0]-b[2]), max(b[1]-p[1], 0, p[1]-b[3])), i) for i, (p, a) in enumerate(jobs) if a['station'] == o['id'] and ' / '.join(v[0] for v in s.term[a['key']] if v[0]) == zh(o)]
            if t:
                i = min(t)[1]
                for j, (p, a) in enumerate(jobs):
                    if j != i and a['station'] == o['id']: s.mark((p[0]-1.2, p[1]-1.2, p[0]+1.2, p[1]+1.2), 0)      # no sign on the arrow of another direction
                s.arrows = [jobs[i][1]]; s.tags(); s.arrows = AR
        q = [v for v in s.out[n:] if v['k'] != 'dot' and v['m'] & s.mask]; del s.out[n:]; z = [v for v in q if v['k'] == o['k']]
        for v in q: v['m'] &= s.mask
        s.o = keep; B = z and z[0]['b']; f = B and (B[2]-B[0])/(b[2]-b[0]); ok = bool(B) and f > (.69 if o['k'] == 'station' else .98) and not covered(s, B, W) and (far is None or f > .98 and math.hypot((B[0]+B[2]-b[0]-b[2])/2, (B[1]+B[3]-b[1]-b[3])/2) <= far) and (o['k'] == 'tag' or belongs(s, o['id'], B)); row = [sh, k, 'name' if o['k'] == 'station' else 'sign', (s.st[o['id']]['zh']+' → ' if o['k'] == 'tag' else '')+zh(o), ' + '.join(f'{u} {round(100*v)} %' for u, v in c), f'{round(b[0])},{round(b[1])}']
        if ok: new[id(o)] = q; taken(s, q); d_ = math.hypot((B[0]+B[2]-b[0]-b[2])/2, (B[1]+B[3]-b[1]-b[3])/2); row += [f'→ {round(B[0])},{round(B[1])}', f'{round(d_)} mm', '' if f > .98 else f'size {round(100*f)} %']
        else: row += ['no free place, stays'+(f" ({round(B[0])},{round(B[1])}: {round(math.hypot((B[0]+B[2]-b[0]-b[2])/2, (B[1]+B[3]-b[1]-b[3])/2))} mm, size {round(100*f)} %{'' if o['k'] == 'tag' or belongs(s, o['id'], B) else ', too far from its station'})" if B else '')]; stay.append(o['n'])
        rep.append(row)
    if stay: r = run(sh, k, names, W, d, pj, far, cuts, fix | set(stay)); return (*r[:3], [q for q in rep if len(q) < 8]+r[3])      # those that stay are obstacles for the others from the beginning
    for o in L: o.pop('n', None)
    for q in (q for v in new.values() for q in v): q.pop('n', None)
    N = []; done = set(); inn = {id(q): id(o) for o, _, g in G for q in g}
    for o in L:
        m = inn.get(id(o))
        if m not in new: N.append(o)
        elif m not in done: done.add(m); N += new[m]
    return L, N, W, rep
def put(f, N):
    N = json.loads(json.dumps(N, default=float)); Z = dict(area=-1, leader=1, dot=2, exit=3, platform=4, station=5, badge=6, tag=7); N.sort(key=lambda o: Z.get(o['k'], 0))
    with open(f+'.t', 'w') as h: h.writelines(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n' for o in N)
    os.replace(f+'.t', f)
def main(a):
    if a[0] == 'block': return put(a[1]+'/labels.jsonl', run('viewer', os.path.basename(a[1]), (), None, a[1]+'/', 'p.json')[1])      # name block of the viewer
    w = a[0] == 'write'; far = next((float(v[4:]) for v in a if v.startswith('far=')), None); cuts = next((tuple(map(float, v[5:].split('x'))) for v in a if v.startswith('page=')), ()); a = [v for v in a if '=' not in v]
    for t in a[w:]:
        sh, _, n = t.partition(':'); W = None; J = f'{M.A}data/tmp_carto/sheets/{sh}/labels.jsonl'
        for k in 'LR':
            L, N, W, rep = run(sh, k, set(n.split(',')) if n else (), W, far=far, cuts=cuts); [print(*r, sep=' | ') for r in rep]
            if w and any('→' in str(r[6]) for r in rep):
                put(f'{M.A}data/tmp_carto/sheets/{sh}/{k}/labels.jsonl', N)
if __name__ == '__main__': main(sys.argv[1:])
