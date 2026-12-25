"""Hong Kong items without an official 3D model (procedural)"""
from kit import *
OSM = 'footprint OpenStreetMap (ODbL)'
@model('hk_pla_hq', '中國人民解放軍駐香港部隊大廈', 'PLA Forces Hong Kong Building', 'w101959095', 113, ['w101959095'], src='113 m, 28 storeys, 1979 (Wikipedia, Structurae); '+OSM)
def pla(m, s):
    W_, G, S_ = '#d9d6cc', '#5b6a73', '#c4c0b4'; c = obb(big(s.g('w101959095')), -15); m.push(c[0], c[1], 0, c[2]); H = 37.
    m.facade(chamfer(17, 17, 2.5), 0, 15, 15, S_, W_, .1, mat=0, smat=0)                 # stem
    for sx in (-1, 1):
        for sy in (-1, 1): m.box(sx*7.6, sy*7.6, 3.2, 3.2, 0, 24, W_)
    m.loft(chamfer(17, 17, 2.5), 15, chamfer(H, H, 5), 28, W_); m.facade(chamfer(H, H, 5), 28, 104, 3.45, G, W_, .5, mull=3., mc=W_, mw=1.1, md=.6, smat=0)
    for a in range(4):                                            # broad corner piers
        m.push(deg=90*a); m.box(H/2-3.2, -H/2-.1, 1.6, 1.4, 26, 106, '#e6e3da'); m.box(-H/2+5.6, -H/2-.1, 1.6, 1.4, 26, 106, '#e6e3da'); m.pop()
    m.prism(chamfer(H+1.2, H+1.2, 5), 104, 108, '#e6e3da', 0, '#a8a79f'); m.box(0, 0, 20, 20, 108, 113, W_, top='#9b9a93'); m.push(0, -H/2-.75, 105.9)
    st = np.array([[(1.7 if i % 2 == 0 else .68)*math.cos(math.pi/2+i*math.pi/5), (1.7 if i % 2 == 0 else .68)*math.sin(math.pi/2+i*math.pi/5)] for i in range(10)]); m.tris([[[0, 0, 0], [st[i][0], 0, st[i][1]], [st[(i+1) % 10][0], 0, st[(i+1) % 10][1]]] for i in range(10)], '#d0201c', 3); m.pop(); m.pop()

@model('hk_ocean_park_tower', '海洋摩天塔', 'Ocean Park Tower', 'w92241278', 72, ['w92241278'], q=2, src='72 m (not verified); cabin shown at mid height; '+OSM)
def opt(m, s):
    m.cyl(0, 0, 6.2, 0, 4.5, '#d8dcd9', 0, 24); m.cyl(0, 0, 1.55, 4.5, 68, '#f2f3f1', 2, 16)
    for a in range(4): t = a*math.pi/2; m.beam([1.7*math.cos(t), 1.7*math.sin(t), 4.5], [1.7*math.cos(t), 1.7*math.sin(t), 67], .3, '#c7ccce')
    m.revolve([(1.7, 40), (4.6, 41), (5.4, 42.2)], '#1f6fb0', 2, 24); m.cyl(0, 0, 5.4, 42.2, 45, '#3f6a86', 1, 24); m.revolve([(5.6, 45), (5.3, 46), (1.7, 47.2)], '#e8eef0', 2, 24); m.cyl(0, 0, 2.4, 67, 70, '#1f6fb0', 2, 16); m.cyl(0, 0, .2, 70, 73, '#eeeeee', 2, 5)

def light(m, r, h, col, cap='#c33b2e', band=None):
    m.cyl(0, 0, r, 0, h*.74, col, 0, 18, r*.72); m.cyl(0, 0, r*1.05, h*.74, h*.77, '#ffffff', 0, 18)
    for a in range(12): t = a*math.pi/6; m.beam([r*math.cos(t), r*math.sin(t), h*.77], [r*math.cos(t), r*math.sin(t), h*.77+1], .08, '#ffffff', 0)
    if band: m.cyl(0, 0, r*.93, h*.3, h*.46, band, 0, 18, r*.87)
    m.cyl(0, 0, r*.5, h*.77, h*.91, '#fff2bf', 3, 12); m.revolve([(r*.62, h*.91), (r*.4, h*.97), (.05, h*1.02)], cap, 0, 14)
