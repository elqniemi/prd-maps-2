"""scenes from one station dictionary: the in-map cut-away (map camera, true scale) and the plate (own azimuth, block of city with the excavated station)"""
import numpy as np, json, os, shapely
from shapely.geometry import Polygon, MultiPolygon, Point
from shapely.ops import unary_union
from mesh import *; import build as Bd, ground as Gr, dress as D, city as Ct
from view import View
A = '/home/user/prd-atlas/data/'
def allp(S): return unary_union([l['poly'].buffer(0) for l in S['levels']]+[u['g'] for l in S['levels'] for u in l['units'] if u['k'] == 'track'])
def trim(S):
    """storeys whose published outline takes in car parks and driveways or a whole shopping centre: only the surroundings of the mapped rooms are drawn"""
    for l in S['levels']:
        u = unary_union([q['g'].buffer(0) for q in l['units'] if q['k'] != 'road']+[Polygon()])
        if u.is_empty or l['poly'].area < 1500 or l['poly'].area < 1.35*u.area: continue
        q = l['poly'].buffer(0).intersection(u.buffer(9, join_style=2).buffer(-5.5, join_style=2)); l['poly'] = MultiPolygon([p for p in polys(q) if p.area > 25]); l['trimmed'] = True; us = []
        for q in l['units']:
            if q['k'] == 'road': q['g'] = MultiPolygon([p for p in polys(q['g'].buffer(0).intersection(l['poly'])) if p.area > 12])
            if not q['g'].is_empty: us.append(q)
        l['units'] = us
def buried(l, H):
    """share of a platform storey that lies more than 1.2 m below the terrain (a slope may cover one end only)"""
    g = unary_union([l['poly'].buffer(0)]+[u['g'].buffer(0) for u in l['units'] if u['k'] == 'platform']); x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.arange(x0, x1, 4.), np.arange(y0, y1, 4.)); P = np.c_[X.ravel(), Y.ravel()]; P = P[shapely.contains_xy(g, P[:, 0], P[:, 1])]; return float((H(P)-l['z'] > 1.2).mean()) if len(P) else 0.
def set_under(S, H):
    for l in S['levels']:
        g = [q for q in polys(l['poly'])] or [q for u in l['units'] for q in polys(u['g'])]; P = np.array([q.representative_point().coords[0][:2] for q in g]) if g else np.zeros((1, 2)); w = np.array([q.area for q in g]) if g else np.ones(1); l['under'] = not l.get('open') and (bool(np.sum((H(P)-l['z'])*w)/w.sum() > 1.6) or bool(l['edges']) and buried(l, H) > .2)
def block_for(S, vf, C2s, back=40., pad=5., F=(), deep=15.):
    """closed outline for compact stations; stations with long adits get a block that follows the adits"""
    a = allp(S).area; b = outline(S, vf, C2s, back, pad, 22., F, deep, 40.)
    for k in ((back*.7, 12., 20.), (back*.5, 5., 9.)):
        if b.area < 3.1*a: break
        b = outline(S, vf, C2s, k[0], pad, k[1], F, deep, k[2])
    return b
