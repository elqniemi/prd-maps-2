"""contact sheet of finished plates. usage: contact.py <out.jpg> <slug,slug,...> [columns] [cell width]"""
import sys
from PIL import Image
Image.MAX_IMAGE_PIXELS = None; R = '/home/user/prd-atlas/out/stations/'; out, S = sys.argv[1], sys.argv[2].split(','); n = int(sys.argv[3]) if len(sys.argv) > 3 else 4; w = int(sys.argv[4]) if len(sys.argv) > 4 else 1000; T = []
for s in S: a = Image.open(R+s+'.png'); a.draft('RGB', None); a = a.convert('RGB').reduce(max(1, a.width//w//2)); a.thumbnail((w, w)); T.append(a)
rows = [T[i:i+n] for i in range(0, len(T), n)]; H = [max(a.height for a in r)+24 for r in rows]; C = Image.new('RGB', (n*(w+16), sum(H)), 'white'); y = 0
for r, h in zip(rows, H):
    for i, a in enumerate(r): C.paste(a, (i*(w+16)+8, y+(h-a.height)//2))
    y += h
C.save(out, quality=90); print(C.size)
