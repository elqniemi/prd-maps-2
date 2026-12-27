"""nightswap.py PRODUCT KIND FOLDER [--go]   Puts only the night pictures of redrawn tiles into out/tiles/<wall|wall_far|overview|city>/KIND (KIND = base or cut); day pictures, layers and fingerprints stay as they are.
For a change of lamps alone. Every new picture must open, keep its size and not be brighter than the one in place; tiles whose base is parked elsewhere are simply written. Without --go it only checks. Afterwards run stamp.py for these tiles."""
import os, shutil, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
A = '/home/user/prd-atlas/'; p, k, d = sys.argv[1], sys.argv[2], sys.argv[3].rstrip('/')+'/'; O = A+'out/tiles/'+(p.split('_s')[0] if p[:4] in ('wall', 'over') else 'city')+f'/{k}/'
L = sorted(f for f in os.listdir(d) if f.startswith(k+'n_') and f.endswith('.jpg'))
def one(f):
    try:
        a = np.asarray(Image.open(d+f).convert('RGB')); assert a.shape == (2048, 2048, 3)
        if not os.path.exists(O+f): return f, None, 0, 0
        b = np.asarray(Image.open(O+f).convert('RGB')); q = a.mean()-b.mean(); e = a.astype('i2')-b; return f, None, float(q), int((e.max(2) > 40).sum())
    except Exception as x: return f, repr(x), 0, 0
R = list(ThreadPoolExecutor(2).map(one, L)); bad = [r for r in R if r[1] or r[2] > .05]; new = sum(not os.path.exists(O+f) for f in L)
print(f'{p} {k}: {len(L)} night pictures, {new} without a tile in place, faults {len(bad)}, mean change {np.mean([r[2] for r in R]):.2f}, darkest {min(r[2] for r in R):.2f}, pixels brighter by 40: {sum(r[3] for r in R)}', *bad[:10], sep='\n  ')
print('  brighter', sorted(((r[3], r[0]) for r in R), reverse=True)[:5], 'darker', sorted((round(r[2], 2), r[0]) for r in R)[:5])
if '--go' in sys.argv and not bad:
    for f in L: shutil.copyfile(d+f, O+f+'.tmp'); os.replace(O+f+'.tmp', O+f)
    print('in place')
