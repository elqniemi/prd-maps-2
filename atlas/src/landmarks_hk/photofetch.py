"""Scope B facade photos, one building after the other in skyline priority order -> photo/<sheet>/<id>/*.jpg ; photofetch.py [max bytes per building]"""
import json, os, sys, time
import tilefetch as TF
F = TF.F
def order(cap=7e6):
    P = TF.PR; T = json.load(open(F.R+'order_b.json'))['order']; rk = {s: k for k, s in enumerate(T)}; Q = []
    for sh, d in P.items():
        for i, (cl, h, b, dist) in d.items():
            if b > cap or b < TF.HEAD*1.5: continue
            v = (h+15)/(b/1e6+.35)**.6*(1.0 if cl == 0 else .22)*(1.25 if dist < 250 else 1)*(1.0 if rk.get(sh, 99) < 30 else .6); Q.append((-v, sh, i, b))
    return sorted(Q)
def visible():
    """last round: buildings with sampled colours that the skyline cameras see (visible.json), largest picture area first"""
    U = json.load(open(F.R+'visible.json')); J = json.load(open('/home/user/prd-atlas/data/models/index_hk.json')); S = {i for e in J if e.get('kind') == 'tile' for i in e['facade']['sampled']}
    return sorted((-sum(U[i].values()), sh, i, x[2]) for sh, d in TF.PR.items() for i, x in d.items() if i in U and i in S and x[2] >= TF.HEAD*1.5)
def plan(lim):
    """fixed selection within the budget, fetched sheet by sheet (largest visible area first) so that finished sheets can be built and their raw data deleted"""
    p = F.R+'photo/plan.json'
    if not os.path.exists(p):
        c = 0; P = {}; W = {}
        for v, sh, i, b in visible():
            if c+b <= lim: c += b; P.setdefault(sh, []).append([i, b]); W[sh] = W.get(sh, 0)-v
        os.makedirs(F.R+'photo', exist_ok=True); json.dump({k: P[k] for k in sorted(P, key=lambda k: -W[k])}, open(p, 'w'))
    return json.load(open(p))
def free(): q = os.statvfs(F.R); return q.f_bavail*q.f_frsize/1e9
if __name__ == '__main__':
    """photofetch.py BUDGET_BYTES MIN_FREE_GB   transferred bytes of all workers are summed in photo/bytes.log"""
    LIM = float(sys.argv[1]); FREE = float(sys.argv[2]); LOG = F.R+'photo/bytes.log'; t = time.time(); os.makedirs(F.R+'photo', exist_ok=True); told = False
    Q = [(0, sh, i, b) for sh, L in plan(LIM-6e7).items() for i, b in L]
    used = lambda: sum(int(x) for x in open(LOG).read().split()) if os.path.exists(LOG) else 0
    print(len(Q), 'buildings queued', flush=True)
    for v, sh, i, b in Q:
        if os.path.exists(F.R+'photo/STOP'): print('STOPPED', flush=True); break
        while free() < FREE:
            if not told: print('paused: free disk', round(free(), 1), 'GB', flush=True); told = True
            time.sleep(60)
        told = False
        if used()+b > LIM: print('BUDGET', used(), flush=True); break
        d = f'{F.R}photo/{sh}/{i}'
        if not os.path.exists(f'{F.R}pack/{sh}.pkl'): continue            # sheet already finished
        if os.path.exists(d+'/ok') or os.path.exists(d+'.claim') or os.path.exists(d+'.refused'): continue
        os.makedirs(f'{F.R}photo/{sh}', exist_ok=True)
        try: os.close(os.open(d+'.claim', os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        n = 0
        try:
            os.makedirs(d, exist_ok=True)
            for m in F.models('ind', sh)[i]:
                if m[0].lower().endswith('.jpg'): e = m[4]+30+len(m[0].encode())+64+m[2]; r = TF.rng('ind', sh, m[4], e); n += len(r); open(f'{d}/{os.path.basename(m[0])}', 'wb').write(TF.member(r, m[4], m))
            open(d+'/ok', 'w').close(); print('ok', sh, i, round(n/1e6, 1), 'MB', round(time.time()-t), 's', flush=True)
        except Exception as x: open(d+'.refused', 'w').write(str(x)[:60]); print('SKIP', sh, i, type(x).__name__, str(x)[:60], flush=True)
        open(LOG, 'a').write(f'{n}\n'); os.remove(d+'.claim')
    print('PHOTODONE', flush=True)
