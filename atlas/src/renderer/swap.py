"""swap.py SHEET [--tiles LIST.json] [--from FOLDER] [--go]   Moves a finished city sheet from out/tiles/city_new into out/tiles/city: base, cut, bare, bare_cut. Without --go it only checks.
Conditions: every cut tile has the ribbon layers of net/ in net_cut/ too, every tile of the sheet has a night picture (and a day picture, new or old), every picture opens. Layers of a tile that the new drawing left empty are removed;
an old cut tile that the new drawing left out is removed too. anchors.json takes the entries of this sheet from the new drawing. Tiles are moved one by one, pictures last, so an interrupted run can simply be started again."""
import json, os, re, sys, glob
from PIL import Image
A = '/home/user/prd-atlas/'; N, O = A+'out/tiles/city_new/', A+'out/tiles/city/'; g = sys.argv[1]; go = '--go' in sys.argv; N = sys.argv[sys.argv.index('--from')+1].rstrip('/')+'/' if '--from' in sys.argv else N; G = json.load(open(A+'src/carto/products/tiles.json'))['grids'][g]
al = [f'{c}_{r}' for r, a, b in G['runs'] for c in range(a, b+1)]
if '--tiles' in sys.argv: want = {f'{c}_{r}' for c, r in json.load(open(sys.argv[sys.argv.index('--tiles')+1]))}; al = [t for t in al if t in want]   # single tiles of a sheet that is in place already
def files(d):
    q = {}
    for f in os.listdir(d) if os.path.isdir(d) else []:
        m = re.match(r'(.+?)_(\d+_\d+)((?:_[wz])?\.\w+)$', f)
        if m and not f.endswith('.tmp'): q.setdefault(m[2], []).append(f)
    return q
F = {k: files(N+k) for k in ('base', 'cut', 'bare', 'bare_cut')}; E = {k: files(O+k) for k in F}; bad = []; new = [t for t in al if f'basen_{t}.jpg' in F['base'].get(t, [])]
day = [t for t in new if f'base_{t}.jpg' in F['base'][t]]; done = '--resume' in sys.argv
skip = {f'{c}_{r}' for c, r in json.load(open(A+'data/tmp_renderer/sheets2.json')).get(g, {}).get('empties', [])}   # no building, lamp or sign near: the old night picture stays
for t in al:
    if t not in new and not done and not (t in skip and f'basen_{t}.jpg' in E['base'].get(t, [])): bad.append(f'no new night picture {t}')
    if f'base_{t}.jpg' not in F['base'].get(t, []) and f'base_{t}.jpg' not in E['base'].get(t, []): bad.append(f'no day picture {t}')
cut = [t for t in al if F['cut'].get(t)]; gone = [t for t in al if E['cut'].get(t) and t not in cut]
for k, l in (('base', new), ('cut', cut)):
    for t in l:
        for f in F[k][t]:
            if f.endswith('.jpg'):
                try:
                    I = Image.open(N+f'{k}/{f}'); I.draft('RGB', (256, 256)); I.load(); assert I.size[0] >= 256 and Image.open(N+f'{k}/{f}').size == (2048, 2048)
                except Exception as e: bad.append(f'{k}/{f}: {e!r}')
    for t in l if k == 'cut' else []:
        for p in ('cut', 'cutn'):
            if f'{p}_{t}.jpg' not in F['cut'][t]: bad.append(f'{p}_{t} missing')
NL = ('rail', 'planned', 'uc', 'lines')   # wide ribbons: a cut tile takes them from net_cut, so every layer in net needs its partner there (an empty picture where the opening takes the whole ribbon)
for t in cut:
    for l in NL:
        if os.path.exists(O+f'net/{l}_{t}.png') and not os.path.exists(O+f'net_cut/{l}_{t}.png'): bad.append(f'net_cut/{l}_{t}.png missing')
print(f'{g}: {len(al)} tiles, new night {len(new)}, new day {len(day)}, cut {len(cut)}, old cut tiles left out now {len(gone)} {gone[:30]}, faults {len(bad)}', *bad[:12], sep='\n  ')
if not go or bad: sys.exit(bool(bad))
if gone and '--drop' not in sys.argv: sys.exit('old cut tiles would go: look at them, then add --drop')
for k in F: os.makedirs(O+k, exist_ok=True)
for a, b, l in (('base', 'bare', new), ('cut', 'bare_cut', cut)):
    for t in l:
        for d in (a, b):
            n = set(F[d].get(t, []))
            for f in E[d].get(t, []):
                if f.endswith('.png') and not re.search(r'_[wz]\.png$', f) and f not in n: os.remove(O+f'{d}/{f}')
            for f in sorted(n, key=lambda f: f.endswith('.jpg')): os.replace(N+f'{d}/{f}', O+f'{d}/{f}')
for t in gone:
    for d in ('cut', 'bare_cut'):
        for f in E[d].get(t, []): os.remove(O+f'{d}/{f}')
own = {tuple(map(int, t.split('_'))) for t in al}   # anchors: entries on this sheet from the new drawing, all others stay as long as their pictures are old
for d in ('base', 'cut') if cut else ('base',):
    a, b = [json.load(open(q+d+'/anchors.json')) for q in (O, N)]; on = lambda q: tuple(int(v//2048) for v in (q.get('px') or q['a'])[:2]) in own; m = [q for q in a if not on(q)]+[q for q in b if on(q)]
    json.dump(m, open(O+d+'/anchors.json.tmp', 'w'), ensure_ascii=False); os.replace(O+d+'/anchors.json.tmp', O+d+'/anchors.json'); print(d, 'anchors', len(a), '->', len(m), 'of this sheet', sum(map(on, m)))
print('swapped')