def outline(S, vf, C2s, back, pad, close, F, deep, notch):
    """block of ground that follows the station outline in front and keeps a strip of city behind it; clean straight cuts"""
    g = unary_union([allp(S).buffer(pad, join_style=2)]+[C.buffer(5, cap_style='flat') for _, C in C2s]).buffer(close, join_style=2).buffer(-close, join_style=2); g = unary_union([Polygon(p.exterior) for p in polys(g)])
    if g.geom_type != 'Polygon': g = g.convex_hull
    big = lambda q: Polygon(max(polys(q), key=lambda p: p.area).exterior); closed = lambda q, r: big(unary_union([q, q.buffer(r, join_style=2).buffer(-r, join_style=2)]))      # the inward offset alone may lose parts
    P = Gr.sweep(g, -np.asarray(vf), back); op = unary_union([Gr.sweep(q, vf, 3000.) for _, q in F]+[Polygon()]); P = closed(unary_union([Gr.sweep(g, -np.asarray(vf), deep), P.difference(op)]), notch)
    for tol in (2.5, 3.5, 5., 6.5, 8., 10.):                           # few, long faces; never into the station
        Q = P.buffer(tol*.8, join_style=2, mitre_limit=2.).simplify(tol); Q = Polygon(max(polys(Q), key=lambda p: p.area).exterior)
        if len(Q.exterior.coords) <= 14: break
    Q = closed(Q, min(17., notch*.6)).simplify(.6); Q = Q if g.difference(Q).area < .5 else big(unary_union([Q, g.buffer(1.5, join_style=2)]))      # narrow notches filled
    R = big(unary_union([Q, Q.buffer(46, join_style=2).buffer(-46, join_style=2)])); Q = big(unary_union([Q]+[p.buffer(.05) for p in polys(R.difference(Q)) if 60 < p.area < (5200 if p.length > 2.2*p.intersection(R.exterior.buffer(.1)).length else 3000)])) if notch > 10 else Q      # hardly visible pockets between two arms
    return Q if Q.exterior.is_ccw else Polygon(Q.exterior.coords[::-1])
def tongues(S, block, vf, C2s, F):
    """short arms of bare rock in front of the pit that only carry an exit stair are cut off"""
    if not F: return block
    trk = unary_union([u['g'].buffer(0) for l in S['levels'] for u in l['units'] if u['k'] == 'track']+[C.buffer(4.3, cap_style='flat') for _, C in C2s]); st = allp(S); hall = unary_union([p for p in polys(unary_union([trk, st]).buffer(-7).buffer(7.5)) if p.intersects(trk)]+[trk]); big = lambda q: Polygon(max(polys(q), key=lambda p: p.area).exterior); out = []
    near = hall.buffer(8, join_style=2); rem = block.intersection(unary_union([Gr.sweep(q, vf, 3000.) for _, q in F])).difference(near).buffer(-1.5, join_style=2).buffer(1.6, join_style=2)
    for p in polys(rem):
        q = [(l['z'], g) for l in S['levels'] for g in polys(l['poly'].buffer(0).intersection(p)) if g.area > 4]
        if p.exterior.intersection(block.difference(p.buffer(.3)).buffer(1.)).length > .52*p.length and q: continue      # a wedge between two arms, not an arm
        if p.area > 60 and (not q or min(z for z, _ in q) > F[0][0]+5 and max(hall.distance(Point(v)) for _, g in q for v in g.exterior.coords) < 62): out.append(p)
    return big(block.difference(unary_union(out)).buffer(-2.5, join_style=2).buffer(2.5, join_style=2)) if out else block
def tidy(S, block, vf, C2s, F, path):
    """empty building plots at the rim are cut off along few straight lines"""
    if S.get('op') != 'mtr': return block
    keep = unary_union([allp(S).buffer(7)]+[C.buffer(6, cap_style='flat') for _, C in C2s]+[Gr.sweep(q, vf, 3000.).buffer(13) for _, q in F]+[Point(x['xy']).buffer(9) for l in S['levels'] for x in l['exits']])
    block = tongues(S, block, vf, C2s, F); e = Ct.empties(S, block, path, keep.intersection(block)); big = lambda q: Polygon(max(polys(q), key=lambda p: p.area).exterior)
    if e.is_empty: return pocket(block, S['slug'])
    Q = big(block.difference(e).buffer(-3, join_style=2).buffer(3, join_style=2)); Q = big(unary_union([Q, Q.buffer(19, join_style=2).buffer(-19, join_style=2).intersection(block), keep.intersection(block)]))
    for tol in (2., 3., 4., 5., 6.5):
        R = big(Q.simplify(tol)); R = big(unary_union([R, keep.intersection(block).buffer(-1.2)]))
        if len(R.exterior.coords) <= 22: break
    R = big(R.intersection(block)).simplify(.5); T = R.simplify(2.4); core = unary_union([allp(S)]+[C.buffer(4.5, cap_style='flat') for _, C in C2s]).intersection(R); R = T if T.is_valid and core.difference(T.buffer(-1.)).area <= core.difference(R.buffer(-1.)).area+2 else R; return pocket(R, S['slug'])
