"""Stations with a mapped outline and mapped tracks but no mapped platforms (q 2): outline box, tracks in their mapped order at the heights of the rail module, platforms by rule, mapped exits as street entrances.
Nothing else is drawn: no halls, passages, shops or rooms, and no depth figures. Input: data/derived/rail.json, rail_verts.npy."""
import json, os, re, sys, functools, numpy as np, shapely
A = "/home/user/prd-atlas"; sys.path[:0] = [A+'/src/common', __file__.rsplit('/', 1)[0]]
from shapely.geometry import Polygon, MultiPolygon, LineString, Point
from shapely.ops import unary_union, linemerge
from proj import xy2ll
from hk_official import edges, slug
from mesh import polys, lns
import osm_station as O, equip
FLOOR = 1.1                                                              # platform floor above top of rail
RAIL = os.environ.get('STN_RAIL', A+'/data/derived/')                       # another folder: a staged version of the rail module
@functools.lru_cache(None)
def rail(): R = json.load(open(RAIL+'rail.json')); return R, np.load(RAIL+'rail_verts.npy', mmap_mode='r')
def running(x, y, r=420.):
    """running tracks of the lines in service around a point: line, direction, centre line and height"""
    R, V = rail(); o = []
    for t in R['tracks']:
        if t.get('status', 'O') != 'O': continue
        v = np.array(V[t['v0']:t['v0']+t['nv'], :3], float); k = np.flatnonzero(np.hypot(v[:, 0]-x, v[:, 1]-y) < r)
        if len(k) < 2: continue
        for a in np.split(k, np.flatnonzero(np.diff(k) > 1)+1):
            if len(a) > 1: o.append(dict(line=t['line'], dir=t['dir'], g=LineString(v[a, :2]-(x, y)), v=v[a]-(x, y, 0)))
    return o
def height(T, line, p):
    """top of rail of a line beside a point (local metres), None if the line does not pass there"""
    b = min([t for t in T if t['line'] == line], key=lambda t: t['g'].distance(Point(p)), default=None)
    if b is None or b['g'].distance(Point(p)) > 9: return None
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(b['v'][:, :2], axis=0), axis=1))]; return float(np.interp(b['g'].project(Point(p)), s, b['v'][:, 2]))
def at_(t, p): c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(t['v'][:, :2], axis=0), axis=1))]; return float(np.interp(t['g'].project(Point(p)), c, t['v'][:, 2]))
def align(S):
    """storeys of a mapped station (built with the storey rule) onto the heights of the rail module: platforms sit on their rails, the storeys between are interpolated"""
    T = running(S['ox'], S['oy']); K = {}
    for l in S['levels']:
        h = [height(T, e['line'], np.array(e['g'].interpolate(.5, normalized=True).coords[0][:2])) for e in l['edges']]; h = [x for x in h if x is not None]
        if h: K[l['z']] = float(np.median(h))+FLOOR
    if not K: S['z_from'] = 'storey rule'; return S
    g = S['ground_z']; L = sorted({l['z'] for l in S['levels']}); a = sorted({**{g: g}, **K}.items()) if not any(abs(k-g) < 1.5 for k in K) else sorted(K.items()); x = [p[0] for p in a]; y = [a[0][1]]
    for i in range(1, len(a)): y.append(max(a[i][1], y[-1]+min(3.8, x[i]-x[i-1])))      # order of the storeys is mapped and wins over a rail height
    f = lambda z: float(np.interp(z, x, y)) if x[0] <= z <= x[-1] else (y[0]+z-x[0] if z < x[0] else y[-1]+z-x[-1]); S['z_move'] = {round(z, 1): round(f(z), 1) for z in L}
    for l in S['levels']: l['z'] = round(f(l['z']), 2)
    for c in S['con']: c['p'] = np.array([[*p[:2], f(p[2])] for p in np.asarray(c['p'], float)])
    S['z_from'] = 'rail module'; return S
