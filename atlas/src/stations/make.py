"""Station products from one generator.
make.py [--set hk|osm] [--only slug,slug] [--stage json,map,plate,night,layout] [--width 6000] [--spp 4] [--gspp 4] [--threads 2] [--heading H --stretch E --cap 60] [--skip-existing]
json   data/stations/<slug>.json            storeys, rooms, tracks, platforms, exits, connectors with elevations and quality flags
map    data/stations/mesh/<slug>.npz + _cut.json   in-map cut-away for the atlas camera (12/55), true position and scale
plate  out/stations/raw/<slug>.webp (render with alpha) + data/stations/plate/<slug>.pkl, then out/stations/<slug>.png and .pdf
night  the same scene lit by its own light sources: out/stations/<slug>_night.png and .pdf
layout only repeats the typography from the stored render"""
import argparse, json, os, sys, time, pickle, numpy as np
A = "/home/user/prd-atlas"; sys.path[:0] = [__file__.rsplit('/', 1)[0], A+'/src/common']
from mesh import *; import build as Bd, view as vw, scene, plate
from build import lcol
OUT, REN = os.environ.get('STN_DATA', A+'/data/stations/'), A+'/out/stations/'
def rnd(c, n=2): return [[round(float(v), n) for v in p] for p in c]
def pj(g): return [[rnd(r.coords) for r in [p.exterior, *p.interiors]] for p in polys(g)]
def semantic(S, zg):
    d = {k: S[k] for k in ('slug', 'zh', 'en', 'lon', 'lat', 'ox', 'oy', 'lines', 'q', 'source')}; d['colors'] = {l: lcol(l, S) for l in S['lines']}; d['ground_z'] = round(zg, 2); d['depth_m'] = round(max(0., zg-min(l['z'] for l in S['levels'])), 1); d['zq'] = S.get('zq', 0); d['class'] = S.get('cls') or ('official survey' if S['q'] == 0 else 'platforms, exits and storey order mapped, heights by rule'); d['z_from'] = S.get('z_from', 'survey')
    d['coords'] = 'local metres, x E, y N from (ox,oy) PRDTM; z metres above mean sea level'; L = d['levels'] = []
    for l in S['levels']:
        q = dict(ordinal=l['ord'], short=l['short'], zh=l['zh'], en=l['en'], z=round(l['z'], 2), underground=bool(l.get('under')), outline=pj(l['poly']))
        if 'z_hkpd' in l: q['z_hkpd'] = l['z_hkpd']
        if l.get('derived'): q.update(z_indoor_map=l['z_map'], q=l['qz'], z_source=l['derived'])
        q['units'] = [dict(k=u['k'], paid=bool(u['paid']), **({'name': u['occ'] or u['name']} if (u.get('occ') or u.get('name')) else {}), **({'q': 2} if u.get('q') == 2 else {}), poly=pj(u['g'])) for u in l['units']]
        q['platforms'] = [dict(no=e['no'], line=e['line'], dest_zh=e['zh'], dest_en=e['en'], length=round(e['g'].length, 1), n_doors=len(e['doors']), edge=rnd(e['g'].coords), **({'track': rnd(e['track'].simplify(.05).coords), 'track_heading': round(float(np.degrees(np.arctan2(*(np.array(e['track'].coords[-1])-np.array(e['track'].coords[0]))[:2]))) % 360, 1)} if 'track' in e else {}), **({'train': e['train']} if 'train' in e else {})) for e in l['edges']]
        q['exits'] = [dict(no=x['no'], xy=rnd([x['xy']])[0]) for x in l['exits']]; q['shops'] = [dict(zh=x['zh'], en=x['en'], c=x['c'], xy=rnd([x['xy']])[0]) for x in l['shops']]; L.append(q)
    d['connectors'] = [dict(k=c['k'], p=rnd([c['p'][0], c['p'][-1]]), w=round(c['w'], 2), **({'q': c['q']} if c.get('q') else {})) for c in S['conn']]+[dict(k='lift', xy=rnd([g['xy']])[0], z=[round(float(z), 2) for z in g['z']], **({'q': g['q']} if g.get('q') else {})) for g in S['lifts']]
    if S.get('rule'): d['by_rule_parts'] = S['rule']
    return d
HEROES = 'admiralty,hong-kong,central,tsim-sha-tsui,east-tsim-sha-tsui,kowloon-tong,mong-kok,prince-edward,yau-ma-tei,mei-foo,nam-cheong,lai-king,diamond-hill,ho-man-tin,quarry-bay,north-point,yau-tong,tiu-keng-leng,exhibition-centre,hung-hom,kowloon,tsing-yi,sunny-bay,tai-wai,wan-chai,causeway-bay,hku'.split(',')
CAPS = {'canton-tower': 620.}                                           # height up to which buildings stand whole, where the general 60 m would cut the subject of the plate
VIEWS = {}                                                              # slug: (heading, stretch) where the automatic azimuth is not the best one
def store(p, f): t = p.rsplit('.', 1); q = f'{t[0]}.{os.getpid()}.{t[1]}'; f(q); os.replace(q, p)
def to_webp(im, p):
    for m in (0, 2, 4):                                                # the fast modes have a size limit for very detailed pictures
        try: return store(p, lambda q: im.save(q, quality=95, method=m))
        except ValueError: pass
    raise ValueError('webp')
def geometry(S, M, V, I):
    import audit
    try: return audit.faults(audit.run(S, M, V, I))
    except Exception as e: return [['test failed', repr(e)[:200]]], []
