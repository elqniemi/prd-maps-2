"""tiles.py [SHEET ...] [--force]: Scope B sheets -> data/models/hk_tile_<sheet>.npz + pages + index entry (kind tile, z = HKPD, z0 = -1.23).
Buildings with a complete facade photo get it as texture; the others get true colours sampled from the photo head and procedural windows (m 6/7)."""
import gzip
import io, json, os, pickle, sys, time, shutil, tempfile
from select3d import pos
from kit import *
import official, gltf, lsd_build, fetch3d as F
from lsd_build import OUT, SRC, index_update, replaces, ld
def head_colours(jb, uv, f, A, n, frac):
    """wall and roof colour from a truncated photo; returns per-face colours (raw photo light)"""
    try: im = official.opn(jb); im.draft('RGB', (max(1, im.width//4), max(1, im.height//4))); im = np.asarray(im.convert('RGB'))
    except OSError: im = np.full((8, 8, 3), 150, 'u1')
    H, W = im.shape[:2]; r = im[:, ::max(1, W//512)]; ok = ~((abs(r.astype(int)-r[:, :1]).max((1, 2)) < 3) & (abs(r[:, 0].astype(int)-128).max(1) < 4)); Y = int(np.nonzero(ok)[0].max()) if ok.any() else 0
    wall = abs(n[:, 2]) < .5; q = uv[f]; c = np.zeros((len(f), 3)); have = np.zeros(len(f), bool)
    if Y > 2:
        s = np.einsum('bk,mkd->mbd', official.B7, np.clip(q, 0, 1)*[W-1, H-1]).astype(int); g = s[..., 1] < Y-2; px = im[np.minimum(s[..., 1], H-1), np.minimum(s[..., 0], W-1)].astype(float); g &= px.max(-1) > 8; w = g[..., None]; k = g.sum(1); have = k >= 3; c = (px*w).sum(1)/np.maximum(k, 1)[:, None]
        v = im[:Y].reshape(-1, 3).astype(float); v = v[v.max(1) > 12]; allc = np.median(v, 0) if len(v) else np.array([150, 150, 148.])
    else: allc = np.array([150, 150, 148.])
    def med(m):
        m = m & have
        if A[m].sum() < 2: return None
        i = np.nonzero(m)[0]; i = i[np.argsort(official.lum(c[i]))]; cs = np.cumsum(A[i]); i = i[(cs > .45*cs[-1]) & (cs < .92*cs[-1]+1e-9)] if len(i) > 4 else i; i = i if len(i) else np.nonzero(m)[0]; return np.average(c[i], axis=0, weights=A[i])
    w, r = med(wall), med(~wall); w = allc if w is None else w; r = (allc*.4+np.array([165, 163, 156])*.6) if r is None else r; o = np.where(wall[:, None], w, r); o[have & ~wall] = c[have & ~wall]*.6+r*.4; return o, w
def lift(c, n, w, glass):
    """sampled photo colours (dim, in shade) -> surface colours; windows are drawn on top by the renderer"""
    L = official.lum(np.maximum(c, 1)); wall = abs(n[:, 2]) < .5; T = np.where(wall, (.36+.42*L) if glass else (.47+.42*L), .50+.35*L); o = c*(T/np.maximum(L, .04))[:, None]; g = 255*T[:, None]; o = g+(o-g)*np.where(wall, .9, .7)[:, None]; q = abs(o-g).max(1)/g[:, 0]; k = np.where(q > .12, .12+.16*np.tanh((q-.12)/.16), q)/np.maximum(q, 1e-6); return np.clip(g+(o-g)*k[:, None], 20, 238)   # a sign at the photo edge must not colour a tower
CM = []
def boost(i):
    """texture density for the skyline cameras: pixels per metre of an 8K view at the building's distance, 3 to 8 texels per metre (relative to 3)"""
    if not CM:
        V = '/home/user/prd-atlas/src/views/'; D = json.load(open(V+'default.json')); CM.append(json.load(open(F.R+'visible.json')))
        for n in ('hk_tst_promenade', 'hk_peak', 'hk_west_kowloon'): c = dict(D, **json.load(open(f'{V}cams/{n}.json'))); CM.append((n, ll2xy(c['lon'], c['lat']), 3840/np.tan(np.radians(c['hfov']/2))))
    q = pos(i); s = CM[0].get(i, {}); return float(np.clip(max([f/max(np.hypot(q[0]-C[0], q[1]-C[1]), 50) for n, C, f in CM[1:] if s.get(n, 0) > 1500]+[3.]), 3, 16 if official.EXACT else 8)/3)     # view sheets: up to 16, for the houses in front
def rawpack(f):
    b = open(f, 'rb').read(); return gzip.decompress(b) if b[:2] == b'\x1f\x8b' else b
def parts(sh):
    pk = pickle.loads(rawpack(f'{F.R}pack/{sh}.pkl')); P = []; ids = []; T = tempfile.mkdtemp(dir='/tmp/prd/lhk'); st = [0, 0]; ph_ = set()
    pr = json.load(open(F.R+'prio.json')).get(sh, {})
    lm = {q[1][1:11] for L_ in json.load(open(F.R+'select.json')).values() for q in L_}
    pk = {i: d for i, d in pk.items() if i[1:11] not in lm}      # footbridges that belong to a landmark model
    for g, (i, d) in enumerate(pk.items()):
        try:
            t = f'{T}/{g}'; os.makedirs(t)
            for e in ('.gltf', '.bin'):
                for n, b, _ in d.get(e, []): open(f'{t}/{n}', 'wb').write(b)
            J = {n: (b, len(b) >= s) for n, b, s in d.get('.jpg', [])}; ph = f'{F.R}photo/{sh}/{i}'; J.update({n: (open(f'{ph}/{n}', 'rb').read(), True) for n in os.listdir(ph) if n.endswith('.jpg')} if os.path.exists(ph+'/ok') else {}); Q = gltf.compact(gltf.read(t))
        except Exception as x: print('bad', sh, i, type(x).__name__, x); shutil.rmtree(t, ignore_errors=True); continue
        shutil.rmtree(t); ids.append(i); fb = min(J) if J else None
        for p in Q:
            p['v'] = gltf.toprd(p['v']); p['grp'] = g; p['uv'] = None if p['uv'] is None else np.nan_to_num(p['uv'], nan=0., posinf=1., neginf=0.); f = p['f']; v = p['v']; e = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); A = np.linalg.norm(e, axis=1)/2; n = e/np.maximum(2*A[:, None], 1e-9); im = os.path.basename(p['img']) if p['img'] else None; p['src'] = None
            if i[0] == 'I':
                top = n[:, 2] > .6; k = i[11:13]; c = np.tile([176., 178, 174], (len(f), 1)); c[top] = [128, 129, 129] if k in ('02', '07') else [186, 188, 184]; p['cf'] = c; p['mf'] = np.zeros(len(f), 'u1'); p['infra'] = 1; P.append(p); continue
            if im in J and J[im][1]:
                try: official.opn(J[im][0]).size
                except OSError: J[im] = (J[im][0], False)
            if im in J and J[im][1] and p['uv'] is not None: p['src'] = J[im][0]; p['imk'] = f'{i}/{im}'; p['boost'] = boost(i); st[0] += A.sum(); ph_.add(i); P.append(p); continue
            if im and not im.lower().endswith('.jpg') and im not in J: c = np.tile([170., 172, 170], (len(f), 1)); w = c[0]
            elif J and p['uv'] is not None and (im in J or im is None): c, w = head_colours(J[im or fb][0], p['uv'], f, A, n, 1)
            elif J: c, w = head_colours(J[fb][0], np.full((len(v), 2), 2.), f, A, n, 1)
            else: c = np.tile([170., 170, 165], (len(f), 1)); w = c[0]
            h = pr.get(i, [1, 30])[1]; glass = w[2] >= w[0]-2 and official.lum(w) < .5 and h > 45; c = lift(c, n, w, glass); mt = np.zeros(len(f), 'u1'); mt[abs(n[:, 2]) < .3] = 7 if glass else 6; mt = mt*0 if official.EXACT and J and im and im.lower().endswith('.png') else mt;     # railings and louvres of photographed buildings (transparent pictures): no windows
            p['cf'] = c; p['mf'] = mt; st[1] += A.sum(); P.append(p)
    shutil.rmtree(T, ignore_errors=True); return P, ids, st, ph_
RV = [None]
def ll_box(sh):
    b = shapely.from_geojson(json.dumps(F.index('ind')[sh]['geometry'])).bounds; a, c = ll2xy(b[0], b[1]), ll2xy(b[2], b[3]); return a[0], a[1], c[0], c[1]
def viaduct(P, box):
    """share of the elevated railway in this sheet whose deck exists in the official infrastructure meshes"""
    if RV[0] is None:
        D = '/home/user/prd-atlas/data/derived/'; a = np.load(D+'rail_phys.npy'); t = np.load(D+'rail_phys_attr.npy')[:, 0]; RV[0] = a[((t == 2) | (t == 4)) & np.isfinite(a[:, 2])][:, :3]
    q = RV[0]; q = q[(q[:, 0] > box[0]) & (q[:, 0] < box[2]) & (q[:, 1] > box[1]) & (q[:, 1] < box[3])]
    if len(q) < 3: return False, 0.
    T = [p['v'][p['f']] for p in P if p.get('infra')]
    if not T: return False, 0.
    T = np.concatenate(T); T = T[abs(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])[:, 2]) > .4]; tr = shapely.STRtree(shapely.polygons(T[:, :, :2])); i, j = tr.query(shapely.points(q[:, :2]), predicate='within'); z = T[j].mean(1)[:, 2]-1.23; ok = np.unique(i[abs(z-q[i, 2]) < 4]); return len(ok) > .5*len(q), len(ok)/len(q)
def build(sh):
    slug = 'hk_tile_'+sh.lower().replace('-', '_'); t0 = time.time(); P, ids, st, ph_ = parts(sh)
    if not P: return
    vd = viaduct(P, ll_box(sh))
    xy = np.concatenate([p['v'][:, :2] for p in P]); o = np.round((xy.min(0)+xy.max(0))/2, 1); d, z, te, S = official.convert(slug, None, o, OUT, tmax=3., tmin=1.6, z0=0., parts=P, quality=86, maxpages=4, flat=.55, fsig=9.)
    bz = {}
    for p in P: bz[p['grp']] = min(bz.get(p['grp'], 1e9), p['v'][p['f']][..., 2].min())
    m = Mesh(); OL = []                                          # foundations
    for g, i in enumerate(ids):
        if i[0] != 'B' or g not in bz: continue
        for r in ld().get(i[1:11], []):
            q = shapely.make_valid(r[7]); OL.append(q)
            for k in polys(q.buffer(-.3).simplify(.4)):
                if k.area > 15: k = ccw(np.array(k.exterior.coords)[:-1]-o); m.loft(k, bz[g]-4, k, bz[g]+.05, '#8f918d')
    if m.F: v, f, c, k = m.clean(); n, N = len(v), len(f); d = dict(v=np.r_[v, d['v']].astype('f4'), f=np.r_[f, d['f']+n].astype('u4'), c=np.r_[c, d['c']], m=np.r_[k, d['m']], uv=np.r_[np.zeros((N, 3, 2), 'f4'), d['uv']], ti=np.r_[np.full(N, -1, 'i2'), d['ti']])
    savez(OUT+slug+'.npz', **d); lo, la = xy2ll(*o); rep = replaces([], OL); nb_ = sum(i[0] == 'B' for i in ids)
    index_update([dict(slug=slug, id=0, kind='tile', zh='', en='', lon=round(float(lo), 7), lat=round(float(la), 7), rot=0, height_m=round(float(d['v'][:, 2].max()), 1), z0=-1.23, replaces=rep, q=0, sources=SRC, tex=len(S), tris=len(d['f']), n_buildings=nb_, rail_viaduct=bool(vd[0]), rail_viaduct_share=round(vd[1], 2), facade=dict(photo=sorted(ph_), sampled=sorted(i for i in ids if i[0] == 'B' and i not in ph_)), bbox=[round(float(x), 1) for x in (*d['v'].min(0), *d['v'].max(0))])])
    print(f"{slug} bld {nb_} infra {len(ids)-nb_} rail viaduct {vd[1]:.2f} tris {len(d['f'])} pages {len(S)} {te:.1f} tx/m photo {100*st[0]/max(sum(st), 1):.0f}% of area, repl {len(rep)} {(os.path.getsize(OUT+slug+'.npz')+sum(os.path.getsize(f'{OUT}{slug}_t{i}.jpg') for i in range(len(S))))/1e6:.0f} MB {time.time()-t0:.0f}s", flush=True)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x[0] != '-']; L = a or [f[:-4] for f in sorted(os.listdir(F.R+'pack')) if f.endswith('.pkl')]
    if not a: r_ = {k: i for i, k in enumerate(json.load(open(F.R+'order_b.json'))['order'])}; L.sort(key=lambda s: r_.get(s, 99))
    for s in L:
        o = OUT+'hk_tile_'+s.lower().replace('-', '_')+'.npz'; ph = f'{F.R}photo/{s}'; new = sum(os.path.exists(o) and os.path.getmtime(f'{ph}/{q}/ok') > os.path.getmtime(o) for q in os.listdir(ph) if os.path.exists(f'{ph}/{q}/ok')) if os.path.isdir(ph) else 0
        if '--force' in sys.argv or not os.path.exists(o) or new >= (1 if '--final' in sys.argv else 40):
            try: build(s)
            except Exception as e: import traceback; print('FAIL', s, traceback.format_exc(limit=-3)[-600:], flush=True)
