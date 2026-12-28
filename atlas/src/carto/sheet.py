"""Printed sheets: frame, title, scale bar, north arrow, attribution; A0 panels that join exactly.
  sheet.py info                                     sizes of all sheets, windows and tile ranges for the renderer
  sheet.py small wall MODE NIGHT PLANNED FIRST LAST  copies of a section of the wall at an eighth of the size, for the picture of the whole wall
  sheet.py tiles                                    tile lists of all grids for the renderer → products/tiles.json
  sheet.py place NAME                               labels for a sheet (place.py)
  sheet.py panel NAME MODE NIGHT PLANNED B3|all [dpi]     PDF per panel: trim size + 10 mm paper, crop marks, 3 mm bleed
  sheet.py parts NAME MODE NIGHT PLANNED A2|all     the same with the sheet cut into 2 × 2
  sheet.py whole NAME MODE NIGHT PLANNED [dpi]      one PDF when no side is over 5 m
  sheet.py jpg   NAME MODE NIGHT PLANNED WIDTH_PX   one picture
  sheet.py overlay NAME MODE NIGHT PLANNED          labels alone: vector PDF of the picture area (split into A0 fields when over 5 m)
  sheet.py png   NAME MODE NIGHT PLANNED            labels alone: transparent PNG tiles on the renderer's grid
MODE L L0 R R0 (docs/carto.md)"""
import json, sys, os, math, io, functools, numpy as np, skia
from PIL import Image
from draw import draw, raster, c4
from text import width, font
from compose import sel
import clean, lift, keys
from tiles import Layers, keep
A = '/home/user/prd-atlas/'; H_ = os.path.dirname(os.path.abspath(__file__))+'/'; C = json.load(open(H_+'products/sheets.json')); T = A+'data/tmp_carto/'
MARK = 10.; BLEED = 3.
PAPER = ('#ffffff', '#0c1015'); VOID = ('#8fb0c0', '#0b141c')
CREDIT = ['Hong Kong map data from CSDI Portal (portal.csdi.gov.hk), © The Government of the HKSAR, Lands Department',
          'Highways Department, Transport Department, Leisure and Cultural Services Department, Civil Engineering and Development Department and Buildings Department, HKSAR (DATA.GOV.HK)',
          '© OpenStreetMap contributors (ODbL)', 'Overture Maps Foundation', 'East Asian Buildings, Shi et al. (CC BY 4.0)', 'GlobalBuildingAtlas, TUM (CC BY-NC 4.0)',
          'Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA',
          'contains modified Copernicus Sentinel data 2023–2025', 'ESA WorldCover 2021 (CC BY 4.0)', 'Meta and WRI canopy height (CC BY 4.0)', 'Global Mangrove Watch (CC BY 4.0)', 'GWL_FCS30D (CC BY 4.0)', 'GEBCO Compilation Group (2025)']
