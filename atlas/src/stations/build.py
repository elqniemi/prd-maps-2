"""station dictionary → Mesh (all storeys, tracks, trains, connectors). View direction is only used to decide which walls are cut low."""
import numpy as np, shapely, json
from mesh import *
from lines import HK, HUE
from shapely.ops import nearest_points
import dress as D, text3d as X3, re
PAL = dict(unpaid='#CFCDC7', paid='#DAD4C8', platform='#BFC4C6', wall='#D6D4CF', wallin='#EFEDE8', slab='#85827D', solid='#BDBBB6', solidside='#A3A19C', room='#D8D2C6', roomside='#BEB6A8', shop='#E8A66B', shopside='#C9854E',
           toilet='#9CC5C9', toiletside='#77A5AA', track='#66645F', trackside='#8A8882', esc='#3C434A', escside='#8E979E', stair='#CFCCC5', lift='#B9D3DE', stairlift='#A9B2B7', road='#A9A59D', open='#D8DCCB', glass='#BFE0E6', travel='#4A5259')
C = {k: hx(v) for k, v in PAL.items()}
from steps import height, seams
def lcol(l, S): return S.get('colors', {}).get(l) or (HK[l][2] if l in HK else '#8A8F94')
def stock(l, S): return S.get('stock', {}).get(l) or (HK[l][3:] if l in HK else (6, 22.5, 2.9, 4, 'gen'))
def seg_walls(M, P, zb, vf, col, zl=0., hi=3.1, lo=.22, th=.3, skip=None, obj=None, alpha=1., mat=MATTE):
    """outer walls of polygon set P: full height where they are behind the space (seen from the camera), a low kerb in front"""
    o = obj or M.new()
    for p in polys(P):
        for r, ext in [(p.exterior, True)]+[(q, False) for q in p.interiors]:
            c = np.array(r.coords)[:, :2]; 
            if len(c) < 4: continue
            if ext != r.is_ccw: c = c[::-1]                     # polygon interior on the left
            d = np.diff(c, axis=0); L = np.linalg.norm(d, axis=1); ok = L > 1e-3; c = np.r_[c[:-1][ok], c[-1:]]; d = d[ok]; L = L[ok]; nrm = np.c_[d[:, 1], -d[:, 0]]/L[:, None]; back = nrm@vf > .12
            i = 0; n = len(d)
            while i < n:
                j = i
                while j+1 < n and back[j+1] == back[i]: j += 1
                q = c[i:j+2]; g = LineString(q); parts = lns(g.difference(skip)) if skip is not None else [g]
                for t in parts:
                    if t.length < .15: continue
                    q2 = np.array(t.coords); h = hi if back[i] else lo; M.beam(q2, -th, 0, zb, zl-.35, zl+h, col if back[i] or mat == MATTE else C['wall'], obj=o, alpha=alpha, mat=mat if back[i] else MATTE)
                i = j+1
def dest(e):
    """terminus printed on the platform name: (zh, en) or empty"""
    a = re.search(r'往(?!返)(.+)$', e.get('zh') or ''); b = re.search(r' to (?!or )(.+)$', e.get('en') or ''); return (a.group(1).strip().replace('線', '綫') if a else '', b.group(1).strip() if b else '')
def rgt(m): return np.array([-m[1], m[0]])                            # reading direction on a face with outward normal m
def driveway(M, g, zb, ax, rng, hk):
    """taxi ranks, coach bays and car parks inside the station building: asphalt, bay lines and vehicles (dressing on the mapped area)"""
    import city as Ct
    M.flat(g, zb, .015, hx('#8E9092'), mat=GROUND, fl=NOLINE); d = np.asarray(ax, float)[:2]; d = d/np.linalg.norm(d); n = np.array([-d[1], d[0]]); c = np.array(g.envelope.centroid.coords[0]); R = float(np.hypot(*(np.array(g.bounds[2:])-g.bounds[:2])))/2+4; cl = []; n0 = len(M.pt)
    for i, s in enumerate(np.arange(-R, R, 3.6)):
        L = LineString([c+n*s-d*R, c+n*s+d*R]); k = lns(L.intersection(g.buffer(-1.3)))
        for t in lns(LineString([c+n*(s+1.8)-d*R, c+n*(s+1.8)+d*R]).intersection(g.buffer(-.5))):
            for x in np.arange(0, t.length-2, 6.): q = np.array([t.interpolate(x).coords[0][:2], t.interpolate(x+2).coords[0][:2]]); M.beam(q, -.06, .06, zb, .02, .03, hx('#E9E7E1'), caps=False, fl=NOLINE|NOSHADOW)
        if i % 2 == 0: cl += [(t, 3.6, 1, True) for t in k if t.length > 9]
    Ct.vehicles(M, cl, g.buffer(-.2), lambda p: np.full(len(np.atleast_2d(p)), zb), rng, hk)
    for q in M.pt[n0:]: q[:] = M.part
def wall_names(M, S, P, zb, vf, skip, T, reg, step=34.):
    """station name on the wall behind the tracks, white panel in the tiled wall"""
    zh, en = S['zh'], S['en']; a, b = .56, .27; w = max(X3.width(zh, a, reg, 'M'), X3.width(en, b, reg, 'M')); M.part = 1
    for p in polys(P):
        for r in [p.exterior, *p.interiors]:
            c = np.array(LineString(r.coords).simplify(.35).coords)[:, :2]; ccw = r.is_ccw == (r is p.exterior or r.coords[:] == p.exterior.coords[:]); c = c if ccw else c[::-1]
            for u, v in zip(c, c[1:]):
                L = np.linalg.norm(v-u); 
                if L < w+3: continue
                d = (v-u)/L; o = np.array([d[1], -d[0]])
                if o@vf < .2 or T.distance(Point((u+v)/2)) > 4.5: continue
                k = max(1, int(round(L/step)))
                for i in range(k):
                    q = u+d*L*(i+.5)/k
                    if skip is not None and shapely.contains_xy(skip.buffer(w/2+.4), *q): continue
                    D.obox(M, q-o*.035, d, w+.9, .05, zb, 1.12, 2.42, hx('#F3F2EE'), fl=NOLINE, nt=(1.1, 1.1, 1.05)); e = -d; X3.label(M, zh, q-o*.07, e, zb, 1.68, a, (30, 34, 38), reg, 'M', 1); X3.label(M, en, q-o*.07, e, zb, 1.27, b, (30, 34, 38), reg, 'M', 1)
def connector_rect(k, L):
    a, b = k['p'][0], k['p'][-1]; return LineString([a[:2], b[:2]]).buffer(k['w']/2+.12, cap_style='flat')
