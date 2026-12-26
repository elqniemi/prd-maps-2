"""street surfaces of the mainland plates from OpenStreetMap (paths, crossings, car parks, plots, single trees) and from the greenness of the 10 m natural colour image"""
import numpy as np, shapely, os, pickle, functools
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from mesh import *; from ground import dem, A
import dress as D
FILE = A+'raw/stations/ctx_osm_street.pkl'
@functools.lru_cache(None)
def feats():
    G = []
    for f in pickle.load(open(FILE, 'rb')) if os.path.exists(FILE) else []:
        k, g = f['g']; t = f['tags']
        if k == 'p': q = Point(g)
        elif k == 'l': q = Polygon(g) if f['closed'] and len(g) > 3 and (not t.get('highway') or t.get('area') == 'yes') and 'barrier' not in t else LineString(g)
        else: q = MultiPolygon([Polygon(o, [h for h in hs if len(h) > 3]) for o, hs in g if len(o) > 3])
        if not q.is_empty: G.append((q if q.is_valid or q.geom_type == 'LineString' else q.buffer(0), t))
    return G, shapely.STRtree([g for g, _ in G])
def layers(S, block):
    """local geometry by use"""
    G, T = feats(); L = {k: [] for k in ('path', 'cross', 'steps', 'park', 'works', 'plot', 'green', 'water', 'rail', 'tree', 'zebra', 'stop', 'square', 'wall')}
    if not G: return L
    for i in T.query(shapely.affinity.translate(block.buffer(8), S['ox'], S['oy'])):
        g, t = G[i]; hw = t.get('highway'); lu = t.get('landuse'); nat = t.get('natural'); area = g.geom_type != 'LineString' and g.geom_type != 'Point'
        if t.get('layer', '0').startswith('-') or t.get('tunnel') in ('yes', 'building_passage') or t.get('indoor') in ('yes',) or t.get('bridge') == 'yes' or t.get('covered') == 'yes' or t.get('level', '0') not in ('0', ''): continue
        g = shapely.affinity.translate(g, -S['ox'], -S['oy'])
        if g.geom_type == 'Point': k = 'tree' if nat == 'tree' else 'zebra' if hw == 'crossing' else 'stop' if hw == 'bus_stop' else None
        elif hw == 'steps': k = 'steps'
        elif hw in ('footway', 'path', 'cycleway', 'pedestrian') and not area: k = 'cross' if 'crossing' in (t.get('footway'), t.get('path'), t.get('cycleway')) else 'path' if hw != 'pedestrian' else None
        elif t.get('barrier') in ('wall', 'fence', 'hedge'): k = 'wall' if not area else None
        elif nat == 'tree_row': k = 'tree'; g = shapely.multipoints([g.interpolate(s) for s in np.arange(1., g.length, 7.)]) if g.geom_type == 'LineString' and g.length > 2 else None
        elif not area: k = None
        elif hw in ('footway', 'pedestrian') or t.get('place') == 'square': k = 'square'
        elif t.get('amenity') in ('parking', 'bus_station') and t.get('parking', 'surface') in ('surface', 'street_side', 'lane'): k = 'park'
        elif lu == 'construction' or lu == 'brownfield' or hw == 'construction': k = 'works'
        elif lu == 'railway': k = 'rail'
        elif lu in ('residential', 'commercial', 'retail', 'industrial', 'education', 'institutional'): k = 'plot'
        elif lu in ('grass', 'meadow', 'forest', 'village_green', 'flowerbed', 'greenfield', 'orchard') or nat in ('wood', 'scrub', 'grassland', 'shrubbery') or t.get('surface') == 'grass': k = 'green'
        elif nat == 'water': k = 'water'
        else: k = None
        if k and g is not None and not g.is_empty: L[k].append(g)
    return L
def lawn(S, block):
    """green cells of the 10 m image that are not under trees or roofs"""
    c = 5.; p = A+'derived/albedo_10.tif'
    if not os.path.exists(p): return Polygon()
    X, Y = np.meshgrid(np.arange(block.bounds[0], block.bounds[2], c), np.arange(block.bounds[1], block.bounds[3], c)); X, Y = X.ravel(), Y.ravel(); import rasterio
    with rasterio.open(p) as d: q = np.array(list(d.sample(list(zip(X+S['ox'], Y+S['oy'])))), float)
    k = (q[:, 1]-.5*(q[:, 0]+q[:, 2]) > 15) & (q[:, 1] > q[:, 0]+7) & (q.max(1) > 0)
    if not k.any(): return Polygon()
    g = unary_union([box(x-c/2-.1, y-c/2-.1, x+c/2+.1, y+c/2+.1) for x, y in zip(X[k], Y[k])]).buffer(-3., quad_segs=4).buffer(5.5, quad_segs=5).buffer(-2.5, quad_segs=5).simplify(.35); return MultiPolygon([p for p in polys(g) if p.area > 90])
