"""Station names of the overview, placed together instead of one after the other: every station has a list of possible places
(size, English or not, position, leader), and annealing looks for the choice with the least cost over the whole sheet."""
import math, collections, numpy as np, numba
from text import width
import clean; FULL_ = {v[0] for v in clean.FULL.values()}
KNOWN = set('''中環 金鐘 尖沙咀 灣仔 銅鑼灣 旺角 旺角東 香港 九龍 柯士甸 佐敦 上環 北角 鰂魚涌 觀塘 黃大仙 沙田 大學 羅湖 落馬洲 機場 博覽館 迪士尼 海洋公園 將軍澳 屯門 元朗 東涌 荃灣 啟德 香港西九龍 山頂
世界之窗 华强北 华强路 国贸 罗湖 福田口岸 科学馆 大剧院 市民中心 会展中心 福田 深大 华侨城 蛇口港 海上世界 机场 机场东 深圳北站 深圳湾公园 前海湾 老街 东门 市中心 购物公园 皇岗口岸
广州塔 北京路 陈家祠 农讲所 体育中心 体育西路 石牌桥 猎德 三元里 越秀公园 琶洲 机场南 机场北 汉溪长隆 珠江新城 公园前 广州火车站 广州南站 广州东站 广州南 广州东 纪念堂 海珠广场 江南西 沙面 花城广场 动物园 大学城南 大学城北 白云机场
媽閣 關閘 氹仔碼頭 澳門機場 路氹東 蓮花口岸 橫琴 祖庙 佛山西站 佛山西 东莞火车站 虎门火车站 虎门 珠海 珠海机场 拱北'''.split())
@numba.njit(cache=True)
def _segbox(x0, y0, x1, y1, a, b, c, d):
    t0 = 0.; t1 = 1.; dx = x1-x0; dy = y1-y0
    for p, q in ((-dx, x0-a), (dx, c-x0), (-dy, y0-b), (dy, d-y0)):
        if p == 0:
            if q < 0: return False
        else:
            t = q/p
            if p < 0: t0 = max(t0, t)
            else: t1 = min(t1, t)
    return t1 > t0
@numba.njit(cache=True)
def _segseg(a, b, c, d, e, f, g, h):
    r = (c-a)*(h-f)-(d-b)*(g-e)
    if abs(r) < 1e-12: return False
    t = ((e-a)*(h-f)-(f-b)*(g-e))/r; u = ((e-a)*(d-b)-(f-b)*(c-a))/r; return 0 < t < 1 and 0 < u < 1
@numba.njit(cache=True)
def _ps(l, x, y):
    dx = l[2]-l[0]; dy = l[3]-l[1]; q = dx*dx+dy*dy; t = min(max(((x-l[0])*dx+(y-l[1])*dy)/q, 0.), 1.) if q > 0 else 0.; return math.hypot(l[0]+t*dx-x, l[1]+t*dy-y)
@numba.njit(cache=True)
def _hits(B, Lc, on, nb, CB, CL, P, out, pad):
    """number of neighbours that each candidate collides with (name on name, leader on name, leader on leader), times P"""
    for m in range(len(CB)):
        b = CB[m]; l = CL[m]; n = 0.; hl = l[0] == l[0]
        for j in nb:
            if not on[j]: continue
            q = B[j]; k = Lc[j]; hk = k[0] == k[0]
            if b[0] < q[2]+pad and b[2]+pad > q[0] and b[1] < q[3]+pad and b[3]+pad > q[1]: n += 1.
            if hl and _segbox(l[0], l[1], l[2], l[3], q[0]-.15, q[1]-.1, q[2]+.15, q[3]+.1): n += 1.
            if hk and _segbox(k[0], k[1], k[2], k[3], b[0]-.15, b[1]-.1, b[2]+.15, b[3]+.1): n += 1.
            if hl and hk and (_segseg(l[0], l[1], l[2], l[3], k[0], k[1], k[2], k[3]) or min(_ps(l, k[0], k[1]), _ps(l, k[2], k[3]), _ps(k, l[0], l[1]), _ps(k, l[2], l[3])) < .7): n += 1.
        out[m] = n*P
@numba.njit(cache=True)
def _near(b0, b1, b2, b3, Q):
    m = 1e9; k = -1
    for i in range(len(Q)):
        dx = max(b0-Q[i, 0], Q[i, 0]-b2, 0.); dy = max(b1-Q[i, 1], Q[i, 1]-b3, 0.); d = dx*dx+dy*dy
        if d < m: m = d; k = i
    return math.sqrt(m), k
