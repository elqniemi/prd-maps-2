"""inspect: fp.py osmkey|near_deg ... -> obb frame, ring in frame coordinates, OSM parts inside"""
from kit import *
O = [o for o in db().values() if 'building:part' in o[2] or 'building' in o[2]]; OT = shapely.STRtree([o[3] for o in O]); near = 0.
for k in sys.argv[1:]:
    if k[0] not in 'wr': near = float(k); continue
    g = geom(k); s = Site(k); q = s.g(k); f = obb(big(q), near); t = db()[(k[0], int(k[1:]))][2]
    print(f"== {k} {t.get('name:en') or t.get('name')} obb c=({f[0]:.1f},{f[1]:.1f}) deg={f[2]:.1f} w={f[3]:.1f} d={f[4]:.1f} A={g.area:.0f} lv={t.get('building:levels')} h={t.get('height')}")
    r = loc(s.r(k, .5), *f[:3]); print('  ring', len(r), ' '.join(f'{x:.0f},{y:.0f}' for x, y in r) if len(r) < 90 else '')
    for i in OT.query(g, 'intersects'):
        o = O[i]; a = shapely.make_valid(o[3]).intersection(shapely.make_valid(g)).area
        if a > .5*o[3].area and a > 30 and not (o[0] == k[0] and o[1] == int(k[1:])): c = o[3].centroid; c = loc(np.array([c.x, c.y])-s.o, *f[:3]); b = obb(big(s.g(o[3])), near); print(f"  OSM {o[0]}{o[1]} {'part' if 'building:part' in o[2] else 'bld'} A={o[3].area:.0f} c={c[0]:.0f},{c[1]:.0f} {b[3]:.0f}x{b[4]:.0f}", {x: y for x, y in o[2].items() if x in ('height', 'min_height', 'building:levels', 'roof:shape', 'name:en', 'building:colour')})