def complete(S):
    """flights that the published centre lines leave out: a stair ends in mid-air, but the stair outline of the storey below (or above) runs on from there. Both ends are surveyed, the course of the added flight is by rule (q 2)"""
    out = []; K = [np.asarray(c['p'], float) for c in S['con'] if c['k'] in ('stairs', 'escalator', 'ramp') and len(c['p']) > 1]; Ls = S['levels']; seen = []
    for c in S['con']:
        if c['k'] != 'stairs' or len(c['p']) < 2: continue
        p = np.asarray(c['p'], float); p = p if p[-1, 2] >= p[0, 2] else p[::-1]
        if np.linalg.norm(p[-1, :2]-p[0, :2]) < 1: continue
        for q, r, up in ((p[0], p[1], 0), (p[-1], p[-2], 1)):
            if min(abs(q[2]-l['z']) for l in Ls) < .75 or any(np.linalg.norm(k[j]-q) < 3.5 for k in K if not (np.allclose(k[0], p[0]) or np.allclose(k[-1], p[0])) for j in (0, -1)) or any(np.linalg.norm(s-q) < 2. for s in seen): continue
            d = q[:2]-r[:2]; d /= np.linalg.norm(d)+1e-9; best = None
            for l in Ls:
                h = (l['z']-q[2])*(1 if up else -1)
                if not 1. < h < 7.5: continue
                for u in l['units']:
                    if u['k'] not in ('stairs', 'steps') or u['g'].distance(Point(q[:2]+d*.5)) > .4: continue
                    g = [x.length for x in lns(LineString([q[:2]+d*.3, q[:2]+d*30]).intersection(u['g'].buffer(.3))) if x.distance(Point(q[:2]+d*.3)) < .8]
                    if g and max(g)+.3 > h*1.25 and (best is None or h < best[0]): best = (h, max(g)+.3, l['z'])
            if best is None: continue
            h, L, z = best; run = min(L-.2, h*1.9); la = min(max(L-run-.2, 0), 1.6); a = np.r_[q[:2], q[2]]; b = np.r_[q[:2]+d*la, q[2]]; e = np.r_[q[:2]+d*(la+run), z]; seen.append(q); out.append(dict(k='stairs', p=np.array([b, e]), q=2))
            if la > .3: out.append(dict(k='ramp', p=np.array([a, b]), q=2, w=c.get('w')))
    E_ = [(c, np.asarray(c['p'], float), j) for c in S['con'] if c['k'] in ('stairs', 'escalator') and len(c['p']) > 1 for j in (0, -1)]; got = set()
    for i, (c, p, j) in enumerate(E_):                                 # landings between two flights at one height
        q = p[j]
        if min(abs(q[2]-l['z']) for l in Ls) < .75: continue
        B = [(np.linalg.norm(o[k][:2]-q[:2]), m) for m, (e, o, k) in enumerate(E_) if e is not c and abs(o[k][2]-q[2]) < .3 and (o[0][2]+o[-1][2]-2*q[2])*(p[0][2]+p[-1][2]-2*q[2]) < 0]
        if not B or min(B)[0] > 8.8 or min(B)[0] < .4: continue
        m = min(B)[1]; key = tuple(sorted((i, m)))
        if key not in got: got.add(key); o, k = E_[m][1:]; d = (o[k][:2]-q[:2])/min(B)[0]; out.append(dict(k='ramp', p=np.array([np.r_[q[:2]-d*.25, q[2]], np.r_[o[k][:2]+d*.25, o[k][2]]]), q=2, w=2.6))
    return out
def prepare(S):
    """pair the 3D network lines with the mapped escalator / stair / lift outlines to get their true widths; merge duplicates"""
    Ls = S['levels']; out = []; lifts = []; RL = []
    U = {k: [(l, u) for l in Ls for u in l['units'] if u['k'] in ks] for k, ks in (('escalator', ('escalator', 'travelator')), ('stairs', ('stairs', 'steps')), ('lift', ('lift',)), ('ramp', ('ramp',)), ('stairlift', ('stairlift',)), ('travelator', ('travelator',)))}
    for c in S['con']+complete(S):
        p = np.asarray(c['p'], float); 
        if p[-1, 2] < p[0, 2]: p = p[::-1]
        run = np.linalg.norm(p[-1, :2]-p[0, :2]); dz = p[-1, 2]-p[0, 2]
        if c['k'] == 'lift': lifts.append(p); RL.append((p[0, :2], c['q'])) if c.get('q') else None; continue
        if c['k'] == 'stairlift' or run < .3: continue
        w = c.get('w') if c['k'] == 'ramp' or c.get('rule') else None; m = Point((p[0, :2]+p[-1, :2])/2); t = (p[-1, :2]-p[0, :2])/run; line = LineString(p[:, :2])
        for l, u in U.get(c['k'], []) if not c.get('rule') else []:
            if not (p[0, 2]-.8 < l['z'] < p[-1, 2]+.8): continue
            x = line.intersection(u['g'].buffer(.3)); 
            if x.length < min(1.2, run*.3): continue
            q = x.interpolate(.5, normalized=True); n = np.array([-t[1], t[0]])*8; s = LineString([(q.x-n[0], q.y-n[1]), (q.x+n[0], q.y+n[1])]).intersection(u['g']); s = [a.length for a in lns(s) if a.distance(q) < .3]
            if s: w = max(w or 0, s[0])
        w = w or {'escalator': 1.6, 'stairs': 2.0}.get(c['k'], 2.); w = min(max(w, 1.0), 1.9 if c['k'] == 'escalator' else 9.)
        kd = c['k'] if c['k'] != 'ramp' or dz <= .45*run or S.get('q', 0) else 'stairs' if dz <= run else 'step'      # surveyed as ramps, but far too steep for one: steps, or a plain change of level
        out.append(dict(k=kd, p=p, w=float(w), dir=c.get('dir'), q=c.get('q')))
    K = []                                                             # drop repeated lines on the same flight
    for c in sorted(out, key=lambda c: -(c['p'][-1, 2]-c['p'][0, 2])):
        d = False
        for k in K:
            if k['k'] == c['k'] and abs(k['p'][0, 2]-c['p'][0, 2]) < .5 and abs(k['p'][-1, 2]-c['p'][-1, 2]) < .5 and LineString(k['p'][:, :2]).distance(Point((c['p'][0, :2]+c['p'][-1, :2])/2)) < max(.45, k['w']*.45 if c['k'] == 'stairs' else 0): d = True
        if not d: K.append(c)
    G = []
    for p in lifts:
        q = p[:, :2].mean(0); 
        for g in G:
            if np.linalg.norm(g['xy']-q) < 1.6: g['z'] = [min(g['z'][0], p[0, 2]), max(g['z'][1], p[-1, 2])]; break
        else: G.append(dict(k='lift', xy=q, z=[p[0, 2], p[-1, 2]]))
    for g in G:
        best = None
        for l, u in U['lift']:
            d = u['g'].distance(Point(g['xy']))
            if d < 2 and (best is None or d < best[0]): best = (d, u['g'])
        g['g'] = best[1] if best else Point(g['xy']).buffer(1.2, cap_style='square')
    for g in G: g['q'] = max([q for p, q in RL if np.linalg.norm(p-g['xy']) < .1] or [0])
    S['conn'] = K; S['lifts'] = G
def loose_ends(S, H):
    """ends of stairs and escalators outside every surveyed floor and away from the street: (point, direction outwards, width)"""
    if S.get('q', 0): return []
    E = [(p, i) for i, c in enumerate(S['conn']) for p in (c['p'][0], c['p'][-1])]; F = [(l, unary_union([l['poly'].buffer(0)]+[u['g'] for u in l['units']])) for l in S['levels']]; R = []
    for i, c in enumerate(S['conn']):
        for a, b in ((c['p'][0], c['p'][1]), (c['p'][-1], c['p'][-2])):
            pt = Point(a[:2]); d = a[:2]-b[:2]; n = np.linalg.norm(d)
            if n < .2 or any(abs(float(height(l, a[None, :2])[0])-a[2]) <= .35 and g.distance(pt) < 1. for l, g in F) or any(j != i and np.linalg.norm(q-a) < 3.6 and abs(q[2]-a[2]) < .6 for q, j in E) or abs(float(H(a[None, :2])[0])-a[2]) < 1.3: continue
            R.append((a, d/n, c['w']))
    return R
