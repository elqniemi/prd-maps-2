import sys; sys.path.insert(0,sys.argv[1])
from geo import *; from layout import *; import osmium,time
from PIL import Image,ImageDraw
P=[]
try:
    for o in osmium.FileProcessor('prd.osm.pbf'):
        t=o.tags
        if t.get('railway')in('station','tram_stop') and (t.get('station') in('subway','light_rail') or t.get('network') or t.get('operator')): P.append((o.location.lon,o.location.lat))
except Exception as e: pass
P=np.column_stack(km(*np.array(P).T)); print(len(P))
z=np.load('ras.npz'); land=(z['land']>0)&(z['water']==0); urb=z['urban']>0
t=time.time(); w=Warp(P,np.ones(len(P)),(X0-30,X1+30,Y0-30,Y1+30),base=float(sys.argv[2]),sig=float(sys.argv[3]),cap=None); print(time.time()-t)
yy,xx=np.nonzero(np.ones((H//2,W//2)))
from scipy.ndimage import map_coordinates
# inverse map by scattered interpolation
from scipy.interpolate import LinearNDInterpolator
gx,gy=np.meshgrid(np.arange(X0-20,X1+20,2.),np.arange(Y0-20,Y1+20,2.)); a,b=w(gx.ravel(),gy.ravel())
I=LinearNDInterpolator(np.c_[a,b],np.c_[gx.ravel(),gy.ravel()])
sz=(1300,1000); X,Y=np.meshgrid(np.linspace(X0,X1,sz[0]),np.linspace(Y1,Y0,sz[1])); q=I(X,Y)
c=[(Y1-q[...,1])/RES,(q[...,0]-X0)/RES]
im=np.full((sz[1],sz[0],3),(205,225,235),'uint8'); l=map_coordinates(land.astype('f4'),c,order=1)>.5; u=map_coordinates(urb.astype('f4'),c,order=1)>.5
im[l]=(240,238,230); im[l&u]=(222,205,190)
im=Image.fromarray(im); d=ImageDraw.Draw(im); a,b=w(P[:,0],P[:,1])
for x,y in zip((a-X0)/(X1-X0)*sz[0],(Y1-b)/(Y1-Y0)*sz[1]): d.ellipse((x-3,y-3,x+3,y+3),fill=(200,40,40))
im.save('warp.png')
