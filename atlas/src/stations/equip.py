"""Fittings by rule (q 2) for mainland stations, whose map holds platforms, halls, passages and exits, but hardly a stair: escalators, stairs and lifts between platform and hall and between passage and street, openings, paid area with gates, ticket machines, service counter, station rooms, platform screen doors.
Everything made here carries q=2 in data/stations/<slug>.json; S['rule'] counts it. Mapped parts are never moved; mapped stairs are kept and count as connections."""
import numpy as np, shapely
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union, nearest_points
from mesh import polys, lns
SLOPE = 1.732                                                            # escalators rise at 30 degrees
U_ = lambda g: unary_union(list(g)+[Polygon()])
def quad(a, d, L, w, s0=0.): n = np.array([-d[1], d[0]]); a = np.asarray(a)[:2]; return Polygon([a+d*s0-n*w/2, a+d*L-n*w/2, a+d*L+n*w/2, a+d*s0+n*w/2])
def axis(g):
    q = np.array(g.minimum_rotated_rectangle.exterior.coords); d = np.diff(q, axis=0)[:2]; L = np.linalg.norm(d, axis=1); k = int(L.argmax()); return d[k]/L[k], float(L.max()), float(L.min())
def walk(l): return U_(u['g'].buffer(0) for u in l['units'] if u['k'] in ('walk', 'other', 'open'))
def tracks(l): return U_(u['g'].buffer(0) for u in l['units'] if u['k'] == 'track')
def unit(k, g, paid, name=None): return dict(k=k, cat=k, name=name, paid=paid, g=MultiPolygon([p for p in polys(g) if p.area > .5]), occ=None, q=2)
def metro(S, e):
    import osm_station as O
    return O.metro_id(e['line']) or not e.get('rail') and e['line'] is not None
def body(W): b = W.buffer(-4.1, join_style=2).buffer(4.2, join_style=2).intersection(W); return MultiPolygon([p for p in polys(b) if p.area > 130])
def flight(S, a, d, dz, z0, mods, rest=0.):
    """escalators and stairs side by side from the point a upwards in direction d; long rises get a landing in the middle"""
    n = np.array([-d[1], d[0]]); W = sum(w for _, w in mods); x = -W/2; run = dz*SLOPE; o = []
    for k, w in mods:
        c = a+n*(x+w/2); x += w
        if rest: h = dz/2; r = run/2; o += [dict(k=k, p=np.array([[*c, z0], [*(c+d*r), z0+h]]), w=w-.1, q=2, rule=1, paid=True), dict(k=k, p=np.array([[*(c+d*(r+rest)), z0+h], [*(c+d*(run+rest)), z0+dz]]), w=w-.1, q=2, rule=1, paid=True)]
        else: o.append(dict(k=k, p=np.array([[*c, z0], [*(c+d*run), z0+dz]]), w=w-.1, q=2, rule=1, paid=True))
    if rest: o.append(dict(k='ramp', p=np.array([[*(a+d*(run/2-.1)), z0+dz/2], [*(a+d*(run/2+rest+.1)), z0+dz/2]]), w=W, q=2, rule=1, paid=True))
    S['con'] += o; return o
def clash(a, d, L, w, z0, dz, between):
    """does the flight run into a storey in between?"""
    for z, g in between:
        lo, hi = (z-4.4-z0)/dz*L, (z+3.4-z0)/dz*L; lo, hi = max(lo, 0), min(hi, L)
        if hi > lo and quad(a, d, hi, w+.6, lo).intersects(g): return True
    return False