def ramps_down(S, H):
    """a ramp recorded far too steep that ends in the air above a street, and would be a normal ramp if it ended there: it ends at the street"""
    if S.get('q', 0): return
    for a, d, w in loose_ends(S, H):
        for c in S['conn']:
            if c['k'] != 'ramp': continue
            p = np.asarray(c['p'], float); i = 0 if np.allclose(p[0], a) else len(p)-1 if np.allclose(p[-1], a) else None
            if i is None: continue
            s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))]; g = float(H(p[i:i+1, :2])[0]); o = p[-1 if i == 0 else 0, 2]
            if s_[-1] < 4 or p[i, 2]-g < 2 or abs(p[i, 2]-o)/s_[-1] < .20 or abs(g-o)/s_[-1] > .125: continue
            f = s_/s_[-1] if i else 1-s_/s_[-1]; p = p.copy(); p[:, 2] = o+(g+.03-o)*f; S.setdefault('ramps', []).append((np.round(a, 1).tolist(), round(g, 1), round(abs(g-o)/s_[-1], 3))); c['p'] = p
def add_connector(M, c):
    a, b = c['p'][0], c['p'][-1]; w = c['w']/2; t = (b[:2]-a[:2]); run = np.linalg.norm(t); t /= run; n = np.array([-t[1], t[0]]); dz = b[2]-a[2]; o = M.new()
    esc = c['k'] in ('escalator', 'travelator')
    if c['k'] == 'step':
        M.beam(np.array([a[:2], b[:2]]), -w, w, np.array([a[2], a[2]]), -.2, .03, C['stair'], obj=o); M.beam(np.array([b[:2]-n*w, b[:2]+n*w]), 0., .25, np.array([a[2], a[2]]), -.2, dz+.03, C['solidside'], obj=o); return
    if c['k'] == 'ramp' or dz < .35:
        M.beam(np.array([a[:2], b[:2]]), -w, w, np.array([a[2], b[2]]), -.2, .03, C['stair'], obj=o); return
    M.part = 5; N = max(2, int(round(dz/.17)) if not esc else int(round(run/.42)))
    s = np.linspace(0, 1, N+1); V, F, cc = [], [], []
    for i in range(N):                                                  # sawtooth: treads flat, risers vertical
        p0, p1 = a[:2]+t*run*s[i], a[:2]+t*run*s[i+1]; z0, z1 = a[2]+dz*s[i], a[2]+dz*s[i+1]; k = len(V)
        V += [[*(p0-n*w), z0, 0], [*(p0+n*w), z0, 0], [*(p0+n*w), z1, 0], [*(p0-n*w), z1, 0], [*(p1+n*w), z1, 0], [*(p1-n*w), z1, 0]]; F += [[k, k+1, k+2], [k, k+2, k+3], [k+3, k+2, k+4], [k+3, k+4, k+5]]
        base = C['esc'] if esc else C['stair']; hi = tuple(min(255, x*1.45+14) for x in base) if esc else tuple(x*.86 for x in base); cc += [hi, hi, base, base]
    M.add(V, F, cc, mat=METAL if esc else MATTE, obj=o, fl=NOLINE)
    side = C['escside'] if esc else C['solidside']
    for sg in (1, -1):                                                  # stringers + balustrade
        q = np.array([a[:2]+n*sg*w, b[:2]+n*sg*w]); z = np.array([a[2], b[2]]); M.beam(q, *((-.0, .14) if sg > 0 else (-.14, 0.)), z, -.55, .12, side, mat=METAL if esc else MATTE)
        M.strip(np.c_[q, z, [.12, .12]], np.c_[q, z, [.95, .95]], C['glass'], mat=GLASS, alpha=.35, fl=NOSHADOW|NOLINE); M.beam(q, *((-.02, .10) if sg > 0 else (-.10, .02)), z, .93, 1.05, hx('#22282E') if esc else hx('#9FA6AA'), mat=METAL)
    q = np.array([a[:2], b[:2]]); z = np.array([a[2], b[2]]); M.beam(q, -w, w, z, -.60, -.50, side, obj=o)
def core_of(b):
    return unary_union([e['g'].buffer(6.) for e in b['edges']]).intersection(unary_union([b['poly'].buffer(.5)]+[u['g'] for u in b['units'] if u['k'] == 'track'])) if b['edges'] else b['poly'].buffer(0)
def peel(S, vf, E, phi):
    """upper storeys are cut back in steps along the station so that every platform below shows. -> {id(level): removed polygon}"""
    cot = E/np.tan(np.radians(phi)); vf = np.asarray(vf); Ls = S['levels']; R = {}; S['cutline'] = {}
    for b in sorted(Ls, key=lambda l: l['z']):
        if not b['edges']: continue
        core = core_of(b); up = []
        for a in Ls:
            if a['z'] <= b['z']+2.2 or a['poly'].area < 120 or a.get('whole'): continue
            foot = unary_union([a['poly'].buffer(0)]+[u['g'] for u in a['units'] if u['k'] == 'track']); r = shapely.affinity.translate(core, *(-vf*(a['z']-b['z'])*cot)).intersection(foot)
            if r.area > .12*core.area: up.append((a, r, foot))
        if not up: continue
        up.sort(key=lambda q: -q[0]['z']); t = D.axis_of(b); m = len(up); fr = {1: [.36], 2: [.24, .56], 3: [.18, .40, .68]}.get(m, list(np.linspace(.14, .75, m)))
        if abs(t@vf) > .30: t = t*np.sign(-(t@vf))                      # the part that stays is the far end
        else:
            g = [q['xy']@t for a, r, f in up for q in a['gates']]; c = np.array(core.centroid.coords[0])@t
            if g and np.mean(g) > c: t = -t
        for (a, r, foot), f in zip(up, fr):
            u = np.concatenate([np.array(p.exterior.coords)[:, :2] for p in polys(core)])@t+(-vf@t)*(a['z']-b['z'])*cot; u0 = u.min()+(u.max()-u.min())*f; n = np.array([-t[1], t[0]]); o = t*u0; L = 2000
            half = Polygon([o-n*L, o+n*L, o+n*L+t*L, o-n*L+t*L]); x = r.buffer(10).intersection(half).intersection(foot.buffer(1))
            rest = foot.intersection(half).difference(x)               # slivers left beside the cut go too
            x = unary_union([x]+[p.buffer(.05) for p in polys(rest) if (p.area < 140 or p.buffer(-3).area < 25) and (p.area < 25 or max(core.distance(Point(v)) for v in p.exterior.coords) < 14)]); R[id(a)] = unary_union([R.get(id(a), Polygon()), x])
    return R
