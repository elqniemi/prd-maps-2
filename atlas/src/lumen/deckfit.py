"""deckfit.py: vehicles and lamp posts on bridges stand on the deck of the bridge model. The mapped lanes lie up to 1.6 m beside the carriageway of the model and are
wider than it; here the model is cut across the road at every point, the carriageway between railings and edges is found and the point is moved into it."""
import numpy as np
class Deck:
    def __init__(s,T): s.t=np.concatenate(T) if len(T) else np.zeros((0,3,3)); s.c=s.t.mean(1)[:,:2] if len(s.t) else np.zeros((0,2)); s.r=np.linalg.norm(s.t[...,:2]-s.c[:,None],axis=2).max(1) if len(s.t) else np.zeros(0)
    def lanes(s,x,y,z,hx,hy,half=12.):
        """intervals [from, to, height] of level deck across the direction (hx,hy), offsets to the left of it"""
        d=s.c-(x,y); k=np.nonzero(np.abs(d@(hx,hy))<s.r+.01)[0]; k=k[np.abs(d[k]@(-hy,hx))<half+s.r[k]]
        if not len(k): return []
        t=s.t[k]; q=t[...,:2]-(x,y); a=q@(hx,hy)+1.37e-5; l=q@(-hy,hx); P=[]
        for i in range(3):
            j=(i+1)%3; m=(a[:,i]<0)!=(a[:,j]<0); f=np.where(m,a[:,i]/np.where(m,a[:,i]-a[:,j],1),0); P.append((m,l[:,i]+f*(l[:,j]-l[:,i]),t[:,i,2]+f*(t[:,j,2]-t[:,i,2])))
        S=[]
        for i,j in((0,1),(1,2),(2,0)): m=P[i][0]&P[j][0]; S.append(np.c_[P[i][1][m],P[i][2][m],P[j][1][m],P[j][2][m]])
        S=np.concatenate(S); dl,dz=np.abs(S[:,2]-S[:,0]),np.abs(S[:,3]-S[:,1]); zm=(S[:,1]+S[:,3])/2; lv=(dz<.12*dl+.02)&(dl>.03)&(np.abs(zm-z)<2.2)
        if not lv.any(): return []
        g=S[lv]; lo,hi=np.minimum(g[:,0],g[:,2]),np.maximum(g[:,0],g[:,2]); zg=zm[lv]; o=np.argsort(lo); R=[]
        for i in o: # merged where they touch at the same height; the upper surface wins
            if R and lo[i]<R[-1][1]+.25 and abs(zg[i]-R[-1][2])<.35: R[-1][1]=max(R[-1][1],hi[i])
            else: R.append([lo[i],hi[i],zg[i]])
        out=[]
        for a_,b_,z_ in R:
            w=(dz>.35)&(np.minimum(S[:,1],S[:,3])<z_+1.)&(np.maximum(S[:,1],S[:,3])>z_+.35); c=np.sort((S[w,0]+S[w,2])/2); c=c[(c>a_-.1)&(c<b_+.1)]; e=np.r_[a_,c,b_]; out+=[(e[i],e[i+1],z_) for i in range(len(e)-1) if e[i+1]-e[i]>2.4]
        return out
    def fit(s,x,y,z,hx,hy,mar,wide=0.):
        """nearest place on the deck at least mar from its edge: x, y, height; None where the model has no deck"""
        b=None
        for lo,hi,zd in s.lanes(x,y,z,hx,hy):
            if hi-lo<max(2*mar,wide): continue
            o=min(max(0.,lo+mar),hi-mar)
            if b is None or abs(o)<abs(b[0]): b=(o,zd)
        return None if b is None else (x-hy*b[0],y+hx*b[0],b[1])
