"""retile.py   draws single tiles again after a change of the building data, with and without the change, and says what differs.
Used on 28 December for the false houses on roads (bld_hide.npy) and the grass roofs (grassroof.json). Lists: src/renderer/retile/
  groups.json  group -> [folder, kind, tiles]        todo.txt  one line per job: "new GROUP" (with the change) or "old GROUP" (without)        done.txt  finished lines

  python3 src/renderer/retile.py inputs                    folders of links with the inputs `new` and `old`
  python3 src/renderer/retile.py run [--threads 4] [--no-old] [--only TEXT] [--turn SECONDS] [--free MB]   the open lines of todo.txt, in order; can be stopped and started again
  python3 src/renderer/retile.py state                     finished and open tiles per folder
  python3 src/renderer/retile.py check FOLDER ...          new against old: pixels that differ away from the named buildings; notes which files to take over
  python3 src/renderer/retile.py table FOLDER ...          newtiles/table_FOLDER.json: per tile the files to take over and the expected boxes
  python3 src/renderer/retile.py place FOLDER ... [--go]   copies the files of the tables to out/tiles (without --go it only counts them)
Result: data/tmp_renderer/newtiles/FOLDER/{base,cut,bare,bare_cut}, comparison in newtiles/old/. FOLDER = city sheet, wall_s1 ... wall_s5, wall_far, overview.
Needs the program atlasr_final (build_fast.sh) and the frozen inputs data/tmp_renderer/snap (`./atlas.sh inputs`)."""
import glob, json, math, os, shutil, subprocess, sys, time
A = '/home/user/prd-atlas/'; T = A + 'data/tmp_renderer/'; N = T + 'newtiles/'; L = A + 'src/renderer/retile/'; I_ = T + 'retile/'; sys.path.insert(0, A + 'src/renderer')
rd = lambda f: [q.strip() for q in open(L + f) if q.strip()] if os.path.exists(L + f) else []
G = json.load(open(L + 'groups.json')); arg = sys.argv[1:]
def opt(k, d=None):
    if k not in arg: return d
    i = arg.index(k); v = arg[i+1]; del arg[i:i+2]; return v
def flag(k): return k in arg and (arg.remove(k) or True)
def inputs():
    """new = the frozen inputs with bld_hide.npy and the grass roofs; old = without both"""
    S = T + 'snap/derived/'
    for v in ('new', 'old'):
        d = I_ + v + '/'; os.makedirs(d, exist_ok=True)
        for f in os.listdir(d): os.remove(d + f)
        for f in os.listdir(S):
            if f not in ('bld_hide.npy', 'bld_attr.npy'): os.symlink(S + f, d + f)
    os.symlink(A + 'data/derived/bld_hide.npy', I_ + 'new/bld_hide.npy'); os.symlink(A + 'data/staging_edge/bld_attr.npy', I_ + 'old/bld_attr.npy')
    shutil.copy(A + 'data/staging_edge/bld_attr.npy', I_ + 'new/bld_attr.npy'); subprocess.run([sys.executable, A + 'src/renderer/grassroof.py', I_ + 'new'], check=True)
def scene(v, k):
    import part
    fo, d, ts = G[k]; j = f'{I_}{v}_{k}.json'; q = part.make(k.split('.')[0], j, [tuple(t) for t in ts], (N if v == 'new' else N + 'old/') + f'{fo}/{d}')
    if q['m_per_px'] < 1: q['look']['tone'] = 1.0      # city sheets, as newsheet.py
    q['data']['dir'] = I_ + v; json.dump(q, open(j, 'w')); return j
def run():
    th, turn, free = opt('--threads', '4'), float(opt('--turn', 1e9)), int(opt('--free', 3000)); no, only = flag('--no-old'), opt('--only', ''); t0 = time.time()
    if not os.path.exists(I_ + 'new/bld_attr.npy'): inputs()
    for l in rd('todo.txt'):
        v, k = l.split()
        if l in rd('done.txt') or only not in k or no and v == 'old': continue
        if time.time() - t0 > turn: break
        if shutil.disk_usage(A).free / 1e6 < free: sys.exit(f'less than {free} MB free')
        r = subprocess.run([T + 'atlasr_final', 'render', scene(v, k), '--threads', th, '--force'], stdout=subprocess.DEVNULL, stderr=open(I_ + 'last.log', 'w')); print(l, 'ok' if r.returncode == 0 else f'FAILED {r.returncode}, see {I_}last.log', time.strftime('%H:%M:%S'), flush=True)
        if r.returncode == 0: open(L + 'done.txt', 'a').write(l + '\n')
        subprocess.run([sys.executable, A + 'src/renderer/cache_limit.py', '3000'], stdout=subprocess.DEVNULL)