THIRD, OHL = {'GZ4', 'GZ5', 'GZ6', 'SZ3'}, set(HK) | {'GZ1', 'GZ2', 'GZ3', 'GZ8', 'SZ1', 'SZ2', 'SZ4', 'SZ5', 'SZ6', 'SZ7', 'SZ9', 'SZ10', 'SZ11', 'GZ18', 'GZ22', 'XRL'}
def orphans(S, RM):
    """stairs by rule whose foot stood on a piece of floor that is cut away go with it"""
    lo = lambda c: c['p'][np.argmin(np.asarray(c['p'])[:, 2])]; hi = lambda c: c['p'][np.argmax(np.asarray(c['p'])[:, 2])]; C = [c for c in S['conn'] if c.get('rule')]; out = []
    for l in S['levels']:
        rm = RM.get(id(l), Polygon())
        if not rm.is_empty: k = unary_union([p for p in polys(unary_union([u['g'] for u in l['units'] if u['k'] != 'track']+[Polygon()]).difference(rm)) if p.buffer(-.5).area > 12]+[Polygon()]); out += [c for c in C if abs(lo(c)[2]-l['z']) < .7 and rm.distance(Point(lo(c)[:2])) < 3. and (k.is_empty or k.distance(Point(lo(c)[:2])) > 1.2)]
    for _ in range(3): out += [c for c in C if not any(c is q for q in out) and any(abs(lo(c)[2]-hi(q)[2]) < .3 and np.hypot(*(lo(c)[:2]-hi(q)[:2])) < 6 for q in out)]
    S['conn'] = [c for c in S['conn'] if not any(c is q for q in out)]