for sl, zh, en, k, r, h, c in (('hk_lighthouse_cape_daguilar', '鶴咀燈塔', "Cape D'Aguilar Lighthouse", 'w97700183', 3.1, 9.7, '#efece2'), ('hk_lighthouse_green_island', '青洲燈塔', 'Green Island Lighthouse', 'w529918068', 2.9, 17.5, '#f6f5f0'), ('hk_lighthouse_waglan', '橫瀾燈塔', 'Waglan Lighthouse', 'n1293078858', 2.8, 16, '#f6f5f0')):
    model(sl, zh, en, k, h, [k] if k[0] == 'w' else [], q=1 if 'green' in sl else 2, src=('height 17.5 m OSM; ' if 'green' in sl else 'height estimated; ')+OSM)(lambda m, s, r=r, h=h, c=c: light(m, r, h, c))

def sts(m, boom_up=False, col='#c9502c', c2='#e9e6dc'):
    """ship-to-shore gantry crane; origin at waterside rail, +x towards the ship, rails along y"""
    g, b, hb, L = 30., 13., 44., 62.                             # rail gauge, half leg spacing, boom height, outreach
    for y in (-b, b):
        for x in (0, -g): m.beam([x, y, 0], [x, y*.92, hb], 1.5, col); m.box(x, y, 3.2, 7, 0, 2, '#3a3d40')
        m.beam([0, y, 12], [-g, y, 12], 1.2, col); m.beam([0, y*.92, hb], [-g, y*.92, hb], 1.4, col); m.beam([-g, y, 13], [0, y*.92, hb-2], .8, col); m.beam([0, y*.92, hb], [-6, 0, hb+27], 1.2, col); m.beam([-g, y*.92, hb], [-6, 0, hb+27], .7, col)
    for x in (0, -g): m.beam([x, -b, 11], [x, b, 11], 1.2, col); m.beam([x, -b*.92, hb], [x, b*.92, hb], 1.6, col)
    for y in (-3, 3):
        m.beam([-g-16, y, hb+1.5], [2, y, hb+1.5], 1.3, c2); e = np.array([2+L*math.cos(1.36), y, hb+1.5+L*math.sin(1.36)]) if boom_up else np.array([2+L, y, hb+1.5]); m.beam([2, y, hb+1.5], e, 1.3, c2)
        for t in (.45, .92): p = np.array([2, y, hb+1.5])+(e-[2, y, hb+1.5])*t; m.beam([-6, y*.3, hb+27], p, .35, '#8b8f92')
        m.beam([-6, y*.3, hb+27], [-g-12, y, hb+2], .35, '#8b8f92')
    m.box(-g-6, 0, 12, 8, hb+2, hb+8, '#dedfdb'); m.box(-4, 0, 5, 5, hb-5, hb-1.5, '#f0f0ec')
CR = A+'/data/raw/landmarks_hk/cranes.json'
if os.path.exists(CR):
    import json; _cr = json.load(open(CR)); _c0 = np.mean([[q[0], q[1]] for q in _cr], 0)
    @model('hk_kwai_tsing_cranes', '葵青貨櫃碼頭岸吊', 'Kwai Tsing Container Terminals quay cranes', tuple(xy2ll(*_c0)), 75, [], src=f'{len(_cr)} crane positions, directions and boom states measured in the LandsD 3D Visualisation Map (generic layer); crane shape generic', absz=True)
    def cranes(m, s):
        V = {}; cols = (('#c9502c', '#e9e6dc'), ('#2f62a3', '#e4e7e9'), ('#d8d9d6', '#c9ccca'), ('#3f7d6a', '#e4e6e0'))
        for x, y, a, up, k in _cr:
            key = (bool(up), int(k) % 4)
            if key not in V: q = Mesh(); sts(q, key[0], *cols[key[1]]); V[key] = q.clean()
            m.push(x-s.o[0], y-s.o[1], 5.2, a); v, f, c, t = V[key]; m.add(v, f, c, t); m.pop()