@numba.njit(cache=True)
def _cand(o, k, PW, PH, A, LM, oth, W, H, r, w, pen, tier, out):
    """all places of one size round the marker that touch nothing: cost, box, leader (nan without), size"""
    n = 0; RR = (.2, .6, 1.2, 2.2, 3.6, 5.2, 7., 9., 11.); R2 = o.shape[0]; C2 = o.shape[1]
    for a in range(len(A)):
        for rr in RR:
            for q in range(16):
                an = q*math.pi/8; ux = math.cos(an); uy = math.sin(an); e = min((W/2)/max(abs(ux), 1e-6), (H/2)/max(abs(uy), 1e-6)); cx = A[a, 0]+ux*(e+rr+r+.2); cy = A[a, 1]+uy*(e+rr+r+.2)
                b0 = cx-W/2; b1 = cy-H/2; b2 = cx+W/2; b3 = cy+H/2
                if b0 < 1.2 or b1 < 1.2 or b2 > PW-1.2 or b3 > PH-1.2: continue
                dm, i = _near(b0, b1, b2, b3, LM); dm -= r
                if dm < 0 or dm > 11.5: continue
                x0 = int(math.floor((b0-.1)*k)); x1 = min(int((b2+.1)*k), C2-1); y0 = int(math.floor((b1-.1)*k)); y1 = min(int((b3+.1)*k), R2-1); bad = False; rib = 0
                for y in range(y0, y1+1):
                    for x in range(x0, x1+1):
                        v = o[y, x]
                        if v & 121: bad = True; break                            # taken, or opening of a station
                        if v & 2: rib += 1
                    if bad: break
                if bad: continue
                c = pen+.9*max(dm-.2, 0.)*(1.6 if w == 3 else 1.)+16*rib/max(1., (W+.2)*(H+.2)*k*k)+(0. if ux > -.3 else .3)
                if len(oth):
                    d2 = _near(b0, b1, b2, b3, oth)[0]-r
                    if d2 < dm+.15: c += 16                                    # nearer to a foreign marker than to its own
                    elif dm < 1.3 and d2 < dm+.5: c += 4                         # touches a foreign marker as closely as its own
                l0 = l1 = l2 = l3 = math.nan
                if dm > 1.3:
                    px = LM[i, 0]; py = LM[i, 1]; zx = min(max(px, b0), b2); zy = min(max(py, b1), b3); L = math.hypot(zx-px, zy-py); vx = (zx-px)/L; vy = (zy-py)/L
                    g = r+.45; first = True; was = False; runs = 0; on = 0; m = 0; own = 0.
                    while g < L-.15:
                        v = o[int((py+vy*g)*k), int((px+vx*g)*k)]; m += 1; h = (v & 2) > 0
                        if v & 1: bad = True; break
                        if first:                                                # its own ribbon at the start does not count
                            if h: own += .2; g += .2; continue
                            first = False
                        if h: on += 1
                        if h and not was: runs += 1
                        was = h; g += .2
                    if bad or runs > 1 or on > .6*max(m, 1): continue
                    for h_ in range(len(oth)):                                   # clear distance to foreign markers
                        q_ = min(max((oth[h_, 0]-px)*vx+(oth[h_, 1]-py)*vy, 0.), L)
                        if math.hypot(px+vx*q_-oth[h_, 0], py+vy*q_-oth[h_, 1]) < r+.6: bad = True; break
                    if bad: continue
                    if len(oth) and d2 < 1.2: c += 9                            # led to a name beside a foreign marker
                    l0 = px+vx*(r+.1); l1 = py+vy*(r+.1); l2 = zx; l3 = zy; c += 3+(14 if on else 0)+3*max(dm-6., 0.)+6*max(own-1.2, 0.)
                if n < len(out): out[n, 0] = c; out[n, 1] = b0; out[n, 2] = b1; out[n, 3] = b2; out[n, 4] = b3; out[n, 5] = l0; out[n, 6] = l1; out[n, 7] = l2; out[n, 8] = l3; out[n, 9] = tier; n += 1
    return n
