"""Full-size check before a large picture: builds the scene for the final width, renders only the tiles of a few crops and writes them side by side.
crops.py name W day|night|both x,y [x,y …] [--spp 6,12] [--size 768] [--out dir] [--keep]     x,y = left upper corner of a crop, in shares of the uncropped picture.
Scene and tiles stay in data/tmp_views/<name>_<W>; run.sh without -r then only renders the rest. Run through src/common/slot.sh (SLOT_MEM=2800)."""
import sys,os,json,subprocess as sp,re
A='/home/user/prd-atlas/'; H=A+'src/views/'; T=A+'data/tmp_views/'; B=A+'data/tmp_lumen/target/release/lumen'; a=sys.argv[1:]
def opt(k,d):
    if k in a: i=a.index(k); v=a[i+1]; del a[i:i+2]; return v
    return d
sd,sn=opt('--spp','6,12').split(','); size=int(opt('--size','768')); out=opt('--out',A+'out/views/crops'); keep='--keep' in a; a=[q for q in a if q!='--keep']; N,W,L=a[0],int(a[1]),a[2]; pts=[tuple(map(float,q.split(','))) for q in a[3:]]; os.makedirs(out,exist_ok=True)
sys.path.insert(0,H); import mood; json.dump(mood.views([N]),open(T+f'views_{N}.json','w'),ensure_ascii=False); S=T+f'{N}_{W}'; os.makedirs(S,exist_ok=True); log=open(S+'.log','a' if keep else 'w')
if not(keep and os.path.exists(S+'/ok')):
    for m in('day','night'): sp.run(['rm','-rf',S+'_'+m])
    sp.run(['python3',A+'src/lumen/build_scene.py',T+f'views_{N}.json',N,S,'--w',str(W)],stdout=log,stderr=log,check=True); open(S+'/ok','w').close()
J=mood.scene(S+'/scene.json',N); hh=J['cam']['h']; n=size//256
for m in(('day','night') if L=='both' else (L,)):
    R=f'{S}_{m}'; os.makedirs(R,exist_ok=True); C=[[(int(y*hh)//256+j,int(x*W)//256+i) for j in range(n) for i in range(n)] for x,y in pts]; C=[[(min(j,(hh-1)//256),min(i,(W-1)//256)) for j,i in c] for c in C]; tl=','.join('%d_%d'%q for q in dict.fromkeys(q for c in C for q in c))
    sp.run([B,'render',S,R,'--light',m,'--spp',sd if m=='day' else sn,'--extra','8','--threads',os.environ.get('LT','1'),'--tiles',tl],stdout=log,stderr=log,check=True); log.flush()
    # exposure of the last whole picture of this camera (any width)
    ev=None
    for w in(1600,1000,800):
        p=T+f'{N}_{w}.log'
        if ev is None and os.path.exists(p): e=re.findall(r'exposure ([\d.]+)',open(p).read()); ev=e[0 if m=='day' else -1] if e else None
    t=mood.args(N,m); t=t if '--exp' in t or m=='day' or ev is None else [*t,'--exp',str(float(ev)/float(t[t.index('--ev')+1] if '--ev' in t else 1))]
    q=out+f'/{N}_{m}.png'; sp.run([B,'resolve',S,R,q,'--light',m,*t,'--crops',';'.join('%d,%d,%d,%d'%(c[0][1]*256,c[0][0]*256,size,size) for c in C)],stdout=log,stderr=log,check=True); print(N,m,' '.join(t),len(tl.split(',')),'tiles')     # finished like the whole picture: lamps, halos, glare, local contrast, dithering
