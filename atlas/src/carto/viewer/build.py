"""Builds the offline viewer in out/viewer (docs/carto.md).
  build.py tiles SRC…       tile pyramid from page grids named in products/layers.json (city wall wall_far overview proof); resumes
  build.py labels Z…        label levels (0…8), 'all' = every level with pictures
  build.py stations         station list, plates from out/stations, search names
  build.py fonts            font subsets of all characters in use
  build.py app              index.html, script, style, meta and tile index (run last)
  build.py thin             leaves out fine pictures that show nothing beyond the coarser level (open water); after coarse
  build.py coarse           levels that were not rendered, made from the finer ones; after the last call of tiles
VIEWER_BOX = first,last column,first,last row (tiles only); VIEWER_FREE = GB of disk that stay free (5); VIEWER_OUT = other output folder, VIEWER_Q = AVIF quality of the pictures (48)"""
import contextlib, json, os, sys, re, math, glob, collections, subprocess, shutil, numpy as np
H = os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0, H+'..')
from PIL import Image
import grade
Image.MAX_IMAGE_PIXELS = None
A = '/home/user/prd-atlas/'; OUT = os.environ.get('VIEWER_OUT', A+'out/viewer').rstrip('/')+'/'; TMP = A+'data/tmp_carto/viewer/' if 'VIEWER_OUT' not in os.environ else OUT[:-1]+'_tmp/'
SRC = json.load(open(os.environ.get('CARTO_LAYERS') or H+'../products/layers.json')); D = A+'data/derived/'
N = 512; G0 = .4; NZ = 9; U0, V0 = -157286.4, 104857.6; EXT = (22.2, 35.4, 272.2, 194.2)   # px of a tile, m/px of level 0, origin of the page grid (m), extent of the map in km from it
NETS = ('lines', 'uc', 'planned', 'rail', 'ghost', 'ghost_uc', 'ghost_planned'); RIB = NETS[:4]
ARROW = ('arrow', 'arrow_uc', 'arrow_planned')                                            # direction arrows alone, shown with openings and names
WIDE = [q+v for q in 'dn' for v in ('l', 'rail', 'planned', 'uc', 'lines', 'real0', 'real1')]     # overview levels: calm picture, wide ribbons, thin tracks
NET2 = tuple(q+v for q in 'dn' for v in NETS)                                             # the other levels: network layers for day and night
KPX = {0: 5, 1: 5, 2: 5, 3: 5, 4: 5.6, 5: 6.6, 6: 7.2, 7: 7.2, 8: 7.2}                     # css px per label mm at the level's own scale
CH = 2048                                                                                # a label file covers CH × CH px of its level
THIN = 16                                                                                # largest difference (of 255) that may be lost
Q = int(os.environ.get('VIEWER_Q', 48)); BOX = [int(v) for v in os.environ.get('VIEWER_BOX', '').split(',') if v]      # only tiles of these columns and rows: first,last,first,last
def path(l, z, x, y, e='webp'): return f'{OUT}tiles/{l}/{z}/{x}_{y}.{e}'
def where(l, z, x, y):
    """the file of a tile, '' if there is none"""
    return next((f for f in (path(l, z, x, y, 'avif'), path(l, z, x, y)) if os.path.exists(f)), '')
def drop(l, z, x, y): [os.remove(f) for f in (path(l, z, x, y, 'avif'), path(l, z, x, y)) if os.path.exists(f)]
def save(im, l, z, x, y):
    """pictures as AVIF, see-through line layers as WebP; pictures written before stay as they are until their tile changes (type of every tile in the index: `av` in meta.js)"""
    if im.mode == 'RGBA':
        a = np.asarray(im)[..., 3]
        if not a.any(): return False
        if a.min() == 255: im = im.convert('RGB')
    e = 'avif' if im.mode == 'RGB' else 'webp'; f = path(l, z, x, y, e); os.makedirs(os.path.dirname(f), exist_ok=True)
    w = f'{f}.{os.getpid()}.part'                          # two processes may meet at one tile
    im.save(w, 'AVIF', quality=Q, speed=8, max_threads=1) if e == 'avif' else im.save(w, 'WEBP', quality=86, method=3)
    os.replace(w, f); o = path(l, z, x, y, 'webp' if e == 'avif' else 'avif')
    with contextlib.suppress(FileNotFoundError): os.remove(o)
    return True
