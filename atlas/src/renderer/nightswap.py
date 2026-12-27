"""nightswap.py KIND FOLDER [--go]   Puts only the night pictures of redrawn tiles into out/tiles/city/KIND (KIND = base or cut); day pictures, layers and fingerprints stay as they are.
For a change of lamps alone. Every new picture must open and have a tile in place; without --go it only checks. Afterwards run stamp.py for these tiles."""
import os, shutil, sys
from PIL import Image
A = '/home/user/prd-atlas/'; k, d = sys.argv[1], sys.argv[2].rstrip('/')+'/'; O = A+f'out/tiles/city/{k}/'; L = sorted(f for f in os.listdir(d) if f.startswith(k+'n_') and f.endswith('.jpg')); bad = []
for f in L:
    if not os.path.exists(O+f): bad.append(f+' has no tile in place')
    try:
        I = Image.open(d+f); assert I.size == (2048, 2048); I.load()
    except Exception as e: bad.append(f'{f}: {e!r}')
print(f'{k}: {len(L)} night pictures, faults {len(bad)}', *bad[:10], sep='\n  ')
if '--go' in sys.argv and not bad:
    for f in L: shutil.copyfile(d+f, O+f+'.tmp'); os.replace(O+f+'.tmp', O+f)
    print('in place')
