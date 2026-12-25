"""Stations, airport, ports, exhibition halls, TV tower."""
from tw import *
from reg import reg
def axes(a): return rot([1, 0], a), rot([0, 1], a)
def roofwave(m, g, zf, step, c, thick=2.5, **k): b = lambda x, y: zf(x, y)-thick; field(m, g, zf, step, c, edge=b, edge_c=k.pop('edge_c', None), **k); field(m, g, b, step*2, shade(c, .75), MATTE); return m

@reg('sz_airport_t3', '深圳宝安国际机场T3航站楼', "Shenzhen Bao'an Airport Terminal 3 (Fuksas)", 'e066130f', 43, 0, ['Structurae (1251x642x43 m)', 'Studio Fuksas', 'OSM footprint'], 'Structurae', 'Honeycomb skylight cells drawn about twice as large as built.', 5)
def t3(m, c):
    g = c.fp('e066').buffer(0); a = 115.; ex, ey = axes(a); D = edge_dist(g)
    def zf(x, y):
        d = D(x, y); s = x*ex[0]+y*ex[1]                                              # s>0 towards the concourse (NNW)
        H = np.interp(s, [-420, -330, -230, -120, 0, 120, 330, 420, 600], [27, 38, 43, 40, 33, 27, 25, 28, 24]); w = np.interp(s, [-300, -100, 60], [75, 60, 24]); e = np.clip(d/w, 0, 1); return 9+(H-9)*(1-(1-e)**2.1)**.62+.7*np.sin(s/21)*e
    def colf(ex_, ey_, i, j, col, mm): h = hexmask(i, j); col = col.copy(); col[h] = np.array(rgb('#8fa9b6'))*(1+m.rng.uniform(-.1, .1, (h.sum(), 1))); mm = mm.copy(); mm[h] = GLASS; return col, mm
    field(m, g, zf, 7.2, '#eceeec', edge=0, edge_c=('#8ca7b3', GLASS), colf=colf, ang=a, jit=.015, off=(2, 6)); q = g.buffer(3.5, quad_segs=2); r = ring_of(q); m.loft([r, r], [8, 10], '#f4f5f3', METAL); m.poly(q.difference(g.buffer(-1)), 10, '#f4f5f3', METAL); m.poly(q.difference(g.buffer(-1)), 8, '#c4c8c8', METAL, up=False)

@reg('sz_airport_sat', '深圳机场卫星厅', "Shenzhen Bao'an Airport Satellite Concourse", 'd601f014', 26, 2, ['OSM footprint'], 'estimated', '', 4)
def sat(m, c):
    g = c.fp('d601').buffer(0); D = edge_dist(g); zf = lambda x, y: 8+18*(1-(1-np.clip(D(x, y)/42, 0, 1))**2)**.6
    def colf(x, y, i, j, col, mm):
        d = D(x, y); k = (d > 7) & hexmask(i, j); col = col.copy(); col[k] = np.array(rgb('#8eabb9')); mm = mm.copy(); mm[k] = GLASS; return col, mm
    field(m, g, zf, 7.5, '#e9ebea', edge=0, edge_c=('#86a2af', GLASS), colf=colf, jit=.015, off=(2, 6)); r = ring_of(g.buffer(2.5)); m.loft([r, r], [7.4, 9], '#f5f6f4', METAL); m.poly(g.buffer(2.5).difference(g.buffer(-1)), 9, '#f5f6f4', METAL)
    m.revolve([(14, 25), (14, 29), (0.1, 32)], '#dfe5e6', METAL, 24, *cen(g))

@reg('sz_airport_gtc', '深圳机场地面交通中心', "Bao'an Airport Ground Transportation Centre", '901b2e81', 28, 2, ['OSM footprint'], 'estimated', '', 3)
def gtc(m, c):
    g = c.fp('901b').buffer(0); D = edge_dist(g); zf = lambda x, y: 9+19*(1-(1-np.clip(D(x, y)/80, 0, 1))**2)**.6; hx = lambda x, y, i, j, col, mm: ((lambda h: (np.where(h[:, None], np.array(rgb('#8fb0bf'), float), col), np.where(h, GLASS, mm)))(hexmask(i, j))); field(m, g, zf, 8, '#e6e9e8', edge=0, edge_c=('#8ba6b3', GLASS), colf=hx, off=(3, 9))

