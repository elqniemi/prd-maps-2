"""park.py: moves map tiles into the private storage and back, to save disk. Uses store.py. The lists stand in data/handover/park/NAME.json.
park.py out SHEET                the city tiles of a sheet that no other sheet uses; for the sheet `overview` all its tiles
park.py out NAME C0 C1           the wall tiles of columns C0 to C1 (parkdir and wall lists: NAME = wall2, wall3 ...)
park.py outdir NAME FOLDER       all files of a folder inside the project;   park.py outlist NAME FILE   the paths listed in FILE
park.py in NAME                  brings everything back; where a tile is there already or stands in two archives, the later time wins
park.py pick NAME C0 C1 R0 R1 [REGEX]    brings back only the tiles of these columns and rows, e.g. REGEX 'base/'
park.py need SECTION [list]      brings back the wall tiles that data/tmp_carto/need/wall.json names for a section
Archives of about 600 MB. Before a tile is deleted here its archive is fetched again and compared with SHA-256 and names. Changed files stay."""
import hashlib, json, os, re, sys, tarfile, time
import store
A = store.A+'/'; P = A+'data/handover/park/'; CITY = 'hk-harbour guangzhou shenzhen shenzhen-xl macau hk-shatin hk-tuenmun foshan dongguan'.split()
def cells(k):
    v = json.load(open(A+'src/carto/products/tiles.json'))['grids'].get(k, []); v = v['runs'] if isinstance(v, dict) else v
    return {(c, r) for r, a, b in v for c in range(a, b+1)}
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as g:
        while b := g.read(1 << 22): h.update(b)
    return h.hexdigest()
def base(k): return A+f"out/tiles/{'wall' if k.startswith('wall') else 'overview' if k == 'overview' else 'city'}/"      # folder of the older lists, their names are relative to it
def full(k, n):
    assert not n.startswith('/') and '..' not in n.split('/'); return A+n if n.startswith(('out/', 'data/')) else base(k)+n
def tiles(d, ok): return [os.path.relpath(f'{q}/{f}', A) for q, _, F in os.walk(d) for f in sorted(F) if (m := re.match(r'[a-z]+_(\d+)_(\d+)[._]', f)) and ok((int(m[1]), int(m[2])))]
def out(k, L):
    J = f'{P}{k}.json'; os.makedirs(P, exist_ok=True)
    if os.path.exists(J): sys.exit(f'{k} is there already: bring it in and remove {J} first, or take another name')
    if not L: sys.exit('nothing to move')
    parts = [[]]; n = 0; rec = []
    for f in L:
        if n > 6e8: parts.append([]); n = 0
        parts[-1].append(f); n += os.path.getsize(A+f)
    for i, p in enumerate(parts):
        name = f'park_{k}_{i:02d}.tar'; t = P+name; st = {f: (os.path.getsize(A+f), os.path.getmtime(A+f)) for f in p}
        with tarfile.open(t, 'w') as T: [T.add(A+f, f) for f in p]
        h = sha(t); store.up(t); os.remove(t); store.get(name, t); assert sha(t) == h, 'copy differs'
        with tarfile.open(t) as T: assert sorted(T.getnames()) == sorted(p)
        os.remove(t); rec.append(dict(name=name, sha=h, files=len(p))); json.dump(rec, open(J, 'w'))
        for f in p:
            if (os.path.getsize(A+f), os.path.getmtime(A+f)) == st[f]: os.remove(A+f)
            else: print('changed meanwhile, stays:', f)
        print(name, len(p), 'files stored, compared, removed here', time.strftime('%H:%M'), flush=True)
def back(k, want, dry=False):
    R = json.load(open(f'{P}{k}.json')) if os.path.exists(f'{P}{k}.json') else [dict(name=n, sha=q[3]) for n, q in sorted(store.rows().items()) if re.fullmatch(rf'park_{re.escape(k)}_\d+\.tar', n)]
    if not R: sys.exit(f'no archives named {k}')
    for r in R:
        os.makedirs(P, exist_ok=True); t = P+r['name']; store.get(r['name'], t); assert sha(t) == r['sha']; n = h = 0
        with tarfile.open(t) as T:
            for x in T:
                f = full(k, x.name)
                if not x.isfile() or not want(os.path.relpath(f, A)): continue
                if os.path.exists(f) and os.path.getmtime(f) > x.mtime-.001: h += 1; continue
                n += 1
                if dry: continue
                os.makedirs(os.path.dirname(f), exist_ok=True)
                with open(f+'.new', 'wb') as g, T.extractfile(x) as s:
                    while b := s.read(1 << 20): g.write(b)
                os.utime(f+'.new', (x.mtime, x.mtime)); os.replace(f+'.new', f)
        os.remove(t); print(r['name'], n, 'files', 'wanted' if dry else 'back', h, 'stay, not older here', flush=True)
def need(s, dry):
    N = json.load(open(A+'data/tmp_carto/need/wall.json'))[s]; g = lambda k: {tuple(map(int, x.split('_'))) for x in N.get(k, '').split()}
    W, NB, F = g('wall'), g('wall_night_neighbours'), g('wall_far'); FN = {(c+a, r+b) for c, r in F for a in (-1, 0, 1) for b in (-1, 0, 1)} | g('wall_far_night_neighbours')
    def want(n):
        q = re.match(r'out/tiles/(wall|wall_far)/[a-z_]+/([a-z]+)_(\d+)_(\d+)[._]', n)
        if not q: return False
        c = (int(q[3]), int(q[4])); a, b = (W, NB) if q[1] == 'wall' else (F, FN); return c in a or (c in b and q[2] == 'basen')
    for k in ('wall2', 'wall3', 'wall4', 'wall5', 'wallrest'): back(k, want, dry)
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    m, k, *x = a
    if m == 'out' and k == 'overview': out(k, sorted(os.path.relpath(f'{d}/{f}', A) for d, _, F in os.walk(base(k)) for f in F))
    elif m == 'out' and k in CITY: go = cells(k)-set().union(*[cells(q) for q in CITY if q != k]); out(k, tiles(base(k), lambda c: c in go))
    elif m == 'out' and len(x) == 2: out(k, tiles(A+'out/tiles/wall', lambda c: int(x[0]) <= c[0] <= int(x[1])))
    elif m == 'outdir': out(k, sorted(os.path.relpath(f'{d}/{f}', A) for d, _, F in os.walk(A+x[0]) for f in F))
    elif m == 'outlist': out(k, [l.strip() for l in open(x[0]) if l.strip()])
    elif m == 'in': back(k, lambda n: True)
    elif m == 'pick' and len(x) >= 4:
        c0, c1, r0, r1 = map(int, x[:4])
        back(k, lambda n: (q := re.search(r'_(\d+)_(\d+)[._]', n)) and c0 <= int(q[1]) <= c1 and r0 <= int(q[2]) <= r1 and (len(x) < 5 or re.search(x[4], n)))
    elif m == 'need': need(k, bool(x))
    else: sys.exit(__doc__)