FILL = {'tai-koo': .62}                                                # share of the rim that must lie on the block, where the general limit leaves a hole
def pocket(R, slug=None):
    """deep notches between two arms are filled: they would show as a hole in the rock"""
    big = lambda q: Polygon(max(polys(q), key=lambda p: p.area).exterior)
    for r in (30, 46, 60):
        C = big(unary_union([R, R.buffer(r, join_style=2).buffer(-r, join_style=2)])); ed = R.exterior.buffer(1.6)
        fill = [p for p in polys(C.difference(R).buffer(-1, join_style=2).buffer(1.05, join_style=2)) if 40 < p.area < 8000 and p.exterior.intersection(ed).length > (.62 if p.area < 700 else .75 if p.area < 3200 else .80 if slug not in FILL else FILL[slug])*p.length]
        if fill: R = big(unary_union([R.buffer(.1, join_style=2)]+[p.buffer(.1, join_style=2) for p in fill]).buffer(-.1, join_style=2))
    return R if R.exterior.is_ccw else Polygon(R.exterior.coords[::-1])
def calm(M, S, H):
    """small exit landings that stand free over the pit cast no blot on the rock"""
    U = [l for l in S['levels'] if l['under']]; big = unary_union([p for l in S['levels'] for p in polys(l['poly'].buffer(0)) if p.area >= 150]+[u['g'] for l in S['levels'] for u in l['units'] if u['k'] == 'track']+[Polygon()]).buffer(.5); g = unary_union([p for l in S['levels'] for p in polys(l['poly'].buffer(0)) if p.area < 150]+[Polygon()]).buffer(2.5).difference(big); g = unary_union([g]+[Bd.connector_rect(c, S['levels']).buffer(.8).difference(big) for c in S.get('conn', []) if Bd.connector_rect(c, S['levels']).intersects(g)])
    if g.is_empty or not U: return
    shapely.prepare(g)
    for i, (v, f) in enumerate(zip(M.v, M.f)):
        q = v[f-f.min()] if len(v) == f.max()-f.min()+1 else None
        if q is not None: c = q[:, :, :2].mean(1); M.fl[i] = np.where(shapely.contains_xy(g, c[:, 0], c[:, 1]), M.fl[i] | 2, M.fl[i])
def straighten(S, C2s, half=3.):
    """the surveyed track area takes in shafts and side rooms, above all beyond the platform ends; the trackbed and its walls follow the tracks themselves"""
    for l in S['levels']:
        C = [c for q, c in C2s if q is l]; T = [u for u in l['units'] if u['k'] == 'track']
        if not l['under'] or not l['edges'] or not C or not T: continue
        ax = Bd.D.axis_of(l); n = np.array([-ax[1], ax[0]]); e = np.concatenate([np.array(q['g'].coords)[:, :2] for q in l['edges']])@ax; a, b = e.min()+.5, e.max()-.5; mid = Polygon([ax*a-n*900, ax*b-n*900, ax*b+n*900, ax*a+n*900]); W = unary_union([u['g'].buffer(.5) for u in l['units'] if u['k'] != 'track']+[Polygon()])
        cor = unary_union([c.buffer(half, cap_style='flat', join_style=2) for c in C]).buffer(4.5, join_style=2).buffer(-4.5, join_style=2); edge = unary_union([q['g'].buffer(half+.4, cap_style='flat') for q in l['edges']]); full = unary_union([c.buffer(half, cap_style='flat', join_style=2) for c in C]+[edge]).buffer(9., join_style=2).buffer(-9., join_style=2); keep = unary_union([mid.intersection(full), W, cor, edge])
        for u in T: u['g'] = MultiPolygon([p for p in polys(u['g'].buffer(0).intersection(keep)) if p.area > 1.])
        l['units'] = [u for u in l['units'] if not u['g'].is_empty]; l['poly'] = MultiPolygon([p for p in polys(l['poly'].buffer(0).intersection(keep)) if p.area > 1.])