@reg('sz_airport_atc', '深圳机场塔台', "Bao'an Airport Control Tower", '9e41314b', 98, 1, ['OSM'], 'OSM', '', 3)
def atc(m, c):
    m.box(0, 0, 0, 6, 34, 26, 28, F('#8da6b2', '#dedfda', fh=6, sp=.4), '#c9ccc9', 1); m.revolve([(5, 6), (4.2, 40), (4.4, 72), (8.5, 80), (8.5, 84)], np.array([rgb('#e9eae6')]*4, float), MATTE, 20); m.revolve([(7.4, 84), (8.8, 90)], '#6e93a6', GLASS, 20, cap=False); m.revolve([(9.3, 90), (9.3, 91.5), (3, 93)], '#f0f1ee', METAL, 20); m.tube([[0, 0, 93], [0, 0, 98]], .35, '#d44', METAL, 5)

@reg('sz_north_station', '深圳北站', 'Shenzhen North Railway Station', 'd307ca7e', 43.6, 1, ['OSM building parts', 'design literature (43.6 m)'], 'design data 43.6 m (single source)', 'Rail hub with flat cantilevered hall roof and column-free platform canopies.', 4, also=['44c96f9d'])
def sznorth(m, c):
    P = sorted(c.parts(), key=lambda p: -p['g'].area); hall, can = P[0]['g'].buffer(0), [p['g'].buffer(0) for p in P[1:]]; cx, cy, L, W, a = obb(hall); ex, ey = axes(a); m.poly(c.fp('d307'), .4, '#a9aaa6')
    body = Polygon(rect(L-46, W-34, cx, cy, a)).intersection(hall); m.prism(body, 9, 34, F('#7f9fae', '#d9dcd8', fh=9, sp=.16, jit=.08, fin=12, fw=1.2, fd=1.4), '#c8cbc9'); m.prism(hall.buffer(-6, join_style=2), 6.5, 9, ('#cfd0cb', MATTE), '#d6d6cf', bottom=True)
    zf = lambda x, y: 41.6+2.0*np.cos(((x-cx)*ey[0]+(y-cy)*ey[1])/W*np.pi)**2
    def colf(x, y, i, j, col, mm):
        s = ((x-cx)*ex[0]+(y-cy)*ex[1]); t = ((x-cx)*ey[0]+(y-cy)*ey[1]); k = (np.floor(j+1e-6) % 5 == 0) & (abs(t) < W*.40); col = np.where(k[:, None], np.array(rgb('#8fb0bf'), float), col); return col, np.where(k, GLASS, mm)
    field(m, hall, zf, 27/5/.8660254, '#dfe3e3', edge=lambda x, y: np.full(len(np.atleast_1d(x)), 38.), edge_c=('#eff1ef', METAL), colf=colf, ang=a+90, jit=.012)
    und = lambda x, y: 38-6.5*np.clip(1-abs(((x-cx)*ey[0]+(y-cy)*ey[1]))/(W/2), 0, 1); field(m, hall, und, 24, '#9fa7a9', MATTE)
    v = m.V[-1], m.T[-1]; m.T[-1] = v[1][:, ::-1]
    for i in range(12):
        for s in (-1, 1):
            b = np.array([cx, cy])+ex*((i+.5)/12-.5)*(L-20)+ey*s*(W/2-9); 
            if hall.buffer(-2).contains(Point(b)): m.tube([[*b, 6], [*(b-ey*s*3), 38]], 1.1, '#e9ecea', METAL, 6, cap=False)
    for g in can:                                                                  # canopies: ridges along the tracks (perpendicular to the hall)
        x0, y0, l, w, b = obb(g); gg = g.buffer(-1); ox, oy = cen(gg)
        zc = lambda x, y: 15.5+2.6*abs(np.sin(((x-ox)*ex[0]+(y-oy)*ex[1])*np.pi/43))
        def cc(x, y, i, j, col, mm): k = np.isin(np.floor(j+1e-6) % 7, (0, 6)); return np.where(k[:, None], np.array(rgb('#7f97a2'), float), col), np.where(k, GLASS, mm)
        field(m, gg, zc, 43/7/.8660254, '#e8eae7', edge=lambda x, y: zc(x, y)-1.6, edge_c=('#f3f4f1', METAL), colf=cc, ang=a+90, jit=.012, under=True)
        for i in range(10):
            for j in range(5):
                q = np.array([x0, y0])+rot([((i+.5)/10-.5)*l, ((j+.5)/5-.5)*w], b)
                if g.contains(Point(q)): m.tube([[*q, 0], [*q, 15]], .8, '#dfe2e0', METAL, 5, cap=False)

