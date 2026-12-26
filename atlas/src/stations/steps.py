"""Storeys of the survey that are not flat: a passage whose outer end lies on a mid-height lobby is published as one floor with one height, while the 3D walking network gives the true heights along it. The floor is split there; the parts keep their surveyed outlines and get the height of the network (q 0)."""
import os, json, re, collections, numpy as np, shapely
from shapely.geometry import MultiPoint
from mesh import *
R = '/home/user/prd-atlas/data/raw/stations/'; NET = None
norm = lambda t: re.sub(r'\s+', ' ', t or '').strip().lower()
def walks():
    global NET
    if NET is None:
        p = R+'indoor_walk2.json'
        if not os.path.exists(p):
            o = {}
            for f in json.load(open(R+'indoor_network.geojson'))['features']:
                q, c = f['properties'], f['geometry']['coordinates']
                if q['FeatureType'] != 'Footway' or not q.get('AliasNameEN'): continue
                a = re.split(r' Station\b', q['AliasNameEN'], maxsplit=1)
                if len(a) == 2: o.setdefault(norm(a[0]), []).append((norm(a[1]), c, q['WheelchairBarrier'] == 'True'))
            json.dump(o, open(p, 'w'))
        NET = json.load(open(p))
    return NET
def height(l, q):
    """floor height of a storey at the points q; sloped passages follow the network"""
    if not l.get('slope'): return np.full(len(q), l['z'])
    g, s, z = l['slope']; return np.interp(shapely.line_locate_point(g, shapely.points(q)), s, z)
def seams(S, l):
    """openings in the walls of a split storey: where flights arrive and where a passage begins to slope"""
    if not (l.get('split') or l.get('step')): return Polygon()
    G = []; bar = lambda p, d, w, a: LineString([p-d*a, p+d*a]).buffer(w, cap_style='flat')
    for c in S['conn']:
        p = c['p']; d = p[-1, :2]-p[0, :2]; n = np.linalg.norm(d)
        if c['k'] in ('stairs', 'escalator', 'travelator') and n > .3: G += [bar(e[:2], d/n, c['w']/2+.35, 1.6) for e in (p[0], p[-1]) if abs(e[2]-l['z']) < .6]
    for m in S['levels']:
        if m.get('slope'):
            g, s, z = m['slope']; q = np.array(g.coords)[:, :2]
            for e, d, h in ((q[0], q[1]-q[0], z[0]), (q[-1], q[-1]-q[-2], z[-1])):
                if m is l or abs(h-l['z']) < .6: G.append(bar(e, d/np.linalg.norm(d), 3.2, .2))
    return unary_union(G+[Polygon()])
