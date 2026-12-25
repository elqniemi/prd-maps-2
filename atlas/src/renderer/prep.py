"""Small preparation step: data/derived/bld_ids.parquet (oid) -> data/tmp_renderer/bld_ids.npy, 16 raw uuid bytes per building item.
Needed so that footprints listed in `replaces` of the landmark index are skipped. Re-run when the building arrays change."""
import sys, os, numpy as np, pyarrow.parquet as pq
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); from common.proj import A
f = pq.ParquetFile(A + "/data/derived/bld_ids.parquet"); n = f.metadata.num_rows; O = np.zeros((n, 16), "u1"); k = 0; tr = np.full(256, 255, "u1")
for i, c in enumerate(b"0123456789abcdef"): tr[c] = i
for i, c in enumerate(b"ABCDEF"): tr[c] = 10 + i
for b in f.iter_batches(batch_size=500000, columns=["oid", "i"]):
    s = np.array([(x or "").encode()[:36].ljust(36, b" ") for x in b["oid"].to_pylist()], "S36"); u = s.view("u1").reshape(len(s), 36); h = tr[np.delete(u, [8, 13, 18, 23], 1)]; ok = (h < 16).all(1)
    O[b["i"].to_numpy()[ok]] = (h[ok, ::2] << 4 | h[ok, 1::2]); k += ok.sum()
np.save(A + "/data/tmp_renderer/bld_ids.npy", O); print(n, "items,", k, "with uuid")
