"""fetch.py: see fetch.sh. Needs Python 3.9 and curl, nothing else.
LINKS.tsv has one line for each stored file: time (UTC), name, size, SHA-256, link. The newest line of a name counts. Whoever holds this file can open the links.
A download goes on where it stopped, is compared with size and SHA-256, unpacked and then removed (KEEP=1 keeps it in data/handover/dl). data/handover/done.tsv holds what is finished.
Packages (prd_*.zip) are unpacked in the order of their names (prd_atlas_assets, then prd_handover_2 ...), a later one replaces files of an earlier one. Tile archives (park_*.tar) never replace a file that is there, the newest archive goes first."""
import hashlib, os, re, shutil, subprocess, sys, tarfile, time, zipfile
H = os.path.dirname(os.path.realpath(__file__)); a = sys.argv[1:]; R = None
if '--to' in a: i = a.index('--to'); R = os.path.abspath(a[i+1]); del a[i:i+2]
if not a or not os.path.isfile(a[0]): sys.exit('usage: fetch.sh LINKS.tsv [--to FOLDER] [base|tiles|tiles:NAME|pdf|pictures|all|list ...]')
if R is None:
    R = os.path.dirname(os.path.dirname(H))
    if not os.path.exists(R+'/.root'): sys.exit('say where the project should lie: --to FOLDER (no spaces in the path)')
if not re.fullmatch(r'[A-Za-z0-9_./+-]+', R): sys.exit(f'please use a folder without spaces or special characters: {R}')
L = {}
for l in open(a[0], encoding='utf8'):
    q = l.rstrip('\n').split('\t')
    if len(q) == 5 and re.fullmatch('[0-9a-f]{64}', q[3]): L[q[1]] = dict(t=q[0], n=q[1], z=int(q[2]), sha=q[3], u=q[4])
def kind(n):
    if n.startswith('park_'): return 'tiles'
    if n.startswith('prd_station_plates'): return 'plates'
    if n.startswith('prd_') and n.endswith('.zip'): return 'base'
    return 'pdf' if n.endswith('.pdf') else 'pictures'
def group(n): return re.sub(r'^park_|_\d+\.tar$', '', n)
W = a[1:] or ['base']; go = []
for q in L.values():
    k = kind(q['n'])
    if any(w in ('all', 'list') or w == k or (w == 'base' and k == 'plates') or (w.startswith('tiles:') and k == 'tiles' and group(q['n']) == w[6:]) for w in W): go.append(q)
o = {'base': 0, 'plates': 1, 'tiles': 2, 'pictures': 3, 'pdf': 4}; go.sort(key=lambda q: q['t']); go = [q for q in go if kind(q['n']) != 'tiles']+[q for q in go if kind(q['n']) == 'tiles'][::-1]; go.sort(key=lambda q: (o[kind(q['n'])], q['n'] if kind(q['n']) == 'base' else ''))
if 'list' in W:
    T = {}
    for q in go: k = kind(q['n']); T.setdefault(k+(':'+group(q['n']) if k == 'tiles' else ''), []).append(q['z'])
    for k, v in T.items(): print(f'{k:22} {len(v):4} files {sum(v)/1e9:8.2f} GB')
    sys.exit()
if not go: sys.exit('nothing in the list fits '+' '.join(W))
D = R+'/data/handover'; os.makedirs(D+'/dl', exist_ok=True); F = D+'/done.tsv'; done = {tuple(l.rstrip('\n').split('\t')) for l in open(F)} if os.path.exists(F) else set(); todo = [q for q in go if (q['n'], q['sha']) not in done]
print(len(go), 'files,', len(go)-len(todo), 'done before,', round(sum(q['z'] for q in todo)/1e9, 2), 'GB to load,', round(shutil.disk_usage(R).free/1e9), 'GB free', flush=True)
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as g:
        while b := g.read(1 << 22): h.update(b)
    return h.hexdigest()
def load(q):
    p = f"{D}/dl/{q['n']}"
    for i in range(6):
        s = os.path.getsize(p) if os.path.exists(p) else 0
        if s > q['z']: os.remove(p); s = 0
        if s < q['z']:
            if shutil.disk_usage(R).free < q['z']-s+2e9: sys.exit(f"disk full: {q['n']} needs {q['z']/1e9:.1f} GB and at least as much again to unpack")
            r = subprocess.run(['curl', '-sS', '--fail', '--location', '--retry', '5', '-C', '-', '-o', p, '-K', '-'], input=f'url = "{q["u"]}"\n', text=True, capture_output=True)
            if r.returncode: print(q['n'], 'curl', r.returncode, re.sub(r'https?://\S+', '', r.stderr).strip()[:120], flush=True); time.sleep(5*2**i); continue
        if os.path.getsize(p) == q['z']:
            if sha(p) == q['sha']: return p
            print(q['n'], 'has another check sum, loading it again', flush=True); os.remove(p)
    sys.exit(f"{q['n']}: no success. If the link is older than 7 days the file is deleted there")
def safe(n):
    if n.startswith('/') or '..' in n.split('/'): sys.exit('unexpected path in an archive: '+n)
    return n
def put(src, dst, mt, over=True):
    if os.path.exists(dst) and not over: return 0
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst+'.unpack', 'wb') as g: shutil.copyfileobj(src, g, 1 << 20)
    os.replace(dst+'.unpack', dst)
    if mt: os.utime(dst, (mt, mt))
    return 1
def unpack(q, p):
    n = q['n']; k = kind(n); c = 0
    if k == 'base':
        with zipfile.ZipFile(p) as Z:
            for x in Z.infolist():
                if x.is_dir(): continue
                f = safe(x.filename); f = f.split('/', 1)[1] if f.startswith('prd-atlas/') else f
                with Z.open(x) as s: c += put(s, f'{R}/{f}', None)
                if x.external_attr >> 16 & 0o100: os.chmod(f'{R}/{f}', 0o755)
    elif k == 'plates':
        with zipfile.ZipFile(p) as Z:
            for x in Z.infolist():
                if not x.is_dir():
                    with Z.open(x) as s: c += put(s, f'{R}/out/stations/{os.path.basename(safe(x.filename))}', None)
    elif k == 'tiles':
        g = group(n); b = f"{R}/out/tiles/{'wall' if g.startswith('wall') else 'overview' if g == 'overview' else 'city'}/"
        with tarfile.open(p) as T:
            for x in T:
                if x.isfile(): f = safe(x.name); c += put(T.extractfile(x), (R+'/' if f.startswith(('out/', 'data/')) else b)+f, x.mtime, False)
    else:
        s = n.split('_')[0]; d = 'out/views/final' if re.match(r'(hk|gz|sz|mo|zh|fs|pr)_', n) else f'out/final/{s}' if s in ('wall', 'overview', 'hk-harbour', 'guangzhou', 'shenzhen', 'shenzhen-xl', 'macau', 'hk-shatin', 'hk-tuenmun', 'foshan', 'dongguan') else 'out/final'
        os.makedirs(f'{R}/{d}', exist_ok=True); os.replace(p, f'{R}/{d}/{n}'); c = 1
    return c
base = 0
for i, q in enumerate(todo):
    t = time.time(); p = load(q); c = unpack(q, p); base |= kind(q['n']) == 'base'
    if os.path.exists(p) and not os.environ.get('KEEP'): os.remove(p)
    with open(F, 'a') as g: g.write(q['n']+'\t'+q['sha']+'\n')
    print(f"{i+1}/{len(todo)} {q['n']}: check sum right, {c} files, {time.time()-t:.0f} s", flush=True)
if base: subprocess.run([sys.executable, R+'/configure.py'], check=True)