def links(S, lo, up, z0, z1, d, n, between, used, near=None, wide=99.):
    """up to n flights between two floors, spread along the platform: the foot stands on the lower floor, the head with its landing on the upper one"""
    dz = z1-z0; out = []; rest = 3. if dz > 11.5 else 0.; run = dz*SLOPE+rest; nn = np.array([-d[1], d[0]]); L_ = lo.buffer(-1.05, join_style=2)
    if L_.is_empty or dz < 2.5: return out
    c = shapely.get_coordinates(lo); s0, s1 = (c@d).min(), (c@d).max(); tgt = np.linspace(s0, s1, 2*n+1)[1::2]
    for t in tgt:
        best = None
        for mods in ([('escalator', 1.65), ('stairs', 2.3), ('escalator', 1.65)], [('escalator', 1.6), ('stairs', 1.9)], [('escalator', 1.6)], [('stairs', 1.7)], [('stairs', 1.3)]):
            W = sum(w for _, w in mods)
            if W > wide-(1.9 if W > 1.4 else 1.3): continue
            for s in np.arange(s0+1, s1-1, 2.):
                if abs(s-t) > max(26., .6*(s1-s0)/n): continue
                x = LineString([d*s-nn*900, d*s+nn*900]).intersection(L_)
                for seg in lns(x):
                    if seg.length < W*.0+.1: continue
                    m = np.array(seg.interpolate(.5, normalized=True).coords[0][:2]); off = [0.] if seg.length < W+3 else [0., seg.length/2-W/2, -(seg.length/2-W/2)]
                    for o in off:
                        a = m+nn*o
                        for sg in (1, -1):
                            e = d*sg; foot = quad(a, e, min(run, 4.6), W, -1.7)
                            if not lo.buffer(-.55).contains(foot): continue
                            head = quad(a, e, run+2.3, W, run-.3)
                            if not up.buffer(.2).contains(head): continue
                            r = quad(a, e, run+1.9, W+.7, -1.6)
                            if r.intersects(used) or clash(a, e, run, W, z0, dz, between): continue
                            over = quad(a, e, run, W, 4.).difference(lo.buffer(.1)).area; mid = (s0+s1)/2; q = abs(s+sg*run/2*0-t)+.5*abs(o)+2.*over+(0 if (mid-s)*sg >= 0 else 7.)
                            if best is None or q < best[0]: best = (q, a, e, mods, r)
            if best: break
        if best: _, a, e, mods, r = best; flight(S, a, e, dz, z0, mods, rest); used = used.union(r); out.append((a, e, run, sum(w for _, w in mods), r))
    return out
def lift(S, lo, up, z0, z1, d, between, used):
    """one lift between the two floors, near the middle of the platform"""
    c = np.array(lo.centroid.coords[0]); nn = np.array([-d[1], d[0]]); L_ = lo.buffer(-1.4).intersection(up.buffer(-1.4)).difference(used.buffer(1.5)); bt = [g for z, g in between]
    for g in bt: L_ = L_.difference(g.buffer(1.6))
    if L_.is_empty: return used
    x = LineString([c-d*300, c+d*300]).intersection(L_); g = x if not x.is_empty else L_; p = np.array(shapely.shortest_line(Point(c), g).coords[-1][:2])
    if not lo.buffer(-.9).contains(Point(p).buffer(1.2)): return used
    S['con'].append(dict(k='lift', p=np.array([[*p, z0], [*p, z1]]), q=2, rule=1, paid=True)); return used.union(Point(p).buffer(1.9))
