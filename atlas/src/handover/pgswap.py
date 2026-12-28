"""pgswap.py OLD.pdf N NEWPAGE.pdf OUT.pdf : replaces page N of a finished set of pages. The page boxes must be the same, the number of pages stays."""
import sys, pikepdf
if len(sys.argv) != 5: sys.exit(__doc__)
old, p, new, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
with pikepdf.open(old) as a, pikepdf.open(new) as b:
    c = len(a.pages); assert len(b.pages) == 1 and 1 <= p <= c; q, r = a.pages[p-1], b.pages[0]
    for k in ('/MediaBox', '/TrimBox', '/BleedBox'):
        x, y = ([round(float(v), 1) for v in w.get(k, [])] for w in (q, r)); assert x == y, (k, x, y)
    a.pages.append(r); a.pages[p-1] = a.pages[c]; del a.pages[c]; a.remove_unreferenced_resources(); assert len(a.pages) == c; a.save(out)
print(out, c, 'pages')