def build_mesh(S, vf, E=1., phi=55., trains=True, seed=7, text=True):
    """S from hk_official.build / osm_station.build; vf = unit horizontal view direction (2,); l['under'] and S['H'] (street surface) must be set"""
    M = Mesh(); M.roof = .32 if text else 1.05; vf = np.asarray(vf, float); prepare(S) if 'conn' not in S else None; S['tracks'] = []; Ls = S['levels']; RM = peel(S, vf, E, phi) if S.get('q', 0) < 2 else {}; rng = np.random.default_rng(seed); H = S['H']; ramps_down(S, H); org = None
    reg = 'HK' if S.get('op') == 'mtr' or S.get('reg') == 'HK' else 'SC'; hue = HUE.get(S['slug']) if S.get('op') == 'mtr' else None; hue = tuple(.52*np.array(hx(hue))+.48*np.array(hx('#DCDAD4'))) if hue else hx('#D3D1CB')
    base = max(Ls, key=lambda l: sum(e['g'].length for e in l['edges'])); d0 = D.axis_of(base); M.ang = float(np.arctan2(d0[1], d0[0])); o0 = np.array(core_of(base).centroid.coords[0]) if not core_of(base).is_empty else np.zeros(2)
    for li, l in enumerate(Ls):
        zb = l['z']; und = l.get('under', True); U = {}; nv = len(M.v)
        for u in l['units']: U.setdefault(u['k'], []).append(u['g'])
        rm = RM.get(id(l), Polygon()); shapely.prepare(rm); keep = lambda p, rm=rm: not shapely.contains_xy(rm, p[0], p[1]); mp = lambda g: MultiPolygon(polys(g)); cut = lambda g: mp(shapely.difference(mp(g), mp(rm), grid_size=.002)) if not rm.is_empty else mp(g)
        T0 = unary_union(U.get('track', [Polygon()])); poly0 = unary_union([l['poly'].buffer(0), *[g.buffer(.01) for k, gs in U.items() for g in gs]]); T, poly = cut(T0), cut(poly0); used = unary_union([g.buffer(.12) for gs in U.values() for g in gs]); l['kept'] = unary_union([poly, T]).buffer(0)
        if poly0.is_empty: continue                                    # storey known only from its street exits
        voids = unary_union([connector_rect(c, Ls) for c in S['conn'] if abs(c['p'][-1, 2]-zb) < .7 and c['p'][-1, 2]-c['p'][0, 2] > .8]+[g['g'].buffer(.05) for g in S['lifts'] if g['z'][0]+.6 < zb <= g['z'][1]+.6])
        floor = mp(poly.difference(T0).difference(voids)); plat = mp(unary_union(U.get('platform', [Polygon()])).intersection(floor)); paid = mp(unary_union([u['g'] for u in l['units'] if u['paid'] and u['k'] in ('walk', 'other', 'open')]+[Polygon()]).intersection(floor).difference(plat)); rest = mp(floor.difference(plat).difference(paid)); o = M.new(); M.part = 0 if und else 12
        dk = 1.-.045*(li % 3)                                          # neighbouring storeys differ slightly in tone
        fc = dict(platform=C['platform'], paid=C['paid'], unpaid=C['unpaid'])
        if not text:                                                   # map: warm stone, platforms with a breath of their line colour, so that they hold against the streets and at night
            lc_ = [hx(lcol(e['line'], S)) for e in l['edges'] if e['line'] is not None]; fc = dict(platform=tuple(.87*np.array(hx('#CFC6B8'))+.13*np.mean(lc_, 0)) if lc_ else hx('#CFC6B8'), paid=hx('#D6C9B2'), unpaid=hx('#CBC0AF'))
        for g, c in ((plat, 'platform'), (paid, 'paid'), (rest, 'unpaid')): M.flat(g, zb, 0., tuple(min(dk*v, 247.) for v in fc[c]), mat=TILE, obj=o)
        M.flat(floor, zb, -.6, C['slab'], up=False, obj=o); road = mp(unary_union(U.get('road', [Polygon()])).intersection(floor))
        if road.area > 40: driveway(M, road, zb, D.axis_of(l), rng, S.get('op') == 'mtr')
        for p in polys(floor):
            for r in [p.exterior, *p.interiors]: M.wall(np.array(r.coords)[:, :2], zb, -.6, 0., C['slab'], obj=o)
        if not rm.is_empty:                                            # drawn section of the slab along the cut
            for t in lns(floor.boundary.intersection(rm.buffer(.03))):
                if t.length > .8: M.beam(np.array(t.coords)[:, :2], -.14, .14, zb, -.62, .06, hx('#33373A'), fl=0)
        if und: M.flat(mp(unary_union([floor, T, mp(rm.intersection(poly0))]).buffer(0)), zb, 3.35, (255, 238, 218), up=False, mat=LIGHT, em=1.4, alpha=.55, fl=NOCAM|NOLINE, nt=(1., .95, .86))
        M.part = 1; solid = poly.difference(used).buffer(-.45, join_style=2).buffer(.35, join_style=2)
        for p in polys(solid):
            if p.area > 3: M.prism(p, zb, 0., 1.35, C['solid'], C['solidside'])
        for k in ('room', 'shop', 'toilet'):
            for g in U.get(k, []): 
                g = cut(g.buffer(-.02, join_style=2))
                if not g.is_empty: D.rooms(M, g, k, zb, vf, l['doors'], rng)
        M.part = 5
        for g in U.get('stairlift', []): M.prism(cut(g), zb, 0., .25, C['stairlift'], C['stairlift'])
        for g in U.get('travelator', []):
            if any(c['k'] in ('travelator', 'escalator') and abs(c['p'][-1, 2]-c['p'][0, 2]) > .8 and g.distance(Point((c['p'][0, :2]+c['p'][-1, :2])/2)) < .8 for c in S['conn']): continue      # drawn as a sloped one
            r = g.minimum_rotated_rectangle; q = np.array(r.exterior.coords)[:4]; e = np.linalg.norm(q[1]-q[0]), np.linalg.norm(q[2]-q[1]); a, b = ((q[0]+q[3])/2, (q[1]+q[2])/2) if e[0] > e[1] else ((q[0]+q[1])/2, (q[2]+q[3])/2); w = min(e)/2
            if not keep((a+b)/2): continue
            c = np.array([a, b]); M.beam(c, -w, w, zb, 0., .06, C['travel'], mat=METAL)
            for s0, s1 in ((-w, -w+.12), (w-.12, w), (-.06, .06)): M.beam(c, s0, s1, zb, .06, .95, C['glass'], mat=GLASS, alpha=.6)
        # outer walls: none across the running tunnels, none along the peeled edge
        M.part = 1; ends = unary_union([Point(LineString([a, b]).centroid).buffer(3.2) for a, b in []]); sk = rm.buffer(.06) if not rm.is_empty else Polygon(); port = unary_union([C2.buffer(2.3, cap_style='flat') for C2 in portals(l, S, T0)]+[sk, seams(S, l), Polygon()])
        seg_walls(M, unary_union([poly, T]).buffer(0), zb, vf, C['wall'], hi=3.1 if und else 1.1, skip=port if not (und and l['edges']) else unary_union([port, T.buffer(4.5)]), mat=MOSAIC if und else MATTE)
        if und and l['edges']:
            ps_ = unary_union([poly, T]).buffer(0); by = {}
            if text: by[None] = T.buffer(4.5)
            else:                                                      # on the map the wall behind the track carries the line colour
                for e in l['edges']:
                    if e['line'] is not None: by.setdefault(e['line'], []).append((e['track'] if 'track' in e else e['g']).buffer(6.))
                by = {k: T.intersection(unary_union(g)).buffer(4.5) for k, g in by.items()} or {None: T.buffer(4.5)}
            for k, g in by.items(): seg_walls(M, ps_, zb, vf, hue if k is None else tuple(.86*v for v in hx(lcol(k, S))), hi=3.1, skip=unary_union([port, shapely.box(*ps_.buffer(9).bounds).difference(g)]), mat=MOSAIC)
        if und and text and l['edges']: wall_names(M, S, unary_union([poly, T]).buffer(0), zb, vf, port, T, reg)
        for c in S['conn']:
            if c['k'] in ('stairs', 'escalator') and c['p'][-1, 2]-c['p'][0, 2] > .8:
                if abs(c['p'][0, 2]-zb) < .5: D.tactile(M, c, zb, floor, False)
                if abs(c['p'][-1, 2]-zb) < .5: D.tactile(M, c, zb, floor, True)
        # free floor for the dressing
        walk = mp(unary_union([g.buffer(.06) for k in ('walk', 'other', 'open') for g in U.get(k, [])]).buffer(0)); obst = unary_union([connector_rect(c, Ls).buffer(1.0) for c in S['conn'] if c['p'][0, 2]-.7 < zb < c['p'][-1, 2]+.7]+[g['g'].buffer(.9) for g in S['lifts'] if g['z'][0]-.6 < zb < g['z'][1]+.6]+[Point(q['xy']).buffer(3.2) for q in l['gates']]+[Polygon()])
        ax = D.axis_of(l); da = abs(np.degrees(np.arccos(min(1, abs(ax@d0))))); ax, oo = (d0, o0) if da < 4 else (ax, np.array(poly0.centroid.coords[0]))
        fp, fw = cut(plat.difference(obst)), cut(mp(walk.intersection(floor)).difference(obst))
        if l['edges']:
            w = min(max(plat.area/max(max(e['g'].length for e in l['edges']), 1), 4), 30)*(1 if len(l['edges']) < 3 else .5); pc = np.array(plat.centroid.coords[0]) if not plat.is_empty else oo; isl = len(l['edges']) >= 2; dy = 6.4 if w > 11 else 40.
            oc = pc+np.array([-ax[1], ax[0]])*(3.2 if w > 11 else 0); K = D.columns(M, fp.buffer(-1.45), ax, zb, oc, 9., dy, col=hue if und else None); D.benches(M, K[::2]+ax*2.6, ax, zb, rng) if len(K) else None
            for g in polys(plat):                                     # luminaires follow both platform edges
                inn = LineString(g.exterior.coords)
            for e in l['edges']:
                q = e['g'].parallel_offset(1.9, 'right') if e['g'].length > 20 else None
                if q is None or q.is_empty: continue
                for x in np.arange(3, q.length-3, 6.):
                    p = np.array(q.interpolate(x).coords[0][:2])
                    if shapely.contains_xy(fp, *p): D.obox(M, p, ax, 4.2, .16, zb, 2.92, 2.99, hx('#FBFAF5'), nt=D.NT_CEIL, part=6, fl=NOCAM|NOLINE)
        if not fw.is_empty and fw.area > 60: D.columns(M, fw.buffer(-2.3), ax, zb, oo, 9., 8.); D.fixtures(M, fw.buffer(-1.3), ax, zb, oo+np.array([-ax[1], ax[0]])*4+ax*4.5, 6., 4.) if und else None
        D.gates(M, l, zb, keep); D.machines(M, l, zb, keep); [D.queue(M, e, zb, keep, rng) for e in l['edges'] if not e.get('shut')]; empty_ = bool(l['edges']) and all(e.get('shut') for e in l['edges']); empty_ or D.people(M, fp.buffer(-2.) if l['edges'] else fp, 15., zb, rng); D.people(M, fw, 34., zb, rng)
        # tracks
        done = []
        for p in polys(T):
            M.part = 4; M.flat(p, zb, -1.45, C['track'], obj=M.new())
            for r in [p.exterior, *p.interiors]: M.wall(np.array(r.coords)[:, :2], zb, -1.45, 0., C['trackside'], obj=M.new())
        ED = l['edges']; depth = [float(np.array(e['g'].interpolate(.5, normalized=True).coords[0][:2])@vf) for e in ED]; put = {}
        for i, e in enumerate(ED):
            if e['line'] is not None and (e['line'] not in put or depth[i] > depth[put[e['line']]]): put[e['line']] = i
        kp = mp(poly0.buffer(200).difference(rm)) if not rm.is_empty else None
        endd = lambda C2, p, e: np.minimum(p+(99 if S.get('one_box') and e.get('stop', (0, 0))[0] else 0), C2.length-p+(99 if S.get('one_box') and e.get('stop', (0, 0))[1] else 0)); fz = lambda C2, q, e: np.clip(endd(C2, np.array([C2.project(Point(v)) for v in q]), e)/15., 0, 1) if und else 1.
        def parts(q, a=None):                                          # polyline pieces outside the peeled area
            if kp is None: return [q]
            return [np.array(x.coords)[:, :2] for x in lns(LineString(q).intersection(kp)) if x.length > .5]
        for i, e in enumerate(ED):
            lc = lcol(e['line'], S); col = hx(lc); g = e['g']; c = np.array(g.coords)[:, :2]
            if 'track' not in e: continue
            C2, (s0, s1), (t0, t1) = e['track'], e['span'], e['ends']; S['tracks'].append((l, e)); M.part = 4
            if not any(np.linalg.norm(np.array(C2.interpolate((s0+s1)/2).coords[0])-d) < 1.2 for d in done):
                done.append(np.array(C2.interpolate((s0+s1)/2).coords[0]))
                for q in parts(sub(C2, 0, C2.length, 5.)):
                    af = fz(C2, q, e); M.ribbon(q, -1.45, 1.45, zb, -1.41, hx('#7C7A75'), obj=M.new(), fl=NOLINE, alpha=af); M.ribbon(q, *((-.32, .32) if text else (-.62, .62)), zb, -1.385, col, obj=M.new(), fl=NOLINE, alpha=af)
                    for w in (-.7175, .7175): M.beam(q, w-.05, w+.05, zb, -1.36, -1.19, hx('#9BA2A7'), mat=METAL, fl=NOLINE, alpha=af)
                    if e['line'] in THIRD: M.beam(q, 1.36, 1.46, zb, -1.30, -1.05, hx('#D9C67A'), fl=NOLINE, alpha=af)
                    if e['line'] in OHL: M.beam(q, -.04, .04, zb, 3.30, 3.38, hx('#8E969B'), mat=METAL, fl=NOLINE, alpha=af)
                X = [x for x in np.arange(.3, C2.length-.3, .75) if keep(C2.interpolate(x).coords[0])]
                if X:
                    P = np.array([C2.interpolate(x).coords[0][:2] for x in X]); P2 = np.array([C2.interpolate(x+.05).coords[0][:2] for x in X]); v, f = D.cube(-.13, .13, -1.2, 1.2, -1.42, -1.34); D.inst(M, v, f, np.tile(hx('#B5B1A9'), (len(f), 1)), P, np.arctan2(P2[:, 1]-P[:, 1], P2[:, 0]-P[:, 0]), zb, fl=NOLINE, al=np.clip(endd(C2, np.array(X), e)/15., 0, 1) if und else None); M.pt[-1][:] = 4
                for i_, on in enumerate(e.get('stop', ())):
                    if on and und and S.get('one_box'):                # mapped end of the track: buffer stop
                        x = 1.2 if i_ == 0 else C2.length-1.2; p = np.array(C2.interpolate(x).coords[0][:2]); d = np.array(C2.interpolate(x+.5).coords[0][:2])-np.array(C2.interpolate(x-.5).coords[0][:2]); d /= np.linalg.norm(d); D.obox(M, p, d, .5, 2.3, zb, -.55, -.05, hx('#C23B30')); D.obox(M, p-d*.1, d, 1.5, .25, zb, -1.36, -.55, hx('#5B6166'), mat=METAL)
                if und and not S.get('one_box'):
                    for a, b in ((0, t0-.5), (t1+.5, C2.length)):
                        if b-a > 3 and keep(C2.interpolate((a+b)/2).coords[0]): D.lining(M, sub(C2, a, b, 4.)[::-1 if a == 0 else 1], zb, vf, fade=min(15., (b-a)*.55))
                elif not und:
                    for a, b in ((0, t0), (t1, C2.length)):
                        if b-a > 3: viaduct(M, sub(C2, a, b, 5.), zb, H, e['line'] in OHL)
            M.part = 2; top_ = 0
            for q in parts(c): M.ribbon(q, -.62 if text else -1.05, -.10, zb, .015, col, obj=M.new()); M.ribbon(q, *((-.98, -.70) if text else (-1.5, -1.13)), zb, .02, hx('#D9BE62'), fl=NOLINE); M.beam(q, -.10, .0, zb, -.35, .02, hx('#F3F2EE'), nt=(1.6, 1.6, 1.5))
            dr = [(min(d), max(d)) for d in e['doors'] if max(d)-min(d) > .4]
            if len(dr) >= 6 and e.get('psd', S.get('psd', True)):                     # platform screen doors / gates, true door positions
                top = top_ = 2.25 if und else 1.25; a0, a1 = max(0, dr[0][0]-3), min(g.length, dr[-1][1]+3); x = a0; ps = []; kk = lambda s: keep(g.interpolate(s).coords[0])
                for d0_, d1_ in dr: ps.append((x, d0_)); x = d1_
                ps.append((x, a1))
                for p0, p1 in ps:
                    if not (kk(p0) and kk(p1)): continue
                    if p1-p0 > .1: z = sub(g, p0, p1, 6); M.wall(z-normals(z)*.12, zb, .02, top, C['glass'], mat=GLASS, alpha=.42, fl=NOSHADOW); M.beam(z, -.15, -.09, zb, .02, .22, hx('#8A949B'), mat=METAL, fl=NOLINE)
                    for p in (p0, p1):
                        if .1 < p < g.length-.1: z = sub(g, max(0, p-.06), min(g.length, p+.06), 9); M.beam(z, -.22, -.04, zb, 0., top, hx('#7E8890'), mat=METAL, fl=NOLINE)
                for d0_, d1_ in dr:                                     # door leaves: slightly tinted, centre joint
                    if kk(d0_) and kk(d1_): z = sub(g, d0_, d1_, 6); M.wall(z-normals(z)*.10, zb, .02, top, hx('#D3E7EA'), mat=GLASS, alpha=.22, fl=NOSHADOW|NOLINE); z = sub(g, (d0_+d1_)/2-.03, (d0_+d1_)/2+.03, 6); M.beam(z, -.13, -.07, zb, 0, top, hx('#8E989E'), mat=METAL, fl=NOLINE)
                for q in parts(sub(g, a0, a1, 6)):
                    M.beam(q, -.24, -.02, zb, top, top+(.36 if und else .06), hx('#F1F0EC'), mat=METAL)
                    if und: M.wall((q-normals(q)*.245)[::-1], zb, top+.07, top+.29, col, fl=NOLINE, nt=tuple(1.2*float(v)/255 for v in col)); M.wall((q-normals(q)*.25)[::-1], zb, top-.03, top+.03, hx('#FBFAF5'), fl=NOLINE, nt=D.NT_CEIL)
            M.part = 2
            if und and top_ and text:                                  # terminus on the fascia over the platform doors
                a_, b_ = dest(e); tx = ' '.join(x for x in ('往'+a_ if a_ else '', b_) if x)
                for d0_, d1_ in dr[1::4] if tx else []:
                    m_ = (d0_+d1_)/2; q = np.array(g.interpolate(m_).coords[0][:2]); q2 = np.array(g.interpolate(min(m_+.5, g.length)).coords[0][:2]); t = (q2-q)/max(np.linalg.norm(q2-q), 1e-6); n = np.array([t[1], -t[0]])
                    if n@vf < 0 and keep(q): X3.label(M, tx, q+n*.262, rgt(n), zb, top_+.115, .155, (255, 255, 255) if np.dot(col, (.3, .59, .11)) < 175 else (25, 28, 32), reg, 'M', 1, nt=(2., 2., 2.))
            for f_ in (.2, .5, .8):                                    # platform signs across the platform edge, line colour
                q = np.array(g.interpolate(f_, normalized=True).coords[0][:2]); q2 = np.array(g.interpolate(min(f_+.01, 1), normalized=True).coords[0][:2]); t = (q2-q)/np.linalg.norm(q2-q); n = np.array([-t[1], t[0]])
                if keep(q): D.obox(M, q-n*2.6, n, 2.6, .14, zb, 2.45, 2.95, hx('#F4F4F1'), nt=D.NT_SIGN); sign_face(M, S, e, q-n*2.6, t, n, vf, zb, col, reg, text)
            if trains and not e.get('shut') and (i in put.values() or e.get('trn')):
                nc, lc_, w_, dpc, liv = stock(e['line'], S); L = nc*lc_; mids = [s0+(a+b)/2 for a, b in dr]
                mid = (mids[0]+mids[-1])/2 if len(dr) >= nc*dpc*.6 and len(mids) > 4 else (s0+s1)/2
                if len(mids) == nc*dpc: mid = (mids[0]+mids[-1])/2; lc_ = (mids[-1]-mids[0])/(nc-1/dpc) if nc*dpc > 6 else lc_; L = nc*lc_
                a = mid-L/2
                if a > 0 and a+L < C2.length: train(M, C2, a, nc, lc_, w_, zb, 0., lc, liv, mids, dpc, keep=keep, panto=e['line'] in OHL, dest=dest(e) if text else None, reg=reg); e['train'] = dict(cars=nc, length=round(L, 1))
        # structure under raised storeys
        if not und:
            M.part = 12; sl = mp(unary_union([floor, T]).buffer(0)); lower = unary_union([q['poly'].buffer(0) for q in Ls if q['z'] < zb-2]+[Polygon()]); P, J = D.grid(sl.buffer(-1.2), ax, 12., 7.5, oo); v, f = D.ngon(.55, 0, 1, 14)
            for p in P:
                z0 = max([q['z'] for q in Ls if q['z'] < zb-2 and shapely.contains_xy(q['poly'], *p)]+[float(H(p[None])[0])]); 
                if zb-z0 > 2.2 and not any(connector_rect(c, Ls).buffer(.6).contains(Point(p)) for c in S['conn']): w = v.copy(); M.add(np.c_[w[:, :2]+p, np.where(w[:, 2] > 0, zb, z0), np.where(w[:, 2] > 0, -.6, 0)], f, hx('#C3C1BC'))
            if not T.is_empty: M.flat(T, zb, -2.1, C['slab'], up=False); [M.wall(np.array(r.coords)[:, :2], zb, -2.1, -1.45, hx('#B5B3AE')) for p in polys(T) for r in [p.exterior, *p.interiors]]
        if l.get('slope'):                                             # the passage slopes: everything on it follows
            for i_ in range(nv, len(M.v)): v = M.v[i_].copy(); v[:, 2] += height(l, v[:, :2])-zb; M.v[i_] = v
    if reg == 'SC': orphans(S, RM)
    for c in S['conn']: add_connector(M, c)
    for e, d, w in loose_ends(S, H): w = w/2+.1; q = np.array([e[:2]-d*.05, e[:2]+d*1.7]); z = np.full(2, e[2]); M.beam(q, -w, w, z, -.28, .03, C['stair']); [(M.strip(np.c_[q+np.array([-d[1], d[0]])*sg*(w-.06), z, [.03, .03]], np.c_[q+np.array([-d[1], d[0]])*sg*(w-.06), z, [1.05, 1.05]], C['glass'], mat=GLASS, alpha=.35, fl=NOSHADOW|NOLINE)) for sg in (1, -1)]      # short landing where the survey ends
    M.part = 5
    for g in S['lifts']:
        q = g['g'].minimum_rotated_rectangle.buffer(-.05, join_style=2); z0, z1 = g['z']
        for r in [np.array(p.exterior.coords)[:, :2] for p in polys(q)]:
            n = len(r); M.add(np.r_[np.c_[r, np.full(n, z0), np.zeros(n)], np.c_[r, np.full(n, z1), np.full(n, 2.7)]], [f for i in range(n-1) for f in ([i, i+1, n+i+1], [i, n+i+1, n+i])], C['lift'], mat=GLASS, alpha=.30, fl=NOSHADOW)
            for i in range(n-1):
                p = r[i]; b = np.array([[-.09, -.09], [.09, -.09], [.09, .09], [-.09, .09], [-.09, -.09]])+p; M.add(np.r_[np.c_[b, np.full(5, z0), np.zeros(5)], np.c_[b, np.full(5, z1), np.full(5, 2.7)]], [f for j in range(4) for f in ([j, j+1, 6+j], [j, 6+j, 5+j])], hx('#7F8A92'), mat=METAL, fl=NOLINE)
        M.prism(q.buffer(-.15), z0, .1, 2.3, hx('#E3E7E9'), hx('#C9D2D7'), nt=(1.2, 1.2, 1.1)); M.prism(q.buffer(.05), z1, 2.7, 2.85, hx('#8B969E'), hx('#7F8A92'))
    street_exits(M, S, H); return M
