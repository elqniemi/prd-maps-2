"""code.py REPO [--go] : takes newer programs from a clone of the repository into this project folder. Without --go it only shows what differs.
In the repository the paths stand as neutral ones; here they become the folder of this project. Files that exist only here stay. Run configure.py before."""
import os, re, sys
A = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))); sys.path.insert(0, A+'/src/pack'); import clean
if len(sys.argv) < 2 or not os.path.isdir(sys.argv[1]+'/atlas/src'): sys.exit(__doc__)
if not os.path.exists(A+'/.root'): sys.exit('run configure.py first')
Q = sys.argv[1].rstrip('/'); go = '--go' in sys.argv; T = [('atlas/src', 'src'), ('atlas/docs', 'docs'), ('metro-map/src', 'metro-map/v2/src/src'), ('metro-map/v1', 'metro-map/src')]
U = '/home/'+'user/'; W = [(U+'generated-hk-twin-game', A+'/data/raw/hktwin/packs'), (U+'metro-map', A+'/metro-map'), (U+'prd-atlas', A)]; H = [(q.encode(), z.encode()) for q, z in W]
def here(n, b):
    if not n.endswith(clean.TEXT) or n.startswith('src/pack/') or n == 'src/handover/code.py': return b      # these hold the neutral paths on purpose
    if n.startswith('metro-map/'): b = b.replace(b'/tmp/prd/data', (A+'/metro-map/data').encode()).replace(b'/tmp/prd/fonts', (A+'/metro-map/v2/src/fonts').encode()).replace(b'/tmp/prd', (A+'/metro-map/data/work').encode())
    else: b = b.replace(b'/tmp/prd/data/ov_division_area.parquet', (A+'/data/raw/terrain/ov_division_area.parquet').encode()).replace(b'/tmp/prd', (A+'/data/work').encode())
    for q, z in H: b = b.replace(q, z)
    for q, z in clean.PATCH.get(n, []): b = b.replace(q.encode(), z.encode()) if b.count(q.encode()) == 1 else b
    return b
new = ch = 0; L = []
for s, d in T:
    for r, ds, F in os.walk(f'{Q}/{s}'):
        for f in sorted(F):
            p = f'{r}/{f}'; n = f'{d}/{os.path.relpath(p, f"{Q}/{s}")}'
            b = here(n, open(p, 'rb').read()); o = open(f'{A}/{n}', 'rb').read() if os.path.exists(f'{A}/{n}') else None
            if A.encode() in b: L.append(n)
            if o == b: continue
            new += o is None; ch += o is not None; print('new     ' if o is None else 'changed ', n)
            if go:
                os.makedirs(os.path.dirname(f'{A}/{n}'), exist_ok=True); open(f'{A}/{n}.new', 'wb').write(b); os.chmod(f'{A}/{n}.new', os.stat(p).st_mode & 0o777); os.replace(f'{A}/{n}.new', f'{A}/{n}')
                if n.startswith('src/pack/files/') and n.count('/') == 3: t = f'{A}/{f}'; open(t, 'wb').write(b); os.chmod(t, os.stat(p).st_mode & 0o777)      # these stand at the top of the project
if go: open(A+'/paths_repo.lst', 'w').write('\n'.join(L)+'\n')
print(new, 'new,', ch, 'changed', '- taken over' if go else '- nothing written yet, add --go')
