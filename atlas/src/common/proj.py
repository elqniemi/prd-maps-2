"""PRDTM coordinates and the oblique camera (single source of truth, see SPEC.md)."""
import numpy as np
from functools import lru_cache
PRDTM = "+proj=tmerc +lat_0=22.9 +lon_0=113.7 +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
EXTENT = (-150000., -120000., 135000., 120000.)          # x0,y0,x1,y1
A = "/home/user/prd-atlas"
@lru_cache(None)
def _t(inv):
    from pyproj import Transformer
    return Transformer.from_crs(PRDTM, "EPSG:4326", always_xy=True) if inv else Transformer.from_crs("EPSG:4326", PRDTM, always_xy=True)
def ll2xy(lon, lat): return _t(False).transform(np.asarray(lon, float), np.asarray(lat, float))
def xy2ll(x, y): return _t(True).transform(np.asarray(x, float), np.asarray(y, float))
class Camera:
    def __init__(s, heading=12., phi=55., S=100., ve=1.6, u0=0., v0=0.):
        s.h, s.p, s.S, s.ve, s.u0, s.v0 = np.radians(heading), np.radians(phi), S, ve, u0, v0
    def uv(s, x, y, z=0., ve=None):
        x, y, z = np.asarray(x, float), np.asarray(y, float), np.asarray(z, float); c, n = np.cos(s.h), np.sin(s.h)
        return x*c-y*n, (x*n+y*c)*np.sin(s.p)+z*(s.ve if ve is None else ve)*np.cos(s.p)
    def page(s, x, y, z=0., ve=None):                    # mm, origin at (u0,v0), v up
        u, v = s.uv(x, y, z, ve); return (u-s.u0)/s.S, (v-s.v0)/s.S
    def ground(s, u, v, z=0., ve=None):                  # inverse for known z
        g = (np.asarray(v, float)-np.asarray(z, float)*(s.ve if ve is None else ve)*np.cos(s.p))/np.sin(s.p); c, n = np.cos(s.h), np.sin(s.h)
        return u*c+g*n, -u*n+g*c
