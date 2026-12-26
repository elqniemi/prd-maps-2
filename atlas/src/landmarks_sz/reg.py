"""Registry + context. A model function gets (m: kit.M, c: Ctx) and builds in local metres around the anchor footprint centroid."""
import json, os, sys, time, numpy as np, shapely
from shapely.geometry import Polygon, Point
import geo, kit, night
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/common'); import nightdoc   # night light described in sources, shared with landmarks_gz
A = geo.A; MODELS = {}
NOEQ = {'sz_seaworld_cac', 'sz_dafen', 'sz_qianhai_museum', 'sz_art_museum_new', 'sz_guomao', 'sz_link_east_island', 'sz_convention_center', 'sz_library_concert', 'sz_childrens_palace', 'sz_airport_atc', 'sz_wutong_tower', 'sz_baoan_culture', 'dg_basketball', 'dg_yulan'}   # clean roofs are the design
NOLOB = {'sz_kk100', 'sz_cr_tower', 'sz_bay_glory', 'sz_wow_eiffel', 'sz_wutong_tower', 'sz_airport_atc', 'sz_yantian_cranes', 'sz_shekou_cranes', 'sz_dachan_cranes', 'dg_shiziyang', 'sz_civic_center'}
def reg(slug, zh, en, anchor, h, q=1, src=(), hs='OSM', note='', rate=3, also=(), order=None, zref='ground'):
    def d(fn): MODELS[slug] = dict(slug=slug, zh=zh, en=en, anchor=anchor, h=h, q=q, src=list(src), hs=hs, note=note, rate=rate, also=list(also), fn=fn, zref=zref); return fn
    return d
class Ctx:
    def __init__(s, anchor):
        s.used = {}
        if isinstance(anchor, str): b = geo.byid(anchor); c = b['g'].centroid; s.x0, s.y0 = c.x, c.y; s.main = s._l(b)
        else: s.x0, s.y0 = map(float, geo.ll2xy(*anchor)); s.main = None
        s.lon, s.lat = map(float, geo.xy2ll(s.x0, s.y0)); s._near = None
    def _l(s, b): b = dict(b); b['g'] = shapely.affinity.translate(b['g'], -s.x0, -s.y0); s.used[b['id']] = b; return b
    def fp(s, pre):
        """local footprint polygon by id prefix; registers it as replaced"""
        for i, b in s.used.items():
            if i.startswith(pre): return b['g']
        return s._l(geo.byid(pre, s.lon, s.lat))['g']
    def ring(s, pre): return kit.ring_of(s.fp(pre) if isinstance(pre, str) else pre)
    def parts(s, pre=None):
        i = next(k for k in s.used if k.startswith(pre)) if pre else s.main['id']; o = geo.parts(i)
        for p in o: p['g'] = shapely.affinity.translate(p['g'], -s.x0, -s.y0)
        return sorted(o, key=lambda p: -(p['h'] or 0))
    def near(s, r=250):
        o = geo.around(s.lon, s.lat, r)
        for b in o: b['g'] = shapely.affinity.translate(b['g'], -s.x0, -s.y0)
        return o
def build(slug, save=True):
    e = MODELS[slug]; t = time.time(); c = Ctx(e['anchor']() if callable(e['anchor']) else e['anchor']); m = kit.M(seed=len(slug)*7+ord(slug[-1])); e['fn'](m, c)
    if e['h'] >= 90 and e['zref'] == 'ground' and not getattr(m, 'street', 0) and slug not in NOLOB:
        import tw
        for p in m.slice(): (m.lobby(p, 8.4) if p.area < 4200 and e['h'] > 100 else tw.shop(m, kit.ring_of(p)))
    if e['zref'] == 'ground' and slug[:5] not in ('sz_t_', 'dg_ox', 'dg_ke') and slug not in NOEQ: m.equip(cap=e['h'])
    e['h'] = getattr(e['fn'], 'h', e['h']); night.geom(m, slug, e['h'], sum(map(ord, slug))*7919 % 100003); v, f, col, k = m.arrays(); em = nightdoc.faces(slug, v, f, col, k, night.faces(slug, v, f, col, k, m.earr))
    if e['q'] == 2 and not slug.startswith('sz_t_'): e['h'] = round(max(e['h'], float(v[:, 2].max())), 1)      # estimated heights follow the mesh
    # footprints covered by the model but not declared -> replaced when > 60 % under it
    for a in e['also']: c.fp(a)
    # ground coverage: union of near-horizontal triangle projections (upward faces)
    n = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); up = n[:, 2] > .15*np.linalg.norm(n, axis=1); tr = v[f[up]][:, :, :2]; ext = float(np.abs(v[:, :2]).max()); auto = []
    if not e.get('noauto') and len(tr) and ext < 900:
        tree = shapely.STRtree([Polygon(t) for t in tr])
        for b in c.near(ext+60):
            if b['id'] in c.used or b['g'].area < 4: continue
            g = b['g'] if b['g'].is_valid else b['g'].buffer(0); x0, y0, x1, y1 = g.bounds; st = max((x1-x0), (y1-y0))/14
            X, Y = np.meshgrid(np.arange(x0+st/2, x1, st), np.arange(y0+st/2, y1, st)); P = shapely.points(X.ravel(), Y.ravel()); P = P[shapely.contains(g, P)]
            if not len(P): continue
            hit = len(np.unique(tree.query(P, predicate='intersects')[0]))/len(P)
            if hit > .55: auto.append(b['id'])
            elif hit > .12: print(f"   ! {slug}: overlaps {b['id'][:8]} {b['n'] or ''} {hit:.0%} (h={b['h']},fl={b['fl']})")
    rep = list(c.used)+auto
    if save:
        os.makedirs(A+'/data/models', exist_ok=True); np.savez_compressed(f"{A}/data/models/{slug}.npz", v=v.astype('f4'), f=f.astype('u4'), c=col, m=k, **({'e': em.astype('f2')} if em.any() else {})); ent = dict(slug=slug, id=0, zh=e['zh'], en=e['en'], lon=round(c.lon, 7), lat=round(c.lat, 7), rot=0, height_m=e['h'], replaces=rep, q=e['q'], sources=e['src'] or ['OSM via Overture 2026-12-16'], height_source=e['hs'], note=e['note'], zref=e['zref'], rating=e['rate'], tris=len(f), top_m=round(float(v[:, 2].max()), 1), **({'night': dict(mode='static', palette='white 3000-6500 K' if not slug in ('sz_bay_glory', 'dg_basketball', 'sz_civic_center') else 'white + own colours', description='facade lighting, weekday evening', sources=['sz.gov.cn (Futian light programme, 43 linked buildings)'] if slug[3:] in night.AXIS or slug in ('sz_pingan', 'sz_civic_center') else [], q=2)} if em.any() else {})); ent.update({'night': nightdoc.note(slug)} if slug in nightdoc.R else {})
        import fcntl; lk = open(geo.C+'/index.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
        p = A+'/data/models/index_sz.json'; ix = {x['slug']: x for x in (json.load(open(p)) if os.path.exists(p) else [])}; ix[slug] = ent; L = [ix[k] for k in sorted(ix)]
        for i, x in enumerate(L): x['id'] = 2000+i
        json.dump(L, open(p+'.tmp', 'w'), ensure_ascii=False, indent=0); os.replace(p+'.tmp', p); lk.close()
    print(f"{slug}: {len(f)} tri, top {v[:, 2].max():.1f}/{e['h']}, replaces {len(rep)}, {time.time()-t:.1f}s"); return v, f, col, k
