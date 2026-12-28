"""Old and new tiles side by side for repic.py.
python3 overlay.py OUT section4 [wall_far] …     OUT/layers.json: the wall as in products/layers.json, with the new files of these tables (see take.py) in place of the present ones; the folders are links.
OUT/cells.txt: the tiles of the wall that change, C_R; a tile of the outer grid counts as its four fine cells where no fine tile exists."""
import json, os, shutil, sys, collections
from take import A, grid, table
def farm(rel, out, new):
    d = f'{out}/{rel}'; os.makedirs(d, exist_ok=True)
    if os.path.isdir(A+rel): [os.symlink(os.path.realpath(e.path), f'{d}/{e.name}') for e in os.scandir(A+rel) if e.is_file()]
    for f, a in new:
        t = f'{d}/{f}'; assert os.path.exists(a), a
        if os.path.lexists(t): os.remove(t)
        os.symlink(os.path.realpath(a), t)
    return os.path.abspath(d)
if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    out, names = os.path.abspath(sys.argv[1]), sys.argv[2:]
    if os.path.isdir(out): assert os.path.exists(out+'/layers.json') or not os.listdir(out), 'not a folder of overlay.py'; shutil.rmtree(out)
    os.makedirs(out); L = json.load(open(A+'src/carto/products/layers.json')); N = collections.defaultdict(list); cells = set(); fine = {(c, r) for r, a, b in json.load(open(A+'src/carto/products/tiles.json'))['grids']['wall']['runs'] for c in range(a, b+1)}
    for n in names:
        for k, t, f, a in table(n):
            N[grid(n), k].append((f, a)); c, r = map(int, t.split('_'))
            if grid(n) == 'wall': cells.add((c, r))
            else: cells |= {(2*c+i, 2*r+j) for i in (0, 1) for j in (0, 1)}-fine
    for g in ('wall', 'wall_far'):
        for k, v in L[g].items():
            if isinstance(v, str) and v.startswith('out/tiles'): L[g][k] = farm(v, out, N.pop((g, os.path.basename(v)), []))
    assert not N, ('files for folders that layers.json does not know', list(N)); json.dump(L, open(out+'/layers.json', 'w')); open(out+'/cells.txt', 'w').write('\n'.join(f'{c}_{r}' for c, r in sorted(cells))+'\n'); print(names, 'cells', len(cells))
