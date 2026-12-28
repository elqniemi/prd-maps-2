"""clean.py: text files as they leave this folder. Fixed paths become the token /PRDROOT (pack) or neutral paths (git), private names and notes about the working environment go out.
clean(name, data, mode) returns the new bytes; name = path relative to the project folder, mode = 'pack' or 'git'. PATCH holds the few changes that exist only in the packed copy.
clean.py git FOLDER cleans the text files of a git clone in place. The private names stand in pack_private.json in the project folder, which is never packed."""
import json, os, re, sys
A = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); ROOT = '/PRDROOT'
P = json.load(open(A+'/pack_private.json')) if os.path.exists(A+'/pack_private.json') else None
TEXT = ('.py', '.sh', '.rs', '.toml', '.md', '.txt', '.js', '.css', '.html', '.json', '.lock', '.csv', '.geojson', '.glsl', '.hpp')
WORDS = [(re.compile(r"[Tt]he us[e]r's (?:own )?(Hong Kong project|project|compact)"), lambda m: ('T' if m[0][0] == 'T' else 't')+'he '+m[1]), (re.compile(r"the ground ag[e]nt's strips"), lambda m: 'the strips of the ground module')]
PATCH = {
 'src/renderer/snapshot.py': [('    if f.startswith((H, M + "hk_"', '    if os.environ.get("SNAP_LINK"):   # symbolic links instead of copies: saves about 5 GB; the inputs must not change during a run\n        os.symlink(f, t + ".new"); os.replace(t + ".new", t); return\n    if f.startswith((H, M + "hk_"')],
}
def spec(s):
    """the design specification without the notes on machine, network and working order"""
    o = []; skip = False
    for l in s.splitlines(True):
        if l.startswith(('- ', '#')) or not l.strip(): skip = False
        if re.match(r"- (Machine|Network|Don.t write)", l): skip = True
        if skip or l.startswith('## Module owners') or re.search(r'\bagents?\b', l): continue
        o.append(l)
    return ''.join(o)
def clean(name, data, mode='pack'):
    if not name.endswith(TEXT): return data
    if P is None:      # an unpacked copy: configure.py has written its folder into the files, here the token comes back
        r = open(A+'/.root').read().strip() if os.path.exists(A+'/.root') else ''; return data.replace(r.encode(), ROOT.encode()) if r else data
    s = data.decode('utf8', 'surrogateescape'); s0 = s
    if name == 'SPEC.md': s = spec(s)
    if name == 'docs/hktwin.md': s = s.replace('own project generated-hk-twin-game', f"own project generated-hk-twin-game ({P['twin_url']})", 1)
    if mode == 'pack':
        W = P['scratch']; s = s.replace(W+'/data/ov_division_area.parquet', ROOT+'/data/raw/terrain/ov_division_area.parquet')
        if name.startswith('metro-map/src/'): s = s.replace(W+'/data', ROOT+'/metro-map/data').replace(W+'/fonts', ROOT+'/metro-map/v2/src/fonts').replace(W, ROOT+'/metro-map/data/work')
        for a, b in ((P['twin'], ROOT+'/data/raw/hktwin/packs'), (P['scratch'], ROOT+'/data/work'), (P['home']+'/metro-map', ROOT+'/metro-map'), (P['home']+'/prd-atlas', ROOT)): s = s.replace(a, b)
        for a, b in PATCH.get(name, []):
            if s.count(a) != 1: raise SystemExit(f'{name}: the place for a change of the packed copy was not found once')
            s = s.replace(a, b)
        s = re.sub(r'/tmp/cl[a]ude-\d+(?:/[\w.-]+)*', ROOT+'/data/work/tmp', s)
        s = re.sub(r'([?&]key=)[A-Za-z0-9%_-]{12,}', r'\1', s)      # access key in the download links of the Lands Department index files
    else:
        s = s.replace(P['twin'], P['home']+'/generated-hk-twin-game').replace(P['scratch'], '/tmp/prd')
    for r, f in WORDS: s = r.sub(f, s)
    return data if s == s0 else s.encode('utf8', 'surrogateescape')
def leaks(name, data):
    """private names left in a file: [(pattern, position)]"""
    if P is None: return []
    o = []
    for q in P['forbidden']+(P['forbidden_text'] if name.endswith(('.md', '.py', '.sh', '.rs', '.txt', '.js', '.html')) else []):
        for m in re.finditer(q.encode(), data, re.I): o.append((q, m.start())); break
    return o
if __name__ == '__main__':
    R = os.path.realpath(sys.argv[2]); assert sys.argv[1] == 'git' and os.path.isdir(R+'/.git'), 'usage: clean.py git FOLDER'
    n = 0
    for sub, pre in (('atlas/src', 'src/'), ('atlas/docs', 'docs/'), ('metro-map', 'metro-map/')):
        for d, ds, fs in os.walk(f'{R}/{sub}'):
            for f in fs:
                p = f'{d}/{f}'; a = open(p, 'rb').read(); b = clean(pre+os.path.relpath(p, f'{R}/{sub}'), a, 'git')
                if a != b: open(p, 'wb').write(b); n += 1; print('cleaned', os.path.relpath(p, R))
    print(n, 'files cleaned')
