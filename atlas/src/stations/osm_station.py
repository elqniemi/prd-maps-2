"""OpenStreetMap indoor / level mapping → the same station dictionaries as hk_official.py.
Plan positions are as mapped (q 1); storey elevations are NOT surveyed: they follow a fixed storey rule below/above the terrain model (zq 2)."""
import json, os, pickle, re, sys, numpy as np, shapely, functools
A = "/home/user/prd-atlas"; sys.path[:0] = [A+'/src/common', __file__.rsplit('/', 1)[0]]
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union, linemerge, substring
from shapely.strtree import STRtree
from proj import xy2ll
from hk_official import edges, slug
from mesh import polys, lns
import view as vw
B1, STOREY, UP = 7.0, 6.5, 6.5                                       # floor of B1 below street, next storeys, storeys above street (m)
R = A+'/data/raw/stations/'
@functools.lru_cache(None)
def data():
    F = pickle.load(open(R+'osm_stn.pkl', 'rb')); G = []; T = []
    for f in F:
        k, g = f['g']; t = f['tags']
        if k == 'p': q = Point(g)
        elif k == 'l': q = Polygon(g).buffer(0) if f.get('closed') and len(g) > 3 and (t.get('area') == 'yes' or 'building' in t or t.get('railway') == 'platform' or t.get('public_transport') == 'platform' or t.get('indoor') in ('room', 'area', 'corridor', 'level')) else LineString(g)
        else: q = MultiPolygon([Polygon(o, [h for h in hs if len(h) > 3]) for o, hs in g if len(o) > 3]).buffer(0)
        if not q.is_empty: G.append(q); T.append((t, f))
    return G, T, STRtree(G)
@functools.lru_cache(None)
def network():
    n = json.load(open('/home/user/metro-map/v2/network.json')); at = {}
    for l in n['lines']:
        for s in l['sections']:
            for p in s['stations']: at.setdefault(p['zh'], {}).setdefault(l['id'], s['status'])
    return {l['id']: l for l in n['lines']}, at
MTR = {'機場快綫':'AEL','東涌綫':'TCL','迪士尼綫':'DRL','東鐵綫':'EAL','觀塘綫':'KTL','荃灣綫':'TWL','港島綫':'ISL','將軍澳綫':'TKL','屯馬綫':'TML','南港島綫':'SIL'}
CN = dict(zip('一二三四五六七八九', range(1, 10)))
def line_id(n):
    n = n or ''
    for k, v in sorted(MTR.items(), key=lambda a: -len(a[0])):
        if k in n: return v
    if '广佛地铁' in n or '广佛线' in n: return 'GF'
    if '珠江新城旅客' in n: return 'APM'
    if '氹仔' in n: return 'MOT'
    if '橫琴' in n: return 'MOH'
    if '石排灣' in n: return 'MOSP'
    if '有轨' in n: return None
    if n in ('广州市轨道交通一号线',): return 'GZ1'
    m = re.search(r'(广州|深圳|佛山|东莞)\S*?(\d+|[一二三四五六七八九])号线', n)
    if m: return {'广州': 'GZ', '深圳': 'SZ', '佛山': 'FS', '东莞': 'DG'}[m.group(1)]+str(CN.get(m.group(2), m.group(2)))
    return None
