"""LandsD 3D Visualisation Map tiles, partial access: only the wanted model folders are read out of the published zip archives by
HTTP byte ranges. Archive URLs are taken at run time from the public CSDI index files and are never logged.
fetch3d.py ls (ind|nt) SHEET  |  fetch3d.py get (ind|nt) SHEET [ID-regex]"""
import sys, json, os, re, io, urllib.request, zipfile, struct, zlib, time, pickle
R = '/home/user/prd-atlas/data/raw/landmarks_hk/lsd3d/'; _ix = {}
def index(kind):
    if kind not in _ix: _ix[kind] = {f['properties']['SHEETNO']: f for f in json.load(open(f'{R}index_{kind}.geojson'))['features']}
    return _ix[kind]
def _get(kind, sheet, a=None, b=None, suffix=None, tries=5):
    u = index(kind)[sheet]['properties']['Format_glTF']; h = {'Range': f'bytes=-{suffix}' if suffix else f'bytes={a}-{b}', 'User-Agent': 'Mozilla/5.0'}
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60) as r:
                if r.status != 206: raise RuntimeError(f'status {r.status}')
                n = int(r.headers['Content-Length']); d = r.read()
                if len(d) != n: raise RuntimeError('short read')
                return d, int(r.headers['Content-Range'].split('/')[1])
        except Exception as e: err = f'{type(e).__name__} {getattr(e, "code", "")}'; time.sleep(3*(k+1))
    raise RuntimeError(f'{kind} {sheet}: {err}')
def listing(kind, sheet):
    """[(name, method, csize, usize, header offset)] from the central directory (cached)"""
    p = f'{R}{kind}/{sheet}.dir'; os.makedirs(R+kind, exist_ok=True)
    if os.path.exists(p): return pickle.load(open(p, 'rb'))
    t, size = _get(kind, sheet, suffix=65536*4)
    class F(io.RawIOBase):
        pos = 0
        def seekable(s): return True
        def readable(s): return True
        def seek(s, o, w=0): s.pos = o if w == 0 else (s.pos+o if w == 1 else size+o); return s.pos
        def tell(s): return s.pos
        def read(s, n=-1):
            n = size-s.pos if n < 0 else min(n, size-s.pos); st = size-len(t)
            d = t[s.pos-st:s.pos-st+n] if s.pos >= st else _get(kind, sheet, s.pos, s.pos+n-1)[0]; s.pos += len(d); return d
    o = [(i.filename, i.compress_type, i.compress_size, i.file_size, i.header_offset) for i in zipfile.ZipFile(F()).infolist()]; pickle.dump(o, open(p, 'wb')); return o
def models(kind, sheet):
    """model id -> [members]"""
    d = {}
    for m in listing(kind, sheet):
        q = [x for x in m[0].split('/') if x]
        if len(q) > 1 and not m[0].endswith('/'): d.setdefault(q[-2], []).append(m)
    return d
def get(kind, sheet, want, gap=200000, cap=24 << 20, log=True):
    """download the folders of the wanted ids; neighbouring members are joined into one range"""
    M = models(kind, sheet); todo = []
    for i in want:
        for m in M.get(i, []):
            p = f'{R}{kind}/{sheet}/{i}/{os.path.basename(m[0])}'
            if not (os.path.exists(p) and os.path.getsize(p) == m[3]): todo.append((m, p))
    todo.sort(key=lambda t: t[0][4]); grp = []
    for m, p in todo:
        end = m[4]+30+len(m[0].encode())+64+m[2]
        if grp and m[4]-grp[-1][1] < gap and end-grp[-1][0] < cap: grp[-1][1] = end; grp[-1][2].append((m, p))
        else: grp.append([m[4], end, [(m, p)]])
    t = time.time(); tot = 0
    for a, b, ms in grp:
        d, size = _get(kind, sheet, a, b); tot += len(d)
        for m, p in ms:
            o = m[4]-a; assert d[o:o+4] == b'PK\3\4'; nl, el = struct.unpack('<HH', d[o+26:o+30]); s = o+30+nl+el; raw = d[s:s+m[2]]
            if len(raw) < m[2]: raw += _get(kind, sheet, a+len(d), a+len(d)+m[2]-len(raw)-1)[0]
            raw = zlib.decompress(raw, -15) if m[1] == 8 else raw; assert len(raw) == m[3]; os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(raw)
        time.sleep(.3)
    if log and grp: print(f'{kind} {sheet}: {len(todo)} files, {tot/1e6:.1f} MB, {time.time()-t:.0f}s', flush=True)
if __name__ == '__main__':
    c, k, s = sys.argv[1:4]; M = models(k, s)
    if c == 'ls':
        for i, m in sorted(M.items(), key=lambda t: -sum(x[2] for x in t[1])): print(i, f'{sum(x[2] for x in m)/1e6:.2f} MB', len(m), ' '.join(f"{os.path.basename(x[0]).replace(i, '*')}:{x[2]//1000}k" for x in m[:6]))
    else: rx = re.compile(sys.argv[4] if len(sys.argv) > 4 else '^[BI]'); get(k, s, [i for i in M if rx.search(i)])
