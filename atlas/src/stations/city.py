"""Streets, pavements, trees and real buildings on the ground block of a station plate"""
import numpy as np, shapely, os, re, json, functools, unicodedata
from mesh import *; from ground import *; import dress as D, hkstreets as Hs, cnstreets as Cs
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
MAJ = ('motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link')
def clipz(v, f, zmax):
    """triangles cut off at zmax"""
    t = v[f]; k = t[:, :, 2]; allin = (k <= zmax).all(1); out = [t[allin]]; src = [np.flatnonzero(allin)]
    for i in np.flatnonzero(~allin & (k < zmax).any(1)):
        p = t[i]; q = []
        for a, b in zip(p, np.roll(p, -1, 0)):
            if a[2] <= zmax: q.append(a)
            if (a[2] <= zmax) != (b[2] <= zmax): w = (zmax-a[2])/(b[2]-a[2]); q.append(a+(b-a)*w)
        for j in range(1, len(q)-1): out.append(np.array([[q[0], q[j], q[j+1]]])); src.append([i])
    return np.concatenate(out), np.concatenate(src).astype(int)
def section(v, f, z, close=False, inner=False):
    """closed outline of a mesh cut at height z"""
    t = v[f]; k = t[:, :, 2] <= z; S = []
    for p, q in zip(t[k.any(1) & ~k.all(1)], k[k.any(1) & ~k.all(1)]):
        c = [p[i][:2]+(p[j][:2]-p[i][:2])*(z-p[i][2])/(p[j][2]-p[i][2]) for i, j in ((0, 1), (1, 2), (2, 0)) if q[i] != q[j]]
        if len(c) == 2 and np.linalg.norm(c[0]-c[1]) > 1e-3: S.append(LineString(np.round(c, 2)))
    if not S: return Polygon()
    if close:                                                      # shells without their party wall: the outline is closed between its open ends
        P = np.round(np.array([s.coords for s in S]).reshape(-1, 2), 1); u, c = np.unique(P, axis=0, return_counts=True); o = u[c % 2 == 1]
        if 1 < len(o) < 60:
            d = np.linalg.norm(o[:, None]-o[None], axis=2)+np.eye(len(o))*1e9
            while len(o) > 1 and d.min() < 1e8: i, j = np.unravel_index(d.argmin(), d.shape); S.append(LineString([o[i], o[j]])); d[[i, j]] = 1e9; d[:, [i, j]] = 1e9
        S = [shapely.snap(x, shapely.multipoints(u), .12) for x in S]
    pg = [p for p in shapely.ops.polygonize(shapely.union_all(S, grid_size=.05)) if p.area > .5]; g = unary_union(pg+[Polygon()]).buffer(.05)
    if inner: return [Polygon(p.exterior) for p in pg if p.area > 20 and p.area < .5*g.area and unary_union([g]).buffer(-3).contains(p)]
    return MultiPolygon([Polygon(p.exterior) for p in polys(g)])
def lo_glaze(Q, own, dk, zb): return (np.array([q[3] for q in Q]+[0.])+(dk if len(dk) == len(Q)+1 else 0.))[own]-zb
def empties(S, block, path, keep):
    """plots inside the block whose building is not drawn, larger than a forecourt: taken off the outline"""
    sv = unary_union(list(Hs.polygons(S, block).values())+[Polygon()])
    if sv.area < .06*block.area: return Polygon()
    GG, T = ctx(path) if path and os.path.exists(path) else ([], None); w = shapely.affinity.translate(block, S['ox'], S['oy']); g = [shapely.affinity.translate(GG[i][0], -S['ox'], -S['oy']) for i in (T.query(w) if T is not None else []) if 'highway' not in GG[i][1] and 'building' not in GG[i][1] and 'building:part' not in GG[i][1] and GG[i][1].get('natural') != 'coastline' and GG[i][0].geom_type != 'LineString']
    grn = unary_union(g+[Polygon()]).intersection(block); lm = landmarks(); off = lambda it: bool(it['lm']) and int(it['lm']) in lm and lm[int(it['lm'])].get('kind') != 'tile'; B = [q.buffer(4) for i, q, it in buildings(S, block) if q.intersection(block).area > (.34 if off(it) else .62)*q.area]
    dr = unary_union([q.intersection(block) for i, q, it in buildings(S, block) if q.area > 60 and 0 < q.intersection(block).area <= (.34 if off(it) else .62)*q.area]+[Polygon()]).buffer(.5).difference(keep.buffer(-5)); e = block.difference(unary_union([sv.buffer(1.5), grn, veg(S, block, grn), keep, *B])); return MultiPolygon([p for p in polys(unary_union([e.buffer(-4).buffer(4.5), dr])) if p.area > 90])
def heights(S, I, lifts, block, H, vf, E, phi):
    """a tower stays whole unless that saves much: it is cut only where more than 25 m and a quarter of it would go and the plate would otherwise grow by more than a quarter, or where it would stand before the station. Cut neighbours share one level"""
    sp, cp = np.sin(np.radians(phi)), np.cos(np.radians(phi)); xy = lambda g: np.vstack([np.array(p.exterior.coords)[:, :2] for p in polys(g)]); far = lambda q, h: (xy(q[1])@vf).max()*sp+(q[3]*E+h)*cp
    b = np.array(block.exterior.segmentize(8).coords)[:, :2]; lo = (b@vf).min()*sp+(min([l['z'] for l in S['levels']]+[float(H(b).min())])-2.5)*E*cp; full = lambda q: (*q[:4], float(q[2]['h']), float(q[2]['h']), *q[6:]); short = lambda q: q[5] < float(q[2]['h'])-.5
    I = [full(q) if short(q) and lifts.get(int(q[0])) and float(q[2]['h'])-q[5] <= max(25., .25*float(q[2]['h'])) else q for q in I]
    top = max([((b@vf)*sp+H(b)*E*cp).max()]+[far(q, q[5]) for q in I if q[5] > 2]); lim = lo+1.25*(top-lo)
    c = [j for j, q in enumerate(I) if short(q) and q[5] > 9]
    if c:                                                              # neighbours are decided together: all whole, or all cut in one section plane
        ij = shapely.STRtree([I[j][7] for j in c]).query([I[j][7] for j in c], predicate='dwithin', distance=90.); cc = connected_components(coo_matrix((np.ones(ij.shape[1]), ij), shape=(len(c), len(c))), False)[1]
        for n in np.unique(cc):
            m = [c[k] for k in np.flatnonzero(cc == n)]; z = min(I[j][3]+I[j][5] for j in m); up = all(lifts.get(int(I[j][0])) and far(I[j], float(I[j][2]['h'])) <= lim for j in m)
            for j in m: q = I[j]; I[j] = full(q) if up else (*q[:4], min(q[4], z-q[3]), z-q[3], *q[6:])
    return I