def halls(S):
    """a hall over platforms that have none, and pieces of one storey that belong together joined"""
    Ls = S['levels']; und = [l for l in Ls if l['z'] < S['ground_z']-3]
    for b in [l for l in und if any(metro(S, e) for e in l['edges'])]:
        TR = tracks(b); pl = [p for p in polys(U_(u['g'].buffer(.35, join_style=2) for u in b['units'] if u['k'] == 'platform').buffer(-.35, join_style=2)) if p.area > 90]; B_ = U_(body(walk(l)) for l in Ls if 3.4 < l['z']-b['z'] < 16. and not l.get('transfer')); bare = [p for p in pl if B_.intersection(p.union(TR.intersection(p.buffer(5.)))).area < 170]
        if not bare or S['ground_z']-b['z'] < 8.6: continue
        d = axis(max(bare, key=lambda p: p.area))[0]; G = []                    # neighbouring platforms get one hall
        for p in bare:
            g = next((g for g in G if abs(axis(g[0])[0]@axis(p)[0]) > .97 and min(q.distance(p) for q in g) < 13), None); g.append(p) if g else G.append([p])
        for g in G:
            P = U_(g); core = P.union(TR.intersection(P.buffer(5.))); d, _, _ = axis(max(g, key=lambda p: p.area)); nn = np.array([-d[1], d[0]]); c = shapely.get_coordinates(core); c = d*np.mean([(shapely.get_coordinates(P)@d).min(), (shapely.get_coordinates(P)@d).max()])+nn*np.mean([(c@nn).min(), (c@nn).max()]); L = np.ptp(shapely.get_coordinates(P)@d); W = np.ptp(shapely.get_coordinates(core.intersection(P.buffer(7)))@nn); L = min(L, 190.)
            up = min((l for l in Ls if 3.6 < l['z']-b['z'] < 12 and l['z'] < S['ground_z']-2.5 and not any(u['k'] == 'track' and u['g'].intersection(core).area > 30 for u in l['units'])), key=lambda l: (l['z']-b['z'] < 4.4, l['z']-b['z']), default=None); h = .62*L; H = quad(c-d*h/2, d, h, W); bl = U_(tracks(l).buffer(1.) for l in Ls if up is None and abs(l['z']-(b['z']+6.2)) < 4.2 and l is not b)
            if up is None:
                near = min((l for l in Ls if l is not b and abs(l['z']-(b['z']+6.2)) < 1.4 and l['edges']), key=lambda l: abs(l['z']-(b['z']+6.2)), default=None)
                if near is not None: up = near; bl = tracks(near).buffer(.05)      # the crossing line has its platforms on this floor: the hall joins them
            if up is None:
                z = min(b['z']+6.2, S['ground_z']-4.6)
                if z-b['z'] < 4. or H.intersection(bl).area > .5*H.area: continue
                up = dict(ord=b['ord']+1 if b['ord'] < -1 else -1, z=round(z, 2), zh='站厅', en='Concourse', short='', zh_short='', poly=MultiPolygon(), units=[], doors=[], platforms=[], exits=[], gates=[], shops=[], edges=[], amen=[], q=2); Ls.append(up); Ls.sort(key=lambda l: l['z'])
            up['units'].append(unit('walk', H.difference(bl), False)); S['rule']['halls'] += 1; up['transfer'] = up.get('transfer', up.get('q') == 2) and any(l['z'] > up['z']+3 and l['z'] < S['ground_z']-2.5 and not l['poly'].is_empty for l in Ls)
    for l in Ls:
        W = walk(l)
        if l['z'] > S['ground_z']-2.5 or W.is_empty: continue
        no = tracks(l).buffer(.5); big = [p for p in polys(W.buffer(.05)) if p.area > 60]; big.sort(key=lambda p: -p.area); A = big[:1]
        for p in big[1:]:
            q = min(A, key=lambda a: a.distance(p)); dd = q.distance(p)
            if dd < 32:
                s = np.array(shapely.shortest_line(q, p).coords)[:, :2]; w = min(9., max(4., min(axis(p)[2], axis(q)[2])*.7)); v = (s[1]-s[0])/max(dd, 1e-6) if dd > .05 else None
                if v is not None:
                    j = quad(s[0]-v*1.5, v, dd+3., w)
                    if j.intersection(no).area < 1.: l['units'].append(unit('walk', j.difference(no), False)); S['rule']['joined'] += 1
            A.append(p)
def exits(S, used):
    """every mapped exit gets its way up: escalator and stairs at the end of the passage, or a short passage to the exit where the map has none"""
    gz = S['ground_z']; Ls = S['levels']; X = [x for l in Ls if abs(l['z']-gz) < 3.5 for x in l['exits']]; Hs = [l for l in Ls if l['z'] < gz-3 and not walk(l).is_empty]; Hs = Hs or [l for l in Ls if l['z'] < gz-3 and l['edges']][-1:]; cut = {}; done = []; feet = []
    for x in X:
        p = np.asarray(x['xy'], float)[:2]
        if any(c['p'][:, 2].max() > gz-1.5 and min(np.linalg.norm(c['p'][i][:2]-p) for i in (0, -1)) < 14 for c in S['con'] if len(c['p']) > 1) or any(np.linalg.norm(p-q) < 5 for q in done) or not Hs: continue
        W_ = {id(l): (walk(l) if not walk(l).is_empty else l['poly'].buffer(0).difference(tracks(l))).difference(cut.get(id(l), Polygon())) for l in Hs}; l = min(Hs, key=lambda l: W_[id(l)].distance(Point(p))+.6*(gz-l['z'])); W = W_[id(l)]; dz = gz-l['z']; run = dz*SLOPE; rest = 3. if dz > 11.5 else 0.; run += rest
        if W.is_empty or W.distance(Point(p)) > 75: continue
        no = U_(tracks(k).union(k['poly'] if k is not l else Polygon()).buffer(.6) for k in Ls if k['z'] > l['z']-3.5 and k['z'] < gz-1); best = None; B = body(W); narrow = W.difference(B.buffer(2.))
        for t in np.arange(0, 360, 7.5):
            u = np.array([np.cos(np.radians(t)), np.sin(np.radians(t))]); f = p+u*run; r = quad(f, -u, run, 4.2, -2.2)
            if r.intersects(used) or r.intersection(no).area > 1.: continue
            D_ = W.distance(Point(f)); land = quad(f, -u, .5, 3., -2.); on = W.buffer(.4).contains(land); q = 0. if on else 9.+D_; q += .25*r.intersection(B).area/4.2+(0. if r.intersection(narrow).area > .55*r.area else 3.)
            if best is None or q < best[0]: best = (q, u, f, r, on)
        if best is None or best[0] > 70: continue
        _, u, f, r, on = best
        if not on:                                                       # short passage from the hall to the foot of the stairs
            s = shapely.shortest_line(W, Point(f+u*1.)); a = np.array(s.coords[0][:2]); v = f+u*1.-a; m = np.linalg.norm(v); j = [quad(f, u, 3., 4.6, -.3)]
            if m > .3: v /= m; j.append(quad(a-v*1.2, v, m+1.6, 4.6))
            j = U_(j).difference(tracks(l).buffer(.3))
            if j.intersection(no).area > 3. or j.intersection(quad(f, -u, run, 4.2, .3)).area > 2.: continue
            l['units'].append(unit('walk', j, False)); S['rule']['passages'] += 1
        flight(S, f, -u, dz, l['z'], [('escalator', 1.6), ('stairs', 2.2)], rest); used = used.union(r); done.append(p); feet.append((l, f, -u, 4.2)); S['rule']['exits'] += 1
        cut[id(l)] = U_([cut.get(id(l), Polygon()), quad(f, -u, run+40., 4.6, 4.2).intersection(quad(f, -u, run+3., 30., 4.2)).intersection(narrow.union(r.buffer(.3)))])
    for l in Hs:                                                         # the passage ends at the stairs, not below them
        c = cut.get(id(l))
        if c is None: continue
        for k in l['units']:
            if k['k'] == 'walk': k['g'] = MultiPolygon([p for p in polys(k['g'].buffer(0).difference(c)) if p.area > 6])
    return used, feet