# cars, car length, width, doors per side, livery ; None cars = as many as the mapped platform holds
B, AA, LL, DD = (19.5, 2.8, 4), (22.8, 3.0, 5), (17.0, 2.8, 3), (22.5, 3.0, 4)
STOCK = {'GZ1': (6, *AA), 'GZ2': (6, *AA), 'GZ3': (6, *B), 'GZ4': (4, *LL), 'GZ5': (6, *LL), 'GZ6': (4, *LL), 'GZ7': (6, *B), 'GZ8': (6, *AA), 'GZ9': (6, *B), 'GZ11': (8, *AA), 'GZ13': (8, *AA), 'GZ14': (6, *B), 'GZ21': (6, *B), 'GZ18': (8, *DD), 'GZ22': (8, *DD), 'GF': (4, *B),
         'APM': (None, 12.8, 2.8, 2), 'ZJ': (8, 25., 3.3, 2), 'SZ1': (6, *AA), 'SZ2': (6, *AA), 'SZ3': (6, *B), 'SZ4': (6, *AA), 'SZ5': (6, *AA), 'SZ6': (6, *AA), 'SZ7': (6, *AA), 'SZ9': (6, *AA), 'SZ10': (8, *AA), 'SZ11': (8, *AA), 'SZ14': (8, *AA), 'SZ20': (8, *AA), 'THZ1': (1, 36.5, 2.65, 5), 'THP1': (1, 36.5, 2.65, 5), 'MOT': (4, 11., 3., 2), 'MOH': (4, 11., 3., 2), 'MOSP': (4, 11., 3., 2)}
RAILN = [('琶莲', 'PLF'), ('广深港','XRL'),('廣深港','XRL'),('京广高速','JGH'),('京广客运','JGH'),('贵广','GGH'),('南广','GGH'),('广珠城际','GZH'),('珠机','ZJ'),('穗深城际','S5'),('广肇','GZQ'),('广惠城际','GHZ'),('佛莞','GHZ'),('广清城际','GQY'),('东环','GDE'),('广佛环线','GFW'),('广湛高速','GZJ'),('江湛','JZH'),('厦深','XSH'),('赣深','GSH'),('广汕','GST'),('广深线','GSR'),('广深城际','GSR')]
def metro_id(l): return bool(l) and (l[:2] in ('GZ', 'SZ', 'FS', 'DG') and l[2:].isdigit() or l in ('GF', 'APM') or l in MTR.values())
@functools.lru_cache(None)
def routes(): return pickle.load(open(R+'way_routes.pkl', 'rb'))
def way_line(f, x, y, at):
    """line of a track way: its own name, else the route relations it belongs to"""
    l = line_id(f['tags'].get('name'))
    if l: return l
    for a, b in RAILN:
        if a in f['tags'].get('name', ''): return b
    r = routes().get(f['id'], []) if f['k'] == 'w' else []; city = 'SZ' if x > 8000 and y < -12000 else 'DG' if x > -8000 else 'GZ'
    for k, ref, n, role in r:
        if k != 'subway': continue
        l = line_id(n)
        if l: return l
        ref = ref.split(';')[0]
        if ref in ('GF', 'APM', 'F2', 'F3', 'F4'): return {'F2': 'FS2', 'F3': 'FS3', 'F4': 'FS4'}.get(ref, ref)
        if ref.isdigit(): 
            for a in at:
                if a.endswith(ref) and a[:2] in ('GZ', 'SZ', 'FS', 'DG') and a[2:] == ref: return a
            return city+ref
    for k, ref, n, role in sorted(r, key=lambda a: a[0] != 'railway'):
        for a, b in RAILN:
            if a in n: return b
    return None
def norm(n): return re.sub(r'^地铁', '', re.sub(r'(火车站|地铁|站)$', '', (n or '').strip()))
def lev(t):
    for k in ('level', 'layer'):
        m = re.match(r'\s*(-?\d+(?:\.\d+)?)', t.get(k, ''))
        if m: return float(m.group(1)), k
    return None, None
def stations(minscore=1):
    """candidate stations: named railway stations with level-tagged platform areas"""
    G, T, tree = data(); S = {}
    for i, (t, f) in enumerate(T):
        if t.get('railway') == 'station' and t.get('station') not in ('funicular',) and t.get('name') and G[i].geom_type in ('Point', 'Polygon', 'MultiPolygon'):
            c = G[i].representative_point(); n = norm(t['name'].split(' ')[0]); 
            for k in S:
                if k[0] == n and S[k]['c'].distance(c) < 600: S[k]['pts'].append(c); break
            else: S[(n, len(S))] = dict(name=n, c=c, pts=[c], en=re.sub(r' (Railway )?Station$', '', t.get('name:en', '') or n))
    out = []
    for s in S.values():
        P = plats(s); lv = {round(p['lev']) for p in P if p['src'] == 'level'}
        if P and lv: out.append((len(lv)*3+len(P), s, P))
    return sorted(out, key=lambda a: -a[0])
