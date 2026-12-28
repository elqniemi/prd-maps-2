"""edge.py NEW_BASE_DIR OLD_BASE_DIR : compares freshly drawn tiles with the finished ones along their four borders, day and night.
Prints each finished neighbour that must be drawn too, because the picture changes at the shared border. Tile already in NEW are not listed."""
import sys,os,glob,re,numpy as np; from PIL import Image
N,O=sys.argv[1:3]; P=('base',) if 'day' in sys.argv else ('base','basen'); R=[(258,279,175,190),(126,147,106,120),(225,255,148,169),(188,198,202,216),(262,271,163,174),(111,121,121,135),(191,205,106,116),(237,246,170,180)]
def grid(k): return os.path.exists(f'{O}/base_{k[0]}_{k[1]}.jpg') if 'wall' in O else any(a<=k[0]<=b and c<=k[1]<=d for a,b,c,d in R)
need={}; new=set(); miss=[]
for f in glob.glob(N+'/base_*_*.jpg'): m=re.search(r'base_(\d+)_(\d+)\.jpg$',f); new.add((int(m[1]),int(m[2])))
def cut(a,b):
    """a,b strips [n,8,3]: does the 8x8 mean differ by 2.5 of 255 in two blocks side by side, or by 5 in one"""
    n=a.shape[0]//8; d=np.abs((a-b)[:n*8].reshape(n,8,-1,3).mean((1,2))).max(-1); w=d>=2.5; return bool((w[1:]&w[:-1]).any() or (d>=5).any()),float(d.max())
for c,r in sorted(new):
    for p in('base','basen'):
        a,b=(f'{q}/{p}_{c}_{r}.jpg' for q in(N,O))
        if not(os.path.exists(a) and os.path.exists(b)): miss.append(os.path.basename(a)); continue
        a,b=(np.asarray(Image.open(q).convert('RGB')).astype('f4') for q in(a,b))
        for s,dx,dy,S in(('W',-1,0,lambda i:i[:,:8]),('E',1,0,lambda i:i[:,-8:]),('N',0,-1,lambda i:i[:8].transpose(1,0,2)),('S',0,1,lambda i:i[-8:].transpose(1,0,2))):
            k=(c+dx,r+dy); t,m=cut(S(a),S(b))
            if t and k not in new and p in P and grid(k): need[k]=max(need.get(k,0),m)
print(len(new),'new tiles; neighbours still to draw:',len(need)); print(' '.join('%d_%d'%k+('' if os.path.exists(f'{O}/base_{k[0]}_{k[1]}.jpg') else '(parked)')+f':{need[k]:.0f}' for k in sorted(need)))
if miss: print('NOT COMPARED, old or new picture missing:',len(miss),' '.join(miss[:40]))
