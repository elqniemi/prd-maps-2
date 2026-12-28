"""ghostcmp.py NEW PLACE [--go]  arrow layers: changed pixels per file, where; --go puts the changed ones in place (base next to bare)"""
import sys,os,shutil,numpy as np; from PIL import Image
N,P=[q.rstrip('/')+'/' for q in sys.argv[1:3]]; go='--go' in sys.argv; tot=0; c=0; S=[]
for sub,dst in(('base/',P+'base/'),('bare/',P+'bare/')):
    d=N+sub
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith('.png') or not f.startswith(('ghost','bare')): continue
        a=np.asarray(Image.open(d+f).convert('RGBA')).astype(int)[:2048,:2048]; o=dst+f
        if not os.path.exists(o): print('  not in place',sub+f,int((a[...,3]>0).sum())); continue
        b=np.asarray(Image.open(o).convert('RGBA')).astype(int)[:2048,:2048]; m=np.abs(a*(a[...,3:]>0)-b*(b[...,3:]>0)).max(2)>14; k=int(m.sum()); tot+=1
        if k: g=m.reshape(32,64,32,64).sum((1,3)); y,x=np.unravel_index(g.argmax(),g.shape); S.append((k,sub+f,int(x*64+32),int(y*64+32)))
        if go and k: shutil.copyfile(d+f,o+'.tmp'); os.replace(o+'.tmp',o)
S.sort(reverse=True); print(tot,'layers compared,',len(S),'changed'); [print('  ',*s) for s in S[:int(os.environ.get("N","60"))]]