def weight(s, x):
    """3 interchange, main railway station, end of a line or well known; 2 other open metro; 1 tram, light rail, not yet open"""
    ls = [l for l in x['lines'] if l['status'] == 'O' or l.get('idle')]; c = lambda l: s.lines[l['line']]['cls']; heavy = {l['line'] for l in ls if c(l) in ('metro', 'ic', 'hsr')}
    if (x['status'] == 'O' or x.get('idle')) and heavy:
        end = any(c(l) == 'metro' and len({e.get('next') for e in l.get('leaving') or [] if e.get('next')}) == 1 for l in ls)
        return 3 if len(heavy) > 1 or any(c(l) == 'hsr' for l in ls) or end or x['zh'] in KNOWN or x['zh'] in FULL_ else 2
    return 3 if x['zh'] == '山頂' and x['status'] == 'O' else 1
TIER = {3: ((1.12, 1, 0), (1., 1, 4), (.9, 1, 14), (.8, 1, 42), (.72, 1, 75)), 2: ((1., 1, 0), (.86, 1, 3), (.74, 1, 7), (.66, 1, 13), (.6, 1, 20)), 1: ((.8, 1, 0), (.7, 1, 2), (.62, 1, 5))}; DROP = {3: 5000., 2: 300., 1: 24.}
def rescue(G, i, nb, cur, B, Lc, on, lim):
    g = G[i]; best = None; o1 = np.empty(1)
    for c in np.argsort(g['c'])[:-1]:
        if best and g['c'][c] >= best[0]: break
        b, l = g['b'][c], g['l'][c]; cost = g['c'][c]; mv = []; sv = (B.copy(), Lc.copy(), on.copy(), cur.copy()); B[i] = b; Lc[i] = l; on[i] = True; cur[i] = c; ok = True
        for j in nb:
            if not on[j]: continue
            _hits(B, Lc, on, np.array([i], 'i8'), B[j:j+1], Lc[j:j+1], 1., o1, .1)
            if not o1[0]: continue
            h = G[j]; near = np.array([k for k in range(len(on)) if k != j and on[k] and abs(G[k]['p'][0]-h['p'][0]) < 52 and abs(G[k]['p'][1]-h['p'][1]) < 42], 'i8'); o = np.empty(len(h['c'])); _hits(B, Lc, on, near, h['b'], h['l'], 1e5, o, .1); o[-1] = 0; e = h['c']+o; k = int(e.argmin()); cost += e[k]-h['c'][cur[j]]
            cur[j] = k; B[j] = h['b'][k]; Lc[j] = h['l'][k]; on[j] = h['t'][k] >= 0
        if cost < lim and (best is None or cost < best[0]): best = cost, B.copy(), Lc.copy(), on.copy(), cur.copy()
        B[:], Lc[:], on[:], cur[:] = sv
    if best: _, B[:], Lc[:], on[:], cur[:] = best
def rows(x, H1, sc, eng, reg, wrap):
    h1 = H1*sc; h2 = h1*.74; wz = width(x['zh'], h1, reg, 'B'); en = x['en'] if eng else None
    return h1, h2, wz, (wrap(en, min(3, max(1, math.ceil(width(en, h2, reg, 'M')/max(wz*1.5, 13*sc)))), lambda q: width(q, h2, reg, 'M')) if en else [])
