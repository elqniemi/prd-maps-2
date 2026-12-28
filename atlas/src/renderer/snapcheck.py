"""Does the input folder of the map renderer hold the state the delivered tiles were drawn from?
python3 snapcheck.py            compares the files that snapshot.py corrects, takes from data/models_map/ or data/tex/, or finds prepared, with snap_sums.txt; exit code 1 if one differs
python3 snapcheck.py --write    writes snap_sums.txt from the present folder: all files there that are not the same in data/derived, data/stations/mesh or data/models,
                                also not in data/staging_edge
Files of derived that are plain copies stand there with `-`: only looked for, `configure.py verify` checks their content. Station meshes are compared by their arrays, because another zlib packs them differently."""
import filecmp, hashlib, os, sys
import numpy as np
A = "/home/user/prd-atlas/"; S = A + "data/tmp_renderer/snap/"; L = A + "src/renderer/snap_sums.txt"
SRC = {"derived": ["data/staging_edge/", "data/derived/"], "mesh": ["data/stations/mesh/"], "models": ["data/models/"]}
def total(f):
    h = hashlib.sha256()
    if f.endswith(".npz"):
        z = np.load(f)
        for k in sorted(z.files): a = z[k]; h.update(f"{k} {a.dtype.str} {a.shape}\n".encode()); h.update(np.ascontiguousarray(a).tobytes())
    else:
        with open(f, "rb") as g:
            while b := g.read(1 << 22): h.update(b)
    return h.hexdigest()
def plain(d, n):
    p = S + d + "/" + n
    for q in SRC[d]:
        if os.path.exists(A + q + n): return os.path.samefile(p, A + q + n) or filecmp.cmp(p, A + q + n, False)      # the first one is the one that counts
    return False
if "--write" in sys.argv:
    l = [f"{'-' if plain(d, n) else total(S + d + '/' + n)}  {d}/{n}\n" for d in SRC for n in sorted(os.listdir(S + d)) if not n.endswith(".lock") and (d == "derived" or not plain(d, n))]
    open(L, "w").writelines(l); print(len(l), "files written to", L)
else:
    bad = 0; l = [q.split() for q in open(L)]
    for h, n in l:
        if not os.path.exists(S + n) or h != "-" and total(S + n) != h: bad += 1; print("different:" if os.path.exists(S + n) else "missing:", n)
    print(sum(h != "-" for h, _ in l), "corrected and prepared files compared,", len(l), "looked for,", bad, "not as for the delivered tiles"); sys.exit(bad > 0)
