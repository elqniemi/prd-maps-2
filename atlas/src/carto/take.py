"""New tiles of the renderer into the tile folders. The replaced files are kept in data/tmp_carto/oldtiles.
python3 take.py SHEET                 city sheet: the files named under "copy" in data/tmp_renderer/newtiles/table_SHEET.json -> out/tiles/city
python3 take.py section1|wall_far|overview     the same for the wall, its outer grid and the overview
python3 take.py roof C_R,C_R,…        city tiles with green roofs, from data/tmp_renderer/wetland/table_green_city.json
A second run changes nothing. For a joint swap of stored wall files do NOT take the tiles before (overlay.py shows them beside the old ones)."""
import json, os, shutil, sys, hashlib
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))+'/'; NEW = A+'data/tmp_renderer/newtiles/'; W = A+'data/tmp_renderer/wetland/'
def grid(n): return 'wall' if n.startswith('section') else n if n in ('wall_far', 'overview') else 'city'
def table(n):
    """[(folder of the grid, tile, file name, new file)] of one sheet or section"""
    d = json.load(open(f'{NEW}table_{n}.json')); no = {t for t in d.get('cut', {}) if not os.path.exists(f'{A}out/tiles/{grid(n)}/cut/cut_{t}.jpg')}      # there the old picture with openings was the same as the one without: none is kept
    if no: print('no opening there, left out:', *sorted(no))
    return [(k, t, f, f'{NEW}{n}/{k}/{f}') for k, T in d.items() for t, q in T.items() for f in q['copy'] if not (k in ('cut', 'bare_cut') and t in no)]
def sha(f): return hashlib.md5(open(f, 'rb').read()).hexdigest()
def one(g, kind, f, a):
    b = f'{A}out/tiles/{g}/{kind}/{f}'; o = f'{A}data/tmp_carto/oldtiles/{g}/{kind}/{f}'
    if os.path.exists(b):
        if sha(a) == sha(b): return 0
        os.makedirs(os.path.dirname(o), exist_ok=True)
        if not os.path.exists(o): shutil.copy2(b, o); assert sha(o) == sha(b)
    else: print('was not here', kind, f); os.makedirs(os.path.dirname(b), exist_ok=True)
    shutil.copyfile(a, b+'.part'); assert sha(b+'.part') == sha(a); os.replace(b+'.part', b); print(kind, f); return 1
if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == 'roof':
        T = set(sys.argv[2].split(',')); d = json.load(open(W+'table_green_city.json')); Q = [('city', fo.split('_')[-1], x, f'{W}{fo}/{x}', c) for fo, q in d.items() for c, v in q.items() if c in T for x in v['copy']]
        assert {q[4] for q in Q} == T, T-{q[4] for q in Q}; print('files taken', sum(one(*q[:4]) for q in Q))
    else: print('files taken', sum(one(grid(sys.argv[1]), k, f, a) for k, t, f, a in table(sys.argv[1])))
