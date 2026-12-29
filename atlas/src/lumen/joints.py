"""joints.py: near houses of the official model whose flat walls are cut into strips. Between the strips stand slivers one or two centimetres wide and several storeys high, and between two sheets of storeys lies a band
of small faces 0.25 m high; both had their own plain surface and showed as cords and small plates before the windows. close() joins the two corners at the short edge of each sliver, for every face that uses them (the wall moves
by the width of the sliver, a few centimetres), takes the empty sliver away and gives the faces of the band the surface of the wall in the same plane. Only where a view asks for it: key "joint": [[lon, lat, radius], …]."""
import numpy as np
from scipy.spatial import cKDTree
WID=.06
def close(T,I,c,r,plain):
    """T (n,3,3) and I (n) are changed in place; plain(i) = True where a material is a wall without windows. Returns slivers closed, corners moved, faces of bands set"""
    n=len(T); m=np.concatenate([k+np.nonzero(np.hypot(*(np.asarray(T[k:k+2000000,:,:2]).mean(1)-c).T)<r)[0] for k in range(0,n,2000000)]); m=m[I[m]>>28==6]
    if not len(m): return 0,0,0
    t=np.asarray(T[m],float); e=np.linalg.norm(t-np.roll(t,-1,1),axis=2); h=np.ptp(t[:,:,2],axis=1); s=np.nonzero((e.min(1)<WID)&(h>3))[0]; key=lambda v: [tuple(q) for q in np.round(v*1000).astype(int).tolist()]
    to={}
    def root(a):
        while a in to: a=to[a]
        return a
    pos={}
    for j in s:
        i=int(e[j].argmin()); a,b=t[j][i],t[j][(i+1)%3]; ka,kb=key(np.array([a,b])); pos.setdefault(ka,a); pos.setdefault(kb,b); ra,rb=root(ka),root(kb)
        if ra!=rb and np.linalg.norm(pos[ra]-pos[rb])<WID: to[ra]=rb
    moved=0
    if to:
        near=np.concatenate([k+np.nonzero(np.hypot(*(np.asarray(T[k:k+2000000,:,:2]).mean(1)-c).T)<r+8)[0] for k in range(0,n,2000000)]); near=near[np.isin(I[near]>>28,(0,6))]; q=np.asarray(T[near]); K=key(q.reshape(-1,3).astype(float)); w=[i for i,k in enumerate(K) if k in to]; f=q.reshape(-1,3)
        for i in w: f[i]=pos[root(K[i])]
        moved=len(w); u=np.unique(np.array(w,int)//3); T[near[u]]=f.reshape(-1,3,3)[u]
    t=np.asarray(T[m],float); g=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(g,axis=1); gone=a<1e-6; z=np.array([c[0],c[1],-400.],'f4'); T[m[gone]]=z+np.array([[0,0,0],[.01,0,0],[0,.01,0]],'f4')
    g/=np.maximum(a,1e-9)[:,None]; h=np.ptp(t[:,:,2],axis=1); L=np.linalg.norm(t-np.roll(t,1,1),axis=2).max(1); P=np.array([bool(plain(i)) for i in I[m]&0xfffffff]); up=np.abs(g[:,2])<.3
    src=np.nonzero(~gone&~P&up&(h>3)&(a/np.maximum(L,1e-9)>.08))[0]; tgt=np.nonzero(~gone&up&(h<.5)&(L<3.2))[0]; nb=0
    if len(src) and len(tgt):
        tr=cKDTree(t[src].reshape(-1,3))
        for j in tgt:
            o=np.unique(np.concatenate([tr.query_ball_point(v,.05) for v in t[j]]).astype(int)//3); 
            if not len(o): o=np.unique(np.asarray(tr.query_ball_point(t[j].mean(0),3.5),int)//3)
            if not len(o): continue
            o=src[o]; d=np.abs(((t[j].mean(0)-t[o][:,0])*g[o]).sum(1)); o=o[d<.08]; 
            if not len(o): continue
            o=o[t[o][:,:,2].min(1)>=t[j][:,2].min()] if (t[o][:,:,2].min(1)>=t[j][:,2].min()).any() else o; b=o[np.argmax(g[o]@g[j])]
            if g[b]@g[j]>.95: I[m[j]]=I[m[b]]; nb+=1
    return int(gone.sum()),moved,nb
