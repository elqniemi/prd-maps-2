#!/bin/bash
# tiles.sh [suffix]: the whole sheet as 5x4 tiles, 150 dpi, small overlap -> data/t_<row><col>.png
D=$(cd "$(dirname "$0")/../data" && pwd)
pdftoppm -r 150 -png -singlefile $D/map$1.pdf $D/full$1
python3 - $1 <<'P'
import sys,os
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
s=sys.argv[1] if len(sys.argv)>1 else ''; D=os.path.join(os.getcwd(),'../data/')
im=Image.open(D+f'full{s}.png').convert('RGB'); W,H=im.size; k=150/25.4; w,h=W/5,H/4; m=6*k; print(W,H)
for r in range(4):
    for c in range(5): im.crop((int(max(c*w-m,0)),int(max(r*h-m,0)),int(min(c*w+w+m,W)),int(min(r*h+h+m,H)))).save(D+f't{s}_{r}{c}.png')
P
