"""brackets.py: projecting signs near the camera hold on a wall. settle() looks from the middle of each sign along its own plane to the triangles of the official models: the sign is moved so that its inner edge
is GAP from the wall; a sign with no wall within REACH has nothing to hang on and goes. side() tells the arms afterwards on which side the wall is and how far."""
import numpy as np
GAP=.35; REACH=5.
def _hit(X,lo,hi,p,u,r):
    """distance from p along u to the nearest triangle, r = range"""
    a=np.minimum(p,p+u*r)-.05; b=np.maximum(p,p+u*r)+.05; k=np.nonzero(((lo<b)&(hi>a)).all(1))[0]
    if not len(k): return np.inf
    q=X[k].astype(float); e1,e2=q[:,1]-q[:,0],q[:,2]-q[:,0]; pv=np.cross(u,e2); dt=(e1*pv).sum(1); g=np.abs(dt)>1e-9; iv=1/np.where(g,dt,1); tv=p-q[:,0]; x=(tv*pv).sum(1)*iv; qv=np.cross(tv,e1); y=(u*qv).sum(1)*iv; t=(e2*qv).sum(1)*iv; t=t[g&(x>=-1e-4)&(y>=-1e-4)&(x+y<=1.0001)&(t>0)&(t<r)]
    return float(t.min()) if len(t) else np.inf
class Near:
    def __init__(s,X): s.X=X; s.lo,s.hi=X.min(1),X.max(1)
    def side(s,p,u,hw,h):
        """(+1 or -1 along u, distance from the edge of the sign to the wall) of the nearer wall, median of three heights"""
        o=[]
        for g in(1,-1): v=sorted(_hit(s.X,s.lo,s.hi,p+[0,0,k*h],u*g,hw+REACH) for k in(-.3,0,.3)); o.append(v[1]-hw)
        g=1 if o[0]<=o[1] else -1; return g,min(o)
def settle(SG,N,C,O,rng,solid):
    """solid(x,y) = inside a mapped building: walls without a model"""
    if not len(N.X): return SG,0,0
    d=np.hypot(SG['x']-O[0]-C[0],SG['y']-O[1]-C[1]); gone=[]; mv=0
    for j in np.nonzero((SG['flags']&1>0)&(SG['w']>.5)&(d<rng))[0]:
        p=np.array([SG['x'][j]-O[0],SG['y'][j]-O[1],SG['z'][j]],float); u=np.array([-SG['ny'][j],SG['nx'][j],0.],float); hw=float(SG['w'][j])/2; g,t=N.side(p,u,hw,float(SG['h'][j]))
        if not np.isfinite(t):
            e=np.array([p[:2]+u[:2]*k*(hw+a) for k in(1,-1) for a in(.6,1.6,2.6)]); 
            if not np.asarray(solid(e[:,0],e[:,1])).any(): gone.append(j)
            continue
        if t>GAP+.05 or t<GAP-.2: SG['x'][j]+=u[0]*g*(t-GAP); SG['y'][j]+=u[1]*g*(t-GAP); mv+=1
    return np.delete(SG,gone) if gone else SG,mv,len(gone)
