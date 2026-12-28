"""dkplace.py NEW_CUT_DIR PLACE_DIR [--go]   compare all files of redrawn cut tiles with those in place; --go puts them in place (pictures last)"""
import os,re,sys,shutil
import numpy as np
from PIL import Image
N,O=[p.rstrip('/')+'/' for p in sys.argv[1:3]]; go='--go' in sys.argv; T={}
for f in os.listdir(N):
    m=re.match(r'(.+?)_(\d+_\d+)((?:_[wz])?\.\w+)$',f)
    if m: T.setdefault(m[2],[]).append(f)
bad=[]; new=set(); same=0; ch={}
old={}
for f in os.listdir(O):
    m=re.match(r'(.+?)_(\d+_\d+)((?:_[wz])?\.\w+)$',f)
    if m and m[2] in T: old.setdefault(m[2],set()).add(f)
for t,L in T.items():
    for q in (f'cut_{t}.jpg',*([] if '--day' in sys.argv else [f'cutn_{t}.jpg']),f'cut_{t}_z.png',f'cut_{t}_w.png'):
        if q not in L and (not q.endswith('_w.png') or q in old.get(t,())): bad.append(q+' missing')
    for f in L:
        if f.endswith(('.sig','.jpg')):
            if f.endswith('.jpg'): Image.open(N+f).load()
            continue
        if not any(q.startswith('cut_') for q in old.get(t,())): new.add(t); continue   # parked elsewhere
        if f not in old.get(t,()): bad.append(f'{f} new, none in place'); continue
        if open(N+f,'rb').read()==open(O+f,'rb').read(): same+=1; continue
        a,b=np.asarray(Image.open(N+f)).astype(int),np.asarray(Image.open(O+f)).astype(int); ch[f]=(int((np.abs(a-b).reshape(a.shape[0],a.shape[1],-1).max(2)>(0 if '_z' not in f else 2)).sum()))
    x=[f for f in old.get(t,()) if f not in L and not ('--day' in sys.argv and f.startswith('cutn_'))]
    if x: bad.append(f'{t} only in place: {x}')
print(len(T),'tiles, identical layers',same,'changed',len(ch),'problems',bad[:20],'written without tile in place',len(new)); print({k:v for k,v in ch.items() if '_z' not in k and '_w' not in k}); print('z/w',sorted(((v,k) for k,v in ch.items() if '_z' in k or '_w' in k),reverse=True)[:8])
day='--day' in sys.argv
if go and not bad:
    for t,L in T.items():
        if day: L=[f for f in L if not f.startswith('cutn_')]
        for f in sorted(L,key=lambda f:f.endswith('.jpg')): shutil.copyfile(N+f,O+f+'.tmp'); os.replace(O+f+'.tmp',O+f)
    U,V=(os.path.join(os.path.dirname(q.rstrip('/')),'bare_cut')+'/' for q in (N,O)); n=0   # layers without arrows
    if os.path.isdir(U):
        for f in os.listdir(U):
            m=re.match(r'.+?_(\d+_\d+)\.png$',f)
            if m and m[1] in T and not (os.path.exists(V+f) and open(U+f,'rb').read()==open(V+f,'rb').read()): shutil.copyfile(U+f,V+f+'.tmp'); os.replace(V+f+'.tmp',V+f); n+=1
    print('in place, bare',n)
