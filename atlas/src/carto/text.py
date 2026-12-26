"""Fonts, text widths, colour tokens. One family: Noto Sans CJK (its Latin is Source Sans); HK forms in Hong Kong and Macau, SC forms on the mainland."""
import skia, functools
_F = '/usr/share/fonts/opentype/noto/NotoSansCJK-%s.ttc'
@functools.lru_cache(None)
def face(reg, w): return skia.Typeface.MakeFromFile(_F % {'B': 'Bold', 'M': 'Medium', 'R': 'Regular'}[w], 4 if reg else 2)
@functools.lru_cache(None)
def _f100(reg, w): f = skia.Font(face(reg, w), 100); f.setHinting(skia.FontHinting.kNone); f.setSubpixel(True); f.setLinearMetrics(True); return f
@functools.lru_cache(400000)
def adv(t, reg, w): return tuple(a/100 for a in _f100(reg, w).getWidths(_f100(reg, w).textToGlyphs(t)))
def width(t, size, reg, w): return size*sum(adv(t, reg, w))
@functools.lru_cache(256)
def font(reg, w, size): f = skia.Font(face(reg, w), size); f.setHinting(skia.FontHinting.kNone); f.setSubpixel(True); f.setLinearMetrics(True); f.setEdging(skia.Font.Edging.kAntiAlias); return f
#            day                night
TOK = dict(ink=('#15191e', '#f1f3f5'), soft=('#4d555e', '#b4bcc6'), halo=('#ffffffe0', '#080b10e0'), plate=('#fffffff2', '#11151bf0'), edge=('#15191e', '#c9d0d8'),
    water=('#0f4a78', '#9ccbea'), park=('#1f5a2c', '#a5d6a0'), hill=('#5a3a1c', '#e2c49c'), hood=('#3a434c', '#c3ccd6'), area=('#0f1820c0', '#ffffffcc'), areah=('#ffffff6a', '#05080c90'), areags=('#ffffff40', '#00000000'), areawgs=('#ffffff18', '#00000000'), areag=('#ffffff1f', '#00000000'), areawg=('#ffffff0a', '#00000000'), areagn=('#00000000', '#05080c22'), areawgn=('#00000000', '#05080c18'), areagsn=('#00000000', '#05080c34'), areawgsn=('#00000000', '#05080c18'), none=('#00000000', '#00000000'), areaw=('#0b3a66b4', '#c4e4fac4'), calm1=('#ffffff38', '#05080c40'), calm2=('#ffffff8c', '#05080c80'), calm3=('#ffffff66', '#05080c70'), calm3w=('#ffffff30', '#05080c50'), areawh=('#ffffff3a', '#05080c60'), hoodh=('#ffffffa0', '#080b1090'), place=('#ffffff', '#ffffff'), city=('#0f1419', '#ffffff'), cityh=('#ffffffe8', '#05070ae0'), placeh=('#10161dc0', '#05070ae0'), white=('#ffffff', '#ffffff'), black=('#15191e', '#15191e'), exit=('#1b2026', '#1b2026'), exitb=('#ffffff', '#e8ecf0'), exith=('#1b202670', '#1b202670'), exithb=('#ffffffb0', '#e8ecf0a0'), whiteh=('#ffffffd8', '#ffffffd0'),
    mark=('#6f7a85', '#7f8a95'), markc=('#eef1f4', '#ccd3da'),      # marker of a station that is not open yet
    road_g=('#1d7a46', '#1d7a46'), road_y=('#f0c020', '#e2b51e'), road_r=('#c8372d', '#c8372d'), road_b=('#1f5f9e', '#1f5f9e'))
for _k in ('ink', 'soft', 'park', 'water', 'hill', 'place'): TOK[_k+'l'] = tuple(v+'d0' for v in TOK[_k])
for _k in ('hood', 'hill'): TOK[_k+'x'] = tuple(v+'b0' for v in TOK[_k])      # one step fainter
TOK['hoodxh'] = ('#ffffff70', '#080b1070'); TOK['halol'] = ('#ffffffb8', '#080b10b0'); TOK['placehl'] = ('#10161d90', '#05070ab0')
def _dim(v, f=.6): return '#'+''.join(f'{round(int(v[i:i+2], 16)*f):02x}' for i in (1, 3, 5))+v[7:]
TOK['placem'] = (TOK['place'][0], _dim(TOK['place'][1], .8))      # quarters on the large sheets
for _k in ('ink', 'soft', 'park', 'water', 'hill', 'place', 'hood', 'white', 'whiteh', 'exit', 'exith', 'exitb', 'exithb', 'inkl', 'softl', 'parkl', 'waterl', 'hilll', 'placel', 'hoodx', 'hillx'):
    if _k in TOK: TOK[_k+'q'] = (TOK[_k][0], _dim(TOK[_k][1]))      # small names on the large sheets: at night 60 % as bright, by day the same
def col(c, night=0): return TOK[c][night] if c in TOK else c
def lum(h): h = h.lstrip('#'); h = h if len(h) >= 6 else ''.join(x*2 for x in h); r, g, b = (int(h[i:i+2], 16)/255 for i in (0, 2, 4)); return .2126*r**2.2+.7152*g**2.2+.0722*b**2.2
def on(h): return 'white' if lum(h) < .42 else 'black'
def full(h): return h if len(h) != 4 else '#'+''.join(x*2 for x in h[1:])