def spare(S, C2s, F, vf, deep=2.):
    """the opening steps back round houses that reach only a little into its margin, instead of cutting off their whole front; no surveyed storey and no tunnel is touched"""
    if not F: return F
    a = unary_union([l['poly'].buffer(.5) for l in S['levels'] if l['under']]+[u['g'].buffer(.5) for l in S['levels'] if l['under'] for u in l['units'] if u['k'] == 'track']+[c.buffer(3.2, cap_style='flat') for l, c in C2s if l['under']]); sw = Gr.sweep(F[-1][1], vf, 3000.); need = Gr.sweep(a, vf, 3000.); cut = []
    for i, g, it in Gr.buildings(S, F[-1][1].buffer(2)):
        if float(it['h']) < 4 or float(it['h0']) > 3: continue
        q = g.intersection(sw)
        if q.is_empty: continue
        thin = q.difference(q.buffer(-deep, join_style=2).buffer(deep+.1, join_style=2)); cut += [p.difference(need).buffer(.7, join_style=2) for p in polys(thin) if p.area > 1. and p.intersection(need).area < .4*p.area]
    if not cut: return F
    c = unary_union(cut).difference(need); return [(f, MultiPolygon([p for p in polys(g.difference(c).buffer(-.6, join_style=2).buffer(.6, join_style=2)) if p.area > 4])) for f, g in F]
def no_fins(F, vf, block, w=3.2):
    """narrow strips of street between two pits would stand as fins: they are dug away with the shallowest pit"""
    for _ in range(2):
        o = unary_union([Gr.sweep(g, vf, 3000.) for _, g, *_ in F]).intersection(block); f = [p for p in polys(o.buffer(w, join_style=2).buffer(-w, join_style=2).intersection(block).difference(o)) if p.area > 3 and p.buffer(-.3).area > 0]
        if not f: break
        F = [(q[0], unary_union([q[1]]+[p.buffer(.05, join_style=2) for p in f]), *q[2:]) if i == len(F)-1 else q for i, q in enumerate(F)]
    return F
def benches(S, C2s, F, vf, cot, block):
    """[(pit floor index, area)]: ground that stays up to the trackbed of a shallower platform storey, wherever it hides no deeper storey from the camera"""
    out = []
    for l in S['levels']:
        i = max([k for k, (f, g) in enumerate(F) if f <= l['z']-1.5], default=0)
        if not l['under'] or not l['edges'] or i < 1: continue
        g = unary_union([l['poly'].buffer(1.5)]+[u['g'].buffer(1.5) for u in l['units'] if u['k'] == 'track']+[c.buffer(4.6, cap_style='square') for q, c in C2s if q is l]); see = unary_union([Gr.sweep(q, vf, (F[i][0]-f)*cot+2.) for f, q in F[:i]]); own = MultiPolygon([p for p in polys(g.difference(see)) if p.buffer(-3.5).area > 40])
        if own.is_empty: continue
        b = Gr.sweep(own, vf, 3000.).intersection(block).difference(see); b = MultiPolygon([p for p in polys(b.buffer(-2., join_style=2).buffer(2., join_style=2).intersection(b)) if p.area > 150 and p.intersection(own).area > 60]); out += [(i, b)] if not b.is_empty else []
    return out