def rib(M, H, g, w, dz, col, inside, step=3.):
    for t in lns(g.intersection(inside)):
        if t.length > .3: q = np.array(t.segmentize(step).coords)[:, :2]; k = len(q); nn = normals(q); z = H(q); M.strip(np.c_[q+nn*w/2, z, np.full(k, dz)], np.c_[q-nn*w/2, z, np.full(k, dz)], col, fl=NOLINE|NOSHADOW)
def zebra(M, S, H, R, L, cl):
    """crossings: stripes 0.45 m wide and 4 m long, laid parallel to the traffic"""
    done = []; Z = []; Ri = R.buffer(-.25)
    if Ri.is_empty: return Polygon()
    for g in L['cross']:
        for t in lns(g.intersection(R)):
            if t.length > 3.5: Z.append(t)
    for p in [q for g in L['zebra'] for q in ([g] if g.geom_type == 'Point' else g.geoms)]:                                  # a crossing mapped as a point on the road only: straight across
        if any(t.distance(p) < 9 for t in Z) or not cl: continue
        g, wd, n, _ = min(cl, key=lambda c: c[0].distance(p))
        if g.distance(p) > 2: continue
        s = g.project(p); a, b = [np.array(g.interpolate(np.clip(s+d, 0, g.length)).coords[0][:2]) for d in (-1.5, 1.5)]; d = (b-a)/max(np.linalg.norm(b-a), 1e-6); nn = np.array([-d[1], d[0]]); c = (a+b)/2
        for t in lns(LineString([c-nn*26, c+nn*26]).intersection(R)):
            if t.distance(p) < .6 and 3.5 < t.length < 48: Z.append(t)
    out = []
    for t in Z:
        a, b = np.array(t.coords[0][:2]), np.array(t.coords[-1][:2]); ln = np.linalg.norm(b-a)
        if ln < 3: continue
        d = (b-a)/ln; nn = np.array([-d[1], d[0]])
        near = [c for c in cl if c[0].distance(t) < 1.]                # stripes follow the road that is crossed
        if near:
            g = min(near, key=lambda c: abs(np.dot(d, axis_at(c[0], t)))); u = axis_at(g[0], t); nn = u if abs(u@nn) > .6 else nn
        if any(Point((a+b)/2).distance(o) < 4 for o in done): continue
        done.append(Point((a+b)/2)); band = LineString([a, b]).buffer(2.6, cap_style='flat'); out.append(band)
        for s in np.arange(.5, ln-.3, 1.05): c = a+d*s; rib(M, H, LineString([c-nn*2., c+nn*2.]), .48, .04, hx('#F2F1EC'), Ri)
    return unary_union(out+[Polygon()])
def axis_at(g, t):
    s = g.project(t.interpolate(.5, normalized=True)); a, b = [np.array(g.interpolate(np.clip(s+d, 0, g.length)).coords[0][:2]) for d in (-1.5, 1.5)]; return (b-a)/max(np.linalg.norm(b-a), 1e-6)