@reg('sz_station', '深圳站', 'Shenzhen Railway Station (Luohu)', '2de51b36', 38, 2, ['OSM footprint'], 'estimated from 6 levels', 'Office slabs left and right of the central hall over the tracks.', 3)
def szst(m, c):
    g = c.fp('2de5'); cx, cy, L, W, a = obb(g); f = F('#7c98a4', '#e3ddcf', fh=5, sp=.45, fin=5, fw=1.1, fd=.6); m.prism(g, 0, 15, f, '#c4c4bd', 1); n = lambda u, v: np.array([cx, cy])+rot([u, v], a)
    for s in (-1, 1): m.box(*n(0, s*(W/2-13)), 15, 38, L-6, 24, a, f, '#b9bdb9', 1.4); m.plant(Polygon(rect(L-6, 24, *n(0, s*(W/2-13)), a)), 38, 4, 3)
    N = 7
    for i in range(N): u = -L/2+L*(i+.5)/N; m.gable(*n(u, 0), W-54, L/N*.92, 15, 25, a+90, '#a7bcc4', '#d9d4c6', 0, 0, GLASS)
    for u in (-L/2+8, L/2-8): m.box(*n(u, 0), 15, 32, 14, W-50, a, f.but(sp=.3), '#cfcac0', 1)

@reg('sz_luohu_port', '罗湖口岸', 'Luohu Port', '54fd7f58', 52, 1, ['OSM building parts (11 levels, tiled pyramid roofs)'], 'levels', 'Red-tiled double eaves.', 4)
def luohu(m, c):
    P = sorted(c.parts(), key=lambda p: (p['fl'] or 0, p['g'].area)); f = F('#7a939c', '#f0e6d2', fh=4.2, sp=.5, fin=6, fw=1.3, fd=.5); red = '#b9583a'
    base = [p for p in P if p['fl'] == 3][0]['g']; m.prism(base, 0, 13, f, '#cfc8b8', 1); body = max((p for p in P if p['fl'] == 11 and 'pyr' not in str(p.get('roof'))), key=lambda p: p['g'].area)['g']; cx, cy, L, W, a = obb(body); m.prism(rect(L, W, cx, cy, a), 0, 44, f, red)
    def eave(z, l, w, l2, w2, dz): r, q = rect(l, w, cx, cy, a), rect(l2, w2, cx, cy, a); m.loft([r, q], [z, z+dz], red, MATTE); m.poly(r, z, '#d8c9ac', MATTE, up=False)
    eave(34, L+30, W+30, L, W, 7); eave(43.5, L+12, W+12, L*.55, W*.45, 6); m.prism(rect(L*.55, W*.45, cx, cy, a), 49.5, 52, ('#e9dfca', MATTE), red)

@reg('sz_futian_port', '福田口岸', 'Futian Port', '20b29bfd', 32, 2, ['OSM footprint'], 'estimated', '', 3)
def futianport(m, c):
    g = c.fp('20b2'); cx, cy, L, W, a = obb(g); f = F('#7fa0ad', '#e2e2dc', fh=6, sp=.34, fin=8, fw=.9, fd=.8); m.prism(rect(L-10, W-12, cx, cy, a), 0, 24, f, '#ccc'); ex, ey = axes(a); zf = lambda x, y: 27+5*np.cos(((x-cx)*ex[0]+(y-cy)*ex[1])/L*np.pi)+1.2*np.sin(((x-cx)*ex[0]+(y-cy)*ex[1])/9)
    col = lambda x, y, i, j, col, mm: ((lambda k: (np.where(k[:, None], np.array(rgb('#8fb1bf'), float), col), np.where(k, GLASS, mm)))(abs(((x-cx)*ey[0]+(y-cy)*ey[1])) < 6)); field(m, Polygon(rect(L+6, W+10, cx, cy, a)), zf, 6, '#dde2e2', edge=lambda x, y: zf(x, y)-2, edge_c=('#f1f2ef', METAL), colf=col, ang=a, under=True)