def plats(s, r=170.):
    G, T, tree = data(); o = []; z = unary_union([p.buffer(r) for p in s['pts']])
    for i in tree.query(z):
        t = T[i][0]
        if t.get('railway') == 'platform' and G[i].geom_type != 'LineString' and G[i].geom_type != 'Point' and G[i].area > 60 and z.intersects(G[i]):
            l, src = lev(t); o.append(dict(g=G[i], t=t, lev=l, src=src))
    return o
WRONG = {('黄沙', '3'): -4., ('黄沙', '4'): -4., ('嘉禾望岗', '5'): -3., ('嘉禾望岗', '6'): -3.}                             # mapped with the storey of Line 1; track layer, rail module and the layout table of the station's Wikipedia page have Line 6 two storeys lower.  Jiahewanggang: track layer and Wikipedia have Line 14 one storey below Lines 2 and 3
KEEP = {'彩虹桥'}                                                          # platforms mapped with Line 11 above Line 8, as its Wikipedia page says; the layer of the Line 11 track says the opposite
def own_storeys(P, tr):
    """An underground platform whose storey is not mapped takes the layer of the track beside it.  Mapped storeys stay; a lower track means a lower storey,
    and the two platforms of a line lie on one storey unless they are mapped one above the other."""
    U = [p for p in P if p['lev'] is not None and p['lev'] < 0]
    for p in U:
        w = [(q['g'].intersection(p['g'].buffer(6)).length, q) for q in tr if q['lev'] is not None and q['lev'] < 0 and q['g'].distance(p['g']) < 5.6 and parallel(q['g'], p['g'], 6.)]; p['w'] = max(w, key=lambda a: a[0])[1] if w else None
    fix = [o for o in U if o.get('src') == 'level' and o['w']]
    for p in U:
        if p.get('src') == 'level' or not p['w']: continue
        l = p['w']['lev']; old = p['lev']
        if abs(l-old) < 1: continue
        for o in sorted(fix, key=lambda o: -o['lev']):
            if o['g'].distance(p['g']) > 60: continue
            if p['w']['lev'] < o['w']['lev'] and l >= o['lev']: l = o['lev']-1
        for o in sorted(fix, key=lambda o: o['lev']):
            if o['g'].distance(p['g']) <= 60 and p['w']['lev'] > o['w']['lev'] and l <= o['lev']: l = o['lev']+1
        if l < 0: p['lev'], p['moved'] = l, True
    for p in U:
        if not p.get('moved'): continue
        for o in U:
            if o is p or o.get('src') == 'level' or o['g'].distance(p['g']) > 30 or o['g'].intersection(p['g']).area > .2*p['g'].area: continue
            if (o['w'] and o['w']['line'] == p['w']['line']) or (not o['w'] and o['g'].distance(p['g']) < 1.5 and .7 < o['g'].area/p['g'].area < 1.4): p['lev'] = o['lev'] = min(p['lev'], o['lev'])