def surfaces(M, S, H, pave, V, R, L, cl):
    """what lies on the ground between the streets: sidewalks, squares, plots, car parks, works, tracks"""
    ix = lambda a, b: MultiPolygon(polys(shapely.intersection(a, b, grid_size=.005))); df = lambda a, b: MultiPolygon(polys(shapely.difference(a, b, grid_size=.005))); U = lambda k: unary_union(L[k]+[Polygon()]); rest = pave
    walk = R.buffer(4.2)
    for k, col, mat in (('works', '#B9A98F', GROUND), ('rail', '#A8A198', GROUND), ('park', '#A3A5A6', GROUND)):
        g = ix(U(k) if k != 'rail' else U(k).intersection(unary_union([e['track'].buffer(13.) for l, e in S.get('tracks', []) if not l['under']]+[Polygon()])).buffer(-6).buffer(6), rest); g = MultiPolygon([p for p in polys(g) if p.area > 12])
        if not g.is_empty: H.tess(M, g, .14 if k != 'park' else .10, hx(col), mat=mat); rest = df(rest, g); bays(M, H, g) if k == 'park' else None
    paths = unary_union([g.buffer(1.3, cap_style='flat') for g in L['path']]+[Polygon()]); yard = df(ix(U('plot'), rest), unary_union([walk, U('square')])); yard = MultiPolygon([p for p in polys(yard) if p.area > 30]); side = df(rest, yard)
    H.tess(M, side, .14, hx('#C3C0B9'), mat=TILE); H.tess(M, yard, .14, hx('#CDC9C0'), mat=TILE)
    for g in L['path']: [rib(M, H, e, .22, .155, hx('#ECE9E2'), rest) for e in (g.parallel_offset(1.3, 'left'), g.parallel_offset(1.3, 'right')) if not e.is_empty]
    strip = ix(paths, yard)
    if not strip.is_empty: H.tess(M, strip, .15, hx('#BDB8AE'), mat=TILE)
    for g in L['steps']:                                               # mapped flights of steps in the street
        for t in lns(g.intersection(rest)):
            for s in np.arange(.2, t.length, .62): a = np.array(t.interpolate(s).coords[0][:2]); b = np.array(t.interpolate(min(s+.2, t.length)).coords[0][:2]); d = (b-a)/max(np.linalg.norm(b-a), 1e-6); nn = np.array([-d[1], d[0]]); rib(M, H, LineString([a-nn*1.4, a+nn*1.4]), .16, .165, hx('#8F8B83'), rest)
    for p in polys(rest):                                              # joints of the paving on large areas, along the nearest street
        q = p.buffer(-2.5)
        if q.is_empty or q.area < 260: continue
        c = p.representative_point(); near = min(cl, key=lambda k: k[0].distance(c), default=None); d = axis_at(near[0], LineString([c, (c.x+.1, c.y)])) if near else D.axis_of(dict(edges=[], poly=MultiPolygon([p]))); n = np.array([-d[1], d[0]]); P = shapely.get_coordinates(p); o = P.mean(0); r = float(np.abs(P-o).max())*1.5
        for a, b in ((d, n), (n, d)):
            for s in np.arange(-r, r, 6. if p.area < 9000 else 12.): rib(M, H, LineString([o+b*s-a*r, o+b*s+a*r]), .13, .152, hx('#ABA79E'), p.buffer(-.4), 8.)
    for g in L['wall']:
        for t in lns(g.intersection(pave.buffer(-.3))):
            if t.length > 2: q = np.array(t.segmentize(4.).coords)[:, :2]; M.beam(q, -.06, .06, H(q), .1, 1.5, hx('#8F969A'), fl=NOLINE)
    for p in [q for g in L['stop'] for q in ([g] if g.geom_type == 'Point' else g.geoms)]:                                   # bus stops at their mapped place, a plain shelter
        c = np.array(p.coords[0][:2]); near = min(cl, key=lambda k: k[0].distance(p), default=None)
        if near is None or near[0].distance(p) > 25: continue
        d = axis_at(near[0], LineString([p, (p.x+.1, p.y)])); e = np.array(near[0].interpolate(near[0].project(p)).coords[0][:2]); v = c-e; v = v-d*(v@d); v = v/max(np.linalg.norm(v), 1e-6) if np.linalg.norm(v) > .5 else np.array([-d[1], d[0]]); c = e+v*(near[1]/2+2.1)
        if not pave.buffer(-.2).contains(LineString([c-d*3.2, c+d*3.2]).buffer(.9)): continue
        z = float(H(c[None])[0]); D.obox(M, c, d, 6., 1.7, z, 2.55, 2.68, hx('#7D878D'), fl=NOLINE); D.obox(M, c+v*.7, d, 5.8, .06, z, .35, 2.3, hx('#B9CBD3'), mat=GLASS, alpha=.6, fl=NOLINE); D.obox(M, c+v*.35, d, 4., .4, z, .42, .5, hx('#A98F6E'), fl=NOLINE)
        for s in (-2.8, 2.8): D.obox(M, c+v*.7+d*s, d, .12, .12, z, .1, 2.55, hx('#5F686D'), fl=NOLINE)
        M.lamps = getattr(M, 'lamps', []); M.lamps.append([*c, z, 2.4, 9., 8.6, 7.8])
def bays(M, H, g):
    """marked bays along the long axis of a car park, with parked cars on most of them (dressing)"""
    W = hx('#EDECE6')
    for p in polys(g):
        i = p.buffer(-1.2)
        if i.is_empty or i.area < 90: continue
        d = D.axis_of(dict(edges=[], poly=MultiPolygon([p]))); n = np.array([-d[1], d[0]]); P = shapely.get_coordinates(p); o = P.mean(0); a, b = (P-o)@d, (P-o)@n
        for r in np.arange(b.min()+3.8, b.max()-2.6, 16.):
            for s in np.arange(a.min()+2, a.max()-1, 2.6): rib(M, H, LineString([o+d*s+n*(r-2.6), o+d*s+n*(r+2.6)]), .11, .115, W, i)
