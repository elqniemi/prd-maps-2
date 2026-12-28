"""pos.py: where a place stands in the printed sheets.  Run it as: src/carto/run.sh ../handover/pos.py ...
pos.py geo SHEET LON,LAT ...     PAGE:X:Y (pixels at 150 dpi) of a crop of 950 x 700 round the place at sea level, for look.sh crops
pos.py tile SHEET C_R ...        the same for the centre of a city tile, and its place on the sheet in mm
pos.py station SHEET NAME ...    tile column, row and pixel of a station (Chinese name)"""
import json, os, sys
A = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))); sys.path.insert(0, A+'/src/carto'); a = sys.argv[1:]
if len(a) < 3: sys.exit(__doc__)
sys.argv = ['x']
from sheet import Sheet
from proj import Camera
s = Sheet(a[1]); cam = Camera(12, 55, s.S, 1., s.u0, s.v0); k = 150/25.4; G = 819.2
def show(u, v, note=''):
    x, y = (u-s.u0)/s.S+s.ox, (s.v0-v)/s.S+s.oy; p, q = int(x//s.pw), int(y//s.ph)
    print(f"{q*s.nc+p+1}:{max(59, min(int(s.pw*k)+59-950, int((x-p*s.pw)*k+59-475)))}:{max(59, min(int(s.ph*k)+59-700, int((y-q*s.ph)*k+59-350)))}", note, round(x), round(y))
if a[0] == 'geo':
    from pyproj import Transformer
    T = Transformer.from_crs(4326, '+proj=tmerc +lat_0=22.9 +lon_0=113.7 +ellps=WGS84', always_xy=True)
    for t in a[2:]: X, Y = T.transform(*map(float, t.split(','))); show(*cam.uv(X, Y, 0.), t)
elif a[0] == 'tile':
    for t in a[2:]: c, r = map(int, t.split('_')); show(-157286.4+(c+.5)*G, 104857.6-(r+.5)*G, t)
else:
    for t in json.load(open(A+'/data/derived/rail.json'))['stations']:
        if t['zh'] in a[2:]: u, v = cam.uv(*t['xy'], t['ground']); x, y = u+157286.4, 104857.6-v; print(t['zh'], int(x//G), int(y//G), int(x % G/.4), int(y % G/.4))
