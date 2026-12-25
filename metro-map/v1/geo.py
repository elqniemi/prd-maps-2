import numpy as np
LON0,LAT0=113.55,22.85
KX=111.320*np.cos(np.radians(LAT0)); KY=110.76
def km(lon,lat): return (np.asarray(lon)-LON0)*KX,(np.asarray(lat)-LAT0)*KY   # x east, y north, km
def ll(x,y): return np.asarray(x)/KX+LON0,np.asarray(y)/KY+LAT0
X0,X1,Y0,Y1=-150.,140.,-112.,112.; RES=.1
W=int((X1-X0)/RES); H=int((Y1-Y0)/RES)
