#!/usr/bin/env python3
"""configure.py            sets the folder of this file as the root everywhere (the archive holds the token /PRDROOT instead of a path), makes the work folders and restores the file times.
                        Run it once after unpacking, and again after moving the folder. The path must not contain spaces.
configure.py verify     compares every file with MANIFEST.tsv and the lists of the other packages (MANIFEST_NAME.tsv; for a file in two lists the newest one counts); files that carry the root are compared as if they still had the token
configure.py reset      puts the token back"""
import glob, hashlib, os, re, sys
R = os.path.dirname(os.path.realpath(__file__)); T = '/PRDROOT'; F = R+'/.root'; mode = sys.argv[1] if len(sys.argv) > 1 else 'set'; os.chdir(R)
if not re.fullmatch(r'[A-Za-z0-9_./+-]+', R): sys.exit(f'please use a folder without spaces or special characters: {R}')
old = open(F).read().strip() if os.path.exists(F) else T; L = sorted({l for q in glob.glob('paths*.lst') for l in open(q).read().split('\n') if l})
D = {}      # packages in the order in which they were made
for q in sorted(glob.glob('MANIFEST*.tsv'), key=os.path.getmtime):
    for l in open(q, encoding='utf8'):
        if l[0] != '#': w = l.rstrip('\n').split('\t'); D[w[3]] = w
M = list(D.values())
def put(a, b):
    for f in L:
        if not os.path.exists(f): continue
        s = open(f, 'rb').read(); t = s.replace(a.encode(), b.encode()); q = os.stat(f)
        if t != s:
            with open(f, 'r+b') as g: g.write(t); g.truncate()
            os.utime(f, ns=(q.st_mtime_ns, q.st_mtime_ns))      # the time says who changed a file last (fetch.py)
def times():
    for h, n, t, f in M:
        if os.path.exists(f): os.utime(f, ns=(int(t), int(t)))
if mode == 'verify':
    P = set(L); bad = miss = 0
    for h, n, t, f in M:
        if not os.path.exists(f): miss += 1; continue
        if f in P: d = hashlib.sha256(open(f, 'rb').read().replace(old.encode(), T.encode())).hexdigest()
        else:
            s = hashlib.sha256()
            with open(f, 'rb') as g:
                while b := g.read(1 << 20): s.update(b)
            d = s.hexdigest()
        if d != h: bad += 1; print('different:', f)
    print(len(M), 'files listed,', bad, 'different,', miss, 'not here'); sys.exit(bad > 0)
if mode == 'reset': put(old, T); os.path.exists(F) and os.remove(F); times(); sys.exit('token restored')
put(T, R)      # also after a later package was added
if old not in (T, R): put(old, R)
open(F, 'w').write(R+'\n')
for d in 'data/locks/queue_12 data/locks/queue_s data/tmp_renderer data/tmp_lumen data/tmp_views data/tmp_carto data/tmp_ground data/work/stn data/work/lhk out/tiles out/final out/stations/raw out/views'.split(): os.makedirs(d, exist_ok=True)
def link(a, b):   # the same download is used by both projects and lies here once
    if os.path.exists(a) and not os.path.lexists(b): os.makedirs(os.path.dirname(b), exist_ok=True); os.symlink(os.path.relpath(a, os.path.dirname(b)), b)
for a, b in (('data/raw/osm/prd.osm.pbf', 'metro-map/data/prd.osm.pbf'), ('data/raw/terrain/ov_water.parquet', 'metro-map/data/ov_water.parquet'), ('data/raw/terrain/ov_division_area.parquet', 'metro-map/data/ov_division_area.parquet'), ('metro-map/data/ov_division.parquet', 'metro-map/v2/src/data/ov_division.parquet'), ('metro-map/data', 'metro-map/data/work/data')): link(a, b)
if old == T: times()      # only once: later changes keep their time
print('root folder:', R)
