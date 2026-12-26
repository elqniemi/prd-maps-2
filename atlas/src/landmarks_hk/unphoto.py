"""unphoto.py: takes facade photographs of a building site off finished buildings of a tile; the official mesh stays as it is, vertex by vertex.
International Gateway Centre (sheet 11-NW-24C, pages 2 and 3): the official photographs show the unfinished building with rough decks and hoardings, while the
geometry is the finished shape. Walls become glass with procedural windows (m 7), decks and roofs plain light grey, as on tiles without photographs."""
import json, os, numpy as np, lsd_build as l
A = '/home/user/prd-atlas/data/models/'; JOBS = {'hk_tile_11_nw_24c': ((2, 3), ['B349971856402063A1', 'B350091844502063A0'])}
for s, (pages, ids) in JOBS.items():
    a = dict(np.load(A+s+'.npz')); k = np.isin(a['ti'], pages)
    if not k.any(): print(s, 'already done'); continue
    t = a['v'][a['f'][k]].astype(float); n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); nz = n[:, 2]/np.maximum(np.linalg.norm(n, axis=1), 1e-9); z = t[..., 2].mean(1)
    c = np.empty((k.sum(), 3), 'u1'); c[:] = (148, 163, 175); c[nz > .5] = (196, 197, 195); c[(nz > .5) & (z < 45)] = (187, 184, 176); c[(z > 146) & (abs(nz) < .5)] = (205, 209, 211)
    a['c'][k] = c; a['m'][k] = np.where((abs(nz) < .5) & (z < 146), 7, 0).astype(a['m'].dtype); a['ti'][k] = -1; a['uv'][k] = 0
    np.savez_compressed(A+s+'.new.npz', **a); os.replace(A+s+'.new.npz', A+s+'.npz'); j = json.load(open(A+'index_hk.json'))
    for e in j:
        if e['slug'] == s: f = e['facade']; f['photo'] = sorted(set(f['photo'])-set(ids)); f['sampled'] = sorted(set(f['sampled']) | set(ids)); l.index_update([e]); print(s, int(k.sum()), 'faces')