CREDIT_N = 'VIIRS day/night band, Earth Observation Group (CC BY 4.0)'
class Sheet:
    def __init__(s, name):
        lift.ON = name not in lift.NOT
        c = s.c = dict(margins=[40, 40, 40, 152], band=1.23, ribbon_mm=2.4, **({'lines': dict(ribbon_mm=3.8, station=(1.5, 1.7))} if C[name]['S'] < 15 and name != 'proof' else {})) | C[name]; s.name = name; s.S = c['S']; s.nc, s.nr = c['panels']; s.pw, s.ph = c['paper']; s.W, s.H = s.nc*s.pw, s.nr*s.ph
        l, t, r, b = c['margins']; s.w, s.h = s.W-l-r, s.H-t-b; s.ox, s.oy = l, t; g = c['mpp']; u, v = c['centre']
        s.u0 = round((u*1000-s.w*s.S/2)/g)*g; s.v0 = round((v*1000+s.h*s.S/2)/g)*g                       # top left of the picture, on whole pixels
        s.lab = T+'sheets/'+name; s.k = s.S/g                                                            # px per mm
    def product(s):
        os.makedirs(s.lab, exist_ok=True); L = s.layers(); f = s.lab+'/product.json'
        json.dump(dict(camera=dict(heading=12, phi=55, S=s.S, ve=1., u0=s.u0, v0=s.v0), size_mm=[s.w, s.h], ribbon_mm=s.c['ribbon_mm'], **({'areas': s.name} if s.S < 15 and s.name != 'proof' else {}), **({'ribbon_r_mm': s.c['ribbon_r_mm']} if 'ribbon_r_mm' in s.c else {}), layers={k: v for k, v in dict(base=L.base, cut=L.cut).items() if v}, out=s.lab), open(f, 'w')); return f
    def place(s, only=''):
        """labels; city sheets in three runs: L larger station names above wider ribbons, R with openings, Q few and small for the picture alone; only: letters of the runs to repeat"""
        import subprocess; f = s.product(); run = lambda f: subprocess.run([H_+'run.sh', 'place.py', f], check=True)
        if ('lines' not in s.c or s.S > 15) and s.name not in ('wall', 'overview'): return run(f)
        P = json.load(open(f)); O = []
        if s.name == 'wall': P['heights'] = [A+f'out/tiles/{d}/base' for d in ('city', 'overview')]; P['layers']['cut'] = A+'out/tiles/wall/cut'
        for n, q in (('L', dict(modes=3)), ('R', dict(modes=4)), ('Q', dict(modes=8, quiet=1))) if s.name == 'wall' else (('L', dict(modes=3)), ('R', dict(modes=12, thin=1))) if s.name == 'overview' else (('L', dict(s.c['lines'], modes=3)), ('R', dict(modes=4, station=(1.25, 1.25, 1.))), ('Q', dict(modes=8, quiet=1))):
            q['layers'] = P['layers'] | ({k: v for k, v in (('net', s.layers().net), ('net_cut', s.layers().netc)) if v and os.path.exists(v+'/anchors.json')} if n == 'L' else {}); o = f'{s.lab}/{n}'; os.makedirs(o, exist_ok=True); json.dump(P | q | {'out': o}, open(o+'/product.json', 'w')); (not only or n in only) and run(o+'/product.json'); O += [json.dumps(r | {'m': r['m'] & q['modes']}, ensure_ascii=False, separators=(',', ':'))+'\n' for r in map(json.loads, open(o+'/labels.jsonl')) if r['m'] & q['modes']]
        open(s.lab+'/labels.jsonl.t', 'w').write(''.join(O)); os.replace(s.lab+'/labels.jsonl.t', s.lab+'/labels.jsonl')
    def layers(s): return Layers(s.c['layers'])

    def labels(s, mode, pl): return [o for o in sel([json.loads(l) for l in open(s.lab+'/labels.jsonl')], mode, pl)] if mode != 'RX' else []
    # ---- frame, in sheet mm
    def frame(s, night, mode, pl):
        """display list for everything outside the picture"""
        b = s.c['band']; O = []; x0, y0, x1 = s.ox, s.oy+s.h, s.ox+s.w; ink, soft = 'ink', 'soft'
        O.append(['r', x0, s.oy, s.w, s.h, 0, None, ink, .35*max(1, b**.5), None])
        hz, he = 44*b, 22*b; reg = 1 if s.name.startswith(('hk', 'macau', 'proof')) else 0; yb = y0+14*b+hz*.86; O.append(['t', x0, yb, hz, 'B', reg, s.c['zh'], ink, 0, None]); O.append(['t', x0+hz*.03, yb+he*1.28, he, 'R', 0, s.c['en'], ink, 0, None])
        hs = 12*b; sub = []; x = x0+hz*.03            # small line below the title of a city sheet
        for z_, e_ in ([s.c['parent']] if s.c.get('parent') else [])+[('珠江三角洲', 'Pearl River Delta')] if s.S < 15 else []:
            wz = width(z_, hs, reg, 'M'); y_ = yb+he*1.28+hs*1.75; sub += [['t', x, y_, hs, 'M', reg, z_, soft, 0, None], ['t', x+wz+hs*.5, y_, hs, 'R', 0, e_, soft, 0, None]]; x += wz+hs*.5+width(e_, hs, 0, 'R')+hs*1.4
        O += sub; wt = max(width(s.c['zh'], hz, reg, 'B'), width(s.c['en'], he, 0, 'R'), x-hs*1.4-x0 if sub else 0)
        R_ = 24*b; step = {5: (250, 4), 20: (1000, 5), 110: (5000, 4)}[s.S]; U_ = step[0]/s.S*step[1]
        # credits: one line, wrapped where the sheet is narrower
        cr = ' · '.join(CREDIT[2 if s.name in ('macau', 'guangzhou', 'foshan', 'dongguan') else 0:]+([CREDIT_N] if night else [])); fs = 3.4*(b if s.S > 15 else 1.) if s.w > 600 else 1.25      # x-height .543 of the size: 1.8 mm and more
        wide = s.w
        if s.name == 'wall': fs = 3.4; wide = s.pw-s.ox-20     # printed in sections of three columns: the full line stands in the first column of each
        L2 = ['']
        for q in cr.split(' '):
            t = (L2[-1]+' '+q).strip()
            if width(t, fs, 0, 'R') > wide: L2[-1] = L2[-1].rstrip(' ·'); L2.append('' if q == '·' else q)
            else: L2[-1] = t
        yc = s.H-s.c['margins'][0]*(.5 if s.S > 15 else .35)-fs*1.35*(len(L2)-1) if s.w > 600 else s.H-4-fs*1.35*(len(L2)-1)
        for c_ in range(0, s.nc, 3) if s.name == 'wall' else [0]:
            for i, t in enumerate(L2): O.append(['t', max(x0, c_*s.pw+20) if c_ else x0, yc+i*fs*1.35, fs, 'R', 0, t, soft, 0, None])
        if s.name == 'wall': yc, fs = s.H-s.c['margins'][0]*.5, 3.4*b
        if mode != 'RX': s.legend(O, x0+wt+max(24*b, 24), x1-R_*3-U_, y0+14*b, yc-fs*1.35-5*b, b, mode, pl, night)
        # north arrow: direction of grid north on the page
        a = math.atan2(math.sin(math.radians(12)), math.cos(math.radians(12))*math.sin(math.radians(55))); R = 24*b; cx, cy = x1-R*.75, y0+14*b+R; rot = lambda x, y: (cx+x*math.cos(-a)-y*math.sin(-a), cy+x*math.sin(-a)+y*math.cos(-a))
        O.append(['p', ink, None, 0, [rot(0, -R*.62), rot(R*.3, R*.75), rot(0, R*.45)]]); O.append(['p', None, ink, .5*b, [rot(0, -R*.62), rot(-R*.3, R*.75), rot(0, R*.45)]])
        n = rot(0, -R*.82); fz = 13*b; O.append(['g', fz, 'B', 0, 'N', ink, 0, None, [[n[0]-width('N', fz, 0, 'B')/2*math.cos(-a), n[1]-width('N', fz, 0, 'B')/2*math.sin(-a), -a]]])
        # scale bar
        u = step[0]/s.S; bw = u*step[1]; bx = cx-R*1.5-bw; by = y0+14*b+R*1.1; bh = 3.2*b; fb = 10*b
        for i in range(step[1]): O.append(['r', bx+i*u, by, u, bh, 0, ink if i % 2 == 0 else None, ink, .3*b, None])
        for i in range(step[1]+1):
            v = i*step[0]; t = f'{v}' if step[0] < 1000 and step[0]*step[1] < 1000 else f'{v/1000:g}'
            if i == step[1]: w = width(t, fb, 0, 'M'); O.append(['t', bx+i*u-w/2, by-fb*.45, fb, 'M', 0, t+(' m' if step[0]*step[1] < 1000 else ' km'), ink, 0, None])
            else: O.append(['t', bx+i*u-width(t, fb, 0, 'M')/2, by-fb*.45, fb, 'M', 0, t, ink, 0, None])
        O.append(['t', bx, by+bh+fb*1.25, fb, 'M', 0, '1:'+f'{s.S*1000:,}', ink, 0, None]); return O
    # ---- lines of the sheet: badge and name, grouped by operator region, samples of the three states
    def lines_in(s, pl):
        from proj import Camera
        if not hasattr(s, 'rl'):
            d = json.load(open(A+'data/derived/rail.json')); V = np.load(A+'data/derived/rail_verts.npy', mmap_mode='r'); c = Camera(12, 55, s.S, 1, s.u0, s.v0); st = {}; ln = {}
            for t in d['tracks']:
                v = np.asarray(V[t['v0']:t['v0']+t['nv']], 'f8'); u, w = c.uv(v[:, 0], v[:, 1], v[:, 2]); e = 2*s.S; m = (u > s.u0+e) & (u < s.u0+s.w*s.S-e) & (w < s.v0-e) & (w > s.v0-s.h*s.S+e)
                if m.any(): st.setdefault(t['line'], set()).add(t.get('status') or 'O'); ln[t['line']] = ln.get(t['line'], 0)+float(np.hypot(np.diff(u), np.diff(w))[m[1:] & m[:-1]].sum())/s.S
            for x in d['stations']:                        # a line is listed when it can be seen: a stop inside, or tracks of 6 cm (both directions)
                for l in x['lines']:
                    for p in l['stops']: u, w = c.uv(*p['xy'], p['z']); ln[l['line']] = ln.get(l['line'], 0)+(1e3 if s.u0+3*s.S < u < s.u0+(s.w-3)*s.S and s.v0-3*s.S > w > s.v0-(s.h-3)*s.S else 0)
            s.rl = [(l, min(st[l['id']], key='OUP'.index)) for l in d['lines'] if l['id'] in st and ln.get(l['id'], 0) > 60]
        return [(l, q) for l, q in s.rl if pl or q != 'P']
    def legend(s, O, x0, x1, y0, y1, b, mode, pl, night=0):
        L = s.lines_in(pl); hk = lambda l: l['system'] in ('HK', 'MO'); G = {}; hsr = [q for l, q in L if l['cls'] == 'hsr']; seen = set()
        for l, q in L:
            if l['cls'] == 'hsr': continue
            l = dict(l, badge=l['badge'] or clean.BADGE.get(l['id'], '')); l['badge'] = '' if '|' in l['badge'] else l['badge']
            k = (l['badge'], l['zh'].split(' ')[0], l['colour'])
            if k not in seen: seen.add(k); G.setdefault(l['system'], []).append((l['badge'], l['colour'], l['zh'].split(' ')[0], clean.LINE_EN.get(l['id'], l['en']), q, hk(l)))
        HD = dict(HK=('香港', 'Hong Kong'), MO=('澳門', 'Macau'), SZ=('深圳', 'Shenzhen'), GZ=('广州', 'Guangzhou'), FS=('佛山', 'Foshan'), DG=('东莞', 'Dongguan'), IC=('城际铁路', 'Intercity')); E = [e for k in ('HK', 'MO', 'SZ', 'GZ', 'FS', 'DG', 'HZ', 'ZH', 'ZS', 'QY', 'IC') for e in ([HD[k]] if len(G.get(k, [])) > 1 and len(G) > 1 and k in HD else [])+G.get(k, [])+([None] if k not in ('HZ', 'ZH', 'ZS') else [])]; E = E[:-1]+([None, ('', '#737A80' if s.name == 'overview' else '#3C4650', '高速鐵路' if s.name.startswith(('hk', 'macau', 'proof')) else '高速铁路', 'High-speed rail', 'O' if 'O' in hsr else 'U', s.name.startswith(('hk', 'macau', 'proof')))] if hsr else [])
        states = {e[4] for e in E if e and len(e) == 6}; reg = 1 if s.name.startswith(('hk', 'macau', 'proof')) else 0
        key = [('O', ('營運中', '运营'), 'Open')]*('U' in states or 'P' in states)+[('U', ('興建中', '在建'), 'Under construction')]*('U' in states)+[('P', ('規劃中', '规划'), 'Planned')]*('P' in states)
        from text import on; kd = keys.kind(s.name, mode, s.S); sg = mode[0] == 'R'; paper = PAPER[night]; KEY = '#5F7A8A'
        def lay(h, put=None):
            """columns filled from the top; returns the width used"""
            n = int((y1-y0+h*.55)/(h*1.55)); x = x0; k = 0; cw = 0
            if n < 1: return 1e9
            items = E+[None]+key
            while k < len(items):
                col = []
                while k < len(items) and len(col) < n:
                    if items[k] is None and (not col or len(col) > n-2 and n > 2): k += 1; continue
                    if items[k] and len(items[k]) == 2 and len(col) > n-3 and col or col and key and items[k] is key[0] and len(col)+len(key) > n: break                  # a heading keeps two lines below it      # no gap at the head or foot of a column
                    col.append(items[k]); k += 1
                wk = h*(.21 if sg else .5); lk = keys.length(kd)*wk; bw0 = max([h*1.35]+[width(e[0], h*.78, 0, 'B')+h*.5 for e in col if e and len(e) == 6 and e[0]]); smp = lambda e: len(e) == 3 or not e[0]; cw = 0
                for i, e in enumerate(col):
                    if not e: continue
                    if len(e) == 2:
                        r = int(e[0] in ('香港', '澳門')); wz = width(e[0], h, r, 'B'); cw = max(cw, wz+h*.4+width(e[1], h*.82, 0, 'M'))
                        if put is not None: put += [['t', x, y0+i*h*1.55+h*.87, h, 'B', r, e[0], 'ink', 0, None], ['t', x+wz+h*.4, y0+i*h*1.55+h*.87, h*.82, 'M', 0, e[1], 'ink', 0, None]]
                        continue
                    y = y0+i*h*1.55; key_ = len(e) == 3; zh, en, r = (e[1][0 if reg else 1], e[2], reg) if key_ else (e[2], e[3], int(e[5])); wz = width(zh, h, r, 'M'); bw = lk+h*1.75*sg if smp(e) else bw0; cw = max(cw, bw+h*.45+wz+h*.4+width(en, h*.82, 0, 'R'))
                    if put is None: continue
                    if smp(e):                         # sample as on the map; without lines on the map also the border of a direction sign
                        q, c = (e[0], KEY) if key_ else (e[4], e[1]); put += keys.sample(s.name, kd, q, x, y+h*.5, wk, c, night, paper, c in ('#3C4650', '#737A80'))
                        if sg: put.append(['r', x+lk+h*.4, y+h*.07, h*1.35, h*.86, h*.16, c if q == 'O' else 'plate', None if q == 'O' else c, h*.09, [h*.22, h*.14] if q == 'P' else None])
                    else:
                        w = width(e[0], h*.78, 0, 'B'); st = e[4]; put.append(['r', x+h*.04, y+h*.02, bw-h*.08, h*.96, h*.16, e[1] if st == 'O' else 'plate', None if st == 'O' else e[1], h*.09, [h*.22, h*.14] if st == 'P' else None]); put.append(['t', x+(bw-w)/2, y+h*.5+h*.285, h*.78, 'B', 0, e[0], on(e[1] if len(e[1]) > 4 else '#'+''.join(v*2 for v in e[1][1:])) if st == 'O' else 'ink', 0, None])
                    put.append(['t', x+bw+h*.45, y+h*.87, h, 'M', r, zh, 'ink', 0, None]); put.append(['t', x+bw+h*.45+wz+h*.4, y+h*.87, h*.82, 'R', 0, en, 'soft', 0, None])
                x += cw+h*1.4
            return x-h*1.4-x0
        lo, hi = .8, 7.*max(b, 1.15)
        for _ in range(24): m = (lo+hi)/2; lo, hi = (m, hi) if lay(m) <= x1-x0 else (lo, m)
        s.lh = lo; lay(lo, O)
    # ---- one page: clip rectangle in sheet mm
    def page(s, cv, r, mode, night, pl, labels, kq=1., q=int(os.environ.get('CARTO_Q', 91))):
        x0, y0, x1, y1 = r; cv.drawRect(skia.Rect.MakeLTRB(*r), skia.Paint(Color=c4(PAPER[night], 0)))
        a, b, c, d = max(x0, s.ox)-s.ox, max(y0, s.oy)-s.oy, min(x1, s.ox+s.w)-s.ox, min(y1, s.oy+s.h)-s.oy                     # part of the picture, picture mm
        if c > a and d > b:
            k = s.k*kq; px0, py0, px1, py1 = int(a*k), int(b*k), min(math.ceil(c*k), round(s.w*k)), min(math.ceil(d*k), round(s.h*k)); L = s.layers(); n = 2048
            cv.save(); cv.clipRect(skia.Rect.MakeLTRB(a+s.ox, b+s.oy, c+s.ox, d+s.oy))
            for y in range(py0, py1, n):                      # blocks overlap by 2 px so that no viewer shows a hairline; full colour resolution only where ribbons are
                for x in range(px0, px1, n):
                    xb, yb = min(x+n+2, px1), min(y+n+2, py1); q_ = (s.u0+x*s.S/k, s.v0-y*s.S/k, xb-x, yb-y, s.S/k, mode); im = L.window(*q_, night, pl, VOID[night]); f = io.BytesIO(); Image.fromarray(im).save(f, 'JPEG', quality=q, subsampling=0 if L.ribbons(*q_, pl) else 2, optimize=True); del im
                    cv.drawImageRect(skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(f.getvalue())), skia.Rect.MakeXYWH(s.ox+x/k, s.oy+y/k, (xb-x)/k, (yb-y)/k), skia.SamplingOptions(skia.FilterMode.kLinear))
            cv.translate(s.ox, s.oy); draw(cv, [o['p'] for o in labels if o['b'][0] < c+2 and o['b'][2] > a-2 and o['b'][1] < d+2 and o['b'][3] > b-2], night); cv.restore()
        draw(cv, [s.frame(night, mode, pl)], night)
