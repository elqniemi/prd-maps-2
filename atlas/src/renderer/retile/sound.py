"""sound.py FOLDER ...   opens every new file named in newtiles/table_FOLDER.json; counts tiles that are missing against groups.json, and base pictures with an even colour"""
import json, sys, numpy as np; from PIL import Image
A = '/home/user/prd-atlas/'; N = A + 'data/tmp_renderer/newtiles/'; G = json.load(open(A + 'src/renderer/retile/groups.json'))
for fo in sys.argv[1:]:
    T = json.load(open(N + f'table_{fo}.json')); bad = []; n = 0
    want = {f'{c}_{r}' for f, k, t in G.values() if (f, k) == (fo, 'base') for c, r in t}; miss = want - set(T.get('base', {}))
    for e, v in T.items():
        for t, q in v.items():
            for b in q['copy']:
                n += 1
                try:
                    i = Image.open(f'{N}{fo}/{e}/{b}'); a = np.asarray(i)
                    if b.startswith(('base', 'cut')) and b.endswith('.jpg') and a.std() < 2: bad.append(b + ' even colour')
                except Exception as x: bad.append(f'{e}/{b} {x}')
    print(fo, n, 'files', 'base tiles missing:', sorted(miss) or 'none', 'bad:', bad or 'none')
