"""own.py: footprints that lie under our models without an owner: assign them to the model covering most of them,
if LandsD knows no other building in the rest of the footprint (otherwise the map would lose that building)"""
import glob
from lsd_build import *
def main():
    J = json.load(open(IDX)); D = ld(); o = ov(); own = set()
    for f in glob.glob(OUT+'index*.json'):
        for e in json.load(open(f)): own |= set(e.get('replaces') or [])
    G = []; S = []; have = set()
    for e in J:
        for i in (e.get('lsd') or []) if e.get('kind') != 'tile' else e['facade']['photo']+e['facade']['sampled']:
            have.add(i[1:11])
            for r in D.get(i[1:11], []):
                if r[7] is not None and i[0] == 'B': G.append(shapely.make_valid(r[7])); S.append(e['slug'])
    X = [(r[7], r[2]) for k, rs in D.items() if k not in have for r in rs if r[1] in ('Tower', 'Podium') and r[7] is not None]
    U = shapely.STRtree(G); V = shapely.STRtree([x[0] for x in X]); add = {}
    for i, g in enumerate(o['g']):
        if o['ids'][i] in own: continue
        g = shapely.make_valid(g); q = U.query(g, predicate='intersects')
        if not len(q): continue
        p = {}
        for k in q: p[S[k]] = p.get(S[k], 0)+G[k].intersection(g).area
        a = shapely.union_all([G[k] for k in q]).intersection(g).area
        if a < .35*g.area: continue
        b = sum(shapely.make_valid(X[k][0]).intersection(g).area for k in V.query(g, predicate='intersects')); w = max(p, key=p.get); ok = b < .08*g.area
        print(o['ids'][i], 'area', round(g.area), 'ours %.2f' % (a/g.area), 'other LandsD buildings %.2f' % (b/g.area), w if ok else 'kept (other buildings inside)')
        if ok: add.setdefault(w, []).append(o['ids'][i])
    es = [dict(e, replaces=(e.get('replaces') or [])+add[e['slug']]) for e in J if e['slug'] in add]
    if es: index_update(es)
    print('assigned', sum(map(len, add.values())))
if __name__ == '__main__': main()
