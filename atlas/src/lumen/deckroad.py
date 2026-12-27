"""deckroad.py: roads on bridges that have their own model. The mainland and Macau models have a plain deck without a carriageway; here every mapped road on it is laid on
the deck as the map renderer does: asphalt of the mapped width, moved between the railings of the model, with kerbs and lane lines. Width and place from OpenStreetMap,
height from the model; lane count (3.4 m), kerbs and paint are rule."""
import numpy as np
from scipy.ndimage import median_filter
def draw(runs,deck,paint=True):
    """runs: [points (n,3), width, class, one way]; returns triangles of asphalt, kerbs and lines"""
    A,K,W=[],[],[]
    def strip(a,b,out): out+=[np.stack([a[:-1],b[:-1],b[1:]],1),np.stack([a[:-1],b[1:],a[1:]],1)]
    for p,wd,c,one in runs:
        d=np.gradient(p[:,:2],axis=0); d/=np.maximum(np.hypot(*d.T),1e-6)[:,None]; h=max(wd,3.)/2; E=np.full((len(p),3),np.nan)
        for i in range(len(p)):
            r=[q for q in deck.lanes(*p[i],*d[i],half=h+9.) if q[1]-q[0]>3.2]
            if not r: continue
            lo,hi,z=min(r,key=lambda q:(max(q[0],-q[1],0.),-(q[1]-q[0]))); a,b=lo+.45,hi-.45
            if b-a<2.6 or max(lo,-hi)>5.: continue
            w=min(2*h,b-a); m=min(max(0.,a+w/2),b-w/2); E[i]=(m-w/2,m+w/2,z)
        ok=np.isfinite(E[:,0]); q=np.nonzero(ok)[0]
        for g in np.split(q,np.nonzero(np.diff(q)>1)[0]+1) if len(q) else ():
            if len(g)<2: continue
            n=np.c_[-d[g,1],d[g,0]]; e=E[g]
            if len(g)>4: e[:,:2]=median_filter(e[:,:2],(5,1),mode='nearest')
            at=lambda o,dz: np.c_[p[g,:2]+n*np.asarray(o)[:,None],e[:,2]+dz]
            strip(at(e[:,1],.045),at(e[:,0],.045),A)
            for o,s in((e[:,0],-1),(e[:,1],1)):
                i_,o_=o,o+s*.28; x,y=(at(o_,.2),at(i_,.2)) if s>0 else (at(i_,.2),at(o_,.2)); strip(x,y,K); strip(at(i_,.2),at(i_,.03),K) if s>0 else strip(at(i_,.03),at(i_,.2),K)
            if not paint: continue
            s=np.r_[0,np.cumsum(np.hypot(*np.diff(p[g,:2],axis=0).T))]; w=e[:,1]-e[:,0]; nl=max(1,int(round(float(np.median(w))/3.4)))
            for f,da in [(None,0),(None,1)]+[(k/nl,2) for k in range(1,nl)]:
                o=e[:,0]+.3 if da==0 else e[:,1]-.3 if da==1 else e[:,0]+w*f
                if da<2 or (not one and nl%2==0 and abs(f-.5)<.01): g0,g1=s[:-1],s[1:]
                else: g0=np.arange(3,s[-1]-3,9. if c>2 else 12.); g1=np.minimum(g0+(3. if c>2 else 5.),s[-1])
                if not len(g0): continue
                f_=lambda x: (np.stack([np.interp(x,s,v) for v in at(o,.07).T],1),np.c_[np.stack([np.interp(x,s,v) for v in n.T],1),np.zeros(len(x))]*.07)
                (P0,N0),(P1,N1)=f_(g0),f_(g1); W+=[np.stack([P0+N0,P0-N0,P1-N1],1),np.stack([P0+N0,P1-N1,P1+N1],1)]
    j=lambda l: np.concatenate(l) if l else np.zeros((0,3,3))
    return j(A),j(K),j(W)