def furnish(S, l, tops, used, feet=()):
    """paid area round the heads of the platform stairs, gates on its border, machines and service counter beside them, station rooms along a free wall.
    tops: (point, direction, run, width, outline, axis of the platform, outline of platform and tracks)"""
    W = walk(l).buffer(.02).buffer(0); B = body(W); paid = []; rooms = []; A_ = W.difference(B.buffer(.05))
    if W.is_empty: return
    if l.get('transfer'):                                                # a hall that only links two lines lies inside the gates
        l['units'] = [u for u in l['units'] if u['k'] not in ('walk', 'other', 'open')]+[dict(unit('walk', W, True), q=2)]; return
    M = [p for p in polys(A_) if p.area > 12]+[quad(a, -e, 5.5, w+1.4, -.3).intersection(W) for a, e, w in feet if B.buffer(-1).contains(Point(a-e*1.))]
    for b in polys(B):
        T = [t for t in tops if t[4].intersects(b)]
        if not T or b.area < 220: paid += [b] if T else []; continue
        G = []                                                          # one group per platform direction
        for t in T:
            d = t[5]; core = t[6]; g = next((g for g in G if abs(g[0]@d) > .97 and g[2].distance(core) < 3), None)
            if g: g[1].append(t); g[2] = g[2].union(core)
            else: G.append([d, [t], core])
        P = []
        for d, T_, core in G:
            nn = np.array([-d[1], d[0]]); v = shapely.get_coordinates(core)@nn; arm = b.intersection(Polygon([d*-999+nn*(v.min()-9), d*999+nn*(v.min()-9), d*999+nn*(v.max()+9), d*-999+nn*(v.max()+9)])); arm = max(polys(arm), key=lambda k: k.area, default=None)
            if arm is None: continue
            c = shapely.get_coordinates(arm)@d; q = np.concatenate([shapely.get_coordinates(t[4]) for t in T_])@d; s0, s1 = max(q.min()-3.5, c.min()), min(q.max()+3.5, c.max()); L = c.max()-c.min(); keep = max(7., .12*L)
            if len(G) == 1 and s0-c.min() < keep and c.max()-s1 < keep:  # some free hall must remain: at the end with more passages
                n0 = sum(np.array(m.centroid.coords[0])@d < (s0+s1)/2 for m in M)
                if n0 >= len(M)-n0: s0 = max(s0, c.min()+keep)
                else: s1 = min(s1, c.max()-keep)
            s0 = c.min()-1 if s0-c.min() < 4 else s0; s1 = c.max()+1 if c.max()-s1 < 4 else s1; P.append(arm.intersection(Polygon([d*s0-nn*999, d*s1-nn*999, d*s1+nn*999, d*s0+nn*999])))
        hd = U_(t[4].buffer(1.2) for t in T); P = U_(P)
        for m in M:
            t = m.buffer(.4).intersection(b)
            if t.is_empty or not t.intersects(P): continue
            d = G[0][0] if len(G) == 1 else max(G, key=lambda g: -g[2].distance(t))[0]; P = P.difference(shapely.affinity.rotate(t.centroid.buffer(max(5.4, min(t.length/3, 9.)), cap_style='square'), np.degrees(np.arctan2(d[1], d[0])), origin=t.centroid).difference(hd))
        P = MultiPolygon([k for k in polys(P.buffer(-1.6, join_style=2).buffer(1.6, join_style=2).intersection(b)) if k.area > 30]); paid.append(P); free = b.difference(P.buffer(.01))
        for f in polys(free):                                            # one bank of gates on every stretch of border, wide enough for it
            if f.area < 16: continue
            K = []
            for t in lns(shapely.line_merge(P.boundary.intersection(f.buffer(.08)))):
                x = np.array(t.simplify(.3).coords)[:, :2]; k = np.linalg.norm(np.diff(x, axis=0), axis=1); K += [(k[i], x[i], x[i+1]) for i in range(len(k)) if k[i] > 3.6]
            K.sort(key=lambda k: -k[0])
            for n_, (k, a, e) in enumerate(K[:2 if f.area > 90 else 1]):
                u = (e-a)/k
                for v in ([.5] if k < 24 else [.28, .72]): l['gates'].append(dict(en='', xy=a+(e-a)*v, q=2)); S['rule']['gates'] += 1
                if n_ or f.area < 60: continue
                h = np.array([-u[1], u[0]]); h = h if f.contains(Point((a+e)/2+h*.5)) else -h; l['amen'].append(dict(c='information', xy=(a+e)/2+u*min(k/2-1.5, 7.2)+h*1.1, q=2)); S['rule']['counters'] += 1; Q = f.boundary.difference(P.buffer(3.2)).difference(U_(M).buffer(2.5)); Q = [g for g in lns(shapely.line_merge(Q)) if g.length > 6]
                for g in sorted(Q, key=lambda g: g.distance(Point(a)))[:2]:
                    a1, a2 = [np.array(g.interpolate(min(5., g.length*.5)+z).coords[0][:2]) for z in (0, .5)]; n = np.array([-(a2-a1)[1], (a2-a1)[0]]); n = n/max(np.linalg.norm(n), 1e-6); n = n if f.contains(Point(a1+n*.8)) else -n; l['amen'].append(dict(c='vendingmachine', xy=a1+n*1., q=2)); S['rule']['machines'] += 1
        gt = U_(Point(g['xy']).buffer(6.) for g in l['gates']); am = U_(Point(g['xy']).buffer(2.6) for g in l['amen']); sm = U_(M).buffer(3.2); tp = U_(t[4].buffer(2.4) for t in T)
        for d, T_, core in G:                                            # station rooms: a strip along each long wall, where nothing else stands
            nn = np.array([-d[1], d[0]]); v = shapely.get_coordinates(core)@nn; arm = b.intersection(Polygon([d*-999+nn*(v.min()-9), d*999+nn*(v.min()-9), d*999+nn*(v.max()+9), d*-999+nn*(v.max()+9)])); arm = max(polys(arm), key=lambda k: k.area, default=None)
            if arm is None: continue
            c = shapely.get_coordinates(arm); w = np.ptp(c@nn); L = np.ptp(c@d)
            if w < 13: continue
            for sg in (1, -1):
                e = np.percentile(c@(nn*sg), 100); dp = min(5.2, .24*w); lo, hi = (c@d).min(), (c@d).max(); face = LineString([d*lo+nn*sg*(e-dp), d*hi+nn*sg*(e-dp)]); strip = arm.intersection(Polygon([d*lo+nn*sg*(e-dp), d*hi+nn*sg*(e-dp), d*hi+nn*sg*(e+1), d*lo+nn*sg*(e+1)])).difference(unary_union([gt, am, sm, tp]+[g for _, g, _ in rooms])); tot = 0.; i = 0
                for k in sorted(polys(strip), key=lambda k: -k.area):
                    x = shapely.get_coordinates(k)@d
                    if np.ptp(x) < 6 or k.area < .7*dp*np.ptp(x): continue
                    s = x.min()+.6
                    while s+5 < x.max() and tot < .36*L:
                        h = min(s+7.4, x.max()-.4); g = k.intersection(Polygon([d*s-nn*999, d*h-nn*999, d*h+nn*999, d*s+nn*999])).buffer(-.05); s += 7.5
                        if g.area > 16 and len(polys(g)) == 1:
                            rooms.append(('toilet' if i == 3 else 'room', g, P.contains(g.centroid))); f = max(lns(face.buffer(.25).intersection(g.boundary)), key=lambda f: f.length, default=None); i += 1; tot += 7.5
                            if f is not None and f.length > 2: m = f.length*.3; l['doors'].append(np.array([f.interpolate(m).coords[0][:2], f.interpolate(m+1.1).coords[0][:2]]))
    R = U_(g.buffer(.02) for _, g, _ in rooms); P = U_(paid).difference(R); rest = W.difference(P).difference(R); l['units'] = [u for u in l['units'] if u['k'] not in ('walk', 'other', 'open')]+[dict(unit('walk', rest, False), q=1), dict(unit('walk', P, True), q=1)]+[unit(k, g, p) for k, g, p in rooms]; S['rule']['rooms'] += len(rooms); l['units'] = [u for u in l['units'] if not u['g'].is_empty]
