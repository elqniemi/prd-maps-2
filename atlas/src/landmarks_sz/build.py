"""python build.py [-s sheetname] slug|prefix* …   (no args = all). Builds models, index_sz.json and a preview sheet."""
import sys, fnmatch, importlib, reg, preview, traceback, os
for x in sorted(f[:-3] for f in os.listdir(os.path.dirname(os.path.abspath(__file__))) if f.startswith('m_') and f.endswith('.py')): importlib.import_module(x)
a = sys.argv[1:]; name = None
if a and a[0] == '-s': name = a[1]; a = a[2:]
import re
S = [s for s in reg.MODELS if not a or any(fnmatch.fnmatch(s, p) for p in a)]; ok = []
if os.environ.get('PART'): i, n = map(int, os.environ['PART'].split('/')); S = S[i::n]
for s in S:
    try: ok.append((s, reg.build(s)))
    except Exception: print("FAILED", s); print(traceback.format_exc()[-700:])
if name:
    preview.FT; preview.sheet([s for s, _ in ok], f"{reg.A}/out/preview/{name}.png", models=[m for _, m in ok])