def sign_face(M, S, e, p, t, n, vf, zb, col, reg, text):
    """hanging platform sign: line colour with station name and platform number"""
    m = t if t@vf < 0 else -t; r = rgt(m); f = p+m*.078; ink = (255, 255, 255) if np.dot(col, (.3, .59, .11)) < 175 else (25, 28, 32); nt = tuple(1.5*float(v)/255 for v in col)
    D.obox(M, p+m*.072, n, 2.56, .01, zb, 2.48, 2.92, col, nt=nt, fl=NOLINE)
    if not text: return
    if e['no'] and len(e['no']) < 3: D.obox(M, f-r*1.06, n, .36, .01, zb, 2.52, 2.88, hx('#FFFFFF'), nt=(2.4, 2.4, 2.4), fl=NOLINE); X3.label(M, e['no'], f-r*1.06+m*.012, r, zb, 2.585, .30, (25, 28, 32), reg, 'B', 1)
    zh, en = S['zh'], S['en']; k = min(1., 1.95/max(X3.width(zh, .25, reg), X3.width(en, .125, reg), .1)); X3.label(M, zh, f-r*.78, r, zb, 2.68, .25*k, ink, reg, 'M', 0, nt=(2.4, 2.4, 2.4)); X3.label(M, en, f-r*.78, r, zb, 2.53, .125*k, ink, reg, 'M', 0, nt=(2.4, 2.4, 2.4))