FULL = {'广州南': ('广州南站', 'Guangzhou South Railway Station'), '广州东': ('广州东站', 'Guangzhou East Railway Station'), '广州北': ('广州北站', 'Guangzhou North Railway Station'), '广州白云': ('广州白云站', 'Guangzhou Baiyun Railway Station'),
        '佛山西': ('佛山西站', 'Foshan West Railway Station'), '佛山': ('佛山火车站', 'Foshan Railway Station'), '东莞西': ('东莞西站', 'Dongguan West Railway Station'), '深圳北': ('深圳北站', 'Shenzhen North Station')}      # railway stations as the metro operators sign them
def names(S):
    """the name that the maps use (rail module), with the main-line stations in full"""
    import rule_station as R, osm_station as O
    c = [s for s in R.rail()[0]['stations'] if np.hypot(s['xy'][0]-S['ox'], s['xy'][1]-S['oy']) < 320 and O.norm(s['zh']) == O.norm(S['zh'])]
    if c: s = min(c, key=lambda s: np.hypot(s['xy'][0]-S['ox'], s['xy'][1]-S['oy'])); S['zh'], S['en'] = FULL.get(s['zh'], (s['zh'], s['en']))
    op = [l['line'] for l in c[0]['lines'] if l.get('status', 'O') == 'O'] if len(c) == 1 else [l['line'] for l in min(c, key=lambda s: np.hypot(s['xy'][0]-S['ox'], s['xy'][1]-S['oy']))['lines'] if l.get('status', 'O') == 'O'] if c else []
    for l in S['levels']:                                                # an edge without a line belongs to the only line of its floor
        k = {e['line'] for e in l['edges']}-{None}
        for e in l['edges']: e['line'] = next(iter(k)) if e['line'] is None and len(k) == 1 else e['line']
        if not l['zh'] and l['edges']: l['zh'], l['en'] = '站台', 'Platforms'
        elif not l['zh'] and l['z'] > S['ground_z']-2.2: l['zh'], l['en'] = '地面', 'Street level'
    LC = {l['id']: l.get('colour') for l in R.rail()[0]['lines']}
    for l in S['levels']:                                                # platforms that are built while the line runs through: no train, nobody on them, not in the title
        for e in l['edges']:
            if op and e['line'] in LC and e['line'] not in op: e['shut'] = True; S['colors'].setdefault(e['line'], LC[e['line']])
    has = {e['line'] for l in S['levels'] for e in l['edges'] if not e.get('shut')}; S['lines'] = [l for l in S['lines'] if l in has or not op or l in op]+[l for l in op if l not in S['lines']]
    for l in S['lines']: S['colors'].setdefault(l, LC[l]) if LC.get(l) else None
