"""nontint.py NEW OLD OUT.json : changed places that are more than a colour correction: brightness changes by more than 14 levels over at least 20 pixels (day) or anything over 14 (night)"""
import sys,os,re,json,numpy as np; from PIL import Image; from scipy import ndimage as ND
N,O,F=sys.argv[1:4]; R=[]
for f in sorted(os.listdir(N)):
    m=re.match(r'((?:base|cut)n?)_(\d+_\d+)\.jpg$',f)
    if not m or not os.path.exists(O+'/'+f): continue
    a,b=[np.asarray(Image.open(q+'/'+f).convert('L')).astype(np.int16) for q in(N,O)]; d=np.abs(a-b)>14
    if d.sum()<20: continue
    l,n=ND.label(ND.binary_dilation(d,iterations=6)); c=ND.sum(d,l,range(1,n+1))
    for k,s in enumerate(ND.find_objects(l)):
        if c[k]>=20: R.append((int(c[k]),f,s[1].start,s[0].start,s[1].stop,s[0].stop))
R.sort(reverse=True); json.dump(R,open(F,'w')); print(len(R),'places in',len({r[1] for r in R}),'pictures')
for r in R[:40]: print(*r)
