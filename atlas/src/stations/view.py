"""camera, scene file, path tracer call, tone mapping"""
import numpy as np, subprocess, os, struct
TMP = os.environ.get('STN_TMP', '/tmp/prd/stn'); EXE = os.environ.get('STNRT', TMP+'/target2/release/stnrt')
def lin(c): c = np.asarray(c, float)/255; return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
class View:
    """same convention as common/proj.py: heading clockwise from N = page-up direction, phi = elevation of the camera; E stretches storeys"""
    def __init__(s, h, phi, E=1.):
        s.h, s.phi, s.E = h, phi, E; a, p = np.radians(h), np.radians(phi); s.r = np.array([np.cos(a), -np.sin(a), 0]); s.fh = np.array([np.sin(a), np.cos(a), 0]); s.f = s.fh*np.cos(p)+np.array([0, 0, -np.sin(p)]); s.u = np.cross(s.r, s.f)
    def world(s, v): v = np.asarray(v, float); return np.c_[v[:, :2], v[:, 2]*s.E+v[:, 3]]
    def uv(s, p): p = np.asarray(p, float); return np.stack([p@s.r, p@s.u], -1)
DAY = dict(sun=np.array([1., .93, .82])*1.55, st=np.array([.62, .74, .95])*.75, sh=np.array([.98, .95, .92])*.62, amb=.14, ex=.80, line=.55)
NIGHT = dict(sun=np.array([.55, .70, 1.])*.030, st=np.array([.30, .42, .72])*.085, sh=np.array([.62, .60, .66])*.075, amb=.004, ex=1.05, line=.40)
def sun_az(S, h): return 232 if S.get('reg') != 'SC' or abs((232-h-180+180) % 360-180) < 125 else 108      # afternoon sun; morning sun where the picture would lie against the light
def render(M, V, width, out=None, spp=4, gspp=4, bounces=2, margin=.02, sun=(232, 44), bounds=None, threads=2, div=2, night=False, name=None):
    """path traced view; returns the page mapping and the picture (RGBA; also written to out). spp: visibility, direct light and edges at full size, gspp: first round of indirect samples at 1/div size (noisy places get more)"""
    from PIL import Image
    name = name or f't{os.getpid()}'; d = M.get() if hasattr(M, 'get') and not isinstance(M, dict) else M; w = V.world(d['v']); q = V.uv(w); use = np.zeros(len(w), bool); vis = d['f'][(d['fl'] & 1) == 0].ravel(); use[vis] = True; use &= d['a'] > .02; Lg = NIGHT if night else DAY
    lo, hi = (q[use].min(0), q[use].max(0)) if bounds is None else (np.array(bounds[:2]), np.array(bounds[2:])); s = hi-lo; lo, hi = lo-s.max()*margin, hi+s.max()*margin; px = (hi[0]-lo[0])/width; H = int(np.ceil((hi[1]-lo[1])/px))
    e = np.radians(sun[1]); sd = np.array([np.sin(np.radians(sun[0]))*np.cos(e), np.cos(np.radians(sun[0]))*np.cos(e), np.sin(e)])
    g = np.r_[px, lo[0], hi[1], V.r, V.u, V.f, sd, Lg['sun'], Lg['st'], Lg['sh'], .030, Lg['line'], getattr(M, 'ang', 0.), Lg['amb'], div, float(night)].astype('<f4'); assert len(g) == 30, len(g)
    f = f"{TMP}/{name}.scn"; r = f"{TMP}/{name}.rgba"; nf = len(d['f']); c0 = np.round(np.r_[w.mean(0)[:2], 0]); w2 = w-c0; du = V.uv(c0[None])[0]; g[1] -= du[0]; g[2] -= du[1]             # recentred for float precision
    mt_ = d['m'].copy(); rm_ = [k for k in getattr(M, 'rooms', []) if len(k)]
    if night and rm_: mt_[np.concatenate(rm_)] = 12                      # GLAZE: offices behind the glass of modelled towers
    with open(f, 'wb') as F:
        F.write(b'SCN2'+struct.pack('<7I', width, H, spp, gspp, bounces, len(w), nf)); F.write(g.tobytes()); F.write(w2.astype('<f4').tobytes()); F.write(d['a'].astype('<f4').tobytes()); F.write(d['f'].astype('<u4').tobytes()); F.write(lin(np.clip(d['c'], 0, 255)).astype('<f4').tobytes()); F.write(d['e'].astype('<f4').tobytes()); F.write(d['o'].astype('<u4').tobytes()); F.write(mt_.tobytes()); F.write(d['fl'].tobytes()); F.write(d['nt'].astype('<f4').tobytes()); T = getattr(M, 'terr', None)
        if T is not None: Z = T.Z*V.E; gy, gx = np.gradient(Z, T.c); F.write(struct.pack('<2I3f', T.nx, T.ny, T.x0-c0[0], T.y0-c0[1], T.c)); F.write(np.stack([gx, gy], -1).astype('<f4').tobytes()); Lm = np.array(getattr(M, 'lamps', []), float).reshape(-1, 7); F.write(struct.pack('<I', len(Lm))); F.write(np.c_[V.world(Lm[:, :4])-c0, Lm[:, 4:]].astype('<f4').tobytes()); textures(F, getattr(M, 'tex', []), w2, d['f']); W_ = getattr(M, 'wd', []); k_ = np.concatenate([a for a, _ in W_]) if W_ else np.zeros(0, int); a_ = np.concatenate([b for _, b in W_]) if W_ else np.zeros(0); o_ = np.zeros(len(k_), dtype=[('f', '<u4'), ('x', '<f4'), ('y', '<f4')]); o_['f'], o_['x'], o_['y'] = k_, np.cos(a_), np.sin(a_); F.write(struct.pack('<I', len(k_))); F.write(o_.tobytes())
    try: subprocess.run([*([] if os.nice(0) >= 10 else ['nice', '-n', '10']), EXE, f, r, str(threads), str(Lg['ex'])], check=True, stderr=None if os.environ.get('STN_TIMES') else subprocess.DEVNULL); im = Image.frombuffer('RGBA', (width, H), np.fromfile(r, np.uint8), 'raw', 'RGBA', 0, 1)
    finally: [os.path.exists(x) and os.remove(x) for x in (f, r)]
    if out: im.save(out, compress_level=3)
    return dict(px=px, u0=float(lo[0]), v0=float(hi[1]), w=width, h=H), im
