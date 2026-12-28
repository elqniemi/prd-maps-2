"""store.py: the private file storage of this project (a small service in front of an R2 bucket; protocol in src/pack/pack.py).
store.py up FILE [NAME]     sends a file in 64 MiB parts, compares the size, adds a line to the link list. The same name keeps its link
store.py get NAME [OUT]     fetches a file and compares its SHA-256
store.py ls                 what is stored
store.py rm NAME ...        deletes exactly these files
store.py links OUT.tsv      the link list for fetch.sh: only files that are really stored, without older lines
Settings: PACK_URL and PACK_SECRET in the environment, or two lines NAME=VALUE in handover.conf in the project folder. The link list is data/handover/links.tsv, or LINKS=FILE.
handover.conf and the link list hold secrets: never pack them, never put them into git."""
import hashlib, json, mimetypes, os, secrets, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
A = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))); C = A+'/handover.conf'; LINKS = os.environ.get('LINKS', A+'/data/handover/links.tsv'); P = 64 << 20
def conf(k):
    v = os.environ.get(k) or next((l.split('=', 1)[1].strip() for l in open(C) if l.startswith(k+'=')), '') if os.path.exists(C) or os.environ.get(k) else ''
    if not v: raise SystemExit(f'{k} is not set (environment or handover.conf)')
    return v
def call(m, p, q, data=None):
    for i in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(conf('PACK_URL').rstrip('/')+p+'?'+urllib.parse.urlencode(q), data=data, method=m, headers={'x-key': conf('PACK_SECRET'), 'user-agent': 'prd-up', 'content-type': 'application/octet-stream'}), timeout=600))
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 413, 507) or i == 5: raise SystemExit(f'{p} status {e.code}')
        except OSError as e:
            if i == 5: raise SystemExit(f'{p} {type(e).__name__}')
        time.sleep(2 << i)
def rows():
    L = {}
    for l in open(LINKS) if os.path.exists(LINKS) else []:
        q = l.rstrip('\n').split('\t')
        if len(q) == 5: L[q[1]] = q
    return L
def ls(): return call('GET', '/u/list', {})['objects']
def up(f, k=None):
    k = k or os.path.basename(f); n = os.path.getsize(f); old = rows().get(k); t = urllib.parse.parse_qs(urllib.parse.urlsplit(old[4]).query)['t'][0] if old else secrets.token_urlsafe(24); h = hashlib.sha256(); L = []
    i = call('POST', '/u/create', dict(key=k, size=n, dl=hashlib.sha256(t.encode()).hexdigest(), type=mimetypes.guess_type(k)[0] or 'application/octet-stream'), b'')['id']
    try:
        with open(f, 'rb') as g:
            while b := g.read(P): h.update(b); r = call('PUT', '/u/part', dict(key=k, id=i, n=len(L)+1), b); L.append(dict(n=r['n'], etag=r['etag']))
        r = call('POST', '/u/complete', dict(key=k, id=i), json.dumps(L).encode()); assert r['size'] == n, r
    except BaseException: call('POST', '/u/abort', dict(key=k, id=i), b''); raise
    os.makedirs(os.path.dirname(LINKS), exist_ok=True)
    with open(LINKS, 'a') as g: g.write('\t'.join([time.strftime('%F %T', time.gmtime()), k, str(n), h.hexdigest(), f"{conf('PACK_URL').rstrip('/')}/d/{urllib.parse.quote(k)}?t={t}"])+'\n')
    return h.hexdigest()
def get(k, out):
    q = rows()[k]; subprocess.run(['curl', '-sS', '--fail', '--retry', '5', '-o', out, '-K', '-'], input=f'url = "{q[4]}"\n', text=True, check=True); h = hashlib.sha256()
    with open(out, 'rb') as g:
        while b := g.read(1 << 22): h.update(b)
    assert h.hexdigest() == q[3], f'{k}: the copy differs'
if __name__ == '__main__':
    c, *a = sys.argv[1:] or ['']
    if c == 'up': print('STORED', a[-1] if len(a) > 1 else os.path.basename(a[0]), up(*a)[:16])
    elif c == 'get': get(a[0], a[1] if len(a) > 1 else a[0]); print('OK', a[0])
    elif c == 'ls': O = ls(); [print(f"{o['size']:>12} {o['uploaded'][:16]} {o['key']}") for o in O]; print(round(sum(o['size'] for o in O)/1e9, 2), 'GB,', len(O), 'files')
    elif c == 'rm': [print(k, call('POST', '/u/delete', {'key': k}, b'')) for k in a]
    elif c == 'links':
        L = rows(); O = {o['key']: o['size'] for o in ls()}; no = [k for k, z in O.items() if k not in L or int(L[k][2]) != z]; open(a[0], 'w').writelines('\t'.join(L[k])+'\n' for k in sorted(O) if k not in no); print(len(O)-len(no), 'links;', 'stored without a fitting link:' if no else '', *no)
    else: sys.exit(__doc__)
