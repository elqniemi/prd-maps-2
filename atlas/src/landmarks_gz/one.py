"""one.py out.png W cols slug[:az:el:cx:cy:r] ... : detail views of finished npz models, clipped to triangles within r of (cx,cy) (local m)"""
import sys,numpy as np; import prev
from PIL import Image,ImageDraw
A='/home/user/prd-atlas'
NG='-n' in sys.argv; sys.argv=[a for a in sys.argv if a!='-n']; W=int(sys.argv[2]); cols=int(sys.argv[3]); I=[]
for a in sys.argv[4:]:
    p=a.split(':'); d=np.load(f'{A}/data/models/{p[0]}.npz'); v,f,c,m=(d[k] for k in 'vfcm'); az,el=(float(p[1]),float(p[2])) if len(p)>2 else (12,55)
    if len(p)>5: cx,cy,r=map(float,p[3:6]); q=v[f][:,:,:2]; k=(np.abs(q.mean(1)-[cx,cy]).max(1)<r); f,c,m=f[k],c[k],m[k]; u,i=np.unique(f,return_inverse=True); v,f=v[u],i.reshape(-1,3)
    if NG: e=d['e'].astype(float) if 'e' in d.files else np.zeros((len(d['f']),3)); e=e[k] if len(p)>5 else e; c=np.clip(c*.13+255*(1-np.exp(-e*1.1)),0,255).astype('u1')
    im=prev.render(v,f,c,m,h=az,phi=el,W=W,Hh=W,ss=2); ImageDraw.Draw(im).text((4,4),a,fill='black',font=prev.font(13)); I.append(im)
S=Image.new('RGB',(cols*W,-(-len(I)//cols)*W),'white')
for k,i in enumerate(I): S.paste(i,(k%cols*W,k//cols*W))
S.save(sys.argv[1])