def build(st, far=70., cls=('metro', 'apm')):
    R, _ = rail(); LN, _ = O.network(); halves = False; x, y = [round(v, 1) for v in st['xy']]; mv = lambda g: shapely.affinity.translate(g, -x, -y); T = [t for t in running(x, y) if t['line'] not in {q['line'] for q in st.get('tracks', [])}]+[dict(t, g=mv(t['g']), v=t['v']-(x, y, 0)) for t in st.get('tracks', [])]; use = [l for l in st['lines'] if l.get('status', 'O') == 'O' and l.get('stops') and l['line'] in LN and LN[l['line']]['class'] in cls]
    lon, lat = xy2ll(x, y); gz = float(st['ground']); S = dict(slug=slug(st['en']) or st['zh'], zh=st['zh'], en=st['en'], ox=x, oy=y, lon=float(lon), lat=float(lat), q=2, zq=2, cls='outline and tracks mapped, platforms by rule', source='OpenStreetMap contributors (ODbL): outline, tracks, exits; platforms and depths by rule', z_from='rail module', lines=[l['line'] for l in use], colors={}, stock={}, ground_z=round(gz, 2), con=[], psd=True, reg='SC')
    box = unary_union([mv(Polygon(l['box']['poly']).buffer(0)) for l in use if l.get('box')]+[Polygon()]); lv = []
    for l in use:                                                        # one storey per rail height
        z = float(np.mean([s['z'] for s in l['stops']]))
        two = [s['z'] for s in l['stops']]; two = [np.mean(two)] if max(two)-min(two) < 4.6 else two
        for z in two:
            m = next((q for q in lv if abs(q['r']-z) < 1.2), None)
            if m is None: m = dict(r=z, l=[]); lv.append(m)
            m['l'].append(l)
    Ls = []; ord_ = 0
    for m in sorted(lv, key=lambda q: -q['r']):
        ids = [l['line'] for l in m['l']]; mid = Point(*np.mean([np.array(s['xy'])-(x, y) for l in m['l'] for s in l['stops']], axis=0)); tr = [t for t in T if t['line'] in ids and t['g'].distance(mid) < 260 and (lambda h: h is not None and abs(h-m['r']) < 2.6)(at_(t, mid))]
        if not tr: continue
        P = []; small = min((O.STOCK.get(l['line'], (6, 22.8))[0] or 2)*O.STOCK.get(l['line'], (6, 22.8))[1] for l in m['l']) < 60
        for l in m['l']:
            n, L_, w_, d_ = O.STOCK.get(l['line'], (6, 22.8, 3., 5)); n = n or (2 if l['line'] == 'APM' else 4); Lp = n*L_+2; c = [np.array(s['xy'])-(x, y) for s in l['stops'] if abs(s['z']-m['r']) < 2.6]; own = [t['g'] for t in tr if t['line'] == l['line']]
            if len(c) < 2: a, b = c[0], None
            else: a, b = c[0], c[1]
            t = np.radians(l['stops'][0]['brg']); d = np.array([np.sin(t), np.cos(t)]); nn = np.array([-d[1], d[0]]); ctr = (a+b)/2 if b is not None else a
            al = [np.array(g.coords)@d for g in own if g.length > 30]     # a line that ends here: the train stands on the track, not beyond its end
            if al:
                lo, hi = max(v.min() for v in al)+3+Lp/2, min(v.max() for v in al)-3-Lp/2; sh = np.clip(ctr@d, lo, hi)-ctr@d if lo < hi else 0.; ctr = ctr+d*sh; a = a+d*sh; b = b+d*sh if b is not None else None
            mapped = [mv(Polygon(p['poly']).buffer(0)) for p in l.get('platforms', []) if p.get('q') == 1 and abs(p['z']-m['r']-1) < 2.6]
            along = lambda q: (lambda c: np.ptp(c@d) > 1.5*np.ptp(c@nn))(shapely.get_coordinates(q))      # platforms of another railway crossing above or below run across this track
            if [q for q in mapped if not along(q)]: print('  crossing platforms left out:', st['en'], l['line'], [round(q.area) for q in mapped if not along(q)], flush=True)
            mapped = [q for q in mapped if along(q)]
            if mapped and b is not None and not all(min(q.distance(Point(c_)) for q in mapped) < 3.4 for c_ in (a, b)): mapped = []; halves = True      # only a strip along one of the two tracks is mapped: platform by rule
            if mapped:                                                   # mapped outlines stop up to 1.5 m short of the platform edge: grown to the train
                near = [t['g'] for t in tr if t['line'] == l['line']]
                for q in mapped: d_ = sorted(g.distance(q) for g in near)[0]; P.append(q.buffer(min(max(d_-1.55, 0), 1.9)+.05, join_style=2) if d_ < 3.6 else q)
                continue
            gap = abs((b-a)@nn) if b is not None else 0; rect = lambda c, w: Polygon([c-d*Lp/2-nn*w/2, c+d*Lp/2-nn*w/2, c+d*Lp/2+nn*w/2, c-d*Lp/2+nn*w/2])
            if b is not None and gap > 24: [P.append(rect(q+(ctr-q)/np.linalg.norm((ctr-q)@nn)*(1.55+4), 8.)) for q in (a, b)]      # tracks far apart: a platform beside each
            elif b is not None and gap > 6.2: P.append(rect(ctr, gap-3.1))                       # room between the tracks: island
            else:                                                        # tracks side by side (or one above the other): a platform on the outside
                for q in ([a, b] if b is not None else [a]):
                    s = np.sign((q-ctr)@nn) if b is not None else np.sign((np.array(box.centroid.coords[0])-q)@nn) if not box.is_empty else 1; P.append(rect(q+nn*(s or 1)*(1.55+2.5), 5.))
        far_ = lambda g: (lambda c: LineString(np.r_[[c[0]+(c[0]-c[1])/np.linalg.norm(c[0]-c[1])*200], c, [c[-1]+(c[-1]-c[-2])/np.linalg.norm(c[-1]-c[-2])*200]]))(np.array(g.coords)[:, :2])
        strips = unary_union([far_(t['g']).buffer(1.55, cap_style='flat') for t in tr]); W = unary_union(P).difference(strips.buffer(.01)); keep = []
        for p in polys(W):                                               # only what lies along a track and is wide enough to stand on
            p = p.buffer(-1.4).buffer(1.4, join_style=2)
            for q in polys(p.intersection(W)):
                if q.area > (60 if small else 220): keep.append(q)
        if not keep: continue
        serves = lambda q: {i for i, t in enumerate(tr) if t['g'].distance(q) < 2.2 and t['g'].intersection(q.buffer(2.2)).length > (20 if small else 60)}
        for q in sorted(keep, key=lambda q: q.area*(1 if len(serves(q)) > 1 else .5)):   # each track has one platform: a strip between tracks that are all served elsewhere goes
            if len(keep) > 1 and not any(p.get('q') == 1 for l in m['l'] for p in l.get('platforms', [])) and serves(q) <= set().union(*[serves(k) for k in keep if k is not q]): keep = [k for k in keep if k is not q]
        l = dict(ord=0, z=round(m['r']+FLOOR, 2), zh='', en='', short='', zh_short='', poly=MultiPolygon(), units=[], doors=[], platforms=[], exits=[], gates=[], shops=[], edges=[], amen=[]); E = l['edges']
        for q in keep: l['units'].append(dict(k='platform', cat='platform', name=None, paid=True, g=MultiPolygon([q]), occ=None))
        W = unary_union(keep); Tk = unary_union([t['g'].intersection(W.buffer(12)).buffer(2.15, cap_style='flat') for t in tr]).difference(W.buffer(.02)); l['units'].append(dict(k='track', cat='track', name='railway track', paid=False, g=MultiPolygon([p for p in polys(Tk) if p.area > 40]), occ=None))
        for q in keep:
            for i in {t['line'] for t in tr}:
                near = [t for t in tr if t['line'] == i and t['g'].distance(q) < 2.4]
                if not near: continue
                for e in sorted(edges(q, unary_union([t['g'].intersection(q.buffer(60)).buffer(2.1) for t in near]).difference(q), tol=.6) or [], key=lambda e: -e.length)[:2]:
                    m_ = e.interpolate(.5, normalized=True)
                    if e.length < (20 if small else 50) or any(m_.distance(k['g']) < 1.2 for k in E): continue
                    E.append(dict(g=e, line=i, no=None, zh='', en='', doors=[], way=min(near, key=lambda t: t['g'].distance(m_)), rail=False, pair=''))
        if not E: continue
        l['poly'] = MultiPolygon(polys(W.buffer(.01))); ord_ -= 1; l['ord'] = ord_; Ls.append(l)
    if not Ls: return None
    if not halves and all(any(p.get('q') == 1 for p in l.get('platforms', [])) for l in use): S.update(q=1, cls='outline, tracks and platforms mapped, heights by rule', source='OpenStreetMap contributors (ODbL); heights by rule')
    P = unary_union([l['poly'] for l in Ls]); g0 = dict(ord=0, z=round(gz, 2), zh='', en='', short='G', zh_short='G', poly=MultiPolygon(), units=[], doors=[], platforms=[], exits=[], gates=[], shops=[], edges=[], amen=[])
    for e in st.get('entrances') or []:
        p = np.array(e['xy'])-(x, y)
        if 'lrt' in cls and str(e.get('level') or '0').startswith('-'): continue      # an entrance below ground has no canopy in the street
        if Point(p).distance(unary_union([P, box.intersection(P.buffer(60))])) < 70: g0['exits'].append(dict(no=(e['ref'] or '').upper(), xy=p))
    S['levels'] = [g0]+Ls; S['box2'] = box
    for l in Ls:
        for e in l['edges']:
            i = e['line']; S['colors'][i] = LN[i]['colour']; st_ = O.STOCK.get(i, (6, 22.8, 3., 5)); S['stock'][i] = (min(st_[0] or 4, max(1, int((e['g'].length+6)/st_[1]))), st_[1], st_[2], st_[3], 'gen'); w = e['way']; O.follow(e, w['g'], [dict(g=t['g'], line=t['line'], kind='subway') for t in T], dict(line=w['line'], kind='subway'), far=far)
    return S
