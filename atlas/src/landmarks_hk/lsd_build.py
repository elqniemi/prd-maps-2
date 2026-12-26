"""lsd_build.py [slug-regex] [--force]: landmark npz + texture pages + index entry from downloaded LandsD models (skips incomplete downloads)"""
import json, re, time, fcntl, glob
from kit import *
import official, sites, fetch3d, pyarrow.parquet as pq
OUT = A+'/data/models/'; IDX = OUT+'index_hk.json'; SRC = 'Lands Department HKSAR, 3D Visualisation Map (Individualised models), CSDI/data.gov.hk; footprints LandsD Building outline, OpenStreetMap'
PART = {'B343251611802063A0'}                              # server refuses four of its photo pages (HTTP 403)
ICON = {'B344541627001063A0', 'B345521825901063A0', 'B344751569101063A0', 'B082451282201063A0', 'B358761603301063A0', 'B368021805701063A0', 'B346021841701063A0', 'B346291850501063A0', 'B347441822901063A0', 'B350821573201063A0'}
_ov = _ld = None
def ov():
    global _ov
    if _ov is None:
        t = pq.read_table(D+'hkmo.parquet', columns=['id', 'rid', 'geom']); rid = t['rid'].to_pylist(); g = shapely.from_wkb(t['geom'].to_numpy(zero_copy_only=False)); xy = shapely.get_coordinates(g); g = shapely.make_valid(shapely.set_coordinates(g, np.stack(ll2xy(xy[:, 0], xy[:, 1]), 1)))
        _ov = dict(ids=t['id'].to_pylist(), rid={re.sub(r'@.*', '', r): i for i, r in enumerate(rid) if r}, g=g, tr=shapely.STRtree(g), a=shapely.area(g))
    return _ov
def ld():
    global _ld
    if _ld is None:
        _ld = {}
        for r in pickle.load(open(D+'landsd.pkl', 'rb')): _ld.setdefault((r[0] or '')[:10], []).append(r)
    return _ld
def outline(ids): return [shapely.make_valid(r[7]) for i in ids for r in ld().get(i[1:11], [])]
def replaces(osm, extra, frac=.6):
    """Overture ids: the OSM twins + every footprint lying >= frac inside the replaced outlines"""
    o = ov(); k = {o['rid'][q] for q in osm if q in o['rid']}; gs = [shapely.make_valid(geom(q)) for q in osm if geom(q).area < 60000 or 'building' in db()[(q[0], int(q[1:]))][2]]+list(extra)
    gs = [g for g in gs if g.area > 1]
    if gs:
        U = shapely.union_all(gs).buffer(1.5); shapely.prepare(U); c = o['tr'].query(U, 'intersects'); ia = shapely.area(shapely.intersection(o['g'][c], U)); k |= {int(i) for i, a in zip(c, ia) if a > frac*o['a'][i]}
    return [o['ids'][i] for i in sorted(k)]
def index_update(es, drop=()):
    with open(IDX+'.lock', 'w') as l:
        fcntl.flock(l, fcntl.LOCK_EX); J = {j['slug']: j for j in json.load(open(IDX))} if os.path.exists(IDX) else {}
        for e in es:
            if e['slug'].endswith(('_bridge', '_footbridge', '_cableway')): e['kind'] = 'bridge'
            if e['slug'] in J: e['id'] = J[e['slug']]['id']
            else: e['id'] = max([j['id'] for j in J.values()], default=1000)+1
            J[e['slug']] = e
        for d in drop: J.pop(d, None)
        json.dump([J[s] for s in sorted(J)], open(IDX+'.tmp', 'w'), ensure_ascii=False, indent=0); os.replace(IDX+'.tmp', IDX)
