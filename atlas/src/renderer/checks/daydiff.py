"""daydiff.py NEW OLD [min]   per day tile: pixels that differ by more than 3, the largest difference, box, and the largest difference in each edge strip (left right top bottom)"""
import sys,os,re,numpy as np; from PIL import Image; from multiprocessing import Pool
N,O=sys.argv[1:3]
def f(n):
    a,b=[np.asarray(Image.open(f'{d}/{n}').convert('RGB')).astype(np.int16) for d in(N,O)]; d=np.abs(a-b).max(2); y,x=np.where(d>3)
    return n[5:-4],len(y),int(d.max()),(int(x.min()),int(y.min()),int(x.max()),int(y.max())) if len(y) else None,[int(v.max()) for v in(d[:,:2],d[:,-2:],d[:2],d[-2:])]
if __name__=='__main__':
    L=sorted(n for n in os.listdir(N) if re.match(r'base_\d+_\d+\.jpg$',n) and os.path.exists(f'{O}/{n}'))
    with Pool(2) as p:
        for r in p.imap(f,L): print(*r)
