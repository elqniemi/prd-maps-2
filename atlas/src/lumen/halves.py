"""halves.py: one flat wall of an official mesh is one surface. The class (glass front, wall with windows, plain) comes per triangle from the picture of the wall, so a wall cut along its diagonal could be
glass on one side and wall on the other. same() gives each vertical triangle with an oblique longest side the class of the wall with windows on the other side of that side, if that part is not much smaller."""
import numpy as np,shapely
def same(t,m,cl,q):
    """t triangles, m class, cl colour; q = indices that are looked at. Changes copies, returns m, cl, number"""
    m=np.asarray(m).copy(); cl=np.asarray(cl).copy(); w=t[q].astype(float); c=np.cross(w[:,1]-w[:,0],w[:,2]-w[:,0]); ar=np.linalg.norm(c,axis=1); n=c/np.maximum(ar,1e-9)[:,None]; k=(np.abs(n[:,2])<.1)&(ar>.4); q,w,ar,n=q[k],w[k],ar[k],n[k]; tot=0
    if not len(q): return m,cl,0
    l=np.stack([np.linalg.norm(w[:,(i+1)%3]-w[:,i],axis=1) for i in range(3)],1); i=l.argmax(1); r=np.arange(len(q)); a,b,o=w[r,i],w[r,(i+1)%3],w[r,(i+2)%3]; e=b-a; sl=np.abs(e[:,2])/np.maximum(l.max(1),1e-9)
    T=shapely.STRtree(shapely.box(w[...,0].min(1)-.05,w[...,1].min(1)-.05,w[...,0].max(1)+.05,w[...,1].max(1)+.05)); ob=np.nonzero((sl>.12)&(sl<.985))[0]
    u=e/np.maximum(l.max(1),1e-9)[:,None]; out=-(o-a-((o-a)*u).sum(1,keepdims=True)*u); out/=np.maximum(np.linalg.norm(out,axis=1),1e-9)[:,None]
    for it in range(3):
        s=ob[m[q[ob]]!=6]
        if not len(s): break
        V=[]
        for f in(.3,.5,.7):
            p=a[s]+e[s]*f+out[s]*.12; x,y=T.query(shapely.points(p[:,0],p[:,1]),predicate='intersects'); g=(y!=s[x])&(np.abs((n[y]*n[s[x]]).sum(1))>.995)&(m[q[y]]==6)&(np.abs(((p[x]-w[y,0])*n[y]).sum(1))<.12); x,y=x[g],y[g]
            d=p[x]-w[y,0]; e1,e2=w[y,1]-w[y,0],w[y,2]-w[y,0]; d11,d12,d22=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1); h1,h2=(d*e1).sum(1),(d*e2).sum(1); D=np.maximum(d11*d22-d12*d12,1e-12); A=(d22*h1-d12*h2)/D; B=(d11*h2-d12*h1)/D; g=(A>-.01)&(B>-.01)&(A+B<1.01); z=np.full(len(s),-1); z[x[g]]=y[g]; V.append(z)
        V=np.stack(V,1); hit=(V>=0).sum(1); y=V.max(1); ar_=np.where(V>=0,ar[np.maximum(V,0)],0).max(1); g=(hit>=2)&(ar_>.25*ar[s])
        if not g.any(): break
        m[q[s[g]]]=6; cl[q[s[g]]]=cl[q[y[g]]]; tot+=int(g.sum())
    return m,cl,tot
