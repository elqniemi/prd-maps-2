"""cache_limit.py [MB]   Keeps the prepared 3D models (snap/cache/bake/*.msh) below a limit, default 1000 MB: those not used for the longest time go first,
files that a running program has open stay. They are prepared again when a tile needs them. The unpacked rasters (*.ras) are not touched, every run reads them."""
import glob, os, sys
D = '/home/user/prd-atlas/data/tmp_renderer/snap/cache/bake/'; L = float(sys.argv[1] if len(sys.argv) > 1 else 1000)*1e6; op = set()
for p in glob.glob('/proc/[0-9]*/maps'):
    try: op |= {l.split(None, 5)[5].strip() for l in open(p) if '/cache/bake/' in l}
    except OSError: pass
F = sorted((max(s.st_atime, s.st_mtime), s.st_size, f) for f in glob.glob(D+'*.msh') if os.path.exists(f) for s in [os.stat(f)]); t = sum(q[1] for q in F); n = 0; a = t
for _, s, f in F:
    if t <= L: break
    if f not in op: os.remove(f); t -= s; n += 1
print(f'prepared models {a/1e6:.0f} MB, {n} removed, now {t/1e6:.0f} MB, limit {L/1e6:.0f}')
