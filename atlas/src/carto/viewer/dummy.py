"""dummy.py OUT : small page grids in the renderer's format for testing compose.py, sheet.py and the viewer without the real tiles.
Uses single test tiles of the renderer where they exist (data/tmp_renderer/bench), plain numbered tiles around them. Use with CARTO_LAYERS=OUT/layers.json."""
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
B = '/home/user/prd-atlas/data/tmp_renderer/bench/'; O = os.path.abspath(sys.argv[1])+'/'; T = 512; NET = ('lines', 'ghost', 'lines_uc', 'uc', 'planned', 'ghost_uc', 'ghost_planned'); F = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc', 40)
def man(d, g, S):
    os.makedirs(O+d, exist_ok=True); json.dump(dict(camera=dict(S=S, heading=12., phi=55., u0=-157286.4, v0=104857.6, ve=1.), m_per_px=g, tile=T, aux_div=4, name=d.split('/')[1]+'_{c}_{r}.jpg'), open(O+d+'/manifest.json', 'w')); json.dump([], open(O+d+'/anchors.json', 'w'))
def real(d, c, r, size, down=1):
    """a test tile as {name: image}, cut or reduced"""
    q = {}
    for n, f in [('d', f't_{c}_{r}.jpg'), ('n', f'tn_{c}_{r}.jpg')]+[(k, f'{k}_{c}_{r}.png') for k in NET]:
        if os.path.exists(B+d+'/'+f): im = Image.open(B+d+'/'+f); im = im.convert('RGBA' if n not in 'dn' else 'RGB'); assert im.width == size; q[n] = im.reduce(down) if down > 1 else im
    f = f'{B}{d}/t_{c}_{r}_z.png'
    if os.path.exists(f): z = Image.open(f); q['z'] = z.resize((size//4//down,)*2, Image.NEAREST)
    return q
def put(d, p, q, C, R, skip=lambda i, j: False):
    w = q['d'].width//T
    for j in range(w):
        for i in range(w):
            if skip(i, j): continue
            for n, im in q.items():
                if n == 'z': im.crop((i*T//4, j*T//4, i*T//4+T//4, j*T//4+T//4)).save(O+d+f'/{p}_{C*w+i}_{R*w+j}_z.png'); continue
                t = im.crop((i*T, j*T, i*T+T, j*T+T)); f = O+d+'/'+({'d': p, 'n': p+'n'}.get(n, n))+f'_{C*w+i}_{R*w+j}'; t.save(f+'.jpg', quality=93) if n in 'dn' else t.save(f+'.png')
def plain(d, p, cells, col):
    for c, r in cells:
        for n, k in ((p, 1.), (p+'n', .22)):
            f = O+d+f'/{n}_{c}_{r}.jpg'
            if os.path.exists(f): continue
            v = 10*((c+r) % 2); im = Image.new('RGB', (T, T), tuple(int((a+v)*k) for a in col)); ImageDraw.Draw(im).text((20, 10), f'{c} {r}', font=F, fill=tuple(int(a*k*.7) for a in col)); im.save(f, quality=90)
for p in ('base', 'cut'):
    man(f'city/{p}', .4, 5); q = real('one_cut', 533, 370, 1024)
    if q:
        if p == 'base': q['d'] = Image.blend(q['d'], Image.new('RGB', q['d'].size, '#b0bcaa'), .5)
        put(f'city/{p}', p, q, 533, 370)
    man(f'wall/{p}', 1.6, 20)
plain('city/base', 'base', [(c, r) for c in range(1062, 1072) for r in range(736, 746)], (176, 188, 170))
man('wall_far/base', 3.2, 20)
for d, c, r in (('one_wall_hills', 66, 44), ('one_wall_farm', 31, 37), ('one_wall_sea', 55, 47)):      # fine picture only on one side of a staircase, the same picture at half the resolution everywhere
    q = real(d, c, r, 2048)
    if q: put('wall/base', 'base', q, c, r, lambda i, j: i+(j > 1) > 1); put('wall_far/base', 'base', {k: v.reduce(2) if k != 'z' else v.resize((v.width//2,)*2, Image.NEAREST) for k, v in q.items()}, c, r)
man('overview/base', 6.4, 110); plain('overview/base', 'base', [(c, r) for c in range(10, 74) for r in range(14, 56)], (176, 188, 170))
D = lambda n, **k: {n: k}; json.dump({**D('overview', base=O+'overview/base'), **D('wall', base=O+'wall/base', cut=O+'wall/cut', far='wall_far'), **D('wall_far', base=O+'wall_far/base'), **D('city', base=O+'city/base', cut=O+'city/cut'), **D('proof', base=O+'city/base', cut=O+'city/cut')}, open(O+'layers.json', 'w'))
