"""finish.py: last photo round. Builds each sheet when its selected photos are there (or refused), checks the result, then deletes that sheet's raw pack and photos."""
import json, os, shutil, subprocess, sys, time, numpy as np
import fetch3d as F
R = F.R; M = '/home/user/prd-atlas/data/models/'; DUP = ['11-SW-14B']; FIX = ['11-NE-16C', '11-SW-15B']
ONE = "import sys, resource; s = sys.argv[1]; sys.argv = ['x']; import tiles; tiles.build(s); print('peak GB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6, 2), flush=True)"
LANE = sys.argv[1] if len(sys.argv) > 1 else 'n'
def claim(s):
    try: os.close(os.open(f'{R}pack/{s}.build', os.O_CREAT | os.O_EXCL)); return True
    except FileExistsError: return False
def build(sh):
    t0 = time.time(); r = subprocess.run(['bash', '../common/slot.sh', 'python3', '-c', ONE, sh], env=dict(os.environ, **({'SLOT_SHORT': '1'} if LANE == 's' else {}), SLOT_MEM='2500', OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1'), capture_output=True, text=True); print(r.stdout.strip()[-420:], r.stderr.strip()[-300:] if r.returncode else '', flush=True)
    o = M+'hk_tile_'+sh.lower().replace('-', '_')
    if r.returncode or not os.path.exists(o+'.npz') or os.path.getmtime(o+'.npz') < t0: print('FAIL', sh, r.returncode, flush=True); return False
    z = np.load(o+'.npz'); n = int(z['ti'].max())+1; ok = np.isfinite(z['v']).all() and abs(z['v']).max() < 5000 and all(os.path.exists(f'{o}_t{k}.jpg') for k in range(n)); print('checked', sh, bool(ok), 'pages', n, flush=True); return bool(ok)
def clean(sh): shutil.rmtree(f'{R}photo/{sh}', ignore_errors=True); os.path.exists(f'{R}pack/{sh}.pkl') and os.remove(f'{R}pack/{sh}.pkl')
P = json.load(open(R+'photo/plan.json')); bad = set()
for f in []:
    s = f[:-4]
    if s not in P and f.endswith('.pkl'):
        if s not in FIX or build(s): clean(s)
        else: bad.add(s)
while True:
    left = [s for s in P if os.path.exists(f'{R}pack/{s}.pkl') and s not in bad and not os.path.exists(f'{R}pack/{s}.build')]
    if not left:
        if not subprocess.run(['pgrep', '-f', 'python3 photofetch.py 5e9'], capture_output=True).stdout: break
        time.sleep(20); continue
    end = not subprocess.run(['pgrep', '-f', 'python3 photofetch.py 5e9'], capture_output=True).stdout
    rd = [s for s in left if end or all(os.path.exists(f'{R}photo/{s}/{i}/ok') or os.path.exists(f'{R}photo/{s}/{i}.refused') for i, _ in P[s])]
    rd = next(([s] for s in rd if claim(s)), [])
    for s in rd:
        o = M+'hk_tile_'+s.lower().replace('-', '_')+'.npz'; ph = f'{R}photo/{s}'; new = os.path.isdir(ph) and any(os.path.exists(f'{ph}/{i}/ok') and os.path.getmtime(f'{ph}/{i}/ok') > os.path.getmtime(o) for i in os.listdir(ph))
        if not new and s not in DUP: print('unchanged', s, flush=True); clean(s); continue
        if build(s): clean(s)
        else: bad.add(s)
    if not rd: time.sleep(20)
print('FINISHED bad', sorted(bad), flush=True)