def textures(F, T, w, f, budget=220e6):
    """facade photographs of the official building models: pages, then page and affine uv map of every textured face. T: [(first face, page file, uv (n,3,2))]"""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; pg = sorted({p for _, p, _ in T}); im = [Image.open(p).convert('RGB') for p in pg]; k = min(1., np.sqrt(budget/max(sum(i.width*i.height*3 for i in im), 1))); F.write(struct.pack('<I', len(pg)))
    for i in im: i = i if k == 1. else i.resize((max(1, int(i.width*k)), max(1, int(i.height*k))), Image.LANCZOS); F.write(struct.pack('<2I', i.width, i.height)); F.write(np.asarray(i).tobytes())
    n = sum(len(u) for _, _, u in T); F.write(struct.pack('<I', n))
    for a, p, uv in T:
        t = w[f[a:a+len(uv)]]; e1, e2 = t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]; uv = np.asarray(uv, float); u1, u2 = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]; A_, B_, C_ = (e1*e1).sum(1), (e1*e2).sum(1), (e2*e2).sum(1); D_ = np.maximum(A_*C_-B_*B_, 1e-12); o = np.zeros(len(uv), dtype=[('f', '<u4'), ('p', '<u4'), ('a', '<f4', 8)]); o['f'] = np.arange(a, a+len(uv)); o['p'] = pg.index(p)
        for j in (0, 1): g = e1*((C_*u1[:, j]-B_*u2[:, j])/D_)[:, None]+e2*((A_*u2[:, j]-B_*u1[:, j])/D_)[:, None]; o['a'][:, 4*j:4*j+3] = g; o['a'][:, 4*j+3] = uv[:, 0, j]-(g*t[:, 0]).sum(1)
        F.write(o.tobytes())
def tone(x, ex=.80):
    x = x*ex; x = np.where(x < .7, x, .7+.3*(1-np.exp(-(x-.7)/.3))); return np.where(x <= .0031308, x*12.92, 1.055*np.clip(x, 0, 1)**(1/2.4)-.055)
