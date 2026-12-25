"""dedupe.py: every replaced footprint belongs to exactly one model (best overlap (intersection over union); landmark before city tile)"""
import json
from lsd_build import *
def main():
    J = json.load(open(IDX)); by = {}
    for e in J:
        for r in e.get('replaces') or []: by.setdefault(r, []).append(e)
    D = {k: v for k, v in by.items() if len(v) > 1}; ch = {}
    if not D: print('no double footprints'); return
    o = ov(); at = {k: i for i, k in enumerate(o['ids'])}
    for k, es in D.items():
        g = o['g'][at[k]]; a = [(e.get('kind') != 'tile', (lambda u: round(u.intersection(g).area/max(u.union(g).area, 1), 3))(shapely.union_all(outline(e['lsd']))) if e.get('lsd') else 0., e['slug']) for e in es]; w = max(a)[2]; print(k, 'area', round(g.area), [(x[1], x[2]) for x in a], '->', w)
        for e in es:
            if e['slug'] != w: e['replaces'] = [r for r in e['replaces'] if r != k]; ch[e['slug']] = e
    index_update(list(ch.values()))
if __name__ == '__main__': main()
