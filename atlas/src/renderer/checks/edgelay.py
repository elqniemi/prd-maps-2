"""edgelay.py DIR c_r ...   do the transparent layers run on across the borders of these tiles? compares border rows with the neighbour (alpha)"""
import sys,os,numpy as np
from PIL import Image
D=sys.argv[1].rstrip('/')+'/'; T=[tuple(map(int,t.split('_'))) for t in sys.argv[2:]]; sub=os.path.basename(D[:-1]); B=os.path.dirname(D[:-1])+'/'
roots=[(D,('lines','uc','planned','ghost','ghost_uc','ghost_planned'))]
for b in ({'base':'bare','cut':'bare_cut'}.get(sub),):
    if b and os.path.isdir(B+b): roots.append((B+b+'/',('bare','bare_uc','bare_planned','ghost','ghost_uc','ghost_planned')))
C={}
def al(r,l,t):
    if sub.startswith('cut') and not os.path.exists(f'{D}cut_{t[0]}_{t[1]}.jpg'): r=r.replace('bare_cut/','bare/').replace('/cut/','/base/')
    k=(r,l,t)
    if k not in C:
        f=f'{r}{l}_{t[0]}_{t[1]}.png'; a=None
        if os.path.exists(f):
            i=Image.open(f); i=i.convert('RGBA') if i.mode!='RGBA' else i; a=np.asarray(i)[:,:,3]
        C[k]=None if a is None else (a[:2].copy(),a[-2:].copy(),a[:,:2].T.copy(),a[:,-2:].T.copy())
    return C[k]
pre='base' if sub.startswith('base') else 'cut'; n=0; bad=0
for r,ls in roots:
    for l in ls:
        for t in T:
            for (dx,dy,me,ot) in ((0,-1,0,1),(0,1,1,0),(-1,0,2,3),(1,0,3,2)):
                q=(t[0]+dx,t[1]+dy)
                if not os.path.exists(f'{D}{pre}_{q[0]}_{q[1]}.jpg') and not os.path.exists(B+f'base/base_{q[0]}_{q[1]}.jpg'): continue
                a,b=al(r,l,t),al(r,l,q)
                if a is None and b is None: continue
                z=np.zeros((2,2048),int); a=z if a is None else a[me].astype(int); b=z if b is None else b[ot].astype(int); ia=a[0] if me in(0,2) else a[1]; ib=b[1] if ot in(1,3) else b[0]; n+=1
                # a strong pixel on one side needs something within 3 px on the other
                g=lambda v: np.max([np.roll(v,k) for k in range(-3,4)],0); m=((ia>200)&(g(ib)<30))|((ib>200)&(g(ia)<30))
                if m.sum()>2: bad+=1; print(os.path.basename(r[:-1]),l,t,'->',q,int(m.sum()),'px at',int(np.flatnonzero(m)[0]))
print('borders with a layer',n,'broken',bad)