def viaduct(M, c, zb, H, ohl):
    """open track beyond the platforms: viaduct deck with parapets and piers, or ballast at grade"""
    M.part = 12; g = LineString(c); zg = H(c); con, dk = hx('#CBC9C4'), hx('#B7B5B0')
    if float(np.median(zb-zg)) < 3.4: M.ribbon(c, -2.5, 2.5, zb, -1.47, hx('#A8A29A'))
    else:
        M.beam(c, -2.35, 2.35, zb, -1.95, -1.46, con); M.beam(c, -1.25, 1.25, zb, -3.0, -1.95, dk)
        for s0, s1 in ((-2.35, -2.15), (2.15, 2.35)): M.beam(c, s0, s1, zb, -1.46, -.35, con)
        for x in np.arange(6, g.length, 24.):
            p = np.array(g.interpolate(x).coords[0]); z0 = float(H(p[None])[0]); d = np.array(g.interpolate(min(x+1, g.length)).coords[0])-np.array(g.interpolate(max(x-1, 0)).coords[0]); d /= np.linalg.norm(d)
            if zb-3-z0 < .5: continue
            v, f = D.ngon(.95, 0, 1, 18); up = v[:, 2] > 0; M.add(np.c_[v[:, :2]+p, np.where(up, zb, z0), np.where(up, -3.5, -.3)], f, con); D.obox(M, p, d, 1.7, 3.4, zb, -3.6, -3.0, con)
    if ohl:
        for x in np.arange(10, g.length, 38.):
            p = np.array(g.interpolate(x).coords[0]); d = np.array(g.interpolate(min(x+1, g.length)).coords[0])-np.array(g.interpolate(max(x-1, 0)).coords[0]); d /= np.linalg.norm(d); n = np.array([-d[1], d[0]]); m = hx('#8E969B'); D.obox(M, p+n*2.25, d, .16, .16, zb, -1.46, 4.6, m, mat=METAL); D.obox(M, p+n*1.1, n, 2.4, .08, zb, 4.2, 4.3, m, mat=METAL, fl=NOLINE); D.obox(M, p+n*.1, d, .06, .06, zb, 3.38, 4.25, m, mat=METAL, fl=NOLINE)
