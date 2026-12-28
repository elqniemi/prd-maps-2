"""mplace.py NEW PLACE [--go]  redrawn base tiles (base, basen, _z, _w; line layers untouched): report how much changes, put in place, pictures last"""
import os,re,sys,shutil
import numpy as np
from PIL import Image
N,O=[p.rstrip('/')+'/' for p in sys.argv[1:3]]; go='--go' in sys.argv; T={}; bad=[]; R=[]
for f in os.listdir(N):
    m=re.match(r'(basen?)_(\d+_\d+)((?:_[wz])?\.(?:png|jpg))$',f)
    if m: T.setdefault(m[2],[]).append(f)
for t,L in sorted(T.items()):
    for q in (f'base_{t}.jpg',*([] if 'day' in sys.argv else [f'basen_{t}.jpg']),f'base_{t}_z.png'):
        if q not in L: bad.append(q+' missing')
    for f in L: Image.open(N+f).load()
    if not os.path.exists(O+f'base_{t}.jpg'): R.append((t,'not in place')); continue
    r=[]
    for p in ('base','basen'):
        if f'{p}_{t}.jpg' in L and os.path.exists(O+f'{p}_{t}.jpg'):
            a,b=[np.asarray(Image.open(d+f'{p}_{t}.jpg').convert('L')).astype(np.int16) for d in (N,O)]; r.append(round(float((np.abs(a-b)>10).mean()*100),2))
        else: r.append(None)
    R.append((t,*r))
print(len(T),'tiles, problems',bad[:10]); print('% changed day night',' '.join(f'{r[0]}:{"/".join(map(str,r[1:]))}' for r in R)); print('not in place',sum(r[1]=='not in place' for r in R))
if go and not bad:
    for t,L in T.items():
        for f in sorted(L,key=lambda f:f.endswith('.jpg')): shutil.copyfile(N+f,O+f+'.tmp'); os.replace(O+f+'.tmp',O+f)
    print('placed')