def have(L, z, e=('avif', 'webp')):
    d = f'{OUT}tiles/{L}/{z}'
    return {tuple(int(v) for v in f[:-5].split('_')) for f in os.listdir(d) if f.endswith(e)} if os.path.isdir(d) else set()
def bare(z):
    """tiles left out by thin()"""
    f = TMP+f'thin_{z}.json'; return {tuple(q) for q in json.load(open(f))} if os.path.exists(f) else set()
def dirs():
    for n, q in SRC.items():
        for s in ('base', 'cut'):
            d = q.get(s); d = d and (d if d.startswith('/') else A+d)
            if d and os.path.exists(d+'/manifest.json'): yield n, s, d, json.load(open(d+'/manifest.json'))
def ready(n, C, R):
    """tile of the last drawing (final in layers.json)"""
    f = SRC[n].get('final'); return f is None or any(a <= C <= b and c <= R <= d for a, b, c, d in f)
def nets(K, n, s, C, R, q):
    """folders to look for the ribbons of a tile, as on the sheets (tiles.py): q day or night; the city grid may lack a ribbon in net_cut"""
    if not K.net: return []
    if s == 'base': return [K.net if q == 'n' else K.netd]
    if not (K.ready(C, R) and K.netc): return []
    return [K.netc if q == 'n' else K.netcd]+([K.net] if n == 'city' else [])
def tube(g, b, l, ok=False, night=0):
    """tubes of the underground lines without arrows, as dense as on the sheets, or the arrows alone"""
    from tiles import plain, trace, steel, _png
    A = _png(g) if os.path.exists(g) else None; P = (_png(b) if ok else plain(g, b)) if b and os.path.exists(b) else np.zeros_like(A) if b and A is not None else A
    if P is None: return None
    if l[:5] == 'arrow':
        if A is None or not b: return None
        O = A.copy(); O[(np.abs(A.astype('i2')-P).max(-1) <= 6) | (A[..., 3] < 60)] = 0; return Image.fromarray(O)
    P = P.copy(); m = P[..., 3] > 0; (l != 'ghost' and not night and m.any() and steel(P, m)); P[m, 3] = np.minimum(P[m, 3]*(trace(P[m, :3], night)*2), 255); return Image.fromarray(P)
