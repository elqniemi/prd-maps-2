"""Names of the picture without lines and openings: districts and quarters, islands, bays and straits, main summits, stations. Few and small, beside the towers, never on a landmark."""
import json, math, os, re, collections, numpy as np, numba as nb
import place as M
from text import width, adv
from proj import ll2xy
A = M.A; STEP = (62, 40, 25, 19, 12.5); Z = .6                      # letters of area names as in place.py, times Z
@nb.njit(cache=True)
def _tri(o, X, Y, F, bit):
    """covers triangles given in cells"""
    H, W = o.shape
    for k in range(len(F)):
        a, b, c = F[k]; x0, x1, x2, y0, y1, y2 = X[a], X[b], X[c], Y[a], Y[b], Y[c]
        l = max(0, int(min(x0, x1, x2))); r = min(W-1, int(max(x0, x1, x2))); t = max(0, int(min(y0, y1, y2))); u = min(H-1, int(max(y0, y1, y2)))
        if r < l or u < t: continue
        if (r-l)*(u-t) <= 2:
            for j in range(t, u+1):
                for i in range(l, r+1): o[j, i] |= bit
            continue
        d = (x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d) < 1e-9: continue
        for j in range(t, u+1):
            for i in range(l, r+1):
                p = i+.5; q = j+.5; v = ((p-x0)*(y2-y0)-(x2-x0)*(q-y0))/d; w = ((x1-x0)*(q-y0)-(p-x0)*(y1-y0))/d
                if v >= -.05 and w >= -.05 and v+w <= 1.05: o[j, i] |= bit
def landmarks(s, o, bit):
    """outlines of all landmark models as they stand in the picture; o has the cells of s.o"""
    n = 0
    for f in ('hk', 'gz', 'sz'):
        for m in json.load(open(A+f'data/models/index_{f}.json')):
            if m.get('kind') == 'tile' or m['slug'].startswith('hk_tile'): continue          # whole blocks of the city, not single buildings
            x, y = ll2xy(m['lon'], m['lat'])
            if not (s.bb[0]-1500 < x < s.bb[2]+1500 and s.bb[1]-1500 < y < s.bb[3]+1500): continue
            z = m.get('z0'); z = 0. if z is None and m.get('zref') == 'msl' else float(s.G(x, y)[0]) if z is None else z; q = np.load(f"{A}data/models/{m['slug']}.npz"); v = q['v'].astype('f8'); X, Y = s.pg(v[:, 0]+x, v[:, 1]+y, v[:, 2]+z)
            if X.max() < 0 or Y.max() < 0 or X.min() > s.W or Y.min() > s.H: continue
            _tri(o, X*s.k, Y*s.k, q['f'].astype('i8'), bit); n += 1
    return n
class Tall:
    """share of the page covered by houses: surface more than 14 m above the ground"""
    def __init__(s, P, e=1.6):
        s.e = e; w, h = int(P.W/e)+1, int(P.H/e)+1; X, Y = np.meshgrid((np.arange(w)+.5)*e, (np.arange(h)+.5)*e); T = np.zeros((h, w), 'f4')
        for a in range(0, h, 64):
            x, y = X[a:a+64].ravel(), Y[a:a+64].ravel(); z = np.nan_to_num(P.zb.look(x, y), nan=0.); z[z > 9e3] = 0.; g = P.G(*P.cam.ground(P.cam.u0+x*P.S, P.cam.v0-y*P.S, z)); T[a:a+64] = ((z-g) > 14).reshape(-1, w)
        s.c = np.pad(T, ((1, 0), (1, 0))).cumsum(0).cumsum(1); s.h, s.w = h, w
    def __call__(s, b):
        i0, j0, i1, j1 = (int(np.clip(round(v/s.e), 0, m)) for v, m in zip(b, (s.w, s.h, s.w, s.h))); i1 = max(i1, i0+1); j1 = max(j1, j0+1); i1, j1 = min(i1, s.w), min(j1, s.h); i0, j0 = min(i0, i1-1), min(j0, j1-1)
        return float(s.c[j1, i1]-s.c[j0, i1]-s.c[j1, i0]+s.c[j0, i0])/((j1-j0)*(i1-i0))