def clean(g, r=.35): return MultiPolygon([p for p in polys(g.buffer(-r, join_style=2).buffer(r, join_style=2)) if p.area > 6])
def split(name, L, con, loc, hkpd, log=None):
    """-> storeys with the parts at other heights as storeys of their own (key 'step', no name); sloped passages join the connectors"""
    W = [(a, np.c_[loc(np.array(c)[:, :2]), np.array(c)[:, 2]-hkpd], b) for a, c, b in walks().get(norm(name), [])]; out = []
    for l in L:
        if l['edges'] or l.get('z_map') is not None or not l['en']: continue
        P = l['poly'].buffer(0); my = [(q, b) for a, q, b in W if a == norm(l['en']) and P.distance(LineString(q[:, :2])) < .5]; own = [q for q, _ in my]
        if not own: continue
        near = lambda p, z: any(abs(m['z']-z) < .9 and m['poly'].distance(Point(p)) < 2.5 for m in L if m is not l); X = []
        for q in own:
            for a, b in zip(q[:-1], q[1:]): n = max(1, int(np.ceil(np.linalg.norm(b-a)/.8))); x = a+(b-a)*np.linspace(0, 1, n+1)[:, None]; x[:, 2] = min(a[2], b[2]) if abs(b[2]-a[2]) > .8 else x[:, 2]; X.append(x)      # the area of a flight belongs to the floor at its foot
        fl, sl, fl0 = [], [], []; at_floor = lambda p: P.distance(Point(p[:2])) < .6 or any(abs(m['z']-p[2]) < .5 and m['poly'].distance(Point(p[:2])) < 1.2 for m in L)
        for q, bar in my:                                              # walking lines that climb: flights by the areas of the survey, else a sloped passage
            run = np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1).sum(); dz = abs(q[-1, 2]-q[0, 2]); q = q if q[-1, 2] >= q[0, 2] else q[::-1]
            if dz < .8 or run < .5: continue
            m = LineString(q[:, :2]).interpolate(.5, normalized=True); us = {u['k'] for u in l['units'] if u['g'].distance(m) < .6}; r = dz/run
            if 'travelator' in us: k = 'escalator' if r > .22 else 'travelator'      # moving walkways do not climb more than 12 degrees
            elif us & {'steps', 'stairs'} or bar and 'ramp' not in us and r > .1: k = 'stairs'
            elif r < .3 and run > 6 and not any(c['k'] == 'ramp' and abs(min(c['p'][:, 2])-q[0, 2]) < .5 and abs(max(c['p'][:, 2])-q[-1, 2]) < .5 and LineString(c['p'][:, :2]).distance(m) < 4 for c in con): sl.append(q); continue
            else: continue                                             # links of the network beside a flight
            if at_floor(q[0]) and at_floor(q[-1]): fl.append(dict(k=k, p=np.array([q[0], q[-1]]), paid=False, dir=None))
        for a in fl:                                                   # flights that follow each other without a landing worth a floor
            for b in fl:
                if a is not b and a['k'] == b['k'] and abs(a['p'][-1, 2]-b['p'][0, 2]) < .2 and np.linalg.norm(a['p'][-1, :2]-b['p'][0, :2]) < 1.2: a['p'][-1] = b['p'][0]
        hd = [c for c in con if c['k'] in ('stairs', 'escalator') and len(c['p']) > 1]
        for c in hd:                                                   # flights of the survey that end on nothing within this floor
            p = c['p'][-1] if c['p'][-1, 2] >= c['p'][0, 2] else c['p'][0]
            if abs(p[2]-l['z']) < 6 and P.contains(Point(p[:2])) and not any(abs(m['z']-p[2]) < .5 and m['poly'].distance(Point(p[:2])) < 1.2 for m in L) and not any(np.linalg.norm(q-p) < 3.6 for d in con+fl if d is not c and len(d['p']) > 1 for q in (d['p'][0], d['p'][-1])): fl0.append(c)
        for c in fl+fl0:                                               # the floor goes on beyond the head of a flight
            p = c['p']; d = (p[-1]-p[0])*[1, 1, 0]; X.append(np.array([p[-1], p[-1]+d/max(np.linalg.norm(d), .1)*.9]))
        tops = [float(c['p'][-1, 2]) for c in fl+fl0 if P.contains(Point(c['p'][-1, :2])) and not any(abs(m['z']-c['p'][-1, 2]) < .5 and m['poly'].distance(Point(c['p'][-1, :2])) < 1. for m in L)]
        X = np.concatenate(X); w = [q for q in own]; flat = collections.Counter(np.round(np.concatenate(w)[:, 2], 1)); zs = []
        for z, n in flat.most_common():
            if n >= 4 and abs(z-l['z']) > .9 and all(abs(z-k) > .45 for k in zs): zs.append(float(z))
        for z in tops:
            if abs(z-l['z']) > .6 and all(abs(z-k) > .6 for k in zs): zs.append(z)
        if not zs and not sl: continue
        for c in con+fl:                                               # flights that start on this floor
            p = c['p']
            if c['k'] in ('stairs', 'escalator', 'ramp') and abs(p[-1, 2]-p[0, 2]) > .8 and P.distance(LineString(p[:, :2])) < .5: n = int(np.ceil(np.linalg.norm(p[-1]-p[0])/.8))+1; t = np.linspace(0, 1, n)[:, None]; x = p[0]+(p[-1]-p[0])*t; x[:, 2] = min(p[0][2], p[-1][2]); X = np.r_[X, x[1:-1]]
        X = X[shapely.contains_xy(P.buffer(.5), X[:, 0], X[:, 1])]; _, i = np.unique(np.round(X/.3).astype(int), axis=0, return_index=True); X = X[i]; X[:, :2] += np.random.default_rng(1).uniform(-.002, .002, (len(X), 2))
        cells = list(shapely.voronoi_polygons(MultiPoint(X[:, :2]), extend_to=P).geoms); T = shapely.STRtree(cells); at = T.query(shapely.points(X[:, :2]), predicate='intersects'); own_ = dict(zip(at[1], at[0]))
        def carve(g, z):
            P = l['poly'].buffer(0)
            new = dict(l, id=f"{l['id']}@{z:.1f}", z=z, z_hkpd=round(z+hkpd, 3), zh='', en='', short='', poly=g, step=True, edges=[], unmatched=[], platforms=[], units=[]); keep = []
            for u in l['units']:
                a = clean(u['g'].buffer(0).intersection(g.buffer(.02)), .05)
                if a.area < 1.:                                        # a unit beyond the edge of the floor goes with the part it touches
                    (new['units'] if u['g'].intersection(P.difference(g)).area < .5 and u['g'].distance(g) < .3 and u['g'].distance(P.difference(g)) > .3 else keep).append(u); continue
                if a.area > .9*u['g'].area: new['units'].append(u); continue
                b = clean(u['g'].buffer(0).difference(g), .05); new['units'].append(dict(u, g=a)); keep += [dict(u, g=b)] if b.area > 1 and b.intersection(l['poly'].buffer(0).difference(g)).area > .5 else []
            inn = lambda p: g.buffer(.4).contains(Point(p)); l['units'] = keep; l['poly'] = MultiPolygon(polys(l['poly'].buffer(0).difference(g)))
            for q in ('exits', 'gates', 'shops', 'amen'): new[q] = [x for x in l[q] if inn(x['xy'])]; l[q] = [x for x in l[q] if not inn(x['xy'])]
            new['doors'] = [d for d in l['doors'] if inn(d.mean(0))]; l['doors'] = [d for d in l['doors'] if not inn(d.mean(0))]; out.append(new)
            if log is not None: log.append((l['en'], round(l['z'], 1), round(z, 1), [round(p.area) for p in polys(g)], round(l['poly'].area), len(new['exits'])))

        def land(z, no=False):
            """landings at the ends of flights and lifts at the height z (no: at any other height)"""
            G = []
            for c in con+fl:
                p = c['p']
                if c['k'] == 'lift':                                   # both floors of a lift meet at the shaft: each keeps the side its walking lines come from
                    for e in p if no else []:
                        if abs(e[2]-z) < .35 or abs(e[2]-l['z']) > .35 or P.distance(Point(e[:2])) > .8: continue
                        a, e_ = unary_union([cells[j] for j in own_ if abs(X[own_[j], 2]-e[2]) < .3]+[Polygon()]).intersection(P), Point(e[:2])
                        if a.is_empty or a.distance(e_) > 6: continue
                        G.append(a.intersection(e_.buffer(2.2)) if a.distance(e_) < 1. else shapely.shortest_line(e_, a).buffer(1.1))
                    continue
                e2 = [(p[0], p[0]-p[1]), (p[-1], p[-1]-p[-2])] if len(p) > 1 else []
                for e, d in e2:
                    if (abs(e[2]-z) < .35) == no or P.distance(Point(e[:2])) > .8 or no and not any(abs(e[2]-k) < .35 for k in zs+[l['z']]) or abs(e[2]-l['z']) > .35 and near(e[:2], e[2]): continue
                    n = np.linalg.norm(d[:2]); G.append(LineString([e[:2]-d[:2]/n*.1, e[:2]+d[:2]/n*1.7]).buffer(1.1, cap_style='flat') if n > .3 else Point(e[:2]).buffer(1.7))
            return unary_union(G+[Polygon()]).buffer(0)
        for q in sl:                                                   # a passage that slopes from end to end
            g = LineString(q[:, :2]); a = P.intersection(g.buffer(7, cap_style='flat')); a = [p for p in polys(a) if p.intersection(g).length > .6*g.length]
            if not a or abs(q[0, 2]-l['z']) > .6 and abs(q[-1, 2]-l['z']) > .6 and not any(abs(q[0, 2]-k) < .6 for k in zs): continue
            carve(MultiPolygon([a[0].segmentize(2.)]), float(q[0, 2])); out[-1].update(id=f"{l['id']}@s{len(out)}", slope=(g, np.concatenate([[0.], np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]), q[:, 2])); P = l['poly'].buffer(0)
        for z in zs:
            k = [j for j in range(len(cells)) if j in own_ and abs(X[own_[j], 2]-z) < .3 and not near(X[own_[j], :2], z)]
            if not k: continue
            g = clean(MultiPolygon(polys(clean(unary_union([cells[j] for j in k])).simplify(.5).buffer(0))).intersection(P)); ends = [c['p'][e] for c in con for e in (0, -1) if len(c['p']) > 1 and abs(c['p'][e][2]-z) < .5]+[q[e] for q in own for e in (0, -1) if abs(q[0][2]-q[-1][2]) > .8 and abs(q[e][2]-z) < .5]
            g = MultiPolygon([p for p in polys(g) if any(p.distance(Point(e[:2])) < 2.5 for e in ends)])
            if abs(flat.get(round(z, 1), 0)) < 4 and not any(abs(c['p'][-1, 2]-z) < .5 for c in fl): g = MultiPolygon(polys(g.intersection(unary_union([Point(c['p'][e, :2]).buffer(4.) for c in fl0 for e in (0, -1)]))))      # no walking line at this height: a landing only
            g = unary_union([g]+[p for p in polys(land(z).intersection(P)) if p.distance(g) < .3]).difference(land(z, True).difference(land(z)))
            if g.is_empty: continue
            on = MultiPoint(X[abs(X[:, 2]-z) > .3, :2]); g = unary_union([g]+[p.buffer(.02) for p in polys(P.difference(g)) if p.distance(g) < .3 and p.area < 60 and not p.intersection(land(z, True).buffer(-.2)).area > .3 and (p.area < 8 or not on.intersects(p.buffer(-.2)))])      # rests without a way of their own go with it
            g = MultiPolygon(polys(g.intersection(P)))
            if g.area > .9*P.area: continue
            carve(g, z); P = l['poly'].buffer(0)
        if any(str(m['id']).startswith(l['id']+'@') for m in out):     # what is left over without a way at the height of the floor
            for p in polys(P):
                if p.intersection(land(l['z']).buffer(-.2)).area > .3: continue
                w = X[shapely.contains_xy(p.buffer(.1), X[:, 0], X[:, 1])]
                if len(w) and abs(w[:, 2]-l['z']).min() < .6 or p.area > 120: continue
                if not len(w): continue
                z = float(np.median(w[:, 2])); c = np.array(p.representative_point().coords[0])
                if near(c, z): l['poly'] = MultiPolygon(polys(l['poly'].buffer(0).difference(p))); l['units'] = [u for u in l['units'] if u['g'].difference(p.buffer(.3)).area > .5] ; continue
                carve(MultiPolygon([p]), z)
        mine = [m for m in out if str(m['id']).startswith(l['id']+'@')]
        for u in list(l['units']) if mine else []:                     # a unit beyond the edge of the floor goes with the part it touches
            if u['g'].distance(l['poly']) > .3:
                m = min(mine, key=lambda m: m['poly'].distance(u['g']))
                if m['poly'].distance(u['g']) < .3: m['units'].append(u); l['units'].remove(u)
        if mine: con += fl; l['split'] = True
    return sorted([l for l in L if not l['poly'].is_empty]+out, key=lambda l: l['z'])
