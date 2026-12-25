"""Printed sheets: frame, title, scale bar, north arrow, attribution; A0 panels that join exactly.
  sheet.py info                                     sizes of all sheets, windows and tile ranges for the renderer
  sheet.py tiles                                    tile lists of all grids for the renderer → products/tiles.json
  sheet.py place NAME                               labels for a sheet (place.py)
  sheet.py panel NAME MODE NIGHT PLANNED B3|all     PDF per panel: trim size + 10 mm paper, crop marks, 3 mm bleed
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
from tiles import Layers
A = '/home/user/prd-atlas/'; H_ = os.path.dirname(os.path.abspath(__file__))+'/'; C = json.load(open(H_+'products/sheets.json')); T = A+'data/tmp_carto/'
MARK = 10.; BLEED = 3.
PAPER = ('#ffffff', '#0c1015'); VOID = ('#8fb0c0', '#0b141c')
CREDIT = ['© OpenStreetMap contributors (ODbL)', 'Overture Maps Foundation', 'East Asian Buildings, Shi et al. (CC BY 4.0)', 'GlobalBuildingAtlas, TUM (CC BY-NC 4.0)',
          'Lands Department, Highways Department, Transport Department, Buildings Department and Leisure and Cultural Services Department, HKSAR Government (DATA.GOV.HK, CSDI Portal)',
          'Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA',
          'contains modified Copernicus Sentinel data 2023–2025', 'ESA WorldCover 2021 (CC BY 4.0)', 'GEBCO Compilation Group (2025)']
CREDIT_N = 'VIIRS day/night band, Earth Observation Group (CC BY 4.0)'
class Sheet:
    def __init__(s, name):
        c = s.c = dict(margins=[40, 40, 40, 150], band=1.15, ribbon_mm=2.4, **{}) | C[name]; s.name = name; s.S = c['S']; s.nc, s.nr = c['panels']; s.pw, s.ph = c['paper']; s.W, s.H = s.nc*s.pw, s.nr*s.ph
        l, t, r, b = c['margins']; s.w, s.h = s.W-l-r, s.H-t-b; s.ox, s.oy = l, t; g = c['mpp']; u, v = c['centre']
        s.u0 = round((u*1000-s.w*s.S/2)/g)*g; s.v0 = round((v*1000+s.h*s.S/2)/g)*g                       # top left of the picture, on whole pixels
        s.lab = T+'sheets/'+name; s.k = s.S/g                                                            # px per mm
    def product(s):
        os.makedirs(s.lab, exist_ok=True); L = s.layers(); f = s.lab+'/product.json'
        json.dump(dict(camera=dict(heading=12, phi=55, S=s.S, ve=1., u0=s.u0, v0=s.v0), size_mm=[s.w, s.h], ribbon_mm=s.c['ribbon_mm'], layers={k: v for k, v in dict(base=L.base, cut=L.cut).items() if v}, out=s.lab), open(f, 'w')); return f
    def layers(s): return Layers(s.c['layers'])
    def labels(s, mode, pl): return [o for o in sel([json.loads(l) for l in open(s.lab+'/labels.jsonl')], mode, pl)]
    # ---- frame, in sheet mm
    def frame(s, night, mode, pl):
        """display list for everything outside the picture"""
        b = s.c['band']; O = []; x0, y0, x1 = s.ox, s.oy+s.h, s.ox+s.w; ink, soft = 'ink', 'soft'
        O.append(['r', x0, s.oy, s.w, s.h, 0, None, ink, .35*max(1, b**.5), None])
        hz, he = 44*b, 22*b; reg = 1 if s.name.startswith(('hk', 'macau', 'proof')) else 0; yb = y0+14*b+hz*.86; O.append(['t', x0, yb, hz, 'B', reg, s.c['zh'], ink, 0, None]); O.append(['t', x0+hz*.03, yb+he*1.28, he, 'R', 0, s.c['en'], ink, 0, None])
        # credits: one line, wrapped where the sheet is narrower
        cr = ' · '.join(CREDIT+([CREDIT_N] if night else [])); fs = 3.4*b if s.w > 600 else 1.25; L2 = ['']
        for q in cr.split(' '):
            t = (L2[-1]+' '+q).strip()
            if width(t, fs, 0, 'R') > s.w: L2[-1] = L2[-1].rstrip(' ·'); L2.append('' if q == '·' else q)
            else: L2[-1] = t
        yc = s.H-s.c['margins'][0]*.5-fs*1.35*(len(L2)-1) if s.w > 600 else s.H-4-fs*1.35*(len(L2)-1)
        for i, t in enumerate(L2): O.append(['t', x0, yc+i*fs*1.35, fs, 'R', 0, t, soft, 0, None])
        # north arrow: direction of grid north on the page
        a = math.atan2(math.sin(math.radians(12)), math.cos(math.radians(12))*math.sin(math.radians(55))); R = 24*b; cx, cy = x1-R*.75, y0+14*b+R; rot = lambda x, y: (cx+x*math.cos(-a)-y*math.sin(-a), cy+x*math.sin(-a)+y*math.cos(-a))
        O.append(['p', ink, None, 0, [rot(0, -R*.62), rot(R*.3, R*.75), rot(0, R*.45)]]); O.append(['p', None, ink, .5*b, [rot(0, -R*.62), rot(-R*.3, R*.75), rot(0, R*.45)]])
        n = rot(0, -R*.82); fz = 13*b; O.append(['g', fz, 'B', 0, 'N', ink, 0, None, [[n[0]-width('N', fz, 0, 'B')/2*math.cos(-a), n[1]-width('N', fz, 0, 'B')/2*math.sin(-a), -a]]])
        # scale bar
        step = {5: (250, 4), 20: (1000, 5), 110: (5000, 4)}[s.S] if s.name != 'proof' else (50, 4); u = step[0]/s.S; bw = u*step[1]; bx = cx-R*1.5-bw; by = y0+14*b+R*1.1; bh = 3.2*b; fb = 10*b
        for i in range(step[1]): O.append(['r', bx+i*u, by, u, bh, 0, ink if i % 2 == 0 else None, ink, .3*b, None])
        for i in range(step[1]+1):
            v = i*step[0]; t = f'{v}' if step[0] < 1000 and step[0]*step[1] < 1000 else f'{v/1000:g}'
            if i == step[1]: w = width(t, fb, 0, 'M'); O.append(['t', bx+i*u-w/2, by-fb*.45, fb, 'M', 0, t+(' m' if step[0]*step[1] < 1000 else ' km'), ink, 0, None])
            else: O.append(['t', bx+i*u-width(t, fb, 0, 'M')/2, by-fb*.45, fb, 'M', 0, t, ink, 0, None])
        O.append(['t', bx, by+bh+fb*1.25, fb, 'M', 0, '1:'+f'{s.S*1000:,}', ink, 0, None]); return O
    # ---- one page: clip rectangle in sheet mm
    def page(s, cv, r, mode, night, pl, labels, kq=1., q=92):
        x0, y0, x1, y1 = r; cv.drawRect(skia.Rect.MakeLTRB(*r), skia.Paint(Color=c4(PAPER[night], 0)))
        a, b, c, d = max(x0, s.ox)-s.ox, max(y0, s.oy)-s.oy, min(x1, s.ox+s.w)-s.ox, min(y1, s.oy+s.h)-s.oy                     # part of the picture, picture mm
        if c > a and d > b:
            k = s.k*kq; px0, py0, px1, py1 = int(a*k), int(b*k), min(math.ceil(c*k), round(s.w*k)), min(math.ceil(d*k), round(s.h*k)); L = s.layers(); n = 4096
            cv.save(); cv.clipRect(skia.Rect.MakeLTRB(a+s.ox, b+s.oy, c+s.ox, d+s.oy))
            for y in range(py0, py1, n):                      # strips overlap by 2 px so that no viewer shows a hairline
                yb = min(y+n+2, py1); im = L.window(s.u0+px0*s.S/k, s.v0-y*s.S/k, px1-px0, yb-y, s.S/k, mode, night, pl, VOID[night]); f = io.BytesIO(); Image.fromarray(im).save(f, 'JPEG', quality=q, subsampling=0 if kq == 1 else 2); del im
                cv.drawImageRect(skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(f.getvalue())), skia.Rect.MakeXYWH(s.ox+px0/k, s.oy+y/k, (px1-px0)/k, (yb-y)/k), skia.SamplingOptions(skia.FilterMode.kLinear))
            cv.translate(s.ox, s.oy); draw(cv, [o['p'] for o in labels if o['b'][0] < c+2 and o['b'][2] > a-2 and o['b'][1] < d+2 and o['b'][3] > b-2], night); cv.restore()
        draw(cv, [s.frame(night, mode, pl)], night)
def _pdf(f, w, h, title):
    st = skia.FILEWStream(f); m = skia.PDF.Metadata(); m.fTitle = title; m.fRasterDPI = 300; return st, skia.PDF.MakeDocument(st, m)
K = 72/25.4
def fname(s, mode, night, pl): return f"{s.name}_{mode}{'_planned' if pl else ''}_{'night' if night else 'day'}"
def panel(s, mode, night, pl, which):
    o = A+f'out/final/{s.name}/panels_{fname(s, mode, night, pl)}/'; os.makedirs(o, exist_ok=True); L = s.labels(mode, pl)
    for j in range(s.nr):
        for i in range(s.nc):
            n = 'ABCDEFGHIJKLMNOP'[j]+str(i+1)
            if which not in ('all', n): continue
            x, y = i*s.pw, j*s.ph; W, H = s.pw+2*MARK, s.ph+2*MARK; f = o+f'{s.name}_{n}.pdf'; st, doc = _pdf(f+'.part', W, H, f"{s.c['en']} {n}"); cv = doc.beginPage(W*K, H*K); cv.scale(K, K)
            cv.save(); cv.translate(MARK-x, MARK-y); r = (x-BLEED, y-BLEED, x+s.pw+BLEED, y+s.ph+BLEED); cv.clipRect(skia.Rect.MakeLTRB(*r)); s.page(cv, r, mode, night, pl, L); cv.restore()
            m = []; e = MARK-BLEED-1                                                                       # crop marks and panel number stay outside the trim
            for cx, sx in ((MARK, -1), (W-MARK, 1)):
                for cy, sy in ((MARK, -1), (H-MARK, 1)): m += [['l', '#000000', .15, [[cx+sx*(BLEED+1), cy], [cx+sx*MARK*.95, cy]]], ['l', '#000000', .15, [[cx, cy+sy*(BLEED+1)], [cx, cy+sy*MARK*.95]]]]
            m.append(['t', MARK+6, H-2.4, 3.2, 'M', 0, n, '#000000', 0, None]); draw(cv, [m]); doc.endPage(); doc.close(); st.flush(); del st; os.replace(f+'.part', f); print(f, os.path.getsize(f)//1024, 'KB', flush=True)
def whole(s, mode, night, pl, dpi=None):
    o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True); assert max(s.W, s.H) < 5080, 'over 5.08 m: use panels'
    kq = 1. if not dpi else min(1., dpi/25.4/s.k); f = o+fname(s, mode, night, pl)+'.pdf'; st, doc = _pdf(f, s.W, s.H, s.c['en']); cv = doc.beginPage(s.W*K, s.H*K); cv.scale(K, K); s.page(cv, (0, 0, s.W, s.H), mode, night, pl, s.labels(mode, pl), kq); doc.endPage(); doc.close(); st.flush(); print(f, os.path.getsize(f)//1024, 'KB')
def jpg(s, mode, night, pl, w):
    o = A+f'out/final/{s.name}/'; os.makedirs(o, exist_ok=True); k = w/s.W; h = round(s.H*k); im = Image.new('RGB', (w, h)); L = s.labels(mode, pl); n = 2048
    for y in range(0, h, n):
        q = min(n, h-y); sf = skia.Surface(w, q); cv = sf.getCanvas(); cv.scale(k, k); cv.translate(0, -y/k); s.page(cv, (0, y/k, s.W, (y+q)/k), mode, night, pl, L, min(1., k/s.k), 95); im.paste(Image.fromarray(sf.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]), (0, y))
    f = o+fname(s, mode, night, pl)+f'_{w}.jpg'; im.save(f, quality=93); print(f, im.size)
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
        if a[0] == 'place': import subprocess; subprocess.run([H_+'run.sh', 'place.py', s.product()], check=True)
        else:
            m, n, p = a[2], int(a[3]), int(a[4])
            if a[0] == 'panel': panel(s, m, n, p, a[5])
            elif a[0] == 'overlay': overlay(s, m, n, p)
            elif a[0] == 'png': png(s, m, n, p)
            elif a[0] == 'whole': whole(s, m, n, p, float(a[5]) if len(a) > 5 else None)
            else: jpg(s, m, n, p, int(a[5]))
