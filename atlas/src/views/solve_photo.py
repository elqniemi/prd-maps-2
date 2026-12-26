"""Camera position from landmark tops measured in a photograph (pinhole, seven unknowns)."""
import json,sys,numpy as np
from pyproj import Transformer
from scipy.optimize import least_squares
P='+proj=tmerc +lat_0=22.9 +lon_0=113.7 +ellps=WGS84'
F=Transformer.from_crs(4326,P,always_xy=True); I=Transformer.from_crs(P,4326,always_xy=True)
def project(p,X,W,H):
    x,y,z,az,pi,ro,f=p; d=np.asarray(X,float)-[x,y,z]
    d[:,2]-=(d[:,0]**2+d[:,1]**2)*0.87/(2*6371000)          # curvature with refraction
    sa,ca=np.sin(az),np.cos(az); sp,cp=np.sin(pi),np.cos(pi)
    fw=d@[sa*cp,ca*cp,sp]; r=d@[ca,-sa,0]; u=d@[-sa*sp,-ca*sp,cp]
    c,s=np.cos(ro),np.sin(ro); return np.c_[W/2+f*(c*r+s*u)/fw, H/2-f*(-s*r+c*u)/fw],fw
def solve(X,uv,W,H,p0,prior=None,loss='soft_l1'):
    S=np.array([100,100,30,.05,.05,.02,100.])
    def res(q):
        p=q*S; e=(project(p,X,W,H)[0]-uv).ravel()/2
        return np.r_[e, 0 if prior is None else ((p-prior[0])/prior[1])]if prior is not None else e
    r=least_squares(res,np.array(p0)/S,loss=loss); return r.x*S
