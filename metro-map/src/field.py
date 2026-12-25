"""page(mm,y-down) -> km inverse mapping; samples km rasters onto the page"""
import json,numpy as np,sys
from geo import *; from layout import Warp
from scipy.interpolate import griddata,RBFInterpolator
from scipy.ndimage import map_coordinates,gaussian_filter
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
l=json.load(open(D+'lay.json')); n=l['net']; N=n['nodes']; R=n['real']; P=np.array(l['P']); 
PW,PH,M=1189.,841.,22.; box=l['box']; x0,x1,y0,y1=box
usedn={i for q in n['paths'] for i in q['nodes']}
def field(res=1.,smooth=30.,extra=None):
    G=np.array([(a['x'],a['y']) for a in N]); ok=np.array([a['src'] not in('exit','interp','interpolated','manual') and i in usedn for i,a in enumerate(N)]); w=np.array(l['w'])[:R] if len(l['w'])>=R else None
    Wp=Warp(G,w,box,base=l['base'],sig=l['sig'])
    gx,gy=np.meshgrid(np.linspace(x0,x1,330),np.linspace(y0,y1,300),indexing='ij'); a,b=Wp(gx,gy)
    sx=(PW-2*M)/(x1-x0); sy=(PH-2*M)/(y1-y0); A=M+(a-x0)*sx; B=PH-(M+(b-y0)*sy)
    a,b=Wp(G[:,0],G[:,1]); P0=np.c_[M+(a-x0)*sx,PH-(M+(b-y0)*sy)]
    Q=np.c_[P[:R,0],PH-P[:R,1]]; dD=(Q-P0)
    if extra is not None: dD=dD+extra
    # merge near-coincident
    q=Q[ok]; d=dD[ok]
    # frame anchors: zero displacement around the rim
    f=np.array([(x,y) for x in np.linspace(-60,PW+60,14) for y in(-60,PH+60)]+[(x,y) for y in np.linspace(-20,PH+20,9) for x in(-60,PW+60)])
    rb=RBFInterpolator(np.r_[q,f],np.r_[d,np.zeros((len(f),2))],kernel='linear',smoothing=smooth)
    cx=np.arange(0,PW+4,4.);cy=np.arange(0,PH+4,4.); XX,YY=np.meshgrid(cx,cy); dd=rb(np.c_[XX.ravel(),YY.ravel()]).reshape(*XX.shape,2)
    xs=np.arange(res/2,PW,res); ys=np.arange(res/2,PH,res); X,Y=np.meshgrid(xs,ys)
    def bil(F,X,Y): return map_coordinates(F,[Y/4,X/4],order=1,mode='nearest')
    # inverse of the pure cartogram on a fine page grid
    pts=np.c_[A.ravel(),B.ravel()]; iu=np.linspace(-0,PW,600);iv=np.linspace(0,PH,424); IU,IV=np.meshgrid(iu,iv)
    kx=griddata(pts,gx.ravel(),(IU,IV),method='linear'); ky=griddata(pts,gy.ravel(),(IU,IV),method='linear')
    nx=griddata(pts,gx.ravel(),(IU,IV),method='nearest'); ny=griddata(pts,gy.ravel(),(IU,IV),method='nearest')
    # outside the box: extend linearly
    ex=x0+(IU-M)/sx; ey=y0+(PH-IV-M)/sy
    out=np.isnan(kx); kx[out]=ex[out]+0*nx[out]; ky[out]=ey[out]
    def to_km(X,Y):
        U_=X-bil(dd[...,0],X,Y); V_=Y-bil(dd[...,1],X,Y); c=[V_/PH*423,U_/PW*599]
        a=map_coordinates(kx,c,order=1,mode='nearest'); b=map_coordinates(ky,c,order=1,mode='nearest')
        o=(U_<0)|(U_>PW)|(V_<0)|(V_>PH); a=np.where(o,x0+(U_-M)/sx,a); b=np.where(o,y0+(PH-V_-M)/sy,b); return a,b
    return X,Y,to_km,Q,G,ok
def sample(r,a,b,order=0):
    return map_coordinates(r,[(Y1-b)/RES-.5,(a-X0)/RES-.5],order=order,mode='nearest')
if __name__=='__main__':
    import time; t=time.time(); res=.5
    X,Y,tk,Q,G,ok=field(res); a,b=tk(X,Y); print('field',time.time()-t)
    r=np.load(D+'ras.npz'); wat=((r['water']>0)|(r['land']==0)|(r['ocean']>0))
    kq=np.c_[tk(Q[:,0],Q[:,1])]; e=np.hypot(*(kq-G).T); print('station km error pct',np.percentile(e[ok],[50,75,90,97]).round(2))
    W_=sample(wat.astype(np.uint8),a,b); s=W_[(Q[:,1]/res).astype(int).clip(0,W_.shape[0]-1),(Q[:,0]/res).astype(int).clip(0,W_.shape[1]-1)]
    g=wat[((Y1-G[:,1])/RES).astype(int),((G[:,0]-X0)/RES).astype(int)]
    print('in water page',(s[ok]>0).sum(),'truly in water',g[ok].sum(),'mismatch',((s>0)&~g&ok).sum())
    U_=sample(r['urban'],a,b); F_=sample(r['forest'],a,b)
    np.savez_compressed(D+'page.npz',a=a.astype('f4'),b=b.astype('f4'))
    from PIL import Image,ImageDraw
    im=np.full((*W_.shape,3),244,'uint8'); im[F_>0]=(214,228,205); im[U_>0]=(235,214,196); im[W_>0]=(190,220,232)
    im=Image.fromarray(im); d=ImageDraw.Draw(im); 
    from net import L
    for u,v,ls in zip(l['U'],l['V'],l['lines']): d.line([(P[u][0]/res,(PH-P[u][1])/res),(P[v][0]/res,(PH-P[v][1])/res)],fill=L[ls[0]]['col'] if ls[0] in L else 'gray',width=4)
    im.save(D+'page.png'); print(time.time()-t)
