"""LandsD 3D Indoor MTR Station Map (WFS json) + 3D Indoor Network → semantic station dictionaries (see docs/stations.md).
z in the source is mHKPD; everything written here is metres above mean sea level (z = HKPD - 1.23)."""
import json, os, re, sys, numpy as np, functools
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, MultiLineString
from shapely.ops import unary_union, linemerge
from shapely import make_valid
A = "/home/user/prd-atlas"; R = A+"/data/raw/stations/"; sys.path[:0] = [A+'/src/common', __file__.rsplit('/', 1)[0]]
from proj import ll2xy, xy2ll
from lines import HK, hk_line, AT
HKPD = 1.23
def load(layer, v=None):
    p = R+layer+('/'+v if v else '')+'.json'
    return json.load(open(p))['features'] if os.path.exists(p) else []
@functools.lru_cache(None)
def venues(): return {f['properties']['venue_id']: f for f in load('mtr_venue_polygon')}
def slug(en): return re.sub(r'[^a-z0-9]+', '-', en.lower().replace(' station', '')).strip('-')
def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [q for p in getattr(g, 'geoms', []) for q in polys(p)]
def lines_(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString', 'LinearRing'): return [LineString(g.coords)]
    return [q for p in getattr(g, 'geoms', []) for q in lines_(p)]
class Loc:
    def __init__(s, ox, oy): s.o = np.array([ox, oy])
    def __call__(s, c): c = np.asarray(c, float); return np.c_[ll2xy(c[:, 0], c[:, 1])]-s.o
    def poly(s, g):
        P = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        u = unary_union([make_valid(Polygon(s(p[0]), [s(h) for h in p[1:] if len(h) > 3])) for p in P]); return MultiPolygon(polys(u))
KIND = {'escalator':'escalator','stairs':'stairs','steps':'steps','ramp':'ramp','elevator':'lift','movingwalkway':'travelator','platform':'platform','walkway':'walk','lobby':'walk',
        'unenclosedarea':'open','room':'room','foodservice':'shop','office':'room','nonpublic':'room','road':'road','parking':'road','vegetation':'open'}
def unit_kind(p):
    c, n = p['unit_category'], (p['unit_name_en'] or '').lower()
    if 'railway track' in n: return 'track'
    if c == 'walkway' and 'platform' in n and 'distribution' not in n: return 'platform'
    if c == 'room' and n in ('platform', 'railway station'): return 'platform'
    if c.startswith('restroom') or c == 'mothersroom': return 'toilet'
    if 'stairlift' in n: return 'stairlift'
    return KIND.get(c, 'walk' if c == 'unspecified' and n in ('corridor', 'step') else 'other')
def edges(P, T, minlen=14., tol=.45):
    """platform edges = platform boundary running along a track area; split at corners"""
    if P.is_empty or T.is_empty: return []
    b = P.boundary.intersection(T.buffer(tol)); out = []
    for l in lines_(linemerge(MultiLineString(lines_(b))) if len(lines_(b)) > 1 else b):
        c = np.array(l.coords); k = [0]
        for i in range(1, len(c)-1):
            a, d = c[i]-c[i-1], c[i+1]-c[i]; q = np.dot(a, d)/(np.linalg.norm(a)*np.linalg.norm(d)+1e-9)
            if q < .82: k.append(i)
        k.append(len(c)-1)
        for a, d in zip(k, k[1:]): out.append(c[a:d+1])
    # join collinear pieces separated by small gaps
    ch = True
    while ch:
        ch = False
        for i in range(len(out)):
            for j in range(len(out)):
                if i == j: continue
                for q in (out[j], out[j][::-1]):
                    a, b2 = out[i], q; g = b2[0]-a[-1]; L = np.linalg.norm(g)
                    da, db = a[-1]-a[0], b2[-1]-b2[0]; la, lb = np.linalg.norm(da), np.linalg.norm(db)
                    if L < 12 and la > .5 and lb > .5 and np.dot(da, db)/la/lb > .97 and abs(np.cross(np.r_[da/la, 0], np.r_[g, 0])[2]) < 1.0 and np.dot(g, da) > -1:
                        out[i] = np.r_[a, b2]; out.pop(j); ch = True; break
                if ch: break
            if ch: break
    r = []
    for c in out:
        while len(c) > 2:                                        # drop hooks round the platform ends
            ax = c[-1]-c[0]; ax = ax/(np.linalg.norm(ax)+1e-9); a, b2 = c[1]-c[0], c[-1]-c[-2]
            if np.dot(a, ax) < .9*np.linalg.norm(a) and np.linalg.norm(a) < 12: c = c[1:]
            elif np.dot(b2, ax) < .9*np.linalg.norm(b2) and np.linalg.norm(b2) < 12: c = c[:-1]
            else: break
        L = np.linalg.norm(np.diff(c, axis=0), axis=1).sum()
        if L < minlen: continue
        m = LineString(c).interpolate(.5, normalized=True); t = LineString(c).interpolate(.505, normalized=True); d = np.array([t.x-m.x, t.y-m.y]); d /= np.linalg.norm(d)+1e-9
        n = np.array([-d[1], d[0]]); pt = np.array([m.x, m.y])
        if T.distance(Point(pt+n*1.7)) > T.distance(Point(pt-n*1.7)): c = c[::-1]              # track on the left of the edge direction
        r.append(LineString(c).simplify(.03))
    return r
def network():
    p = R+'indoor_conn.json'
    if not os.path.exists(p):
        o = {}
        for f in json.load(open(R+'indoor_network.geojson'))['features']:
            q, c = f['properties'], f['geometry']['coordinates']
            if q['FeatureType'] in ('Footway',) : continue
            z = [a[2] for a in c]
            if max(z)-min(z) < .4: continue
            nm = re.split(r' Station\b', q['AliasNameEN'])[0].strip(); o.setdefault(nm.lower(), []).append((q['FeatureType'], q['Direction'], q['Location'], c))
        json.dump(o, open(p, 'w'))
    return json.load(open(p))
NET = None; STEPLOG = []
def level_fix(sl, L, con):
    """floors whose height in the indoor map contradicts the official city model: data/stations/level_fix.json {slug: {level name: {"z": m above mean sea level, "src": text}}}. The floor moves with everything drawn on it; stairs, escalators and lifts that end on it are stretched between their fixed other end and the new height"""
    p = A+'/data/stations/level_fix.json'; F = json.load(open(p)).get(sl, {}) if os.path.exists(p) else {}
    for l in L:
        if l['en'] not in F or l.get('z_map') is not None: continue
        o, n = l['z'], float(F[l['en']]['z']); l.update(z_map=o, z=n, z_hkpd=round(n+HKPD, 3), derived=F[l['en']].get('src', True), qz=F[l['en']].get('q', 2))
        same = [k for k in L if k is not l and abs(k.get('z_map', k['z'])-o) < .8]                      # other floors at that height, exits for example: their stairs stay
        mine = lambda e: not same or l['poly'].distance(Point(e[:2])) < min(k['poly'].distance(Point(e[:2])) for k in same)
        for c in con:
            z = c['p'][:, 2]; a, b = int(z.argmax()), int(z.argmin()); hi, lo = z[a], z[b]; up, dn = abs(hi-o) < .8 and mine(c['p'][a]), abs(lo-o) < .8 and mine(c['p'][b])
            if up and hi-lo > .85: c['p'][:, 2] = lo+(z-lo)*(n-lo)/(hi-lo)
            elif dn and hi-lo > .85: c['p'][:, 2] = hi-(hi-z)*(hi-n)/(hi-lo)
            elif up or dn: c['p'][:, 2] = z+n-o
    for l in L:                                                        # level names of the survey that contradict the platform numbers of its own edges on that level
        w, e = re.search(r'Platform (\d)(?! ?[&/,\d])', l['en']), {str(e['no']) for e in l['edges']}
        if w and len(e) == 1 and w[1] not in e: k = e.pop(); l['zh'] = l['zh'].replace(w[1], k, 1); l['en'] = l['en'].replace(w[1], k, 1)
    return sorted(L, key=lambda l: l['z'])
def build(v):
    global NET
    if NET is None: NET = network()
    V = venues()[v]; vp = V['properties']; en = vp['venue_name_en'].replace(' Station', '').strip(); zh = vp['venue_name_zh'].replace('鐵路站', '')
    b = np.array(V['geometry']['coordinates'][0] if V['geometry']['type'] == 'Polygon' else V['geometry']['coordinates'][0][0])
    x, y = ll2xy(b[:, 0], b[:, 1]); ox, oy = float(np.round((x.min()+x.max())/2, 1)), float(np.round((y.min()+y.max())/2, 1)); loc = Loc(ox, oy); lon, lat = xy2ll(ox, oy)
    U, O, M, Oc = [load(l, v) for l in ('mtr_unit_polygon', 'mtr_opening_line', 'mtr_amenity_point', 'mtr_occupant_point')]
    lv = {}
    for f in load('mtr_level_polygon', v):
        p = f['properties']
        lv[p['level_id']] = dict(id=p['level_id'], ord=p['level_ordinal'], z_hkpd=round(p['level_z_value'], 3), z=round(p['level_z_value']-HKPD, 3), zh=p['level_name_zh'], en=(p['level_name_en'] or '').strip(),
            short=p['level_short_name_en'], poly=loc.poly(f['geometry']), units=[], doors=[], platforms=[], exits=[], gates=[], shops=[], amen=[])
    for f in U:
        p = f['properties']; l = lv.get(p['level_id'])
        if l is None: continue
        l['units'].append(dict(k=unit_kind(p), cat=p['unit_category'], name=p['unit_name_en'], paid=(p.get('section_category') == 'paidarea'), g=loc.poly(f['geometry']), id=p['unit_id'], occ=p.get('occupant_name_en')))
    for f in O:
        p = f['properties']; l = lv.get(p['level_id'])
        if l is not None and f['geometry']['type'] == 'LineString': l['doors'].append(loc(f['geometry']['coordinates']))
    for f in M:
        p = f['properties']; l = lv.get(p['level_id']); c = p['amenity_category']
        if l is None: continue
        xy = loc([f['geometry']['coordinates']])[0]; t = p['amenity_name_en'] or ''; tz = p['amenity_name_zh'] or ''
        if c == 'platform' or re.match(r'platform \d', t, re.I):
            m = re.search(r'platform\s*(\d+(?:\s*[,&/]\s*\d+)*)', t, re.I) or re.search(r'(\d+)', tz)
            l['platforms'].append(dict(no=re.sub(r'\s', '', m.group(1)).replace('&', ',').replace('/', ',') if m else None, en=t, zh=tz, xy=xy, lines=hk_line(t) or hk_line(tz) or (['AEL'] if 'asiaworld' in t.lower() and 'AEL' in AT.get(en, []) else [])))
        elif c == 'entry':
            t = t.translate({i: i-0xFEE0 for i in range(0xFF01, 0xFF5F)}); m = re.search(r'exit\s+([A-Z]{1,2}\d*)', t, re.I); l['exits'].append(dict(no=m.group(1).upper() if m else t, xy=xy))
        elif c in ('vendingmachine', 'information', 'reception.desk', 'defibrillator'): l['amen'].append(dict(c=c, xy=xy))
        elif c == 'faregate': l['gates'].append(dict(en=t, xy=xy))
    for f in Oc:
        p = f['properties']; l = lv.get(p['level_id'])
        if l is not None: l['shops'].append(dict(en=p['occupant_name_en'], zh=p['occupant_name_zh'], c=p['occupant_category'], xy=loc([f['geometry']['coordinates']])[0]))
    # merge sheets that are the same named level at the same elevation
    G = {}
    for l in lv.values():
        k = (l['z'], l['en'])
        if k in G:
            g = G[k]; g['poly'] = MultiPolygon(polys(unary_union([g['poly'], l['poly']])))
            for q in ('units', 'doors', 'platforms', 'exits', 'gates', 'shops', 'amen'): g[q] += l[q]
        else: G[k] = l
    L = sorted(G.values(), key=lambda l: l['z'])
    at = AT.get(en, [])
    for l in L:
        T = unary_union([u['g'] for u in l['units'] if u['k'] == 'track']); P = unary_union([u['g'] for u in l['units'] if u['k'] == 'platform'])
        W = unary_union([u['g'].buffer(.02) for u in l['units'] if u['k'] in ('platform', 'walk', 'other', 'open')])
        l['edges'] = []
        if T.is_empty: continue
        E = edges(W, T)
        near = [p for p in polys(T) if p.length > 120]
        if len(E) < len(near) or sum(e.length for e in E) < 60:            # platforms drawn as rooms, or a gap along the coping
            R = unary_union([W]+[u['g'].buffer(.02) for u in l['units'] if u['k'] in ('room', 'stairs', 'escalator') and T.distance(u['g']) < 1.2 and (u['g'].area > 150 or u['k'] != 'room')])
            for g, tol in ((W, 1.1), (R, .45), (R, 1.1)):
                E2 = edges(g, T, tol=tol)
                if sum(e.length for e in E2) > sum(e.length for e in E)*1.15+20: E = E2
        if E: mx = max(e.length for e in E); E = [e for e in E if e.length > .45*mx]
        named = [p for p in l['platforms'] if p['no']]; lvl = hk_line(l['en']) or hk_line(l['zh'])
        ds = [d for d in l['doors'] if len(d) >= 2 and T.distance(Point(d.mean(0))) < .7]
        use = set(); as_ = {}
        for d, i, j in sorted((e.distance(Point(p['xy'])), i, j) for i, e in enumerate(E) for j, p in enumerate(named)):
            if i in as_ or j in use or d > 25: continue
            as_[i] = named[j]; use.add(j)
        for i, e in enumerate(E):
            p = as_.get(i); ln = (p and p['lines']) or (lvl if len(lvl) == 1 else None) or (at if len(at) == 1 else []) 
            mine = [d for d in ds if e.distance(Point(d.mean(0))) < .8]; mine.sort(key=lambda d: e.project(Point(d.mean(0))))
            l['edges'].append(dict(line=ln[0] if ln else None, no=p and p['no'], zh=p and p['zh'], en=p and p['en'], g=e, doors=[(e.project(Point(d[0])), e.project(Point(d[-1]))) for d in mine]))
        nos = [e['no'] for e in l['edges']]; m = re.search(r'Platform (?:Level )?(\d)\b(?! ?&)', l['en'])
        if len(nos) == 1 and nos[0] is None and m: l['edges'][0]['no'] = m.group(1)
        for i, e in enumerate(l['edges']):                             # a number published twice on one storey is not trusted twice
            if e['no'] and ',' not in e['no'] and e['no'] in [x['no'] for x in l['edges'][:i]]: e['no'] = None
        l['unmatched'] = [p for j, p in enumerate(named) if j not in use]
    con = []
    for t, di, lo, c in NET.get(en.lower(), []):
        q = np.c_[loc(np.array(c)[:, :2]), np.array(c)[:, 2]-HKPD]; con.append(dict(k={'Escalator':'escalator','Staircase':'stairs','Lift':'lift','Stairlift':'stairlift','Ramp':'ramp','Travelator':'travelator'}[t], p=q, paid=lo == 'Paid', dir=di))
    L = level_fix(slug(en), L, con)
    import steps; L = steps.split(en, L, con, loc, HKPD, STEPLOG)
    return dict(slug=slug(en), zh=zh, en=en, venue=v, lon=float(lon), lat=float(lat), ox=ox, oy=oy, lines=at, levels=L, con=con, q=0,
                source='LandsD 3D Indoor MTR Station Map / 3D Indoor Network (CSDI)', op='mtr')
def export_levels(path):
    """compact hand-over for the rail module"""
    out = []; back = lambda st, c: [[round(float(a), 7), round(float(b), 7)] for a, b in zip(*xy2ll(np.asarray(c)[:, 0]+st['ox'], np.asarray(c)[:, 1]+st['oy']))]
    for v in venues():
        s = build(v); d = {k: s[k] for k in ('slug', 'zh', 'en', 'lon', 'lat', 'lines', 'q')}; d['levels'] = []
        for l in s['levels']:
            q = dict(ordinal=l['ord'], short=l['short'], zh=l['zh'], en=l['en'], z_hkpd=l['z_hkpd'], z_msl=l['z'])
            pp = [[back(s, r.coords) for r in [g.exterior, *g.interiors]] for u in l['units'] if u['k'] == 'platform' for g in u['g'].geoms]
            tt = [[back(s, r.coords) for r in [g.exterior, *g.interiors]] for u in l['units'] if u['k'] == 'track' for g in u['g'].geoms]
            if pp: q['platform_polygons'] = pp
            if tt: q['track_polygons'] = tt
            if l['edges']:
                q['platforms'] = []
                for e in l['edges']:
                    g = e['g']; dr = e['doors']; a = [min(x) for x in dr]; z = [max(x) for x in dr]
                    c = g.offset_curve(1.62)                      # nominal track centre: edge + gap + half car body
                    q['platforms'].append(dict(no=e['no'], line=e['line'], zh=e['zh'], en=e['en'], length_m=round(g.length, 1), n_doors=len(dr), door_span_m=round(max(z)-min(a), 1) if dr else None,
                        edge=back(s, g.coords), track_centre_est=back(s, c.coords) if c.geom_type == 'LineString' and len(c.coords) > 1 else None))
            d['levels'].append(q)
        out.append(d)
    json.dump(dict(source='LandsD, HKSAR Government via CSDI Portal', datum='z_hkpd as published; z_msl = z_hkpd - 1.23', note='platform z is the platform floor; rail top is about 1.1 m lower; track_centre_est = platform edge + 1.62 m', stations=out), open(path, 'w'), ensure_ascii=False, separators=(',', ':'))
    return out
if __name__ == '__main__':
    o = export_levels(A+'/data/derived/hk_station_levels.json')
    for s in o:
        print(s['slug'], s['lines'], ' | '.join(f"{l['z_hkpd']}: "+', '.join(f"{p['no']}/{p['line']}/{p['length_m']}m/{p['n_doors']}d" for p in l['platforms']) for l in s['levels'] if l.get('platforms')), 'NOPLAT' if not any(l.get('platforms') for l in s['levels']) else '')
