"""carpack.py: distances between vehicles. Rule: 3 m between two in the same lane, 0.35 m beside each other, no footprint touches another one at crossings; the longer one gives way."""
import numpy as np
from scipy.spatial import cKDTree
def pairs(t,ln,wd,gap=3.,side=.35,cross=.6):
    """t: x, y, z, heading; returns the pairs that stand too close"""
    q=cKDTree(t[:,:2]).query_pairs(17.,output_type='ndarray'); q=q[np.abs(t[q[:,0],2]-t[q[:,1],2])<3.]
    if not len(q): return q
    i,j=q.T; d=t[j,:2]-t[i,:2]; ax=lambda k: np.c_[np.cos(t[k,3]),np.sin(t[k,3])]; a,b=ax(i),ax(j); n=lambda v: np.c_[-v[:,1],v[:,0]]; dot=lambda u,v: np.abs((u*v).sum(1))
    sep=lambda x: dot(d,x)-(ln[i]*dot(a,x)+wd[i]*dot(n(a),x)+ln[j]*dot(b,x)+wd[j]*dot(n(b),x))/2
    s=[sep(x) for x in(a,b,n(a),n(b))]; par=dot(a,b)>.94; free=np.where(par,(np.maximum(s[0],s[1])>gap)|(np.maximum(s[2],s[3])>side),np.max(s,0)>cross); return q[~free]
def keep(t,ln,wd):
    k=np.ones(len(t),bool)
    for i,j in pairs(t,ln,wd):
        if k[i] and k[j]: k[i if ln[i]>ln[j] else j]=False
    return k
