"""pages.py SHEET ID N [zmin]: fetches the N photo pages of a partly downloaded giant model that cover the most wall area above zmin (m HKPD)"""
import sys, collections
from kit import *
import fetch3d as F, gltf, tilefetch as TF
sh, i, N = sys.argv[1], sys.argv[2], int(sys.argv[3]); zm = float(sys.argv[4]) if len(sys.argv) > 4 else 60; d = f'{F.R}ind/{sh}/{i}'; a = collections.Counter()
for p in gltf.read(d):
    if not p['img']: continue
    t = gltf.toprd(p['v'])[p['f']]; n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); A = np.linalg.norm(n, axis=1)/2; k = (t[..., 2].mean(1) > zm) & (abs(n[:, 2]) < .6*A); a[os.path.basename(p['img'])] += A[k].sum()
S = {os.path.basename(m[0]): m for m in F.models('ind', sh)[i]}; T = sum(a.values()); have = sum(v for k, v in a.items() if os.path.exists(f'{d}/{k}')); miss = [(v, k) for k, v in a.most_common() if v > 0 and k in S and not os.path.exists(f'{d}/{k}')]
print('wall area above', zm, round(T), 'with photo', round(have), 'missing pages', len(miss), [(round(v), k[-7:-4], round(S[k][2]/1e6, 1)) for v, k in miss[:N]], flush=True)
for v, k in miss[:N]: m = S[k]; open(f'{d}/{k}', 'wb').write(TF.member(TF.rng('ind', sh, m[4], m[4]+30+len(m[0].encode())+64+m[2]), m[4], m))