def ceiling_lights(M, S, step=7., h=3.):
    """light of the ceiling lamps over halls, passages and platforms (night editions only; the ceilings themselves are cut away)"""
    M.lamps = getattr(M, 'lamps', [])
    for l in S['levels']:
        g = unary_union([l['poly'].buffer(0)]+[u['g'].buffer(0) for u in l['units'] if u['k'] == 'platform']).difference(unary_union([u['g'].buffer(0) for u in l['units'] if u['k'] in ('track', 'void') or u['k'] == 'open' and u.get('cat') == 'vegetation']+[Polygon()]))      # atria and foyers are lit like halls, planters are not
        for p in polys(g):
            if p.area < 8: continue
            big = p.area > 150; u, k, t = (h, 1., step) if big else (2.1, .4/3.2/2.2, step/2.7)                   # small exits: many weak lamps below the canopy
            x0, y0, x1, y1 = p.bounds; X, Y = np.meshgrid(np.arange(x0+min(t, x1-x0)/2, x1, t), np.arange(y0+min(t, y1-y0)/2, y1, t)); q = np.c_[X.ravel(), Y.ravel()]; q = q[shapely.contains_xy(p, q[:, 0], q[:, 1])]; q = q if len(q) else np.array([p.representative_point().coords[0]])
            w = unary_union([p.boundary]+[u_['g'].boundary for u_ in l['units'] if u_['k'] not in ('platform', 'track') and not u_['g'].is_empty])
            for _ in range(2):                                         # away from walls, which would burn out
                n = shapely.get_coordinates(shapely.shortest_line(shapely.points(q), w)).reshape(-1, 2, 2); d = n[:, 0]-n[:, 1]; r = np.linalg.norm(d, axis=1); q = np.where(((r < .9) & (r > 1e-6))[:, None], n[:, 1]+d/np.maximum(r, 1e-6)[:, None]*.9, q)
            q = q[shapely.contains_xy(p, q[:, 0], q[:, 1])]
            M.lamps += [[a, b, z, u, 11.*k, 10.1*k, 8.7*k] for (a, b), z in zip(q, Bd.height(l, q))]
    for l, e in S['tracks']:                                           # weak service lamps along the running tunnels, so that a line can be followed beyond the platform
        if not l['under']: continue
        lit = unary_union([u['g'].buffer(5.) for u in l['units'] if u['k'] == 'platform']+[e['g'].buffer(5.)]); g = LineString(np.array(e['track'].coords)[:, :2]).difference(lit)
        for t in ([g] if g.geom_type == 'LineString' else getattr(g, 'geoms', [])):
            if t.length < 5: continue
            c = np.array([t.interpolate(a).coords[0][:2] for a in np.arange(3., t.length, 9.)]); d = np.array([t.interpolate(min(a+1., t.length)).coords[0][:2] for a in np.arange(3., t.length, 9.)])-c; n = np.c_[-d[:, 1], d[:, 0]]/np.maximum(np.linalg.norm(d, axis=1), 1e-6)[:, None]
            M.lamps += [[a, b, z, 2.9, 4.6, 4.5, 4.1] for (a, b), z in zip(c+n*1.5, Bd.height(l, c))]