def place(s, todo, H1, wrap, HARD, RIB, seed=5):
    import time; t0 = time.process_time(); rng = np.random.default_rng(seed); r = .61*s.c.get('ribbon_mm', 2.4); allm = [(i, a) for i, v in s.markers.items() for a, *_ in v]; MX = np.array([m[1] for m in allm]); MI = np.array([m[0] for m in allm]); G = []; pad = .12; buf0 = np.empty((40000, 10)); oth0 = np.zeros((0, 2))
    for x in todo:
        i = x['id']; w = weight(s, x); reg = 1 if s.reg(x) else 0; T_ = s.core[i]; LM = np.concatenate([np.linspace(e[0], e[1], max(2, int(math.dist(*e)/.8)+2)) for e in T_]); A = np.array([p for e in T_ for p in e]); A = np.unique(np.round(np.vstack([A, LM.mean(0)[None]]) if len(A) > 2 else A, 2), axis=0)
        oth = MX[MI != i]; oth = oth[np.hypot(*(oth-LM.mean(0)).T) < 40]; C = []
        for t, (sc, eng, pen) in enumerate(TIER[w]):
            h1, h2, wz, ens = rows(x, H1, sc, eng, reg, wrap); W = max([wz]+[width(q, h2, reg, 'M') for q in ens])+2*pad; H = pad*1.5+h1+h2*1.1*len(ens);
            m = _cand(s.o, s.k, s.W, s.H, A, LM, oth, W, H, r, w, pen, t, buf0); D = buf0[:m]; D = D[np.argsort(D[:, 0], kind='stable')]
            if m: _, u = np.unique(np.round(D[:, 1:3]/np.array([1.4, .9])).astype(int), axis=0, return_index=True); D = D[np.sort(u)]      # one of each neighbourhood, so that the list also reaches the far places
            C += D[:70 if w == 3 else 44].tolist()
        if w == 3 and len(C) < 25: print('few places', x['zh'], len(C), [q[-1] for q in C][:25])
        dr = 220. if w == 1 and x['status'] != 'O' and any(s.lines[l['line']]['cls'] in ('metro', 'ic', 'hsr') for l in x['lines']) else DROP[w]; C.append((dr, *(-99.,)*4, *(math.nan,)*4, -1)); C = np.array(C, 'f8'); G.append(dict(x=x, w=w, reg=reg, c=C[:, 0], b=C[:, 1:5].copy(), l=C[:, 5:9].copy(), t=C[:, 9].astype(int), p=LM.mean(0)))
    n = len(G)
    if not n: return
    print('candidates', sum(len(g['c']) for g in G), round(time.process_time()-t0), 's', flush=True); P = np.array([g['p'] for g in G]); NB = [np.array([j for j in np.flatnonzero((abs(P[:, 0]-p[0]) < 52) & (abs(P[:, 1]-p[1]) < 42)) if j != i], 'i8') for i, p in enumerate(P)]
    cur = np.array([int(g['c'].argmin()) for g in G]); B = np.array([g['b'][c] for g, c in zip(G, cur)]); Lc = np.array([g['l'][c] for g, c in zip(G, cur)]); on = np.array([g['t'][c] >= 0 for g, c in zip(G, cur)]); N = 260; buf = np.empty(max(len(g['c']) for g in G))
    def step(i, pw, T):
        g = G[i]; o = buf[:len(g['c'])]; _hits(B, Lc, on, NB[i], g['b'], g['l'], pw, o, .22); o[-1] = 0; e = g['c']+o
        c = int((e+T*np.log(-np.log(rng.random(len(e))+1e-12)+1e-12)).argmin() if T > 0 else e.argmin())      # heat bath: every place in proportion to exp(-cost/T)
        ch = c != cur[i]; cur[i] = c; B[i] = g['b'][c]; Lc[i] = g['l'][c]; on[i] = g['t'][c] >= 0; return ch
    for it in range(N):
        f = it/N; T = 5*(1-f)**2; pw = 6+60*f
        for i in rng.permutation(n): step(int(i), pw, T)
    for it in range(40):                                                     # settle: no noise, a collision costs more than leaving out a name of low rank
        if not sum(step(i, 400., 0) for i in sorted(range(n), key=lambda i: -G[i]['w']+rng.random()*.5)): break
    one = np.empty(1); K_ = 400.
    def energy(I):
        e = 0.
        for i in I: _hits(B, Lc, on, NB[i], B[i:i+1], Lc[i:i+1], K_, one, .22); e += G[i]['c'][cur[i]]+(one[0]*.5 if on[i] else 0)
        return e
    bad = lambda i: max(0., G[i]['c'][cur[i]]-(6 if G[i]['w'] == 3 else 9)) if G[i]['w'] > 1 or G[i]['c'][cur[i]] > 100 else 0.
    e0 = energy(range(n)); done = collections.Counter()
    for turn in range(170):                                                  # dense spots: solve the surroundings of the worst name again, keep what is cheaper
        i = max(range(n), key=lambda i: bad(i)/(1+done[i]*done[i])); done[i] += 1
        if bad(i)/(1+(done[i]-1)**2) < 1.5: break
        z = (17, 13) if done[i] % 2 else (28, 21); I = np.array([j for j in np.flatnonzero((abs(P[:, 0]-P[i][0]) < z[0]) & (abs(P[:, 1]-P[i][1]) < z[1]))]); a = energy(I); sv = cur[I].copy(), B[I].copy(), Lc[I].copy(), on[I].copy(); m = 90; T0 = (6, 14)[turn % 2]
        for it in range(m):
            f = it/m
            for j in rng.permutation(I): step(int(j), 12+120*f, T0*(1-f)**2)
        for it in range(12):
            if not sum(step(int(j), K_, 0) for j in rng.permutation(I)): break
        if energy(I) >= a-1e-6: cur[I], B[I], Lc[I], on[I] = sv
    print('dense spots', turn, 'cost', round(e0), '→', round(energy(range(n))), round(time.process_time()-t0), 's', flush=True)
    for i in sorted(range(n), key=lambda i: G[i]['w']):                      # whatever still collides: the lower rank gives way
        o = np.empty(1); _hits(B, Lc, on, NB[i], B[i:i+1], Lc[i:i+1], 1., o, .1)
        if on[i] and o[0] > 0: step(i, 1e5, 0)
    for w, i in [(w, i) for w in (3, 2, 1) for i in range(n)]:                  # a metro name that found no room takes the place that costs the others least
        if G[i]['w'] == w and not on[i] and len(G[i]['c']) > 1: rescue(G, i, NB[i], cur, B, Lc, on, 4000 if w == 3 else 290 if w == 2 else G[i]['c'][-1]*.95)
    E = 0.; miss = []; small = []
    for i, g in enumerate(G):
        x = g['x']; c = cur[i]; t = g['t'][c]; E += g['c'][c]
        if t < 0: s.lost['station'] += 1; s.lostn.append(f"{x['zh']} {len({l['line'] for l in x['lines']})}{x['status']}"); (miss.append(x['zh']+' (no name)') if g['w'] == 3 else None); continue
        sc, eng, _ = TIER[g['w']][t]; reg = g['reg']; zh, en = x['zh'], x['en']; h1, h2, wz, ens = rows(x, H1, sc, eng, reg, wrap); b = [float(v) for v in B[i]]
        if g['w'] == 3 and not ens: miss.append(zh)
        if g['w'] == 3 and sc < .85: small.append(zh)
        s.mark(b, .2); ph = x['status']; ink = 'ink' if ph == 'O' else 'soft'; pl = 1 if ph == 'P' else 0; l = Lc[i]; LM = np.concatenate([np.linspace(e[0], e[1], 12) for e in s.core[x['id']]]); near = LM[np.hypot(np.maximum(np.maximum(b[0]-LM[:, 0], LM[:, 0]-b[2]), 0), np.maximum(np.maximum(b[1]-LM[:, 1], LM[:, 1]-b[3]), 0)).argmin()]; q0 = min(max(near[0], b[0]), b[2])
        if l[0] == l[0]:
            a = [[float(l[0]), float(l[1])], [float(l[2]), float(l[3])]]; s.line(a); s.put('leader', [['l', 'halo', .5, a], ['l', 'edge', .2, a]], (min(a[0][0], a[1][0]), min(a[0][1], a[1][1]), max(a[0][0], a[1][0]), max(a[0][1], a[1][1])), pl=pl, id=x['id'], rank=40)
        IW = b[2]-b[0]-2*pad; al = min((0, .5, 1), key=lambda v: abs(b[0]+pad+v*(IW-wz)+wz/2-q0)); pr = [['t', b[0]+pad+al*(IW-wz), b[1]+pad*.6+h1*.88, h1, 'B', reg, zh, ink, .3, 'halo']]; y = b[1]+pad*.6+h1
        for q in ens: pr.append(['t', b[0]+pad+al*(IW-width(q, h2, reg, 'M')), y+h2*.93, h2, 'M', reg, q, ink, .3, 'halo']); y += h2*1.1
        s.put('station', pr, b, pl=pl, id=x['id'], rank=40+3*g['w']); s.stn[zh].append(((b[0]+b[2])/2, (b[1]+b[3])/2)); en and s.stn[en].append(s.stn[zh][-1])
    ws = np.array([g['w'] for g in G]); print('annealed', n, round(time.process_time()-t0), 's', 'cost', round(E), 'important', int((ws == 3).sum()), 'leaders', int((Lc[:, 0] == Lc[:, 0]).sum()), 'longest', round(float(np.nanmax(np.hypot(Lc[:, 2]-Lc[:, 0], Lc[:, 3]-Lc[:, 1]))), 1), 'tiers', {k: np.bincount([G[i]['t'][cur[i]]+1 for i in range(n) if ws[i] == k]).tolist() for k in (3, 2, 1)}); print('important without full name', miss); print('important in small type', small)