@reg('sz_world', '深圳国际会展中心', 'Shenzhen World Exhibition & Convention Center', 'b01511f1', 42, 2, ['OSM building parts', 'Valode & Pistre / gooood'], 'estimated', '19 halls on a 1.75 km spine; undulating blue-grey spine canopy.', 4)
def szworld(m, c):
    P = c.parts(); g0 = max(P, key=lambda p: p['g'].area)['g'].buffer(0); cx, cy, L, W, a = obb(g0); a = a if np.cos(np.radians(a-98)) > 0 else a+180; ex, ey = axes(a); s_ = lambda x, y: (x-cx)*ex[0]+(y-cy)*ex[1]; t_ = lambda x, y: (x-cx)*ey[0]+(y-cy)*ey[1]
    C0, C1 = np.array(rgb('#8ea6c4'), float), np.array(rgb('#dfe5ea'), float); f = F('#8aa7b4', '#d8dcdc', fh=8, sp=.25, fin=9, fw=.9, fd=.8)
    for p in P:
        g = p['g'].buffer(0); 
        if g.equals(g0) or g.area < 300: continue
        x, y, l, w, b = obb(g); hall = bool(p['n']) and '号厅' in p['n']; lob = bool(p['n']) and '登录' in p['n']
        if hall or g.area > 20000 and not lob:
            m.prism(g.buffer(-3, join_style=2), 0, 20, f, '#ccc'); w0 = min(l, w) if abs(np.cos(np.radians(b-a))) < .5 else l; tt = lambda x_, y_, x=x, y=y: ((x_-x)*ex[0]+(y_-y)*ex[1]); ww = np.ptp(np.array(g.exterior.coords)@ex)
            zf = lambda x_, y_: 21+9*np.cos(np.clip(tt(x_, y_)/ww, -.5, .5)*np.pi)+1.8*np.cos(t_(x_, y_)/38)
            def colf(x_, y_, i, j, col, mm, tt=tt, ww=ww): k = np.clip(tt(x_, y_)/ww+.5, 0, 1)[:, None]; q = C0*(1-k)+C1*k; sk = abs(((tt(x_, y_)/27) % 1)-.5) < .1; q[sk] = rgb('#7d97a6'); return q*(1+m.rng.uniform(-.02, .02, (len(q), 1))), np.where(sk, GLASS, mm)
            field(m, g, zf, 9, '#ccd6de', edge=18, edge_c=('#e7eaeb', METAL), colf=colf, ang=a)
        elif lob:
            zf = lambda x_, y_: 24+10*np.clip(1-((x_-x)**2/(l/2)**2+(y_-y)**2/(l/2)**2), 0, 1)+2*np.cos(t_(x_, y_)/22); m.prism(g.buffer(-8), 0, 24, f.but(sp=.1), '#ccc'); field(m, g, zf, 9, '#b9c8d8', edge=22, edge_c=('#eef0f0', METAL), ang=a)
        else: m.prism(g, 0, 15, f, '#cdd2d2', 1)
    zs = lambda x, y: 31+5*np.cos(s_(x, y)/52)+4*np.cos(np.clip(t_(x, y)/42, -1, 1)*np.pi/2)
    def cs(x, y, i, j, col, mm): k = (.5+.5*np.sin(s_(x, y)/95))[:, None]; q = np.array(rgb('#7f97bd'), float)*k+np.array(rgb('#cbd7e2'), float)*(1-k); o = np.floor(s_(x, y)/8) % 2 == 0; q[o] *= .93; return q, mm
    field(m, g0, zs, 9, '#9fb3cc', edge=lambda x, y: zs(x, y)-3, edge_c=('#eef0f0', METAL), colf=cs, ang=a); m.poly(g0, 1, '#c9c9c2'); m.prism(g0.buffer(-14), 1, 17, ('#8fabb8', GLASS), '#c2c7c7')

