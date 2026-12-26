"""build.py [regex] [--noprev] [--v=head,el;head,el] [--o=name] [--s=size] [--bf]: procedural models -> npz + index_hk.json + contact sheet out/preview/hk_<name>.png"""
import re, importlib, time
from kit import *
import view, lsd_build
MODS = [m for m in ('hk_proc', 'hk_bridges', 'hk_bridges2', 'cableways', 'mo_casinos', 'mo_other', 'mo_towers') if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m+'.py'))]
def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; rx = re.compile(a[0] if a else '.'); out = A+'/data/models/'
    opt = lambda n, d: next((x[len(n)+3:] for x in sys.argv if x.startswith(f'--{n}=')), d)
    for m in MODS: importlib.import_module(m)
    views = [tuple(map(float, q.split(','))) for q in opt('v', '12,55;12,18;190,18').split(';')]; items = []; E = []
    for s, R in REG.items():
        if not rx.search(s): continue
        t = time.time(); m = Mesh()
        try: R['fn'](m, R['site'])
        except Exception as e: import traceback; print('FAIL', s, traceback.format_exc(limit=-2)[-500:]); continue
        v, f, c, mt = m.clean(); savez(out+s+'.npz', v=v, f=f, c=c, m=mt); lo, la = xy2ll(*R['site'].o); rep = lsd_build.replaces([q for q in R['repl'] if isinstance(q, str)], [q for q in R['repl'] if not isinstance(q, str)])
        E.append(dict(slug=s, id=0, zh=R['zh'], en=R['en'], lon=round(float(lo), 7), lat=round(float(la), 7), rot=0, height_m=R['h'], replaces=rep, q=R['q'], sources=R['src'], **({'zref': 'msl'} if R['absz'] else {}), tris=len(f), bbox=[round(float(x), 1) for x in (*v.min(0), *v.max(0))]))
        print(f"{s:28s} tris {len(f):6d} z {v[:,2].min():.1f}..{v[:,2].max():.1f} (h {R['h']}) repl {len(rep)} {time.time()-t:.1f}s"); items.append((s, (v, f, c, mt), views))
    lsd_build.index_update(E)
    if '--noprev' in sys.argv or not items: return
    os.makedirs(A+'/out/preview', exist_ok=True); k = dict(backface=(3, 0, 3)) if '--bf' in sys.argv else {}
    view.sheet(items, f"{A}/out/preview/hk_{opt('o', 'wip')}.png", size=int(opt('s', 460)), cols=int(opt('c', len(views) if len(views) > 2 else 4)), **k)
if __name__ == '__main__': main()
