"""at_pixel.py SCENE x,y ... : what stands in this pixel of the picture (all surfaces along the ray; SCENE = VIEW_WIDTH in data/tmp_views). kind 0/1 walls, 5 sign frames, 6 modelled facade; id = row in pm.bin."""
import os; A=os.path.abspath(os.path.dirname(__file__)+'/../../..')+'/'; KD=A+'data/tmp_views/check/'; os.makedirs(KD,exist_ok=True)
import numpy as np,json,sys
D=A+f'data/tmp_views/{sys.argv[1]}/'; c=json.load(open(D+'scene.json'))['cam']; p0=np.array(c['p']); f,r,u=(np.array(c[k]) for k in 'fru'); W=c['w']; T=np.memmap(D+'tri.bin','f4','r').reshape(-1,3,3); I=np.fromfile(D+'tinfo.bin','u4'); pm=np.fromfile(D+'pm.bin','f4').reshape(-1,8) if 0 else None
V=sys.argv[1].rsplit('_',1)[0]; y0=round(c['h']*json.load(open(A+f'src/views/cams/{V}.json')).get('crop_day',[0])[0]); A=np.array(T[:,0]); E1=np.array(T[:,1])-A; E2=np.array(T[:,2])-A
raw=open(D+'pm.bin','rb').read(); n=len(raw)//(I[(I>>28)==0].max()+1 if 0 else 1)
for a in sys.argv[2:]:
    x,y=map(float,a.split(',')); y+=y0; d=f+r*(x+.5-W/2)*c['t']/(W/2)-u*(y+.5-c['h']*c['cy'])*c['t']/(W/2); d/=np.linalg.norm(d); h=np.cross(d,E2); det=(E1*h).sum(1); ok=np.abs(det)>1e-9; q=np.where(ok,1/np.where(ok,det,1),0); s=p0-A; U=(s*h).sum(1)*q; g=np.cross(s,E1); Vv=(g@d)*q; t=(E2*g).sum(1)*q; k=np.nonzero(ok&(U>=-1e-6)&(Vv>=-1e-6)&(U+Vv<=1+1e-6)&(t>1))[0]; k=k[np.argsort(t[k])]
    print(a)
    for i in k[:6]:
        nn=np.cross(E1[i],E2[i]); print('   t %.2f'%t[i],(p0+d*t[i]).round(1),'kind',I[i]>>28,'id',I[i]&0xfffffff,'n',(nn/np.linalg.norm(nn)).round(2),'size',np.ptp(T[i],0).round(1),'tri',i)