def make(build, slug, ctx, a):
    t = time.time(); st = a.stage.split(','); [os.makedirs(d, exist_ok=True) for d in (OUT, REN+'raw', OUT+'plate')]; pk = OUT+f'plate/{slug}.pkl'; msg = []; img = {}; tk = [time.process_time()]; tick = lambda n: (tk.append(time.process_time()), msg.append(f'{n} {tk[-1]-tk[-2]:.1f}'))
    if 'map' in st: S = build(); n, _ = scene.write_map(S, OUT+'mesh/'); msg.append(f'map {n} tris')
    if 'json' in st or 'plate' in st or 'night' in st:
        S = build(); h, phi, E = vw.auto_view(S); h, E = VIEWS.get(slug, (h, E)); h = scene.side(S, h, phi); h = a.heading if a.heading is not None else h; E = a.stretch or E; M, V, I = scene.plate(S, h, phi, E, ctx, cap=CAPS.get(slug, a.cap)); d = semantic(S, I['zref']); d['view'] = dict(heading=h, phi=phi, stretch=E); msg.append(f'H{h} E{E} {len(M.f) and sum(map(len, M.f))} tris')
        store(OUT+slug+'.json', lambda q: json.dump(d, open(q, 'w'), ensure_ascii=False, separators=(',', ':'))); S['audit'] = geometry(S, M, V, I); S_bld = I.pop('bld', None); tick('scene')
        for night in [n for n, s in ((False, 'plate'), (True, 'night')) if s in st]:
            if night: import led; msg.append(f'led {led.add(M, S, S_bld)}')
            x = '_night' if night else ''; R, img[x] = vw.render(M, V, a.width, sun=(vw.sun_az(S, h), 44), spp=a.spp, gspp=a.gspp*(2 if night else 1), threads=a.threads, night=night, margin=.004, div=3 if a.width >= 5000 else 2); to_webp(img[x], REN+f'raw/{slug}{x}.webp'); S.pop('_phys', None); tick('render files')
            store(pk, lambda q: pickle.dump(dict(S=S, V=(h, phi, E), R=R, I=I), open(q, 'wb')))
    if set(st) & {'plate', 'night', 'layout'}:
        c = pickle.load(open(pk, 'rb')); V = vw.View(*c['V'])
        for x in ('', '_night'):
            if not os.path.exists(REN+f'raw/{slug}{x}.webp') or ('layout' not in st and (x == '_night') != ('night' in st) and not ('plate' in st and x == '')): continue
            store(REN+slug+x+'.pdf', lambda q: plate.compose(c['S'], V, c['R'], c['I'], img.get(x) or REN+f'raw/{slug}{x}.webp', q, dark=bool(x), reg='HK' if c['S'].get('op') == 'mtr' or c['S'].get('reg') == 'HK' else 'SC', png=REN+slug+x+'.png'))
    if len(tk) > 1: tick('page'); import text3d, resource; text3d.keep(); u = resource.getrusage(resource.RUSAGE_CHILDREN); msg.append(f'tracer {u.ru_utime+u.ru_stime:.1f} (cpu s)')
    print(slug, *msg, f'{time.time()-t:.0f}s', flush=True)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--set', default='hk'); ap.add_argument('--only'); ap.add_argument('--stage', default='json,map,plate'); ap.add_argument('--width', type=int, default=6000); ap.add_argument('--hero-width', type=int); ap.add_argument('--spp', type=int, default=4); ap.add_argument('--gspp', type=int, default=4); ap.add_argument('--threads', type=int, default=2); ap.add_argument('--heading', type=float); ap.add_argument('--stretch', type=float); ap.add_argument('--cap', type=float, default=60.); ap.add_argument('--skip-existing', action='store_true'); a = ap.parse_args()
    if a.set == 'hk':
        import hk_official as hk; items = [(hk.slug(f['properties']['venue_name_en']), (lambda v=v: hk.build(v))) for v, f in hk.venues().items()]; ctx = A+'/data/raw/stations/ctx_hk.pkl'
    elif a.set == 'more':                                              # map cut-aways by rule, no plates
        import rule_station as rs; items = [(k, f) for k, f, _ in rs.more()[0]]; ctx = None; a.stage = 'map'
    elif a.set == 'extra':                                             # Macao light rail and Zhuhai airport intercity, map only
        import rule_station as rs; items = rs.extra()[0]; ctx = None; a.stage = 'map'
    elif a.set == 'rule':
        import rule_station as rs; items = list(rs.items()); ctx = A+'/data/raw/stations/ctx_osm.pkl'
    else:
        import osm_station as os_; items = os_.items(); ctx = A+'/data/raw/stations/ctx_osm.pkl'
    if a.only: w = a.only.split(','); items = sorted([i for i in items if i[0] in w], key=lambda i: w.index(i[0]))
    else: items.sort(key=lambda i: (HEROES.index(i[0]) if i[0] in HEROES else 99, i[0]))
    w0 = a.width
    for s, f in items:
        if a.skip_existing and (os.path.exists(REN+s+'.pdf') if 'plate' in a.stage else os.path.exists(OUT+f'mesh/{s}_cut.json') if 'map' in a.stage else False): continue
        a.width = a.hero_width if a.hero_width and s in HEROES else w0
        try: make(f, s, ctx, a)
        except Exception as e: import traceback; print('FAIL', s, repr(e), flush=True); traceback.print_exc()
if __name__ == '__main__': main()
