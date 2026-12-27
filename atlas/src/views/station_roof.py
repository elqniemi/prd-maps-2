"""station_roof.py: finer version of the Shenzhen railway station (Luohu) for the views, written to data/derived/views_models/sz_station.npz.
Outline from OpenStreetMap; height, division of the hall roof into seven bays, glazed ridges, girders and gutters are rule (q 3): no public source for the roof was found. The map keeps the simpler model."""
import sys,os,shutil,tempfile,numpy as np
A=os.path.abspath(os.path.dirname(__file__)+'/../..'); HOME=A; sys.path.insert(0,A+'/src/landmarks_sz'); os.chdir(A+'/src/landmarks_sz')
from kit import *; from geo import *
from m_transport import *
import reg as RG; A=HOME
def szst(m,c):
    g=c.fp('2de5'); cx,cy,L,W,a=obb(g); f=F('#7c98a4','#e3ddcf',fh=5,sp=.45,fin=5,fw=1.1,fd=.6); m.prism(g,0,15,f,'#8d908e',1); n=lambda u,v: np.array([cx,cy])+rot([u,v],a)
    for s in(-1,1): m.box(*n(0,s*(W/2-13)),15,38,L-6,24,a,f,'#8f9391',1.4); m.plant(Polygon(rect(L-6,24,*n(0,s*(W/2-13)),a)),38,4,3)
    N=7; B=L/N; w=W-54; sheet,seam,steel='#a3aaac','#8d9597','#d6d8d6'; zr,ze=22.5,16.5
    for i in range(N):
        u=-L/2+B*(i+.5); b=B*.94; slope=(zr-ze)/(b/2); m.gable(*n(u,0),w,b,ze,zr,a+90,sheet,'#c9c6bb',0,0,MATTE)
        for v in np.arange(-w/2+1.2,w/2,2.4):                         # standing seams on both slopes
            for s in(-1,1): m.tube([[*n(u+s*b/2,v),ze+.05],[*n(u+s*2.6,v),zr-2.6*slope+.05]],.07,seam,MATTE,4,False)
        m.box(*n(u,0),zr-2.6*slope-.1,zr+.55,5.2,w-8,a,('#9fb4bd',GLASS),'#a9bdc6',0)     # glazed ridge with ribs
        m.gable(*n(u,0),w-8,5.4,zr+.55,zr+1.9,a+90,'#9db3bd','#c9d2d4',0,0,GLASS)
        for v in np.arange(-w/2+4,w/2-3.9,3.): m.tube([[*n(u-2.75,v),zr+.62],[*n(u,v),zr+1.98],[*n(u+2.75,v),zr+.62]],.10,steel,MATTE,4,False)
        m.tube([[*n(u,-w/2+4),zr+2.],[*n(u,w/2-4),zr+2.]],.14,steel,MATTE,4)
        if i: m.box(*n(-L/2+B*i,0),ze-.6,ze+.5,1.3,w,a,('#6f7574',MATTE),'#5d6362',0)        # gutter with walkway
        for v in np.linspace(-w/2,w/2,8): # girders above the bays
            m.tube([[*n(u-b/2,v),ze+.4],[*n(u-b/2,v),zr+2.9],[*n(u+b/2,v),zr+2.9],[*n(u+b/2,v),ze+.4]],.22,steel,MATTE,5)
    for u in(-L/2+8,L/2-8): m.box(*n(u,0),15,32,14,W-50,a,f.but(sp=.3),'#8f9391',1); m.plant(Polygon(rect(14,W-52,*n(u,0),a)),32,3,3)
if __name__=='__main__':
    e=RG.MODELS['sz_station']; e['fn']=szst; t=tempfile.mkdtemp(); RG.A=t; os.makedirs(t+'/data/models'); RG.build('sz_station'); shutil.copy(t+'/data/models/sz_station.npz',A+'/data/derived/views_models/sz_station.npz'); shutil.rmtree(t)
    z=np.load(A+'/data/derived/views_models/sz_station.npz'); print(len(z['f']),'faces',np.unique(z['m'],return_counts=True),'lit',int((z['e'].max(1)>0).sum()) if 'e' in z.files else 0)