SZ = '福田 前海湾 后海 老街 大剧院 华强北 岗厦北 布吉 车公庙 会展中心 大运 深圳北 福民 松岗'.split()        # the ten large interchanges, then the others with three or more lines in service
FS = '魁奇路 东平 湾华 桂城 北滘公园 祖庙 佛山西 顺德学院'.split(); DG = ['市民中心']                    # interchanges and main stations with mapped platform areas
def named(S, k):
    if S: S['slug'] = k
    return S
@functools.lru_cache(None)
def items():
    o = []
    for want, pre in ((SZ, ('SZ',)), (FS, ('FS', 'GF')), (DG, ('DG',))):
        for n in want:
            s = next(s for s in rail()[0]['stations'] if s['zh'] == n and any(l['line'][:2] in pre and l.get('status', 'O') == 'O' for l in s['lines'])); k = slug(s['en'])+('-dongguan' if pre == ('DG',) else ''); o.append((k, (lambda s=s, k=k: equip.equip(named(build(s), k)))))
    return o
PRE = {'SZ': 'SZ', 'GZ': 'GZ', 'AP': 'GZ', 'FS': 'FS', 'GF': 'FS', 'DG': 'DG'}
def extent(st, use, pad=14.):
    """ground taken by an opening: trains of all lines with the space beside them, and the mapped outline near them"""
    o = []
    for l in use:
        n, L_, _, _ = O.STOCK.get(l['line'], (6, 22.8, 3., 5)); a = np.array([s['xy'] for s in l['stops']]); t = np.radians(l['stops'][0]['brg']); d = np.array([np.sin(t), np.cos(t)])*((n or 4)*L_/2+1); o.append(unary_union([LineString([p-d, p+d]) for p in a]).convex_hull.buffer(pad, cap_style='flat'))
    return unary_union(o)
