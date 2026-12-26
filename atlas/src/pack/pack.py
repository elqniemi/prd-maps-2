#!/usr/bin/env python3
"""pack.py: one ZIP64 archive of the whole project, made as a stream and sent in equal parts, so that it never lies here as a whole.

pack.py plan  [-p CLASSES] [--only GLOB ...]           table: what goes in, what stays out and why (reads no contents)
pack.py index STATE [-p CLASSES] [--only GLOB ...]     reads every file once: size, CRC-32, SHA-256, private names; writes STATE (a JSON file). Stops if there is a finding
pack.py send STATE --to folder:DIR|http [--work DIR] [--new]    makes the archive, cuts it into parts of 64 MiB (--part) and hands each to the uploader; the part file is deleted after success.
                                                       STATE.journal holds number, SHA-256, ETag and offset of every part: started again, the run checks these parts and goes on after them. --new = forget the journal
pack.py check STATE --to folder:DIR|http [--quick]     reads the object back: directory of the ZIP and some files by ranges, then the SHA-256 of every part and of the whole (--quick: without this last step)
pack.py verify FILE.zip                                compares every entry of an archive on disk with MANIFEST.tsv inside
CLASSES: letters of code, render, source, output; default crso.

The archive is the same byte for byte as long as no file has changed: fixed order, times in UTC, no other data.

Uploader http: PACK_URL (https) and PACK_SECRET come from the environment and are never written anywhere. Every request carries "Authorization: Bearer PACK_SECRET"; redirects are refused.
 POST PACK_URL/create?key=K                                      -> {"uploadId": U}
 PUT  PACK_URL/part?key=K&uploadId=U&partNumber=N                body = the part, header X-Part-SHA256 (hex)        -> {"etag": E}      the same number may come again, the last one counts
 POST PACK_URL/complete?key=K&uploadId=U                         body {"parts": [{"partNumber": N, "etag": E}]}      -> {"size": S, "etag": E}
 GET  PACK_URL/object?key=K   with header Range: bytes=a-b       -> 206 and Content-Range: bytes a-b/size
Answers other than 2xx are repeated up to 8 times with growing pauses, except 400, 401, 403, 404, 413."""
import argparse, hashlib, io, json, os, re, shutil, struct, sys, time, urllib.error, urllib.parse, urllib.request, zlib
H = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, H); import clean as C, rules as R
NAME, TOPDIR, MIN_FREE = 'prd-atlas', 'prd-atlas/', int(os.environ.get('MIN_FREE_MB', 5000))*10**6
STORED = ('.tif', '.png', '.jpg', '.jpeg', '.webp', '.pdf', '.parquet', '.npz', '.zip', '.pbf', '.gz', '.tgz', '.hk')
def rx(g):
    o = ''; i = 0
    while i < len(g):
        if g[i:i+3] == '**/': o += '(?:.*/)?'; i += 3
        elif g[i:i+2] == '**': o += '.*'; i += 2
        elif g[i] == '*': o += '[^/]*'; i += 1
        else: o += re.escape(g[i]); i += 1
    return re.compile(o+r'\Z')
RU = [(rx(g), g, c, w) for g, c, w in R.RULES]
def rule(p):
    for r, g, c, w in RU:
        if r.match(p): return g, c, w
    return '(no rule)', None, 'not listed in rules.py'
