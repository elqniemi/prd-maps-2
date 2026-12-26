"""link_items.py: footprint layer <-> models after a change of the Hong Kong meshes. Works on a copy: src/buildings/set_lm.py, then link_check.py --fix (official id first, building coverage second),
then compares with the stations list and swaps bld_items.npy and bld_lm.json in together. NOTE: a later plain run of set_lm.py loses the corrections; run this script instead."""
import csv, json, os, shutil, subprocess, sys, numpy as np
A = '/home/user/prd-atlas/'; R = A+'data/derived/'; W = A+'data/derived/_link/'; os.makedirs(W, exist_ok=True)
for f in ('bld_rings.npy', 'bld_verts.npy', 'bld_tiles.npy', 'bld_ids.parquet'): os.path.exists(W+f) or os.symlink(R+f, W+f)
for f in ('bld_items.npy', 'bld_lm.json'): shutil.copy(R+f, W+f)
sys.path.insert(0, A+'src/buildings'); import set_lm; set_lm.D = W; old = np.load(R+'bld_items.npy', mmap_mode='r'); oldid = json.load(open(R+'bld_lm.json')); set_lm.run()
subprocess.run([sys.executable, A+'src/landmarks_hk/link_check.py', W, '--fix'], check=True)
new = np.load(W+'bld_items.npy'); nid = json.load(open(W+'bld_lm.json')); assert len(new) == len(old) and all((new[c] == old[c]).all() for c in new.dtype.names if c != 'lm')
if '--only' in sys.argv:                                   # a sheet added later: footprints of all other models keep their owner
    t = nid[sys.argv[sys.argv.index('--only')+1]]; keep = (new['lm'] != t) & (old['lm'] != t); print('kept as before', int((keep & (new['lm'] != old['lm'])).sum())); new['lm'][keep] = old['lm'][keep]; np.save(W+'t.npy', new); os.replace(W+'t.npy', W+'bld_items.npy')
ids = {v: k for k, v in nid.items()}; bad = [k for k in oldid if k in nid and oldid[k] != nid[k]]; print('changed model ids', bad[:10], len(bad))
hk = lambda a, d: {k: int((a['lm'] == v).sum()) for k, v in d.items() if k[:8] == 'hk_tile_'}; b, n = hk(old, oldid), hk(new, nid); print('sheet: footprints before -> after'); print('  '.join(f"{k[8:]}: {b.get(k, 0)}->{n[k]}" for k in sorted(n)))
S = list(csv.DictReader(open(A+'data/stations/tiles_hk_rows.csv'))); d = {'same': 0}; ex = []
for r in S:
    g = ids.get(int(new['lm'][int(r['bld_items_row'])]), 'generic'); k = 'same' if g == r['tile_slug'] else 'generic now' if g == 'generic' else 'other sheet' if 'tile' in g else 'landmark'; d[k] = d.get(k, 0)+1; k != 'same' and ex.append((r['bld_items_row'], r['tile_slug'], g))
rows = {int(r['bld_items_row']) for r in S}; sl = {nid[r['tile_slug']] for r in S}; print('stations list', len(S), d, 'additional in ours for the same sheets', int(sum(1 for k in np.nonzero(np.isin(new['lm'], list(sl)))[0] if k not in rows))); json.dump(ex, open(W+'diff_stations.json', 'w')); print(ex[:12])
other = lambda a, d: {k: int((a['lm'] == v).sum()) for k, v in d.items() if k[:3] != 'hk_'}; x, y = other(old, oldid), other(new, nid); ch = {k: (x.get(k, 0), y[k]) for k in y if x.get(k, 0) != y[k]}; print('other regions with changed counts', len(ch), list(ch.items())[:15])
# ids whose footprint is generic again leave `replaces` (the renderer skips by both; lm alone covers all others)
import pyarrow.parquet as pq, pyarrow as pa, pyarrow.compute as pc; sys.path.insert(0, A+'src/landmarks_hk'); import lsd_build as l
J = [e for e in json.load(open(l.IDX))]; T = pq.read_table(W+'bld_ids.parquet', columns=['oid', 'csuid']); R_ = pa.array(sorted({str(r) for e in J for r in e.get('replaces') or []}), pa.string()); g = new['lm'] == 0; free = set()
for c in ('oid', 'csuid'): free |= set(T[c].filter(pa.array(g & pc.is_in(T[c], R_).to_numpy())).to_pylist())
ch = [dict(e, replaces=[r for r in e['replaces'] if r not in free]) for e in J if free & set(e.get('replaces') or []) and ('--only' not in sys.argv or e['slug'] == sys.argv[sys.argv.index('--only')+1])]; print('ids taken out of replaces', len(free), 'in', len(ch), 'models'); assert all(e['id'] == nid[e['slug']] for e in J)
if '--write' in sys.argv: ch and l.index_update(ch); os.replace(W+'bld_items.npy', R+'bld_items.npy'); os.replace(W+'bld_lm.json', R+'bld_lm.json'); print('written')
