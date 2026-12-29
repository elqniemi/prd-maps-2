"""tiledeck.py: road viaducts of the official models (view tiles, src/views/view_tiles.py). Where such a model carries a mapped road, the generic deck, parapets and piers of that road are
left out and carriageway, lane lines, lamps and vehicles go onto the model, as on the bridges with their own model (deckroad.py, deckfit.py). Heights: Lands Department model; tolerance 2.5 m."""
import numpy as np,shapely
TOP,SIDE=(128,129,129),(176,178,174)     # colours of deck tops and of all other faces of road structures in the tiles (src/landmarks_hk/tiles.py)
class Decks:
    def __init__(s): s.t=[]; s.u=[]
    def add(s,t,c):
        """takes the road structures of one tile; returns the mask of the deck tops (they get the colour of asphalt)"""
        a,b=(c==TOP).all(1),(c==SIDE).all(1)
        if a.any():
            n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); L=np.linalg.norm(n,axis=1); up=a&(n[:,2]>.9*L)&(L>.02)
            s.t.append(t[up|((a|b)&(np.abs(n[:,2])<.4*L))]); s.u.append(t[up])     # without undersides: they are level too and would be taken for a carriageway
        return a
    def ready(s):
        if not s.u: return False
        s.T=np.concatenate(s.t); u=np.concatenate(s.u); n=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]); s.p=(u[:,0],n); s.tree=shapely.STRtree(shapely.polygons(u[:,:,:2])); return True
    def top(s,x,y,z,tol=2.5):
        """height of the deck top nearest to z at every point, NaN where there is none within tol"""
        x,y,z=(np.atleast_1d(np.asarray(v,float)) for v in(x,y,z)); o=np.full(len(x),np.nan); i,j=s.tree.query(shapely.points(x,y),predicate='intersects')
        if len(i): q,n=s.p[0][j],s.p[1][j]; h=q[:,2]-((x[i]-q[:,0])*n[:,0]+(y[i]-q[:,1])*n[:,1])/n[:,2]; d=np.abs(h-z[i]); k=np.argsort(-d,kind='stable'); o[i[k]]=np.where(d[k]<tol,h[k],np.nan)
        return o
    def lines(s,runs):
        """lane and edge lines of the mapped roads on the deck: [points (n,3), width, class, one way]; the road keeps its mapped width and place, height from the model. No kerbs and no
        own asphalt, the model has its parapets and surface. Edge lines end where another road joins."""
        R=[]
        for p,w,c,one in runs:
            l=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]; g=np.unique(np.r_[np.arange(0,l[-1],4.),l[-1]]); p=np.stack([np.interp(g,l,p[:,k]) for k in(0,1,2)],1)
            if len(p)<3: continue
            d=np.gradient(p[:,:2],axis=0); d/=np.maximum(np.hypot(*d.T),1e-6)[:,None]; n=np.c_[-d[:,1],d[:,0]]; h=max(w,3.)/2; R.append((p,n,g,h,c,one,shapely.make_valid(shapely.Polygon(np.r_[p[:,:2]+n*(h-.6),(p[:,:2]-n*(h-.6))[::-1]]))))
        T=shapely.STRtree([r[6] for r in R]) if R else None; W=[]
        for i,(p,n,g,h,c,one,_) in enumerate(R):
            nl=max(1,int(round(2*h/3.4)))
            for o,da in [(h-.3,0),(.3-h,0)]+[((k/nl*2-1)*h,1) for k in range(1,nl)]:
                if da==0 or (not one and nl%2==0 and abs(o)<.05): a,b=g[:-1],g[1:]
                else: a=np.arange(3,g[-1]-3,9. if c>2 else 12.); b=np.minimum(a+(3. if c>2 else 5.),g[-1])
                if not len(a): continue
                f=lambda x: tuple(np.stack([np.interp(x,g,v) for v in q.T],1) for q in(p,n))
                (P0,N0),(P1,N1)=f(a),f(b); A,B=P0[:,:2]+N0*o,P1[:,:2]+N1*o; za,zb,zm=s.top(*A.T,P0[:,2]),s.top(*B.T,P1[:,2]),s.top(*((A+B)/2).T,(P0[:,2]+P1[:,2])/2); k=np.isfinite(za+zb+zm)&(np.abs(zm-(za+zb)/2)<.12)
                q,j=T.query(shapely.points((A+B)/2),predicate='within'); q=q[(j!=i)&((da==0)|(np.array([R[x][3] for x in j])>h+.01)|((np.array([R[x][3] for x in j])>h-.01)&(j<i)))]; k[q]=False
                A,B=np.c_[A,za+.05][k],np.c_[B,zb+.05][k]; N0,N1=(np.c_[v[k]*.07,np.zeros(k.sum())] for v in(N0,N1)); W+=[np.stack([A+N0,A-N0,B-N1],1),np.stack([A+N0,B-N1,B+N1],1)]
        return np.concatenate(W) if W else np.zeros((0,3,3))
