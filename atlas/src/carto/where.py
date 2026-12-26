"""where.py product.json NAME w h : window x0 y0 w h (mm) around a station, for flat.py"""
import json, sys
from proj import Camera
c = json.load(open(sys.argv[1])); q = c['camera']; cam = Camera(q['heading'], q['phi'], q['S'], q['ve'], q['u0'], q['v0']); s = next(s for s in json.load(open('/home/user/prd-atlas/data/derived/rail.json'))['stations'] if s['zh'] == sys.argv[2]); w, h = map(float, sys.argv[3:5]); u, v = cam.uv(*s['xy'], s['ground']); print((u-q['u0'])/q['S']-w/2, (q['v0']-v)/q['S']-h/2, w, h)