def files(classes='crso', only=()):
    """[(name in the archive, path here, class)] in fixed order, and what is left out"""
    L, O = [], {}; only = [rx(g) for g in only]; skip = tuple(g[:-3] for g, c, w in R.RULES if c is None and g.endswith('/**') and '*' not in g[:-3] and g != 'out/**')+('out/tiles',)
    def add(n, p):
        g, c, w = rule(n)
        if c is None or c[0] not in classes: q = O.setdefault(g if c is None else f'class {c}', [0, 0, w]); q[0] += 1; q[1] += os.path.getsize(p); return
        if not only or any(r.match(n) for r in only): L.append((n, p, c))
    def walk(b, pre, pick=None):
        for d, ds, fs in os.walk(b, followlinks=False):
            r = os.path.relpath(d, b); r = '' if r == '.' else r+'/'
            ds[:] = sorted(x for x in ds if x not in ('__pycache__', '.git', 'target') and pre+r+x not in skip and not (pre == '' and r == 'data/' and x.startswith('tmp_')))
            for f in sorted(fs):
                if pick and not any(q.match(r+f) for q in pick): continue
                if os.path.isfile(d+'/'+f): add(pre+r+f, d+'/'+f)
    walk(A, '')
    for g, c, w in R.RULES:
        if g.startswith('data/tmp_') and '*' not in g and os.path.isfile(f'{A}/{g}'): add(g, f'{A}/{g}')
    for n, b in R.ROOTS.items(): b = C.P['twin'] if b == '@twin' else os.path.normpath(f'{A}/{b}'); walk(b, n+'/', [rx(g) for g in R.PICK[n]] if n in R.PICK else None)
    for n, p in R.EXTRA: add(n, f'{A}/{p}')
    for f in sorted(os.listdir(f'{A}/{R.TOP}')): L.append((f, f'{A}/{R.TOP}{f}', 'code'))
    L = [q for q in L if not q[0].startswith(R.TOP)]; L.sort(key=lambda q: (os.path.dirname(q[0]) != '', q[0])); N = [q[0] for q in L]; assert len(set(N)) == len(N), 'a name occurs twice'
    return L, O
def text(n): return n.endswith(C.TEXT) and (n.split('/')[0] in ('src', 'docs', 'metro-map') or '/' not in n or n.startswith('data/raw/landmarks_hk/lsd3d/index_'))
def content(n, p):
    """bytes of a text file as packed, or None = the file goes in as it is"""
    if not text(n) or os.path.getsize(p) > 60e6: return None
    a = open(p, 'rb').read(); m = R.TOP+n if '/' not in n and n != 'SPEC.md' else n; return C.clean(m, a)
def blocks(p, n=1 << 20):
    with open(p, 'rb') as f:
        while b := f.read(n): yield b
def index(a):
    L, O = files(a.classes, a.only); E = []; bad = []; tok = []; t0 = time.time(); done = 0
    for n, p, c in L:
        s0 = os.stat(p); b = content(n, p); h = hashlib.sha256(); crc = 0; z = 0; tail = b''; hit = []; big = n.lower().endswith(STORED)
        for q in ([b] if b is not None else blocks(p, 1 << 22)):
            h.update(q); crc = zlib.crc32(q, crc); z += len(q); w = tail+q
            hit += C.leaks(n, w) if len(w) < 6e7 and (b is not None or n.endswith(C.TEXT)) else fast(w); tail = q[-80:]
        s1 = os.stat(p)
        if (s0.st_size, s0.st_mtime_ns) != (s1.st_size, s1.st_mtime_ns): bad.append(f'{n}: changed while it was read')
        if hit: bad.append(f'{n}: private name ({hit[0][0]})')
        if b is not None and C.ROOT.encode() in b and ('/' in n or n == 'SPEC.md') and not n.startswith('src/pack/'): tok.append(n)
        x = 0o755 if s0.st_mode & 0o100 or n.endswith('.sh') else 0o644; E.append(dict(n=n, p=p, c=c, size=z, crc=crc, sha=h.hexdigest(), mt=s0.st_mtime_ns, src=s0.st_size, x=x)); done += z
        if len(E) % 1000 == 0: print(f'{len(E)} of {len(L)} files, {done/1e9:.1f} GB, {time.time()-t0:.0f} s', flush=True)
    if bad: print(*bad[:40], sep='\n'); sys.exit(f'{len(bad)} findings, no index written')
    m = ''.join(f"{e['sha']}\t{e['size']}\t{e['mt']}\t{e['n']}\n" for e in E); own = [('MANIFEST.tsv', ('# SHA-256, size, time (ns since 1970, UTC), file\n'+m).encode()), ('paths.lst', ('\n'.join(tok)+'\n').encode())]
    json.dump(dict(made=int(time.time()), files=E, own=[(n, b.decode()) for n, b in own]), open(a.state, 'w'), ensure_ascii=False); print(f'{len(E)} files, {done/1e9:.2f} GB, {len(tok)} with the path token, {time.time()-t0:.0f} s')
