"""tiny software renderer for model contact sheets (z-buffer, sun shadow map, hemispheric ambient)"""
import numpy as np
from numba import njit
from PIL import Image,ImageDraw,ImageFont
@njit(cache=True)
def rast(S,F,Z,I):
    H,W=Z.shape
    for t in range(len(F)):
        a=S[F[t,0]];b=S[F[t,1]];c=S[F[t,2]]; d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if d==0: continue
        x0=max(0,int(np.floor(min(a[0],b[0],c[0]))));x1=min(W-1,int(np.ceil(max(a[0],b[0],c[0]))));y0=max(0,int(np.floor(min(a[1],b[1],c[1]))));y1=min(H-1,int(np.ceil(max(a[1],b[1],c[1]))))
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px=x+.5;py=y+.5; w1=((px-a[0])*(c[1]-a[1])-(py-a[1])*(c[0]-a[0]))/d; w2=((b[0]-a[0])*(py-a[1])-(b[1]-a[1])*(px-a[0]))/d
                if w1<0 or w2<0 or w1+w2>1: continue
                z=a[2]+w1*(b[2]-a[2])+w2*(c[2]-a[2])
                if z>Z[y,x]: Z[y,x]=z; I[y,x]=t
def basis(h,phi):
    h,p=np.radians(h),np.radians(phi); R=np.array([np.cos(h),-np.sin(h),0]); f=np.array([np.sin(h),np.cos(h),0]); U=f*np.sin(p)+np.array([0,0,np.cos(p)]); D=np.cross(R,U); return np.array([R,U,D])   # D = towards camera
SUN=np.array([np.sin(np.radians(232))*np.cos(np.radians(42)),np.cos(np.radians(232))*np.cos(np.radians(42)),np.sin(np.radians(42))])
def render(v,f,c,m,h=12,phi=55,W=600,Hh=600,ve=1.,ss=3,box=None,ground=True,bg=(222,226,222),fit=None):
    v=np.array(v,float); v[:,2]*=ve; f=np.asarray(f,np.int64); c=np.asarray(c,float)
    if ground:
        lo,hi=v.min(0),v.max(0); e=(hi-lo).max()*.6; n=len(v); v=np.vstack([v,[[lo[0]-e,lo[1]-e,-.05],[hi[0]+e,lo[1]-e,-.05],[hi[0]+e,hi[1]+e,-.05],[lo[0]-e,hi[1]+e,-.05]]]); f=np.vstack([f,[[n,n+1,n+2],[n,n+2,n+3]]]); c=np.vstack([c,[bg,bg]]); m=np.r_[m,[0,0]]
    B=basis(h,phi); P=v@B.T; Q=P[:len(P)-4] if ground else P
    if box is None: lo,hi=Q[:,:2].min(0),Q[:,:2].max(0); pad=(hi-lo).max()*.04; lo=lo-pad;hi=hi+pad
    else: lo,hi=box
    w,hh=W*ss,Hh*ss; k=min(w/(hi[0]-lo[0]),hh/(hi[1]-lo[1])); mid=(lo+hi)/2
    S=np.c_[(P[:,0]-mid[0])*k+w/2,hh/2-(P[:,1]-mid[1])*k,P[:,2]]; Z=np.full((hh,w),-1e18);I=np.full((hh,w),-1,np.int64); rast(S,f,Z,I)
    N=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
    # shadow map
    Bs=np.array([[SUN[1],-SUN[0],0]/np.hypot(SUN[0],SUN[1]),[0,0,0],SUN]); Bs[1]=np.cross(Bs[2],Bs[0]); L=v@Bs.T; q=L[:len(L)-4] if ground else L; l0,l1=q[:,:2].min(0),q[:,:2].max(0); ks=900/max(l1-l0); T=np.c_[(L[:,:2]-l0)*ks,L[:,2]]; Zs=np.full((902,902),-1e18);Is=np.full((902,902),-1,np.int64); rast(T,f,Zs,Is)
    ok=I>=0; yy,xx=np.nonzero(ok); t=I[ok]; X=np.c_[(xx+.5-w/2)/k+mid[0],(hh/2-yy-.5)/k+mid[1],Z[ok]]@B; l=X@Bs.T; sx=((l[:,0]-l0[0])*ks).astype(int);sy=((l[:,1]-l0[1])*ks).astype(int); ins=(sx>=0)&(sy>=0)&(sx<902)&(sy<902); sh=np.ones(len(t)); eps=2.5/ks+.05; zz=np.where(ins,Zs[np.clip(sy,0,901),np.clip(sx,0,901)],-1e18); sh[zz>l[:,2]+eps]=0
    n=N[t]; nl=np.clip(n@SUN,0,1)*sh; amb=.42+.22*n[:,2]; lum=(amb[:,None]*np.array([.93,.98,1.08])+nl[:,None]*np.array([1.0,.95,.84])*.72); col=(c[t]/255)**2.2*lum
    g=m[t]==1; R=2*n*(n@B[2])[:,None]-B[2]; sk=np.clip(R[:,2]*.5+.5,0,1); col[g]=col[g]*.78+(.10*sk[g]**2)[:,None]*np.array([.8,.95,1.15]); col[g]+=(.5*np.clip(R[g]@SUN,0,1)**40*sh[g])[:,None]; li=m[t]==3; col[li]=(c[t][li]/255)**2.2*1.1
    im=np.full((hh,w,3),.8); im[ok]=col; im=im.reshape(Hh,ss,W,ss,3).mean((1,3)); return Image.fromarray((np.clip(im,0,1)**(1/2.2)*255).astype('u1'))
def bad(v,f):
    """share of triangles seen from behind in the first hit (= wrongly oriented) for the map view"""
    v=np.asarray(v,float); B=basis(12,55);P=v@B.T; lo,hi=P[:,:2].min(0),P[:,:2].max(0);k=700/max(hi-lo); S=np.c_[(P[:,:2]-lo)*k,P[:,2]];Z=np.full((702,702),-1e18);I=np.full((702,702),-1,np.int64); rast(S,np.asarray(f,np.int64),Z,I); t=I[I>=0]; N=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); return float(((N@B[2])[t]<-1e-9).mean())
def font(s):
    for p in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc","/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try: return ImageFont.truetype(p,s)
        except OSError: pass
    return ImageFont.load_default()
def _ss(W): return 2 if W<400 else 3
def sheet(items,out,cols=4,W=460,H=460,views=((12,55),(None,18))):
    """items [(title,(v,f,c,m),second heading)]"""
    n=len(items); cw=len(views)*W; cc=max(1,cols//len(views)); rows=-(-n//cc); im=Image.new('RGB',(cw*cc,rows*(H+18)),'white'); d=ImageDraw.Draw(im)
    for i,(t,a,h2) in enumerate(items):
        x,y=(i%cc)*cw,(i//cc)*(H+18)
        for j,(h,p) in enumerate(views): im.paste(render(*a,h=h2 if h is None else h,phi=p,W=W,Hh=H,ss=_ss(W)),(x+j*W,y+18))
        d.text((x+4,y+2),t,fill='black',font=font(13))
    im.save(out)
