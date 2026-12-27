"""merge.py FOLDER [MB [PART]] : joins the panels of one edition (out/final/NAME/panels_…) into as few PDFs below MB (190) as possible, pages in order A1, A2 …; the single panels go when the parts are complete"""
import sys, os, glob, re
from pypdf import PdfWriter, PdfReader
from pypdf.generic import RectangleObject
MARK, BLEED = 10*72/25.4, 3*72/25.4                  # as in sheet.py
d = sys.argv[1].rstrip('/'); lim = float(sys.argv[2] if len(sys.argv) > 2 else 190)*1e6; F = sorted(glob.glob(d+'/*_[A-P][0-9]*.pdf'), key=lambda f: (f.rsplit('_', 1)[1][0], int(re.search(r'(\d+)\.pdf$', f)[1]))); G = [[]]; tot = sum(map(os.path.getsize, F)); n = int(tot//(lim*.97))+1
def stop(e): sys.exit(f'merge.py: {e} in {d}; nothing written')
F or stop('no pages'); glob.glob(d+'/*.part') and stop('an unfinished page (.part)')
N = {(m[1], int(m[2])) for m in (re.search(r'_([A-P])(\d+)\.pdf$', f) for f in F)}; Q = os.path.basename(d).replace('panels_', '')
if len(sys.argv) < 4:                                  # a whole edition: columns × rows of the sheet; PART: a section of the wall, any full rectangle
    from sheet import C, Sheet
    s = Sheet(max((k for k in C if Q.startswith(k+'_')), key=len)); c, r = (2, 2) if s.nc*s.nr == 1 else (s.nc, s.nr)
else: c, r = max(b for _, b in N)-min(b for _, b in N)+1, len({a for a, _ in N})
len(N) == len(F) == c*r or stop(f'{len(F)} pages instead of {c} × {r}')
while True:                                            # even parts
    G = [[]]; cap = tot/n*1.12
    for f in F:
        if G[-1] and sum(map(os.path.getsize, G[-1]))+os.path.getsize(f) > min(cap, lim*.98): G.append([])
        G[-1].append(f)
    if len(G) <= n: break
    n += 1
base = d.replace('panels_', '')+('_'+sys.argv[3] if len(sys.argv) > 3 else '')+'_panels'; out = []
for i, g in enumerate(G):
    w = PdfWriter(); f = base+(f'_{i+1}of{len(G)}' if len(G) > 1 else '')+'.pdf'
    for p in g: w.append(PdfReader(p))
    for q in w.pages:                                  # the print shop's software reads the sheet and the bleed from these boxes
        W, H = float(q.mediabox.width), float(q.mediabox.height); q.trimbox = RectangleObject((MARK, MARK, W-MARK, H-MARK)); q.bleedbox = RectangleObject((MARK-BLEED, MARK-BLEED, W-MARK+BLEED, H-MARK+BLEED)); q.artbox = q.trimbox
    w.write(f+'.part'); w.close(); assert len(PdfReader(f+'.part').pages) == len(g); os.replace(f+'.part', f); out.append(f); print(f, len(g), 'pages', *(re.search(r'_([A-P]\d+)\.pdf$', p)[1] for p in g), round(os.path.getsize(f)/1e6), 'MB')
    for p in g: os.remove(p)                               # part by part, so that the disk never holds the whole edition twice
os.rmdir(d)
