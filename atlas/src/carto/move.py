"""move.py SHEET RUN [NAME…] : gives single names a new place under the rule of home.py and leaves every other label of the run where it is.
Without names: all that home.py faults. Writes the run's labels.jsonl (the old one stays as labels.before.jsonl) and one line per name to data/tmp_carto/moved.txt; afterwards sheet.py place SHEET X joins the runs."""
import json, math, os, shutil, sys, numpy as np
import place as M, home, quiet
from faults import records, text0
def turn(p, f, c, d):
    """primitive scaled by f round c and moved by d"""
    X = lambda x, y: [round(float((x-c[0])*f+c[0]+d[0]), 3), round(float((y-c[1])*f+c[1]+d[1]), 3)]; p = list(p)
    if p[0] == 't': p[1:3] = X(p[1], p[2]); p[3] = round(p[3]*f, 3); p[8] = round(p[8]*f, 3)
    elif p[0] == 'g': p[1] = round(p[1]*f, 3); p[6] = round(p[6]*f, 3); p[8] = [[*X(q[0], q[1]), *q[2:]] for q in p[8]]
    else: raise ValueError(p[0])
    return p
def taken(s, L):
    """the drawn parts of all labels, letter by letter"""
    for o in L:
        for p in o['p']:
            if p[0] == 'g' and len(o['p']) and p[5] != 'none':
                for q in p[8]: h = p[1]; a = q[2] if len(q) > 2 else 0; x, y = q[0]+h*.5*math.cos(a)+h*.36*math.sin(a), q[1]+h*.5*math.sin(a)-h*.36*math.cos(a); s.mark((x-h*.55, y-h*.55, x+h*.55, y+h*.55), .1)
            elif p[0] == 'l' and len(p[-1]) > 1 and isinstance(p[-1][0], (list, tuple)): M._line(s.o, np.array([q[:2] for q in p[-1]], float)*s.k, .3*s.k, M.HARD)
        if not all(p[0] in 'gl' for p in o['p']): s.mark(o['b'], .2)
