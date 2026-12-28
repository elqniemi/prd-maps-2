"""grassroof.py DERIVED_DIR   buildings with grass on the roof (grassroof.json; `csuid` = number of the footprint in the building records of the Lands Department,
`oid` = id in the building data where there is no such number). Called by snapshot.py. Enters the roof material in bld_attr.npy of the frozen inputs:
13  the whole roof is a lawn: mown grass as on the ground, without paths, shrubs or roof boxes
14  ("roof": "park") a mapped park lies on the roof: inside its outline (area class 1) the ground of a park at street level, no roof boxes there; the rest of the roof stays
Writes a new file and swaps it in, so linked copies elsewhere keep their content; a second run changes nothing."""
import json, os, sys
import numpy as np, pyarrow.parquet as pq
A = "/home/user/prd-atlas/"; D = sys.argv[1].rstrip("/") + "/"; L = json.load(open(A + "src/renderer/grassroof.json"))
T = {k: pq.read_table(A + "data/derived/bld_ids.parquet", columns=[k, "i"], filters=[(k, "in", [q[k] for q in L if k in q])]).to_pylist() for k in ("csuid", "oid")}
a = np.load(D + "bld_attr.npy"); n = 0
for q in L:
    k = "csuid" if "csuid" in q else "oid"; r = [t["i"] for t in T[k] if t[k] == q[k]]; m = 14 if q.get("roof") == "park" else 13
    if len(r) != 1: sys.exit(f"{q['name']}: {len(r)} footprints with {k} {q[k]}")
    n += int(a["rmat"][r[0]] != m); a["rmat"][r[0]] = m; print(q["name"], "row", r[0], "roof material", m)
if n: np.save(D + "bld_attr.new.npy", a); os.replace(D + "bld_attr.new.npy", D + "bld_attr.npy")
print(n, "roofs entered")