def caps(S, far=9.):
    """ends of passages below ground at which nothing leads on: [(storey, middle of the end, direction outwards, width, distance back to the last stair, lift, bend or hall)]"""
    out = []
    for l in S['levels']:
        if l['z'] > S['ground_z']-2.2: continue
        T = tracks(l); PF = U_(u['g'].buffer(0) for u in l['units'] if u['k'] == 'platform'); W = l['poly'].buffer(.05).buffer(-.05).difference(U_([T, PF.buffer(1.)])); near = [LineString(np.asarray(c['p'], float)[:, :2]) if np.ptp(np.asarray(c['p'], float)[:, :2], axis=0).max() > .1 else Point(c['p'][0][:2]) for c in S['con'] if np.min(np.abs(np.asarray(c['p'], float)[:, 2]-l['z'])) < 1.2 or c['p'][0][2] < l['z'] < c['p'][-1][2]]+[Point(x['xy']) for m in S['levels'] for x in m['exits']]
        near += [c['g'] for c in S.get('conn', []) if hasattr(c, 'get') and c.get('g') is not None]
        for p in polys(W):
            if p.area < 25: continue
            q = p.simplify(.35); c = np.array((q.exterior if q.exterior.is_ccw else Polygon(q.exterior.coords[::-1]).exterior).coords)[:-1, :2]; n = len(c); hall = p.buffer(-4.1).buffer(4.3); K = U_(near+[hall]); rest = U_([g for g in polys(l['poly'].buffer(.05)) if not g.buffer(-.2).intersects(p)]+[T, PF])
            for i in range(n):
                a, b, z, y = c[i], c[(i+1) % n], c[i-1], c[(i+2) % n]; w = np.linalg.norm(b-a)
                if not 1.8 < w < 9.5: continue
                d = (b-a)/w; u, v = a-z, y-b; lu, lv = np.linalg.norm(u), np.linalg.norm(v)
                if min(lu, lv) < 2.5 or d@u/lu > .5 or -(d@v)/lv < -.5: continue
                cr = lambda s, t: s[0]*t[1]-s[1]*t[0]
                if cr(u/lu, d) < .5 or cr(d, v/lv) < .5: continue
                m = (a+b)/2; e = np.array([d[1], -d[0]]); M_ = Point(m)
                if rest.distance(M_) < 1.5 or hall.distance(M_) < 1.: continue
                D = K.distance(M_) if not K.is_empty else 999.
                if D > far: out.append((l, m, e, w, D))
    return out
