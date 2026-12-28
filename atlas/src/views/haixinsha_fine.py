"""haixinsha_fine.py: Haixinsha grandstand with sails in a finer division for the perspective views (data/derived/views_models/gz_haixinsha.npz).
Same shape as the map model (src/landmarks_gz/m_02_civic.py); only the facets of the four sails are smaller. Everything else is copied."""
import os,numpy as np
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/data/'; COL=np.array([238,241,241])
if __name__=='__main__':
    d=np.load(A+'models/gz_haixinsha.npz'); v,f,c,m,e=(d[k] for k in 'vfcme'); s=np.abs(c.astype(int)-COL).max(1)<2; t=v[f]; H=72.; nv=len(v); V=[v]; F=[f[~s]]; n=0
    y=t[s][:,:,1].mean(1); g=[np.nonzero((y>=a)&(y<b))[0] for a,b in((-999,-40),(-40,-13.7),(-13.7,14),(14,999))]     # the four sails from south to north; print('sails',len(g))
    for k,i in enumerate(g):
        q=t[s][i].reshape(-1,3); x0=q[:,0].max(); lo=q[q[:,2]>q[:,2].max()-.1]; sd=1 if k<2 else -1; p1=(q[:,1].min()-1 if sd>0 else q[:,1].max()+1)
        z=np.linspace(6,H-3,121); w=20*np.sin(np.pi*np.clip((z-6)/(H-3)*.72+.28,0,1))**.8; u=np.linspace(0,1,33)
        S=np.stack([np.broadcast_to(x0-3*np.sin(np.pi*u),(121,33)),p1+sd*(1+w[:,None]*u),np.broadcast_to(z[:,None],(121,33))],-1)
        for off in(0,-.12):
            a=np.arange(121*33).reshape(121,33)+nv; V.append((S+[off,0,0]).reshape(-1,3)); nv+=121*33; A_,B,C,D=a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]; F+=[np.stack([A_,B,C],-1).reshape(-1,3),np.stack([A_,C,D],-1).reshape(-1,3)]
        print(k,'old box',q.min(0).round(1),q.max(0).round(1),'new',S.min((0,1)).round(1),S.max((0,1)).round(1))
    F=np.concatenate(F); n=len(F)-(~s).sum(); ei=e[s].max(0)
    p=A+'derived/views_models/gz_haixinsha.npz'; np.savez_compressed(p+'.tmp.npz',v=np.concatenate(V).astype('f4'),f=F.astype('u4'),c=np.r_[c[~s],np.tile(COL.astype('u1'),(n,1))],m=np.r_[m[~s],np.zeros(n,m.dtype)],e=np.r_[e[~s],np.tile(ei,(n,1))]); os.replace(p+'.tmp.npz',p); print(len(F),'faces')