def sts(o=None, col='#d8a63a', boom='#d8a63a', leg='#d8a63a', up=False):
    """ship-to-shore gantry crane, waterside = -y (boom reaches over water), rail gauge 30 m, boom 65 m out; up = boom raised"""
    m = M(); zb = 47; w = 13
    for sx in (-1, 1):
        for y in (0, 30): m.beam([sx*w, y, 0], [sx*w, y, zb], 1.7, 1.7, leg); 
        m.beam([sx*w, 0, 13], [sx*w, 30, 13], 1.6, 1.8, leg); m.beam([sx*w, 0, zb], [sx*w, 30, zb], 1.6, 1.8, leg); m.beam([sx*w, 0, 45], [sx*w, 30, 13], .9, .9, leg); m.beam([sx*w, 0, zb], [sx*4, 2, 76], 1.2, 1.2, leg); m.beam([sx*w, 30, zb], [sx*4, 2, 76], .9, .9, leg)
        for y in (0, 30): m.beam([sx*(w+4), y, 1], [sx*(w-9), y, 1], 1.8, 2, '#777')
        m.beam([sx*3, 0, zb+2.5], [sx*3, 52, zb+2.5], 1.4, 2.8, boom); e = np.array([sx*3, -9, zb+66]) if up else np.array([sx*3, -66, zb+2.5]); m.beam([sx*3, 0, zb+2.5], e, 1.4, 2.6, boom); m.beam([sx*4, 2, 76], e*[1, .55, 1] if not up else e, .5, .5, boom); m.beam([sx*4, 2, 76], [sx*3, 48, zb+3], .5, .5, boom)
    for y, z in ((0, 13), (30, 13), (0, zb), (30, zb)): m.beam([-w, y, z], [w, y, z], 1.5, 1.8, leg)
    m.beam([-4, 2, 76], [4, 2, 76], 1.5, 1.5, boom); m.box(0, 38, zb+4, zb+10, 9, 14, 0, ('#eceeea', MATTE), '#dfe1dd'); 
    if not up: m.box(0, -24, zb-3, zb+1, 5, 5, 0, ('#e9ebe8', MATTE), '#ccc')
    # walkways, stair tower, bogies, hoist ropes, lamps
    for sx in (-1, 1):
        for y in (0, 30):
            for q in range(4): m.box(sx*(w+4-q*3.6), y, 0, 1.3, 2.6, 1.1, 0, ('#4a4d4e', MATTE), '#6a6d6e')
        if not up: m.box(sx*4.6, -32, zb+3.6, zb+3.8, 1.1, 66, 0, ('#c9ccca', METAL), '#c9ccca'); m.beam([sx*5.1, 0, zb+4.8], [sx*5.1, -65, zb+4.8], .1, .1, '#e8c94a')
    for j in range(9): z0 = 3+j*4.8; m.beam([w+1.6, 24+3*(j % 2), z0], [w+1.6, 27-3*(j % 2), z0+4.8], .9, .25, '#d9dbd8'); m.box(w+1.6, 27-3*(j % 2), z0+4.7, z0+4.85, 1.6, 1.8, 0, ('#d9dbd8', METAL), '#d9dbd8')
    if not up:
        for sx in (-1, 1):
            for dy in (-2, 2): m.beam([sx*1.8, -24+dy, zb-3], [sx*1.8, -24+dy, 24], .12, .12, '#3d4143')
        m.box(0, -24, 22.6, 24, 12.2, 2.2, 0, ('#e2b13c', METAL), '#e2b13c')
    m.em = tuple(8*np.array([1, .86, .66]))
    for y in ((-14, -30, -46, -60) if not up else (6,)) + (10, 28):
        for sx in (-1, 1): m.box(sx*3.4, y, zb+.45, zb+1.25, 1., 1., 0, ('#f3f1e8', METAL), '#f3f1e8', bottom=True)
    m.em = (2.2, .12, .06); m.box(0, 2, 76.7, 77.5, .8, .8, 0, ('#c93a2a', MATTE), '#c93a2a'); m.em = None
    return m

def quays(m, c, spec, cx, cy, up=(3, 7)):
    """spec: [(px0,py0,px1,py1,n,colour)] map-crop pixels (6.633 m) of the port crops -> quay edge, water on the right-hand side of p0->p1"""
    k = 5200/784; C = {}; t = 0
    for a, b, d, e, n, col in spec:
        p, q = np.array([cx+(a-392)*k-c.x0, cy-(b-392)*k-c.y0]), np.array([cx+(d-392)*k-c.x0, cy-(e-392)*k-c.y0]); L = np.hypot(*(q-p)); u = (q-p)/L; inn = np.array([-u[1], u[0]]); ang = np.degrees(np.arctan2(u[1], u[0]))
        for i in range(n):
            g = np.floor(i/3); s = 45+(L-90)*(i+.5+.22*(1-(i % 3)))/n; o = (i % 7) in up; key = (col, o); C.setdefault(key, sts(col=col, boom=col, leg=shade(col, .96), up=o)); w = p+u*s+inn*4; m.join(C[key], *w, 0, ang)