def doubt(st, use):
    """why the tracks of a station are not good enough for an opening, or None"""
    R, V = rail(); A_ = np.load(RAIL+'rail_vattr.npy', mmap_mode='r'); x, y = st['xy']
    for l in use:
        p = np.array([s['xy'] for s in l['stops']]); s_ = {q['struct'] for q in l['stops']}
        if s_ != {'tunnel'}: return 'not underground'
        if len(p) < 2: return 'one track only'
        if min(st['ground']-q['z'] for q in l['stops']) < 7.: return 'less than 7 m deep'
        if len({q['dir'] for q in l['stops']}) < 2 : return 'one direction only'
        w = 0; bad = 0; tun = 0
        for t in R['tracks']:
            if t['line'] != l['line'] or t.get('status', 'O') != 'O': continue
            v = np.array(V[t['v0']:t['v0']+t['nv'], :2], float); k = np.hypot(v[:, 0]-p[:, 0].mean(), v[:, 1]-p[:, 1].mean()) < 90; a = np.array(A_[t['v0']:t['v0']+t['nv']])[k]; w += len(a); bad += int((a[:, 1] > 1).sum()); tun += int((a[:, 0] == 1).sum())
        if not w: return 'no track'
        if bad: return 'track not mapped'
        if tun < w: return 'tunnel mouth in the station'
    return None
