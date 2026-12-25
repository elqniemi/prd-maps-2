"""inspan(x,y[,z],what='pier'): True where a point (PRDTM metres, z = pier top or deck level, m msl) lies on a long-span bridge that has its own model or a mapped main span; no generic
pier ('pier'), girder ('girder') or deck ('deck') belongs there. Reads data/derived/bridge_nopier.json (written by nopier.py)."""
import json,numpy as np,shapely
_B=json.load(open('/home/user/prd-atlas/data/derived/bridge_nopier.json')); _P=[shapely.Polygon(b['poly']) for b in _B]; [shapely.prepare(p) for p in _P]
def inspan(x,y,z=None,what='pier'):
    x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float)); r=np.zeros(x.shape,bool)
    for b,p in zip(_B,_P):
        if not b['no_'+what]: continue
        a=p.bounds; k=np.nonzero((x>a[0])&(x<a[2])&(y>a[1])&(y<a[3])&(True if z is None else (np.asarray(z)>b['z'][0])&(np.asarray(z)<b['z'][1])))[0]
        if len(k): r[k]|=shapely.contains_xy(p,x[k],y[k])
    return r
