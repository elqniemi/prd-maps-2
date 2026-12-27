"""Border between the fine wall tiles (1.6 m/px) and the coarse ones (wall_far, 3.2 m/px), used when the wall is put together.
soften(img, sides): the sharpness of a fine tile fades out towards the sides that touch coarse tiles, over BAND px; img uint8 h x w x 3, sides out of 'NSWE' and corners 'nw ne sw se'.
far(img): coarse tile enlarged to the fine grid and brought to the brightness of the fine tiles (DETAIL measured on ten tiles drawn in both sizes)."""
import numpy as np
from PIL import Image, ImageFilter
BAND = 900; DETAIL = 0.00105
def _ramp(n): return np.clip(1 - np.arange(n, dtype=np.float32) / BAND, 0, 1)
def weight(h, w, sides):
    k = np.zeros((h, w), np.float32); x, y = _ramp(w), _ramp(h)
    for s in sides:
        if s == 'W': k = np.maximum(k, x[None])
        elif s == 'E': k = np.maximum(k, x[None, ::-1])
        elif s == 'N': k = np.maximum(k, y[:, None])
        elif s == 'S': k = np.maximum(k, y[::-1, None])
        else:   # only the corner touches a coarse tile
            r = np.hypot(np.arange(w)[None] if s[1] == 'w' else np.arange(w)[None, ::-1], np.arange(h)[:, None] if s[0] == 'n' else np.arange(h)[::-1, None]); k = np.maximum(k, np.clip(1 - r / BAND, 0, 1).astype(np.float32))
    return k * k * (3 - 2 * k)
def soften(img, sides):
    if not sides: return img
    h, w = img.shape[:2]; I = Image.fromarray(img); b = np.asarray(I.resize((w // 2, h // 2), Image.BOX).resize((w, h), Image.LANCZOS), np.float32); k = weight(h, w, sides)[..., None]
    return np.clip(img * (1 - k) + b * k + 0.5, 0, 255).astype(np.uint8)
def far(img, night=False):
    """Fine detail comes out up to 2 per cent lighter at 3.2 m/px, calm water does not: by day the correction follows the local detail; by night the difference is 0.3 grey levels, none is made."""
    h, w = img.shape[:2]; b = np.asarray(Image.fromarray(img).resize((w * 2, h * 2), Image.LANCZOS), np.float32)
    if night: return np.clip(b + 0.5, 0, 255).astype(np.uint8)
    g = img.astype(np.float32).mean(2); d = np.abs(np.diff(g, axis=1, prepend=g[:, :1])); q = Image.fromarray(d).resize((w // 32, h // 32), Image.BOX).convert('F') if w >= 256 else Image.fromarray(d)
    k = 1 - DETAIL * np.minimum(np.asarray(q.resize((w * 2, h * 2), Image.BILINEAR)), 20); return np.clip(b * k[..., None] + 0.5, 0, 255).astype(np.uint8)
def sides(c, r, fine, coarse):
    """sides and corners of fine tile (c, r) that touch a place covered only by coarse tiles; fine, coarse = sets of tiles"""
    f = lambda a, b: (a, b) not in fine and (a // 2, b // 2) in coarse; o = [s for s, a, b in (('W', -1, 0), ('E', 1, 0), ('N', 0, -1), ('S', 0, 1)) if f(c + a, r + b)]
    return o + [s for s, a, b, p, q in (('nw', -1, -1, 'W', 'N'), ('ne', 1, -1, 'E', 'N'), ('sw', -1, 1, 'W', 'S'), ('se', 1, 1, 'E', 'S')) if f(c + a, r + b) and p not in o and q not in o]