def build(s, r=230.):
    G, T, tree = data(); LN, AT = network(); P = plats(s); s['name'] = norm(s['name']); deep = unary_union([p['g'] for p in P if p['lev'] is not None and p['lev'] < 0]); P = [p for p in P if deep.is_empty or p['lev'] is not None and p['lev'] < 0 or p['g'].area > 700 or p['g'].distance(deep) < 160]; allp = unary_union([p['g'] for p in P]);      # a small tram stop further away is not part of the picture
    c = allp.centroid; ox, oy = round(c.x, 1), round(c.y, 1); mv = lambda g: shapely.affinity.translate(g, -ox, -oy)
    near = allp.buffer(r); I = [i for i in tree.query(near) if near.intersects(G[i])]
    at = [l for l, st in AT.get(s['name'], {}).items() if st == 'open']; tr = []
    for i in I:
        t = T[i][0]
        if t.get('railway') in ('subway', 'rail', 'light_rail', 'monorail', 'tram') and G[i].geom_type == 'LineString' and G[i].length > 8: tr.append(dict(g=mv(G[i]), t=t, line=way_line(T[i][1], G[i].centroid.x, G[i].centroid.y, at), lev=lev(t)[0], tun=t.get('tunnel') == 'yes', br=t.get('bridge') in ('yes', 'viaduct'), kind=t['railway']))
        elif t.get('railway') == 'construction' and t.get('construction') in ('subway', 'rail') and G[i].geom_type == 'LineString' and G[i].length > 8:      # a line in service whose track still has the construction tag
            k = way_line(T[i][1], G[i].centroid.x, G[i].centroid.y, at)
            if k in at: tr.append(dict(g=mv(G[i]), t=t, line=k, lev=lev(t)[0], tun=True, br=False, kind=t['construction']))
    for p in P:
        p['g'] = mv(p['g']).buffer(0)
        if p['lev'] is None and p['g'].minimum_rotated_rectangle.length/2 < 65 and any(LN[x]['class'] not in ('metro', 'apm', 'ic', 'hsr') for x in at): p['lev'] = 0.     # tram stop
        if p['lev'] is None:
            c_ = [q for q in tr if q['g'].distance(p['g']) < 4.4]; n = min([q for q in c_ if q['kind'] == 'rail' and not metro_id(q['line'])] or c_ or tr, key=lambda q: q['g'].distance(p['g']), default=None); p['lev'] = (0. if n and n['kind'] == 'rail' and not metro_id(n['line']) and not n['br'] else -2. if n and n['tun'] else 2. if n and n['br'] else 0.)
    for p in P:
        if (s['name'], p['t'].get('ref')) in WRONG: p['lev'] = WRONG[s['name'], p['t'].get('ref')]
    if s['name'] not in KEEP: own_storeys(P, tr)
    lon, lat = xy2ll(ox, oy); X, Y = np.meshgrid(np.linspace(-160, 160, 7), np.linspace(-160, 160, 7)); gz = float(np.percentile(vw.dem_z(X.ravel()+ox, Y.ravel()+oy), 35))
    zl = lambda l: gz-(B1+STOREY*(-l-1)) if l <= -1 else gz+UP*l if l >= 1 else gz+(l*B1 if l < 0 else l*UP)
    box = []
    for i in I:
        t = T[i][0]
        if t.get('building') in ('train_station', 'station') and (t.get('location') == 'underground' or t.get('layer', '0').startswith('-')) and G[i].geom_type != 'LineString' and G[i].geom_type != 'Point':
            g = mv(G[i])
            if any(g.intersection(p['g']).area > .3*p['g'].area for p in P): box.append((g, t))
    zone = unary_union([g for g, _ in box]+[p['g'] for p in P]).buffer(85)
    LV = {}
    def L(l, **k):
        l = float(l)
        if l not in LV:
            nm = f'B{-int(l)}' if l < 0 else 'G' if l == 0 else f'{int(l)+1}F'; LV[l] = dict(ord=int(l), z=round(zl(l), 2), zh='', en='', short=nm, poly=MultiPolygon(), units=[], doors=[], platforms=[], exits=[], gates=[], shops=[], edges=[])
        return LV[l]
    unit = lambda k, g, name=None, paid=False: dict(k=k, cat=k, name=name, paid=paid, g=MultiPolygon(polys(g)), occ=None)
    S = dict(slug=slug(s['en']) or s['name'], zh=s['name'], en=s['en'], ox=ox, oy=oy, lon=float(lon), lat=float(lat), q=1, zq=2, source='OpenStreetMap contributors (ODbL); storey heights by rule', lines=at, colors={}, stock={}, ground_z=round(gz, 2), con=[], psd=False, reg='HK' if s['name'] == '香港西九龍' else 'SC', one_box=s['name'] == '香港西九龍')
    for l in sorted({p['lev'] for p in P}):
        q = L(l); Q = [p for p in P if p['lev'] == l]; W = unary_union([p['g'] for p in Q]); q['zh'], q['en'] = '月台' if s['name'] == '香港西九龍' else '站台', 'Platforms'; box_here = [g for g, t in box if any(g.intersection(p['g']).area > .3*p['g'].area for p in Q)]
        tk = []; near_ = [k for k in tr if k['g'].distance(W) < (6.8 if k['kind'] == 'rail' and l >= 0 else 5.6 if k['kind'] == 'rail' else 4.4)]; near_ = [k for k in near_ if any(k['g'].distance(p['g']) < 7 and parallel(k['g'], p['g'], 7.) for p in Q)]      # lines that only cross belong to another storey
        for p in Q: q['units'].append(unit('platform', p['g'], p['t'].get('name') or p['t'].get('ref'), True))
        Bf = {id(k): max(1.9, min(2.6, k['g'].distance(W)+.6)) for k in near_}
        strips = [k['g'].intersection(W.buffer(45)).buffer(2.15, cap_style='flat') for k in near_]; Tk = unary_union(strips).difference(W.buffer(.02)) if strips else Polygon(); Tk = unary_union([x for x in polys(Tk.buffer(-.15).buffer(.15)) if x.area > 40])
        if l > 0 and len(Q) > 3 and all(k['kind'] == 'rail' for k in near_): Tk = unary_union([x for x in polys(W.buffer(9.5, join_style=2).buffer(-9.5, join_style=2).union(W.buffer(4.4, join_style=2)).difference(W.buffer(.02))) if x.area > 40])      # one deck carries all tracks
        if not Tk.is_empty: q['units'].append(unit('track', Tk, 'railway track'))
        E = []
        for p in Q:                                                    # one edge per platform side facing a track (ways are merged first: they are split at random places)
            lim = (4.4 if any(k['g'].distance(p['g']) < 4.4 and parallel(k['g'], p['g'], 4.6) and k['g'].intersection(p['g'].buffer(3.6)).length > 60 for k in near_) else 5.6) if l < 0 else 6.8; w = [k for k in near_ if k['g'].distance(p['g']) < (lim if k['kind'] == 'rail' else 4.4) and k['g'].intersection(p['g'].buffer(lim+.2)).length > 6]
            w = [k for k in w if parallel(k['g'], p['g'], lim+.2)]             # a crossing line cuts through; a served track runs alongside
            if not w: continue
            dl = lambda k: abs((k['lev'] if k['lev'] is not None else -1. if k['tun'] else 1. if k['br'] else 0.)-l); ml = {}
            for k in w: ml[k['line']] = min(ml.get(k['line'], 99), dl(k))
            w = [k for k in w if ml[k['line']] < min(ml.values())+.9]
            if any(k['kind'] == 'subway' or metro_id(k['line']) for k in w) and l < 0: w = [k for k in w if k['kind'] == 'subway' or metro_id(k['line'])]
            area = unary_union([k['g'].intersection(p['g'].buffer(60)).buffer(max(1.2, min(k['g'].distance(p['g']), lim)+.35), cap_style='round') for k in w]).difference(p['g'])
            ref = [x for x in re.split(r'[;/,]', p['t'].get('ref') or re.sub('站台', '', p['t'].get('name', '')) or '') if x.strip()]; de = p['t'].get('description', ''); m = re.match(r'(.+?方向)', de)
            main = l >= 0 and all(k['kind'] == 'rail' for k in w); near_x = [k['g'] for k in near_]
            n0 = len(E)
            for x in (long_sides(p['g'], near_x) if main else sorted(edges(p['g'], area, tol=.6) or [], key=lambda x: -x.length)[:2]):
                if x.length < .5*max(p['g'].minimum_rotated_rectangle.length/2-14, 20): continue
                mid = x.interpolate(.5, normalized=True)
                if any(mid.distance(y['g']) < 1.2 for y in E): continue
                k = min(w, key=lambda k: k['g'].distance(mid)); E.append(dict(g=x, line=k['line'], no=re.sub(r'(号?站台|号)$', '', ref[0].strip()) if len(ref) == 1 else None, zh=(m.group(1) if m and len(ref) == 1 else ''), en='', doors=[], way=k, rail=k['kind'] == 'rail' and not metro_id(k['line']), pair='/'.join(ref)))
            rc = np.array(p['g'].minimum_rotated_rectangle.exterior.coords); Lp = max(np.linalg.norm(np.diff(rc, axis=0), axis=1))
            if not main and l < 0 and Lp > 60 and sum(e['g'].length for e in E[n0:]) < .62*Lp and any(k['g'].intersection(p['g'].buffer(lim+1.)).length > .8*Lp for k in w):      # the mapped track is not quite parallel to the platform: its long side towards the track
                del E[n0:]
                for x in long_sides(p['g'], [k['g'] for k in w])[:1]:
                    k = min(w, key=lambda k: k['g'].distance(x)); E.append(dict(g=x, line=k['line'], no=re.sub(r'(号?站台|号)$', '', ref[0].strip()) if len(ref) == 1 else None, zh=(m.group(1) if m and len(ref) == 1 else ''), en='', doors=[], way=k, rail=k['kind'] == 'rail' and not metro_id(k['line']), pair='/'.join(ref)))
        rl = [x for x in at if LN[x]['class'] in ('ic', 'hsr')]
        for e in E:                                                    # main-line platforms: name the line only where it is unambiguous
            if e['rail']: e['line'] = rl[0] if len(rl) == 1 and e['line'] in (None, rl[0]) else e['line'] if len(rl) == 2 and e['line'] in rl else 'CR'
        have = {e['line'] for e in E}-{None}; left = [x for x in at if x not in have]
        for e in E:
            if l == 0 and e['g'].length < 65 and any(LN[x]['class'] not in ('metro', 'apm', 'ic', 'hsr') for x in at): e['line'] = [x for x in at if LN[x]['class'] not in ('metro', 'apm', 'ic', 'hsr')][0]
            if e['line'] is None: 
                metro = [x for x in at if LN[x]['class'] in ('metro', 'apm')]; hs = [x for x in at if LN[x]['class'] in ('ic', 'hsr')]
                e['line'] = (hs[0] if hs else 'HSR') if e['rail'] else (left[0] if len(left) == 1 else metro[0] if len(metro) == 1 else None)
        q['edges'] = E; cover = [g for g in box_here]; q['poly'] = MultiPolygon(polys(unary_union(cover+[W]).buffer(0))) if l < 0 else MultiPolygon(polys(W))
        for e in E:
            if e['line'] in LN and e['line'] not in S['lines']: S['lines'].append(e['line'])
    lows = [p['lev'] for p in P]
    for g, t in box:                                                  # station box: a concourse storey above the platforms
        mine = [p['lev'] for p in P if g.intersection(p['g']).area > .3*p['g'].area]
        if mine and max(mine) <= -2: q = L(-1); q['zh'], q['en'] = '站厅', 'Concourse'; q['units'].append(unit('walk', g, t.get('name'), False))
    for i in I:                                                       # passages, stairs, lifts, exits, rooms
        t = T[i][0]; g = mv(G[i]); l, src = lev(t)
        if t.get('railway') == 'subway_entrance' or t.get('public_transport') == 'entrance':
            if g.geom_type == 'Point' and g.distance(zone) < 1: L(0)['exits'].append(dict(no=t.get('ref') or '', xy=np.array(g.coords[0])))
        elif t.get('highway') in ('footway', 'corridor', 'pedestrian') and g.geom_type == 'LineString' and (t.get('tunnel') == 'yes' or t.get('indoor') in ('yes', 'corridor')) and (l is not None and l < 0) and g.intersects(zone):
            if t.get('indoor') and l != round(l): continue
            w = float(re.match(r'[\d.]+', t.get('width', '5')+'').group(0)) if re.match(r'[\d.]+', t.get('width', '5')) else 5.
            L(max(min(l, -1), min(lows)) if min(lows) < 0 else l)['units'].append(unit('walk', g.intersection(zone).buffer(min(max(w, 2.5), 10)/2, cap_style='square', join_style='mitre'), None))
        elif t.get('indoor') in ('room', 'area', 'corridor') and g.geom_type in ('Polygon', 'MultiPolygon') and src == 'level' and l in LV and g.area > 4:
            L(l)['units'].append(unit('shop' if t.get('shop') or t.get('amenity') in ('restaurant', 'cafe', 'fast_food') else 'toilet' if t.get('amenity') == 'toilets' else 'room' if t['indoor'] == 'room' else 'walk', g, t.get('name')))
        elif t.get('highway') == 'steps' and g.geom_type == 'LineString' and t.get('level'):
            v = sorted({float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', t['level'].replace('--', '-'))}) if ';' in t['level'] else []
            if len(v) != 2 or v[1]-v[0] > 1.01 or g.length < 2 or g.distance(allbox(box, P)) > 130: continue
            a, b = np.array(g.coords[0]), np.array(g.coords[-1]); inc = t.get('incline', '')
            up = inc == 'up' or (inc.endswith('%') and not inc.startswith('-')); dn = inc == 'down' or inc.startswith('-')
            if not (up or dn): continue
            z0, z1 = zl(v[0]), zl(v[1]); p = np.array([[*a, z0 if up else z1], [*b, z1 if up else z0]]); L(v[0]); L(v[1]); S['con'].append(dict(k='escalator' if t.get('conveying') and t['conveying'] != 'no' else 'stairs', p=p, paid=False))
        elif t.get('highway') == 'elevator' and g.geom_type == 'Point' and t.get('level'):
            v = [float(x) for x in re.findall(r'-?\d+', re.sub(r'(\d)-(\d)', r'\1;\2', t['level']))]; v = [x for x in v if min(min(lows), 0) <= x <= max(max(lows), 0)]
            if len(v) > 1 and g.distance(allbox(box, P)) < 60: S['con'].append(dict(k='lift', p=np.array([[*g.coords[0], zl(min(v))], [*g.coords[0], zl(max(v))]]), paid=False))
    for l, q in LV.items():
        g = unary_union([u['g'].buffer(.03) for u in q['units'] if u['k'] != 'track']) if q['units'] else Polygon()
        q['poly'] = MultiPolygon(polys(unary_union([q['poly'], g]).buffer(.01)))
        if not q['zh']: q['zh'], q['en'] = ('地面', 'Street level') if l == 0 else ('', '')
        q['zh_short'] = q['short']
    for q in LV.values():
        for e in q['edges']:
            l = e['line']
            if l in LN: S['colors'][l] = LN[l]['colour']
            elif l == 'CR': S['colors'][l] = '#5B6770'
            w = e['way']; pl = e['g'].length; st = STOCK.get(l)
            if l not in STOCK and (e['rail'] or LN.get(l, {}).get('class') in ('hsr', 'ic')): st = (16 if pl > 400 else 8, 25., 3.3, 2)
            if st is None: st = (None, *(B if (l or '')[:2] in ('GZ', 'FS', 'DG') else AA))
            n = st[0] or max(1, int(round((pl-3)/st[1]))); n = min(n, max(1, int((pl+6)/st[1]))); S['stock'][l] = (n, st[1], st[2], st[3], 'hsr' if e['rail'] else 'gen')
            follow(e, w['g'], tr, w)
    for q in LV.values(): q['amen'] = []
    S['levels'] = sorted([q for q in LV.values()], key=lambda q: q['z']); import rule_station, equip; return equip.equip(rule_station.align(S))
def long_sides(g, T, r=7.4):
    """both long sides of a main-line platform that have a track beside them, outside on the left"""
    from mesh import normals
    q = np.array(g.minimum_rotated_rectangle.exterior.coords)[:, :2]; o = []
    for a, b in sorted(zip(q[:-1], q[1:]), key=lambda s: -np.linalg.norm(s[1]-s[0]))[:2]:
        x = LineString([a, b]); m = (a+b)/2; n = normals(np.array([a, b]))[0]
        if g.contains(Point(m+n*1.5)): x = LineString([b, a]); n = -n
        s = LineString([m+n*.3, m+n*r])
        if any(s.intersects(t) for t in T): o.append(x)
    return o
def parallel(g, p, r=4.6):
    a = np.array(p.minimum_rotated_rectangle.exterior.coords); d = np.diff(a, axis=0); d = d[np.linalg.norm(d, axis=1).argmax()]; d = d/np.linalg.norm(d)
    q = max(lns(g.intersection(p.buffer(r))), key=lambda x: x.length, default=None)
    if q is None: return False
    e = np.array(q.coords[-1][:2])-np.array(q.coords[0][:2]); return abs(np.dot(e, d))/(np.linalg.norm(e)+1e-9) > .93
def allbox(box, P): return unary_union([g for g, _ in box]+[p['g'] for p in P])
def follow(e, w, tr, way, far=70.):
    """track centre: platform edge + half car beside the platform, then the mapped track beyond both ends"""
    from mesh import normals, sub
    c = np.array(e['g'].coords)[:, :2]; mid = sub(e['g'], 0, e['g'].length, 5.); q = mid+normals(mid)*1.55
    lines_ = [k['g'] for k in tr if k['line'] == way['line'] and k['kind'] == way['kind'] and k['g'].distance(w) < 1.]; m = linemerge(lines_) if len(lines_) > 1 else w
    m = min(lns(m), key=lambda g: g.distance(Point(q[len(q)//2]))); a, b = m.project(Point(q[0])), m.project(Point(q[-1]))
    if a > b: m = LineString(m.coords[::-1]); a, b = m.length-a, m.length-b
    fa, fb = (a if a < far+35 else far), (m.length-b if m.length-b < far+35 else far); stop = (18 < a < far+35, 18 < m.length-b < far+35)          # a track that ends soon is drawn to its buffer stop
    pre = sub(m, max(0, a-fa), a-18, 6.) if a-18 > 2 else np.zeros((0, 2)); post = sub(m, b+18, min(m.length, b+fb), 6.) if m.length-b-18 > 2 else np.zeros((0, 2))
    if len(pre) == 0: d = q[0]-q[1]; d /= np.linalg.norm(d); pre = np.array([q[0]+d*22])
    if len(post) == 0: d = q[-1]-q[-2]; d /= np.linalg.norm(d); post = np.array([q[-1]+d*22])
    g = LineString(np.r_[pre, q, post]); s0, s1 = g.project(Point(q[0])), g.project(Point(q[-1])); e['stop'] = stop; e['C2'] = (g, s0, s1, max(0, s0-22), min(g.length, s1+22))
SKIP = {'紅磡', '柯士甸', '太子', 'T1', '佛山西', '唐家湾', '鹤边', '鹤龙'}                         # covered by the official Hong Kong data, or people movers
def items(limit=400):
    out, seen, xy = [], set(), []
    for sc, s, P in stations():
        if s['name'] in SKIP or (s['c'].x > 14000 and s['c'].y < -46000 and s['name'] != '香港西九龍') or any(np.hypot(s['c'].x-x, s['c'].y-y) < 160 for x, y in xy): continue
        xy.append((s['c'].x, s['c'].y)); k = slug(s['en']) or s['name']
        if k in seen: k += '-2'
        seen.add(k); out.append((k, (lambda s=s: build(s))))
    return out[:limit]
if __name__ == '__main__':
    for sc, s, P in stations()[:140]: print(sc, s['name'], s['en'], [round(s['c'].x), round(s['c'].y)], sorted(str(p['lev']) for p in P))