def main(sh, run, names):
    add = names[1:] if names[:1] == ['+'] else []; names = [] if add else names
    d = f'{M.A}data/tmp_carto/sheets/{sh}/{run}/'; s = M.Placer(json.load(open(d+'product.json'))); P = s.points(); H = home.Home(s, P); L = [json.loads(l) for l in open(d+'labels.jsonl')]; Q = s.c.get('quiet')
    if names and not add and os.path.exists(d+'labels.before.jsonl'): B0 = [o for o in map(json.loads, open(d+'labels.before.jsonl')) if o['k'] in ('area', 'district', 'town', 'quarter', 'strait', 'bay') and text0(o) in names]; K0 = {(text0(o), o['k']) for o in B0}; L = [o for o in L if (text0(o), o['k']) not in K0]+B0      # starts again from the first place and size
    T = records(s, P, L)
    if add:                                        # districts that found no room among the others: looked for in the whole of their own area, nothing else moves
        have = {text0(o) for o, _ in T}; new = []; m = max((o['m'] for o in L if o['k'] == 'district'), default=s.mask)
        for r in P:
            if r['kind'] != 'district' or r['zh'] in have or add != ['all'] and r['zh'] not in add: continue
            K = M.KIND['district']; h = M.at(K[1], s.S)*s.tx; K = (*K[:2], 'hood', 'M') if s.S > 50 else K; h *= .8 if s.S > 50 else 1.; pr, b = s.block(r['zh'], [r['en'] if r['reg'] else M.plain(r['en'])], h, 1 if r['reg'] else 0, K[3], r['p'][0], r['p'][1]-h, .5, K[2]); o = dict(k='district', m=m, pl=0, id=None, r=round(r['pri'], 1), b=[round(float(v), 2) for v in b], p=json.loads(json.dumps(pr, default=float))); L.append(o); T.append((o, r)); new.append(o)
        names = [text0(o) for o in new]; print('to add', names)
    todo = [(o, r) for o, r in T if (any(o is q for q in new) if add else text0(o) in names if names else r and H.far(r, o['b'])[1])]; assert todo or not names, names; s.sc = 0; ids = {id(o) for o, _ in todo}; s.sc = 0; s.network()
    if Q: s.o &= M.RIB; quiet.landmarks(s, s.o, M.HARD); tall = quiet.Tall(s)
    taken(s, [o for o in L if id(o) not in ids]); out = open(M.A+'data/tmp_carto/moved.txt', 'a')
    if add and s.S > 50:                           # rather small on one line than not at all
        for o, r in list(todo): h = M.at(M.KIND['district'][1], s.S)*s.tx*.62; pr, b = s.block(r['zh']+' '+M.plain(r['en']), [], h, 0, 'M', r['p'][0], r['p'][1]-h, .5, 'hood'); o['one'] = dict(p=json.loads(json.dumps(pr, default=float)), b=[round(float(v), 2) for v in b])
    for o, r in sorted(todo, key=lambda q: -(q[0]['b'][2]-q[0]['b'][0])):
        for form in (0, 1):
            if form: 
                if best or 'one' not in o: break
                o.update(o.pop('one'))
            b = o['b']; w, h = b[2]-b[0], b[3]-b[1]; c = (b[0]+b[2])/2, (b[1]+b[3])/2; wet = r['kind'] in home.WET; g = H.own(r); p = r['p']; best = None; old = H.far(r, b); R = max(150, 6*s.S)/s.S*1.3
            if g is not None: x0, y0, x1, y1 = g.bounds; u, v = s.pg(np.array([x0, x0, x1, x1]), np.array([y0, y1, y0, y1]), r['z']*(not wet)); R = max(R, min(520., float(max(abs(u-p[0]).max(), abs(v-p[1]).max()))))
            for f in (1., .85, .72, .6, .5, .42, .35):
                W, h_ = w*f, h*f; pad = .6 if s.S < 50 else .3 if f > .7 else .12
                if b[3]-b[1] > 0 and min(q[1] if q[0] == 'g' else q[3] for q in o['p'])*f < (1.5 if s.S > 50 else 2.4): break
                rx, ry = R+W/2, R*.85+h_/2; st = max(.5, rx/70) if s.S < 50 else .4
                for i in np.arange(-rx, rx+st, st):
                    for j in np.arange(-ry, ry+st, st):
                        e = math.hypot(i, j)/60*(s.S/5)**.0+(1-f)*1.5
                        if best and e >= best[0]: continue
                        B = (p[0]+i-W/2, p[1]+j-h_/2, p[0]+i+W/2, p[1]+j+h_/2); t = s.test(B, pad) if s.S > 50 or 14 < B[0] and 14 < B[1] and B[2] < s.W-14 and B[3] < s.H-14 else (1, 0, 0, 0)
                        if t[0] or t[3] or t[1] > (0 if wet or s.S > 50 else .04): continue
                        if wet and not (np.nan_to_num(s.zb.look(*(v.ravel() for v in np.meshgrid(np.linspace(B[0]-2, B[2]+2, 14), np.linspace(B[1]-2, B[3]+2, 6)))), nan=0.) < 2.5).all(): continue
                        if H.far(r, B, .8)[1]: continue
                        e += 6*t[1]+(1.5*tall(B) if Q and not wet else 0)
                        if g is not None and g.area: gx, gy = H.ground(np.array([B[0], B[2], B[2], B[0]]), np.array([B[1], B[1], B[3], B[3]]), r['z']*(not wet)); e += .4*(4-int(sum(home.shapely.contains_xy(g, gx, gy))))      # rather wholly inside its own outline
                        if best is None or e < best[0]: best = e, B, f
                if best and (Q or s.S > 50 or best[0] < (1-f)*1.5): break      # smaller type only where it brings the name clearly closer
        o.pop('one', None)
        z = text0(o); line = [sh, run, z, r['kind'], f'before {[round(v) for v in b]} {round(float(old[0]))} m {old[1] or "ok"}']
        if not best: L.remove(o); line.append('left out')
        else: _, B, f = best; o['p'] = [turn(q, f, c, ((B[0]+B[2])/2-c[0], (B[1]+B[3])/2-c[1])) for q in o['p']]; o['b'] = [round(float(v), 2) for v in B]; s.mark(B, .3); q = H.far(r, B); line.append(f'after {[round(float(v)) for v in B]} {round(float(q[0]))} m {q[1] or "ok"}, size {round(f*100)} %, moved {round(math.dist(c, ((B[0]+B[2])/2, (B[1]+B[3])/2)))} mm, {round(math.dist(p, (min(max(p[0], B[0]), B[2]), min(max(p[1], B[1]), B[3])))*s.S)} m from its point')
        print(*line, sep=' | '); print(*line, sep=' | ', file=out, flush=True)
    os.path.exists(d+'labels.before.jsonl') or shutil.copy(d+'labels.jsonl', d+'labels.before.jsonl')
    with open(d+'labels.jsonl.t', 'w') as f: f.writelines(json.dumps(o, ensure_ascii=False, separators=(',', ':'))+'\n' for o in L)
    os.replace(d+'labels.jsonl.t', d+'labels.jsonl')
if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])
