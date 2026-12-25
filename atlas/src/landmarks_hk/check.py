"""check.py: every model of index_hk.json loads, faces in range, texture pages present, uv in 0..1; lists missing city tiles"""
import json, sys, glob
from kit import *
from PIL import Image
O = A+'/data/models/'; J = json.load(open(O+'index_hk.json')); bad = 0
for e in J:
    s = e['slug']
    try:
        z = np.load(O+s+'.npz'); v, f = z['v'], z['f']; assert len(f) and f.max() < len(v) and np.isfinite(v).all() and len(z['c']) == len(f) == len(z['m']); assert 'e' not in z.files or len(z['e']) == len(f)
        if 'uv' in z.files:
            assert len(z['uv']) == len(f) and z['uv'].min() >= 0 and z['uv'].max() <= 1
            for t in range(int(z['ti'].max())+1): im = Image.open(f'{O}{s}_t{t}.jpg'); im.draft('RGB', (64, 64)); im.load()
    except Exception as x: bad += 1; print('BAD', s, type(x).__name__, x)
on = {os.path.basename(p)[:-4] for p in glob.glob(O+'hk_*.npz')+glob.glob(O+'mo_*.npz') if '.tmp' not in p}; ix = {e['slug'] for e in J}; print('models', len(J), 'bad', bad, 'without index', sorted(on-ix)[:9])
R = '/home/user/prd-atlas/data/raw/landmarks_hk/lsd3d/'; T = list(json.load(open(R+'tiles_b.json'))); d = [t for t in T if 'hk_tile_'+t.lower().replace('-', '_') in ix]; print('city tiles', len(d), 'of', len(T), '| packs waiting', sorted(os.listdir(R+'pack')) if os.path.isdir(R+'pack') else [])