def plate(S, hdg, phi, E, path, cap=60., thick=2.5):
    V = View(hdg, phi, E); vf = V.fh[:2]; S['vf'] = np.asarray(vf, float); trim(S); C2s = Bd.tracks(S); g = allp(S); Gr.site(S, C2s); H = Gr.Ground(S, g.buffer(180).bounds); S['H'] = H; set_under(S, H); straighten(S, C2s); F = spare(S, C2s, Gr.footprints(S, H, vf, C2s), vf); block = tidy(S, block_for(S, vf, C2s, F=F), vf, C2s, F, path); M = Bd.build_mesh(S, vf, E, phi); M.terr = H; own = sum(map(len, M.f)); ex = [l['z'] for l in S['levels'] if l['ord'] == 0 and l['exits']]; zref = float(np.median(ex)) if ex and S.get('op') == 'mtr' else float(np.median(H(np.array(block.exterior.segmentize(20).coords)[:, :2])))
    if F and any(l.get('step') for l in S['levels']): F = no_fins(F, vf, block)
    calm(M, S, H); ceiling_lights(M, S); lip, reg = Gr.excavate(M, F, H, vf, None, block, zref, benches(S, C2s, F, vf, E/np.tan(np.radians(phi)), block)); G = MultiPolygon(polys(shapely.difference(block, lip, grid_size=.005))); G = MultiPolygon([p for q in polys(G) for p in polys(q.intersection(q.buffer(-.2, join_style=2).buffer(.25, join_style=2))) if p.area > 1.]); base = (F[0][0]-thick) if F else float(H(np.array(block.exterior.segmentize(8).coords)[:, :2]).min())-5.; Gr.lip_edge(M, lip, H, block); Gr.block_faces(M, block, reg, H, G, base, vf, zref); S['excav'] = MultiPolygon(polys(lip)); I = Ct.city(M, S, vf, H, G, block, E, phi, path, cap=cap)
    over = unary_union([q[7].buffer(2.2, join_style=2) for q in I if q[6] == 1. and float(q[2]['h0']) < 4]+[Polygon()]).difference(block.buffer(.01)); pad = MultiPolygon([p for p in polys(over) if p.area > 12])
    for p in polys(pad):                                               # a house that reaches over the edge of the block keeps its ground
        M.part = 8; p = p.union(p.buffer(.05).intersection(block)); H.tess(M, MultiPolygon(polys(p)), .14, hx('#C9C6BF'), mat=TILE); Gr.block_faces(M, max(polys(p), key=lambda g: g.area), [], H, p, base, vf, zref)
    for q, d, z in S.pop('kiosks', []): D.kiosk(M, q, d, z) if G.buffer(-1).contains(Point(q)) else None
    if S.get('slab') or S.get('streets'): Ct.street_labels(S, G, S.pop('_lab', Polygon()), vf, Ct.cover(M, H, block, vf, E, 1/np.tan(np.radians(phi)), low=.9), .03, keep=S.get('slab') or [], tan=np.tan(np.radians(phi))/E)      # once more with trees, awnings and furniture in place
    S['front'] = [(np.array(p.simplify(.5).exterior.coords)[:, :2], float(q[3]), float(q[5])) for q in I if q[5] > 5 for p in polys(q[1])]
    return M, V, dict(block=block, lip=lip, ground=G, zref=zref, base=base, own=own, F=F, bld=I, occl=unary_union([Gr.sweep(g.buffer(0), -vf, hs/np.tan(np.radians(phi))) for _, g, _, _, hv, hs, _, _ in I if hs > 2]+[Polygon()]))