def portals(l, S, T0): return [LineString(sub(e['track'], a, b, 5.)) for e in l['edges'] if 'track' in e for a, b in ((max(0, e['ends'][0]-6), e['ends'][0]+4), (e['ends'][1]-4, min(e['track'].length, e['ends'][1]+6))) if b-a > 1]
def rail_phys():
    """physical tracks of the rail module (loaded fresh each run: elevations may still change, only x, y are used)"""
    if not hasattr(rail_phys, 'd'):
        import os; p = os.environ.get('STN_RAIL', '/home/user/prd-atlas/data/derived/')
        try: v = np.load(p+'rail_phys.npy', mmap_mode='r'); r = json.load(open(p+'rail.json')); rail_phys.d = (np.array(v[:, :2], float), r['phys'], {s['slug']: s for s in r['stations'] if s.get('slug')}, r)
        except Exception as e: print('  no rail data', e); rail_phys.d = None
    return rail_phys.d
def continuation(S, l, line, p, d, far):
    """real track beyond a platform end: p end point of the platform track, d outward direction"""
    R = rail_phys()
    if R is None: return None
    V, T, _, _ = R; o = np.array([S['ox'], S['oy']]); near = S.setdefault('_phys', [t for t in T if t.get('status', 'O') == 'O' and (np.abs(V[t['v0']:t['v0']+t['nv']]-o).max(1) < 900).any()]); best = None
    for t in near:
        c = V[t['v0']:t['v0']+t['nv']]-o
        if line and t.get('lines') and line not in t['lines']: continue
        g = LineString(c); x = g.distance(Point(p))
        if x > 1.6: continue
        s = g.project(Point(p)); q = np.array(g.interpolate(min(s+2, g.length)).coords[0])-np.array(g.interpolate(max(s-2, 0)).coords[0]); q /= np.linalg.norm(q)+1e-9
        if abs(q@d) < .97: continue
        L = g.length-s if q@d > 0 else s; k = x*2-min(L, far)*.2-(2 if t.get('kind') == 'main' else 0)
        if best is None or k < best[0]: best = (k, g, s, q@d > 0, L, x)
    if best is None: return None
    _, g, s, fw, L, x = best; w = min(far, L)
    if w < 12: return None
    c = sub(g, s, s+w, 4.) if fw else sub(g, s-w, s, 4.)[::-1]; w0 = p-c[0]; k = np.clip(1-np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]/20, 0, 1); return c+w0*k[:, None]
def follow(S, line, C, s0, s1, end, far):
    """platform end where the derived centre line leaves the real track: the real track itself, from the last point where both agree. returns (points outward, position on C where it starts)"""
    R_ = rail_phys()
    if R_ is None: return None
    V, T, _, _ = R_; o = np.array([S['ox'], S['oy']]); m = C.interpolate((s0+s1)/2); best = None
    for t in T:
        if t.get('status', 'O') != 'O' or line and t.get('lines') and line not in t['lines']: continue
        c = V[t['v0']:t['v0']+t['nv']]-o
        if np.abs(c).max(1).min() > 900: continue
        g = LineString(c); x = g.distance(m)
        if x < .4 and (best is None or x < best[0]): best = (x, g)
    if best is None: return None
    g = best[1]; X = np.arange((s0+s1)/2, s1, 1.) if end else np.arange((s0+s1)/2, s0, -1.); x = X[0]
    for q in X:
        if g.distance(C.interpolate(q)) > .4: break
        x = q
    if abs(x-(s1 if end else s0)) > 60: return None
    d = np.array(C.interpolate(x+(1 if end else -1)).coords[0])-np.array(C.interpolate(x).coords[0]); s = g.project(C.interpolate(x)); fw = (np.array(g.interpolate(min(s+1, g.length)).coords[0])-np.array(g.interpolate(max(s-1, 0)).coords[0]))@d > 0
    w = min(abs(x-(s1 if end else s0))+far, g.length-s if fw else s)
    return (sub(g, s, s+w, 4.) if fw else sub(g, s-w, s, 4.)[::-1], x) if w > 12 else None
def tracks(S, far=30.):
    """track centre lines of every platform edge, continued beyond the station box along the real alignment"""
    out = []
    for l in S['levels']:
        T = unary_union([u['g'] for u in l['units'] if u['k'] == 'track']+[Polygon()])
        for e in l['edges']:
            try: C2, s0, s1, t0, t1 = e['C2'] if 'C2' in e else extend(e['g'], T, far=far)
            except Exception as ex: print('  track fail', S['slug'], l['en'], ex); continue
            if 'C2' not in e:
                q = np.array(C2.coords); a, b = np.array(C2.interpolate(s0).coords[0]), np.array(C2.interpolate(s1).coords[0]); da = a-np.array(C2.interpolate(s0+3).coords[0]); db = b-np.array(C2.interpolate(s1-3).coords[0])
                ca, cb = continuation(S, l, e['line'], a, da/np.linalg.norm(da), t0*0+s0-t0+far), continuation(S, l, e['line'], b, db/np.linalg.norm(db), t1-s1+far); m0, m1 = s0, s1
                if ca is None: ca_ = follow(S, e['line'], C2, s0, s1, 0, s0-t0+far); ca, m0 = ca_ or (None, s0)
                if cb is None: cb_ = follow(S, e['line'], C2, s0, s1, 1, t1-s1+far); cb, m1 = cb_ or (None, s1)
                mid = sub(C2, m0, m1, 4.); pre = ca[::-1][:-1] if ca is not None else sub(C2, 0, s0, 4.)[:-1]; post = cb[1:] if cb is not None else sub(C2, s1, C2.length, 4.)[1:]
                e['snap'] = (ca is not None, cb is not None); g = LineString(np.r_[pre, mid, post]); s0, s1 = g.project(Point(a)), g.project(Point(b)); Tb = T.buffer(.3); ins = [x for x in np.arange(0, g.length, 1.) if Tb.contains(g.interpolate(x))]; t0, t1 = (min(ins), max(ins)) if ins else (s0, s1); t0, t1 = min(t0, s0), max(t1, s1); C2 = g
            e['track'], e['span'], e['ends'] = C2, (s0, s1), (t0, t1); out.append((l, C2))
    return out
def street_exits(M, S, H):
    done = []
    for l in S['levels']:
        for x in l['exits']:
            p = np.asarray(x['xy']); z = float(H(p[None])[0])
            if abs(l['z']-z) > 2.6 or any(np.linalg.norm(p-q) < 9 for q in done): continue
            done.append(p); c = min((c for c in S['conn'] if abs(c['p'][-1, 2]-l['z']) < 1.2), key=lambda c: np.linalg.norm(c['p'][-1, :2]-p), default=None); d = np.array([1., 0])
            if c is not None and np.linalg.norm(c['p'][-1, :2]-p) < 14: d = c['p'][-1, :2]-c['p'][0, :2]; d = d/np.linalg.norm(d); q = c['p'][-1, :2]-d*2.4
            else:
                q = p; d = D.axis_of(l)
                if S.get('op') != 'mtr': S.setdefault('kiosks', []).append((q, d, z)); x['street'] = z; continue      # no mapped stairs: only on ground that stays
            D.kiosk(M, q, d, z); x['street'] = z
