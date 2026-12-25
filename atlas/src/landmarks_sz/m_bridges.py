"""Bridges and Link island not covered by landmarks_gz (which has Humen, Nansha, Shenzhong, Zhongshan bridges). z = metres above mean sea level for bridges."""
from tw import *
from reg import reg
import geo
CONC = '#d9d9d3'
def strut(m, a, b, wa, wb, ang, c=CONC, mat=MATTE):
    """tapering box from a to b; sizes (along ang, across)"""
    R = [np.column_stack([np.array(rect(w[0], w[1], 0, 0, ang))+np.array(p[:2]), np.full(4, p[2])]) for p, w in ((a, wa), (b, wb))]; m.grid(np.array(R), c, mat, closed=True); m.poly(Polygon(R[1][:, :2]), float(b[2]), c, mat)
def cab(m, a, b, r=.32, c='#eef0ee'): m.tube([list(a), list(b)], r, c, METAL, 4, cap=False)

HKP, SZP = (113.95592, 22.47591), (113.94833, 22.48537)
def centreline(lon, lat, R=330):
    """median line between the two mapped carriageways near a pylon, in PRDTM metres: function s -> (x,y), s from the point nearest the pylon"""
    from shapely import wkb
    from shapely.geometry import LineString
    L = []
    for (g,) in geo.con().execute(f"select geometry from '{geo.C}/segment.parquet' where names.primary like '深圳灣公路大橋%' and class='motorway' and bbox.xmax>{lon-.004} and bbox.xmin<{lon+.004} and bbox.ymax>{lat-.004} and bbox.ymin<{lat+.004}").fetchall():
        g = wkb.loads(bytes(g)); X, Y = geo.ll2xy(*np.array(g.coords)[:, :2].T); L.append(LineString(np.column_stack([X, Y])))
    L = sorted(L, key=lambda l: -l.length)[:2]; p = Point(*map(float, geo.ll2xy(lon, lat))); o = L[0].project(p); s0 = np.linspace(-R, R, 45); P = np.array([L[0].interpolate(o+s).coords[0] for s in s0]); Q = np.array([L[1].interpolate(L[1].project(Point(*q))).coords[0] for q in P]); C = (P+Q)/2
    if C[-1][1] > C[0][1]: C = C[::-1]; P = P[::-1]; Q = Q[::-1]                                              # s grows southwards
    k = int(np.argmin(np.hypot(*(C-[p.x, p.y]).T))); d = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; d -= d[k]; gap = float(np.median(np.hypot(*(P-Q).T)))
    return (lambda s: np.array([np.interp(s, d, C[:, 0]), np.interp(s, d, C[:, 1])])), gap
def mast(m, c, p, top, lean, main, back, n, deck=42.):
    f, gap = centreline(*p); o = np.array([c.x0, c.y0]); P = lambda s, v=0., z=0.: (lambda q, t: np.r_[q-o+v*np.array([-t[1], t[0]]), z])(f(s), (f(s+3)-f(s-3))/np.hypot(*(f(s+3)-f(s-3)))); t = P(4)-P(-4); an = np.degrees(np.arctan2(t[1], t[0])); hw = 19.3
    S = np.linspace(-min(back, main)-60 if lean > 0 else -main-30, main+30 if lean > 0 else back+60, 25); sec = [(-hw, -.3), (hw, -.3), (hw, -1.4), (8, -4.4), (-8, -4.4), (-hw, -1.4)]; m.grid(np.array([[P(s, v, deck+z) for v, z in sec][::-1] for s in S]), '#cdd2d2', METAL, closed=True)
    for v in (-hw, hw): m.tube([P(s, v, deck+.8) for s in S], .28, '#e8ebe9', METAL, 4, cap=False)
    m.box(*P(0)[:2], -6, 4, 34, 46, an, ('#b9bbb6', MATTE), '#c2c4bf'); d = -np.sign(lean); foot, head = P(0, 0, 3), P(d*abs(lean), 0, top)  # leans to -s for lean>0
    mid = foot+(head-foot)*(deck/top); strut(m, foot, mid, (13, 9), (10, 7), an); strut(m, mid, head, (10, 6), (5.5, 4), an)
    for i in range(n):
        q = (i+1)/n; a = foot+(head-foot)*((deck+(top-deck)*(.30+.66*q)-3)/(top-3))
        for v in (-.9, .9): cab(m, a+[0, 0, 0], P(np.sign(lean)*(22+(main-22-8)*q), v, deck+.4)); cab(m, a, P(-np.sign(lean)*(18+(back-26)*q), v, deck+.4))
    for s in (np.sign(lean)*main, -np.sign(lean)*back): m.box(*P(s)[:2], -6, deck-4.2, 4, 15, an, (CONC, MATTE), CONC); m.box(*P(s)[:2], -6, 2.5, 12, 26, an, ('#b9bbb6', MATTE), '#c2c4bf')