def state():
    d = set(rd('done.txt')); o = {}
    for k, (fo, kind, ts) in G.items(): q = o.setdefault((fo, kind), [0, 0]); q[0] += len(ts); q[1] += len(ts) * (('new ' + k) in d)
    for (fo, kind), (n, m) in o.items(): print(f'{fo:12s} {kind:4s} {m:4d} of {n:4d} drawn', '' if m == n else 'open: ' + ' '.join(k for k, q in G.items() if (q[0], q[1]) == (fo, kind) and 'new ' + k not in d))
def setup():
    """expected boxes: footprint with height and a shadow of 1.5 heights, plus 12 m by day and 60 m at night (lamps that stood under the false house shine again)"""
    import numpy as np, rasterio, pyarrow.parquet as pq
    if not os.path.exists(I_ + 'new/bld_attr.npy'): inputs()
    D = I_ + 'new/'; I = np.load(D + 'bld_items.npy', mmap_mode='r'); h, f = math.radians(12), math.radians(55); dem = rasterio.open(D + 'dem_10.tif'); hid = [int(i) for i in np.load(D + 'bld_hide.npy')]; g = np.load(D + 'bld_attr.npy', mmap_mode='r')['rmat']; J = json.load(open(A + 'src/renderer/grassroof.json')); nm = {}
    t = pq.read_table(A + 'data/derived/bld_ids.parquet', columns=['i', 'oid', 'csuid'], filters=[('i', 'in', [int(i) for i in np.flatnonzero((g == 13) | (g == 14))])]).to_pylist()
    for q in J: nm |= {k['i']: q['name'] for k in t if any(k[c] == q[c] for c in ('oid', 'csuid') if c in q)}
    def box(i, ex):
        x0, y0, x1, y1 = [float(I[k][i]) for k in ('x0', 'y0', 'x1', 'y1')]; ht = float(I['h'][i]); z = np.array([float(v[0]) for v in dem.sample([(x0, y0), (x1, y0), (x0, y1), (x1, y1), ((x0+x1)/2, (y0+y1)/2)])]); z = np.where(z < -50, 0, z); s = 1.5*ht+ex
        c = [(x, y) for x in (x0-s, x1+s) for y in (y0-s, y1+s)]; u = [x*math.cos(h)-y*math.sin(h) for x, y in c]; w = [(x*math.sin(h)+y*math.cos(h))*math.sin(f) for x, y in c]
        return min(u), max(u), min(w)+(z.min()-6)*math.cos(f), max(w)+(z.max()+6+ht)*math.cos(f)
    rows = hid + sorted(nm); B = {k: [box(i, e) for i in rows] for k, e in (('day', 12), ('night', 60))}
    def boxes(kind, c, r, mp):
        t = 2048*mp; o = []
        for i, (u0, u1, v0, v1) in zip(rows, B[kind]):
            x0, x1, y0, y1 = (u0+157286.4)/mp-c*2048-6, (u1+157286.4)/mp-c*2048+6, (104857.6-v1)/mp-r*2048-6, (104857.6-v0)/mp-r*2048+6
            if x1 > 0 and y1 > 0 and x0 < 2048 and y0 < 2048: o.append((nm.get(i, f'false house {i}'), [max(0, int(x0)), max(0, int(y0)), min(2048, int(x1)), min(2048, int(y1))]))
        return o
    return boxes
def mpp(k): s = json.load(open(A + f"src/renderer/scenes/{k.split('.')[0]}.json")); return s['m_per_px']
def dif(a, b):
    import numpy as np; from PIL import Image; a, b = [np.asarray(Image.open(q)).astype(int) for q in (a, b)]
    if a.shape != b.shape: return None
    m = abs(a-b); return m.max(-1) if m.ndim > 2 else m
