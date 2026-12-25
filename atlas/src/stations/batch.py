"""unattended, resumable batch of the Hong Kong plates: every station in its own process, twelve at a time inside a machine slot. A plate counts as done when its PNG has the full width and is newer than the start stamp.
usage: batch.py [--stage plate|night] [--n N] [--list]"""
import sys, os, json, glob, subprocess, time, struct
A = '/home/user/prd-atlas/'; OUT = A+'out/stations/'; D = A+'data/stations/'; STAMP = D+'plates_since'
def order():
    R = []; LN = json.load(open(D+'lines_hk.json'))
    for p in glob.glob(D+'mesh/*_cut.json'):
        j = json.load(open(p)); s = j['slug']
        if j['ground_ref'] != 'dem_hk5': continue
        n = len(LN.get(s, [1])); R.append((0 if n > 1 else 1, -n if n > 1 else 0, j['floor_z'] if j['floor_z'] is not None else 50, s))
    first = ['admiralty', 'hong-kong', 'central', 'sha-tin', 'mong-kok', 'kwun-tong', 'hku']; R.sort(); L = [r[-1] for r in R]; big = {r[-1] for r in R if r[0] == 0}; return first+[s for s in L if s not in first], big
def width(p):
    try: return struct.unpack('>I', open(p, 'rb').read(24)[16:20])[0]
    except Exception: return 0
def hits(s):
    try: h = json.load(open(D+f'check/{s}.json')); return {k: h[k] for k in ('overlap', 'page', 'exits', 'mapped_only', 'holes') if h[k]} or 'clean'
    except Exception as e: return repr(e)
if __name__ == '__main__':
    a = sys.argv[1:]; st = a[a.index('--stage')+1] if '--stage' in a else 'plate'; x = '_night' if st == 'night' else ''; L, big = order(); n = int(a[a.index('--n')+1]) if '--n' in a else len(L)
    if not os.path.exists(STAMP): open(STAMP, 'w').write(time.ctime())
    t0 = os.path.getmtime(STAMP); done = lambda s: width(OUT+s+x+'.png') >= (7900 if s in big else 5950) and os.path.getmtime(OUT+s+x+'.png') > t0
    if '--list' in a: print(len(L), 'done', [s for s in L if done(s)], 'open', [s+('*' if s in big else '') for s in L if not done(s)]); sys.exit()
    opn = lambda: [s for s in L[:n] if not done(s) and tries.get(s, 0) < 2]; tries = {}
    if '--inner' in a:                                                 # one group inside a machine slot
        for s in a[a.index('--inner')+1].split(','):
            t = time.time(); r = subprocess.run(['python3', A+'src/stations/make.py', '--set', 'osm' if s == 'hong-kong-west-kowloon' else 'hk', '--only', s, '--stage', 'json,'+st if st == 'plate' else st, '--width', str(7150 if s in big else 5450)], cwd=A, capture_output=True, text=True)
            print(s, 'ok' if done(s) else 'OPEN '+(r.stdout+r.stderr)[-600:], f'{time.time()-t:.0f}s', width(OUT+s+x+'.png'), hits(s+x), flush=True)
        sys.exit()
    while opn():
        g = opn()[:12]
        for s in g: tries[s] = tries.get(s, 0)+1
        subprocess.run(['bash', A+'src/common/slot.sh', 'python3', A+'src/stations/batch.py', '--stage', st, '--inner', ','.join(g)], cwd=A, env={**os.environ, 'SLOT_MEM': '3000'})
    print('BATCH_DONE', flush=True)