def soft(t):
    """a line of small type with a soft edge in place of a plate"""
    x, y, h, w, reg, tx, c = t; return [['t', x, y, h, w, reg, tx, 'none', round(h*.30, 3), 'calm1'], ['t', x, y, h, w, reg, tx, 'none', round(h*.17, 3), 'calm2'], ['t', x, y, h, w, reg, tx, c, 0, None]]
def two(zh, en, h, reg, c, cx, cy, al, extra=None):
    """small two-line name; al 0 left, .5 centred, 1 right of cx; cy is the middle"""
    R = [(zh, h, 'B')] if zh else []; R += [(' '.join(v for v in (en, extra) if v), h*(.68 if zh else .8), 'M')] if en or extra else []; w = max(width(t, q, reg, k) for t, q, k in R); H = sum(q*1.12 for _, q, _ in R); x0 = cx-al*w; y = cy-H/2; pr = []
    for t, q, k in R: pr += soft((round(x0+al*(w-width(t, q, reg, k)), 3), round(y+q*.9, 3), round(q, 3), k, reg, t, c)); y += q*1.12
    return pr, (x0, cy-H/2, x0+w, cy+H/2)
def stations(s, T):
    h0 = M.at((3.3, 2.9, 2.), s.S); n = 0; miss = []; todo = [x for i, x in s.st.items() if i in s.markers and any(s.inside(*m[0], -3) for m in s.markers[i])]; tram = lambda x: all(s.lines[l['line']]['cls'] in ('lrt', 'tram', 'apm') for l in x['lines']); todo.sort(key=lambda x: (tram(x), 'OUP'.index(x['status']), -M.nl(x), x['id'])); at = {}
    for x in todo:                                 # one dot, on the stop nearest to the middle of the station
        E = s.core[x['id']]; Q = np.array([p for e in E for p in e]); q = Q[np.hypot(*(Q-Q.mean(0)).T).argmin()]; at[x['id']] = q = (float(q[0]), float(q[1])); r = 1.15*(.75 if tram(x) else 1); s.mark((q[0]-r, q[1]-r, q[0]+r, q[1]+r), .2)
    s.at = at
    for x in todo:
        q = at[x['id']]; r = 1.15*(.75 if tram(x) else 1); h = h0*(.82 if tram(x) else 1.1 if M.nl(x) > 1 else 1); reg = s.reg(x); pl = 1 if x['status'] == 'P' else 0; c = 'ink' if x['status'] == 'O' else 'soft'; best = None
        s.put('dot', [['c', *q, r, 'black' if c == 'ink' else 'mark', None, 0], ['c', *q, r*.62, 'white' if c == 'ink' else 'markc', None, 0]], (q[0]-r, q[1]-r, q[0]+r, q[1]+r), pl=pl, id=x['id'], rank=60)
        for f, D in ((1, (.7, 1.6, 3., 5.)), (.85, (.7, 1.6, 3., 5., 7.5)), (.85, (10., 13., 16., 20., 25., 31.))):
            for d in D:
                for dx, dy, al in ((1, 0, 0), (-1, 0, 1), (0, 1, .5), (0, -1, .5), (.75, .7, 0), (.75, -.7, 0), (-.75, .7, 1), (-.75, -.7, 1)):
                    pr, b = two(x['zh'], x['en'], h*f, reg, c, 0, 0, al); H = b[3]-b[1]; pr, b = two(x['zh'], x['en'], h*f, reg, c, q[0]+dx*(r+d), q[1]+dy*(r+d+H/2), al); t = s.test(b, .5)
                    if t[0]: continue
                    k = d*.35+2.2*T(b)+.8*t[1]+(.25 if dx < 0 else .15 if not dx else 0)
                    if best is None or k < best[0]: best = k, pr, b, d
            if best: break
        if not best: miss.append(x['zh']); continue
        _, pr, b, d = best; s.mark(b, .6)
        if d > 4: e = (min(max(q[0], b[0]), b[2]), min(max(q[1], b[1]+.4), b[3]-.4)); l = math.dist(q, e); a = [round(q[0]+(e[0]-q[0])*r/l, 3), round(q[1]+(e[1]-q[1])*r/l, 3)]; pr = [['l', 'calm2', .6, [a, [*e]]], ['l', 'edge', .2, [a, [*e]]]]+pr
        s.put('station', pr, b, pl=pl, id=x['id'], rank=40); n += 1
        for t in (x['zh'], x['en']): t and s.stn[t].append(((b[0]+b[2])/2, (b[1]+b[3])/2))
    print('quiet stations', n, 'without room', miss)
