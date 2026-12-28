"""wall_only.py NAME LIGHT [x …] : after shore.py. Takes only the quay wall itself from final/NAME_LIGHT_p.png into the finished picture, per column from the top edge of the wall to the water line; everything else stays as it was.
A rest of the old dark gap above the new top edge gets the ground directly above it. First: MASK=1 shore.py … (writes the mask of the wall), and shore.py … (new pixels). Result: final/NAME_LIGHT_w.png"""
import sys,os,numpy as np; from PIL import Image
A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; n,li=sys.argv[1:3]; F=A+f'out/views/final/{n}_{li}'; I=Image.open(F+'.png'); inf={a:b for a,b in I.info.items() if a in('icc_profile','dpi')}; o=np.asarray(I.convert('RGB')).astype('f4'); p=np.asarray(Image.open(F+'_p.png').convert('RGB')).astype('f4'); H,W=o.shape[:2]
M=np.unpackbits(np.load(A+f'data/tmp_views/check/sh_{n}_{li}_wall.npy'))[:H*W].reshape(H,W)>0; out=o.copy(); out[M]=p[M]; g=o.mean(2); nd=0
for x in np.nonzero(M.any(0))[0]:
    t=int(np.argmax(M[:,x])); out[t,x]=.6*p[t,x]+.4*o[t-1,x]; r=np.median(g[t-12:t-6,x]); k=t-1
    while k>t-7 and g[k,x]<.78*r and abs(g[k,x]-66)<9 and np.ptp(o[k,x])<25: k-=1
    if k>t-7 and k<t-1 and r<100 and abs(g[k,x]-r)<14: out[k+1:t,x]=o[k,x]; out[t,x]=.6*p[t,x]+.4*o[k,x]; nd+=t-1-k
for a in sys.argv[3:]: x=int(a); out[:,x-2:x+3][M[:,x-2:x+3]]=out[:,x-7:x-2][M[:,x-2:x+3]]   # columns with a post of the new scene in front of the wall
im=np.clip(out+.5,0,255).astype('u1'); Image.fromarray(im).save(F+'_w.png',**inf); d=(np.abs(im.astype(int)-o.astype(int)).max(2)>0); print('wall pixels',M.sum(),'dark rest filled',nd,'changed outside the wall',int((d&~M).sum()))
