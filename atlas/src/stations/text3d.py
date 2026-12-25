"""lettering as geometry: station names and signs standing in the scene"""
import numpy as np, functools, shapely, pickle, os
from shapely.geometry import Polygon
from shapely.ops import unary_union
from mesh import *
@functools.lru_cache(None)
def font(reg, w):
    import plate; from fontTools.ttLib import TTFont
    f = TTFont(plate.fonts()[reg, w][0], lazy=True); return f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
GF = '/home/user/prd-atlas/data/stations/glyphs.pkl'; GC = {}
def glyph(ch, reg, w):
    if not GC:
        try: GC.update(pickle.load(open(GF, 'rb')))
        except (OSError, EOFError): GC[0] = 0
    k = (ch, reg, w)
    if k not in GC: GC[k] = outline(ch, reg, w); GC['new'] = 1
    return GC[k]
def keep():
    """new glyphs go to the store"""
    if GC.pop('new', 0):
        try: old = pickle.load(open(GF, 'rb'))
        except (OSError, EOFError): old = {}
        t = f'{GF}.{os.getpid()}'; pickle.dump({**old, **GC}, open(t, 'wb')); os.replace(t, GF)
def outline(ch, reg, w):
    """triangles (n,3,2) in em units and the advance width"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    gs, cm, em = font(reg, w); n = cm.get(ord(ch)); 
    if n is None: return np.zeros((0, 3, 2)), .5
    p = DecomposingRecordingPen(gs); gs[n].draw(p); C, c = [], []
    for op, a in p.value:
        if op == 'moveTo': c = [a[0]]
        elif op == 'lineTo': c.append(a[0])
        elif op == 'curveTo':
            q = np.array([c[-1], *a], float)
            for t in (.33, .67, 1.): c.append(tuple((1-t)**3*q[0]+3*(1-t)**2*t*q[1]+3*(1-t)*t*t*q[2]+t**3*q[3]))
        elif op in ('closePath', 'endPath') and len(c) > 2: C.append(c)
    g = Polygon()
    for c in C: q = Polygon(c).buffer(0); g = g.symmetric_difference(q) if g.contains(q.representative_point()) else g.union(q)
    T = [t.exterior.coords[:3] for q in polys(g.simplify(em*.004)) for t in shapely.constrained_delaunay_triangles(q).geoms]; return np.array(T)[:, :, :2]/em if T else np.zeros((0, 3, 2)), gs[n].width/em
def width(t, size, reg='HK', w='M'): return sum(glyph(c, reg, w)[1] for c in t)*size
def label(M, t, o, d, zb, z, size, col, reg='HK', w='M', al=0, nt=None, off=None, **k):
    """text on a vertical plane: o plan position of the anchor, d unit reading direction, z local height of the baseline, al 0 left 1 centre 2 right"""
    x = -width(t, size, reg, w)*al/2; T = []; d = np.asarray(d, float)
    for c in t: g, a = glyph(c, reg, w); T.append(g*size+(x, 0)); x += a*size
    T = np.concatenate(T) if T else np.zeros((0, 3, 2))
    if not len(T): return
    q = T.reshape(-1, 2); p = np.asarray(o, float)[:2]+q[:, :1]*d; f = np.arange(len(q)).reshape(-1, 3); M.add(np.c_[p, np.full(len(q), zb), z+q[:, 1]], f, col, nt=nt, fl=NOLINE|NOSHADOW, **k)