def tiles(names):
    from tiles import Layers, lift, age
    done = collections.defaultdict(set)
    def mark(f, L, ids): os.makedirs(os.path.dirname(f), exist_ok=True); w = f'{f}.{os.getpid()}.part'; json.dump(dict(L=L, ids=ids), open(w, 'w')); os.replace(w, f)
    for n, s, d, m in sorted(dirs(), key=lambda q: q[3]['m_per_px']):
        if n not in names: continue
        K = Layers(n); K.store = n == 'overview'; lift.ON = n not in lift.NOT; SLOTS = [('d', f'{s}'), ('n', f'{s}n')]+[(q, q) for q in (NET2+ARROW if n != 'overview' else ())]
        g = m['m_per_px']; z = round(math.log2(g/G0)); c = m['camera']; T = m['tile']; ox, oy = (c['u0']-U0)/g/N, (V0-c['v0'])/g/N
        assert abs(ox-round(ox)) < 1e-4 and abs(oy-round(oy)) < 1e-4 and T % N == 0, 'grid origin must be a multiple of 512 px'
        ox, oy, k = round(ox), round(oy), T//N; b = 'b' if s == 'base' else 'c'; t0 = 0; low = have(b+'d', z-1) | bare(z-1) if n.endswith('far') else set()
        for f in sorted(glob.glob(f'{d}/{s}_*.jpg')):
            r = re.match(rf'{s}_(-?\d+)_(-?\d+)\.jpg$', os.path.basename(f))
            if not r: continue
            C, R = int(r[1]), int(r[2])
            if BOX and not (BOX[0] <= C <= BOX[1] and BOX[2] <= R <= BOX[3]): continue
            if shutil.disk_usage(OUT).free < float(os.environ.get('VIEWER_FREE', 5))*1e9: sys.exit('stopped: too little free disk; run again to go on')
            ids = [(i, j) for j in range(k) for i in range(k)]
            if low: ids = [(i, j) for i, j in ids if not all((2*(ox+C*k+i)+e, 2*(oy+R*k+j)+h) in low for e in (0, 1) for h in (0, 1))]      # a finer picture exists
            for l, e in SLOTS:
                L = b+l; y = l[1:] if l in NET2 else l; night = l[0] == 'n'; rib = l in NET2 and y in RIB
                if l in ('d', 'n'): e = f'{d}/{e}_{C}_{R}.jpg'
                elif rib: e = next((v for v in (f'{w}/{y}_{C}_{R}.png' for w in nets(K, n, s, C, R, l[0]) or [d]) if os.path.exists(v)), '')
                else: e = f"{d}/{y.replace('arrow', 'ghost')}_{C}_{R}.png"
                bd = not rib and l not in ('d', 'n') and K.bare.get(s); bd = bd and f'{bd}/{os.path.basename(e)}'
                if not os.path.exists(e) and not (bd and os.path.exists(bd)): continue
                P = [(ox+C*k+i, oy+R*k+j) for i, j in ids]; done[L, z].update(P); mk = TMP+f'mark/{L}/{z}_{C}_{R}_{n}'
                G = grade.of(n) if l in ('d', 'n') else None; new = max([age(v) for v in (e, bd) if v and os.path.exists(v)]+([os.path.getmtime(grade.OUT+'overview/meta.json'), os.path.getmtime(H+'../products/grade.json')] if G else []))
                if os.path.exists(mk) and os.path.getmtime(mk) >= new: continue
                if l in ('d', 'n'): im = Image.fromarray(K.graded(G, d, s, e, C, R, night)) if G else Image.fromarray(np.asarray(K.border(np.asarray(Image.open(e).convert('RGB')), C, R, night)))      # same picture as on the sheets
                elif rib: im = Image.open(e).convert('RGBA'); im = Image.fromarray(lift.ribbon(np.asarray(im))) if night and lift.ON else im
                else: im = tube(e, bd, y, ready(n, C, R), night) or Image.new('RGBA', (T, T))
                for i, j in ids:
                    if not save(im.crop((i*N, j*N, i*N+N, j*N+N)), L, z, ox+C*k+i, oy+R*k+j): drop(L, z, ox+C*k+i, oy+R*k+j)
                mark(mk, [L], P); t0 += 1
            if n == 'overview':
                for q in 'dn':
                    e = K.net if q == 'n' else K.netd; mk = TMP+f'mark/wide{q}/{z}_{C}_{R}'; new = max(age(v) for v in [f, H+'../products/grade_lines.json', K.tracks, *[f'{e}/{y}_{C}_{R}.png' for y in NETS[:3]+('rail',) if os.path.exists(f'{e}/{y}_{C}_{R}.png')]])
                    P_ = [(ox+C*k+i, oy+R*k+j) for i, j in ids]; W_ = ['b'+v for v in (WIDE[:7] if q == 'd' else WIDE[7:])]; [done[v, z].update(P_) for v in W_]
                    if os.path.exists(mk) and os.path.getmtime(mk) >= new: continue
                    P = K.split(C, R, q == 'n')
                    for v in ('l', 'rail', 'planned', 'uc', 'lines', 'real0', 'real1'):
                        for i, j in ids:
                            p = 'b'+q+v, z, ox+C*k+i, oy+R*k+j
                            if v not in P or not save(Image.fromarray(P[v][j*N:j*N+N, i*N:i*N+N]), *p): drop(*p)
                    mark(mk, W_, P_); t0 += 1
        print(n, s, 'level', z, 'new files', t0, flush=True)
