"""luohu_port_roof.py: finer copy of the Luohu Port building for the perspective views (data/derived/views_models/sz_luohu_port.npz); the map keeps its model.
The red roofs (mapped as tiled pyramid roofs) get rows of cover tiles down the slope, hip and ridge caps and a border at the eave. Spacing 1.2 m, height 0.16 m and the small differences of tone are by rule (q 3)."""
import os,numpy as np,shapely
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/'; S='sz_luohu_port.npz'; RED=np.array([185,88,58.])
def main():
    z=np.load(A+'data/models/'+S); f,c,m,e=z['f'],z['c'].astype(float),z['m'],z['e'].astype('f4'); t=z['v'][f].astype(float); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); n/=np.maximum(a,1e-9)[:,None]; rng=np.random.default_rng(3)
    k=(np.abs(c-RED).max(1)<3)&(n[:,2]>.3)&(n[:,2]<.999); T=[t.copy()]; C=[c.copy()]; M=[m]; E=[e]; C[0][k]=RED*.80; em=e[k].mean(0); nr=0
    def put(q,col): T.append(np.array(q)); C.append(np.tile(np.clip(col,0,255),(len(q),1))); M.append(np.zeros(len(q),m.dtype)); E.append(np.tile(em,(len(q),1)))
    def roll(p,q,no,h,w,col): # three-sided cover from p to q on a face with normal no
        d=(q-p)/np.linalg.norm(q-p); s=np.cross(no,d); a0,a1,b0,b1=p-s*w,q-s*w,p+s*w,q+s*w; u0,u1,v0,v1=a0+s*w*.55+no*h,a1+s*w*.55+no*h,b0-s*w*.55+no*h,b1-s*w*.55+no*h; Q=[]
        for x in((a0,u0,u1,a1),(u0,v0,v1,u1),(v0,b0,b1,v1),(a1,u1,v1,b1),(b0,v0,u0,a0)): x=np.array(x); y=x[[0,1,2]],x[[0,2,3]]; Q+=[np.array(y_)[::-1] for y_ in y]
        put(Q,col)
    pl=np.round(np.c_[n[k],(n[k]*t[k][:,0]).sum(1)],2); u,iv=np.unique(pl,axis=0,return_inverse=True); iv=iv.ravel(); tk=t[k]
    for i in range(len(u)):
        no=n[k][iv==i].mean(0); no/=np.linalg.norm(no); ex=np.array([-no[1],no[0],0]); ex/=np.linalg.norm(ex); ey=np.cross(no,ex); o=tk[iv==i][0,0]; P=shapely.unary_union([shapely.Polygon(np.c_[(q-o)@ex,(q-o)@ey]).buffer(.01) for q in tk[iv==i]]); W=lambda x,y,o=o,ex=ex,ey=ey: o+ex*x+ey*y; x0,y0,x1,y1=P.bounds; no=no if no[2]>0 else -no
        for x in np.arange(x0+.6,x1,1.2):
            g=P.intersection(shapely.LineString([(x,y0-1),(x,y1+1)]))
            for q in getattr(g,'geoms',[g]):
                if q.is_empty or q.length<.6: continue
                ys=np.arange(q.bounds[1],q.bounds[3],4.); ys=np.r_[ys,q.bounds[3]]
                for b0,b1 in zip(ys[:-1],ys[1:]):
                    if b1-b0>.05: roll(W(x,b0),W(x,b1),no,.16,.22,RED*rng.uniform(.90,1.06)); nr+=1
        v=np.array(P.simplify(.1).exterior.coords)
        for p,q in zip(v[:-1],v[1:]):
            if np.hypot(*(q-p))>1: roll(W(*p),W(*q),no,.30,.38,RED*.92)
    T=np.concatenate(T).astype('f4'); v,iv=np.unique(T.reshape(-1,3),axis=0,return_inverse=True); o=A+'data/derived/views_models/'+S; np.savez_compressed(o+'.tmp.npz',v=v,f=iv.ravel().reshape(-1,3).astype('i4'),c=np.concatenate(C).round().astype('u1'),m=np.concatenate(M),e=np.concatenate(E).astype(z['e'].dtype)); os.replace(o+'.tmp.npz',o); print('faces',len(u),'cover rows',nr,'triangles',len(T))
if __name__=='__main__': main()