def split(S, C2s, reach=60., stub=12.):
    """station box (platforms, halls) and long passages. l['box'] = opened as a hall, l['tube'] = passage part that stays closed and is drawn as a ghost through the street"""
    G = {}; reach = 35. if S.get('one_box') else reach
    for l in S['levels']:                                              # mapped track areas take in sidings and rooms beside them: the pit follows the platform tracks
        C = [C2 for q, C2 in C2s if q is l]; near = unary_union([c.buffer(5., cap_style='flat') for c in C]+[u['g'].buffer(1.) for u in l['units'] if u['k'] == 'platform']) if C else None
        for u in l['units'] if C and l['under'] else []:
            if u['k'] == 'track': u['g'] = MultiPolygon([p for p in polys(u['g'].buffer(0).intersection(near)) if p.area > 6])
        if C and l['under']: r = unary_union([u['g'].buffer(0) for u in l['units'] if u['k'] != 'track']+[near]); l['poly'] = MultiPolygon([p for p in polys(l['poly'].buffer(0).intersection(r.buffer(6, join_style=2).buffer(-6, join_style=2).buffer(.6))) if p.area > 12])
        if C and l['under'] and S.get('one_box'): q = unary_union([l['poly'], near]+[c.buffer(6.) for c in C]).buffer(24, join_style=2).buffer(-24, join_style=2); l['poly'] = MultiPolygon([Polygon(p.exterior) for p in polys(q)]); rest = l['poly'].difference(unary_union([u['g'].buffer(.02) for u in l['units'] if u['k'] != 'track'])); t = next(u for u in l['units'] if u['k'] == 'track'); l['units'] = [u for u in l['units'] if u['k'] != 'track']+[{**t, 'g': rest}]      # one common excavation
        l['units'] = [u for u in l['units'] if not u['g'].is_empty]
    for l in S['levels']:
        if l['under']: G[id(l)] = unary_union([l['poly'].buffer(0)]+[u['g'].buffer(0) for u in l['units'] if u['k'] == 'track'])
    C = [Polygon()]; P = [C2.buffer(4.3, cap_style='flat') for l, C2 in C2s if l['under']]
    for l in S['levels']:
        g = G.get(id(l), Polygon())
        if g.is_empty: continue
        C += [g.buffer(-6.5).buffer(8.).intersection(g), *[u['g'].buffer(3).intersection(g) for u in l['units'] if u['k'] == 'platform']]
    r = 24 if S.get('one_box') else 8; q = polys(unary_union(C+P).buffer(r, join_style=2 if r > 8 else 1).buffer(-r, join_style=2 if r > 8 else 1)); main = unary_union([p for p in q if any(p.intersects(t) for t in P)] or [max(q, key=lambda p: p.area)] if q else [Polygon()])
    box = unary_union([main]+[p for p in q if p.distance(main) < 15]); far = box.buffer(stub); T = []
    for l in S['levels']:
        g = G.get(id(l), Polygon()); l['box'] = box; l['tube'] = Polygon()
        if g.is_empty or box.is_empty: continue
        L = [p.difference(far) for p in polys(g.difference(box)) if p.area > 40 and max(box.distance(Point(v)) for v in p.exterior.coords) > reach]; l['tube'] = MultiPolygon([p for t in L for p in polys(t) if p.area > 12])
    al = unary_union([l['tube'] for l in S['levels'] if l.get('tube') is not None]+[Polygon()]).buffer(1.2)
    for l in S['levels']:
        g = G.get(id(l), Polygon()); r = g.difference(box); k = r.difference(al).buffer(-1.1).buffer(1.1); l['tube'] = unary_union([l['tube']]+[p for p in polys(r.difference(k.buffer(.3))) if p.area > 6 and al.intersects(p)])      # no slits beside a closed passage
    return box
def incut(S, H12=12., phi=55.):
    """mesh and cut description for the atlas camera"""
    V = View(H12, phi, 1.); vf = V.fh[:2]; S['vf'] = np.asarray(vf, float); trim(S); C2s = Bd.tracks(S); Gr.site(S, C2s); H = Gr.Ground(S, allp(S).buffer(120).bounds, ref='dem_hk5' if Gr.hk(S) else 'dem_10'); S['H'] = H; set_under(S, H); straighten(S, C2s); box = split(S, C2s); M = Bd.build_mesh(S, vf, 1., phi, text=False); M.dim = .66; F = Gr.footprints(S, H, vf, C2s, close=3.); cot = 1/np.tan(np.radians(phi)); zref = float(np.median(H(np.array(allp(S).envelope.exterior.coords)[:, :2])))
    lip, reg = Gr.excavate(M, F, H, vf, cot, None, zref) if F else (MultiPolygon(), []); Gr.lip_edge(M, lip, H, ring=True) if F else None; [D.kiosk(M, q, d, z) for q, d, z in S.pop('kiosks', []) if not lip.buffer(1).contains(Point(q))]; own = unary_union([l['poly'].buffer(0) for l in S['levels'] if not l['under']]+[Polygon()]); hide, hxy = [], []
    for i, g, it in Gr.buildings(S, unary_union([lip, own]).buffer(160)):
        h = float(it['h'])
        if own.area and g.intersection(own).area > .5*g.area: hide.append(i); hxy.append([round(float(v), 2) for v in np.array(g.representative_point().coords[0][:2])+(S['ox'], S['oy'])]); continue
    return M, dict(lip=lip, reg=reg, F=F, H=H, hide=hide, hide_xy=hxy, tracks=C2s, box=box)
