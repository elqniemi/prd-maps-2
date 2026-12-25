"""dark.py [regex]: large faces with near-black or empty texture"""
import json, re, sys, glob
from kit import *
from PIL import Image
O = A+'/data/models/'; rx = re.compile(sys.argv[1] if len(sys.argv) > 1 else '.')
B = np.random.default_rng(1).dirichlet((1, 1, 1), 24)
for e in json.load(open(O+'index_hk.json')):
    s = e['slug']
    if not rx.search(s): continue
    z = np.load(O+s+'.npz'); 
    v, f = z['v'].astype(float), z['f']; t = v[f]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); a = np.linalg.norm(n, axis=1)/2; k = np.nonzero(a > 12)[0]; col = z['c'][k].astype(float); sd = np.zeros(len(k))
    if 'uv' in z.files:
        for p in range(int(z['ti'].max())+1):
            q = z['ti'][k] == p
            if not q.any(): continue
            im = np.asarray(Image.open(f'{O}{s}_t{p}.jpg').convert('RGB')); H, W = im.shape[:2]; g = np.einsum('bk,mkd->mbd', B, z['uv'][k[q]].astype(float))*[W-1, H-1]; x = im[g[..., 1].astype(int), g[..., 0].astype(int)].astype(float); col[q] = x.mean(1); sd[q] = x.std((1, 2))
    d = (col.max(1) < 34); ar = a[k][d].sum()
    if ar > 40: j = np.argsort(-a[k][d])[:3]; c = t[k[d]].mean(1)[j]; print(f'{s:28s} dark area {ar:7.0f} m2 of {a.sum():9.0f}  faces {d.sum():4d}  untextured {int((z["ti"][k[d]] < 0).sum()) if "ti" in z.files else "-"}  largest {np.round(a[k][d][j]).astype(int).tolist()} at', np.round(c).astype(int).tolist(), 'nz', np.round(n[k[d]][j, 2]/2/a[k][d][j], 1).tolist())