def _pdf(f, w, h, title):
    st = skia.FILEWStream(f); m = skia.PDF.Metadata(); m.fTitle = title; m.fRasterDPI = 300; return st, skia.PDF.MakeDocument(st, m)
K = 72/25.4
def fname(s, mode, night, pl): return f"{s.name}_{mode[:1] if mode == 'RX' else mode}{'_planned' if pl else ''}_{'night' if night else 'day'}{'_nolabels' if mode == 'RX' else ''}"
def marks(W, H, n):
    """crop marks and panel number, outside the trim"""
    m = []; e = MARK-BLEED-1
    for cx, sx in ((MARK, -1), (W-MARK, 1)):
        for cy, sy in ((MARK, -1), (H-MARK, 1)): m += [['l', '#000000', .15, [[cx+sx*(BLEED+1), cy], [cx+sx*MARK*.95, cy]]], ['l', '#000000', .15, [[cx, cy+sy*(BLEED+1)], [cx, cy+sy*MARK*.95]]]]
    return m+[['t', MARK+6, H-2.4, 3.2, 'M', 0, n, '#000000', 0, None]]
def panel(s, mode, night, pl, which, dpi=None):
    kq = min(1., dpi/25.4/s.k) if dpi else 1.
    o = A+f'out/final/{s.name}/panels_{fname(s, mode, night, pl)}/'; os.makedirs(o, exist_ok=True); L = s.labels(mode, pl)
    for j in range(s.nr):
        for i in range(s.nc):
            n = 'ABCDEFGHIJKLMNOP'[j]+str(i+1)
            if which not in ('all', n): continue
            x, y = i*s.pw, j*s.ph; W, H = s.pw+2*MARK, s.ph+2*MARK; f = o+f'{fname(s, mode, night, pl)}_{n}.pdf'; st, doc = _pdf(f+'.part', W, H, f"{s.c['en']} {n}"); cv = doc.beginPage(W*K, H*K); cv.scale(K, K)
            cv.save(); cv.translate(MARK-x, MARK-y); r = (x-BLEED, y-BLEED, x+s.pw+BLEED, y+s.ph+BLEED); cv.clipRect(skia.Rect.MakeLTRB(*r)); s.page(cv, r, mode, night, pl, L, kq); cv.restore()
            draw(cv, [marks(W, H, n)]); doc.endPage(); doc.close(); st.flush(); del st; os.replace(f+'.part', f); print(f, os.path.getsize(f)//1024, 'KB', flush=True)
def _used(s, mode, night, pl):
    """notes which tiles go into a file (made.py)"""
    import made
    F = made.files(s, mode, night, pl, (0, 0, round(s.w*s.k), round(s.h*s.k))) if s.layers().m else set(); M = {f: made.mark(f) for f in F}; return lambda f: made.note(os.path.basename(f), {'sheet': F}, M)
def whole(s, mode, night, pl, dpi=None):
    o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True); assert max(s.W, s.H) < 5080, 'over 5.08 m: use panels'
    T = _used(s, mode, night, pl); kq = 1. if not dpi else min(1., dpi/25.4/s.k); f = o+fname(s, mode, night, pl)+'.pdf'; st, doc = _pdf(f+'.part', s.W, s.H, s.c['en']); cv = doc.beginPage(s.W*K, s.H*K); cv.scale(K, K); s.page(cv, (0, 0, s.W, s.H), mode, night, pl, s.labels(mode, pl), kq); doc.endPage(); doc.close(); st.flush(); del st; os.replace(f+'.part', f); T(f); print(f, os.path.getsize(f)//1024, 'KB')
def jpg(s, mode, night, pl, w):
    o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True); n_ = w; k = w/max(s.W, s.H); w, h = round(s.W*k), round(s.H*k);      # w: longest side
    T = _used(s, mode, night, pl); im = Image.new('RGB', (w, h)); L = s.labels(mode, pl); n = 2048
    for y in range(0, h, n):
        q = min(n, h-y); sf = skia.Surface(w, q); cv = sf.getCanvas(); cv.scale(k, k); cv.translate(0, -y/k); s.page(cv, (0, y/k, s.W, (y+q)/k), mode, night, pl, L, min(1., k/s.k), 95); im.paste(Image.fromarray(sf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]), (0, y))
    f = o+fname(s, mode, night, pl)+f'_{n_}.jpg'; im.save(f+'.part', 'JPEG', quality=93); os.replace(f+'.part', f); T(f); print(f, im.size)
