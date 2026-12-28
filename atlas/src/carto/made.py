"""Which tiles went into a finished file, and what has changed since (docs/carto.md).
made.py equal WORD TILE …     the exchanged tile (file name) was compared and looks the same: the products with WORD in their name count as made from it
made.py [WORD …]      lists the products whose tiles were exchanged after they were drawn, page by page; WORD: only names that contain it"""
import json, os, sys, zlib
from sheet import *
O = A+'data/tmp_carto/made/'
def mark(f):
    n = os.path.getsize(f)
    with open(f, 'rb') as h: h.seek(max(0, n-65536)); return [n, os.stat(f).st_mtime_ns, zlib.crc32(h.read())]
def same(f, v):
    if not os.path.exists(f): return True                  # parked elsewhere: nothing to say
    q = os.stat(f); return q.st_size == v[0] and (q.st_mtime_ns == v[1] or mark(f)[2] == v[2])
def files(s, mode, night, pl, box):
    """all pictures and line layers used by one edition inside box (px of the picture)"""
    L = s.layers(); F = L.far; n = L.m['n']; g = L.m['g']; x0, y0 = round((s.u0-L.m['u0'])/g), round((L.m['v0']-s.v0)/g); out = set()
    for r in range((box[1]+y0)//n, (box[3]+y0-1)//n+1):
        for c in range((box[0]+x0)//n, (box[2]+x0-1)//n+1):
            for q, a, b in ((L, c, r), (F, c//2, r//2)):
                w = q.parts(a, b, mode, night, pl) if q else []; out |= set(w)
                if w: break
    return out
def note(name, pages, M):
    """pages: {page: files}; M: {file: its mark before it was read}"""
    os.makedirs(O, exist_ok=True); M = {f: M[f] for v in pages.values() for f in v}; bad = sorted(os.path.basename(f) for f, v in M.items() if not same(f, v)); bad and print('CHANGED WHILE IT WAS DRAWN', name, bad, flush=True); k = {f: i for i, f in enumerate(M)}
    json.dump(dict(files=[[f.replace(A, ''), *v] for f, v in M.items()], pages={p: sorted(k[f] for f in v) for p, v in pages.items()}), open(O+name+'.json.t', 'w')); os.replace(O+name+'.json.t', O+name+'.json')
def stale(name):
    d = json.load(open(O+name+'.json')); bad = {i: f for i, (f, *v) in enumerate(d['files']) if not same(A+f, v)}; return {p: sorted({os.path.basename(bad[i]) for i in v if i in bad}) for p, v in d['pages'].items() if any(i in bad for i in v)}
if __name__ == '__main__':
    if sys.argv[1:2] == ['equal']:
        for q in sorted(os.listdir(O)):
            if sys.argv[2] not in q or not q.endswith('.json'): continue
            d = json.load(open(O+q)); n = 0
            for e in d['files']:
                if os.path.basename(e[0]) in sys.argv[3:] and os.path.exists(A+e[0]) and not same(A+e[0], e[1:]): e[1:] = mark(A+e[0]); n += 1
            if n: json.dump(d, open(O+q+'.t', 'w')); os.replace(O+q+'.t', O+q); print(q[:-5], n)
        sys.exit()
    for f in sorted(os.listdir(O) if os.path.isdir(O) else []):
        n = f[:-5]
        if not f.endswith('.json') or sys.argv[1:] and not any(w in n for w in sys.argv[1:]): continue
        q = stale(n); print(n, 'up to date' if not q else 'CHANGED on '+', '.join(f"{p} ({len(v)}: {' '.join(v[:4])}{' …' if len(v) > 4 else ''})" for p, v in q.items()))
