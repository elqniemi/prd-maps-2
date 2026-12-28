"""tiledeck.py: road viaducts of the official models (view tiles, src/views/view_tiles.py). Where such a model carries a mapped road, the generic deck, parapets and piers of that road are
left out and carriageway, lane lines, lamps and vehicles go onto the model, as on the bridges with their own model (deckroad.py, deckfit.py). Heights: Lands Department model; tolerance 2.5 m."""
import numpy as np,shapely
TOP,SIDE=(128,129,129),(176,178,174)     # colours of deck tops and of all other faces of road structures in the tiles (src/landmarks_hk/tiles.py)
class Decks:
    def __init__(s): s.t=[]; s.u=[]
    def add(s,t,c):
        """takes the road structures of one tile; returns the mask of the deck tops (they get the colour of asphalt)"""
        a,b=(c==TOP).all(1),(c==SIDE).all(1)
        if a.any(): n=np.cross(t[a][:,1]-t[a][:,0],t[a][:,2]-t[a][:,0]); L=np.linalg.norm(n,axis=1); s.t.append(t[a|b]); s.u.append(t[a][(n[:,2]>.9*L)&(L>.02)])
        return a
    def ready(s):
        if not s.u: return False
        s.T=np.concatenate(s.t); u=np.concatenate(s.u); n=np.cross(u[:,1]-u[:,0],u[:,2]-u[:,0]); s.p=(u[:,0],n); s.tree=shapely.STRtree(shapely.polygons(u[:,:,:2])); return True
    def top(s,x,y,z,tol=2.5):
        """height of the deck top nearest to z at every point, NaN where there is none within tol"""
        x,y,z=(np.atleast_1d(np.asarray(v,float)) for v in(x,y,z)); o=np.full(len(x),np.nan); i,j=s.tree.query(shapely.points(x,y),predicate='intersects')
        if len(i): q,n=s.p[0][j],s.p[1][j]; h=q[:,2]-((x[i]-q[:,0])*n[:,0]+(y[i]-q[:,1])*n[:,1])/n[:,2]; d=np.abs(h-z[i]); k=np.argsort(-d,kind='stable'); o[i[k]]=np.where(d[k]<tol,h[k],np.nan)
        return o