def pics(root, fo, d, t): return {(e, os.path.basename(p)): p for e in (d, 'bare' if d == 'base' else 'bare_cut') for p in glob.glob(f'{root}{fo}/{e}/*_{t}[._]*') if p.endswith(('jpg', 'png'))}
def check():
    boxes = setup()
    for fo in arg:
        f = N + f'changed_{fo}.json'; ch = json.load(open(f)) if os.path.exists(f) else {}; look = n = 0
        for k, (q, d, ts) in G.items():
            if q != fo: continue
            for c, r in ts:
                t = f'{c}_{r}'; new, old = pics(N, fo, d, t), pics(N + 'old/', fo, d, t); mp = mpp(k)
                if not new or not old: continue
                n += 1; top = 0; l = {}; say = [f'{e}/{b} only on one side' for e, b in set(new) ^ set(old)]; line = []; by = boxes('day', c, r, mp), boxes('night', c, r, mp)
                for (e, b), p in sorted(new.items()):
                    if (e, b) not in old: continue
                    m = dif(old[e, b], p)
                    if m is None: say.append(b + ' other size'); continue
                    if m.any(): l.setdefault(e, []).append(b)
                    if not b.endswith('_z.png'): top = max(top, int(m.max()))
                    s = 2048/m.shape[1]; out = m.copy()
                    for _, (x0, y0, x1, y1) in by[b.startswith(('basen', 'cutn'))]: out[max(0, int((y0-8)/s)):int((y1+8)/s)+1, max(0, int((x0-8)/s)):int((x1+8)/s)+1] = 0
                    line.append(f"{b.replace('_'+t, '')} {int((m > 14).sum())}")
                    if (out > 4).any(): say.append(f'{e}/{b}: {int((out > 4).sum())} pixels > 4, {int((out > 14).sum())} > 14 away from the boxes')
                for e in (d, 'bare' if d == 'base' else 'bare_cut'): ch.setdefault(e, {})[t] = l.get(e, []) if top > 4 else []
                print(fo, d, t, 'nothing to see, old tile stays' if top <= 4 else ', '.join(line)); look += bool(say); [print('   !', s) for s in say]
        json.dump(ch, open(f, 'w'), indent=1); print(fo, n, 'tiles compared,', look, 'to look at')
def table():
    boxes = setup()
    for fo in arg:
        f = N + f'changed_{fo}.json'; ch = json.load(open(f)) if os.path.exists(f) else {}; o = {}
        for k, (q, d, ts) in G.items():
            if q != fo: continue
            for c, r in ts:
                t = f'{c}_{r}'; new = pics(N, fo, d, t)
                if not new: continue
                for e in (d, 'bare' if d == 'base' else 'bare_cut'):
                    l = ch.get(e, {}).get(t); a = sorted(b for x, b in new if x == e)
                    if l is None and not a: continue
                    y, z = boxes('day', c, r, mpp(k)), boxes('night', c, r, mpp(k)); o.setdefault(e, {})[t] = dict(copy=l if l is not None else a, compared=l is not None, what=[w for w, _ in y], day=[b for _, b in y], night=[b for _, b in z])
        json.dump(o, open(N + f'table_{fo}.json', 'w'), indent=1); print(fo, {e: f"{len(v)} tiles, {sum(bool(q['copy']) for q in v.values())} to take over, {sum(not q['compared'] for q in v.values())} not compared" for e, v in o.items()})
def place():
    go = flag('--go')
    for fo in arg:
        p = fo if fo in ('wall_far', 'overview') else 'wall' if fo.startswith('wall_') else 'city'; n = 0
        for e, v in json.load(open(N + f'table_{fo}.json')).items():
            for q in v.values():
                for b in q['copy']:
                    n += 1
                    if go: os.makedirs(A + f'out/tiles/{p}/{e}', exist_ok=True); shutil.copy2(f'{N}{fo}/{e}/{b}', A + f'out/tiles/{p}/{e}/{b}.new'); os.replace(A + f'out/tiles/{p}/{e}/{b}.new', A + f'out/tiles/{p}/{e}/{b}')
        print(fo, n, 'files', 'copied to' if go else 'would go to', f'out/tiles/{p}')
if __name__ == '__main__':
    c = arg.pop(0) if arg else ''
    if c in ('inputs', 'run', 'state', 'check', 'table', 'place'): globals()[c]()
    else: print(__doc__)
