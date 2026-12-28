"""python3 tilecheck.py NAME [OUT.png] : new tiles of one table (take.py) against the present ones, day and night. Lists every tile where a visible change (more than 24 of 255, at least 12 px together) lies outside the boxes
of the table; OUT.png shows these places, old beside new. Run it before the new tiles are taken over."""
import json, sys, os, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from take import A, NEW, grid
def main(n, out=None):
    d = json.load(open(f'{NEW}table_{n}.json')); g = grid(n); P = []; c = 0
    for k, T in d.items():
        for t, q in T.items():
            for f in q['copy']:
                if not f.endswith('.jpg'): continue
                c += 1; o = f'{A}out/tiles/{g}/{k}/{f}'
                if not os.path.exists(o): print('no old tile', k, f); continue
                a, b = (Image.open(v).convert('RGB') for v in (o, f'{NEW}{n}/{k}/{f}')); D = np.abs(np.asarray(a, 'i2')-np.asarray(b, 'i2')).max(2) > 24; L, _ = nd.label(D, np.ones((3, 3))); z = np.bincount(L.ravel()); B = q['night' if f.split('_')[0][-1] == 'n' else 'day']
                for i, s in enumerate(nd.find_objects(L), 1):
                    if z[i] < 12: continue
                    r = s[1].start, s[0].start, s[1].stop, s[0].stop
                    if not any(r[0] >= e[0]-2 and r[1] >= e[1]-2 and r[2] <= e[2]+2 and r[3] <= e[3]+2 for e in B): print('outside', k, f, r, 'px', int(z[i])); P.append((f, a, b, r))
    print(n, 'pictures', c, 'places outside', len(P))
    if out and P:
        m = Image.new('RGB', (4*330, -(-min(len(P), 80)//4)*180), 'white'); w = ImageDraw.Draw(m)
        for i, (f, a, b, r) in enumerate(P[:80]):
            x, y = (r[0]+r[2])//2, (r[1]+r[3])//2; q = max(80, (r[2]-r[0])//2+20, (r[3]-r[1])//2+20); X, Y = i % 4*330, i//4*180
            for j, v in enumerate((a, b)): m.paste(v.crop((x-q, y-q, x+q, y+q)).resize((160, 160)), (X+j*163, Y))
            w.text((X, Y+162), f'{f} {x} {y}', fill='black')
        m.save(out)
if __name__ == '__main__': main(*sys.argv[1:]) if len(sys.argv) > 1 else print(__doc__)
