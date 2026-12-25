"""compose.py labels.jsonl mode night planned picture.jpg x0 y0 k out.jpg : one composite for review; compose.sel selects the labels of an edition"""
import json, sys, numpy as np
from PIL import Image
from draw import raster
BIT = dict(L=1, L0=2, R=4, R0=8)
def sel(labels, mode, planned):
    for o in labels:
        if o['m'] & BIT[mode] and (planned or not o['pl'] == 1) and not (planned and o['pl'] == 2): yield o
if __name__ == '__main__':
    f, mode, night, pl, pic, x0, y0, k, out = sys.argv[1:]; O = [json.loads(l) for l in open(f)]; im = Image.open(pic).convert('RGB'); a = raster([o['p'] for o in sel(O, mode, int(pl))], float(x0), float(y0), *im.size, float(k), int(night)); im.paste(Image.fromarray(a[..., :3]), (0, 0), Image.fromarray(a[..., 3])); im.save(out, quality=92)
