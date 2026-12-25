"""Scope B raw data: per sheet one pickle {id: (gltf, bin, jpg head bytes, jpg full size)} with exact building geometry + the first ~36 KB of the
facade photo atlas (true colours)). photofetch.py adds complete photos in priority order. tilefetch.py [SHEET ...]   Archive URLs come from the public index file at run time and are never logged."""
import json, os, sys, time, zlib, struct, pickle, requests
import fetch3d as F
HEAD = 36 << 10; S = requests.Session(); S.headers['User-Agent'] = 'Mozilla/5.0'
def rng(kind, sh, a, b, tries=6):
    u = F.index(kind)[sh]['properties']['Format_glTF']
    for k in range(tries):
        try:
            r = S.get(u, headers={'Range': f'bytes={a}-{b}'}, timeout=60)
            if r.status_code == 206 and len(r.content) == int(r.headers['Content-Length']): return r.content
            err = str(r.status_code)
            if r.status_code == 403: break                      # refused: accepted, no second try
        except requests.RequestException as e: err = type(e).__name__
        time.sleep(3*(k+1))
    raise RuntimeError(f'{kind} {sh}: {err}')
def member(d, a, m, part=False):
    o = m[4]-a; assert d[o:o+4] == b'PK\3\4'; nl, el = struct.unpack('<HH', d[o+26:o+30]); raw = d[o+30+nl+el:o+30+nl+el+m[2]]
    if m[1] == 8: z = zlib.decompressobj(-15); raw = z.decompress(raw)
    if not part: assert len(raw) == m[3], (len(raw), m[3])
    return raw
PR = json.load(open(F.R+'prio.json')) if os.path.exists(F.R+'prio.json') else {}
def sheet(sh, skip):
    p = f'{F.R}pack/{sh}.pkl'; os.makedirs(F.R+'pack', exist_ok=True)
    if os.path.exists(p) or not os.environ.get('REFETCH') and os.path.exists(f'{F.R}../../../models/hk_tile_{sh.lower().replace("-", "_")}.npz'): return
    try: os.close(os.open(p+'.claim', os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        if time.time()-os.path.getmtime(p+'.claim') < 3600: return
    pr = PR.get(sh, {}); t = time.time(); out = {}; n = 0; A = F.models('ind', sh); N = F.models('nt', sh); req = []
    for i, ms in A.items():
        if i[0] != 'B' or i in skip or len(i) != 18: continue
        for m in ms:
            e = os.path.splitext(m[0])[1].lower(); end = m[4]+30+len(m[0].encode())+64+m[2]
            if e in ('.bin', '.gltf'): req.append(('ind', m[4], end, i, e, m, False))
        J = [m for m in ms if m[0].lower().endswith('.jpg')]
        if J: m = min(J, key=lambda m: m[0]); full = m[2] < HEAD*1.5; end = m[4]+30+len(m[0].encode())+64+m[2]; req.append(('ind', m[4], end if full else m[4]+HEAD, i, '.jpg', m, not full))
    for i, ms in N.items():
        if i[0] == 'I' and len(i) == 18 and i[11:13] != '01' and i not in skip:
            for m in ms:
                e = os.path.splitext(m[0])[1].lower()
                if e in ('.bin', '.gltf'): req.append(('nt', m[4], m[4]+30+len(m[0].encode())+64+m[2], i, e, m, False))
    req.sort(key=lambda q: q[:2]); g = []
    for q in req:
        if g and g[-1][0] == q[0] and q[1]-g[-1][2] < 90000 and (q[2]-g[-1][1] < 12e6 or q[1] < g[-1][2]): g[-1][2] = max(g[-1][2], q[2]); g[-1][3].append(q)
        else: g.append([q[0], q[1], q[2], [q]])
    for k, a, b, qs in g:
        d = rng(k, sh, a, b); n += len(d)
        for _, _, _, i, e, m, part in qs:
            try: out.setdefault(i, {}).setdefault(e, []).append((os.path.basename(m[0]), member(d, a, m, part), m[3]))
            except Exception as x: print('bad', sh, i, e, type(x).__name__, flush=True)
        time.sleep(.02)
    pickle.dump(out, open(p+'.tmp', 'wb')); os.replace(p+'.tmp', p); os.remove(p+'.claim'); print(sh, len(out), 'models', len(g), 'requests', f'{n/1e6:.1f} MB {time.time()-t:.0f}s', flush=True)
if __name__ == '__main__':
    sel = json.load(open(F.R+'select.json')); skip = {q[1] for l in sel.values() for q in l}; T = json.load(open(F.R+'tiles_b.json')); T = list(T) if isinstance(T, dict) else T
    if len(sys.argv) > 1: T = sys.argv[1:]
    else:
        from select3d import pos; hub = [(114.1625, 22.2830), (114.1722, 22.2965), (114.1800, 22.2800), (114.1600, 22.3040), (114.1700, 22.3180)]; from kit import ll2xy
        P = [ll2xy(*h) for h in hub]; c = {}
        for sh in T: ids = [i for i in F.models('ind', sh) if len(i) == 18]; q = [pos(i) for i in ids[:40]]; x = sum(a[0] for a in q)/len(q); y = sum(a[1] for a in q)/len(q); c[sh] = min(((x-a)**2+(y-b)**2)**.5+700*k for k, (a, b) in enumerate(P))
        nr = {sh: sum(1 for v in PR.get(sh, {}).values() if v[0] == 0) for sh in T}; T.sort(key=lambda s: c[s]-12*min(nr[s], 90))
    from kit import shapely; bx = shapely.box(114.152, 22.2760, 114.1790, 22.3010); jf = {s: shapely.box(*shapely.from_geojson(json.dumps(F.index('ind')[s]['geometry'])).bounds) for s in T}   # Central - Tsim Sha Tsui first
    if len(sys.argv) < 2:
        near = shapely.union_all([shapely.Point(*q).buffer(.0055) for q in ((114.170, 22.319), (114.184, 22.280), (114.2225, 22.3145))])
        T.sort(key=lambda s: 0 if jf[s].intersects(bx) else 1 if jf[s].intersects(near) else 2)   # then near-street view places
        json.dump(dict(order=T, proof=[s for s in T if jf[s].intersects(bx)]), open(F.R+'order_b.json', 'w'))
    for s in T:
        try: sheet(s, skip)
        except Exception as e: print('FAIL', s, type(e).__name__, str(e)[:80], flush=True)
    print('TILESDONE')