def skirt(d, OL, o, dep=4.):
    """plain foundation below the lowest vertex so that small terrain differences leave no gap"""
    if not OL: return d
    m = Mesh()
    for g in polys(shapely.union_all(OL).buffer(-.4).simplify(.4)):
        if g.area > 20:
            for r in [g.exterior]: q = ccw(np.array(r.coords)[:-1]-o); m.loft(q, -dep, q, .05, '#8f918d')
    if not m.F: return d
    v, f, c, k = m.clean(); n = len(v); N = len(f); return dict(v=np.r_[v, d['v']].astype('f4'), f=np.r_[f, d['f']+n].astype('u4'), c=np.r_[c, d['c']], m=np.r_[k, d['m']], uv=np.r_[np.zeros((N, 3, 2), 'f4'), d['uv']], ti=np.r_[np.full(N, -1, 'i2'), d['ti']])
def complete(sh, i, n):
    d = f'{fetch3d.R}ind/{sh}/{i}'; M = fetch3d.models('ind', sh)[i]
    if not os.path.isdir(d): return False
    miss = [m for m in M if not os.path.exists(f'{d}/{os.path.basename(m[0])}')]
    return not miss or ((n > 40e6 and i not in ICON or i in PART) and all(m[0].lower().endswith(('jpg', 'png')) for m in miss) and time.time()-max(os.path.getmtime(f) for f in glob.glob(d+'/*')) > 90)
def tidy():
    """raw downloads of finished landmarks can be fetched again: delete them"""
    import shutil; sel = json.load(open(fetch3d.R+'select.json'))
    for s, L in sel.items():
        if os.path.exists(OUT+s+'.npz') and time.time()-os.path.getmtime(OUT+s+'.npz') > 600:
            for sh, i, _ in L: shutil.rmtree(f'{fetch3d.R}ind/{sh}/{i}', ignore_errors=True)
def main():
    a = [x for x in sys.argv[1:] if x[0] != '-']; rx = re.compile(a[0] if a else '.'); sel = json.load(open(fetch3d.R+'select.json')); seen = {}; force = '--force' in sys.argv
    import hooks
    for R in sites.sites():
        s = R['slug']; L = [q for q in sel[s] if seen.setdefault(q[1], s) == s]
        if not L or not rx.search(s) or (os.path.exists(OUT+s+'.npz') and not force) or not all(complete(*q) for q in L): continue
        t = time.time(); ids = [q[1] for q in L]; OL = outline([i for i in ids if i[0] == 'B']); H = hooks.H.get(s, {})
        o = shapely.union_all(OL).centroid if OL else Point(*np.mean([gp(i) for i in ids], 0)); o = np.round([o.x, o.y], 2)
        try: d, z, te, S = official.convert(s, [f'{fetch3d.R}ind/{q[0]}/{q[1]}' for q in L if q[1] not in H.get('skip', ())], o, OUT, **H.get('kw', {}))
        except Exception as e: print('FAIL', s, type(e).__name__, e); continue
        if 'post' in H: d = H['post'](d, o, z)
        top = float(d['v'][:, 2].max()); d = skirt(d, OL, o); savez(OUT+s+'.npz', **d); lo, la = xy2ll(*o); rep = replaces(R['osm'], OL)
        e = dict(slug=s, id=0, zh=R['zh'], en=R['en'], lon=round(float(lo), 7), lat=round(float(la), 7), rot=0, height_m=R['h'], z0=round(float(z)-1.23, 2), mesh_top_m=round(top, 1), replaces=rep, q=0, sources=SRC, tex=len(S), relit=1, tris=len(d['f']), lsd=ids, bbox=[round(float(x), 1) for x in (*d['v'].min(0), *d['v'].max(0))]); index_update([e])
        print(f"{s:28s} tris {len(d['f']):7d} z0 {z:.1f} top {d['v'][:,2].max():.1f} (h {R['h']}) {te:.1f} tx/m {S} repl {len(rep)} {time.time()-t:.0f}s", flush=True); import night; night.run(f'^{s}$')
from select3d import pos as gp
if __name__ == '__main__': main(); '--tidy' in sys.argv and tidy()
