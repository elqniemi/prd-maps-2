"""roof_dark.py: copy of the Bank of China tower in Macau for the perspective views (data/derived/views_models/mo_bank_of_china.npz); the map keeps its model.
In the map model the light of the crown also covers the inner sides of the parapet and the plant boxes on the roof, which from above looks like a lit roof. Here only the outer walls are lit."""
import os,numpy as np
A=os.path.abspath(os.path.dirname(__file__)+'/../..')+'/'
def main(s='mo_bank_of_china',z0=159.5):
    z=dict(np.load(A+'data/models/'+s+'.npz')); t=z['v'][z['f']].astype(float); n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]; c=t.mean(1); e=z['e'].copy()
    # a wall above the roof level from whose front, 0.2 m out, more than one wall of the model lies ahead at an odd count is on the inside; roof boxes have the outer parapet ahead as well
    top=np.nonzero((c[:,2]>z0)&(abs(n[:,2])<.3)&(e.max(1)>0))[0]; W=t[(abs(n[:,2])<.3)&(t[:,:,2].max(1)>164)]; off=[]
    for i in top:
        p=c[i]+n[i]*.2; p[2]=163.; d=n[i]+np.array([.013,.007,0]); a,b=W[:,1]-W[:,0],W[:,2]-W[:,0]; h=np.cross(d,b); D=(a*h).sum(1); D=np.where(abs(D)<1e-9,1e-9,D); q=p-W[:,0]; u=(q*h).sum(1)/D; g=np.cross(q,a); v=g@d/D; l=(b*g).sum(1)/D
        if ((u>=0)&(v>=0)&(u+v<=1)&(l>.05)).sum()>=2: off.append(i)
    e[off]=0; z['e']=e; o=A+'data/derived/views_models/'+s+'.npz'; np.savez_compressed(o+'.tmp.npz',**z); os.replace(o+'.tmp.npz',o); print(s,'faces above the roof',len(top),'now dark',len(off),off[:3],off[-3:])
if __name__=='__main__': main()
