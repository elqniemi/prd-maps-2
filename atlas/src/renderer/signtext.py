"""Lettering of the signs for the renderer: outlines of every character in signs.parquet as distance fields.
out: data/derived/signs_glyph.npy u1[N,32,32] (128 = edge, 16 units per 1/32 em), signs_adv.npy f4[N] (advance in em),
signs_text.npy i2[T,14] glyph numbers per text id, -1 = end. Font: Noto Sans CJK Bold (SIL OFL 1.1)."""
import numpy as np, pandas as pd, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt
D = '/home/user/prd-atlas/data/derived/'; F = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'; NC = 14; S = 128
def main():
    p = pd.read_parquet(D + 'signs.parquet'); s = np.load(D + 'signs.npy', mmap_mode='r'); used = np.zeros(len(p), bool); t = np.asarray(s['tid']); used[t[t >= 0]] = True
    fonts = {k: ImageFont.truetype(F, S, index=k, layout_engine=ImageFont.Layout.BASIC) for k in (2, 3)}; idx = {}; gl = []; adv = []; out = np.full((len(p), NC), -1, 'i2')
    def glyph(c, k):
        if (c, k) in idx: return idx[c, k]
        f = fonts[k]; im = Image.new('L', (S + 32, S + 32), 0); w = f.getlength(c); ImageDraw.Draw(im).text(((S - w) / 2 + 16, 16 - S * .24), c, font=f, fill=255)
        a = np.asarray(im) > 127; d = np.where(a, edt(a) - .5, .5 - edt(~a)) if a.any() else np.full(a.shape, -99.); d = d[16:-16, 16:-16]; q = d.reshape(32, 4, 32, 4).mean((1, 3)) / 4
        idx[c, k] = len(gl); gl.append(np.clip(np.round(128 + 16 * q), 0, 255).astype('u1')); adv.append(w / S); return idx[c, k]
    for i in np.flatnonzero(used):
        r = p.iloc[i]; x = (r.zh or '').strip() if isinstance(r.zh, str) else ''; x = x or ((r.en or '').strip() if isinstance(r.en, str) else '')
        # a name that does not fit is not cut off: the board stays plain
        if 0 < len(x) <= NC: out[i, :len(x)] = [glyph(c, 3 if r.region in (1, 2) else 2) for c in x]
    for n, a in (('signs_glyph', np.array(gl)), ('signs_adv', np.array(adv, 'f4')), ('signs_text', out)):
        np.save(D + n + '.tmp.npy', a); os.replace(D + n + '.tmp.npy', D + n + '.npy')
    print(len(gl), 'glyphs', int((out[:, 0] >= 0).sum()), 'texts of', int(used.sum()))
if __name__ == '__main__': main()
