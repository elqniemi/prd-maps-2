"""Regenerates the class tables of docs/ground.md from classes.py + current counts."""
import sys,json,numpy as np; A='/home/user/prd-atlas'; sys.path.insert(0,A+'/src/ground'); from classes import *; from build import PT
D=A+'/data/derived/'; a=np.load(D+'ar_items.npy',mmap_mode='r');l=np.load(D+'ln_items.npy',mmap_mode='r');p=np.load(D+'pt_items.npy'); ca=np.bincount(a['cls'],minlength=256);cl=np.bincount(l['cls'],minlength=256);cp=np.bincount(p['cls'],minlength=256)
ln=[]; w=ln.append
w(open(A+'/src/ground/doc_head.md').read()); w('## Area classes (`ar_items.cls`)\n\n| cls | meaning | RGB | draw priority | count |\n|---|---|---|---|---|')
for k,(n,c,r) in AR.items(): w(f'| {k} | {n} | {c[0]},{c[1]},{c[2]} | {r} | {ca[k]} |')
w('\n## Line classes (`ln_items.cls`)\n\n| cls | meaning | RGB | default width oneway / two-way (m) | count |\n|---|---|---|---|---|')
for k,(n,c,x,y) in LN.items(): w(f'| {k} | {n} | {c[0]},{c[1]},{c[2]} | {x} / {y} | {cl[k]} |')
w('\n## Point classes (`pt_items.cls`)\n\n| cls | meaning | count |\n|---|---|---|')
for k,n in PT.items(): w(f'| {k} | {n} | {cp[k]} |')
open(A+'/docs/ground.md','w').write('\n'.join(ln)+'\n')