def overlay(s, mode, night, pl):
    o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True); L = s.labels(mode, pl); f = o+'labels_'+fname(s, mode, night, pl)+'.pdf'; one = max(s.w, s.h) < 5080; dx, dy = (s.w, s.h) if one else (s.pw, s.ph)
    st, doc = _pdf(f, s.w, s.h, s.c['en'])
    for y in np.arange(0, s.h, dy):
        for x in np.arange(0, s.w, dx):
            w, h = min(dx, s.w-x), min(dy, s.h-y); cv = doc.beginPage(w*K, h*K); cv.scale(K, K); cv.translate(-x, -y); draw(cv, [q['p'] for q in L if q['b'][0] < x+w+2 and q['b'][2] > x-2 and q['b'][1] < y+h+2 and q['b'][3] > y-2], night); doc.endPage()
    doc.close(); st.flush(); print(f, os.path.getsize(f)//1024, 'KB')
def png(s, mode, night, pl):
    m = s.layers().m; assert m, 'no picture grid'; L = s.labels(mode, pl); o = A+f'out/final/{s.name}/tiles_labels_{fname(s, mode, night, pl)}/'; os.makedirs(o, exist_ok=True); g, n = m['g'], m['n']; k = s.S/g; t = n/k; ox, oy = (m['u0']-s.u0)/s.S, (s.v0-m['v0'])/s.S; c = 0
    for r in range(math.floor(-oy/t), math.ceil((s.h-oy)/t)):
        for q in range(math.floor(-ox/t), math.ceil((s.w-ox)/t)):
            x, y = ox+q*t, oy+r*t; B = [e['p'] for e in L if e['b'][0] < x+t+2 and e['b'][2] > x-2 and e['b'][1] < y+t+2 and e['b'][3] > y-2]
            if B: a = raster(B, x, y, n, n, k, night); (a[..., 3].any() and (Image.fromarray(a).save(o+f'labels_{q}_{r}.png'), c := c+1))
    print(o, c, 'tiles')
U0, V0 = -157286.4, 104857.6                                                   # common page origin of every grid
def near(x0, y0, nx, ny, t, km):
    """tiles of t metres (from page corner x0,y0 down) with a line or station within km"""
    from proj import Camera; from scipy.ndimage import distance_transform_edt as edt
    d = json.load(open(A+'data/derived/rail.json')); V = np.load(A+'data/derived/rail_verts.npy', mmap_mode='r'); c = Camera(12, 55, 1, 1, 0, 0); q = t/4; m = np.ones((ny*4+80, nx*4+80), bool)
    def mark(u, v): i = ((u-x0)/q+40).astype(int); j = ((y0-v)/q+40).astype(int); o = (i >= 0) & (i < m.shape[1]) & (j >= 0) & (j < m.shape[0]); m[j[o], i[o]] = 0
    for k in d['tracks']: v = np.asarray(V[k['v0']:k['v0']+k['nv']], 'f8'); a, b = c.page(v[:, 0], v[:, 1], v[:, 2]); n = np.r_[0, np.cumsum(np.hypot(np.diff(a), np.diff(b)))]; w = np.arange(0, n[-1]+1, 300.); mark(np.interp(w, n, a), np.interp(w, n, b))
    p = np.array([c.page(*k['xy'], k['ground'] or 0) for k in d['stations']], 'f8').reshape(-1, 2); mark(p[:, 0], p[:, 1]); return (edt(m)*q)[40:-40, 40:-40].reshape(ny, 4, nx, 4).min((1, 3)) <= km*1000
def ready(s):
    """stops the job when a name stands off its own place (faults.py); looks again only after the lists or the rule have changed"""
    import subprocess; L = [f for f in [s.lab+'/labels.jsonl']+[f'{s.lab}/{r}/labels.jsonl' for r in 'LRQ']+[H_+'home.py', H_+'faults.py', A+'data/derived/carto_accept.txt'] if os.path.exists(f)]; ok = s.lab+'/faults.ok'
    if s.c['layers'] == 'city':                                                                       # the ribbons of a cell outside the finished areas would come from an older drawing
        K = s.layers(); M = K.m; w = M['n']*M['g']; o = [(c, r) for c in range(int((s.u0-M['u0'])//w), int((s.u0+s.w*s.S-M['u0'])//w)+1) for r in range(int((M['v0']-s.v0)//w), int((M['v0']-s.v0+s.h*s.S)//w)+1) if not K.ready(c, r)]
        if o: sys.exit(f"{s.name}: {len(o)} cells are not in 'final' of products/layers.json, the first is {o[0]}")
    p = s.lab+'/product.json'; q = json.load(open(p)) if os.path.exists(p) else None                 # names placed for another cut of the sheet
    if q and (abs(q['camera']['u0']-s.u0) > .1 or abs(q['camera']['v0']-s.v0) > .1 or abs(q['size_mm'][0]-s.w) > .5 or abs(q['size_mm'][1]-s.h) > .5): sys.exit(f"{s.name}: names were placed for {q['size_mm']} mm from {q['camera']['u0']:.1f}, {q['camera']['v0']:.1f}, the sheet is {s.w} × {s.h} mm from {s.u0:.1f}, {s.v0:.1f}; place them again")
    if os.path.exists(ok) and os.path.getmtime(ok) >= max(map(os.path.getmtime, L)): return
    t = __import__('time').time(); subprocess.run([H_+'run.sh', 'faults.py', s.name], check=True); open(ok, 'w').close(); os.utime(ok, (t, t))
def tilelists():
    out = dict(origin=dict(u0=U0, v0=V0), tile_px=2048, note='col, row from the origin; runs [row, first col, last col]', grids={}); seen = set()
    runs = lambda S_: [[r, int(v[a]), int(v[b])] for r in sorted({r for _, r in S_}) for v in [sorted(c for c, q in S_ if q == r)] for a, b in _runs(v)]
    rng = lambda s, t: (math.floor((s.u0-U0)/t+1e-9), math.ceil((s.u0+s.w*s.S-U0)/t-1e-9), math.floor((V0-s.v0)/t+1e-9), math.ceil((V0-s.v0+s.h*s.S)/t-1e-9))
    def grid(n, S_, g, S, rib, folder): out['grids'][n] = dict(folder=folder, m_per_px=g, S=S, ribbon_mm=rib, tiles=len(S_), Mpx=round(len(S_)*4.194304), runs=runs(S_)); print(f"{n:12} {g} m/px  {len(S_):5} tiles  {len(S_)*4.194304:8,.0f} Mpx")
    s = Sheet('overview'); t = 6.4*2048; a, b, c, d = rng(s, t); grid('overview', {(i, j) for i in range(a, b) for j in range(c, d)}, 6.4, 110, 1.15, 'out/tiles/overview')
    for n in ('hk-harbour', 'wall', 'guangzhou', 'shenzhen', 'macau', 'hk-shatin', 'foshan', 'dongguan', 'hk-tuenmun', 'shenzhen-xl'):
        s = Sheet(n)
        if n == 'wall':
            t = 3276.8; a, b, c, d = rng(s, t); k = near(U0+a*t, V0-c*t, b-a, d-c, t, 11); al = {(i, j) for i in range(a, b) for j in range(c, d)}; ne = {(i, j) for i, j in al if k[j-c, i-a]}; grid('wall', ne, 1.6, 20, 2.4, 'out/tiles/wall')
            grid('wall_far', {(i//2, j//2) for i, j in al-ne}, 3.2, 20, 2.4, 'out/tiles/wall_far')
        else: t = 819.2; a, b, c, d = rng(s, t); S_ = {(i, j) for i in range(a, b) for j in range(c, d)}-seen; seen |= S_; grid(n, S_, .4, 5, 2.4, 'out/tiles/city')
    json.dump(out, open(H_+'products/tiles.json', 'w'), separators=(',', ':'))
def _runs(v):
    a = 0
    for i in range(1, len(v)+1):
        if i == len(v) or v[i] != v[i-1]+1: yield a, i-1; a = i
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'info':
        tot = 0
        for n in C:
            s = Sheet(n); g = s.c['mpp']; px = s.w*s.k*s.h*s.k/1e6; tot += px; print(f"{n:11} {s.W/1000:.2f} × {s.H/1000:.2f} m  1:{s.S*1000}  panels {s.nc}×{s.nr}  page window u {s.u0:.1f}…{s.u0+s.w*s.S:.1f}  v {s.v0-s.h*s.S:.1f}…{s.v0:.1f} m  {px:,.0f} Mpx  {px/4.194:,.0f} tiles")
        print(f'{tot:,.0f} Mpx')
    elif a[0] == 'tiles': tilelists()
    else:
        s = Sheet(a[1])
        if s.c['layers'] == 'city' and a[0] in ('panel', 'whole', 'jpg') and a[3] == '1': keep(s)      # graded night tiles of other sheets go
        if a[0] == 'place': s.place(*a[2:3])
        else:
            m, n, p = a[2], int(a[3]), int(a[4])
            if a[0] in ('panel', 'parts', 'whole', 'jpg', 'png', 'overlay') and m != 'RX': ready(s)
            if a[0] == 'parts': s.nc = s.nr = 2; s.pw, s.ph = s.W/2, s.H/2
            if a[0] in ('panel', 'parts'): panel(s, m, n, p, a[5], float(a[6]) if len(a) > 6 else None)
            elif a[0] == 'overlay': overlay(s, m, n, p)
            elif a[0] == 'png': png(s, m, n, p)
            elif a[0] == 'small': print('small copies', s.layers().shrink(m, n, p, int(a[5]), int(a[6])))      # wall, columns first to last of the fine grid
            elif a[0] == 'whole': whole(s, m, n, p, float(a[5]) if len(a) > 5 else None)
            else: jpg(s, m, n, p, int(a[5]))
