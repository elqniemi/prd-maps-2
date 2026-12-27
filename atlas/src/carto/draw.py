"""Draws a display list (see docs/carto.md) with skia: transparent PNG tiles or vector PDF."""
import skia, math, lift
from text import font, col
def c4(c, night):
    h = (lift.hexa(col(c, night)) if night else col(c, night)).lstrip('#'); h = h if len(h) >= 6 else ''.join(x*2 for x in h); v = [int(h[i:i+2], 16) for i in range(0, len(h), 2)]; return skia.Color(*v[:3], v[3] if len(v) > 3 else 255)
def draw(cv, items, night=0):
    """items: iterable of primitive lists, already filtered; canvas unit = mm, y down. All halos first, so that no halo covers another text."""
    P = lambda c, w=0, dash=None: skia.Paint(AntiAlias=True, Color=c4(c, night), **(dict(Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kButt_Cap if dash else skia.Paint.kRound_Cap) if w else {}), **(dict(PathEffect=skia.DashPathEffect.Make(dash, 0)) if dash else {}))
    def H(c, w, s):
        p = P(c, w)
        if s > 8 and p.getAlphaf() < 1: p.setStyle(skia.Paint.kStrokeAndFill_Style)      # large translucent letters: the halo fills the inside too, or its inner edge shows through
        return p
    items = list(items)                                            # halos at type size 10, scaled, stroke in steps of 1/2: in a PDF all sizes then share the outlines
    for ps in items:
        for p in ps:
            if p[0] == 't' and p[8]:
                _, x, y, s, w, reg, t, c, hw, hc = p[:10]; cv.save(); cv.translate(x, y); cv.scale(s/10, s/10); cv.drawString(t, 0, 0, font(reg, w, 10.), H(hc, max(round(40*hw/s)/2, .5), s)); cv.restore()
            elif p[0] == 'g' and p[6]:
                _, s, w, reg, t, c, hw, hc, xy = p; e = 10/s; b = skia.TextBlob.MakeFromRSXform(t, [skia.RSXform(math.cos(a), math.sin(a), x*e, y*e) for x, y, a in xy], font(reg, w, 10.)); cv.save(); cv.scale(1/e, 1/e); cv.drawTextBlob(b, 0, 0, H(hc, max(round(40*hw/s)/2, .5), s)); cv.restore()
    for ps in items:
        for p in ps:
            k = p[0]
            if k == 't': _, x, y, s, w, reg, t, c = p[:8]; cv.drawString(t, x, y, font(reg, w, s), P(c))
            elif k == 'g':
                _, s, w, reg, t, c, hw, hc, xy = p; b = skia.TextBlob.MakeFromRSXform(t, [skia.RSXform(math.cos(a), math.sin(a), x, y) for x, y, a in xy], font(reg, w, s)); cv.drawTextBlob(b, 0, 0, P(c))
            elif k == 'r':                                          # x y w h radius fill stroke width dash
                _, x, y, w, h, r, f, st, sw, da = p; q = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
                if f: cv.drawRRect(q, P(f))
                if st: cv.drawRRect(q, P(st, sw, da))
            elif k == 'c':
                _, x, y, r, f, st, sw = p
                if f: cv.drawCircle(x, y, r, P(f))
                if st: cv.drawCircle(x, y, r, P(st, sw))
            elif k == 'l': _, c, w, pts = p; q = skia.Path(); q.addPoly([skia.Point(*a) for a in pts], False); cv.drawPath(q, P(c, w))
            elif k == 'p': _, f, st, sw, pts = p; q = skia.Path(); q.addPoly([skia.Point(*a) for a in pts], True); (st and cv.drawPath(q, P(st, sw))); f and cv.drawPath(q, P(f))
def raster(items, x0, y0, w, h, k, night=0):
    """window x0,y0 (mm), w × h px, k px per mm; returns RGBA uint8 array, straight alpha"""
    import numpy as np
    s = skia.Surface.MakeRaster(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)); cv = s.getCanvas(); cv.clear(0); cv.scale(k, k); cv.translate(-x0, -y0); draw(cv, items, night)
    a = np.empty((h, w, 4), 'u1'); s.readPixels(skia.ImageInfo.Make(w, h, skia.kRGBA_8888_ColorType, skia.kUnpremul_AlphaType), a, w*4, 0, 0); return a
