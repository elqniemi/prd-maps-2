"""stamp.py FRESH.sig DIR...   Marks finished tiles as up to date with the present inputs without drawing them.
Use it after an exchange of input files that does not concern those tiles (or only by rounding: longer rasters move the origin, which changes the last
bits of heights and so every content hash). Tiles that do show the change are drawn with an explicit tile list and --force before or after.
FRESH.sig = signature of any tile drawn with the present inputs; only tiles of the same scene settings are touched if they carry its code hash,
others keep their own code hash and get the file hash alone."""
import glob, os, sys
f = open(sys.argv[1]).read().split()[1]; n = m = 0
for d in sys.argv[2:]:
    for p in glob.glob(d.rstrip('/') + '/*.sig'):
        q = open(p).read().split()
        if len(q) != 3: continue
        m += 1
        if q[1] != f: q[1] = f; open(p + '.new', 'w').write(' '.join(q) + '\n'); os.replace(p + '.new', p); n += 1
print(n, 'of', m, 'signatures brought up to date')
