"""Railway station halls without a model of their own -> src/renderer/halls.json: the structured roof of tile.rs / shade.rs follows it.
Halls: buildings mapped as train_station with an outline over 8,000 m2 and a flat roof, extruded by the renderer, within 300 m of a station of rail.json; without depots and without
Hong Kong, whose official outlines are malls and housing podiums above the stations. The direction is that of the mapped tracks inside the outline (else within 150 m),
skylights lie over the gaps of 7 to 32 m between neighbouring tracks (island platforms), as far as both tracks run under the roof. Spacing of ribs, widths and heights are rules, not surveyed."""
import glob, json, math, os, re
import numpy as np, pyarrow.parquet as pq, shapely
from shapely.geometry import LineString, Polygon
from shapely.strtree import STRtree
A = '/home/user/prd-atlas/'; D = A + 'data/derived/'
cls = {r['oid']: r['name'] for p in glob.glob(A + 'data/raw/buildings*/blk/ov_*.parquet') for r in pq.read_table(p, columns=['oid', 'class', 'name', 'area'], filters=[('area', '>', 7000)]).to_pylist() if r['class'] == 'train_station'}
ids = pq.read_table(D + 'bld_ids.parquet', columns=['oid', 'i', 'csuid']); I = np.load(D + 'bld_items.npy', mmap_mode='r'); R = np.load(D + 'bld_rings.npy', mmap_mode='r'); V = np.load(D + 'bld_verts.npy', mmap_mode='r')
ph = json.load(open(D + 'rail.json'))['phys']; P = np.load(D + 'rail_phys.npy', mmap_mode='r'); L = []
for q in ph:
    if q['status'] == 'P' or q['nv'] < 2: continue
    L.append(LineString(P[q['v0']:q['v0'] + q['nv'], :2].astype(float)))
S = np.array([q['xy'] for q in json.load(open(D + 'rail.json'))['stations']], float); tree = STRtree(L); out = {}; stat = []
for oid, i, hk in zip(ids['oid'].to_pylist(), ids['i'].to_pylist(), ids['csuid'].to_pylist()):
    if oid not in cls or hk or re.search('库|停车|车辆|段$', cls[oid] or ''): continue
    q = I[i]
    if q['lm'] or q['roof'] or q['h'] < 6: continue
    ring = lambda k: V[R[k][0]:R[k][0] + R[k][1]].astype(float)
    p = Polygon(ring(int(q['ring0'])), [ring(int(q['ring0']) + k) for k in range(1, int(q['nring'])) if R[int(q['ring0']) + k][1] > 2]).buffer(0)
    if p.area <= 8000 or np.hypot(*(S - [p.centroid.x, p.centroid.y]).T).min() > 300: continue
    ins = [(k, L[k].intersection(p)) for k in tree.query(p, predicate='intersects')]; near = ins if sum(g.length for _, g in ins) > 60 else [(k, L[k].intersection(p.buffer(150))) for k in tree.query(p.buffer(150), predicate='intersects')]
    seg = [np.diff(np.array(s.coords), axis=0) for _, g in near for s in shapely.get_parts(g) if s.geom_type == 'LineString']; seg = np.concatenate(seg) if seg else np.zeros((0, 2)); l = np.hypot(*seg.T) if len(seg) else np.zeros(0)
    if l.sum() > 60:
        t = np.arctan2(seg[:, 1], seg[:, 0]); a = 0.5 * math.atan2((l * np.sin(2 * t)).sum(), (l * np.cos(2 * t)).sum())
    else:
        r = np.array(p.minimum_rotated_rectangle.exterior.coords); e = np.diff(r, axis=0); e = e[np.argmax(np.hypot(*e.T))]; a = math.atan2(e[1], e[0])
    c = p.centroid; dx, dy = math.cos(a), math.sin(a); T = []
    for k, g in ins:
        for s in shapely.get_parts(g):
            if s.geom_type != 'LineString' or s.length < 40: continue
            w = np.array(s.coords) - [c.x, c.y]; u = w @ [dx, dy]; v = w @ [-dy, dx]
            if np.ptp(u) < 0.9 * s.length: continue
            o = np.argsort(u); T.append((float(np.interp(0.5 * (u.min() + u.max()), u[o], v[o])), float(u.min()), float(u.max())))
    T.sort(); sky = []
    for (v0, a0, b0), (v1, a1, b1) in zip(T, T[1:]):
        lo, hi = max(a0, a1), min(b0, b1)
        if 7 <= v1 - v0 <= 32 and hi - lo > 50 and p.contains(shapely.Point(c.x + dx * (lo + hi) / 2 - dy * (v0 + v1) / 2, c.y + dy * (lo + hi) / 2 + dx * (v0 + v1) / 2)): sky.append([round((v0 + v1) / 2, 1), round(lo, 1), round(hi, 1), round(min(3.2, 0.22 * (v1 - v0)), 1)])
    r = np.array(p.exterior.coords) - [c.x, c.y]; n = np.ptp(r @ [dx, dy]); out[str(i)] = {'x': round(c.x, 2), 'y': round(c.y, 2), 'dx': round(dx, 5), 'dy': round(dy, 5), 'pitch': round(n / max(1, round(n / 15)), 2), 'sky': sky}; stat.append((round(p.area), cls[oid], round(float(q['h']), 1), len(T), len(sky)))
f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'halls.json'); open(f + '.new', 'w').write('{\n' + ',\n'.join(f'"{k}": {json.dumps(v)}' for k, v in out.items()) + '\n}\n'); os.replace(f + '.new', f)
stat.sort(reverse=True, key=lambda s: s[0]); print(len(out), 'halls,', sum(s[4] > 0 for s in stat), 'with skylights,', sum(s[3] == 0 for s in stat), 'without tracks inside'); print(*stat, sep='\n')