def save(im, out, ex=.80):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; H, W = im.shape[:2]; o = np.empty((H, W, 4), np.uint8)
    for y in range(0, H, 512): q = np.asarray(im[y:y+512]); a = np.clip(q[..., 3:], 0, 1); rgb = np.divide(q[..., :3], a, out=np.zeros_like(q[..., :3]), where=a > 1e-4); o[y:y+512] = (np.dstack([tone(rgb, ex), a])*255+.5).astype(np.uint8)
    Image.fromarray(o, 'RGBA').save(out, compress_level=4)
def auto_view(S, phi=35.):
    """plate azimuth: platforms run across the picture at about 24 degrees, crossing lines stay readable; stretch that separates the storeys"""
    ax = []
    for l in S['levels']:
        for e in l['edges']: c = np.array(e['g'].coords); d = c[-1]-c[0]; ax.append((np.degrees(np.arctan2(d[0], d[1])) % 180, e['g'].length))
    if not ax: ax = [(90., 1.)]
    best = None
    for h in np.arange(0, 360, 3.):
        s = 0
        for a, w in ax: t = abs((a-h) % 180-90); s += w*(abs(t-24)/30+(.8 if t < 11 else 0)+(.9 if t > 52 else 0))
        s = s/sum(w for _, w in ax)+abs((h-12+180) % 360-180)/900           # near the heading of the map when the choice is free
        if best is None or s < best[0]: best = (s, h)
    h = best[1]; zs = sorted([l for l in S['levels'] if l['poly'].area > 250], key=lambda l: -l['z']); need = []
    for a, b in zip(zs, zs[1:]):
        dz = a['z']-b['z']
        if dz < 2: continue
        i = a['poly'].buffer(0).intersection(b['poly'].buffer(0))
        if i.is_empty: continue
        c = np.array(a['poly'].minimum_rotated_rectangle.exterior.coords); w = min(np.linalg.norm(c[1]-c[0]), np.linalg.norm(c[2]-c[1])); need.append((.45*w*np.sin(np.radians(phi))+4)/(dz*np.cos(np.radians(phi))))
    E = float(np.clip(np.median(need) if need else 1.8, 1.5, 2.3)); P = np.concatenate([np.array(q.exterior.coords)[:, :2] for l in S['levels'] for q in getattr(l['poly'], 'geoms', [l['poly']])]); a = np.radians(h); u = P@np.array([np.cos(a), -np.sin(a)]); z = [l['z'] for l in S['levels']]
    E = min(E, max(1., .20*np.ptp(u)/max(np.ptp(z)*np.cos(np.radians(phi)), 1.))); return round(h % 360, 1), phi, round(E, 2)
def dem_z(x, y, path='/home/user/prd-atlas/data/derived/dem_30.tif'):
    import rasterio
    with rasterio.open(path) as d: return np.array([a[0] for a in d.sample(list(zip(np.atleast_1d(x), np.atleast_1d(y))))], float)
# tracks at grade under a raised deck, or hillside sites, where the street exits are not the ground at the tracks (platform - 1.5 m)
GROUND = {'sha-tin': 2.7, 'racecourse': 3.0, 'hung-hom': 1.9, 'lai-king': 11.3}
def ground_level(S):
    """street elevation (msl): median of the published street-exit storeys, checked against the terrain model; stations at grade sit on the ground"""
    if S['slug'] in GROUND: return GROUND[S['slug']]
    z = [l['z'] for l in S['levels'] if 'round' in l['en'] or (l['ord'] == 0 and l['poly'].area < 600)] or [l['z'] for l in S['levels'] if l['ord'] == 0]; zg = float(np.median(z)) if z else None
    try:
        from shapely.ops import unary_union
        g = unary_union([l['poly'].buffer(0) for l in S['levels']]); x0, y0, x1, y1 = g.bounds; X, Y = np.meshgrid(np.linspace(x0-20, x1+20, 9), np.linspace(y0-20, y1+20, 9)); d = float(np.median(dem_z(X.ravel()+S['ox'], Y.ravel()+S['oy'])))
    except Exception as e: print('  no terrain', e); d = zg
    S['dem'] = d
    if zg is None: zg = d
    pl = [l['z'] for l in S['levels'] if l['edges']]
    if pl and min(pl) > d-2. and zg-min(pl) > -1. and zg-d > 2.: zg = min(pl)-1.5                      # tracks at grade below a deck concourse
    elif pl and abs(min(pl)-1.5-zg) < 2.2 and len(set(pl)) == 1: zg = min(pl)-1.5
    return zg