SRC = ['HK Highways Department factsheet (spans, stay pairs, tower heights)', 'OSM carriageways', 'ground module bridges.json (pylon positions)']
@reg('sz_bay_bridge_hk', '深圳湾公路大桥·香港段主塔', 'Shenzhen Bay Bridge, Hong Kong cable-stayed span', HKP, 158.7, 1, SRC, 'surveyed HK building layer via bridges.json 158.7 mPD; factsheet 155 m above pile cap', 'Lean angle and which side carries the main span inferred.', 4, zref='msl')
def bayhk(m, c): mast(m, c, HKP, 158.7, 26, 210, 150, 13)
@reg('sz_bay_bridge_sz', '深圳湾公路大桥·深圳段主塔', 'Shenzhen Bay Bridge, Shenzhen cable-stayed span', SZP, 139, 1, SRC, 'HK Highways factsheet: 139 m above pile cap (taken as z)', 'Lean angle and which side carries the main span inferred.', 4, zref='msl')
def baysz(m, c): mast(m, c, SZP, 139, -23, 180, 130, 12)

@reg('dg_shiziyang', '狮子洋大桥主塔（在建）', 'Shiziyang Bridge towers (under construction)', (113.5638, 22.85344), 342, 2, ['Xinhua 2026-03-26 (towers topped out, 342 m, 6 cross-beams)', 'bridges.json positions'], 'Xinhua 342 m', 'Towers only: no main cables, no deck in place. Tower outline portal by rule; position +-20 m.', 3, zref='msl')
def shizi(m, c):
    A, B = [np.array(list(map(float, geo.ll2xy(*p))))-[c.x0, c.y0] for p in ((113.55363, 22.85062), (113.57397, 22.85626))]; an = np.degrees(np.arctan2(*(B-A)[::-1])); v = rot([0, 1], an)
    for p in (A, B):
        m.box(*p, -6, 6, 44, 92, an, ('#b9bbb6', MATTE), '#c2c4bf'); w = lambda z: np.interp(z, [6, 342], [33, 23.5])
        for s in (-1, 1): strut(m, np.r_[p+v*s*w(6), 6], np.r_[p+v*s*w(342), 342], (17, 13), (11, 9), an, '#d3d6d4'); m.box(*(p+v*s*w(342)), 342-4, 342, 14, 10.5, an, ('#c3c8c7', METAL), '#d3d6d4')
        for z, h in ((52, 8), (108, 8), (164, 8), (220, 8), (276, 8), (326, 9)): m.box(*p, z, z+h, 8.5, 2*w(z)-9, an, ('#cbcfcd', MATTE), '#d9dcda', bottom=True)

@reg('sz_link_east_island', '深中通道东人工岛建筑与风塔', 'Shenzhen-Zhongshan Link, east island buildings & ventilation tower', '4eae4d77', 55, 1, ['OSM (tower 55 m, station heights)'], 'OSM 55 m', 'Vent-tower facets stylised.', 3)
def eisl(m, c):
    f = F('#7f9aa4', '#e4e4dd', fh=5, sp=.4, fin=6, fw=.8, fd=.9); g = c.fp('4eae').buffer(0); m.prism(g, 0, 15, f, '#a9b795', 1.2); q = g.buffer(-7)
    for s in getattr(q, 'geoms', [q]):
        if s.area > 60: m.prism(s, 15, 17, ('#e4e4dd', MATTE), '#93a97e', .4)
    for p, h in (('48c3', 6.6), ('4611', 8.0)): m.prism(c.fp(p), 0, h, f, '#cfd2cd', .8)
    x, y = np.array(list(map(float, geo.ll2xy(113.7650835, 22.5742075))))-[c.x0, c.y0]; r = [6.6, 6.0, 7.2, 9.0, 8.2]; z = [0, 16, 32, 50, 55]
    R = [np.column_stack([rot(ellipse(a, a*.84, 6), 30*(i % 2))+[x, y], np.full(6, h)]) for i, (a, h) in enumerate(zip(r, z))]
    m.loft([q[:, :2] for q in R], z, np.array([rgb(k) for k in ('#dfe2df', '#cfd6d6', '#eceeea', '#bcc8cb')], float), METAL); m.poly(Polygon(R[-1][:, :2]), 55, '#59666b')