def areas(s, P, T):
    J = s.area_list(P); done = []; miss = []; hand = {q[0] for q in M.AREA.get(s.c.get('areas'), ())}; sm = [r for r in P if r['kind'] == 'peak']
    for t, zh, en, wet, r, x, y in sorted(J, key=lambda q: (q[0], q[1] in M.AREA_DOWN)):
        if any(zh == q[0] and (math.hypot(q[1]-x, q[2]-y) < 500 or zh in hand) for q in done if r) or re.search('避風塘|避风塘|水道|裝卸', zh): continue
        if t > 2 and (s.sdup(zh, en, x, y) or any(zh == q['zh'] and math.dist((x, y), q['p']) < 300 for q in sm)): continue        # the station or the summit says it
        own = [q for i, q in s.at.items() if s.st[i]['zh'] == zh]; far = np.array([q for i, q in s.at.items() if s.st[i]['zh'] != zh] or [(1e6, 1e6)]); reg = 1 if (r['reg'] if r else s.c.get('areas', '')[:2] in ('hk', 'ma')) else 0; best = None; c1 = 'areaw' if wet else 'area'; rr = (420 if wet else (330, 260, 110, 90, 60)[t])*(.6 if s.c.get('screen') else 1); rg = min(rr, s.home.reach(r)) if r else rr; lim = 9 if t < 2 else (.75, .4, .1)[t-2]
        for f in ((1, .82, .7) if t < 3 else (1, .85))+(((.55, .4, .3) if t < 3 else (.7, .55, .45)) if wet or s.S > 12 else ()):
            h = (46 if wet and t == 1 else STEP[t])*f*Z*(.38 if s.c.get('screen') else 1); h2 = h*.52; sz, se = h*.34, h2*.08; wz = sum(adv(zh, reg, 'B'))*h+sz*(len(zh)-1); we = sum(adv(en, reg, 'M'))*h2+se*(len(en)-1); w = max(wz, we); H = h+h2*1.25
            for i in range(-16, 17):
                for j in range(-16, 17):
                    dx, dy = rg*i/16, rg*j/16*.8; c = math.hypot(dx, dy)/rr*1.6
                    if best and c > best[0] or c > 1.6: continue
                    b = (x+dx-w/2, y+dy-H/2, x+dx+w/2, y+dy+H/2)
                    if any(b[0]-h*1.5 < q[2] and b[2]+h*1.5 > q[0] and b[1]-h < q[3] and b[3]+h > q[1] for *_, q in done): continue
                    if b[0] < 12 or b[1] < 12 or b[2] > s.W-12 or b[3] > s.H-12: continue
                    t_ = s.test(b, .8)
                    if t_[0] or wet and t_[1] > 0: continue
                    if wet and not (s.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(b[0]-6, b[2]+6, 14), np.linspace(b[1]-5, b[3]+5, 6)))) < 2.5).all(): continue
                    v = 0. if wet else T(b)
                    if v > lim: continue
                    c += 3*v+t_[1]
                    if t > 1 and own and not wet: c += .8*(min(math.hypot(max(b[0]-q[0], q[0]-b[2], 0), max(b[1]-q[1], q[1]-b[3], 0)) for q in own) > np.hypot(np.maximum(np.maximum(b[0]-far[:, 0], far[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-far[:, 1], far[:, 1]-b[3]), 0)).min())      # nearer to another station than to its own
                    if (best is None or c < best[0]) and not (r and s.home.far(r, b, .8)[1]): best = c, b, h, h2, sz, se, wz, we
            if best: break
        if not best: miss.append(zh+str(t)); continue
        _, b, h, h2, sz, se, wz, we = best; cx = (b[0]+b[2])/2; pr = []
        for tx, q, k, sp, w, yy in ((zh, h, 'B', sz, wz, b[1]+h*.88), (en, h2, 'M', se, we, b[1]+h*1.06+h2*.9)):
            a = np.array([0, *np.cumsum([v*q+sp for v in adv(tx, reg, k)])[:-1]]); G = [[round(float(cx-w/2+v), 2), round(float(yy), 2), 0.] for v in a]; pr += [['g', q, k, reg, tx, 'none', round(max(q*.09, .5), 3), 'calm3w' if wet else 'calm3', G], ['g', q, k, reg, tx, c1, 0, None, G]]
        s.mark(b, 2.); s.put('area', pr, b, rank=90-t); done.append((zh, x, y, b)); s.known(zh, en, b)
    print('quiet areas', len(done), 'without room', miss); return done
def nature(s, P, T, done):
    """bays, islands and islets, then one summit per massif"""
    have = {q[0] for q in done}; k_ = 1 if s.S < 12 else .8; W = [r for r in P if r['kind'] in ('bay', 'strait', 'island') and r['zh'] and r['zh'] not in have and not re.search('避風塘|避风塘|水道|裝卸', r['zh'])]+[r for r in P if r['kind'] == 'islet' and r['rank'] >= 40 and r['zh'] not in have]
    for r in sorted(W, key=lambda r: -r['rank']):
        if s.dup(r['zh'], None, *r['p'], 60): continue
        wet = r['kind'] in ('bay', 'strait'); h = (3.8 if r['kind'] != 'islet' else 3.)*k_; best = None
        for i in range(-8, 9):
            for j in range(-8, 9):
                dx, dy = i*(2.6 if wet else 1.6), j*(2. if wet else 1.4); c = math.hypot(dx, dy)*.05
                if best and c > best[0]: continue
                pr, b = two(r['zh'], r['en'], h, r['reg'], 'water' if wet else 'ink', r['p'][0]+dx, r['p'][1]+dy, .5)
                if s.test(b, .5)[0]: continue
                if wet and not (s.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(b[0]-1, b[2]+1, 8), np.linspace(b[1]-1, b[3]+1, 4)))) < 2.5).all(): continue
                if s.home.far(r, b)[1]: continue
                c += 2*T(b)
                if best is None or c < best[0]: best = c, pr, b
        if best: s.mark(best[2], 1.); s.put(r['kind'], best[1], best[2], rank=r['rank']); s.known(r['zh'], r['en'], best[2])
    top = []; lost = []
    for r in sorted([r for r in P if r['kind'] == 'peak' and r['zh'] and r['g'] >= 195], key=lambda r: -max(r['g'], r['h'] if r['h'] == r['h'] else 0)):
        z = r['h'] if r['h'] == r['h'] and r['h'] > 100 else None
        if any(math.hypot(r['x']-q['x'], r['y']-q['y']) < (1700 if s.S < 12 else 4000) for q in top) or not s.visible(*r['p'], r['z'], 12.)[0]: continue
        x, y = r['p']; e = 1.3*k_; tri = [['p', 'hill', 'halo', .2, [[x-e*.75, y+e*.55], [x+e*.75, y+e*.55], [x, y-e*.75]]]]; h = 3.2*k_
        for d, al in ((1, 0), (-1, 1)):
            pr, b = two(r['zh'], r['en'], h, r['reg'], 'hill', x+d*(e+.7), y, al, f'{round(z)} m' if z else None)
            if not s.test(b, .4)[0]: s.mark(b, 1.); s.put('peak', tri+pr, (min(b[0], x-e), b[1], max(b[2], x+e), b[3]), rank=70); top.append(r); break
        else: lost.append(r['zh'])
    print('quiet peaks', len(top), [r['zh'] for r in top], 'without room', lost)
def run(s):
    s.lost = collections.Counter(); s.stn = collections.defaultdict(list); s.cell = collections.defaultdict(list); s.sc = 0; s.network(); s.o &= M.RIB; print('landmark models', landmarks(s, s.o, M.HARD)); P = s.points(); T = Tall(s); stations(s, T); done = areas(s, P, T); nature(s, P, T, done)
    for o in s.out: o['m'] &= s.mask
    Z_ = dict(area=-1, dot=2, station=5); s.out.sort(key=lambda o: Z_.get(o['k'], 0)); O = [o['b'] for o in s.out if o['k'] != 'dot']; n = sum(a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1] for i, a in enumerate(O) for b in O[:i])
    with open(s.c['out']+'/labels.jsonl', 'w') as f:
        for o in s.out: o['p'] = json.loads(json.dumps(o['p'], default=float), parse_float=lambda v: round(float(v), 3)); f.write(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n')
    print('quiet', collections.Counter(o['k'] for o in s.out).most_common(), 'overlaps', n)
