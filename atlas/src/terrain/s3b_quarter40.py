"""s3b_quarter40.py 2024/Q4: one quarter at 40 m -> s2_2024Q4_40.npy (network)."""
import sys,time
from s3_s2 import *
from PIL import Image
t=time.time(); q=sys.argv[1]; Q=Quarter(q,40,ovr=1); w,h,_=grid(40)
a=np.concatenate([Q.read(r,min(h,r+1000),0,w) for r in range(0,h,1000)],1); print(a.shape,time.time()-t,np.isnan(a[0]).mean())
np.save(f'{RAW}/s2_{q.replace("/","")}_40.npy',np.nan_to_num(a,nan=-9999).astype('i2'))
v=tone(np.nan_to_num(a[:3])/1e4); Image.fromarray((v[:, ::4,::4].transpose(1,2,0)*255).astype('u1')).save(f'{PREV}/terrain_s2_{q.replace("/","")}.png')
