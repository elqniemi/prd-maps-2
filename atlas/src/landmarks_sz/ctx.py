"""python ctx.py lon lat r out.png  -> labelled footprint plan for identification (also prints a table)."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
import geo
def draw(lon, lat, r, out, W=1300, parts=True, minA=80):
    x0, y0 = map(float, geo.ll2xy(lon, lat)); s = W/(2*r)
    im = Image.new("RGB", (W, W), "white"); d = ImageDraw.Draw(im); T = lambda c: [((x-x0+r)*s, (r-(y-y0))*s) for x, y in c]
    f = ImageFont.load_default(13); L = geo.around(lon, lat, r*1.15); rows = []
    for b in L:
        if b['g'].area < minA: continue
        for p in getattr(b['g'], 'geoms', [b['g']]):
            h = b['h'] or (b['fl'] or 0)*4; c = 255-int(min(h, 400)/400*170)-15
            d.polygon(T(p.exterior.coords), fill=(c, c, 255), outline=(60, 60, 60))
            for i in p.interiors: d.polygon(T(i.coords), fill="white", outline=(60, 60, 60))
        if parts and b['hp']:
            for q in geo.parts(b['id']):
                for p in getattr(q['g'], 'geoms', [q['g']]): d.line(T(p.exterior.coords), fill=(220, 40, 30), width=1)
    for b in L:
        if b['g'].area < minA: continue
        c = b['g'].centroid; X, Y = T([(c.x, c.y)])[0]; d.text((X-14, Y-6), b['id'][:4], fill=(150, 0, 0), font=f)
        m = b['g'].minimum_rotated_rectangle; k = np.array(m.exterior.coords) if m.geom_type == 'Polygon' else np.zeros((5, 2)); e = k[1:]-k[:-1]; l = np.hypot(*e.T)
        ang = np.degrees(np.arctan2(e[np.argmax(l[:2])][1], e[np.argmax(l[:2])][0])) % 180
        rows.append((-(b['g'].area), f"{b['id'][:8]} {b['n'] or ''} h={b['h']} fl={b['fl']} parts={b['hp']} A={b['g'].area:.0f} {max(l[:2]):.0f}x{min(l[:2]):.0f}@{ang:.0f} pos=({c.x-x0:.0f},{c.y-y0:.0f})"))
    st = 10**int(np.log10(r)); d.line([(20, W-20), (20+st*s, W-20)], fill="black", width=3); d.text((20, W-40), f"{st} m", fill="black", font=f)
    im.save(out); rows.sort(); print("\n".join(x for _, x in rows[:70]))
if __name__ == "__main__": draw(float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