PORT = ['Port layout from Sentinel-2 quay lines; crane type generic STS (positions, number and colours estimated)']
@reg('sz_yantian_cranes', '盐田港岸桥', 'Yantian International Container Terminals - quay cranes', (114.2745, 22.5745), 113, 2, PORT, 'typical STS crane', 'Crane number/spacing/colour schematic.', 3)
def yantian(m, c): quays(m, c, [(218, 489, 404, 328, 19, '#4d77a6'), (404, 328, 544, 485, 16, '#4d77a6'), (759, 476, 520, 203, 20, '#c9d2d8'), (94, 645, 207, 547, 9, '#4d77a6')], 58107, -36213)
@reg('sz_shekou_cranes', '蛇口·赤湾·妈湾港岸桥', 'Shekou / Chiwan / Mawan container terminals - quay cranes', (113.8890, 22.4600), 113, 2, PORT, 'typical STS crane', 'Crane number/spacing/colour schematic.', 3)
def shekou(m, c): quays(m, c, [(298, 750, 438, 562, 17, '#c8553a'), (438, 562, 412, 416, 7, '#c8553a'), (218, 558, 201, 351, 13, '#d9d9d3'), (100, 370, 190, 555, 14, '#3f79b5')], 19864, -47827)
@reg('sz_dachan_cranes', '大铲湾码头岸桥', 'Da Chan Bay Terminals - quay cranes', (113.8565, 22.5300), 113, 2, PORT, 'typical STS crane', 'Crane number/spacing/colour schematic.', 3)
def dachan(m, c): quays(m, c, [(438, 294, 514, 562, 15, '#d8dcdc')], 15431, -40412)

@reg('sz_wutong_tower', '梧桐山电视塔', 'Wutong Mountain TV Tower', 'a0330137', 198, 2, ['maigoo.com list (298 m, summit+tower 848 m a.s.l.)', 'OSM footprint', 'DEM'], '198 m: published tower-top elevation 848 m minus summit ~650 m (list value 298 m contradicts its own elevation)', 'Galvanised steel lattice tower with observation capsule on Xiaowutong peak.', 3)
def wutong(m, c):
    g = c.fp('a033'); m.prism(g, 0, 12, F('#8a9fa8', '#dcd9cf', fh=4, sp=.45), '#bdbdb5', 1); Z = [12, 30, 48, 66, 84, 100, 114, 126, 138]; Rr = np.interp(Z, [12, 60, 100, 138], [15, 8.5, 5, 3.6]); st = '#dfe3e3'; n = 8; P = [[np.r_[r*np.cos(2*np.pi*(i+.5)/n), r*np.sin(2*np.pi*(i+.5)/n), z] for i in range(n)] for r, z in zip(Rr, Z)]
    for a in range(len(Z)-1):
        for i in range(n): m.beam(P[a][i], P[a+1][i], .8, .8, st); m.beam(P[a][i], P[a+1][(i+1) % n], .45, .45, st); m.beam(P[a][(i+1) % n], P[a+1][i], .45, .45, st); m.beam(P[a+1][i], P[a+1][(i+1) % n], .5, .5, st)
    m.revolve([(2.2, 0), (2.2, 138)], '#cfd4d4', MATTE, 10); m.revolve([(4, 88), (10.5, 92), (11.5, 94)], '#e8eae8', METAL, 24, cap=False); m.revolve([(11.5, 94), (11, 98)], '#6e93a6', GLASS, 24, cap=False); m.revolve([(11.6, 98), (10, 101), (4, 103)], '#eef0ee', METAL, 24); m.revolve([(6, 116), (6.5, 118)], '#e8eae8', METAL, 16)
    for z0, z1, r, k in ((138, 158, 1.5, 0), (158, 178, 1.0, 1), (178, 198, .5, 0)): m.tube([[0, 0, z0], [0, 0, z1]], r, '#c8452f' if k == 0 else '#f0efe9', METAL, 8)