FAST = [q.encode() for q in ((C.P['scratch'], C.P['twin'], C.P['home']+'/') if C.P else ())]
def fast(w): return [('fixed path', 0) for q in FAST if q in w][:1]
# --- archive
def dos(ns): t = time.gmtime(max(ns//10**9, 315532800)); return t.tm_hour << 11 | t.tm_min << 5 | t.tm_sec//2, (t.tm_year-1980) << 9 | t.tm_mon << 5 | t.tm_mday
class Stop(Exception): pass
class Folder:
    """uploader for tests: parts in a folder, joined at the end"""
    def __init__(s, d): s.d = d; os.makedirs(d, exist_ok=True)
    def create(s, key): return 'local'
    def part(s, key, u, n, path, sha): shutil.copyfile(path, f'{s.d}/{key}.{n}'); return hashlib.md5(open(path, 'rb').read()).hexdigest()
    def complete(s, key, u, parts):
        with open(f'{s.d}/{key}', 'wb') as f:
            for q in parts:
                p = f"{s.d}/{key}.{q['partNumber']}"; [f.write(b) for b in blocks(p)]; os.remove(p)
        return dict(size=os.path.getsize(f'{s.d}/{key}'))
    def read(s, key, a, b):
        with open(f'{s.d}/{key}', 'rb') as f: f.seek(a); return f.read(b-a), os.path.getsize(f'{s.d}/{key}')
class Http:
    """uploader for a receiving service, protocol above. Error texts hold the status only, never address or secret"""
    def __init__(s):
        u, k = os.environ.get('PACK_URL', '').rstrip('/'), os.environ.get('PACK_SECRET', '')
        if not u or not k: sys.exit('PACK_URL and PACK_SECRET must be set in the environment')
        if not re.match(r'https://|http://(127\.0\.0\.1|localhost)[:/]', u): sys.exit('PACK_URL must begin with https://')
        class No(urllib.request.HTTPRedirectHandler):
            def redirect_request(s, *a): return None
        s.u, s.k, s.o = u, k, urllib.request.build_opener(No)
    def call(s, m, what, q, body=None, head={}, size=None):
        for t in range(8):
            f = None; e = ''
            try:
                f = open(body, 'rb') if isinstance(body, str) else body; h = {'Authorization': 'Bearer '+s.k, 'User-Agent': 'prd-atlas-pack', **head}
                if body is not None: h['Content-Length'] = str(size if size is not None else len(body))
                with s.o.open(urllib.request.Request(f'{s.u}/{what}?{urllib.parse.urlencode(q)}', data=f, method=m, headers=h), timeout=600) as r: return r.read(), r.headers, r.status
            except urllib.error.HTTPError as x:
                e = f'status {x.code}'
                if x.code in (400, 401, 403, 404, 413) or 300 <= x.code < 400: raise Stop(f'{what}: {e}') from None
            except (OSError, urllib.error.URLError, EOFError, ValueError) as x: e = type(x).__name__
            except Exception as x: e = type(x).__name__      # http.client errors: a cut connection
            finally: isinstance(body, str) and f and f.close()
            print(f'{what}: {e}, again in {min(60, 2**t)} s', flush=True); time.sleep(min(60, 2**t)*float(os.environ.get('PACK_PAUSE', 1)))
        raise Stop(f'{what}: no success after 8 tries')
    def js(s, *a, **k): return json.loads(s.call(*a, **k)[0])
    def create(s, key): return s.js('POST', 'create', dict(key=key), b'')['uploadId']
    def part(s, key, u, n, path, sha): return s.js('PUT', 'part', dict(key=key, uploadId=u, partNumber=n), path, {'X-Part-SHA256': sha, 'Content-Type': 'application/octet-stream'}, os.path.getsize(path))['etag']
    def complete(s, key, u, parts): return s.js('POST', 'complete', dict(key=key, uploadId=u), json.dumps(dict(parts=parts)).encode(), {'Content-Type': 'application/json'})
    def read(s, key, a, b):
        for t in range(5):
            d, h, c = s.call('GET', 'object', dict(key=key), head={'Range': f'bytes={a}-{b-1}'}); n = int(h.get('Content-Range', '/0').split('/')[1])
            if c != 206: raise Stop('object: no answer in ranges')
            if len(d) == min(b, n)-a: return d, n
        raise Stop('object: short answers')
def uploader(t): return Http() if t == 'http' else Folder(t[7:]) if t.startswith('folder:') else sys.exit('--to folder:DIR or --to http')
class Journal:
    """one JSON object per line: first the archive, then the parts, at last the finished object"""
    def __init__(s, a):
        s.p = a.state+'.journal'; me = dict(index=hashlib.sha256(open(a.state, 'rb').read()).hexdigest(), part=a.part, key=a.key, to=a.to.split(':')[0]); s.head = None; s.parts = {}; s.done = None
        if a.cmd == 'send' and a.new and os.path.exists(s.p): os.replace(s.p, s.p+'.old')
        for l in open(s.p) if os.path.exists(s.p) else []:
            try: q = json.loads(l)
            except ValueError: continue                                  # a line cut off by a stop
            if 'index' in q: s.head = q
            elif 'n' in q: s.parts[q['n']] = q
            else: s.done = q
        if s.head and {k: s.head[k] for k in me} != me: sys.exit('the journal belongs to another index, part size, name or target; --new starts over')
        s.me = me
    def add(s, **q):
        cut = os.path.exists(s.p) and os.path.getsize(s.p) and open(s.p, 'rb').read()[-1:] != b'\n'
        with open(s.p, 'a') as f: f.write(('\n' if cut else '')+json.dumps(q)+'\n'); f.flush(); os.fsync(f.fileno())
class Out:
    """counts, hashes and cuts the stream into equal parts"""
    def __init__(s, a): s.a = a; s.up = uploader(a.to); s.j = Journal(a); s.pos = 0; s.n = 0; s.h = hashlib.sha256(); s.f = None; s.left = 0; s.path = f'{a.work}/part'; s.t0 = time.time(); s.sent = 0; os.makedirs(a.work, exist_ok=True)
    def start(s):
        if s.j.head is None: s.id = s.up.create(s.a.key); s.j.add(**s.j.me, uploadId=s.id)
        else: s.id = s.j.head['uploadId']; print(len(s.j.parts), 'parts are there already, they are only checked')
    def write(s, b):
        b = memoryview(b)
        while len(b):
            if s.left == 0:
                s.end(); s.n += 1; s.ph = hashlib.sha256(); s.left = s.a.part; s.at = s.pos
                if s.n not in s.j.parts:
                    if shutil.disk_usage(s.a.work).free < MIN_FREE+s.a.part: raise Stop(f'less than {MIN_FREE//10**6} MB would stay free; start again later, the journal is kept')
                    s.f = open(s.path, 'wb')
            q = b[:s.left]; s.h.update(q); s.ph.update(q); s.left -= len(q); s.pos += len(q); s.f and s.f.write(q); b = b[len(q):]
    def end(s):
        if not s.n: return
        d = s.ph.hexdigest(); k = s.j.parts.get(s.n)
        if k:
            if (k['sha'], k['off'], k['size']) != (d, s.at, s.pos-s.at): raise Stop(f'part {s.n} is not the same as the one sent before: a file or program has changed. Run index again and send with --new')
            return
        s.f.close(); s.f = None; e = s.up.part(s.a.key, s.id, s.n, s.path, d); os.remove(s.path); s.j.parts[s.n] = q = dict(n=s.n, sha=d, etag=e, off=s.at, size=s.pos-s.at); s.j.add(**q); s.sent += q['size']
        if s.n % 10 == 0 or s.n < 4: print(f'part {s.n}, {s.pos/1e9:.2f} GB, {s.sent/1e6/(time.time()-s.t0):.1f} MB/s', flush=True)
    def close(s):
        s.end(); P = [dict(partNumber=i, etag=s.j.parts[i]['etag']) for i in range(1, s.n+1)]; r = s.up.complete(s.a.key, s.id, P)
        if r.get('size') not in (None, s.pos): raise Stop(f"the object has {r['size']} bytes, expected {s.pos}")
        s.j.add(done=True, size=s.pos, sha=s.h.hexdigest(), parts=s.n); print(f'{s.a.key}: {s.pos/1e9:.3f} GB, {s.n} parts, SHA-256 {s.h.hexdigest()}')
def send(a):
    S = json.load(open(a.state)); o = Out(a); D = []
    if o.j.done: print('finished before:', o.j.done['size'], 'bytes, SHA-256', o.j.done['sha']); return
    o.start()
    for e in [dict(n=n, b=b.encode(), mt=S['made']*10**9, x=0o644) for n, b in S['own']]+S['files']:
        n = e['n']; b = e.get('b')
        if b is None:
            s = os.stat(e['p'])
            if (s.st_size, s.st_mtime_ns) != (e['src'], e['mt']): sys.exit(f'{n} has changed since the index: run index again')
            b = content(n, e['p']); size, crc = e['size'], e['crc']
        else: size, crc = len(b), zlib.crc32(b)
        if n.lower().endswith(STORED) or size < 64: m, z, G = 0, size, ([b] if b is not None else blocks(e['p']))
        else:
            k = zlib.compressobj(6, zlib.DEFLATED, -15); G = [k.compress(q) for q in ([b] if b is not None else blocks(e['p']))]+[k.flush()]; m, z = 8, sum(map(len, G))
            if z >= size: m, z, G = 0, size, ([b] if b is not None else blocks(e['p']))
        nb = (TOPDIR+n).encode(); T, Y = dos(e['mt']); at = o.pos
        o.write(struct.pack('<4s5H3I2H', b'PK\3\4', 45, 0x800, m, T, Y, crc, 0xffffffff, 0xffffffff, len(nb), 20)+nb+struct.pack('<2H2Q', 1, 16, size, z)); c2 = 0; w = 0
        for q in G: o.write(q); w += len(q); c2 = zlib.crc32(q, c2) if m == 0 else c2
        if w != z or (m == 0 and c2 != crc): sys.exit(f'{n} changed while it was written: run index again')
        D.append(struct.pack('<4s6H3I5H2I', b'PK\1\2', 3 << 8 | 45, 45, 0x800, m, T, Y, crc, 0xffffffff, 0xffffffff, len(nb), 28, 0, 0, 0, (0o100000 | e['x']) << 16, 0xffffffff)+nb+struct.pack('<2H3Q', 1, 24, size, z, at))
    at = o.pos; d = b''.join(D); o.write(d); q = o.pos
    o.write(struct.pack('<4sQ2H2I4Q', b'PK\6\6', 44, 45, 45, 0, 0, len(D), len(D), len(d), at)+struct.pack('<4sIQI', b'PK\6\7', 0, q, 1)+struct.pack('<4s4H2IH', b'PK\5\6', 0, 0, min(len(D), 0xffff), min(len(D), 0xffff), min(len(d), 0xffffffff), 0xffffffff, 0)); o.close()
class Ranges(io.RawIOBase):
    """the remote object as a file: reads by ranges, keeps the last block"""
    def __init__(s, up, key): s.up, s.key = up, key; s.size = up.read(key, 0, 1)[1]; s.p = 0; s.c = (0, b''); s.n = 0
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p+o if w == 1 else s.size+o; return s.p
    def readinto(s, b):
        if s.p >= s.size: return 0
        a, d = s.c
        if not a <= s.p < a+len(d): a = s.p; d = s.up.read(s.key, a, min(s.size, a+max(len(b), 1 << 18)))[0]; s.c = (a, d); s.n += 1
        q = d[s.p-a:s.p-a+len(b)]; b[:len(q)] = q; s.p += len(q); return len(q)
def check(a):
    import zipfile
    S = json.load(open(a.state)); j = Journal(a); up = uploader(a.to)
    if not j.done: sys.exit('the journal has no finished object')
    f = Ranges(up, a.key)
    if f.size != j.done['size']: sys.exit(f"the object has {f.size} bytes, expected {j.done['size']}")
    z = zipfile.ZipFile(io.BufferedReader(f, 1 << 18)); I = {i.filename[len(TOPDIR):]: i for i in z.infolist()}; E = {e['n']: e for e in S['files']}; own = {n for n, _ in S['own']}
    if set(I) != set(E) | own or any((I[n].file_size, I[n].CRC) != (e['size'], e['crc']) for n, e in E.items()): sys.exit('the directory of the ZIP does not match the index')
    print(f'directory: {len(I)} entries, names, sizes and CRC-32 as in the index'); K = sorted((n for n in E if E[n]['size'] < 3e7), key=lambda n: hashlib.md5(n.encode()).digest())[:12]+[max(E, key=lambda n: E[n]['size'] if E[n]['size'] < 1e8 else 0), S['files'][-1]['n']]
    for n in dict.fromkeys(K):
        if hashlib.sha256(z.read(TOPDIR+n)).hexdigest() != E[n]['sha']: sys.exit(f'{n} is damaged')
    print(len(set(K)), 'files read by ranges, SHA-256 right,', f.n, 'requests')
    if a.quick: return
    h = hashlib.sha256(); t0 = time.time()
    for n in range(1, j.done['parts']+1):
        q = j.parts[n]; d = up.read(a.key, q['off'], q['off']+q['size'])[0]; h.update(d)
        if hashlib.sha256(d).hexdigest() != q['sha']: sys.exit(f'part {n} is damaged')
        if n % 20 == 0: print(f"read back {n} of {j.done['parts']} parts, {time.time()-t0:.0f} s", flush=True)
    print('whole object read back,', 'SHA-256 right' if h.hexdigest() == j.done['sha'] else 'SHA-256 WRONG', h.hexdigest()); sys.exit(h.hexdigest() != j.done['sha'])
def verify(a):
    import zipfile; z = zipfile.ZipFile(a.state); M = [l.split('\t') for l in z.read(TOPDIR+'MANIFEST.tsv').decode().splitlines()[1:]]; bad = 0
    for h, n, t, f in M:
        s = hashlib.sha256(); k = 0
        with z.open(TOPDIR+f) as q:
            while b := q.read(1 << 20): s.update(b); k += len(b)
        if s.hexdigest() != h or k != int(n): bad += 1; print('wrong', f)
    print(len(M), 'files compared,', bad, 'wrong;', len(z.namelist())-len(M), 'more entries'); sys.exit(bad > 0)
def plan(a):
    L, O = files(a.classes, a.only); T = {}
    for n, p, c in L: q = T.setdefault((c, '/'.join(n.split('/')[:-1][:3 if n.startswith(('data/raw', 'out')) else 2]) or 'top'), [0, 0]); q[0] += 1; q[1] += os.path.getsize(p)
    for (c, t), q in sorted(T.items()): print(f'{c:7} {t:32} {q[0]:6d} files {q[1]/1e6:9.1f} MB')
    print(f'total {len(L)} files, {sum(q[1] for q in T.values())/1e9:.2f} GB\nleft out:'); [print(f'  {g:40} {n:6d} files {s/1e6:9.1f} MB  {w}') for g, (n, s, w) in sorted(O.items())]
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('cmd', choices='plan index send check verify'.split()); p.add_argument('state', nargs='?')
    p.add_argument('-p', dest='classes', default='crso'); p.add_argument('--only', nargs='*', default=[]); p.add_argument('--to', default=''); p.add_argument('--key', default=NAME+'.zip'); p.add_argument('--work', default=A+'/data/tmp_pack')
    p.add_argument('--part', type=int, default=64 << 20); p.add_argument('--new', action='store_true'); p.add_argument('--quick', action='store_true'); a = p.parse_args()
    try: dict(plan=plan, index=index, send=send, check=check, verify=verify)[a.cmd](a)
    except Stop as e: sys.exit(str(e))