def select(have=None, taken=()):
    """further underground stations of the mainland metros for the map, by rule: (key, station, city, reason why not). have: outlines that are already open"""
    LN, _ = O.network(); have = list(have or []); o = []; tree = lambda: shapely.STRtree(have)
    for s in rail()[0]['stations']:
        use = [l for l in s['lines'] if l.get('status', 'O') == 'O' and l.get('stops') and l['line'][:2] in PRE and l['line'] in LN and LN[l['line']]['class'] in ('metro', 'apm')]
        if not use: continue
        c = PRE[use[0]['line'][:2]]; g = extent(s, use); o.append([slug(s['en']) or s['id'], s, c, 'open already' if have and any(q.intersection(g).area > .25*min(g.area, q.area) for q in [have[k] for k in tree().query(g)]) else doubt(s, use), g, len(use)])
    ok = [q for q in o if q[3] is None]; ok.sort(key=lambda q: -q[5]); T = shapely.STRtree([q[4] for q in ok]) if ok else None; kept = set()
    H = tree() if have else None
    for k, q in enumerate(ok):                                           # openings keep 25 m from each other; interchanges go first
        if H is not None and len(H.query(q[4], predicate='dwithin', distance=25.)): q[3] = 'too close to an open station'
        elif any(int(j) in kept for j in T.query(q[4], predicate='dwithin', distance=25.)): q[3] = 'too close to another station'
        else: kept.add(k)
    n = {}
    for q in o:                                                          # one key per station, also where a name occurs twice or belongs to an opening that exists
        k = q[0]; n[k] = n.get(k, 0)+1 if k not in taken or k in n else 2
        if n[k] > 1: q[0] = f"{k}-{q[2].lower()}{n[k]}"
    return o
def unsound(st, S):
    """why a built station is not good enough to be opened in the map, or None"""
    if not S: return 'no platform fits the tracks'
    L = S['levels'][1:]; use = {l['line'] for l in st['lines'] if l.get('status', 'O') == 'O' and l['line'] in S['lines']}
    if use-{e['line'] for l in L for e in l['edges']}: return 'a line without a platform'
    for i, a in enumerate(L):
        for b in L[i+1:]:
            if abs(a['z']-b['z']) < 4.6 and a['poly'].buffer(3.6).intersection(b['poly']).area > 25: return 'levels too close, heights doubtful'
    return None
def have_():
    """outlines of the openings that exist already, without those made here"""
    import glob; o = []; k = []
    for f in sorted(glob.glob(A+'/data/stations/mesh/*_cut.json')):
        j = json.load(open(f))
        if j.get('by_rule'): continue
        k.append(j['slug'])
        if j.get('footprint'): o.append(unary_union([Polygon(p[0], p[1:]).buffer(0) for p in j['footprint']]))
    return o, k
@functools.lru_cache(None)
def more():
    """all further underground stations of the mainland metros, for the map only: marked by_rule"""
    o = []; rep = {}
    def mk(s, k):
        S = named(build(s, 14.), k)
        if S: S['by_rule'] = True
        return S
    for k, s, c, r, g, n in select(*have_()):
        if r is None:
            try: r = unsound(s, build(s))
            except IndexError: r = 'tracks do not fit the platforms'
        rep[k] = (c, s['zh'], r, n)
        if r is None: o.append((k, (lambda s=s, k=k: mk(s, k)), c))
    return o, rep