def city(M, S, vf, H, G, block, E, phi, path, cap=60., rng=None, glass_ids=None):
    vf = np.asarray(vf); rng = rng or np.random.default_rng(3); M.part = 13; roads = dict(m=[], s=[], w=[], g=[]); cl = []; NM = {}
    GG, T = ctx(path) if path and os.path.exists(path) else ([], None); w = shapely.affinity.translate(block, S['ox'], S['oy'])
    for i in (T.query(w) if T is not None else []):
        g, t = GG[i]; g = shapely.affinity.translate(g, -S['ox'], -S['oy'])
        if 'highway' in t:
            if t['highway'] not in RW or t.get('tunnel') in ('yes', 'building_passage') or t.get('layer', '0').startswith('-') or g.geom_type != 'LineString' or t.get('bridge') in ('yes', 'viaduct'): continue
            if t.get('name'): zh = t.get('name:zh') or t['name']; NM.setdefault((zh, t.get('name:en', '')), []).append((g, t['highway'] in MAJ))
            m = t['highway'] in MAJ; n = float(t['lanes']) if t.get('lanes', '').isdigit() else None; wd = n*3.3 if n else RW[t['highway']]; roads['m' if m else 's'].append(g.buffer(wd/2, cap_style='round', quad_segs=4))
            if m or t['highway'] in ('residential', 'unclassified'): cl.append((g, wd, n or 2, t.get('oneway') == 'yes'))
        elif t.get('natural') == 'water': roads['w'].append(g if g.geom_type != 'LineString' else g.buffer(.1))
        elif 'building' not in t and 'building:part' not in t and t.get('natural') != 'coastline' and g.geom_type != 'LineString': roads['g'].append(g)
    U = lambda k: unary_union(roads[k]) if roads[k] else Polygon(); ix = lambda a, b: MultiPolygon(polys(shapely.intersection(a, b, grid_size=.005))); df = lambda a, b: MultiPolygon(polys(shapely.difference(a, b, grid_size=.005)))
    CN = Cs.layers(S, block) if S.get('reg') == 'SC' else None; roads['w'] += CN['water'] if CN else []; roads['g'] += CN['green'] if CN else []; maj, mnr, wat, grn = U('m'), U('s'), U('w'), U('g'); carr = MultiPolygon(polys(unary_union([maj, mnr]).buffer(2).buffer(-2))); R = ix(carr, G); W = ix(df(wat, carr), G); L = df(G, unary_union([R, W])); V = ix(grn, L).buffer(-.6); V = MultiPolygon(polys(V)); V = MultiPolygon(polys(shapely.union_all([V, ix(df(veg(S, block, grn).union(Cs.lawn(S, block)) if CN else veg(S, block, grn), unary_union([carr.buffer(1.5), *[g.buffer(3) for _, g, _ in buildings(S, block)]])), L)], grid_size=.005))); V = MultiPolygon([p for p in polys(df(V, unary_union([g.buffer(1.35, cap_style='flat') for g in CN['path']+CN['steps']]+[Polygon()]))) if p.area > 6]) if CN else V; pave = df(L, V)
    off = Hs.polygons(S, G) if S.get('op') == 'mtr' or S.get('reg') == 'HK' else {}; sv = unary_union(list(off.values())+[Polygon()]); hk = sv.area > .06*G.area
    if hk:                                                             # surveyed street surfaces replace the mapped ones where they exist
        cw = unary_union([off[k] for k in Hs.ROAD if k in off]+[Polygon()]); rest = MultiPolygon(polys(df(R, sv.buffer(.6)).buffer(-1.3).buffer(1.3))); R = ix(unary_union([cw, rest]), G); L = df(G, unary_union([R, W])); V = ix(V, df(L, sv)); V = MultiPolygon(polys(V)); top = unary_union([off.get(k, Polygon()) for k in (111, 112)]); left = df(L, unary_union([sv, V])); pave = df(L, V)
        for k, g in off.items(): g = ix(g if k in (111, 112) else df(g, top), G); H.tess(M, g, 0. if k in Hs.ROAD else .02 if k == 111 and False else .14 if k != 111 else .015, hx(Hs.COL[k]), mat=TILE if k in (103, 104, 105, 106, 112) else GROUND)
        H.tess(M, df(rest, sv), 0., hx('#97999A'), mat=GROUND); H.tess(M, W, -.6, hx('#8FB0BC'), mat=GLASS); H.tess(M, left, .14, hx('#C9C6BF'), mat=TILE); H.tess(M, V, .16, hx('#A9B493'), mat=GROUND); R = ix(unary_union([R, off.get(111, Polygon())]), G)
    else: H.tess(M, R, 0., hx('#9B9D9E'), mat=GROUND, fl=0); H.tess(M, W, -.6, hx('#8FB0BC'), mat=GLASS); Cs.surfaces(M, S, H, pave, V, R, CN, cl) if CN else H.tess(M, pave, .14, hx('#C3C0B9'), mat=TILE); H.tess(M, V, .16, hx('#A9B493'), mat=GROUND)
    for p in polys(L):                                                 # kerbs
        for r in [p.exterior, *p.interiors]:
            for t in lns(LineString(r.coords).intersection(R.buffer(.05))):
                if t.length > .3: q = np.array(t.segmentize(4).coords)[:, :2]; z = H(q); n = len(q); M.strip(np.c_[q, z, np.zeros(n)], np.c_[q, z, np.full(n, .14)], hx('#EDECE8'))
    Rin = R.buffer(-.4)
    if hk: Hs.paint(M, S, H, R, G); Hs.rails(M, S, H, G)
    zb_ = Cs.zebra(M, S, H, R, CN, cl) if CN else Polygon()
    for g, wd, n, ow in cl:                                            # lane markings
        for t in lns(g.intersection(Rin.difference(zb_) if not hk else Rin.difference(sv.buffer(2)))):
            if t.length < 8: continue
            for e_ in ((wd/2-.45, -wd/2+.45) if CN and n > 1 else ()): [Cs.rib(M, H, q_, .13, .03, hx('#F2F1EC'), Rin.difference(unary_union([o_.buffer(w_/2-.2) for o_, w_, *_ in cl if o_ is not g and o_.distance(t) < 20]+[zb_]))) for q_ in [t.parallel_offset(abs(e_), 'left' if e_ > 0 else 'right')] if not q_.is_empty]
            for off in np.arange(-(n/2-1), n/2, 1)*wd/n if n > 1 else []:
                solid = abs(off) < .1 and not ow
                for x in ([(3, t.length-3)] if solid else [(a, a+2.2) for a in np.arange(3, t.length-5, 6.5)]):
                    q = sub(t, *x, 5.); q = q+normals(q)*off; q = q[shapely.contains_xy(Rin, q[:, 0], q[:, 1])]
                    if len(q) > 1: nn = normals(q); z = H(q); k = len(q); M.strip(np.c_[q+nn*.08, z, np.full(k, .03)], np.c_[q-nn*.08, z, np.full(k, .03)], hx('#F2F1EC'), fl=NOLINE)
    if not hk or not Hs.furniture(M, S, H, G.difference(unary_union([l['poly'].buffer(.5) for l in S['levels'] if not l['under']]+[e['track'].buffer(4.) for l, e in S['tracks'] if not l['under']]+[Polygon()])), R): lamps(M, cl, pave, H, block)
    if S['slug'] in YARD: yard(M, S, H, G.difference(unary_union([l['poly'].buffer(2.) for l in S['levels'] ]+[e['track'].buffer(6.) for l, e in S['tracks'] if not l['under']]+[Polygon()])))
    han = lambda x: ''.join(re.findall(r'[\u3400-\u9fff0-9（）]+', x or '')); S['streets'] = sorted([(shapely.line_merge(unary_union([g for g, _ in v])), han(k[0]), k[1] or ' '.join(re.findall(r'[A-Za-z][A-Za-z\'. -]+', k[0])).strip(), any(m for _, m in v)) for k, v in NM.items()], key=lambda q: (-q[3], -q[0].length))
    B = buildings(S, block); lm = landmarks(); foot = unary_union([l['poly'].buffer(0) for l in S['levels']]+[u['g'] for l in S['levels'] for u in l['units'] if u['k'] == 'track']); I = []; own = unary_union([l['poly'].buffer(0) for l in S['levels'] if not l['under']]+[Polygon()])
    cot = E/np.tan(np.radians(phi)); c1 = 1/np.tan(np.radians(phi)); cores = [(l['z'], l['poly'].buffer(0)) for l in S['levels']]; uu = np.array(block.exterior.coords)[:, :2]@np.array([-vf[1], vf[0]]); U_ = float(np.ptp(uu)); cap = max(cap, .20*U_); blk = shapely.prepared.prep(block)
    def hides(g, zg, h):
        a = 0
        for z, p in cores: a = max(a, shapely.affinity.translate(sweep(g, -vf, h*c1), *(-vf*max(0, (z-zg))*cot)).intersection(p).area if z > zg else shapely.affinity.translate(sweep(g, -vf, h*c1), *(-vf*((z-zg))*cot)).intersection(p).area)
        return a
    occ = []; drawn = set(); mine = set(); lifts = {}
    B = sorted(B, key=lambda b: float(b[2]['h0']) >= 4 and bool(b[2]['lm']))      # podiums before the towers of the same model
    st0 = unary_union(list(S.get('stands', {}).values())+[Polygon()]); scr_ = sweep(st0, vf, 100.).difference(st0) if not st0.is_empty else None
    def osmb(g): q = shapely.affinity.translate(g, S['ox'], S['oy']); return any(('building' in GG[i][1]) and GG[i][1].get('layer') != '-1' and GG[i][0].geom_type != 'LineString' and GG[i][0].intersection(q).area > .3*q.area for i in (T.query(q) if T is not None else []))
    for i, g, it in B:
        if S.get('railhall') and it['lm'] and int(it['lm']) == S['railhall']['lm']: mine.add(i); continue
        st_ = S.get('stands', {}).get(int(it['lm'])) if it['lm'] else None
        if st_ is not None:                                            # a station building beside the opening: stands as far as its ground remains
            q = MultiPolygon([p for p in polys(g.intersection(st_)) if p.area > 25]); zg = float(np.min(H(np.array((g if g.geom_type == 'Polygon' else g.convex_hull).exterior.coords)[:, :2])))
            if not q.is_empty: lifts[int(i)] = True; I.append((i, q, it, zg, float(it['h']), float(it['h']), 1. if q.area > .985*g.area else q.area/g.area, g)); occ.append(g)
            continue
        if own.area and g.intersection(own).area > .3*g.area: mine.add(i); continue            # the station's own hall is drawn from the station data
        inG = g.intersection(G).area/g.area; h = float(it['h'])
        if scr_ is not None and not it['lm'] and h > 6 and g.intersection(scr_).area > .3*g.area and not osmb(g): continue      # stands before the station building in the height data only, not in the map data
        if h < 1.5 or inG < .10: continue                              # stands over the opening: left out of the plate
        zg = float(np.min(H(np.array(g.exterior.coords if g.geom_type == 'Polygon' else g.convex_hull.exterior.coords)[:, :2]))); off = bool(it['lm']) and lm.get(int(it['lm']), {}).get('kind') != 'tile' and int(it['lm']) in lm; fb = g.intersection(block).area/g.area
        pod_ = off and float(it['h0']) >= 4 and any(p[6] == 1. and int(p[2]['lm']) == int(it['lm']) and float(p[2]['h0']) < 4 and p[7].intersection(g).area > .8*g.area for p in I)      # its podium stands whole on the block: the tower stays on it, shortened if it would hide the station
        if pod_: pass
        elif S.get('reg') == 'SC' and not off and fb-inG > .10 and inG < .88: S.setdefault('drop', []).extend((i, p) for p in polys(g.intersection(G))); occ.append(g.intersection(G)); continue      # no house hangs over the opening
        elif (fb < .42 and not off and h > 9) or (inG < .30 and h > (4 if off else 9)) or (h > 14 and g.intersection(G).buffer(-2.8).is_empty): S.setdefault('drop', []).extend((i, p) for p in polys(g.intersection(G))); occ.append(g.intersection(G)); continue      # no slices at the edge of the block
        whole = inG > ((.42 if h > 60 else .60) if off else .78) and fb > (.34 if off else .62); lim = max(40., .02*foot.area); whole &= inG > .97 or hides(g, zg, min(h, cap)) <= lim or hides(MultiPolygon(polys(g.intersection(G.buffer(-.35)))), zg, min(h, cap)) > lim; hv = h if whole and it['lm'] and h < .55*U_ and lm.get(int(it['lm']), {}).get('kind') != 'tile' else min(h, cap*(.86+.14*((it['seed'] % 97)/97))); hv = h if h-hv < max(4., .06*h) else hv; qg = g if whole else MultiPolygon(polys(g.intersection(G.buffer(-.35))))
        pit = max(fb-inG, 0.); part = not whole and g.area > 2500 and h < 45 and pit > .10                        # a wide podium over the station: a true section at the opening, where it would hide the station if it stood whole
        if pod_: whole, qg = True, g
        if not whole and h >= 4:                          # everything else stands whole or is left out, never sliced upright
            tw_ = h < 20 and any(j != i and float(t['h0']) >= 4 and float(t['h']) > 20 and b.intersection(g).area > .5*b.area and b.intersection(G).area > .5*b.area for j, b, t in B)      # the base of a tower on the block
            if inG >= (.25 if tw_ and pit < .1 else .33) and pit <= .42 and (hides(g, zg, min(h, cap)) <= max(lim, .05*foot.area) or h < 35 and hides(g, zg, h) < .08*foot.area): whole, qg, hv = True, g, h
            elif part: pass
            else: print('   OUTX', int(i), 'h %.0f inG %.2f pit %.2f hides %.0f = %.3f of station' % (h, inG, pit, hides(g, zg, h), hides(g, zg, h)/foot.area)) if os.environ.get('STN_DBG') else None; S.setdefault('drop', []).extend((i, p) for p in polys(g.intersection(G))); S.setdefault('sliced_out', []).append(int(i)); occ.append(g.intersection(G)); continue
        if not whole and h > 9:                                        # thin remains beside the opening are left out
            pp = polys(qg); ok = [p.area > (.2 if h > 60 else .03)*qg.area and not p.buffer(-2.6).is_empty for p in pp]; S.setdefault('drop', []).extend((i, p) for p, o in zip(pp, ok) if not o); qg = MultiPolygon([p for p, o in zip(pp, ok) if o])
            if qg.is_empty or h > 26 and qg.area < (.30 if off else .5)*g.area: S.setdefault('drop', []).extend((i, p) for p in polys(qg)); occ.append(g.intersection(G)); continue
        if not whole and h > 9:                                        # straight cut instead of the curved rim of the opening
            q1 = MultiPolygon([p for p in polys(qg.buffer(-2).simplify(2.4).buffer(2, join_style=2).intersection(qg)) if p.area > 12])
            cutl = qg.boundary.difference(g.boundary.buffer(.5)); q1 = MultiPolygon([p for p in polys(unary_union([q1, qg.difference(cutl.buffer(4.))])) if p.area > 12]) if not cutl.is_empty else qg      # real facades stay where they are
            if q1.area > .8*qg.area: S.setdefault('drop', []).extend((i, p) for p in polys(qg.difference(q1).buffer(-.45).buffer(.45)) if p.area > .5); qg = q1
        if not whole and h > 9 and not qg.is_empty:                    # no upright slices where the cut only clips a corner
            cutl = qg.boundary.difference(g.boundary.buffer(.5)); tip = [p for p in polys(qg.difference(qg.buffer(-1.7, join_style=2).buffer(1.75, join_style=2)).intersection(cutl.buffer(6.))) if p.area > .3]; S.setdefault('drop', []).extend((i, p) for p in tip); q2 = MultiPolygon([p for p in polys(qg.difference(unary_union(tip+[Polygon()]))) if p.area > 12]); qg = q2 if not q2.is_empty else qg
        hs = hv
        if whole and h > 26: lim = max(lim, .035*foot.area)
        if hides(qg, zg, hv) > lim:                                    # solid only as high as it leaves the station free
            a, b = 0., hv
            for _ in range(7): m = (a+b)/2; a, b = (a, m) if hides(qg, zg, m) > lim else (m, b)
            hs = a
        if .3 < hs < h-.5 and h < 35 and hides(qg, zg, h) < .08*foot.area: hv = hs = h                       # low houses are never cut
        lifts[int(i)] = hides(qg, zg, h) <= max(lim, .02*foot.area)     # full height would not stand before the station
        if os.environ.get('STN_DBG') and h > 26: print('   TWR', int(i), 'h %.0f hs %.0f share %.2f hides %.3f of station' % (h, hs, inG, hides(qg, zg, h)/foot.area))
        if off and os.environ.get('STN_DBG'): print('  lm', lm[int(it['lm'])]['slug'], round(inG, 2), round(fb, 2), whole, round(h), round(hv), round(hs))
        I.append((i, qg, it, zg, hv, hs, 1. if whole else inG, g)); occ.append(g)
    n = -1                                                             # towers whose podium is left out are left out too
    while n != len(I): n = len(I); I = [q for q in I if float(q[2]['h0']) < 4 or any(p is not q and p[7].intersection(q[7]).area > .3*q[7].area and float(p[2]['h0']) < float(q[2]['h0'])-1 and p[5] > float(q[2]['h0'])-4 for p in I)]
    I = heights(S, I, lifts, block, H, vf, E, phi)
    in_ = {q[0] for q in I}; out_ = [(g, float(it['h0']), float(it['h'])) for i, g, it in B if i not in in_ and i not in mine and float(it['h']) > 26]      # and what remains of a cut podium whose tower is left out
    for q in [q for q in I if q[6] < .9 and any(h_ > float(q[2]['h'])+4 and b_ > float(q[2]['h'])-4 and p.intersection(q[7]).area > .3*p.area and p.area > .3*q[7].area for p, b_, h_ in out_) and not any(float(t[2]['h0']) >= 4 and t[5] > 20 and t[7].intersection(q[7]).area > .5*t[7].area for t in I)]: I.remove(q); S.setdefault('drop', []).extend((q[0], p) for p in polys(q[7].intersection(G))); S.setdefault('podium_out', []).append(int(q[0]))
    done = models(M, S, I, lm, H, G, block, own, mine, drawn, vf, phi); S['by_model'] = set(done)
    for k, st_ in S.get('stands', {}).items(): closed_cut(M, S, H, lm[k], unary_union([q[1] for q in I if q[2]['lm'] and int(q[2]['lm']) == k]+[Polygon()]), S['stand_g'][k])
    for i, g, it, zg, hv, hs, inG, _ in I:
        h0 = float(it['h0']); h = float(it['h'])
        if i in done and h0 < .5 and h > 7: shoplight(M, g, zg, pave, H, int(it['seed']))
        if i in done or h0 > cap: continue
        col = hx('#%02x%02x%02x' % (int(it['fr']), int(it['fg']), int(it['fb']))) if it['fr'] or it['fg'] else SEEDC[int(it['seed']) % 6]; tc_ = S.get('tcol', {}).get(int(i)); col = tuple(.66*np.array(col)+.34*np.array(hx('#E2E0DB'))) if tc_ is None else tuple(.90*tc_[0]+.10*np.array(hx('#E2E0DB'))); top = tuple(.86*np.array(col)) if tc_ is None or tc_[1] is None else tuple(.88*tc_[1]+.12*np.array(hx('#E2E0DB'))); z1 = min(hs, h); q = MultiPolygon(polys(g.simplify(.12) if inG == 1. else g.simplify(.12).intersection(G.buffer(-.35))))
        if q.is_empty: continue
        zg = float(min(H(np.array(p.exterior.coords)[:, :2]).min() for p in polys(q)))
        if z1 > h0+3: drawn.add(i); M.prism(q, zg, h0-(.4 if h0 == 0 else 0), z1 if hs >= h else z1-3.2, top, col, mat=FACADE); storey(M, q, zg, z1, h0, col) if hs < h else None
        if hs < hv and h0 < 16: drawn.add(i); glass(M, MultiPolygon(polys(q.intersection(G.buffer(-.35)))), H, zg, max(h0, z1 if z1 > h0+3 else 0), max(min(hv, 16.), min(hv, z1+7)))
        villa = h < 13 and g.area < 420 and not any(r[0] != i and r[7].distance(g) < .6 for r in I)       # detached low houses have no shops
        if h0 < .5 and z1 > 7 and q.area > 60 and not villa: shopfronts(M, q, zg, pave, H, int(it['seed']), z1)
        if hs >= h and q.area > 60 and z1 > 6: roof(M, q, it, zg, z1, col)
    S['bnames'] = names([(q[0], q[1], q[2], q[3], min(q[4], q[5]) if q[5] > 8 else 16.) for q in I if q[0] in drawn], lm, S, {q[0]: q[5] for q in I if 8 < q[5] < float(q[2]['h'])-.5}, vf)
    sh = unary_union([g for _, g, _, _, hv, _, _, _ in I]+[Polygon()]); ms = block if any(lm.get(int(q[2]['lm']), {}).get('kind') == 'tile' for q in I if q[2]['lm']) else unary_union([q[7].buffer(9) for q in I if q[0] in done]+[Polygon()])
    if hk: Hs.decks(M, S, H, G, foot, vf, cot, ms.union(own.buffer(1.)))
    S['_lab'] = unary_union([sweep(g.buffer(0), -vf, hs*c1) for _, g, _, _, hv, hs, _, _ in I if hs > 2]+[over(l, vf, H, cot) for l in S['levels'] if not l['under']]+[Polygon()]); lab = street_labels(S, G, S['_lab'], vf, cover(M, H, block, vf, E, c1), tan=1/(E*c1)); M.part = 13; vehicles(M, cl, Rin.difference(lab), H, rng, S.get('op') == 'mtr' or S.get('reg') == 'HK')
    line = unary_union([e['track'].buffer(5.5, cap_style='flat') for l, e in S['tracks'] if not l['under']]+[l['poly'].buffer(.8) for l in S['levels'] if not l['under']]+[Polygon()]); nt_ = Hs.trees(M, S, H, G, sh.buffer(.6).union(line), rng) if hk else 0
    # trees where the canopy model has them
    M.part = 13; free = pave.buffer(-.8).union(V).difference(line).difference(unary_union([g.buffer(1.) for g in occ]+[Polygon()])); X, Y = np.meshgrid(np.arange(block.bounds[0], block.bounds[2], 5.), np.arange(block.bounds[1], block.bounds[3], 5.)); P = np.c_[X.ravel(), Y.ravel()]+rng.uniform(-1.8, 1.8, (X.size, 2)); P = P[shapely.contains_xy(free, P[:, 0], P[:, 1])]
    if nt_ and len(P): P = P[shapely.contains_xy(V.buffer(.1), P[:, 0], P[:, 1])]      # the canopy model only fills the green areas
    if len(P) and os.path.exists(A+'derived/canopy_4.tif'):
        h = dem(A+'derived/canopy_4.tif', P[:, 0]+S['ox'], P[:, 1]+S['oy']); k = h > (2.5 if CN else 3.5); P, h = P[k], np.clip(h[k], 4, 16)
        if CN and CN['tree']:                                          # trees mapped one by one
            q = np.vstack([shapely.get_coordinates(g) for g in CN['tree']]); q = q[shapely.contains_xy(free, q[:, 0], q[:, 1])]; q = q[cKDTree(P).query(q)[0] > 3.] if len(P) and len(q) else q
            if len(q): P = np.vstack([P, q]); h = np.r_[h, np.clip(np.nan_to_num(dem(A+'derived/canopy_4.tif', q[:, 0]+S['ox'], q[:, 1]+S['oy'])), 6., 14.)]
        for j in np.unique((h//2).astype(int)):
            q = P[(h//2).astype(int) == j]; ht = j*2+1.; rr = min(ht*.30, 3.2); v, f, t = D.merge([(D.ngon(.16, 0, ht*.45, 6), 0), *[(blob(q_[0], q_[1], q_[2], q_[3], j+i_), 1) for i_, q_ in enumerate(((rr*.80, ht-rr*.9, 0, 0), (rr*.62, ht-rr*1.25, rr*.55, .1*rr), (rr*.58, ht-rr*1.35, -rr*.42, rr*.42), (rr*.55, ht-rr*1.3, -.1*rr, -rr*.58)))]]); g = np.array([hx('#8A7F72'), hx('#8FA077')]); cc = np.stack([np.tile(g[0], (len(q), 1)), g[1]*rng.uniform(.88, 1.1, (len(q), 1))], 1); D.inst(M, v, f, t, q, rng.uniform(0, 6.28, len(q)), H(q), col=cc, fl=NOLINE, mat=np.tile(np.where(t == 1, LEAF, MATTE), len(q))); M.pt[-1][:] = 13
    D.people(M, ix(pave, G).difference(unary_union([g.buffer(.5) for g in occ]+[Polygon()])), 75., lambda q: H(q)+.14, rng, cap=420)
    return I
def storey(M, q, zg, z, z0, col=None, side=True, real=None):
    """section through a building that is drawn lower than it is, cut a metre above a floor: slab, thin outer wall, columns and the walls of the core, every cut face dark and at one height. Columns and core follow a rule. real: outline of the house, where q is also cut by the edge of the block"""
    f = max(z-1., z0); dark = hx('#33383B'); pale = hx('#CFCCC5'); slab = hx('#A9A6A0')
    for p in polys(q):
        ax = D.axis_of(dict(edges=[], poly=MultiPolygon([p]))); an = float(np.arctan2(ax[1], ax[0])); i = p.buffer(-.55, join_style=2); ring = p.difference(i); shafts = Polygon(); cw = Polygon()
        if real is not None: ring = ring.intersection(real.buffer(.9))
        mic = shapely.maximum_inscribed_circle(p, tolerance=.3); ri = mic.length; c = np.array(mic.coords[0])[:2]
        if ri > 4.5:                                                   # two banks of lifts and stairs on a lobby, about a third of the floor wide
            w = float(np.clip(0.75*ri, 5.2, 24.)); d = max(.84*w, 5.2); th, lb = (.7, 1.6) if w > 14 else (.42, .85); n = max(int(round((w-th)/4.)), 2); cx = (w-th)/n; turn = lambda g: shapely.affinity.translate(shapely.affinity.rotate(g, np.degrees(an), origin=(0, 0)), *c)
            shafts = turn(unary_union([box(-w/2+th+j*cx, lb+th if s_ > 0 else -d/2+th, -w/2+(j+1)*cx, d/2-th if s_ > 0 else -lb-th) for j in range(n) for s_ in (1, -1)])).intersection(p); cw = turn(unary_union([box(-w/2, lb, w/2, d/2), box(-w/2, -d/2, w/2, -lb)])).intersection(p).difference(shafts)
        M.flat(p.difference(shafts), zg, f, slab, fl=NOLINE); M.flat(MultiPolygon(polys(ring)), zg, z+.03, dark, fl=NOLINE)
        if side:
            for r in [p.exterior, *p.interiors]: M.wall(np.array(r.coords)[:, :2], zg, f-2.2 if z-z0 > 3.2 else f, z, tuple(.9*np.array(col)))
        for g in polys(ring):
            for r in [g.exterior, *g.interiors]:
                for a, b in zip(r.coords[:-1], r.coords[1:]):
                    if p.boundary.distance(Point((a[0]+b[0])/2, (a[1]+b[1])/2)) > .1: M.wall(np.array([a[:2], b[:2]]), zg, f, z, pale, fl=NOLINE)
        for g in polys(cw): M.prism(g, zg, f, z+.03, dark, pale, fl=NOLINE)
        for g in polys(shafts):
            b_ = max(f-(2. if side else 7.), z0); M.flat(g, zg, b_+.05, hx('#4A4E50'), fl=NOLINE); M.wall(np.array(g.exterior.coords)[::-1, :2], zg, b_, f, hx('#8D8B86'), fl=NOLINE)
        P, _ = D.grid(p.buffer(-1.2).difference(cw.union(shafts).convex_hull.buffer(2.)), ax, 8.4, 8.4, o=np.array(p.centroid.coords[0])) if ri > 9. else (np.zeros((0, 2)), 0)
        if len(P): v_, f_ = D.cube(-.65, .65, -.65, .65, f, z+.03); n_ = np.cross(v_[f_][:, 1]-v_[f_][:, 0], v_[f_][:, 2]-v_[f_][:, 0]); D.inst(M, v_, f_, np.where(np.abs(n_[:, 2:]) > 1e-6, [dark], [pale]), P, np.full(len(P), an), zg, fl=NOLINE); M.pt[-1][:] = 13
def glass(M, q, H, zg, z0, z1):
    """obstructing part of a building as a clear volume with crisp edges"""
    if z1-z0 < 2: return
    for p in polys(q):
        for r in [p.exterior, *p.interiors]: M.wall(np.array(r.coords)[:, :2], zg, z0, z1, hx('#C9DEE4'), mat=GLASS, alpha=.13, fl=NOSHADOW|NOLINE)
        M.flat(p, zg, z1, hx('#D5E5E9'), mat=GLASS, alpha=.13, fl=NOSHADOW|NOLINE)
        c = np.array(p.simplify(.5).exterior.coords)[:, :2]; r = .10; col = hx('#5F7780'); M.beam(c, -r, r, zg, z1-.1, z1+.06, col, caps=False, fl=NOLINE, mat=METAL)
        for a in c[:-1]: M.beam(np.array([a-(r, 0), a+(r, 0)]), -r, r, zg, z0, z1, col, fl=NOLINE, mat=METAL)
def roof(M, q, it, zg, z1, col):
    """parapet, plant and water tanks (dressing)"""
    for p in polys(q): M.beam(np.array(p.exterior.coords)[:, :2], 0, .25, zg, z1, z1+.9, col, caps=False, fl=NOLINE)
    rr = np.random.default_rng(int(it['seed'])); ax = D.axis_of(dict(edges=[], poly=MultiPolygon(polys(q)))); P, J = D.grid(q.buffer(-2.2), ax, 5., 4.5); P = P[rr.random(len(P)) < .34][:18]; k = rr.random(len(P)); an = float(np.arctan2(ax[1], ax[0]))
    for a, b, (v, f), c in ((0, .6, D.cube(-1.1, 1.1, -.8, .8, z1, z1+1.5), '#C6CACB'), (.6, .8, D.ngon(.95, z1, z1+1.9, 12), '#B9C0C2'), (.8, 1.01, D.cube(-1.7, 1.7, -1.3, 1.3, z1, z1+2.7), '#D6D4CE')):
        w = (k >= a) & (k < b)
        if w.any(): D.inst(M, v, f, np.tile(hx(c), (len(f), 1)), P[w], np.full(int(w.sum()), an), zg); M.pt[-1][:] = 13
def clipmesh(t, uv, at, G, zmax):
    """triangles (n,3,3) with uv and attributes cut at a height per triangle and along the border of G"""
    k = t[:, :, 2]; hi = (k <= zmax[:, None]).all(1); cut = ~hi & (k < zmax[:, None]).any(1); T, U, A_ = [t[hi]], [uv[hi]], [at[hi]]
    for i in np.flatnonzero(cut):
        p, u, z = t[i], uv[i], zmax[i]; q = []
        for a, b, ua, ub in zip(p, np.roll(p, -1, 0), u, np.roll(u, -1, 0)):
            if a[2] <= z: q.append((a, ua))
            if (a[2] <= z) != (b[2] <= z): w = (z-a[2])/(b[2]-a[2]); q.append((a+(b-a)*w, ua+(ub-ua)*w))
        for j in range(1, len(q)-1): T.append(np.array([[q[0][0], q[j][0], q[j+1][0]]])); U.append(np.array([[q[0][1], q[j][1], q[j+1][1]]])); A_.append(at[i:i+1])
    t, uv, at = np.concatenate(T), np.concatenate(U), np.concatenate(A_); shapely.prepare(G); bd = G.boundary; shapely.prepare(bd)
    tri = shapely.polygons(t[:, :, :2]); c = t[:, :, :2].mean(1); inn = shapely.contains_properly(G, tri); L = t[:, :, :2]; ln = np.linalg.norm(L-np.roll(L, -1, 1), axis=2).max(1); flat = 2*shapely.area(tri)/np.maximum(ln, 1e-9) < .02    # flat: seen from above only a line
    r = np.linalg.norm(L-c[:, None], axis=2).max(1); near = shapely.dwithin(bd, shapely.points(c), r+.01); ci = shapely.contains_xy(G, c[:, 0], c[:, 1]); ok = inn | (~near & ci); T, U, A_ = [t[ok]], [uv[ok]], [at[ok]]; rim = []
    for i in np.flatnonzero(near & ~inn):
        p, u = t[i], uv[i]; X = np.c_[p, u]
        if flat[i]:                                                    # upright: cut along its base line
            a, b = max(((0, 1), (1, 2), (2, 0)), key=lambda e: np.linalg.norm(p[e[0], :2]-p[e[1], :2])); d = p[b, :2]-p[a, :2]; l = np.linalg.norm(d)
            if l < .02:
                if ci[i]: T.append(p[None]); U.append(u[None]); A_.append(at[i:i+1])
                continue
            d /= l; s = (p[:, :2]-p[a, :2])@d; s0, s1 = s.min(), s.max(); g = LineString([p[a, :2]+d*s0, p[a, :2]+d*s1]).intersection(G)
            for q in lns(g):
                k = np.sort((np.array(q.coords)[:, :2]-p[a, :2])@d)[[0, -1]]; Y = np.c_[s, X]
                for lim, sg in ((k[0], 1), (k[1], -1)):
                    o = []
                    for m, n in zip(Y, np.roll(Y, -1, 0)):
                        fm, fn = sg*(m[0]-lim), sg*(n[0]-lim)
                        if fm >= -1e-6: o.append(m)
                        if (fm >= -1e-6) != (fn >= -1e-6): o.append(m+(n-m)*(fm/(fm-fn)))
                    Y = np.array(o)
                    if len(Y) < 3: break
                    if s0+.005 < lim < s1-.005: e = Y[np.abs(Y[:, 0]-lim) < 1e-4]; rim += [e[:, 1:4]] if len(e) == 2 else []
                if len(Y) < 3: continue
                Y = Y[:, 1:]
                for j in range(1, len(Y)-1): T.append(Y[[0, j, j+1], :3][None]); U.append(Y[[0, j, j+1], 3:][None]); A_.append(at[i:i+1])
        else:
            B = np.linalg.inv(np.c_[p[:, :2], np.ones(3)])@X; cr = lambda a, b: a[0]*b[1]-a[1]*b[0]; cw = cr(p[1, :2]-p[0, :2], p[2, :2]-p[0, :2]) < 0
            for g in polys(tri[i].intersection(G)):
                if g.area < 1e-4: continue
                for h in shapely.constrained_delaunay_triangles(g).geoms:
                    x = np.array(h.exterior.coords)[:3, :2]; a = cr(x[1]-x[0], x[2]-x[0]); x = x[::-1] if (a < 0) != cw else x; Y = np.c_[x, np.ones(3)]@B; T.append(Y[:, :3][None]); U.append(Y[:, 3:][None]); A_.append(at[i:i+1])
                w = np.array(g.exterior.coords)[:, :2]; on = shapely.dwithin(bd, shapely.points((w[:-1]+w[1:])/2), 1e-4); z = np.c_[w, np.ones(len(w))]@B[:, 2:3]; rim += [np.c_[w[k:k+2], z[k:k+2]] for k in np.flatnonzero(on)]
    return np.concatenate(T), np.concatenate(U), np.concatenate(A_), rim
def cutfaces(M, rim, G, zb):
    """section faces of thin parts (decks, slabs, walls) where a model is cut at the border of the block"""
    if not rim: return
    E = [(np.array(r.coords)[k, :2], np.array(r.coords)[k+1, :2]) for p in polys(G) for r in [p.exterior, *p.interiors] for k in range(len(r.coords)-1)]; T = shapely.STRtree([LineString(e) for e in E]); K = {}
    for q in rim:
        m = q[:, :2].mean(0); i = int(T.nearest(Point(m))); a, b = E[i]; l = np.linalg.norm(b-a)
        if l < .05 or T.geometries[i].distance(Point(m)) > .02: continue
        d = (b-a)/l; s = np.c_[(q[:, :2]-a)@d, q[:, 2]]
        if np.linalg.norm(s[1]-s[0]) > .004: K.setdefault(i, []).append(LineString(s))
    for i, L in K.items():
        a, b = E[i]; d = (b-a)/np.linalg.norm(b-a)
        for g in shapely.ops.polygonize(shapely.union_all(L, grid_size=.02)):
            x0, y0, x1, y1 = g.bounds
            if g.area < .02 or g.area/max(x1-x0, .1) > 2.6 and g.area/max(y1-y0, .1) > 1.5: continue
            v = [np.array(t.exterior.coords)[:3, :2] for t in shapely.constrained_delaunay_triangles(g).geoms]
            if v: v = np.concatenate(v); M.add(np.c_[a+v[:, :1]*d, np.full(len(v), zb), v[:, 1]], np.arange(len(v)).reshape(-1, 3), hx('#A5A29B'), fl=NOLINE)
def thin(t, vf, phi, lim):
    """parts narrower than lim in the picture that stand alone (masts, strips left by a cut, panes seen edge on) would only show as dots: -> mask of their triangles"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    vr = np.array([vf[1], -vf[0], 0.]); p_ = np.radians(phi); vu = np.array([vf[0]*np.sin(p_), vf[1]*np.sin(p_), np.cos(p_)]); q0 = np.stack([t@vr, t@vu], -1); ar = np.abs((q0[:, 1, 0]-q0[:, 0, 0])*(q0[:, 2, 1]-q0[:, 0, 1])-(q0[:, 1, 1]-q0[:, 0, 1])*(q0[:, 2, 0]-q0[:, 0, 0])); sl = ar < lim*np.linalg.norm(q0-np.roll(q0, -1, 1), axis=2).max(1); full = np.zeros(len(t), bool); I_ = np.flatnonzero(sl)
    if not len(I_): return full
    t = t[sl]; n = len(t); _, k = np.unique(np.round(t.reshape(-1, 3), 2), axis=0, return_inverse=True); k = k.reshape(n, 3)
    e = np.sort(np.concatenate([k[:, [0, 1]], k[:, [1, 2]], k[:, [2, 0]]]), 1); _, ei = np.unique(e, axis=0, return_inverse=True); ei = ei.ravel(); m = ei.max()+1; _, c = connected_components(coo_matrix((np.ones(3*n), (np.tile(np.arange(n), 3), n+ei)), shape=(n+m, n+m)), False); _, c = np.unique(c[:n], return_inverse=True)      # narrow faces joined along edges
    q = np.stack([t@vr, t@vu], -1); nc = c.max()+1; w = np.repeat(c, 3); p = q.reshape(-1, 2); cnt = np.bincount(w, minlength=nc); mu = np.stack([np.bincount(w, p[:, i], nc) for i in (0, 1)], 1)/cnt[:, None]; d = p-mu[w]
    a, b, g = (np.bincount(w, d[:, i]*d[:, j], nc) for i, j in ((0, 0), (0, 1), (1, 1))); an = .5*np.arctan2(2*b, a-g); ax = np.stack([np.cos(an), np.sin(an)], 1); x = (d*ax[w]).sum(1); y = d[:, 1]*ax[w, 0]-d[:, 0]*ax[w, 1]; lo, hi, l0, l1 = (np.full(nc, v) for v in (1e9, -1e9, 1e9, -1e9))
    np.minimum.at(lo, w, y); np.maximum.at(hi, w, y); np.minimum.at(l0, w, x); np.maximum.at(l1, w, x); C = np.flatnonzero((hi-lo < lim) & (l1-l0 > .5)); out = np.zeros(nc, bool)
    if not len(C): return full
    f = np.linspace(.12, .88, 7); P = np.concatenate([mu[i]+ax[i]*(l0[i]+(l1[i]-l0[i])*f)[:, None] for i in C]); ow = np.repeat(np.arange(len(C)), 7); T = shapely.STRtree(shapely.polygons(q0)); no = np.zeros(len(q0), bool); no[I_[np.isin(c, C)]] = True; ij = T.query(shapely.points(P), predicate='dwithin', distance=.05); z = ~no[ij[1]]; cov = np.zeros(len(P), bool); cov[ij[0][z]] = True
    out[C[np.bincount(ow, cov, len(C)) < 4]] = True; full[I_[out[c]]] = True; return full
def rooms(M, q, zg, z, ax, seed):
    """one floor of a building in section (dressing): the seed picks the layout, so that no two floors are alike; about every fourth floor stays bare"""
    rr = np.random.default_rng(seed*7919+int(z*10)); ax = np.asarray(ax, float); n = np.array([-ax[1], ax[0]]); wall = hx('#E6E2DA'); H_ = 3.45; kind = rr.choice(4, p=(.26, .32, .27, .15)); a0 = float(np.arctan2(ax[1], ax[0]))
    def put(P, v, f, col, A=None):
        if len(P): D.inst(M, v, f, np.tile(hx(col), (len(f), 1)), np.asarray(P), np.full(len(P), a0) if A is None else np.asarray(A), zg, fl=NOLINE); M.pt[-1][:] = 13
    for p in polys(q):
        dp = float(rr.uniform(4.6, 6.6)); inn = p.buffer(-dp, join_style=2)
        if kind == 0: continue                                          # bare floor, only the core shows
        if kind != 1:                                                   # corridor wall
            for c in polys(inn):
                if c.area > 20: r = np.array(c.exterior.coords)[:, :2]; M.wall(r, zg, z+.02, z+H_, wall, fl=NOLINE); M.wall(r[::-1], zg, z+.02, z+H_, wall, fl=NOLINE)
        ring = p.buffer(-.5).difference(inn); o = np.array(p.centroid.coords[0]); L = np.sqrt(p.area)*3; pr = []
        if kind != 1:
            for d, m in ((ax, n), (n, ax)):
                u = -L+rr.uniform(0, 6)
                while u < L:
                    pr += [g for g in lns(LineString([o+m*u-d*L, o+m*u+d*L]).intersection(ring)) if 2.5 < g.length < dp+2]; u += rr.choice([3.2, 4.8, 6.4, 9.6])
            for g in pr: M.beam(np.array(g.coords)[:, :2], -.06, .06, zg, z+.02, z+H_, wall, fl=NOLINE)
        W = unary_union([g.buffer(.9) for g in pr]+[inn.buffer(.7) if kind != 1 else Polygon()]); fr = p.buffer(-1.2).difference(W)
        if kind == 3:                                                   # meeting rooms: a long table with chairs
            P, _ = D.grid(fr.buffer(-.6), ax, 6.4, 4.6)
            if len(P):
                P = P[rr.random(len(P)) < .6]; put(P, *D.cube(-1.5, 1.5, -.55, .55, z+.68, z+.74), '#C4BCAF'); put(P, *D.cube(-.9, .9, -.2, .2, z+.02, z+.68), '#A9A49B')
                C_ = np.array([x+ax*u+n*w for x in P for u in (-1., 0., 1.) for w in (-.95, .95)]); put(C_, *D.cube(-.22, .22, -.22, .22, z+.02, z+.47), '#8F9496')
        else:                                                           # desks in pairs with a low screen, in rows of changing density
            dx, dy = float(rr.choice([1.5, 1.6, 3.2])), float(rr.choice([3.4, 3.8, 5.2])); P, J = D.grid(fr.buffer(-.4), ax, dx, dy)
            if len(P):
                P = P[rr.random(len(P)) < (.72 if kind == 1 else .5)]
                for s_ in (-1, 1): put(P+n*s_*.38, *D.cube(-.7, .7, -.35, .35, z+.69, z+.73), '#D3CEC4'); C_ = P+n*s_*1.0; put(C_[rr.random(len(C_)) < .75], *D.cube(-.22, .22, -.22, .22, z+.02, z+.47), '#8A9093')
                put(P, *D.cube(-.7, .7, -.02, .02, z+.3, z+1.15), '#B9C2C6')
def roof_height(t, g, step=1.):
    """highest surface of a model above every point of an outline: grid points and heights"""
    P, _ = D.grid(g.buffer(.5), np.array([1., 0.]), step, step); top = np.full(len(P), -1e9)
    if not len(P) or not len(t): return P, top
    k = np.abs((t[:, 1, 0]-t[:, 0, 0])*(t[:, 2, 1]-t[:, 0, 1])-(t[:, 1, 1]-t[:, 0, 1])*(t[:, 2, 0]-t[:, 0, 0])) > .02; t = t[k]; i, j = shapely.STRtree(shapely.points(P)).query(shapely.polygons(t[:, :, :2]), predicate='intersects')
    a, u, v = t[i, 0], t[i, 1]-t[i, 0], t[i, 2]-t[i, 0]; q = P[j]-a[:, :2]; d = u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]; x, y = (q[:, 0]*v[:, 1]-q[:, 1]*v[:, 0])/d, (u[:, 0]*q[:, 1]-u[:, 1]*q[:, 0])/d; np.maximum.at(top, j, a[:, 2]+x*u[:, 2]+y*v[:, 2]); return P, top
def walled(t, q, other, z, H, zb):
    """share of the outline of a house that has a wall in the model at height z; sides against a neighbour of that height do not count"""
    a = t[(t[:, :, 2].min(1) < z) & (t[:, :, 2].max(1) > z)]; sg = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        f = (z-a[:, i, 2])/np.where(a[:, j, 2] == a[:, i, 2], 1e-9, a[:, j, 2]-a[:, i, 2]); p = a[:, i, :2]+(a[:, j, :2]-a[:, i, :2])*f[:, None]; p[(f < 0) | (f > 1)] = np.nan; sg.append(p)
    P = np.stack(sg, 1); k = np.isnan(P[:, :, 0]).sum(1) == 1; P = P[k]; P = P[~np.isnan(P[:, :, 0])].reshape(-1, 2, 2); B = [p_.exterior for p_ in polys(q[1])]
    if not len(P) or not B: return 0.
    X = shapely.points([b.interpolate(x).coords[0][:2] for b in B for x in np.arange(0, b.length, 1.)]); T = shapely.STRtree(shapely.linestrings(P)); d = np.full(len(X), 99.); ij, dd = T.query_nearest(X, return_distance=True, all_matches=False); d[ij[0]] = dd
    for r in other:
        if r[3]-zb+min(r[5], float(r[2]['h'])) > z-1: d[shapely.distance(X, r[7]) < 1.2] = 0
    return float((d < 3.2).mean())
def closed_cut(M, S, H, m, q, g):
    """solid section face where a landmark model is cut beside the opening: the models are shells"""
    import proj
    if q.is_empty: return
    q = unary_union([q.buffer(.4, join_style=2).buffer(-.4, join_style=2)]); g = unary_union([g.buffer(.4, join_style=2).buffer(-.4, join_style=2)]); cut = q.boundary.difference(g.boundary.buffer(.7))
    if cut.is_empty: return
    cut_ = cut; out = q.buffer(.22, join_style=2).boundary.intersection(cut.buffer(.6)); cut = unary_union([out, q.buffer(-.35, join_style=2).boundary.intersection(cut.buffer(9.)).difference(cut.buffer(.8))])      # round the corners, too: the facade beside a cut may be gone with it
    if cut.is_empty: return
    d = np.load(A+f"models/{m['slug']}.npz"); x, y = proj.ll2xy(m['lon'], m['lat']); x, y = float(x)-S['ox'], float(y)-S['oy']; v = d['v'].astype(float); r = np.radians(m.get('rot', 0) or 0); v = np.c_[v[:, 0]*np.cos(r)+v[:, 1]*np.sin(r)+x, -v[:, 0]*np.sin(r)+v[:, 1]*np.cos(r)+y, v[:, 2]]; zb = float(H([[x, y]])[0]); t = v[d['f'].astype(int)]
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); t = t[np.abs(n[:, 2]) > .3*np.linalg.norm(n, axis=1)]; T = shapely.STRtree(shapely.polygons(t[:, :, :2])); M.part = 13; o = M.new()
    if os.environ.get('STN_DUMP'): import pickle; pickle.dump((q, g, cut_, cut), open(os.environ['STN_DUMP']+'cut.pkl', 'wb'))
    for l in lns(shapely.line_merge(cut)):
        if l.length < 1.5: continue
        p = np.array(l.segmentize(.8).coords)[:, :2]; c = (p[:-1]+p[1:])/2; i, j = T.query(shapely.points(c), predicate='intersects'); top = np.full(len(c), 0.)
        for a, b in zip(i, j): B = np.linalg.solve(np.c_[t[b][:, :2], np.ones(3)], t[b][:, 2]) if abs(np.linalg.det(np.c_[t[b][:, :2], np.ones(3)])) > 1e-6 else None; top[a] = max(top[a], float(B@[*c[a], 1.])) if B is not None else top[a]
        g0 = H(c)-zb
        for a in range(len(c)):
            if top[a]-g0[a] < 2: continue
            for e in ((p[a], p[a+1]), (p[a+1], p[a])):
                z = g0[a]
                while z < top[a]-.06:                                  # floors as darker lines, storeys of about five metres
                    u = min(z+4.4, top[a]-.05); M.wall(np.array(e), zb, z, u, hx('#C9C3B8'), fl=NOLINE, obj=o); z = u
                    if z < top[a]-1.6: M.wall(np.array(e), zb, z, z+.45, hx('#77787A'), fl=NOLINE, obj=o); z += .45
def near_cut(q, g):
    """part of a house on the block with a margin for the relief of its facades, but none along the cut"""
    c = q.boundary.difference(g.boundary.buffer(.6)); return q.buffer(.8, join_style=2).difference(c.buffer(1.6, cap_style='flat').difference(q.buffer(.2, join_style=2)))
def stubs(t, H, zb, area, houses, reach=4., most=250.):
    """canopies cut by the edge of the block: only the part close to a drawn house stays. Large decks (footbridges) are not touched"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    g = t.mean(1); P = shapely.points(t.reshape(-1, 3)[:, :2]); shapely.prepare(houses); d = shapely.distance(P, houses).reshape(-1, 3); out = np.zeros(len(t), bool)
    q = np.flatnonzero((d.max(1) > .8) & (t[:, :, 2].min(1)+zb-H(g[:, :2]) > 2.2))
    if not len(q): return out
    _, k = np.unique(np.round(t[q].reshape(-1, 3)/.4).astype(int), axis=0, return_inverse=True); k = k.reshape(-1, 3); n = k.max()+1; c = connected_components(coo_matrix((np.ones(2*len(k)), (np.r_[k[:, 0], k[:, 1]], np.r_[k[:, 1], k[:, 2]])), shape=(n, n)), False)[1][k[:, 0]]
    ga = np.linalg.norm(np.cross(t[q][:, 1]-t[q][:, 0], t[q][:, 2]-t[q][:, 0]), axis=1)/2; cut = shapely.distance(P.reshape(-1, 3)[q].ravel(), area.boundary).reshape(-1, 3).min(1) < .45; hit = np.bincount(c, cut, minlength=n) > 0; tot = np.bincount(c, ga, minlength=n)[c]; out[q] = hit[c] & ((tot < most) & (d[q].max(1) > reach) | (tot < 20.)); return out
def loose(t, H, zb, most=60., gap=.8):
    """small remains of canopies, signs and balconies that touch nothing after the cut: they would hang in the air"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
    _, k = np.unique(np.round(t.reshape(-1, 3)/.3).astype(int), axis=0, return_inverse=True); k = k.reshape(-1, 3); n = k.max()+1; c = connected_components(coo_matrix((np.ones(2*len(k)), (np.r_[k[:, 0], k[:, 1]], np.r_[k[:, 1], k[:, 2]])), shape=(n, n)), False)[1][k[:, 0]]
    ga = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2; tot = np.bincount(c, ga, minlength=n); lowest = np.full(len(tot), 1e9); g = t.mean(1); np.minimum.at(lowest, c, t[:, :, 2].min(1)+zb-H(g[:, :2])); small = (tot[c] < most) & (lowest[c] > 1.5)
    if not small.any(): return small
    m = np.minimum(np.ceil(ga/.3).astype(int)+1, 6000); r = np.random.default_rng(3); i = np.repeat(np.arange(len(t)), m); u, v = r.random((2, len(i))); f = u+v > 1; u[f], v[f] = 1-u[f], 1-v[f]      # points on all faces
    P = np.r_[t[i, 0]+u[:, None]*(t[i, 1]-t[i, 0])+v[:, None]*(t[i, 2]-t[i, 0]), t.reshape(-1, 3)]; cp = np.r_[c[i], np.repeat(c, 3)]; T = cKDTree(P); q = np.flatnonzero(small[np.r_[i, np.repeat(np.arange(len(t)), 3)]]); nb = T.query(P[q], k=24, distance_upper_bound=gap)[1]; a = np.repeat(cp[q], 24); nb = nb.ravel(); ok = nb < len(P); a, b = a[ok], cp[nb[ok]]; ok = a != b
    N = len(tot); grp = connected_components(coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(N, N)), False)[1]; ta = np.bincount(grp, tot); lo = np.full(len(ta), 1e9); np.minimum.at(lo, grp, lowest); return (ta[grp[c]] < most) & (lo[grp[c]] > 1.5)      # pieces that touch each other count as one
GLAZED = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'glazed.json'))))      # official ids of towers with a curtain wall
@functools.lru_cache(None)
def names_t():
    import pyarrow.parquet as pq
    return pq.read_table(A+'derived/bld_ids.parquet', columns=['oid'])
def oid(i): return str(names_t().slice(int(i), 1).to_pylist()[0]['oid'])
@functools.lru_cache(8)
def page(p):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; return np.asarray(Image.open(p).convert('RGB'))
def glaze(d, src, uv, ti, area, z, col, slug):
    """main colour of the photographs on the faces z: median over their area"""
    C, W = [], []; rg = np.random.default_rng(5); a, b = rg.random((2, 40)); f = a+b > 1; a[f], b[f] = 1-a[f], 1-b[f]
    for j in np.unique(ti[z]):
        k = z[ti[z] == j]; im = page(A+f'models/{slug}_t{j}.jpg'); q = uv[k]; u = q[:, None, 0]+a[None, :, None]*(q[:, None, 1]-q[:, None, 0])+b[None, :, None]*(q[:, None, 2]-q[:, None, 0]); h, w = im.shape[:2]; C.append(im[np.clip((u[..., 1] % 1*h).astype(int), 0, h-1), np.clip((u[..., 0] % 1*w).astype(int), 0, w-1)].reshape(-1, 3)); W.append(np.repeat(area[k], 40))
    if not C: return
    C, W = np.concatenate(C).astype(float), np.concatenate(W); o = np.argsort(C, axis=0); m = np.array([C[o[:, c], c][np.searchsorted(np.cumsum(W[o[:, c]]), .45*W.sum())] for c in range(3)]); l = m.mean(); m = l*np.clip(m/l, .85, 1.15)*min(1., 118/l); col[z] = m
    if os.environ.get('STN_DBG'): print('GLASS', slug, m.round())
def models(M, S, I, lm, H, G, block, own, mine, drawn, vf, phi):
    """official building models (landmarks and city sheets) with their facade photographs, opened together with the ground. returns the footprints they replace"""
    import proj; done = set(); byid = {}
    for q in I:
        if q[2]['lm'] and int(q[2]['lm']) in lm: byid.setdefault(int(q[2]['lm']), []).append(q)
    M.tex = getattr(M, 'tex', []); free = unary_union([own.buffer(1.2)]+[e['track'].buffer(5.5) for l, e in S['tracks'] if not l['under']]+[Polygon()]); shapely.prepare(free)
    for k, Q in byid.items():
        m = lm[k]; p = A+f"models/{m['slug']}.npz"
        if not os.path.exists(p): continue
        x, y = proj.ll2xy(m['lon'], m['lat']); x, y = float(x)-S['ox'], float(y)-S['oy']; bb = m.get('bbox'); d = np.load(p); v = d['v'].astype(float); r = np.radians(m.get('rot', 0) or 0); v = np.c_[v[:, 0]*np.cos(r)+v[:, 1]*np.sin(r)+x, -v[:, 0]*np.sin(r)+v[:, 1]*np.cos(r)+y, v[:, 2]]; tile = m.get('kind') == 'tile'; f = d['f'].astype(int)
        dk_ = np.zeros(len(Q)+1); wing = {}
        if not tile and len(m.get('replaces') or []) > 1:              # towers of a group on a podium that is not drawn: height of the deck, and low wings that their mapped outline leaves out
            zg_ = float(m['z0']) if m.get('z0') is not None else 0.; z0_ = 0. if m.get('zref') == 'msl' else float(H([[x, y]])[0]); T_ = v[f]
            for j, q in enumerate(Q):
                if oid(q[0]) not in GLAZED or q[6] < 1.: continue
                n_ = T_[shapely.intersects(shapely.box(*q[7].buffer(30).bounds), shapely.points(T_.mean(1)[:, :2]))]; c_ = n_.mean(1); nr_ = np.cross(n_[:, 1]-n_[:, 0], n_[:, 2]-n_[:, 0]); l_ = np.linalg.norm(nr_, axis=1)+1e-9; hz_ = n_[:, :, 2].max(1)+z0_-q[3]; in_ = shapely.contains_xy(q[7].buffer(.5), c_[:, 0], c_[:, 1]); z = in_ & (np.abs(nr_[:, 2]) > .985*l_)
                b_, h_ = np.histogram(hz_[z], bins=np.arange(4, 50, 1.), weights=l_[z]/2); f_ = np.flatnonzero(b_[:-1]+b_[1:] > .8*q[7].area)
                if not len(f_): continue
                i_ = f_[0]+int(b_[f_[0]+1] > b_[f_[0]]); d_ = float(np.median(hz_[z & (hz_ >= h_[i_]) & (hz_ < h_[i_+1])])); ab_, be_ = [l_[in_ & (np.abs(nr_[:, 2]) < .5*l_) & (c_[:, 2]+z0_-q[3] > a_) & (c_[:, 2]+z0_-q[3] < b2)].sum()/(b2-a_) for a_, b2 in ((d_+4, d_+24), (0, d_-2))]
                if be_ > .5*ab_: continue                              # the walls go on below this floor: it is only a roof terrace
                dk_[j] = d_; sc_ = section(n_.reshape(-1, 3), np.arange(3*len(n_)).reshape(-1, 3), d_+26.+q[3]-z0_, True); w_ = unary_union([p for p in polys(sc_) if p.intersection(q[7]).area > 30]+[Polygon()]).difference(q[7].buffer(.4)).buffer(-1.5, join_style=2).buffer(1.5, join_style=2)
                if 20 < w_.area < .4*q[7].area and not any(r[7].distance(w_) < 1. for r in Q if r is not q): wing[j] = w_; g_ = unary_union([q[7], w_.buffer(.6, join_style=2)]).buffer(.05); Q[j] = (q[0], MultiPolygon(polys(g_)), *q[2:7], MultiPolygon(polys(g_)))
        area = unary_union([G]+[q[1].buffer(1.6) for q in Q if q[6] == 1.]).difference(unary_union([p.buffer(.5) for i, p in S.get('drop', [])]+[Polygon()])); area = unary_union([area]+[q[1].buffer(1.6) if q[6] == 1. else near_cut(q[1], q[7]) for q in Q]).difference(free); area = unary_union([area]+[q[1].buffer(1.6) for j, q in enumerate(Q) if dk_[j] > 0 and q[6] == 1.]); area = area.difference(unary_union([q[7].buffer(.3) for q in Q]).difference(unary_union([near_cut(q[1], q[7]) for q in Q]))); alone = not tile and len(Q) == 1 and oid(Q[0][0]) in GLAZED and Q[0][6] == 1.
        if alone: area = unary_union([area, Q[0][7].buffer(16)]).difference(unary_union([free, S['excav']])) if not S['excav'].is_empty else area.union(Q[0][7].buffer(16))
        if k in S.get('stands', {}):                                   # nothing of the model stands over what was cut away; canopies and columns before the uncut fronts stay
            ga_ = S['stand_g'][k]; st_ = S['stands'][k]; area = area.intersection(unary_union([near_cut(q[1], q[7]) for q in Q]+[ga_.buffer(7., join_style=2).difference(ga_).difference(ga_.difference(st_.buffer(.1)).buffer(-.6).buffer(8.))]))
        area = area.intersection(area.buffer(-.9, join_style=2).buffer(.95, join_style=2)); area = MultiPolygon([p for p in polys(area) if p.area > 3]); x0, y0, x1, y1 = area.bounds; a = v[f]; w = np.flatnonzero((a[:, :, 0].max(1) > x0) & (a[:, :, 0].min(1) < x1) & (a[:, :, 1].max(1) > y0) & (a[:, :, 1].min(1) < y1)); t = a[w]
        if os.environ.get('STN_DBG'): print('MODEL', m['slug'], m.get('kind'), [(q[0], round(q[7].area), round(q[1].area), q[6], round(q[5]), [round(v) for v in q[7].bounds]) for q in Q], 'area parts', len(polys(area)))
        if not len(w): continue
        zabs = float(m['z0']) if m.get('z0') is not None else 0.; zb = 0. if tile or m.get('zref') == 'msl' else float(H([[x, y]])[0]); t[:, :, 2] += (zabs if tile else 0.)
        c = t.mean(1); T = shapely.STRtree([q[7] for q in Q]); nz = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, :2]; nz /= np.linalg.norm(nz, axis=1)[:, None]+1e-6; ij = T.query(shapely.points(c[:, :2]-nz*.7), predicate='intersects'); mis = np.setdiff1d(np.arange(len(t)), ij[0]); j2 = T.query(shapely.points(c[mis, :2]), predicate='dwithin', distance=2.5); ij = np.c_[ij, np.array([mis[j2[0]], j2[1]])]; own_ = np.full(len(t), -1); own_[ij[0]] = ij[1]; ztop = np.full(len(t), -1e9); cap_ = [q[3]+(q[5] if q[5] < q[2]['h']-.5 else q[5]+(80 if not tile and oid(q[0]) in GLAZED else 30)) for q in Q]; cap_ = np.array([c_ if q[5] < q[2]['h']-.5 else max([c_]+[cap_[j] for j, r in enumerate(Q) if r is not q and r[7].distance(q[7]) < 1.]) for c_, q in zip(cap_, Q)]); np.maximum.at(ztop, ij[0], cap_[ij[1]]); ztop[own_ < 0] = cap_[0] if alone else 1e9; own_[(own_ < 0) & alone] = 0; ztop -= zb   # height above which the building would hide the station or leave the page
        if tile:                                                       # upper storeys and balconies hang far over the pavement: a face outside all footprints belongs to the nearest house, counting also those that are not shown
            has = {q[0] for q in Q}; oth_ = [(g, it) for i, g, it in buildings(S, area.buffer(15)) if i not in has]; al_ = shapely.STRtree([q[7] for q in Q]+[g for g, _ in oth_]); up_ = np.abs(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, 2]) > .8*np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1); g0 = float(H([[0., 0.]])[0])
            near_ = np.setdiff1d(mis, al_.query(shapely.points(c[:, :2]-nz*.7), predicate='intersects')[0]); (a_, b_), dd = al_.query_nearest(shapely.points(c[near_, :2]), return_distance=True, all_matches=False); a_ = near_[a_]; lim = np.where(up_[a_] | (d['ti'][w][a_] < 0 if 'ti' in d.files else True), np.where(up_[a_] & (t[a_][:, :, 2].max(1)-g0 > 14), 4.4, 2.5), np.where(t[a_][:, :, 2].max(1)-g0 > 4, 7., 2.5)); own_[mis] = -1; k_ = (dd < lim) & (b_ < len(Q)); own_[a_[k_]] = b_[k_]
            tz = t[:, :, 2].max(1); hr = np.array([q[3]+1.1*float(q[2]['h'])+5 for q in Q]+[1e9]); hi = np.flatnonzero(tz > hr[own_])      # faces far above the roof of a podium belong to the tower on it
            for z_ in np.unique(np.floor(tz[hi]/10)):
                h_ = hi[np.floor(tz[hi]/10) == z_]; cand = [j for j in range(len(Q)) if hr[j]+4 >= tz[h_].max()]
                if cand: (a_, b_), dd = shapely.STRtree([Q[j][7] for j in cand]).query_nearest(shapely.points(c[h_, :2]), return_distance=True, all_matches=False); k_ = dd < 7; own_[h_[a_[k_]]] = np.array(cand)[b_[k_]]
            own_[tz > hr[own_]+9] = -1
        if tile:                                                       # a house of a city sheet is shown as surveyed where it stands whole on the block; a cut one keeps the drawn closed facade in its sampled colours
            ga = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1); up = np.abs(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, 2]) > .8*ga; cl = d['c'][w].astype(float); gl = np.isin(d['m'][w], (1, 7)); part_ = []; fill_ = {}; ph_ = d['ti'][w] >= 0 if 'ti' in d.files else np.zeros(len(w), bool); foto = [ga[ph_ & (own_ == j)].sum() > .3*ga[own_ == j].sum() for j in range(len(Q))]; wh = [bool(foto[j]) or (q[6] > .995 and q[5] >= q[2]['h']-.5) for j, q in enumerate(Q)]   # photographed facades always come from the sheet
            for j, q in enumerate(Q):                                  # a terraced house whose party wall belongs to a neighbour is an open shell: not used either
                if not wh[j]: continue
                u_ = t[own_ == j]; b0, b1 = q[3]-zb+float(q[2]['h0']), q[3]-zb+float(q[2]['h']); vv_, ff_ = u_.reshape(-1, 3), np.arange(3*len(u_)).reshape(-1, 3)
                sc_ = min(section(vv_, ff_, b0+(b1-b0)*k_).area for k_ in (.25, .55, .8)) if len(u_) > 8 else 0.
                wh[j] = sc_ > .72*q[1].area if not foto[j] else (q[1].area > 90 or q[6] > .995) and (sc_ > .45*q[1].area or min(walled(t, q, [r for r in Q if r is not q], b0+(b1-b0)*k_, H, zb) for k_ in (.3, .75)) > .5); foto[j] = foto[j] and wh[j]
                if os.environ.get('STN_DBG') and ph_[own_ == j].any(): print('SHELL', q[0], 'whole', wh[j], round(q[1].area), 'h', round(b1-b0), [round(walled(t, q, [r for r in Q if r is not q], b0+(b1-b0)*k_, H, zb), 2) for k_ in (.3, .75)], [round(v) for v in q[1].bounds])
            oth = [g for i, g, it in buildings(S, area.buffer(4)) if i not in {q[0] for q in Q}]; ot = shapely.STRtree(oth) if oth else None
            for j, q in enumerate(Q):                                  # beside a house that is left out the shared wall and the awnings would hang in the air
                if wh[j] and not foto[j] and ot is not None: wh[j] = all(q[1].buffer(.4).intersection(oth[i]).area < 1. for i in ot.query(q[1], predicate='dwithin', distance=.4))
            for _ in range(4):                                         # podium and tower of one house go together
                for a_, b_ in T.query([q[7] for q in Q], predicate='intersects').T:
                    if wh[a_] and not foto[a_] and not wh[b_] and Q[a_][7].intersection(Q[b_][7]).area > 6: wh[a_] = False
            for j, q in enumerate(Q):
                if wh[j]:
                    part_.append(j); wl_ = (own_ == j) & ~up
                    if foto[j] and wl_.any() and min(walled(t, q, [r for r in Q if r is not q], q[3]-zb+float(q[2]['h0'])+(float(q[2]['h'])-float(q[2]['h0']))*k_, H, zb) for k_ in (.3, .75)) < .93: fill_[q[0]] = np.average(cl[wl_], axis=0, weights=ga[wl_])
                    continue
                a_, b_ = (own_ == j) & ~up, (own_ == j) & up
                if ga[a_].sum() > 60: S.setdefault('tcol', {})[q[0]] = (np.average(cl[a_], axis=0, weights=ga[a_]), np.average(cl[b_], axis=0, weights=ga[b_]) if ga[b_].sum() > 10 else None, float(np.average(gl[a_], weights=ga[a_])))
            own_ = np.array([part_.index(o) if o in part_ else -1 for o in range(len(Q))]+[-1])[own_]; Q = [Q[j] for j in part_]
            if not Q: continue
            dk_ = np.zeros(len(Q)+1)
        keep = ~thin(t, vf, phi, .09); keep &= (own_ >= 0) | all(q[6] == 1. and q[5] >= q[2]['h']-.5 for q in Q)
        if tile:                                                       # houses of the sheet that are not in the picture
            in_ = shapely.points(c[:, :2]-nz*.7); has = {q[0] for q in Q}; oth = [g for i, g, it in buildings(S, area.buffer(4)) if i not in has]
            if oth:                                                    # a face whose inner side lies in another house belongs to that house
                z = np.zeros(len(t), bool); z[shapely.STRtree(oth).query(in_, predicate='intersects')[0]] = True; own_[z & ~np.isin(np.arange(len(t)), T.query(in_, predicate='intersects')[0])] = -1
            has = {q[0] for q in Q}; rest = [g for i, g, it in buildings(S, block) if i not in has]; keep &= (own_ >= 0) | (t[:, :, 2].max(1)-float(H([[0., 0.]])[0]) < 24); T2 = shapely.STRtree(rest) if rest else None
            if T2 is not None: ij = T2.query(shapely.points(c[:, :2]), predicate='dwithin', distance=1.3)[0]; z = np.zeros(len(t), bool); z[ij] = True; keep &= ~(z & (own_ < 0))
        for q in Q:                                                    # shafts inside the model end below the storey that is shown in section
            if q[5] < float(q[2]['h'])-.5:
                n_ = t[shapely.intersects(shapely.box(*q[7].buffer(1.5).bounds), shapely.polygons(t[:, :, :2]))]; sh_ = section(n_.reshape(-1, 3), np.arange(3*len(n_)).reshape(-1, 3), q[5]+q[3]-zb-.2, True, inner=True) if len(n_) else []
                if sh_: k_ = shapely.contains_xy(unary_union(sh_).buffer(.4), c[:, 0], c[:, 1]); ztop[k_] = np.minimum(ztop[k_], q[5]+q[3]-zb-3.4)
        if not tile and len(m.get('replaces') or []) > 1:              # canopies between the towers of a group: every face that touches a glazed tower, cut at its outline
            nr_ = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); z = np.flatnonzero((own_ < 0) & (np.abs(nr_[:, 2]) > .5*np.linalg.norm(nr_, axis=1)) & (t[:, :, 2].max(1)+zb < max(q[3]+.8*float(q[2]['h']) for q in Q))); a_, b_ = shapely.STRtree([q[7] if oid(q[0]) in GLAZED else Polygon() for q in Q]).query(shapely.polygons(t[z][:, :, :2]), predicate='intersects'); k_ = dk_[b_] > 0; own_[z[a_[k_]]] = b_[k_]
        if not tile and len(m.get('replaces') or []) > 1: keep &= own_ >= 0      # podium decks and bridges between the towers of a group
        full = t; kv, kf = np.unique(np.round(t.reshape(-1, 3), 1), axis=0, return_inverse=True); kf = kf.reshape(-1, 3)
        if tile:                                                       # street structures of which only a stub stands on the block
            n_ = len(kv); cc = connected_components(coo_matrix((np.ones(2*len(kf)), (np.r_[kf[:, 0], kf[:, 1]], np.r_[kf[:, 1], kf[:, 2]])), shape=(n_, n_)), False)[1][kf[:, 0]]; io = shapely.contains_xy(area, c[:, 0], c[:, 1]); tot = np.bincount(cc, ga); part = np.bincount(cc, ga*io)/np.maximum(tot, 1e-9); wd = np.bincount(cc, ga*io)/2; keep &= (own_ >= 0) | (part[cc] > .25) | (wd[cc] > 600)
            o_ = own_ < 0; hs_ = [g for i, g, it in buildings(S, area.buffer(15))]
            if hs_: z = np.flatnonzero(o_ & (t[:, :, 2].max(1)-float(H([[0., 0.]])[0]) > 9)); keep[z[np.unique(shapely.STRtree(hs_).query(shapely.points(c[z, :2]), predicate='dwithin', distance=7.)[0])]] = False
            c2 = connected_components(coo_matrix((np.ones(2*o_.sum()), (np.r_[kf[o_][:, 0], kf[o_][:, 1]], np.r_[kf[o_][:, 1], kf[o_][:, 2]])), shape=(n_, n_)), False)[1][kf[:, 0]]; k_ = keep & o_; a2 = np.bincount(c2[k_], ga[k_], minlength=n_); u2 = np.bincount(c2[k_], (ga*up)[k_], minlength=n_); keep &= ~o_ | ((a2[c2] > 160) & (u2[c2] > .3*a2[c2]))   # decks of footbridges and roads stay, loose walls and awnings of houses that are not shown go
        gz_ = np.array([oid(q[0]) in GLAZED for q in Q]+[False]); nr_ = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); fl_ = np.abs(nr_[:, 2]) > .5*np.linalg.norm(nr_, axis=1); hz_ = t[:, :, 2].max(1)-(np.array([q[3] for q in Q]+[0.])[own_]-zb)
        keep &= ~((dk_[own_] > 0) & (fl_ & (hz_ < dk_[own_]+1.6) | (hz_ < dk_[own_]+.3)) | alone & fl_ & (hz_ < 1.6))      # photographed pavement below a curtain wall
        t, w, ztop = t[keep], w[keep], ztop[keep]; n0 = len(w)
        if not n0: continue
        uv = d['uv'][w].astype(float) if 'uv' in d.files else np.zeros((n0, 3, 2)); F_ = unary_union([q[7] for q in Q]); nr_ = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); mx_ = shapely.distance(F_, shapely.points(t[:, :, :2].reshape(-1, 2))).reshape(-1, 3).max(1); g_ = dk_[own_[keep]] > 0; far = ((mx_ > np.where(g_, .3, 1.55)) & ((np.abs(nr_[:, 2]) > .5*np.linalg.norm(nr_, axis=1)) | (np.ptp(t[:, :, 2], axis=1) < 3.))) & ~shapely.contains_properly(area, shapely.polygons(t[:, :, :2]))      # canopies and decks that reach further than the picture end at the wall, not in splinters
        tr_ = area.difference(F_.buffer(1.7).difference(F_.buffer(-2.6, join_style=2).buffer(2.85, join_style=2))); a_ = clipmesh(t[~far], uv[~far], np.flatnonzero(~far), area, ztop[~far]); b_ = clipmesh(t[far], uv[far], np.flatnonzero(far), tr_, ztop[far]) if far.any() and not tr_.is_empty else None; t, uv, at, rim = a_ if b_ is None else (*[np.concatenate([a_[k_], b_[k_]]) for k_ in range(3)], a_[3])
        z = ~thin(t, vf, phi, .09) if len(t) else np.zeros(0, bool); t, uv, at = t[z], uv[z], at[z]; z = ~stubs(t, H, zb, area, unary_union([q[1] for q in Q])) if len(t) else np.zeros(0, bool); t, uv, at = t[z], uv[z], at[z]; z = ~loose(t, H, zb) if len(t) else np.zeros(0, bool); t, uv, at = t[z], uv[z], at[z]; src = w[at]; n = len(t); own2 = own_[keep][at] if n else at
        if not n: continue
        ti = d['ti'][src] if 'ti' in d.files else np.full(n, -1); mm = d['m'][src]; ph = ti >= 0; col = d['c'][src].astype(float); col = np.where(ph[:, None], 232., col*.80+np.array(hx('#DEDEDB'))*.20); mat = np.where(ph, PHOTO, np.where(mm == 1, GLASS, np.where((mm == 6) | (mm == 7), FACADE, MATTE))); f0 = sum(map(len, M.f)); od = np.argsort(np.where(ph, ti, -1), kind='stable'); t, uv, ti, mat, col, ph = t[od], uv[od], ti[od], mat[od], col[od], ph[od]
        if os.environ.get('STN_DUMP'): import pickle; pickle.dump(dict(t=t, own=own2[od], ti=ti, mm=mm[od], col=col, zb=zb, Q=[(q[0], q[1], q[7], q[3], q[5], float(q[2]['h'])) for q in Q], area=area, G=G), open(os.environ['STN_DUMP']+m['slug']+'.pkl', 'wb'))
        own2 = own2[od]; nr_ = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); la_ = np.linalg.norm(nr_, axis=1)+1e-9; up2 = np.abs(nr_[:, 2]) < .5*la_
        lo_ = np.array([q[3] for q in Q]+[0.])[own2]-zb+dk_[own2]; z = ~((dk_[own2] > 0) & (t[:, :, 2].min(1) < lo_-1.) & (t[:, :, 2].mean(1) < lo_+2.5)); t, uv, ti, mat, col, ph, od, own2, nr_, la_, up2 = t[z], uv[z], ti[z], mat[z], col[z], ph[z], od[z], own2[z], nr_[z], la_[z], up2[z]; n = len(t)      # splinters below the deck
        for j, q in enumerate(Q):                                      # curtain walls: clean glass in the main colour of their photographs, which only show what the glass mirrored on the day
            if gz_[j]:
                z = np.flatnonzero((own2 == j) & ph & up2); glaze(d, src[od], uv, ti, la_, z, col, m['slug']); mat[z] = GLAZE; ph[z] = False; k_ = np.flatnonzero((own2 == j) & up2 & (mat == FACADE)); mat[k_] = GLAZE
                if len(z): col[k_] = col[z[0]]
                if not dk_[j] and not alone: continue
                sl_ = np.abs(nr_[:, 2]) < .9995*la_; r2_ = (own2 == j) & ph & ~up2; swept = la_[r2_ & sl_].sum() > .5*la_[r2_].sum() and float(q[2]['h']) < 70; sl_ = sl_ | swept; z = np.flatnonzero((own2 == j) & ph & ~up2 & (sl_ | (t[:, :, 2].max(1)+zb-q[3] < .8*float(q[2]['h'])))); col[z] = np.where(sl_[z, None], hx('#8FA3B0'), hx('#C4C5C3')); mat[z] = MATTE; ph[z] = False      # canopies and set-back roofs
        if len(set(mat) & {GLAZE}): z = mm[od] != 3; t, uv, ti, mat, col, ph, od = t[z], uv[z], ti[z], mat[z], col[z], ph[z], od[z]; n = len(t)      # light bands added to the model float before the facade
        if (dk_ > 0).any():                                            # rags of canopies and terraces that lead to the neighbour
            lo_ = lo_glaze(Q, own2, dk_, zb); z = np.flatnonzero((dk_[own2] > 0) & (t[:, :, 2].max(1) < lo_+14) & (~up2 | (np.ptp(t[:, :, 2], axis=1) < 3.)))
            if len(z):
                _, iv = np.unique(np.round(t[z].reshape(-1, 3), 1), axis=0, return_inverse=True); iv = iv.reshape(-1, 3); n_ = iv.max()+1; cc = connected_components(coo_matrix((np.ones(2*len(iv)), (np.r_[iv[:, 0], iv[:, 1]], np.r_[iv[:, 1], iv[:, 2]])), shape=(n_, n_)), False)[1][iv[:, 0]]; k_ = np.ones(len(t), bool); k_[z[np.bincount(cc, la_[z]*~up2[z]/2)[cc] < 45]] = False; t, uv, ti, mat, col, ph, od, own2, nr_, la_, up2 = t[k_], uv[k_], ti[k_], mat[k_], col[k_], ph[k_], od[k_], own2[k_], nr_[k_], la_[k_], up2[k_]; n = len(t)
            for j, w_ in wing.items(): lo_ = lo_glaze(Q, own2, dk_, zb); ct = t.mean(1); k_ = ~((own2 == j) & (~up2 | (np.ptp(t[:, :, 2], axis=1) < 3.)) & (t[:, :, 2].max(1) < lo_+23) & shapely.contains_xy(w_.buffer(2.), ct[:, 0], ct[:, 1])); t, uv, ti, mat, col, ph, od, own2, nr_, la_, up2 = t[k_], uv[k_], ti[k_], mat[k_], col[k_], ph[k_], od[k_], own2[k_], nr_[k_], la_[k_], up2[k_]; n = len(t)
        if (mat == GLAZE).any():                                       # no rooms behind parapets and screens and in columns: these stay dark at night
            z = np.flatnonzero(mat == GLAZE); un = nr_[z, :2]/np.maximum(np.linalg.norm(nr_[z, :2], axis=1), 1e-6)[:, None]; cz = t[z].mean(1); Pg, tg_ = roof_height(t, unary_union([q[7] for j, q in enumerate(Q) if gz_[j]]).buffer(1.)); tr2 = cKDTree(Pg); cu_ = [q for q in Q if q[5] < float(q[2]['h'])-.5]
            for q in cu_: k_ = shapely.contains_xy(q[7].buffer(1.), Pg[:, 0], Pg[:, 1]); tg_[k_] = np.maximum(tg_[k_], q[3]+q[5]-zb)
            hb = np.min([tg_[tr2.query(cz[:, :2]-un*b_)[1]] for b_ in (1.6, 2.8)], 0); dark_ = hb < cz[:, 2]-.8
            pk_ = np.c_[np.round(np.arctan2(un[:, 1], un[:, 0])*20), np.round((cz[:, :2]*un).sum(1)/.6)]; pk_ = np.unique(pk_, axis=0, return_inverse=True)[1].ravel(); vk = np.unique(np.c_[np.repeat(pk_, 3), np.round(t[z].reshape(-1, 3), 1)], axis=0, return_inverse=True)[1].reshape(-1, 3); n_ = vk.max()+1
            pc = connected_components(coo_matrix((np.ones(2*len(vk)), (np.r_[vk[:, 0], vk[:, 1]], np.r_[vk[:, 1], vk[:, 2]])), shape=(n_, n_)), False)[1][vk[:, 0]]; zt_, zu_ = np.full(n_, -1e9), np.full(n_, 1e9); np.maximum.at(zt_, pc, t[z][:, :, 2].max(1)); np.minimum.at(zu_, pc, t[z][:, :, 2].min(1)); sh_ = np.bincount(pc, la_[z]*dark_, minlength=n_)/np.maximum(np.bincount(pc, la_[z], minlength=n_), 1e-9); dark_ = np.where((zt_-zu_)[pc] < 45, sh_[pc] > .5, dark_)      # one decision for each low flat wall
            x0_, x1_ = np.full((n_, 2), 1e9), np.full((n_, 2), -1e9); np.minimum.at(x0_, pc, t[z][:, :, :2].min(1)); np.maximum.at(x1_, pc, t[z][:, :, :2].max(1)); wd_ = np.linalg.norm(x1_-x0_, axis=1)[pc]; lw = cz[:, 2] < lo_glaze(Q, own2[z], dk_, zb)+20; mat[z[dark_ | (wd_ < 2.2) & lw]] = GLAZE+1
            for j, w_ in wing.items(): k_ = z[(own2[z] == j) & (cz[:, 2] < lo_glaze(Q, own2[z], dk_, zb)+24) & shapely.contains_xy(w_.buffer(3.), cz[:, 0], cz[:, 1])]; mat[k_] = GLAZE      # the same rooms as the closed wing behind these faces
        nt = np.minimum(d['e'][src][od].astype(float)*1.2, 4.) if 'e' in d.files else None; M.part = 13; M.add(np.c_[t.reshape(-1, 3)[:, :2], np.full(3*n, zb), t.reshape(-1, 3)[:, 2]], np.arange(3*n).reshape(-1, 3), col, mat=mat, nt=nt); cutfaces(M, rim, area, zb)
        rm_ = (mm[od] == 1) & (mat == GLASS) & up2 & (np.ptp(t[:, :, 2], axis=1) > .8) & ((nt.max(1) < .02) if nt is not None else True) & (m['slug'] != 'gz_canton_tower')      # glass of modelled towers: rooms behind it at night, none behind parapets
        if rm_.any():
            Pg, tg_ = roof_height(t, unary_union([q[7] for q in Q]).buffer(1.)); z = np.flatnonzero(rm_); un = nr_[z, :2]/np.maximum(np.linalg.norm(nr_[z, :2], axis=1), 1e-6)[:, None]; cz = t[z].mean(1)
            if not len(Pg): Pg, tg_ = np.array([[q[7].centroid.x, q[7].centroid.y] for q in Q]), np.array([q[3]+q[5]-zb for q in Q])
            for q in Q:
                if q[5] < float(q[2]['h'])-.5: k_ = shapely.contains_xy(q[7].buffer(1.), Pg[:, 0], Pg[:, 1]); tg_[k_] = np.maximum(tg_[k_], q[3]+q[5]-zb)
            if len(Pg): tr2 = cKDTree(Pg); rm_[z] = np.min([tg_[tr2.query(cz[:, :2]-un*b_)[1]] for b_ in (1.6, 2.8)], 0) >= cz[:, 2]-.8
        M.rooms = getattr(M, 'rooms', []); M.rooms.append(f0+np.flatnonzero(rm_))
        import walldir; wc_ = walldir.code(p, d['v'], d['f'].astype(int))[src[od]].astype(int); M.wd = getattr(M, 'wd', []); k_ = np.flatnonzero((wc_ > 0) & (np.isin(mat, (FACADE, PHOTO, GLAZE, GLAZE+1)) | rm_)); M.wd.append((f0+k_, np.radians((wc_[k_]-1)/8)-r))      # window grids follow the common direction of a flat wall, not every single triangle
        for j in np.unique(ti[ph]): z = np.flatnonzero(ti == j); M.tex.append((f0+int(z[0]), A+f"models/{m['slug']}_t{j}.jpg", uv[z[0]:z[-1]+1]))
        for j, q in enumerate(Q):                                      # closed base up to the podium deck, of which only the part below the tower is drawn
            if dk_[j] > 0:
                b_ = MultiPolygon(polys(q[1].buffer(.3, join_style=2))); M.prism(b_, q[3], 0, dk_[j], hx('#BDBAB3'), hx('#B9B9B6'), mat=GLAZE+1); M.flat(MultiPolygon(polys(b_.difference(b_.buffer(-.55, join_style=2)))), q[3], dk_[j]+.04, hx('#33383B'), fl=NOLINE)
                if j in wing: k_ = np.flatnonzero((own2 == j) & (mat == GLAZE)); M.prism(MultiPolygon(polys(wing[j].buffer(-.35, join_style=2))), q[3], dk_[j], dk_[j]+22., hx('#C4C5C3'), col[k_[0]] if len(k_) else hx('#5A666E'), mat=GLAZE)
        for q in Q:                                                    # storeys in the cut, closed top
            i, g, it, zg, hv, hs, inG, _ = q; done.add(i); drawn.add(i); h = float(it['h']); h0 = float(it['h0']); gg = MultiPolygon(polys(g.buffer(-.25)))
            if tile and q[0] in fill_ and not gg.is_empty:             # a side without a wall in the sheet (it belongs to a neighbour): plain wall just behind the photographed ones
                kn = full[shapely.intersects(shapely.box(*g.bounds), shapely.points(full.mean(1)[:, :2]))]; th = roof_height(kn, gg)[1] if len(kn) else np.zeros(0); th = th[th > -1e8]; zr = min(float(np.percentile(th, 20))+zb-zg-1., hs) if len(th) else 0; wc = .85*fill_[q[0]]
                if zr > h0+3: M.prism(MultiPolygon(polys(g.buffer(-.7))), zg, h0, zr, tuple(wc), tuple(wc))
            if inG < 1.:
                near_ = full[shapely.intersects(shapely.box(*g.buffer(1.5).bounds), shapely.polygons(full[:, :, :2]))] if len(full) else full; vv, ff = near_.reshape(-1, 3), np.arange(3*len(near_)).reshape(-1, 3)
                Pr, top_ = roof_height(near_, gg)
                def inside(z):                                         # floor plate = outline of the model at that height, where its roof is at least a storey higher
                    k_ = top_ > z+zg-zb+2.7
                    if not k_.any(): return MultiPolygon()
                    q_ = section(vv, ff, z+zg-zb+1., True).intersection(unary_union(shapely.buffer(shapely.points(Pr[k_]), .8, cap_style='square')).buffer(1.2, join_style=2).buffer(-1.5, join_style=2)); return MultiPolygon([p for p in polys(gg.intersection(q_.buffer(-.3))) if p.area > 6])
                g0 = inside(max(h0, 0)+.1); ax = D.axis_of(dict(edges=[], poly=MultiPolygon(polys(g)))); z1_ = min(hs, h); P_, _ = D.grid(gg.buffer(-.8), ax, 7.5, 7.5); short_ = hs < h-.5; ze_ = hs-4.6 if short_ else min(hs, h)-1.5; zs_ = [max(h0, 0)+.1, *np.arange(max(h0, 0)+4.4, ze_, 4.)]
                def frame(q, z, dz):                                   # columns and core of one storey
                    k_ = shapely.contains_xy(q.buffer(-.5), P_[:, 0], P_[:, 1]) if len(P_) and not q.is_empty else np.zeros(len(P_), bool); v_, f_ = D.cube(-.4, .4, -.4, .4, z, z+dz)
                    if k_.any(): D.inst(M, v_, f_, np.tile(hx('#C9C6BF'), (len(f_), 1)), P_[k_], np.full(int(k_.sum()), float(np.arctan2(ax[1], ax[0]))), zg, fl=NOLINE); M.pt[-1][:] = 13
                    c_ = gg.buffer(-7.5).intersection(q)
                    if c_.area > 25: M.prism(MultiPolygon(polys(c_)), zg, z, z+dz, hx('#B9B5AD'), hx('#BFBBB3'))
                frame(g0, zs_[0], 3.4); M.flat(gg, zg, max(h0, 0)+.1, hx('#CBC6BD')); rooms(M, g0, zg, max(h0, 0)+.1, ax, int(it['seed']))
                for z in np.arange(max(h0, 0)+4.4, ze_, 4.):
                    gz_ = inside(z); frame(gz_, z, min(3.4, hs-3.3-z) if short_ else 3.4); rooms(M, gz_, zg, z, ax, int(it['seed'])+int(z)); M.flat(gz_, zg, z, hx(('#CBC6BD', '#C6C5C1', '#CEC7BA', '#C2C4C3')[(int(it['seed'])+int(z*7)) % 4])); M.flat(gz_, zg, z-.45, hx('#D9D5CC'), up=False, nt=(1.1, .98, .78)); [M.wall(np.array(r.coords)[:, :2], zg, z-.45, z, hx('#6A6D6E'), fl=NOLINE) for p_ in polys(gz_) for r in [p_.exterior, *p_.interiors]]
            if hs < h-.5 and h0 < hs:
                n_ = full[shapely.intersects(shapely.box(*g.buffer(1.5).bounds), shapely.polygons(full[:, :, :2]))]; a_ = (n_.reshape(-1, 3), np.arange(3*len(n_)).reshape(-1, 3), hs+zg-zb-.2, True); sec = section(*a_); sec = MultiPolygon([p for p in polys(sec.intersection(g.buffer(4.) if inG == 1. else gg)) if p.area > 12]); sec = sec if sec.area > .4*gg.area else inside(hs-3) if inG < 1. else gg
                storey(M, sec, zg, hs, max(h0, 0), side=False, real=None if inG == 1. else g.boundary)
            if hs < hv: glass(M, MultiPolygon(polys(gg.intersection(G.buffer(-.35)))), H, zg, max(h0, hs), max(min(hv, 16.), min(hv, hs+7)))
    return done
def railhall(M, S, vf, H, E, V, roof=True):
    """roof and walls of the building model over the far half of a main-line station, cut parallel to the platforms; rows of seats on the floor of the waiting hall"""
    import proj; R = S['railhall']; n = np.array([-R['d'][1], R['d'][0]]); ax = R['d']; n = n*np.sign(n@vf)
    if roof: roof_(M, S, vf, H, E, V)
    g = R['floor'].buffer(-5.).difference(R['used'].buffer(3.)); P, J = D.grid(g, n, 3.4, 7.5, np.zeros(2)); ij = np.round(P@ax/7.5); P = P[np.round(P@n/3.4) % 6 != 0] if len(P) else P; D.benches(M, P, n, R['z'], np.random.default_rng(5)) if len(P) else None
def roof_(M, S, vf, H, E, V):
    import proj; R = S['railhall']; m = landmarks()[R['lm']]; d = np.load(A+f"models/{m['slug']}.npz"); x, y = proj.ll2xy(m['lon'], m['lat']); x, y = float(x)-S['ox'], float(y)-S['oy']; v = d['v'].astype(float); r = np.radians(m.get('rot', 0) or 0); v = np.c_[v[:, 0]*np.cos(r)+v[:, 1]*np.sin(r)+x, -v[:, 0]*np.sin(r)+v[:, 1]*np.cos(r)+y, v[:, 2]]; z0 = R['z']-float(H([[x, y]])[0]); v[:, 2] = np.where(v[:, 2] < z0, v[:, 2]*E, z0*E+v[:, 2]-z0)      # up to the hall floor stretched like the storeys
    ax = R['d']; n = np.array([-ax[1], ax[0]]); n = n*np.sign(n@vf); c = shapely.get_coordinates(R['g'])@n; q = c.min()+.72*(c.max()-c.min()); far = Polygon([ax*-999+n*q, ax*999+n*q, ax*999+n*(q+999), ax*-999+n*(q+999)]).intersection(box(*R['g'].buffer(40).bounds))
    t = v[d['f'].astype(int)]; k = np.flatnonzero((t[:, :, :2]@n).max(1) > q); t = t[k]; t, _, at, rim = clipmesh(t, np.zeros((len(t), 3, 2)), np.arange(len(t)), MultiPolygon(polys(far)), np.full(len(t), 1e9)); src = k[at]; mm = d['m'][src]; col = d['c'][src].astype(float); w = len(t); M.part = 13; zb = float(H([[x, y]])[0]); nt = np.minimum(d['e'][src].astype(float)*1.2, 4.) if 'e' in d.files else None
    M.add(np.c_[t.reshape(-1, 3)[:, :2], np.full(3*w, zb), t.reshape(-1, 3)[:, 2]], np.arange(3*w).reshape(-1, 3), col, mat=np.where(mm == 1, GLASS, np.where((mm == 6) | (mm == 7), FACADE, MATTE)), nt=nt); cutfaces(M, rim, MultiPolygon(polys(far)), zb)
    pg = lambda g, z: unary_union([Polygon(V.uv(V.world(np.c_[np.array(r.exterior.coords)[:, :2], np.full(len(r.exterior.coords), z), np.zeros(len(r.exterior.coords))]))) for r in polys(g)]); T_ = V.uv(V.world(np.c_[t.reshape(-1, 3)[:, :2], np.full(3*w, zb), t.reshape(-1, 3)[:, 2]])).reshape(-1, 3, 2); T_ = shapely.polygons(np.concatenate([T_, T_[:, :1]], 1)); S['covers'] = [(R['z']+8, unary_union(T_[shapely.area(T_) > .05].tolist()).buffer(.3)), (R['z'], pg(R['floor'], R['z']))]+[(l['z'], pg(unary_union([u['g'].buffer(.1) for u in l['units']]), l['z'])) for l in S['levels'] if S['ground_z']+3 < l['z'] < R['z']-2]
def blob(r, zc, dx=0., dy=0., seed=1):
    """lumpy crown"""
    n, m = 8, 5; V = [[0, 0, zc-r*.8]]; rg = np.random.default_rng(seed)
    for i in range(1, m):
        a = np.pi*i/m-np.pi/2
        for j in range(n): b = 2*np.pi*(j+.5*(i % 2))/n; q = r*rg.uniform(.86, 1.08); V.append([q*np.cos(a)*np.cos(b), q*np.cos(a)*np.sin(b), zc+q*.92*np.sin(a)])
    V.append([0, 0, zc+r*.95]); F = [[0, 1+(j+1) % n, 1+j] for j in range(n)]
    for i in range(m-2):
        for j in range(n): a, b, c, d = 1+i*n+j, 1+i*n+(j+1) % n, 1+(i+1)*n+(j+1) % n, 1+(i+1)*n+j; F += [[a, b, c], [a, c, d]]
    e = 1+(m-2)*n; F += [[e+j, e+(j+1) % n, len(V)-1] for j in range(n)]; return np.array(V)+(dx, dy, 0), np.array(F)
BUS = [hx(c) for c in ('#A83A36', '#C9BB94', '#D9B548')]
def veg(S, block, grn):
    """green ground from the 10 m land cover (trees, shrub, grass) where the canopy model confirms it; corners rounded"""
    if not os.path.exists(A+'derived/canopy_4.tif'): return Polygon()
    c = 6.; X, Y = np.meshgrid(np.arange(block.bounds[0], block.bounds[2], c), np.arange(block.bounds[1], block.bounds[3], c)); X, Y = X.ravel(), Y.ravel(); h = np.nan_to_num(dem(A+'derived/canopy_4.tif', X+S['ox'], Y+S['oy'])); lc = near(A+'derived/landcover_10.tif', X+S['ox'], Y+S['oy']); k = ((lc == 2) | (lc == 3)) & (h > 1.) | (h > 5.)
    if not k.any(): return Polygon()
    g = unary_union([box(x-c/2-.1, y-c/2-.1, x+c/2+.1, y+c/2+.1) for x, y in zip(X[k], Y[k])]).buffer(-2.).buffer(5., quad_segs=4).buffer(-3., quad_segs=4).simplify(.3); return MultiPolygon([p for p in polys(g) if p.area > 60])
def near(path, x, y):
    import rasterio
    with rasterio.open(path) as d: return np.array([a[0] for a in d.sample(list(zip(x, y)))])
STREETLIGHT = (66., 50., 30.)                                          # lamp head about 9 m above the road, warm white
SHOP = [hx(c) for c in ('#B9524A', '#C98A3C', '#3F7C74', '#48658E', '#8A5A7A', '#D8C9A0', '#E6E4DE', '#5F6E5A', '#2F3A44', '#C4A24E')]; NEON = [(1., .18, .12), (1., .55, .12), (.15, .9, .75), (.25, .45, 1.), (1., .25, .7), (1., .85, .55), (.95, .97, 1.), (.4, 1., .35), (.8, .9, 1.), (1., .75, .2)]
def shopfronts(M, q, zg, pave, H, seed, top):
    """glazed ground-floor bays with a fascia, and projecting blade signs on street fronts (dressing, no names)"""
    r = np.random.default_rng(seed); M.part = 13; M.lamps = getattr(M, 'lamps', [])
    for p in polys(q):
        c = np.array(p.exterior.coords)[:, :2]; ccw = p.exterior.is_ccw
        for a, b in zip(c[:-1], c[1:]):
            L = np.linalg.norm(b-a)
            if L < 5: continue
            d = (b-a)/L; n = np.array([d[1], -d[0]]) if ccw else np.array([-d[1], d[0]]); m = (a+b)/2+n*1.6
            if not shapely.contains_xy(pave, *m): continue
            k = max(1, int(L//5.5)); w = L/k
            for i in range(k):
                o = a+d*(i+.5)*w; g = float(H(o+n*.5)[0])
                if g-zg > 1.8 or zg+top-g < 5: continue
                j = int(r.integers(len(SHOP))); M.lamps.append([*(o+n*1.5), g, 3.0, *(np.array((1., .86, .66))*5.+np.array(NEON[j])*1.6)]); col = np.array(SHOP[j])*.8+np.array(hx('#D9D7D2'))*.2; nt = np.array(NEON[j])
                m_ = max(2, int((w-.5)//1.35)); pw = (w-.5)/m_; ws = np.array((1., .84, .62) if r.random() < .6 else (.90, .95, 1.))*(.55+.5*r.random()); D.obox(M, o+n*.01, d, w-.4, .08, g, .05, 2.95, hx('#3A4145'))      # shop window: panes, lit back wall, goods, a darker door
                for e_ in range(m_):
                    x_ = o+d*((e_+.5)*pw-(w-.5)/2); u_ = .75+.4*r.random(); door = e_ == m_//2; D.obox(M, x_+n*.04, d, pw-.10, .08, g, .12 if door else .45, 2.80, hx('#5E6B70'), mat=GLASS, nt=tuple(ws*u_*(.55 if door else 1.)))
                    if not door:
                        for y_ in (-.27, 0., .27): h_ = .35+r.random()*.75; D.obox(M, x_+d*y_*pw+n*.07, d, pw*.20, .06, g, .45, .45+h_, hx(('#4A4038', '#6B3B33', '#38484F', '#7A6A45', '#54604A')[int(r.integers(5))]), nt=tuple(ws*.10), fl=NOLINE)
                D.obox(M, o+n*.10, d, w-.2, .28, g, 3.05, 3.95, tuple(col), nt=tuple(nt*.9))
                if r.random() < .22 and top > 12: z = 5+r.random()*2; h = 2.2+r.random()*3.4; D.obox(M, o+n*.95, n, 1.5, .22, g, z, min(z+h, top-1), tuple(col), nt=tuple(nt*1.4))
def shoplight(M, q, zg, pave, H, seed):
    """light in front of the street fronts of modelled and photographed houses; their own shop windows show in it (dressing)"""
    r = np.random.default_rng(seed); M.lamps = getattr(M, 'lamps', [])
    for p in polys(q.simplify(.8)):
        c = np.array(p.exterior.coords)[:, :2]; ccw = p.exterior.is_ccw
        for a, b in zip(c[:-1], c[1:]):
            L = np.linalg.norm(b-a)
            if L < 5: continue
            d = (b-a)/L; n = np.array([d[1], -d[0]]) if ccw else np.array([-d[1], d[0]])
            if not shapely.contains_xy(pave, *((a+b)/2+n*1.6)): continue
            k = max(1, int(L//5.5)); w = L/k
            for i in range(k):
                o = a+d*(i+.5)*w; g = float(H(o+n*.5)[0]); u = r.random()
                if g-zg > 1.8 or u > .8: continue
                M.lamps.append([*(o+n*1.5), g, 3.0, *(np.array((1., .86, .66) if u < .5 else (.94, .95, 1.))*(4.+3.5*r.random()))])
def over(l, vf, H, cot):
    """ground hidden behind a raised storey, seen from the camera"""
    g = unary_union([l['poly'].buffer(0)]+[e['track'].buffer(3.) for e in l['edges'] if 'track' in e])
    if g.is_empty: return Polygon()
    d = float(np.median(l['z']-H(np.array(g.envelope.exterior.coords)[:, :2])))*cot; return unary_union([g, shapely.affinity.translate(g, *(vf*max(d, 0)))]).buffer(1.5)
def cover(M, H, block, vf, E, c1, c=.4, low=2.):
    """share of an area that lies under something drawn more than 2 m above the ground, or is hidden by it from the camera"""
    from PIL import Image, ImageDraw
    d = M.get(); v = d['v']; f = d['f'][((d['fl'] & NOCAM) == 0)]; x0, y0, x1, y1 = block.bounds; w, h = int((x1-x0)/c)+1, int((y1-y0)/c)+1; up = (v[:, 2]-H(v[:, :2]))*E+v[:, 3]; f = f[up[f].min(1) > low]; im = Image.new('1', (w, h)); D_ = ImageDraw.Draw(im)
    for sh in (0., c1): q = ((v[:, :2]+vf[None]*up[:, None]*sh-(x0, y0))/c)[f].reshape(-1, 6); [D_.polygon(t, fill=1) for t in q.tolist()]
    a = np.array(im); X, Y = np.meshgrid(np.arange(w)*c+x0, np.arange(h)*c+y0)
    def share(g): bx = g.bounds; i0, i1, j0, j1 = [max(0, int(t)) for t in ((bx[0]-x0)/c, (bx[2]-x0)/c+1, (bx[1]-y0)/c, (bx[3]-y0)/c+1)]; k = shapely.contains_xy(g, X[j0:j1, i0:i1], Y[j0:j1, i0:i1]); return float(a[j0:j1, i0:i1][k].mean()) if k.any() else 1.
    return share
def street_labels(S, G, occl, vf, cover=lambda g: 0., cmax=.02, keep=(), tan=1.4):
    """places for the street names on the carriageway, kept free of traffic. S['slab']: (text, middle, direction, em size in m, length, major road)"""
    import text3d as X3; reg = 'HK' if S.get('op') == 'mtr' or S.get('reg') == 'HK' else 'SC'; r = np.array([vf[1], -vf[0]]); fr = G.buffer(-1.5).difference(occl); fr0 = G; shapely.prepare(fr0); out = S['slab'] = []; took = Polygon(); done = set(); shapely.prepare(fr); H_ = lambda p: float(S['H'](np.asarray(p)[None])[0])
    def seen(w):
        """is the ground of a name in view, or does a rise of the terrain or a floor of the station stand before it?"""
        z_ = H_(shapely.get_coordinates(w.centroid)[0])
        if any(l['z'] > z_+.9 and shapely.affinity.translate(l['poly'], *(np.asarray(vf)*(l['z']-z_)/tan)).buffer(1.2).intersects(w) for l in S['levels']): return False      # a floor of the station stands before it
        x0, y0, x1, y1 = w.bounds; X, Y = np.meshgrid(np.linspace(x0, x1, 9), np.linspace(y0, y1, 9)); P = np.c_[X.ravel(), Y.ravel()]; P = P[shapely.contains_xy(w, P[:, 0], P[:, 1])]; h = S['H'](P)
        for s in np.arange(2., 90., 2.):
            q = P-np.asarray(vf)*s; k = shapely.contains_xy(fr0, q[:, 0], q[:, 1])
            if k.any() and (S['H'](q[k]) > h[k]+s*tan+.05).any(): return False
        return True
    for nm, mid, d, mm, L, major in keep:                              # places that are still good stay
        w = LineString([mid-d*L/2, mid+d*L/2]).buffer(mm*.62, cap_style='flat')
        if w.buffer(.5).within(fr) and cover(w) < cmax and seen(w): out.append((nm, mid, d, mm, L, major)); took = took.union(w.buffer(1.2)); done.add(next((zh or en for g, zh, en, m_ in S.get('streets', []) if (zh or en) and nm.startswith(zh or en)), nm))
    for g, zh, en, major in S.get('streets', []):
        if (zh or en) in done: continue
        for t in sorted(lns(g.intersection(fr)), key=lambda q: -q.length)[:2]:
            if (zh or en) in done: break
            mm = 4.6 if major else 3.3; ok = False
            for nm in dict.fromkeys([' '.join(x for x in (zh, en) if x), zh or en]):
                L = X3.width(nm, mm, reg)
                for m in np.arange(L*.54+1, t.length-L*.54, 4.)[:60]:
                    a, b = [np.array(t.interpolate(m+s*L/2).coords[0][:2]) for s in (-1, 1)]; mid = np.array(t.interpolate(m).coords[0][:2]); w = LineString([a, b]).buffer(mm*.62, cap_style='flat')
                    if np.linalg.norm(b-a) > L*.985 and np.linalg.norm((a+b)/2-mid) < mm*.35 and not w.intersects(took) and w.buffer(.5).within(fr) and abs(H_(mid)-(H_(a)+H_(b))/2) < .35 and cover(w) < cmax and seen(w): ok = True; break
                if ok: break
            if not ok: continue
            d = (b-a)/np.linalg.norm(b-a); d = d if d@r > 0 else -d; out.append((nm, (a+b)/2, d, mm, L, major)); took = took.union(w.buffer(1.2)); done.add(zh or en)
    return took
YARD = {'hung-hom'}                                                    # open yards without mapped street lamps in the block
def yard(M, S, H, G):
    """a few lamp posts on open ground that has none in the official data (dressing)"""
    m = hx('#8B949A'); M.lamps = getattr(M, 'lamps', []); x0, y0, x1, y1 = G.bounds; P = np.array([(x+(13. if j % 2 else 0), y) for j, y in enumerate(np.arange(y0+6, y1, 24.)) for x in np.arange(x0+6, x1, 27.)]); P = P[shapely.contains_xy(G.buffer(-1.5), P[:, 0], P[:, 1])]; at = [l[:2] for l in M.lamps if l[3] > 6]; n = 0
    for p in P:
        if any(np.hypot(p[0]-q[0], p[1]-q[1]) < 20 for q in at): continue
        z = float(H(p[None])[0]); d = np.array([1., 0.]); D.obox(M, p, d, .16, .16, z, .1, 9., m, mat=METAL, fl=NOLINE)
        for s_ in (1, -1): D.obox(M, p+d*s_*.55, d, 1.0, .10, z, 8.95, 9.05, m, mat=METAL, fl=NOLINE); D.obox(M, p+d*s_*1.3, d, .8, .34, z, 8.90, 9.03, hx('#D8DADB'), nt=(7., 5.9, 4.2))
        M.lamps.append([*p, z, 8.6, *(1.15*np.array(STREETLIGHT))]); at.append(p); n += 1
    print('yard lamps', n, flush=True)
def lamps(M, cl, pave, H, block):
    """street lamps on the pavement, alternating sides (dressing)"""
    m = hx('#8B949A'); M.lamps = getattr(M, 'lamps', []); occ = []
    for g, wd, n, ow in cl:
        for i, s in enumerate(np.arange(8., g.length-4, 24.)):
            a, b = [np.array(g.interpolate(q).coords[0][:2]) for q in (max(0, s-1), min(g.length, s+1))]; d = (b-a)/max(np.linalg.norm(b-a), 1e-6); nn = np.array([-d[1], d[0]])*(1 if i % 2 else -1); p = (a+b)/2+nn*(wd/2+.7)
            if not shapely.contains_xy(pave, *p) or any(np.hypot(*(p-q)) < 13 for q in occ): continue
            occ.append(p); z = float(H(p[None])[0]); D.obox(M, p, d, .16, .16, z, .1, 9., m, mat=METAL, fl=NOLINE); D.obox(M, p-nn*.9, nn, 2., .10, z, 8.95, 9.05, m, mat=METAL, fl=NOLINE); q = p-nn*1.9; D.obox(M, q, nn, .9, .34, z, 8.90, 9.03, hx('#D8DADB'), nt=(7., 5.9, 4.2)); M.lamps.append([*q, z, 8.6, *STREETLIGHT])
def vehicles(M, cl, R, H, rng, hk=True):
    """traffic (dressing): Hong Kong keeps to the left with red taxis, double-deck buses and minibuses; the mainland to the right with cars, vans and single-deck buses"""
    KT = {}; dark = hx('#2E363B'); M.lamps = getattr(M, 'lamps', [])
    def car(L, W, h, cab, kind):
        q = [(D.cube(-L/2, L/2, -W/2, W/2, .28, h*.56), 0), (D.cube(-L*cab[0], L*cab[1], -W*.46, W*.46, h*.56, h*.93, .82, .88), 1), (D.cube(-L*cab[0]*.84, L*cab[1]*.84, -W*.41, W*.41, h*.93, h), 2)]
        return D.merge(q+[(D.cube(x-.32, x+.32, -W/2-.02, W/2+.02, 0, .62), 5) for x in (-L*.30, L*.30)]+[(D.cube(L/2-.02, L/2+.03, s-.2, s+.2, h*.36, h*.48), 3) for s in (-W*.36, W*.36)]+[(D.cube(-L/2-.03, -L/2+.02, s-.2, s+.2, h*.36, h*.50), 4) for s in (-W*.36, W*.36)])
    def bus(L, W, h, dk):
        q = [(D.cube(-L/2, L/2, -W/2, W/2, .35, h), 0), (D.cube(-L/2+.3, L/2-.3, -W/2+.2, W/2-.2, h, h+.06), 2)]; z = [(1.25, 2.1)]+([(2.85, 3.75)] if dk else [])
        q += [(D.cube(-L/2+.5, L/2+.03, -W/2-.03, W/2+.03, a, b), 1) for a, b in z]+[(D.cube(x-.07, x+.07, -W/2-.05, W/2+.05, a, b), 0) for a, b in z for x in np.arange(-L/2+1.9, L/2-.6, 1.45)]+[(D.cube(L/2-.02, L/2+.05, -.05, .05, a, b), 0) for a, b in z]+[(D.cube(x-.48, x+.48, -W/2-.02, W/2+.02, 0, .96), 5) for x in ((-L*.30, L*.30) if not dk else (-L*.33, -L*.22, L*.32))]+[(D.cube(L/2-.01, L/2+.05, s-.2, s+.2, .7, .9), 3) for s in (-W*.36, W*.36)]+[(D.cube(-L/2-.05, -L/2+.01, s-.2, s+.2, .7, .95), 4) for s in (-W*.38, W*.38)]
        return D.merge(q)
    T = dict(taxi=(car(4.7, 1.75, 1.5, (.33, .22), 0), hx('#B8342E'), hx('#D9DCDD')), car=(car(4.6, 1.82, 1.46, (.36, .20), 0), None, None), van=(car(5.0, 1.9, 2.05, (.46, .34), 0), hx('#DCDEDD'), hx('#E6E7E6')), mini=(bus(6.9, 2.1, 2.75, 0), hx('#E4DFC6'), hx('#3E7E5A')), bus=(bus(12., 2.5, 4.4, 1), None, hx('#E2E0DB')))
    if not hk: T['bus'] = (bus(12., 2.5, 3.1, 0), None, hx('#E2E0DB'))
    P = {k: ([], [], []) for k in T}; paint = [hx(c) for c in ('#E9EAEA', '#2B2F33', '#8C9296', '#C3C7C9', '#5B6B7C', '#6E3A38')]; occ = []
    for g, wd, n, ow in cl:
        for off in np.arange(-(n/2-.5), n/2, 1)*wd/n if n > 1 else [0.]:
            s = rng.uniform(2, 18)
            while s < g.length-3:
                u = rng.random(); k = 'taxi' if u < .24 else 'car' if u < .64 else 'van' if u < .80 else 'mini' if u < .90 else 'bus'; k = {'taxi': 'car', 'mini': 'van'}.get(k, k) if not hk else k; k = 'car' if wd/n < 3. and k in ('bus', 'mini') else k; hl = dict(bus=6., mini=3.5).get(k, 2.5)
                a, b = [np.array(g.interpolate(q).coords[0][:2]) for q in (max(0, s-1.5), min(g.length, s+1.5))]; d = (b-a)/max(np.linalg.norm(b-a), 1e-6); c = (a+b)/2+np.array([-d[1], d[0]])*off; dr = d if ow or (off > 0) == hk else -d   # left of the direction of travel
                nx = np.array([-dr[1], dr[0]])*1.05; e = np.array([c-dr*hl+nx, c+dr*hl+nx, c-dr*hl-nx, c+dr*hl-nx, c]); s += hl*2+rng.exponential(15.)+3
                if not shapely.contains_xy(R, e[:, 0], e[:, 1]).all() or any(np.hypot(*(c-o[0])) < hl+o[1]+.8 and abs((c-o[0])@np.array([-d[1], d[0]])) < 2.3 for o in occ): continue
                occ.append((c, hl)); P[k][0].append(c); P[k][1].append(np.arctan2(dr[1], dr[0])); P[k][2].append((BUS if k == 'bus' else paint)[rng.integers(3 if k == 'bus' else len(paint))])
    for k, (X, A, C) in P.items():
        if not X: continue
        fr_ = dict(bus=6., mini=3.45, van=2.5).get(k, 2.35)
        for x, t in zip(X, A): u = np.array([np.cos(t), np.sin(t)]); z = float(H(np.array(x)[None])[0]); M.lamps += [[*(x+u*(fr_+o)), z, h, *(np.array((1., .93, .80))*i)] for o, h, i in ((2., 1.5, 1.5), (4.2, 2.1, 2.9), (7.2, 2.8, 4.2), (11., 3.4, 3.6))]      # patch of the headlights
        (v, f, t), body, roof = T[k]; col = np.array([[body or c, dark, roof or c, hx('#F6F3E6'), hx('#8E2A26'), dark] for c in C], float); nt = np.zeros((len(f), 3)); nt[t == 3] = (9., 8.4, 7.2); nt[t == 4] = (2.2, .16, .08); nt[t == 1] = (.62, .47, .27) if k in ('bus', 'mini') else 0; X = np.array(X); D.inst(M, v, f, t, X, np.array(A), H(X)+.02, col=col, nt=np.tile(nt, (len(X), 1))); M.pt[-1][:] = 13
ABBR = set('HKU BOC AIA HKUST YMCA YWCA ICBC CITIC CUHK SOHO IFC ICC CEO USA UK HSBC PMQ BEA AXA EDPS HKFYG TWGHS TWGHs ELCHK SKH LKF K11 II III IV VI VII VIII IX XI XII ONE8 PCCW HKPC HKEX HKICC CMA CGCC MLC'.split()); SMALL = {'of', 'and', 'the', 'at', 'in', 'on', 'for', 'de', 'by', 'to'}
def casing(t):
    """capitalised register names in normal casing; abbreviations, possessives and names already in mixed case stay as published"""
    def w(m):
        s = m.group(0); a = s.upper().strip(".'’")
        if a in ABBR or any(c.isdigit() for c in s) or (len(a) <= 4 and a.isalpha() and not re.search('[AEIOUY]', a) and a not in ('ST', 'DR', 'MT', 'RD', 'NG')) or re.fullmatch(r'(?:[A-Z]\.)+[A-Z]?', s): return s
        return re.sub(r"(['’])([A-Z])(?=$)", lambda q: q[1]+q[2].lower(), '-'.join('’'.join("'".join(y[:1]+y[1:].lower() for y in x.split("'")) for x in p.split('’')) for p in s.split('-')))
    if not (len(t) > 4 and t.isupper()): return re.sub(r'\b(Cmb|Hku|Hsbc|Icbc|Ymca|Ywca|Boc|Aia)\b', lambda q: q[0].upper(), t)
    o = re.sub(r"[A-Z0-9.'’-]+", w, t); return ' '.join(x.lower() if i and x.lower() in SMALL else x for i, x in enumerate(o.split(' ')))
GENERIC = {'podium', 'block', 'tower', 'office', 'building', 'mansion', 'carpark', 'car park', 'market', 'temple', 'school', 'shopping centre', 'commercial centre', '平台', '大廈', '商場', '停車場', '辦公室', '街市', '學校'}
def base(zh, en): return re.sub(r'(?:第?[一二三四五六七八九十0-9A-Za-z]+[座期幢]|[A-Z]?座)$', '', zh), re.sub(r'[ ,]*(?:\(.*\)|(?:Block|Tower|Phase|Blk) ?[0-9A-Z]{0,3})$', '', en, flags=re.I)
def names(I, lm, S, cut={}, vf=None):
    """named buildings on the block: (zh, en, xy, ground, height)"""
    import pyarrow.parquet as pq
    p = A+'derived/bld_ids.parquet'; out = []; done = set()
    if not I or not os.path.exists(p): return out
    if not hasattr(names, 't'): names.t = pq.read_table(p, columns=['name', 'name_en'])
    for i, g, it, zg, hv in sorted(I, key=lambda q: -q[1].area*q[4]*(4. if q[2]['lm'] and lm.get(int(q[2]['lm']), {}).get('kind') not in ('tile', None) or lm.get(int(q[2]['lm']), {'kind': 'tile'}).get('kind') is None else 1.)):
        m = lm.get(int(it['lm'])) if it['lm'] else None; r = names.t.slice(i, 1).to_pylist()[0]; own = (unicodedata.normalize('NFKC', r['name'] or ''), unicodedata.normalize('NFKC', r['name_en'] or '')); zh, en = (re.sub('（.*?）', '', m['zh']) if S.get('reg') == 'SC' else m['zh'], m['en']) if m and m.get('kind') != 'tile' and not (len(m.get('replaces') or []) > 1 and any(own) and re.search(r'&|\btowers\b', m['en'], re.I)) else own
        a = ''.join(re.findall(r'[\u3400-\u9fff0-9]+', zh)); en = casing(re.sub(r"(?<![sS])['’](?= |$)", '', re.sub(r'\s+', ' ', en).strip())); e = en or ' '.join(re.findall(r"[A-Za-z][A-Za-z'. &-]+", zh)).strip(); zh = a if re.search(r'[\u3400-\u9fff]', a) else ''
        if not (zh or e) or g.area < 150 or e.lower() in GENERIC or zh in GENERIC or re.search('substation|clinic|toilet|refuse|pumping|transformer|sewage|car ?park|store$', e, re.I): continue
        if S.get('reg') == 'SC' and re.fullmatch(r'\S{0,4}(座|栋|幢|号楼|单元|期)', zh or '') or S.get('reg') == 'SC' and not zh and re.fullmatch(r'(?i)(block|tower|building|no\.?) ?\w{0,3}', e or ''): continue      # a block number alone names nothing
        zb, eb = base(zh, e) if S.get('reg') != 'SC' or not m else (zh, e); zb = zb if eb != e or not e else zh; key = {x.lower() for x in (zb, eb) if x}; sc = g.area*hv*(3. if m and m.get('kind') != 'tile' else 1.)
        if key & done or out and sc < .10*top: continue
        top = top if out else sc
        done |= key; zh, e = zb or zh, eb or e; c = np.array(g.representative_point().coords[0]); hl = hv+1.
        if i in cut: r_ = LineString([c, c-np.asarray(vf)*400]).intersection(g); c = c-np.asarray(vf)*max([Point(c).distance(Point(v)) for q_ in lns(r_) for v in q_.coords] or [0.]); hl = .8*cut[i]      # shortened: the name stands on the facade, not on the cut
        out.append((zh, e, c, zg, hl, round(float(m['height_m'] if m and m.get('kind') != 'tile' and len(m.get('replaces') or []) <= 1 and m.get('height_m') else it['h'])) if i in cut else 0))      # full height below the name of a shortened building
    return out[:8]
