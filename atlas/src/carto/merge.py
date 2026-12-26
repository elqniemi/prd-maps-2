"""merge.py FOLDER [MB] : joins the panels of one edition (out/final/NAME/panels_…) into as few PDFs below MB (190) as possible, pages in order A1, A2 …; the single panels go when the parts are complete"""
import sys, os, glob, re
from pypdf import PdfWriter, PdfReader
d = sys.argv[1].rstrip('/'); lim = float(sys.argv[2] if len(sys.argv) > 2 else 190)*1e6; F = sorted(glob.glob(d+'/*_[A-P][0-9]*.pdf'), key=lambda f: (f.rsplit('_', 1)[1][0], int(re.search(r'(\d+)\.pdf$', f)[1]))); G = [[]]; tot = sum(map(os.path.getsize, F)); n = int(tot//(lim*.97))+1
while True:                                            # even parts
    G = [[]]; cap = tot/n*1.12
    for f in F:
        if G[-1] and sum(map(os.path.getsize, G[-1]))+os.path.getsize(f) > min(cap, lim*.98): G.append([])
        G[-1].append(f)
    if len(G) <= n: break
    n += 1
base = d.replace('panels_', '')+'_panels'; out = []
for i, g in enumerate(G):
    w = PdfWriter(); f = base+(f'_{i+1}of{len(G)}' if len(G) > 1 else '')+'.pdf'
    for p in g: w.append(PdfReader(p))
    w.write(f+'.part'); w.close(); assert len(PdfReader(f+'.part').pages) == len(g); os.replace(f+'.part', f); out.append(f); print(f, len(g), 'pages', *(re.search(r'_([A-P]\d+)\.pdf$', p)[1] for p in g), round(os.path.getsize(f)/1e6), 'MB')
for p in F: os.remove(p)
os.rmdir(d)
