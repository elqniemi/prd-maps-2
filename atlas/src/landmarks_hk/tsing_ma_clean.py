"""tsing_ma_clean.py: Tsing Ma Bridge without the loose lamp boxes beside the main cables (decoration by rule, up to 4 m off the cable; the cables stay floodlit)
and with plain light grey saddle covers on the tower heads instead of a torn photograph.
Tower legs and cross beams get one light grey concrete: the photograph is teal on almost half of the west tower and brown on the beams. All other faces of the official mesh stay as they are."""
import os, numpy as np
P = '/home/user/prd-atlas/data/models/hk_tsing_ma_bridge.npz'; a = dict(np.load(P)); t = a['v'][a['f']].astype(float); n = len(a['f'])
h = (t[..., 2].min(1) > 192.5) & (a['ti'] >= 0); a['c'][h] = (204, 208, 209); a['uv'][h] = 0; a['ti'][h] = -1
hd = t[t[..., 2].min(1) > 180].mean(1); W, E = hd[hd[:, 0] < 0][:, :2].mean(0), hd[hd[:, 0] > 0][:, :2].mean(0); u = (E-W)/np.linalg.norm(E-W); n2 = np.array([-u[1], u[0]]); tw = np.zeros(n, bool)
for c in (W, E): q = t[..., :2]-c; tw |= (abs(q@u).max(1) < np.where(t[..., 2].max(1) < 56, 15, 11)) & (abs(q@n2).max(1) < 27) & ((t[..., 2].min(1) > 90) | ((t[..., 2].max(1) < 56) & (t[..., 2].max(1) > 6) & (abs(q@n2).min(1) > 8) & (np.ptp(t[..., 2], axis=1) > 3)) | ((t[..., 2].max(1) > 6) & (abs(q@n2).min(1) > 12.5) & (np.ptp(t[..., 2], axis=1) > 8)))
tw &= (a['ti'] >= 0) & ~h; a['c'][tw] = (196, 196, 191); a['uv'][tw] = 0; a['ti'][tw] = -1; print('tower faces plain', int(tw.sum()), 'centres', W.round(), E.round())
lamp = (a['m'] == 3) & (a['ti'] < 0) & ((t.max(1)-t.min(1)).max(1) < 1.2) & (a['e'].max(1) > 0)
for k in ('f', 'c', 'm', 'uv', 'ti', 'e'): a[k] = a[k][~lamp]
if lamp.any(): a['nx'] = np.array(0)
np.savez_compressed(P+'.new.npz', **a); os.replace(P+'.new.npz', P); print('lamp faces removed', int(lamp.sum()), 'head faces plain', int(h.sum()), 'of', n)
