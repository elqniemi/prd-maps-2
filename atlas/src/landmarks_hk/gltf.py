"""minimal glTF reader for the LandsD 3D tiles -> arrays in PRDTM (x,y) and HKPD height"""
import json, os, numpy as np
from pyproj import Transformer
import sys; sys.path.insert(0, '/home/user/prd-atlas/src')
from common.proj import PRDTM
T = Transformer.from_crs(2326, PRDTM, always_xy=True)
CT = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def read(d):
    """folder of one model -> list of dict(v [N,3] HK1980 E,N,mPD ; f ; uv ; col ; img path | None ; base rgb), origin"""
    g = [x for x in os.listdir(d) if x.endswith('.gltf')][0]; j = json.load(open(os.path.join(d, g))); B = [np.fromfile(os.path.join(d, os.path.basename(b['uri'])), 'u1') for b in j['buffers']]
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; dt = np.dtype(CT[a['componentType']]); n = NC[a['type']]; o = bv.get('byteOffset', 0)+a.get('byteOffset', 0); st = bv.get('byteStride')
        if st and st != dt.itemsize*n: raw = np.lib.stride_tricks.as_strided(B[bv['buffer']][o:], (a['count'], dt.itemsize*n), (st, 1)).copy(); return raw.view(dt).reshape(-1, n)
        return np.frombuffer(B[bv['buffer']], dt, a['count']*n, o).reshape(-1, n)
    out = []
    def walk(i, M):
        n = j['nodes'][i]; m = np.array(n['matrix'], float).reshape(4, 4).T if 'matrix' in n else np.eye(4); M = M@m
        if 'mesh' in n:
            for p in j['meshes'][n['mesh']]['primitives']:
                v = acc(p['attributes']['POSITION']).astype(float); v = v@M[:3, :3].T+M[:3, 3]; v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); f = acc(p['indices']).reshape(-1, 3).astype(np.int64) if 'indices' in p else np.arange(len(v)).reshape(-1, 3)
                uv = acc(p['attributes']['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in p['attributes'] else None; mt = j['materials'][p['material']] if 'material' in p else {}; pb = mt.get('pbrMetallicRoughness', {}); img = None
                if 'baseColorTexture' in pb: t = j['textures'][pb['baseColorTexture']['index']]; img = os.path.join(d, os.path.basename(j['images'][t['source']]['uri']))
                col = acc(p['attributes']['COLOR_0']).astype(float) if 'COLOR_0' in p['attributes'] else None
                out.append(dict(v=v, f=f, uv=uv, col=col, img=img, base=pb.get('baseColorFactor', [1, 1, 1, 1])[:3], mat=mt.get('name')))
        for c in n.get('children', []): walk(c, M)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    return out
def toprd(v):
    if len(v) and np.abs(v[:, :2]).max() < 200000: v = v+[800000, 800000, 0]    # official file without the grid's 800 km false origin
    x, y = T.transform(v[:, 0], v[:, 1]); return np.stack([x, y, v[:, 2]], 1)
def compact(Q):
    """per primitive: only the vertices it uses; exact duplicate triangles of a model are dropped once"""
    seen = set(); out = []
    for p in Q:
        f = np.asarray(p['f']); u, i = np.unique(f, return_inverse=True); g = i.reshape(-1, 3); v = p['v'][u]; q = np.round(v, 2)[g]
        if len(f) > 20000:
            o = np.lexsort((q[..., 2], q[..., 1], q[..., 0]), axis=1); h = np.take_along_axis(q, o[..., None], 1).reshape(-1, 9).astype('f4'); k = np.zeros(len(f), bool)
            _, first = np.unique(h, axis=0, return_index=True); k[first] = True; g = g[k]
        p = dict(p, v=v, f=g, uv=None if p['uv'] is None else p['uv'][u]); out.append(p)
    return out