XTRA = {'barra': ('媽閣', ('MOT',)), 'hengqin': ('橫琴', ('ZJ',)), 'hengqin-lrt': ('橫琴', ('MOH',)), 'wanzai-north': ('湾仔北', ('ZJ',)), 'shizimen': ('十字门', ('ZJ',)), 'zhuhai-chimelong': ('珠海长隆', ('ZJ',))}
def ways(st, l, pat, r=170.):
    """tracks of a line as mapped, where the rail module ends at the stop: level at the height of the stop"""
    from shapely.ops import linemerge
    G, T, tree = O.data(); p = Point(l['stops'][0]['xy']); w = [G[i] for i in tree.query(p.buffer(r)) if pat in T[i][0].get('name', '') and T[i][0].get('railway') and T[i][0].get('service') != 'crossover' and G[i].geom_type == 'LineString']; m = linemerge(w); o = []
    for g in (getattr(m, 'geoms', [m])):
        g = g.intersection(p.buffer(r))
        for h in getattr(g, 'geoms', [g]):
            c = np.array(h.coords)[:, :2]
            if h.length > 60: o.append(dict(line=l['line'], dir=2, g=LineString(c), v=np.c_[c, np.full(len(c), l['stops'][0]['z'])]))
    return o
def twin(st, l, reach=14.):
    """second track of a line with one mapped stop: the point beside the stop on the other mapped track"""
    a = l['stops'][0]; p = Point(a['xy']); t = np.radians(a['brg']); d = np.array([np.sin(t), np.cos(t)]); o = []
    for q in st['tracks']:
        g = q['g']; r = g.project(p); c = np.array(g.interpolate(r).coords[0][:2])
        if 4. < g.distance(p) < reach and g.length > 60 and 25 < r < g.length-25 and abs((c-a['xy'])@d) < 1.5: o.append((g.distance(p), c, a['z']))
    if o: m = min(o, key=lambda q: q[0]); return [a, dict(a, xy=[float(m[1][0]), float(m[1][1])], z=m[2], brg=(a['brg']+180) % 360, q=2)]
    return l['stops']
def extra():
    """underground stations of the Macao light rail and of the Zhuhai airport intercity beside it: same rule as more(), map only"""
    o = []; rep = {}
    for k, (zh, ids) in XTRA.items():
        s = next(s for s in rail()[0]['stations'] if s['zh'] == zh and {l['line'] for l in s['lines']} & set(ids)); L = [dict(l) for l in s['lines'] if l['line'] in ids]; c = np.mean([q['xy'] for l in L for q in l['stops']], axis=0); st = dict(s, xy=[round(float(v), 1) for v in c], lines=L)
        for l in L:
            if len(l['stops']) == 1: st['tracks'] = ways(st, l, '橫琴線'); l['stops'] = twin(st, l)
        r = doubt(st, [l for l in L if 'tracks' not in st]) if all(len(l['stops']) > 1 for l in L) else 'one track only'
        def mk(st=st, k=k):
            S = named(build(st, 14., ('metro', 'apm', 'lrt', 'ic')), k)
            if S:
                S['by_rule'] = True
                for i in S['stock']: S['stock'][i] = ({'ZJ': 8}.get(i, 2), *S['stock'][i][1:])      # trains of two cars on the light rail, eight on the intercity
            return S
        if r is None: r = unsound(st, mk())
        rep[k] = r
        if r is None: o.append((k, mk))
    return o, rep
if __name__ == '__main__':
    for s in rail()[0]['stations']:
        if s['zh'] in sys.argv[1:] and s['xy'][0] > 0:
            S = build(s); print(s['zh'], S and [(l['z'], [round(p.area) for p in polys(l['poly'])], [(e['line'], round(e['g'].length)) for e in l['edges']]) for l in S['levels']], S and [e['no'] for e in S['levels'][0]['exits']])