def coarse():
    """coarser levels from finer ones where nothing was rendered; an opened tile takes missing quarters from the plain picture"""
    done = collections.defaultdict(set)                                                   # layer, z → rendered tiles, also those whose sources have been deleted since
    for f in glob.glob(TMP+'mark/*/*'):
        v = json.load(open(f)); z = int(os.path.basename(f).split('_')[0]); [done[L, z].update(map(tuple, v['ids'])) for L in v['L']]
    for z in range(1, NZ):
        for b in 'bc' if z < 4 else 'b':                                                   # openings are too small for the overview levels
            pics = {(x//2, y//2) for x, y in have(b+'d', z-1)}-done[b+'d', z]
            for l in ('d', 'n')+NET2+ARROW+tuple(v for v in WIDE if b == 'b' and z > 4 and v not in NET2):
                L = b+l
                for x, y in sorted(pics):
                    p = where(L, z, x, y); mt = 0; k4 = []
                    for j in (0, 1):
                        for i in (0, 1):
                            q = where(L, z-1, 2*x+i, 2*y+j)
                            if b == 'c' and not where('cd', z-1, 2*x+i, 2*y+j): q = where('b'+l, z-1, 2*x+i, 2*y+j)
                            if q: k4.append((i, j, q)); mt = max(mt, os.path.getmtime(q))
                    if not k4 or (p and os.path.getmtime(p) >= mt): continue
                    im = (seen('b'+l, z, x, y) if l in ('d', 'n') and len(k4) < 4 else None) or Image.new('RGBA', (2*N, 2*N))      # quarters left out by thin() or outside the finer grid
                    for i, j, q in k4: im.paste(Image.open(q).convert('RGBA'), (i*N, j*N))
                    save(im.resize((N, N), Image.LANCZOS if l in ('d', 'n', 'dl', 'nl') else Image.BOX), L, z, x, y)
        print('level', z, {L: len(have(L, z)) for L in ('bd', 'cd', 'bdlines')}, flush=True)
def seen(l, z, x, y):
    """what the viewer shows at a place from the picture that exists there or a coarser one, twice enlarged"""
    for k in range(NZ-z):
        f = where(l, z+k, x >> k, y >> k); s = N/2**k; a, b = (x-(x >> k << k))*s, (y-(y >> k << k))*s
        if f: return Image.open(f).convert('RGBA').resize((2*N, 2*N), Image.LANCZOS, box=(a, b, a+s, b+s))
def thin():
    """leaves out the finest pictures of open water: day and night differ from the enlarged coarser picture by less than the eye sees, and no line layer lies on them; that picture must have been made from them"""
    from PIL import ImageFilter
    for z in (0, 1, 2):
        done = {tuple(q) for f in glob.glob(TMP+f'mark/bd/{z+1}_*') for q in json.load(open(f))['ids']}; T = have('bd', z)-have('cd', z); kids = {(x//2, y//2) for x, y in have('bd', z-1)} if z else set(); ln = kids.union(*(have('b'+l, z) for l in NET2+ARROW)); up = have('bd', z+1); out = bare(z)-T; n = 0; m = TMP+f'thin_seen_{z}.json'; seen_ = json.load(open(m)) if os.path.exists(m) else {}; k_ = 0      # pictures that stay, with the time of both: not compared again
        for x, y in sorted(T-ln):
            if (x//2, y//2) not in up or (x//2, y//2) in done: continue
            tm = [round(os.path.getmtime(w), 1) for l in ('bd', 'bn') for w in (where(l, z, x, y), where(l, z+1, x//2, y//2)) if w]
            if seen_.get(f'{x}_{y}') == tm: continue
            for l in ('bd', 'bn'):
                f, g = where(l, z, x, y), where(l, z+1, x//2, y//2)
                if not f or not g: break
                a = Image.open(f).convert('RGB'); c = Image.open(g).convert('RGB').crop((x % 2*N//2, y % 2*N//2, x % 2*N//2+N//2, y % 2*N//2+N//2)).resize((N, N), Image.BILINEAR); d = np.abs(np.asarray(a, 'i2')-np.asarray(c, 'i2')).max(-1)
                if np.percentile(d, 99.9) > THIN:
                    seen_[f'{x}_{y}'] = tm; k_ += 1
                    if k_ % 500 == 0: json.dump(seen_, open(m+'.t', 'w')); os.replace(m+'.t', m)
                    break
            else: [drop(l, z, x, y) for l in ('bd', 'bn')]; out.add((x, y)); n += 1
        json.dump(seen_, open(m+'.t', 'w')); os.replace(m+'.t', m); json.dump(sorted(out), open(TMP+f'thin_{z}.json', 'w')); print('level', z, 'left out', n, 'in all', len(out), 'kept', len(T)-n, flush=True)
SHEETS = (258, 279, 175, 190), (225, 255, 148, 169), (126, 147, 106, 120), (188, 198, 202, 216), (262, 271, 163, 176), (237, 246, 167, 180), (111, 121, 121, 135), (191, 205, 106, 116)      # city sheets in the order in which their names go first: columns, rows of 819.2 m
def windows(z):
    """label windows of a level, page m from the grid origin: whole region from level 2, blocks with pictures below"""
    if z >= 2:
        e = [v*1000 for v in EXT]; b = {2: 40000., 3: 80000.}.get(z)
        if not b: return [('all', *e)]
        nx, ny = math.ceil((e[2]-e[0])/b), math.ceil((e[3]-e[1])/b); X, Y = np.linspace(e[0], e[2], nx+1), np.linspace(e[1], e[3], ny+1); t = N*G0*2**z; pic = have('bd', z) | bare(z)
        full = lambda q: any(x*t < q[2] and (x+1)*t > q[0] and y*t < q[3] and (y+1)*t > q[1] for x, y in pic)          # blocks without a picture need no names
        return [q for q in ((f'{i}_{j}', *map(float, (X[i], Y[j], X[i+1], Y[j+1]))) for j in range(ny) for i in range(nx)) if full(q[1:])]
    s = N*4*G0; cells = {(x*2**z//4, y*2**z//4) for x, y in have('bd', z) | bare(z)}; out = []; at = lambda c, w: round(w[1]/s) <= c[0] < round(w[3]/s) and round(w[2]/s) <= c[1] < round(w[4]/s)
    for c0, c1, r0, r1 in SHEETS:                                                              # one window per sheet: a sheet that comes later beside another one leaves the block of that one as it is
        g = np.array(sorted(c for c in cells if c0-1 <= c[0] <= c1+1 and r0-1 <= c[1] <= r1+1 and not any(at(c, w) for w in out)))
        if len(g): out.append((f'w{g[0][0]}_{g[0][1]}', *(float(v) for v in (g[:, 0].min()*s, g[:, 1].min()*s, (g[:, 0].max()+1)*s, (g[:, 1].max()+1)*s))))
    return out
def layer_dirs(z):
    """height maps for hiding names behind buildings: the grid nearest in scale, then the one with most tiles"""
    best = {}
    for n, s, d, m in dirs(): n.endswith('_far') or best.setdefault(s, []).append((abs(math.log2(m['m_per_px']/(G0*2**z))), -len(glob.glob(d+f'/{s}_*_z.png')), d))
    return {s: sorted(v)[0][2] for s, v in best.items()}
def newest(ds, far, x0, y0, x1, y1):
    """time of the youngest height map inside a window (page m from the grid origin)"""
    from tiles import age
    t = 0
    for d in {*ds, *far}:
        m = json.load(open(d+'/manifest.json')); g = m['m_per_px']*m['tile']; a, b = U0-m['camera']['u0'], m['camera']['v0']-V0
        for f in os.scandir(d):
            q = re.match(r'[a-z]+_(-?\d+)_(-?\d+)_z\.png$', f.name)
            if q and (int(q[1])+1)*g > x0+a and int(q[1])*g < x1+a and (int(q[2])+1)*g > y0+b and int(q[2])*g < y1+b: t = max(t, age(f.path))
    return t
def labels(zs):
    for z in [z for z in range(NZ) if have('bd', z)] if zs == ['all'] else [int(z) for z in zs]:
        g = G0*2**z; K = KPX[z]; S = g*K; o = OUT+f'labels/{z}/'; ch = collections.defaultdict(list); sp = CH*g
        kept = Kept(); mg = 60*S                                                               # blocks overlap by 60 mm; a label belongs to the block that holds its centre
        for n, a0, b0, a1, b1 in windows(z):
            x0, y0, x1, y1 = (a0-mg, b0-mg, a1+mg, b1+mg) if z in (2, 3) else (a0, b0, a1, b1); w = TMP+f'l{z}_{n}'; os.makedirs(w, exist_ok=True)
            X, Y = x0/S, y0/S; new = []; J = []
            far = [d for q, _, d, _ in dirs() if q == 'wall_far'] if z in (2, 3) else []; new_ = newest(layer_dirs(z).values(), far, x0, y0, x1, y1)
            for i, e in enumerate((dict(modes=7), dict(modes=8, quiet=1)) if z < 5 else ({},)):              # without lines and openings: only few names, as on the sheets
                got = TMP+f'blocks/{z}_{n}_{i}.jsonl'                                          # a placed block stays valid until a height map in it changes; NAMES_NEW=1 places all again
                if os.path.exists(got) and os.path.getmtime(got) > new_ and not os.environ.get('NAMES_NEW'): J += [l for l in open(got)]; continue
                json.dump(dict(camera=dict(heading=12, phi=55, S=S, ve=1., u0=U0+x0, v0=V0-y0), size_mm=[(x1-x0)/S, (y1-y0)/S], ribbon_mm=2.4 if z < 5 else 1., grid_mm=.3, layers=layer_dirs(z), heights=far, screen=1, out=w, **e), open(w+'/p.json', 'w'))
                subprocess.run([H+'../run.sh', 'place.py', w+'/p.json'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); z < 2 and not i and subprocess.run([H+'../run.sh', 'free.py', 'block', w], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); J += [l for l in open(w+'/labels.jsonl')]; os.makedirs(TMP+'blocks', exist_ok=True); shutil.copy(w+'/labels.jsonl', got+'.t'); os.replace(got+'.t', got); print('block', z, n, i, flush=True)
            for l in J:
                q = json.loads(l)
                if z >= 4 and (q['k'] == 'tag' or q['k'] == 'leader' and q['m'] == 4): continue                                      # direction signs only where the openings show
                b = [round(v+d, 2) for v, d in zip(q['b'], (X, Y, X, Y))]; cx, cy = (b[0]+b[2])/2*S, (b[1]+b[3])/2*S
                if a0 <= cx < a1 and b0 <= cy < b1 and kept.ok(q, b): new.append((q, b)); ch[int(cx//sp), int(cy//sp)].append([q['m'], q['pl'], q['k'], q['id'], b, shift(q['p'], X, Y)])
            kept.add(new); shutil.rmtree(w)
        shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
        for (cx, cy), v in ch.items(): open(o+f'{cx}_{cy}.js', 'w').write(f'LB({z},{cx},{cy},'+json.dumps(v, ensure_ascii=False, separators=(',', ':'))+')')
        json.dump(sorted(ch), open(TMP+f'labels_{z}.json', 'w')); print('labels', z, 'S', S, sum(map(len, ch.values())), 'files', len(ch), flush=True)
class Kept:
    """labels of earlier blocks: no second copy of a station, no overlap across a block edge"""
    def __init__(s): s.id = set(); s.g = collections.defaultdict(list)
    def cells(s, b): return ((i, j) for i in range(int(b[0]//50), int(b[2]//50)+1) for j in range(int(b[1]//50), int(b[3]//50)+1))
    def ok(s, q, b):
        if q['id'] and (q['k'], q['id'], json.dumps(q['m'])) in s.id: return False
        return q['k'] in ('leader', 'dot') or not any(c[0] < b[2] and c[2] > b[0] and c[1] < b[3] and c[3] > b[1] for e in s.cells(b) for m, c in s.g[e] if m & q['m'])
    def add(s, new):
        for q, b in new:
            if q['id'] and q['k'] == 'station': s.id.add((q['k'], q['id'], json.dumps(q['m'])))
            for e in s.cells(b): s.g[e].append((q['m'], b))
def shift(P, X, Y):
    r = lambda v: round(v, 2); O = []
    for p in P:
        p = list(p); k = p[0]
        if k in 'trc': p[1] = r(p[1]+X); p[2] = r(p[2]+Y)
        elif k == 'l': p[3] = [[r(a+X), r(b+Y)] for a, b in p[3]]
        elif k == 'p': p[4] = [[r(a+X), r(b+Y)] for a, b in p[4]]
        elif k == 'g': p[8] = [[r(a+X), r(b+Y), round(c, 3)] for a, b, c in p[8]]
        O.append(p)
    return O
def stations():
    sys.path.insert(0, A+'src/common'); from proj import Camera
    from text import full
    import pyarrow.parquet as pq
    cam = Camera(12, 55, 1., 1., U0, V0); from place import rail; T = rail(); L = {l['id']: l for l in T['lines']}; os.makedirs(OUT+'plates', exist_ok=True); os.makedirs(OUT+'data', exist_ok=True); P = {}
    t0 = os.path.getmtime(A+'data/stations/plates_since')                                  # plates of the finished series alone: newer than its start stamp and in full width
    for f in sorted(glob.glob(A+'out/stations/*.pdf')):                                     # 4000 px wide: small type stays readable, the full picture is in the PDF
        n = os.path.basename(f)[:-4]; g = OUT+f'plates/{n}.webp'
        if os.path.getmtime(f) <= t0: os.path.exists(g) and os.remove(g); continue
        if not os.path.exists(g) or os.path.getmtime(g) < os.path.getmtime(f):
            w = TMP+'plate'; subprocess.run(['pdftoppm', '-singlefile', '-scale-to-x', '4000', '-scale-to-y', '-1', f, w], check=True); Image.open(w+'.ppm').save(g+'.part', 'WEBP', quality=78, method=4); os.replace(g+'.part', g); os.remove(w+'.ppm')
        P[n] = Image.open(g).size
    S = []
    for s in T['stations']:
        u, v = (float(q) for q in cam.page(*s['xy'], s['ground'] or 0)); ls = []; slug = None
        for l in s['lines']:
            q = L[l['line']]; slug = slug or (l.get('slug') if l.get('slug') in P else None); e = [q['badge'] or '', full(q['colour'] or '#666666'), l['status'], q['zh'], q['en'], []]
            for k in l.get('leaving') or []:
                t = [k['term_zh'], k['term_en']]
                if t not in e[5] and k['term'] != s['id']: e[5].append(t)
            if not any(w[0] == e[0] and w[3] == e[3] for w in ls): ls.append(e)
        S.append([s['id'], s['zh'], s['en'], round(u), round(-v), s['status'], ls, slug])
    R = []; KD = dict(city=0, district=0, airport=0, town=60, bld=60, peak=50, attraction=44, museum=44, island=40, park=50)
    from place import Placer
    for r in Placer.tidy(Placer, pq.read_table(D+'carto_pts.parquet').to_pylist()+pq.read_table(D+'carto_isl.parquet').to_pylist()):
        if r['kind'] in KD and r['rank'] >= KD[r['kind']] and (r['kind'] != 'bld' or r['src'] == 'model'):
            u, v = cam.page(r['x'], r['y'], 0); x, y = float(u), -float(v)
            if EXT[0] < x/1000 < EXT[2] and EXT[1] < y/1000 < EXT[3]: R.append([r['zh'] or '', r['en'] or '', round(x), round(y), r['kind'], 1 if r['reg'] else 0])
    open(OUT+'data/stations.js', 'w').write('ST='+json.dumps(S, ensure_ascii=False, separators=(',', ':'))+';PL='+json.dumps(P)+';PN='+json.dumps(R, ensure_ascii=False, separators=(',', ':'))); print(len(S), 'stations', len(P), 'plates', len(R), 'names')
def fonts():
    from fontTools import subset
    from fontTools.ttLib import TTCollection
    t = set(map(chr, range(32, 383))) | set('…–—·•‘’“”「」（）、。▲→←×')
    for f in glob.glob(OUT+'labels/*/*.js')+[OUT+'data/stations.js', H+'index.html', H+'app.js']: t |= set(open(f).read())
    os.makedirs(OUT+'fonts', exist_ok=True)
    for reg, n in ((1, 'HK'), (0, 'SC')):
        for w, name in (('R', 'Regular'), ('M', 'Medium'), ('B', 'Bold')):
            f = TTCollection(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc', lazy=True).fonts[4 if reg else 2]; o = subset.Options(); o.flavor = 'woff2'; o.layout_features = []; o.hinting = False
            s = subset.Subsetter(o); s.populate(text=''.join(t)); s.subset(f); subset.save_font(f, OUT+f'fonts/{n}-{w}.woff2', o); print(n, w, os.path.getsize(OUT+f'fonts/{n}-{w}.woff2')//1024, 'KB', flush=True)
def app():
    from text import TOK
    from sheet import CREDIT, CREDIT_N, VOID
    ix = {}; av = {}
    for I, L, z, e in [(I, L, z, e) for I, e in ((ix, ('avif', 'webp')), (av, 'avif')) for L in sorted(os.listdir(OUT+'tiles')) for z in range(NZ)]:
        rows = collections.defaultdict(list); q = {}
        for x, y in have(L, z, e): rows[y].append(x)
        for y, v in rows.items():
            r = []
            for x in sorted(v):
                if r and r[-1][1] == x-1: r[-1][1] = x
                else: r.append([x, x])
            q[y] = r
        if q: I.setdefault(L, {})[z] = q
    lb = {z: ['%d_%d' % tuple(c) for c in json.load(open(TMP+f'labels_{z}.json'))] for z in range(NZ) if os.path.isdir(OUT+f'labels/{z}') and os.path.exists(TMP+f'labels_{z}.json')}
    M = dict(n=N, g0=G0, nz=NZ, ext=[v*1000 for v in EXT], kpx=KPX, ch=CH, tok=TOK, credit=' · '.join(CREDIT), creditn=CREDIT_N, void=VOID, ix=ix, av=av, lb=lb)
    open(OUT+'data/meta.js', 'w').write('M='+json.dumps(M, ensure_ascii=False, separators=(',', ':')))
    for f in ('index.html', 'app.js', 'style.css'): shutil.copy(H+f, OUT+f)
    n = b = 0
    for d, _, fs in os.walk(OUT):
        for f in fs: n += 1; b += os.path.getsize(d+'/'+f)
    print(n, 'files', round(b/1e6, 1), 'MB')
if __name__ == '__main__':
    a = sys.argv[1]
    if a in ('tiles', 'labels'): dict(tiles=tiles, labels=labels)[a](sys.argv[2:])
    else: dict(coarse=coarse, thin=thin, stations=stations, fonts=fonts, app=app)[a]()