def write_map(S, out=A+'stations/mesh/'):
    os.makedirs(out, exist_ok=True); M, c = incut(S); d = M.get(); k = (d['fl'] & 1) == 0; f = d['f'][k]; u, inv = np.unique(f, return_inverse=True); v = d['v'][u]; v = np.c_[v[:, :2], v[:, 2]+v[:, 3]]; o = np.array([S['ox'], S['oy']]); mm = np.array([0, 1, 2, 3, 0, 5, 0, 0, 0, 0, 0, 0], np.uint8)[d['m'][k]]; mm[(d['nt'][k].max(1) > 2.) & (mm != 1)] = 3; pt = np.array(d['pt'][k]); T = unary_union([l['tube'] for l in S['levels']]+[Polygon()])
    if not T.is_empty:                                                 # passages that stay closed: own part number, the renderer lays them over the street as a ghost
        q = v[inv.reshape(-1, 3)].mean(1); T = T.buffer(1.2).difference(c['lip']); shapely.prepare(T); pt[shapely.contains_xy(T, q[:, 0], q[:, 1]) & ~np.isin(pt, (10, 11, 12)) & (q[:, 2] < c['H'](q[:, :2])-.3)] = 13
    tmp = f"{out}.{S['slug']}.{os.getpid()}"; np.savez_compressed(tmp+'.npz', o=o, v=v.astype(np.float32), f=inv.reshape(-1, 3).astype(np.uint32), c=np.clip(d['c'][k], 0, 255).astype(np.uint8), m=mm, e=d['nt'][k].astype(np.float16), part=pt)
    R = lambda g: [[np.round(np.array(r.coords)[:, :2]+o, 2).tolist() for r in [p.exterior, *p.interiors]] for p in polys(shapely.geometry.polygon.orient(g) if g.geom_type == 'Polygon' else MultiPolygon([shapely.geometry.polygon.orient(q) for q in polys(g)]))]; ref = 'dem_hk5' if Gr.hk(S) else 'dem_10'; p = A+f'derived/{ref}.tif'; free = unary_union([l['poly'].buffer(.5) for l in S['levels'] if not l['under']]+[C.buffer(4.3, cap_style='flat') for l, C in c['tracks'] if not l['under']]+[Polygon()])
    json.dump(dict(slug=S['slug'], **(dict(by_rule=True) if S.get('by_rule') else {}), o=o.tolist(), floor_z=c['F'][0][0] if c['F'] else None, zmin=round(float(v[:, 2].min()), 2), zmax=round(float(v[:, 2].max()), 2), lip=R(c['lip']) if c['F'] else [], footprint=R(unary_union([g for _, g in c['F']]+[free])), box=R(c['box']), tubes=[dict(z_floor=round(l['z'], 2), z_ceil=round(l['z']+3.1, 2), poly=R(l['tube'])) for l in S['levels'] if not l['tube'].is_empty], near_wall='open', floors=[dict(z=round(f, 2), poly=R(g)) for f, g in c['F']], hide=c['hide'], hide_xy=c['hide_xy'], q=S['q'], grade=[dict(z=round(z, 2), feather=fe, poly=R(g)) for g, z, fe, *_ in S.get('grade', [])],
        ground_pts=[[round(float(x['xy'][0]+o[0]), 2), round(float(x['xy'][1]+o[1]), 2), l['z']] for l in S['levels'] for x in l['exits'] if 'street' in x], ground_ref=ref, ground_ref_mtime=int(os.path.getmtime(p)), ground_ref_size=os.path.getsize(p), camera=dict(heading=12, phi=55)), open(tmp+'.json', 'w')); os.replace(tmp+'.npz', out+S['slug']+'.npz'); os.replace(tmp+'.json', out+S['slug']+'_cut.json'); return len(f), v