def railhall(S):
    """large main-line station on a deck: the floor of the waiting hall over the tracks with stairs down to every platform (by rule), the roof shell of the building model over the far half"""
    import ground as G
    for l in [l for l in S['levels'] if l['z'] > S['ground_z']+3 and sum(bool(e.get('rail')) for e in l['edges']) > 7]:
        P = U_(u['g'] for u in l['units'] if u['k'] == 'platform'); lm = G.landmarks(); B = [(g, it) for i, g, it in G.buildings(S, P) if it['lm'] and int(it['lm']) in lm and lm[int(it['lm'])].get('kind') != 'tile' and g.intersection(P).area > .4*P.area]
        if not B: continue
        g, it = B[0]; d = axis(max(polys(P), key=lambda p: p.area))[0]; n = np.array([-d[1], d[0]]); c = np.array(g.centroid.coords[0]); v = shapely.get_coordinates(P)@n; z = round(l['z']+9.6, 2); b = max(polys(Polygon([c+d*s*62+n*(t-c@n) for s, t in ((-1, v.min()-3), (1, v.min()-3), (1, v.max()+3), (-1, v.max()+3))]).intersection(g)), key=lambda p: p.area)
        h = dict(ord=l['ord']+1, z=z, zh='候车厅', en='Waiting hall', short='', zh_short='', poly=MultiPolygon([b]), units=[unit('walk', b, True)], doors=[], platforms=[], exits=[], gates=[], shops=[], edges=[], amen=[], q=2, whole=True); S['levels'].append(h); S['levels'].sort(key=lambda l: l['z']); S['rule']['halls'] += 1; used = Polygon()
        for p in polys(P):
            for r in links(S, p, b, l['z'], z, d, 2, [], used, wide=axis(p)[2]): used = used.union(r[4]); S['rule']['flights'] += 1
        S['railhall'] = dict(lm=int(it['lm']), g=g, d=d, z=z, floor=b, used=used, seats=h)
        for k, e in enumerate(l['edges']): e['trn'] = (k*7) % 5 < 3
