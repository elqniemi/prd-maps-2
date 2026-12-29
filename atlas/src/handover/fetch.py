"""fetch.py: see fetch.sh. Needs Python 3.9 and curl, nothing else.
LINKS.tsv has one line for each stored file: time (UTC), name, size, SHA-256, link. The newest line of a name counts. Whoever holds this file can open the links.
A download goes on where it stopped, is compared with size and SHA-256, unpacked and then removed (KEEP=1 keeps it in data/handover/dl). data/handover/done.tsv holds what is finished.
One rule for a file that comes twice: the later time wins. So it does not matter in which order the tile archives (park_*.tar) come, some of which hold older versions of the same tile, and a file that you
changed after unpacking stays. Packages (prd_*.zip) go in the order of their names (prd_atlas_assets, prd_handover_1 ...); a later one also replaces what an earlier one brought and nobody has touched since."""
import glob, hashlib, os, re, shutil, subprocess, sys, tarfile, time, zipfile
H = os.path.dirname(os.path.realpath(__file__)); a = sys.argv[1:]; R = None
if '--to' in a: i = a.index('--to'); R = os.path.abspath(a[i+1]); del a[i:i+2]
if not a or not os.path.isfile(a[0]): sys.exit('usage: fetch.sh LINKS.tsv [--to FOLDER] [base|complete|tiles|tiles:NAME|pdf|pictures|all|list ...]')
if R is None:
    R = os.path.dirname(os.path.dirname(H))
    if not os.path.exists(R+'/.root') and a[1:] != ['list']: sys.exit('say where the project should lie: --to FOLDER (no spaces in the path)')
if not re.fullmatch(r'[A-Za-z0-9_./+-]+', R): sys.exit(f'please use a folder without spaces or special characters: {R}')
L = {}
for l in open(a[0], encoding='utf8'):
    q = l.rstrip('\n').split('\t')
    if len(q) == 5 and re.fullmatch('[0-9a-f]{64}', q[3]) and (q[1] not in L or q[0] >= L[q[1]]['t']): L[q[1]] = dict(t=q[0], n=q[1], z=int(q[2]), sha=q[3], u=q[4])
def kind(n):
    if n == 'prd_atlas_complete.zip': return 'complete'      # one ZIP with everything; only when it is asked for by name
    if n == 'prd_trial.zip': return 'none'
    if n.startswith('park_'): return 'tiles'
    if n.startswith('prd_station_plates'): return 'plates'
    if n.startswith('prd_') and n.endswith('.zip'): return 'base'
    return 'pdf' if n.endswith('.pdf') else 'pictures'
def group(n): return re.sub(r'^park_|_\d+\.tar$', '', n)
W = a[1:] or ['base']; go = []
for q in L.values():
    k = kind(q['n'])
    if any((w == 'list' or (w == 'all' and k != 'complete')) and k != 'none' or w == k or (w == 'base' and k == 'plates') or (w.startswith('tiles:') and k == 'tiles' and group(q['n']) == w[6:]) for w in W): go.append(q)
o = {'complete': 0, 'base': 0, 'plates': 1, 'tiles': 2, 'pictures': 3, 'pdf': 4}; go.sort(key=lambda q: q['t']); go = [q for q in go if kind(q['n']) != 'tiles']+[q for q in go if kind(q['n']) == 'tiles'][::-1]; go.sort(key=lambda q: (o[kind(q['n'])], q['n'] if kind(q['n']) == 'base' else ''))
if 'list' in W:
    T = {}
    for q in go: k = kind(q['n']); T.setdefault(k+(':'+group(q['n']) if k == 'tiles' else ''), []).append(q['z'])
    for k, v in T.items(): print(f'{k:22} {len(v):4} files {sum(v)/1e9:8.2f} GB')
    sys.exit()
if not go: sys.exit('nothing in the list fits '+' '.join(W))
for w in W:
    if w.startswith('tiles:') and not any(kind(q['n']) == 'tiles' and group(q['n']) == w[6:] for q in go): print('not in the list:', w)
D = R+'/data/handover'; os.makedirs(D+'/dl', exist_ok=True); F = D+'/done.tsv'; done = {tuple(l.rstrip('\n').split('\t')) for l in open(F)} if os.path.exists(F) else set(); todo = [q for q in go if (q['n'], q['sha']) not in done]
print(len(go), 'files,', len(go)-len(todo), 'done before,', round(sum(q['z'] for q in todo)/1e9, 2), 'GB to load,', round(shutil.disk_usage(R).free/1e9), 'GB free', flush=True)
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as g:
        while b := g.read(1 << 22): h.update(b)
    return h.hexdigest()
