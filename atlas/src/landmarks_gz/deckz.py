"""deck height / alignment taken from the ground layer (data/derived/ln_*), so that bridge models meet the road ribbons"""
import numpy as np, functools
D='/home/user/prd-atlas/data/derived/'
@functools.lru_cache(1)
def L():
    it=np.load(D+'ln_items.npy',mmap_mode='r'); v=np.load(D+'ln_verts.npy',mmap_mode='r'); it=np.array(it); return it[(it['flags']&1)>0],v
def near(x,y,r=60,az=None):
    """[(dist, z, cls, width, azimuth)] of bridge lines passing within r of (x,y) (PRDTM)"""
    it,v=L(); o=[]
    if not hasattr(near,'bb'): i0=it['v0'].astype(int); near.a=np.array(v[i0][:,:2]); near.b=np.array(v[i0+it['nv'].astype(int)-1][:,:2])
    k=np.nonzero((np.minimum(near.a,near.b)<[x+900,y+900]).all(1)&(np.maximum(near.a,near.b)>[x-900,y-900]).all(1))[0]
    for i in k:
        p=np.array(v[int(it['v0'][i]):int(it['v0'][i])+int(it['nv'][i])],float)
        if len(p)<2: continue
        a,b=p[:-1],p[1:]; d=b-a; l=(d[:,:2]**2).sum(1)+1e-9; t=np.clip(((np.array([x,y])-a[:,:2])*d[:,:2]).sum(1)/l,0,1); q=a+d*t[:,None]; e=np.hypot(q[:,0]-x,q[:,1]-y); j=e.argmin()
        if e[j]<r: o.append((round(float(e[j]),1),round(float(q[j,2]),1),int(it['cls'][i]),round(float(it['width'][i]),1),round(float(np.degrees(np.arctan2(d[j,1],d[j,0])))%180,1),q[j,:2].copy()))
    return sorted(o,key=lambda t:t[0])
def axis(x,y,r=60,roads=(1,2,3,4,5,6,20,21,22,23),dz=4):
    """centre point, azimuth, z, half width of the bridge deck nearest to x,y (all parallel carriageways)"""
    n=[t for t in near(x,y,r) if t[3]>=3 and t[2] in roads]; az=n[0][4]; n=[t for t in n if abs((t[4]-az+90)%180-90)<6 and abs(t[1]-n[0][1])<dz]
    a=np.radians(az); nn=np.array([-np.sin(a),np.cos(a)]); s=[((t[5]-[x,y])@nn,t[3]/2) for t in n]; lo=min(q-w for q,w in s); hi=max(q+w for q,w in s); return np.array([x,y])+nn*(lo+hi)/2,az,n[0][1],(hi-lo)/2
def profile(o,az,z0,hw,roads=(1,2,3,4,5,6,20,21,22,23),ext=1700,step=10.,dz=3.,L0=0):
    """deck along the axis through o (PRDTM) with azimuth az: stations u, height z (mean of the parallel carriageways), sideways offset c of the deck centre, half width; followed outward from the middle"""
    it,V=L(); a=np.radians(az); d=np.array([np.cos(a),np.sin(a)]); n=np.array([-d[1],d[0]]); k=np.nonzero(np.isin(it['cls'],roads)&(it['x0']<o[0]+ext)&(it['x1']>o[0]-ext)&(it['y0']<o[1]+ext)&(it['y1']>o[1]-ext)&(it['width']>=3))[0]; S=[]
    for i in k:
        p=np.array(V[int(it['v0'][i]):int(it['v0'][i])+int(it['nv'][i])],float); p=p[np.isfinite(p[:,2])]
        if len(p)>1: q=np.c_[(p[:,:2]-o)@d,(p[:,:2]-o)@n,p[:,2]]; S.append(np.c_[q[:-1],q[1:],np.full(len(q)-1,it['width'][i]/2)])
    S=np.concatenate(S); e=np.abs(S[:,3]-S[:,0]); S=S[(e>1e-3)&(np.abs(S[:,4]-S[:,1])<.35*e)]; f=S[:,0]>S[:,3]; S[f]=S[f][:,[3,4,5,0,1,2,6]]; U=np.arange(-ext,ext+1,step); Z=np.full(len(U),np.nan); C=Z.copy(); W=Z.copy(); m=len(U)//2
    for sg in (1,-1):
        z,c,sl,miss=z0,0.,0.,0
        for j in (range(m,len(U)) if sg>0 else range(m,-1,-1)):
            u=U[j]; h=S[(S[:,0]<=u)&(S[:,3]>=u)]
            if len(h):
                t=(u-h[:,0])/(h[:,3]-h[:,0]); v=h[:,1]+t*(h[:,4]-h[:,1]); y=h[:,2]+t*(h[:,5]-h[:,2]); g=(np.abs(v-c)+h[:,6]<hw+3.5)&(np.abs(y-z-sl)<dz)
                if g.any():
                    lo,hi=(v-h[:,6])[g].min(),(v+h[:,6])[g].max(); zn=y[g].mean(); full=(hi-lo)>1.5*hw; c=(lo+hi)/2 if full else c; sl=.5*sl+.5*(zn-z) if j!=m else 0.; z=zn; Z[j],C[j],W[j]=z,c,(hi-lo)/2 if full else np.nan; miss=0; continue
            miss+=1
            if miss>6: break
    g=np.isfinite(Z); s=lambda q,w:np.convolve(np.pad(q,w,'edge'),np.ones(2*w+1)/(2*w+1),'valid'); return U,s(np.interp(U,U[g],Z[g]),1),s(np.interp(U,U[g],C[g]),4),(U[g].min(),U[g].max())
if __name__=='__main__':
    import sys; sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy
    for a in sys.argv[1:]:
        n,lon,lat,dx,dy=(a.split(',')+['0','0'])[:5]; x,y=ll2xy(float(lon),float(lat)); print(n,near(float(x)+float(dx),float(y)+float(dy))[:5])