def equip(S):
    if S is None or S.get('reg') != 'SC' or S.get('rule') or S.get('by_rule'): return S
    names(S)
    gz = S['ground_z']; S['rule'] = dict(halls=0, joined=0, passages=0, flights=0, lifts=0, exits=0, gates=0, counters=0, machines=0, rooms=0); Ls = S['levels']
    for l in Ls:
        l.setdefault('amen', []); [e.__setitem__('psd', bool(metro(S, e))) for e in l['edges']]
        for u in l['units']: u['g'] = MultiPolygon(polys(u['g'].buffer(0)))
    for l in Ls:                                                         # doors of the trains that stop there
        for e in l['edges']:
            n, lc, _, dp, *_ = S['stock'].get(e['line'], (6, 22.8, 3., 5)); L = e['g'].length; n = min(n, int((L+4)/lc)); e['doors'] = [(x-.95, x+.95) for i in range(n) for j in range(dp) for x in [L/2-n*lc/2+i*lc+lc*(j+.5)/dp] if x-.95 > .1 and x+.95 < L-.1] if e['psd'] and not e['doors'] else e['doors']
    S['psd'] = any(e['psd'] for l in Ls for e in l['edges']); halls(S); Ls = S['levels']; used = U_(LineString(c['p'][:, :2]).buffer(1.6) for c in S['con'] if len(c['p']) > 1 and np.ptp(c['p'][:, :2], axis=0).max() > .5); used, feet = exits(S, used); tops = {}
    solid = lambda l: U_(u['g'].buffer(0) for u in l['units'])
    for b in sorted(Ls, key=lambda l: l['z']):
        if b['z'] > gz-3: continue
        if b.get('transfer'): pl = polys(walk(b).buffer(.05))
        elif b['edges'] and any(e['psd'] for e in b['edges']): pl = polys(U_(u['g'].buffer(.35, join_style=2) for u in b['units'] if u['k'] == 'platform').buffer(-.35, join_style=2))      # the two halves of an island platform are one
        else: continue
        for p in pl:
            if p.area < 90: continue
            d, L, w = axis(p); wide = p.area/max(L, 1); n = 2 if L < 75 or b.get('transfer') else 3 if L < 150 else 4; got = 0; core = p.union(tracks(b).intersection(p.buffer(5.)))
            for up in sorted([l for l in Ls if l['z'] > b['z']+3 and l['z'] < gz-2.2], key=lambda l: l['z']):
                own = bool(up['edges']); F = walk(up)
                if own: F = F.union(U_(q['g'].buffer(.3, join_style=2) for q in up['units'] if q['k'] == 'platform'))
                bt = [(l['z'], solid(l)) for l in Ls if b['z']+1 < l['z'] < up['z']-1]
                if F.is_empty or F.intersection(p).area < 25: continue
                R = links(S, p, F.difference(tracks(up)), b['z'], up['z'], d, 1 if own else max(1, min(n, int(F.intersection(p).area/110)+1)), bt, used, wide=wide)
                for r in R: used = used.union(r[4]); got += 1; S['rule']['flights'] += 1; tops.setdefault(id(up), []).append((*r, d, core))
                if R and not own: k = len(S['con']); used = lift(S, p, F, b['z'], up['z'], d, bt, used); S['rule']['lifts'] += len(S['con'])-k; break
            if not got and p.area > 200 and b.get('transfer'):               # a transfer hall under no other floor: a landing over it, joined to the nearest passage of the storey above
                for up in sorted([l for l in Ls if l['z'] > b['z']+3 and l['z'] < gz-2.2 and not walk(l).is_empty and walk(l).distance(p) < 90], key=lambda l: l['z']):
                    a_, b_ = [np.array(q.coords[0][:2]) for q in nearest_points(walk(up), p.buffer(-4.))]; bt = [(l['z'], solid(l)) for l in Ls if b['z']+1 < l['z'] < up['z']-1]; run = (up['z']-b['z'])*SLOPE+7.; bl = tracks(up).buffer(1.); c_ = np.array(p.centroid.coords[0])
                    for at in (b_, c_, (b_+c_)/2):
                        pad = quad(at-d*run/2, d, run+5., min(7.5, w-1.5)); arm = LineString([a_, at]).buffer(2.6, cap_style='square'); N = pad.union(arm)
                        if N.intersects(bl): continue
                        R = links(S, p, N, b['z'], up['z'], d, 1, bt, used, wide=wide)
                        if not R: continue
                        up['units'].append(unit('walk', N.difference(walk(up)), True)); used = used.union(R[0][4]); got += 1; S['rule']['flights'] += 1; S['rule']['passages'] = S['rule'].get('passages', 0)+1; tops.setdefault(id(up), []).append((*R[0], d, core)); break
                    if got: break
            if not got: S['rule'].setdefault('no_link', []).append((b['ord'], [round(v) for v in p.centroid.coords[0]], round(p.area)))
    for l in Ls:
        if l['z'] < gz-2.2 and not walk(l).is_empty: furnish(S, l, tops.get(id(l), []), used, [f[1:] for f in feet if f[0] is l])
        if l['z'] > gz: continue
        g = U_(u['g'].buffer(.03) for u in l['units'] if u['k'] != 'track'); l['poly'] = MultiPolygon(polys(unary_union([l['poly'].buffer(0) if not S['rule']['exits'] or l['edges'] else Polygon(), g]).buffer(.01)))
    for l in Ls:
        if not l['zh'] and not l['edges'] and l['z'] < gz-2.2 and l['poly'].area > 150: l['zh'], l['en'] = '站厅', 'Concourse'
    railhall(S); return S