def load(q):
    p = f"{D}/dl/{q['n']}"
    i = bad = 0; t = p+'.piece'   # pieces of 50 MB: a single long connection may become very slow. Six failures in a row end it
    while i < 6 and bad < 3:
        s = os.path.getsize(p) if os.path.exists(p) else 0
        if s > q['z']: os.remove(p); s = 0
        if s < q['z']:
            if shutil.disk_usage(R).free < q['z']-s+2e9: sys.exit(f"disk full: {q['n']} needs {q['z']/1e9:.1f} GB and at least as much again to unpack")
            e = min(q['z'], s+50_000_000)
            r = subprocess.run(['curl', '-sS', '--fail', '--location', '--speed-limit', '20000', '--speed-time', '15', '-r', f'{s}-{e-1}', '-o', t, '-K', '-'], input=f'url = "{q["u"]}"\n', text=True, capture_output=True)
            if r.returncode or os.path.getsize(t) != e-s:
                print(q['n'], 'curl', r.returncode, re.sub(r'https?://\S+', '', r.stderr).strip()[:120], flush=True); i += 1; time.sleep(5*2**i); continue
            with open(t, 'rb') as g, open(p, 'ab') as w: shutil.copyfileobj(g, w, 1 << 22)
            os.remove(t); i = 0
            if e < q['z']: continue
        if os.path.getsize(p) == q['z']:
            if sha(p) == q['sha']: return p
            print(q['n'], 'has another check sum, loading it again', flush=True); os.remove(p); bad += 1
    sys.exit(f"{q['n']}: no success. If the link is older than 7 days the file is deleted there")
def safe(n):
    if n.startswith('/') or '..' in n.split('/'): sys.exit('unexpected path in an archive: '+n)
    return n
kept = []
def put(src, dst, mt, own=None):
    """own = time that an earlier package gave this file"""
    if os.path.exists(dst) and mt:
        t = os.stat(dst).st_mtime_ns
        if t > mt+1000 and (own is None or abs(t-own) > 1000): kept.append(dst); return 0
        if own is None and abs(t-mt) <= 1000: return 0
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst+'.unpack', 'wb') as g: shutil.copyfileobj(src, g, 1 << 20)
    os.replace(dst+'.unpack', dst)
    if mt: os.utime(dst, ns=(mt, mt))
    return 1
def unpack(q, p):
    n = q['n']; k = kind(n); c = 0
    if k in ('base', 'complete'):
        with zipfile.ZipFile(p) as Z:
            I = [x for x in Z.infolist() if not x.is_dir()]; name = lambda x: x.filename.split('/', 1)[1] if x.filename.startswith('prd-atlas/') else x.filename; T = {}; E = {}
            def times(b, D):
                for l in b.decode().splitlines():
                    if l[:1] != '#': w = l.split('\t'); D[w[3]] = int(w[2])
            for m in sorted(glob.glob(R+'/MANIFEST*.tsv'), key=os.path.getmtime): times(open(m, 'rb').read(), E)
            for x in I:
                if re.fullmatch(r'MANIFEST\w*\.tsv', name(x)): times(Z.read(x), T)
            for x in I:
                f = safe(name(x))
                with Z.open(x) as s: c += put(s, f'{R}/{f}', T.get(f), E.get(f))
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
                if x.isfile(): f = safe(x.name); c += put(T.extractfile(x), (R+'/' if f.startswith(('out/', 'data/')) else b)+f, int(x.mtime*1e9))
    else:
        s = n.split('_')[0]; d = 'out/views/final' if re.match(r'(hk|gz|sz|mo|zh|fs|pr)_', n) else f'out/final/{s}' if s in ('wall', 'overview', 'hk-harbour', 'guangzhou', 'shenzhen', 'shenzhen-xl', 'macau', 'hk-shatin', 'hk-tuenmun', 'foshan', 'dongguan') else 'out/final'
        os.makedirs(f'{R}/{d}', exist_ok=True); os.replace(p, f'{R}/{d}/{n}'); c = 1
    return c
base = 0
for i, q in enumerate(todo):
    t = time.time(); p = load(q); c = unpack(q, p); base |= kind(q['n']) in ('base', 'complete')
    if os.path.exists(p) and not os.environ.get('KEEP'): os.remove(p)
    with open(F, 'a') as g: g.write(q['n']+'\t'+q['sha']+'\n')
    print(f"{i+1}/{len(todo)} {q['n']}: check sum right, {c} files, {time.time()-t:.0f} s"+(f', {len(kept)} files stay because the ones here are later' if kept else ''), flush=True)
    if kept and kind(q['n']) == 'base': print('   for example', *[os.path.relpath(k, R) for k in kept[:5]])
    kept.clear()
if base: subprocess.run([sys.executable, R+'/configure.py'], check=True)
