"""Plate layout: the rendered cut-away plus vector typography -> PDF and PNG. All positions are projected from the station data."""
import pymupdf as fitz, json, os, io, numpy as np, shapely, re
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from mesh import *; from build import lcol, rail_phys; from lines import HK
A = '/home/user/prd-atlas/'; FD = A+'data/raw/stations/fonts/'
def fonts():
    """one family for both scripts: Noto Sans CJK (its Latin is a humanist sans)"""
    if not hasattr(fonts, 'f'):
        os.makedirs(FD, exist_ok=True); fonts.f = {}
        for reg in ('HK', 'SC'):
            for w in ('Regular', 'Medium', 'Bold'):
                p = f'{FD}NotoSansCJK{reg}-{w}.otf'
                if not os.path.exists(p):
                    from fontTools.ttLib import TTCollection
                    c = TTCollection(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc'); n = {'HK': 'Noto Sans CJK HK', 'SC': 'Noto Sans CJK SC'}[reg]; next(f for f in c.fonts if f['name'].getDebugName(1).startswith(n)).save(p)
                fonts.f[reg, w[0]] = (p, fitz.Font(fontfile=p))
    return fonts.f
def zhn(t):
    """official storey names with an English line name inside the Chinese text"""
    for a, b in (('IslandLine', '港島綫'), ('Island Line', '港島綫'), ('TsuenWan Line', '荃灣綫'), ('Tsuen Wan Line', '荃灣綫'), ('TsuenWanLine', '荃灣綫')): t = t.replace(a, b)
    return t
INK, SOFT, HAIR = (.10, .12, .14), (.36, .39, .42), (.55, .58, .60)
def rgb(c): return tuple(int(c.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4))
def lum(c): r, g, b = rgb(c); return .299*r+.587*g+.114*b
class Page:
    def __init__(s, w, h, reg='HK', dark=False, sub=None):
        s.chars = {}; s.sub = sub; s.doc = fitz.open(); s.p = s.doc.new_page(width=w, height=h); s.w, s.h = w, h; s.F = fonts(); s.reg = reg; s.occ = []; s.cross = []; s.box = []; s.log = []; s.exits = set(); s.plats = set(); s.dark = dark; s.used = set(); s.ink = (.93, .94, .95) if dark else INK; s.soft = (.68, .71, .75) if dark else SOFT; s.hair = (.50, .54, .60) if dark else HAIR
        if dark: s.p.draw_rect(s.p.rect, color=None, fill=(.030, .038, .055))
    def fn(s, w):
        n = f'{s.reg}{w}'
        if n not in s.used: s.p.insert_font(fontname=n, fontbuffer=s.sub[w]) if s.sub else s.p.insert_font(fontname=n, fontfile=s.F[s.reg, w][0]); s.used.add(n)
        return n
    def tw(s, t, z, w='R'): return s.F[s.reg, w][1].text_length(t, z)
    def text(s, x, y, t, z, w='R', col=None, al=0, morph=None, halo=0.):
        """baseline text; al 0 left 1 centre 2 right"""
        if not t: return
        x -= s.tw(t, z, w)*al/2; s.chars.setdefault(w, set()).update(t)
        if s.sub is None: return
        if morph is None: s.log.append((x, y-.70*z, x+s.tw(t, z, w), y+.02*z, t))
        k = {} if morph is None else dict(morph=morph); n = s.fn(w); col = col or s.ink
        if halo: s.p.insert_text((x, y), t, fontsize=z, fontname=n, color=(.03, .04, .055) if s.dark else (1, 1, 1), fill=(.03, .04, .055) if s.dark else (1, 1, 1), render_mode=2, border_width=halo/z, **k)
        s.p.insert_text((x, y), t, fontsize=z, fontname=n, color=col, **k)
    def free(s, r, pad=1.5):
        x0, y0, x1, y1 = r[0]-pad, r[1]-pad, r[2]+pad, r[3]+pad; return x0 > 4 and y0 > 4 and x1 < s.w-4 and y1 < s.h-4 and not any(x0 < c and a < x1 and y0 < d and b < y1 for a, b, c, d in s.box)
    def take(s, r): r = fitz.Rect(r); s.occ.append(r); s.box.append(tuple(r))
def fronted(S, V, p, z):
    """does a house stand between the point and the viewer? (mainland plates)"""
    if S.get('reg') != 'SC' or not S.get('front'): return False
    if 'hull' not in S: S['hull'] = [(Polygon(c), shapely.MultiPoint(np.array([V.uv(V.world(np.array([[*q, a, v]])))[0] for q in c for v in (0., h)])).convex_hull) for c, a, h in S['front']]
    u = Point(V.uv(V.world(np.array([[p[0], p[1], z, 0.]])))[0]); return any(h.contains(u) and c.distance(LineString([p[:2], np.asarray(p[:2])-V.fh[:2]*400])) < .01 for c, h in S['hull'])
def covered(S, V, p, z):
    """is a point under the roof, the hall floor or the track deck of a large main-line station?"""
    return fronted(S, V, p, z) or bool(S.get('covers')) and any(k > z+2 and shapely.contains_xy(g, *V.uv(V.world(np.array([[p[0], p[1], z, 0.]])))[0]) for k, g in S['covers'])
HAN = '一二三四五六七八九十'
def numbers(E):
    """platform numbers in order; main-line platforms are numbered in characters"""
    k = lambda n: (0, HAN.index(n)+1, n) if n in HAN else (0, int(n), n) if n.isdigit() else (1, 0, n)
    return sorted({str(e['no']) for e in E if e['no']}, key=k)
def arabic(t): return re.sub('[一二三四五六七八九十]', lambda m: str(HAN.index(m[0])+1), t)
def hidden(S, V, p, l):
    """is a point on storey l covered by the remaining floor of a storey above?"""
    cot = V.E/np.tan(np.radians(V.phi)); z0 = S.get('ground_z', 0.); gd = S.get('gnd'); return covered(S, V, p, l['z']) or gd is not None and l['z'] < z0-2.5 and any(shapely.contains_xy(gd, *(p-V.fh[:2]*(z0+d-l['z'])*cot)) for d in (-1., 1.)) or any(a['z'] > l['z']+2 and shapely.contains_xy(a.get('kept', Polygon()), *(p-V.fh[:2]*(a['z']-l['z'])*cot)) for a in S['levels'])
def behind(S, V, p, l):
    """is a point on storey l covered by stairs, escalators or the canopy of an exit that stand higher in front of it?"""
    cot = V.E/np.tan(np.radians(V.phi)); t = np.arange(0., 45., .5); X = np.asarray(p)[:2]-V.fh[:2]*t[:, None]*cot; z = l['z']+t
    for c in S.get('conn', []):
        q = np.asarray(c['p'], float)
        if q[:, 2].max() < l['z']-.5: continue
        for a, b in zip(q[:-1], q[1:]):
            d = b[:2]-a[:2]; L = d@d
            if L < .01: continue
            f = ((X-a[:2])@d/L).clip(0, 1); w = np.hypot(*(X-a[:2]-f[:, None]*d).T); h = z-(a[2]+f*(b[2]-a[2]))
            if ((w < c.get('w', 2.)/2+.4) & (h > -1.) & (h < 2.6)).any(): return True
    for m in S['levels']:
        for x in m['exits']:
            s = x.get('street', m['z'])
            if s > l['z']+1.5 and ((np.hypot(*(X-np.array(x['xy'][:2])).T) < 3.6) & (z > s-.5) & (z < s+3.4)).any(): return True
    return False
def masked(S, V, p, l, h=1.2, wall=2.6):
    """is a point h above storey l covered by a storey above or by its walls?"""
    cot = V.E/np.tan(np.radians(V.phi)); return covered(S, V, p, l['z']) or any(a['z'] > l['z']+2 and any(shapely.contains_xy(a.get('kept', Polygon()).buffer(.4), *(p-V.fh[:2]*(a['z']-l['z'])*cot-V.fh[:2]*(k-h)*cot/V.E)) for k in np.arange(0, wall+.1, .4)) for a in S['levels'])
def trad(t, reg):
    """traditional characters on Hong Kong plates, also where the rail module keeps a mainland spelling"""
    if reg != 'HK' or not t: return t
    if not hasattr(trad, 'c'): from opencc import OpenCC; trad.c = OpenCC('s2hk')
    return trad.c.convert(t)
THROUGH = {'EAL': ('上水', '羅湖', '落馬洲', ('金鐘', 'Admiralty'))}      # branch mapped as a line of its own, served by trains from the main line: branch-off, terminus of the main line, terminus of the branch, other terminus of both
from equip import FULL
def leaving(S):
    """departures (line, bearing, terminus) of the rail module for this station; trains to several termini that share the track have one entry"""
    R = rail_phys()
    if R is None: return [], {}
    r = R[3]; L = {l['id']: l for l in r['lines']}; out = []; seen = set()
    for s in sorted(r['stations'], key=lambda s: np.hypot(s['xy'][0]-S['ox'], s['xy'][1]-S['oy'])):
        if np.hypot(s['xy'][0]-S['ox'], s['xy'][1]-S['oy']) > 420: break
        new = {l['line'] for l in s['lines']}-seen; seen |= new
        for l in s['lines']:
            if l.get('status', 'O') != 'O' or l['line'] not in new: continue
            for q in l.get('leaving', []):
                if q.get('status', 'O') != 'O': continue
                q = dict(q); t = [(q.get('term_zh') or '', q.get('term_en') or '')]; th = THROUGH.get(l['line'])
                if th and t[0][0] == th[1]:                            # the branch leaves the main line further on
                    p = r['paths'][q['path']]['stations']; Z = {x['id']: x for x in r['stations']}; z = [Z[i]['zh'] for i in p]; z = z if z[-1] == th[1] else z[::-1]
                    if s['zh'] in z and z.index(s['zh']) < z.index(th[0]): t.append(next((x['zh'], x['en']) for x in r['stations'] if x['zh'] == th[2] and any(v['line'] == l['line'] for v in x['lines'])))
                if th and t[0][0] == th[0]: t = [th[3]]
                if S.get('reg') == 'SC': t = [FULL.get(x[0], x) for x in t]
                same = next((o for o in out if o[0] == l['line'] and o[1].get('next') == q.get('next') and q.get('next')), None)
                if same: same[1]['terms'] += [x for x in t if x not in same[1]['terms'] and any(x)]
                else: q['terms'] = t; out.append((l['line'], q, np.array(q['xy'][:2])-(S['ox'], S['oy'])))
    return out, L
def reduce(src, ch, renum=False):
    from fontTools import subset; from fontTools.ttLib import TTFont
    f = TTFont(src); o = subset.Options(); o.layout_features = []; o.retain_gids = not renum; o.notdef_outline = True; o.name_IDs = [1, 2, 4, 6]; q = subset.Subsetter(o); q.populate(unicodes=[ord(c) for c in ch]+[32]); q.subset(f); b = io.BytesIO(); f.save(b)
    if renum:                                                          # CIDs follow the new glyph numbers: the PDF addresses glyphs by number
        f = TTFont(io.BytesIO(b.getvalue()), lazy=True); t = f['CFF '].cff.topDictIndex[0]
        if hasattr(t, 'ROS'):
            old = list(t.charset); new = ['.notdef']+[f'cid{i:05d}' for i in range(1, len(old))]; cs = t.CharStrings; cs.charStrings = {n: cs.charStrings[o] for o, n in zip(old, new)}; t.charset = new; cs.charset = new; b = io.BytesIO(); f.save(b, reorderTables=False)
    return b.getvalue()
def stock(reg, w, ch):
    """small working font with the characters met so far; the full CJK font is only opened for new ones"""
    p = f'{FD}stock-{reg}-{w}'; have = set(json.load(open(p+'.json'))) if os.path.exists(p+'.json') and os.path.exists(p+'.otf') else set()
    if ch <= have: return p+'.otf'
    if not have:                                                       # every name of the station data
        import glob
        for f in glob.glob(A+'data/stations/*.json'): have |= {c for c in open(f, encoding='utf8').read() if ord(c) > 126 and c.isprintable()}
        have |= {chr(c) for c in range(32, 127)}
    have |= ch; b = reduce(fonts()[reg, w][0], have, True); t = f'{p}.{os.getpid()}'; open(t, 'wb').write(b); os.replace(t, p+'.otf'); json.dump(sorted(have), open(t, 'w')); os.replace(t, p+'.json'); return p+'.otf'
def cut_fonts(P):
    """fonts reduced to the characters on the page"""
    return {w: reduce(stock(P.reg, w, ch), ch) for w, ch in P.chars.items()}
def credit(S):
    osm = '© OpenStreetMap contributors (ODbL)'
    if S.get('op') == 'mtr' or S.get('reg') == 'HK': return 'Hong Kong map data from CSDI Portal (portal.csdi.gov.hk) and DATA.GOV.HK, © The Government of the HKSAR (Lands Department, Highways Department, Transport Department, LCSD); '+osm
    return osm+'; buildings: GlobalBuildingAtlas (CC BY-NC 4.0)'
def wrap(t, n):
    """at most n characters per line, broken at spaces, brackets and slashes"""
    out = ['']
    for w in re.findall(r'[^ (/]*[ (/]|[^ (/]+$', t.replace('(', ' (')) or [t]:
        if w in ('(', ' (') : out[-1] += w; continue
        if len(out[-1])+len(w.rstrip()) > n and out[-1].strip(' ('): k = out[-1].endswith('('); out[-1] = out[-1][:-1] if k else out[-1]; out.append(('(' if k else '')+w)
        else: out[-1] += w
    return [re.sub(r' +', ' ', o).strip() for o in out if o.strip()] or ['']
def fmt(d): return '0 m' if abs(d) < .05 else f'{d:+.1f} m'.replace('-', '−')
def lettered(S):
    """stairs that reach the street at an exit mapped in OpenStreetMap which the station data lacks (table of all exits): its letter"""
    X = [x for l in S['levels'] for x in l['exits']]; top = [np.asarray(max(c['p'], key=lambda q: q[2]), float) for c in S.get('conn', [])]; g = S.get('ground_z', 0.); L = [l for l in S['levels'] if l['exits']]
    top = [t for t in top if g-2.5 < t[2] < g+6 and not any(np.hypot(*(t[:2]-x['xy'][:2])) < 9 for x in X)]
    if not top or not L: return
    import pyarrow.parquet as pq
    for e in pq.read_table(A+'data/derived/entrances.parquet', columns=['x', 'y', 'ref']).to_pylist():
        c = np.array([e['x']-S['ox'], e['y']-S['oy']]); n = str(e['ref'] or '').upper()
        if re.fullmatch('[A-Z][0-9]?', n) and np.abs(c).max() < 900 and any(np.hypot(*(t[:2]-c)) < 4 for t in top) and not any(x['no'] == n for x in X): L[-1]['exits'].append(dict(no=n, xy=c, street=float(next(t[2] for t in top if np.hypot(*(t[:2]-c)) < 4)))); X.append(L[-1]['exits'][-1])
def apart(S, l, far=150.):
    """platforms at one height but far apart (two metro stations below one railway station) get a label each"""
    if l.get('open') or not l['edges']: return [l]
    if (k := (id(l), 'apart')) in SEEN_: return SEEN_[k]
    c = [q for q in polys(l['poly'].buffer(far/2)) if any(e['g'].distance(q) < 1 for e in l['edges'])]; near = lambda e: int(np.argmin([e['g'].distance(q) for q in c]))
    SEEN_[k] = [l] if len(c) < 2 else [{**l, 'poly': MultiPolygon(polys(l['poly'].intersection(q))), 'edges': [e for e in l['edges'] if near(e) == i], 'exits': l['exits'] if not i else []} for i, q in enumerate(c)]; return SEEN_[k]
def storeys(S, zref):
    """rows of the storey column, highest first: (levels, zh, en, height). Street exits of about the same height share a row"""
    sc = S.get('op') != 'mtr' and S.get('reg') != 'HK'; out, gr, L = [], [], sorted(S['levels'], key=lambda l: -l['z']); cl = lambda t: re.sub(r'\s+', ' ', t or '').strip()
    if sc: L = [q for l in L for q in apart(S, l)]
    for l in L:
        if l.get('step') or (l['edges'] and all(e.get('shut') for e in l['edges'])): continue                                     # part of a storey at another height, no name of its own
        zh, en = zhn(cl(l['zh'])), cl(l['en'])
        if l['poly'].area < 100 and not l['edges'] and not l['exits']:
            if re.match(r'^Exit.*Ground Level$', en) and gr and gr[-1][-1]['z']-l['z'] < 1.2 and gr[-1][0]['z']-l['z'] < 2.6: gr[-1].append(l)
            continue
        if re.fullmatch('Platform( Level)?', en) and l['poly'].area < 150 and not l['edges'] and any(m['edges'] for m in S['levels']): continue      # landings that the survey files under the name of the platform
        if re.match(r'^Exit.*Ground Level$', en):
            if gr and gr[-1][-1]['z']-l['z'] < 1.2 and gr[-1][0]['z']-l['z'] < 2.6: gr[-1].append(l)
            else: gr.append([l])
            continue
        s = next((r for r in out if abs(r[0][0]['z']-l['z']) < .3 and not (l['edges'] and r[0][0]['edges']) and re.sub(r'^Exit.*? (?=Mezz|Conc|Ground|Lower|Upper)', '', r[2]) == re.sub(r'^Exit.*? (?=Mezz|Conc|Ground|Lower|Upper)', '', en)), None)
        if s: s[0].append(l); s[1] = re.sub(r'^.*出口\s*', '', s[1]); s[2] = re.sub(r'^Exit.*? (?=Mezz|Conc|Ground|Lower|Upper)', '', s[2]); continue
        out.append([[l], zh, en])
    for g in gr:
        no = [n for l in g for n in ([x['no'] for x in l['exits']] or re.findall(r'\b[A-Z][0-9]?\b', l['en'].replace('Exit', '').replace('Ground Level', '')))]; no = sorted(dict.fromkeys(no)); k = bool(no) and len(no) <= 3 or len(gr) > 1 and len(no) <= 4
        out.append([g, ('、'.join(no)+'出口 地面') if k else '地面', (f"Exit {no[0]}" if len(no) == 1 else 'Exits '+', '.join(no))+' Ground Level' if k else 'Ground Level'])
    ed = lambda r: any(l['edges'] for l in r[0]); same_ = []
    for r in list(out):                                                # storeys that share a name in the survey: the platform keeps it, two platforms get their number, halls share a row
        T = [q for q in out if q is not r and q[1:] == r[1:]]
        if not T or not any(q is r for q in out): continue
        if ed(r) and re.search('latform', r[2]) and all(ed(q) for q in T):
            if any(re.search('[0-9]', q[1]) for q in [r]+T): continue
            for q in [r]+T: n = '、'.join(numbers(e for l in q[0] for e in l['edges'])); q[1] += f' {n}號' if n and not sc else f' {n}号' if n else ''; q[2] = (q[2] if '、' in n or not n else re.sub('Platforms$', 'Platform', q[2]))+(f' {arabic(n)}'.replace('、', ', ') if n else '')
        elif re.search('latform', r[2]) and (ed(r) or any(ed(q) for q in T)): out = [q for q in out if q[1:] != r[1:] or ed(q)]
        elif not ed(r): r[0] = sorted(sum([q[0] for q in T], r[0]), key=lambda l: -l['z']); out = [q for q in out if q is r or not any(q is t for t in T)]
    for r in out:                                                      # two lines that both count their platforms from 1: the line stands before it
        if ed(r) and sum(q[1:] == r[1:] for q in out) > 1: same_.append((r, sorted({e['line'] for l in r[0] for e in l['edges'] if e['line']})))
    for r, ln in same_:
        q = leaving(S)[1].get(ln[0], {}) if len(ln) == 1 and sc else {}
        if q.get('zh'): z_, e_ = q['zh'], q.get('en', ''); r[1] = f'{z_} {r[1]}'; r[2] = f'{e_} {r[2]}'
    out.sort(key=lambda r: -r[0][0]['z']); res = []
    for g, zh, en in out:
        a, b = g[0]['z']-zref, g[-1]['z']-zref; pn = numbers(e for l in g for e in l['edges']) if not re.search('latform', en) else []; res.append((g, wrap(zh, 13)+(['、'.join(pn)+('号站台' if sc else '號月台')] if pn else []), wrap(en, 34)+([('Platforms ' if len(pn) > 1 else 'Platform ')+arabic(', '.join(pn))] if pn else []), fmt(a) if a-b < .35 else f'{b:+.1f} … {a:+.1f} m'.replace('-', '−'), *([1] if any(g is x for x in gr) else [])))
    return res
def spread(y, gap):
    y = [float(v) for v in y]
    for i in range(1, len(y)): y[i] = max(y[i], y[i-1])
    for _ in range(200):
        mv = 0
        for i in range(len(y)-1, 0, -1):
            m = (gap-(y[i]-y[i-1]))/2
            if m > .01: y[i] += m; y[i-1] -= m; mv = 1
        if not mv: break
    return y
def cross(a, b, c, d): f = lambda p, q, r: (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]); return f(a, b, c)*f(a, b, d) < 0 and f(c, d, a)*f(c, d, b) < 0
def spots(S, V, l, uv, n):
    """visible points along the edge of a storey, as page points"""
    c_ = SEEN_.setdefault(id(S), {}); k_ = id(l), n
    if k_ not in c_: c_[k_] = spots_(S, V, l, n)
    return [uv(*p, z) for p, z in c_[k_]]
SEEN_ = {}
def spots_(S, V, l, n):
    g = l.get('kept') if l.get('kept') is not None and not l['kept'].is_empty else l['poly']; f = unary_union([u['g'].buffer(0) for u in l['units'] if u['k'] == 'platform' or u['k'] in ('walk', 'other') and not (l['edges'] and any(x['k'] == 'platform' for x in l['units']))]+[Polygon()]).intersection(g); g = MultiPolygon(polys(f)) if f.area > 60 else g; e_ = unary_union([e['g'] for e in l['edges']]) if l['edges'] else None; n_ = g.intersection(e_.buffer(13)) if e_ is not None and not e_.is_empty else g; g = MultiPolygon(polys(n_)) if n_.area > 60 else g; P = polys(g)      # leaders end on the slab, those of a platform storey beside its platforms, not in the track or on a closed room
    if not P and S.get('reg') == 'SC' and l['exits']:                  # street level: any exit that is drawn and can be seen
        X = [e['xy'] for e in l['exits']]; T = np.array([max(c['p'], key=lambda q: q[2])[:2] for c in S.get('conn', [])] or [[1e9, 1e9]], float); D = [x for x in X if np.linalg.norm(T-x, axis=1).min() < 9 and not hidden(S, V, x, l)]; return [(x, l['z']) for x in D or [x for x in X if not hidden(S, V, x, l)] or X[:1]]
    if not P: return [(l['exits'][0]['xy'], l['z'])] if l['exits'] else []
    pts = np.concatenate([np.array(LineString(p.exterior.coords).segmentize(5).coords)[:, :2] for p in P]); cen = np.array(g.centroid.coords[0]); pts = pts+(cen-pts)*np.minimum(1.2/np.maximum(np.linalg.norm(cen-pts, axis=1), 1e-6), 1)[:, None]; pts = pts[np.argsort(-(pts@V.r[:2]))]; k = max(1, len(pts)//90); v = [p for p in pts[::k] if not hidden(S, V, p, l)]; v = [p for p in v if not behind(S, V, p, l)] or v; v = v[::max(1, len(v)//n)] if v else [pts[0], pts[-1]]
    return [(p, l['z']) for p in v]
def crossings(P, X):
    """pairs of leaders (point, label y) to one column that cut each other"""
    return [(i, j) for i in range(len(P)) for j in range(i) if cross(P[i][0], (X, P[i][1]), P[j][0], (X, P[j][1]))]
def sides(S, V, rows, uv0, W, H, lft, mids):
    """left column, middle or right column for every storey, changed only where leaders would cross. -> (left, middle)"""
    n = len(rows); a = [(-1 if any(r is q for q in lft) else 0 if any(r is q for q in mids) else 1) for r in rows]; memo = {}
    def one(sgn, ix):
        if (sgn, ix) not in memo: Q = [rows[i] for i in ix]; X = W+30. if sgn > 0 else -30.; P = anchors(S, V, Q, uv0, X, 38., 40., H+40., sgn); memo[sgn, ix] = len(crossings(P, X)), sum(abs(X-p[0]) for p, _ in P)/W, P
        return memo[sgn, ix]
    def cost(a):
        t = 0.
        for sgn in (1, -1):
            ix = tuple(i for i in range(n) if a[i] == sgn)
            if ix: c, d, _ = one(sgn, ix); t += 100*c+d
        return t+.9*sum(v == 0 for v in a)+(50 if not any(v > 0 for v in a) else 0)
    def bad(a): return any(one(s_, ix)[0] for s_ in (1, -1) for ix in [tuple(i for i in range(n) if a[i] == s_)] if ix)
    if not bad(a): return lft, mids
    best = cost(a)
    for _ in range(2*n):
        T = [(cost(b), b) for i in range(n) for v in (-1, 0, 1) if v != a[i] for b in [a[:i]+[v]+a[i+1:]]]
        c, b = min(T, key=lambda t: t[0])
        if c >= best-1e-6: break
        best, a = c, b
    return [r for r, v in zip(rows, a) if v < 0], [r for r, v in zip(rows, a) if v == 0]
def anchors(S, V, rows, uv, X, gap, y0, y1, sgn=1):
    """one visible point on every storey such that the leaders to the column at X keep their order. -> [(point, label y)]"""
    C = []
    for G, *_ in rows: C.append(sorted([q for l in G for q in spots(S, V, l, uv, max(4, 40//len(G)))], key=lambda p: -p[0]) if sgn > 0 else sorted([q for l in G for q in spots(S, V, l, uv, max(4, 40//len(G)))], key=lambda p: p[0]))
    def close_(q, yq, p, yp):
        """two leaders that end close together, or run close beside an end point, cannot be told apart"""
        f = lambda a, ya, b: abs(a[1]+(ya-a[1])*((b[0]-a[0])/(X-a[0]) if abs(X-a[0]) > 1 else 0)-b[1]) if (b[0]-a[0])*(X-a[0]) > 0 else 99.
        return 9.*max(0., 34-np.hypot(q[0]-p[0], q[1]-p[1]))+18.*max(0., 24-f(q, yq, p))+18.*max(0., 24-f(p, yp, q))
    ys = spread([c[0][1] for c in C], gap); best = None
    for _ in range(6):
        ys = [min(max(y, y0+i*gap), y1-(len(ys)-1-i)*gap) for i, y in enumerate(ys)]; cost = [[abs(p[1]-ys[0])+.45*abs(X-p[0]) for p in C[0]]]; back = []
        for i in range(1, len(C)):
            r, b = [], []
            for p in C[i]:
                k = [cost[-1][j]+(4000 if cross(q, (X, ys[i-1]), p, (X, ys[i])) else 0)+(60 if q[1] > p[1] else 0)+close_(q, ys[i-1], p, ys[i]) for j, q in enumerate(C[i-1])]; j = int(np.argmin(k)); b.append(j); r.append(k[j]+abs(p[1]-ys[i])+.45*abs(X-p[0]))
            cost.append(r); back.append(b)
        j = int(np.argmin(cost[-1])); pick = [j]
        for b in back[::-1]: j = b[j]; pick.append(j)
        P = [C[i][j] for i, j in enumerate(pick[::-1])]; val = min(cost[-1])
        if best is None or val < best[0]: best = (val, P, list(ys))
        ys = spread([p[1] for p in P], gap)
    return list(zip(best[1], best[2]))
def check(S, P, im):
    """hits of the automatic check of a finished page: writing over writing or off the page, exits of the survey without a sign, holes in the block; from audit.py: platforms hidden by earth, walls or city, houses with missing walls"""
    from scipy import ndimage as nd
    T = P.log; h = dict(slug=S['slug'], night=P.dark, cross=len(P.cross), overlap=[], page=[], exits=[], holes=[], floors=(S.get('audit') or ([], []))[0], walls=(S.get('audit') or ([], []))[1])
    for i, a in enumerate(T):
        if a[0] < 6 or a[1] < 6 or a[2] > P.w-6 or a[3] > P.h-6: h['page'].append(a[4])
        for b in T[:i]:
            if min(a[2], b[2])-max(a[0], b[0]) > .6 and min(a[3], b[3])-max(a[1], b[1]) > .6: h['overlap'].append([b[4], a[4]])
    al = {x['no'] for l in S['levels'] for x in l['exits'] if x['no'] and len(x['no']) <= 3}; al = {n for n in al if not (len(n) == 1 and any(o != n and o.startswith(n) for o in al))}; h['exits'] = sorted(al-P.exits); h['n_exits'] = len(al); h['platforms'] = sorted({e['no'] for l, e in S['tracks'] if e['no']}-P.plats) if S.get('tracks') else []
    import pyarrow.parquet as pq; E = pq.read_table(A+'data/derived/entrances.parquet', columns=['x', 'y', 'ref', 'station_near_en']).to_pylist(); near = {str(e['ref']).upper() for e in E if e['ref'] and e['station_near_en'] == S['en'] and abs(e['x']-S['ox'])+abs(e['y']-S['oy']) < 900}      # second source: exits mapped in OpenStreetMap
    h['mapped_only'] = sorted(r for r in near-P.exits-al if len(r) <= 3 and not any(o.startswith(r) for o in P.exits))
    m = np.asarray(im.getchannel('A').resize((im.width//4, im.height//4))) > 60; f = nd.binary_fill_holes(m) & ~m; lab, n = nd.label(f)
    if n:
        ar = np.bincount(lab.ravel())[1:]*16/im.width**2*1e6
        for j in np.flatnonzero(ar > 12): y, x = nd.center_of_mass(lab == j+1); h['holes'].append([round(float(x)/m.shape[1], 3), round(float(y)/m.shape[0], 3), round(float(ar[j]))])
    return h
DBG = False
def compose(S, V, R, I, img, out, **k):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; img = img if isinstance(img, Image.Image) else Image.open(img).convert('RGBA'); P = page(S, V, R, I, img, None, **{**k, 'png': None}); P = page(S, V, R, I, img, out, sub=cut_fonts(P), **k); d = '/home/user/prd-atlas/data/stations/check/'; os.makedirs(d, exist_ok=True); json.dump(check(S, P, img), open(d+S['slug']+('_night' if P.dark else '')+'.json', 'w'), ensure_ascii=False); return P
def page(S, V, R, I, img, out, dark=False, reg='HK', W=2384., png=None, sub=None):
    """img: RGBA file of the render; R: page mapping of the render; I: scene description"""
    if S.get('reg') == 'SC':
        for e in [e for l in S['levels'] for e in l['edges']]+[e for _, e in S.get('tracks', [])]: e['no'] = re.sub(r'(号?站台|号)$', '', str(e['no'])) if e['no'] else e['no']      # "3站台" in the source
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None; im = img if isinstance(img, Image.Image) else Image.open(img).convert('RGBA'); rows = storeys(S, float(I['zref'])) if S['q'] < 2 or S.get('reg') == 'SC' else []; rows = rows if S['q'] < 1 else [(r[0], r[1], r[2], '', *r[4:]) for r in rows if any(r[1])]; Q0 = Page(100, 100, reg); wid = lambda Q: max([max([Q0.tw(z[-1], 12.5, 'M')+10+Q0.tw(t, 11.5)]+[Q0.tw(v, 12.5, 'M') for v in z]+[Q0.tw(v, 10.) for v in e]) for _, z, e, t, *_ in Q] or [0])
    fx = lambda x, y, zb, zl=0.: (lambda q: np.array([(q[0]-R['u0'])/R['px']/im.width, (R['v0']-q[1])/R['px']/im.width]))(V.uv(V.world(np.array([[x, y, zb, zl]], float)))[0]); far = [max([p[0] for l in r[0] for p in spots(S, V, l, fx, 40)] or [1.]) for r in rows]; isx = lambda r: len(r) > 4; multi = sum(isx(r) for r in rows) > 1; keep = [not (multi and isx(r)) for r in rows]; far = [f for f, u in zip(far, keep) if u]; rows = [r for r, u in zip(rows, keep) if u]; lft = [r for r, f in zip(rows, far) if f < .43]; lft = lft if len(lft) < len(rows) else []; mids = [r for r, f in zip(rows, far) if .43 <= f < .62 and len(rows) > 3]; mids = mids if len(mids) < len(rows)-len(lft) else []; w0 = W-420.; lft, mids = sides(S, V, rows, lambda *q: fx(*q)*w0, w0, w0*im.height/im.width, lft, mids) if rows else (lft, mids); rgt_ = [r for r in rows if not any(r is q for q in lft+mids)]; xh = multi; wl = wid(rgt_); wL = wid(lft); mx, mr, top = (wL+44+96 if lft else 128.), wl+44+(66 if lft else 40), 58.; k = (W-mx-mr)/im.width; small = np.asarray(im.resize((im.width//16, im.height//16)))[..., 3] > 20; hh, ww = small.shape
    free = {('l', 't'): 0, ('r', 't'): 0, ('l', 'b'): 0, ('r', 'b'): 0}; bw = int(ww*.33)
    for (a, b) in free:                                                # how deep is the empty corner for a title block a third of the page wide
        q = small[:, :bw] if a == 'l' else small[:, -bw:]; q = q if b == 't' else q[::-1]; r = np.flatnonzero(q.any(1)); free[a, b] = (r[0] if len(r) else hh)*16*k
    head = 246.; cor = max(free, key=lambda c: free[c]+(6 if c == ('l', 't') else 0)); extra = max(0., head-free[cor]-(40 if cor[1] == 't' else 0)); top += extra if cor[1] == 't' else 0; Hp = top+im.height*k+56+(extra if cor[1] == 'b' else 0)+34
    P = Page(W, Hp, reg, dark, sub)
    if out: bg = Image.new('RGB', im.size, (8, 10, 14) if dark else (255, 255, 255)); bg.paste(im, (0, 0), im); b = io.BytesIO(); bg.save(b, 'JPEG', quality=94, subsampling=0); P.p.insert_image(fitz.Rect(mx, top, mx+im.width*k, top+im.height*k), stream=b.getvalue()); del bg
    uv = lambda x, y, zb, zl=0.: (lambda q: np.array([mx+(q[0]-R['u0'])/R['px']*k, top+(R['v0']-q[1])/R['px']*k]))(V.uv(V.world(np.array([[x, y, zb, zl]], float)))[0]); H = S['H']; ph = lambda z: 1/R['px']*k*z     # points per metre
    sm = lambda x, y: 0 <= int((y-top)/k/16) < hh and 0 <= int((x-mx)/k/16) < ww and small[int((y-top)/k/16), int((x-mx)/k/16)]
    # ---- title block
    nm_ = lambda l, L={}: (HK[l][0], HK[l][1]) if l in HK else (l, l); tw_ = 0.
    for l in S['lines']: tw_ += max(P.tw(nm_(l)[0], 12.5, 'M'), P.tw(nm_(l)[1], 9.5))+25
    tw_ = max(P.tw(S['zh'], 66., 'B'), P.tw(S['en'], 31, 'M'), min(tw_, W*.34)); x0 = mx if cor[0] == 'l' else max(W-mr-W*.30, W-60-tw_) if cor[1] == 't' or not rgt_ else W-mr-W*.30; y0 = 62. if cor[1] == 't' else Hp-60-head+30; zt = 66.; P.text(x0-3, y0+zt*.82, S['zh'], zt, 'B'); y = y0+zt*.82+44; P.text(x0, y, S['en'], 31, 'M'); y += 24
    zref = float(I['zref']); out_, L = leaving(S); xx = x0
    for l in S['lines']:
        q = L.get(l, {}); zh, en = (HK[l][0], HK[l][1]) if l in HK else (trad(q.get('zh', l), reg), q.get('en', '')); c = lcol(l, S); wz = P.tw(zh, 12.5, 'M'); we = P.tw(en, 9.5); w = max(wz, we)+18
        if xx+w > min(x0+W*.34, W-46.) and xx > x0: xx = x0; y += 42
        P.p.draw_rect(fitz.Rect(xx, y, xx+w, y+34), color=None, fill=rgb(c), radius=.10); tc = (1, 1, 1) if lum(c) < .66 else INK; P.text(xx+9, y+15, zh, 12.5, 'M', tc); P.text(xx+9, y+27.5, en, 9.5, 'R', tc); xx += w+7
    P.take(fitz.Rect(x0-10, y0-10, x0+W*.34, y+48))
    # ---- storeys: one column beside the block, highest first
    for sgn, Q in ((1, rgt_), (-1, lft)):
        if not Q: continue
        X = W-44-wl if sgn > 0 else 44+wL; gap = 14.+max(13.5*(len(z)-1)+11.5*len(e)+13 for _, z, e, *_ in Q); free_top = y+60 if cor == ('r' if sgn > 0 else 'l', 't') else 60.; al = 0 if sgn > 0 else 2; P_ = anchors(S, V, Q, uv, X-sgn*17, gap, free_top, Hp-90, sgn); P.cross = P.cross+crossings(P_, X-sgn*17)
        for (l, zh, en, dt, *_), (p, yl) in zip(Q, P_):
            cs_ = (1, 1, 1) if not dark else (.06, .07, .09); P.p.draw_polyline([(X-sgn*17, yl), tuple(p)], color=cs_, width=2.8, stroke_opacity=.75); P.p.draw_polyline([(X-sgn*7, yl), (X-sgn*17, yl), tuple(p)], color=P.hair, width=.85); P.p.draw_circle(tuple(p), 5.6, color=cs_, width=2.6, stroke_opacity=.9); P.p.draw_circle(tuple(p), 4., color=P.ink, width=1.1, fill=cs_); P.p.draw_circle(tuple(p), 1.7, color=None, fill=P.ink)
            y_ = yl+2.5; wt = P.tw(dt, 11.5)
            for i, v in enumerate(zh): P.text(X-(wt+10 if sgn < 0 and i == len(zh)-1 else 0), y_, v, 12.5, 'M', al=al); y_ += 13.5
            P.text(X+(P.tw(zh[-1], 12.5, 'M')+10 if zh[-1] else 0) if sgn > 0 else X, y_-13.5, dt, 11.5, 'R', P.soft, al)
            for v in en: P.text(X, y_-.5, v, 10., 'R', al=al); y_ += 11.5
            P.take(fitz.Rect(X-6, yl-12, W-30, y_-6) if sgn > 0 else fitz.Rect(30, yl-12, X+6, y_-6))
            for f in np.linspace(0, 1, max(2, int(abs(X-p[0])//11))): c = (X-sgn*17)*(1-f)+p[0]*f, yl*(1-f)+p[1]*f; P.take(fitz.Rect(c[0]-2, c[1]-2, c[0]+2, c[1]+2))
    zref = float(I['zref'])
    # ---- streets, on the ground plane
    for nm, mid, d, mm, Lm, major in S.get('slab', []):
        z = 10.; n = np.array([-d[1], d[0]]); k_ = Lm/max(P.tw(nm, z, 'M'), 1e-6); o = mid-d*Lm/2-n*mm*.36; hz = lambda p: float(H(np.asarray(p)[None])[0]); u_ = lambda p: uv(*p, hz(p), .2); p0 = u_(o); p1 = u_(o+d*Lm); ex = (p1-p0)/Lm*k_; q0, q1 = u_(mid-n*mm*.36), u_(mid+n*mm*.64); ey = (q1-q0)/mm*k_; r = fitz.Rect(*np.minimum(p0, p1), *np.maximum(p0, p1))+(-1, -2, 1, 2)
        P.chars.setdefault('M', set()).update(nm); P.p.insert_text(tuple(p0), nm, fontsize=z, fontname=P.fn('M'), color=(.93, .94, .95) if dark else (.13, .15, .17), morph=(fitz.Point(*p0), fitz.Matrix(ex[0], -ex[1], ey[0], -ey[1], 0, 0)))
        for f in np.linspace(0, 1, max(9, int(np.linalg.norm(p1-p0)//7))):
            c = p0*(1-f)+p1*f+(q1-q0)*.38; e_ = max(3., abs((q1-q0)[1])*.5+1); g_ = max(5., abs((q1-q0)[0])*.5+2); P.take(fitz.Rect(c[0]-g_, c[1]-e_, c[0]+g_, c[1]+e_))
    # ---- platforms: number discs at both ends of the edge
    for l, e in S['tracks']:
        c = lcol(e['line'], S); g = e['g']; q = np.array(g.coords)[:, :2]; nn = normals(q)
        if not e['no']: continue
        vis = [f for f in np.linspace(.04, .96, 24) if not hidden(S, V, np.array(g.interpolate(f, normalized=True).coords[0][:2]), l)]
        if not vis: continue
        fv = [f for f in vis if not behind(S, V, np.array(g.interpolate(f, normalized=True).coords[0][:2]), l)]; vis = fv if len(fv) > 2 or fv and len(vis) < 4 else vis
        put = lambda f: (lambda p, i: uv(*(p-nn[i]*1.9), l['z'], .1))(np.array(g.interpolate(f, normalized=True).coords[0][:2]), 0 if f < .5 else -1); t = e['no']; r = 8.6; w = max(P.tw(t, 11.5, 'B')+7, 2*r); had = []
        for a, b in ((vis[0], 1), (vis[-1], -1)) if vis[-1]-vis[0] > .25 else ((vis[len(vis)//2], 1),):      # nearest free place to each end of what is visible
            for f in sorted([f for f in vis if had == [] or abs(f-had[0]) > .2], key=lambda f: abs(f-a)):
                x, y = put(f); bb = fitz.Rect(x-w/2, y-r, x+w/2, y+r)
                if not P.free(bb, 0): continue
                P.p.draw_rect(bb, color=(1, 1, 1), width=1.1, fill=rgb(c), radius=.5); P.text(x, y+4.1, t, 11.5, 'B', (1, 1, 1) if lum(c) < .66 else INK, 1); P.take(bb); had.append(f); P.plats.add(t); break
    # ---- directions of travel at the tunnel mouths
    ends = []
    for l, e in S['tracks']:
        C = e['track']; q = np.array(C.coords)[:, :2]
        for i, j in ((0, 1), (-1, -2)): d = q[i]-q[j]; ends.append((l, e, q[i], d/np.linalg.norm(d)))
    seen = set()
    for ln, q, xy in out_:
        b = np.radians(q['brg']); d = np.array([np.sin(b), np.cos(b)]); best = None
        C = [x for x in ends if x[1]['line'] == ln and x[3]@d > .35]; tt = [((b_ or '-').lower(), a_ or '-') for a_, b_ in q['terms']]
        off = [x for x in C if any(te in (x[1].get('en') or '').lower() or tz in (x[1].get('zh') or '') for te, tz in tt)]             # published destination of the platform
        nr = [x for x in C if x[1]['track'].distance(Point(xy)) < 6]
        if off or nr: l, e, p, dd = max(off, key=lambda x: x[3]@d) if off else min(nr, key=lambda x: x[1]['track'].distance(Point(xy))); best = (0, l, e, p, dd)
        elif len(C) > 1:                                               # Hong Kong runs on the left, the mainland on the right
            n = np.array([-d[1], d[0]])*(1 if S.get('op') == 'mtr' else -1); t = [x[2]@n for x in C]
            if max(t)-min(t) > 3: best = (0, *C[int(np.argmax(t))])
        if best is None: continue
        _, l, e, p, dd = best; key = (ln, str(q['terms']), round(p[0]/14), round(p[1]/14))
        if key in seen: continue
        if masked(S, V, p, l):                                         # the mouth lies behind another storey: the sign points to the outermost visible piece of this track
            g_ = LineString(np.array(e['track'].coords)[:, :2]); g_ = g_ if np.hypot(*(np.array(g_.coords[0])-p)) < np.hypot(*(np.array(g_.coords[-1])-p)) else g_.reverse()
            for at_ in np.arange(4, min(g_.length*.45, 130), 4):
                m_ = [np.array(g_.interpolate(at_+o_).coords[0]) for o_ in (0, 3, 6)]
                if not any(masked(S, V, q_, l) for q_ in m_): p, dd = m_[1], (m_[0]-m_[2])/max(np.linalg.norm(m_[0]-m_[2]), 1e-6); break
            else:
                if S.get('covers') or S.get('reg') == 'SC' and fronted(S, V, p, l['z']): continue                           # nothing of it to be seen
        seen.add(key); a = uv(*p, l['z'], 1.2); t = uv(*(p+dd*8), l['z'], 1.2)-a; t = t/max(np.linalg.norm(t), 1e-6); c = lcol(ln, S); zh, en = ' / '.join(trad(a_, reg) for a_, _ in q['terms'] if a_), ' / '.join(b_ for _, b_ in q['terms'] if b_); s = '往'+zh if zh else ''; nx_ = FULL.get(q.get('next_zh'), (q.get('next_zh'), q.get('next_en')))
        if not zh and S.get('reg') == 'SC':                            # ring lines have no terminus: the next station
            if not nx_[0]: continue
            s, en = '下一站 '+nx_[0], 'Next: '+(nx_[1] or '')
        tc = (1, 1, 1) if lum(c) < .66 else INK; w = max(P.tw(s, 12, 'M'), P.tw(en, 9.5))+30; h = 32; rt = t[0] >= 0; ok = None
        for off in (10, 22, 36, 52, 70, 90, 115, 145):
            for dy in (0, -12, 12, -26, 26, -42, 42, -60, 60, -84, 84):
                X_ = a[0]+t[0]*off+(4 if rt else -4-w); Y_ = a[1]+t[1]*off+dy-h/2; r = fitz.Rect(X_, Y_, X_+w, Y_+h)
                if not P.free(r, 3): continue
                cov = np.mean([sm(u_, v_) for u_ in np.linspace(r.x0, r.x1, 7) for v_ in (r.y0, (r.y0+r.y1)/2, r.y1)]); kk_ = off+abs(dy)*.8+cov*30
                if ok is None or kk_ < ok[0]: ok = (kk_, r)
        if ok is None: continue
        r = ok[1]; e0 = np.array([r.x0 if rt else r.x1, np.clip(a[1], r.y0+6, r.y1-6)]); P.p.draw_line(tuple(a), tuple(e0), color=rgb(c), width=1.6); P.p.draw_circle(tuple(a), 2.6, color=None, fill=rgb(c)); P.p.draw_rect(r, color=(1, 1, 1) if not dark else None, width=.8, fill=rgb(c), radius=.12)
        ax_ = r.x1-13 if rt else r.x0+13; ang = t*6.2; nn_ = np.array([-t[1], t[0]])*4.6; o_ = np.array([ax_, (r.y0+r.y1)/2]); P.p.draw_polyline([tuple(o_+ang), tuple(o_-ang*.75+nn_), tuple(o_-ang*.3), tuple(o_-ang*.75-nn_)], color=None, fill=tc, closePath=True); tx = r.x0+8 if rt else r.x0+24; P.text(tx, r.y0+14, s, 12, 'M', tc); P.text(tx, r.y0+26, en, 9.5, 'R', tc); P.take(r)
    # ---- depth scale on the outer edge of the block
    if I['F'] and S['q'] < 1:                                          # heights by rule get no figures
        c = np.array(I['block'].exterior.coords)[:, :2]; u = c@V.r[:2]
        for sgn, q, o in [(sg, c[j], o) for sg, j in ((-1, u.argmin()), (1, u.argmax())) for o in (9, 24, 40, 58, 78, 100)]:
            z0 = I['base']; zt_ = float(H(q[None])[0]); n = int((zref-z0)//5); b = uv(*q, z0)+(sgn*o, 0); a = uv(*q, zref)+(sgn*o, 0); r = fitz.Rect(min(a[0], a[0]+sgn*34), a[1]-6, max(a[0], a[0]+sgn*34), b[1]+6); first = True
            if r.x0 < 6 or r.x1 > W-6 or any(r.intersects(v) and v.width > 6 for v in P.occ): continue
            P.p.draw_line(tuple(a), tuple(b), color=P.ink, width=.9)
            for i in range(n+1):
                y = uv(*q, zref-5*i)[1]; P.p.draw_line((a[0], y), (a[0]+sgn*(8 if i % 2 == 0 else 5), y), color=P.ink, width=.9)
                if i % 2 == 0: P.text(a[0]+sgn*11, y+3.3, f'{5*i} m' if first else f'{5*i}', 9., 'R', al=0 if sgn > 0 else 2); first = False
            P.take(r); break
    # ---- street exits
    lettered(S) if S.get('reg') == 'SC' else None
    allno = {x['no'] for l in S['levels'] for x in l['exits'] if x['no'] and len(x['no']) <= 3}
    tagged = []; FR = [(c, shapely.MultiPoint(np.array([uv(*q, z, v) for q in c for v in (0., h)])).convex_hull) for c, z, h in S.get('front', [])]
    def before(xy, p):
        """outline on the page of the houses that stand between an exit and the viewer"""
        v = V.fh[:2]; return unary_union([g for c, g in FR if g.contains(Point(p)) and LineString([xy, np.asarray(xy)-v*400]).intersects(Polygon(c)) and not Polygon(c).buffer(-1.).contains(Point(xy))]+[Polygon()])
    def clear(a, b, end=0.):
        """does a short line run clear of everything that is lettered already?"""
        a, b = np.asarray(a, float), np.asarray(b, float); L = max(np.linalg.norm(b-a), 1e-6)
        return all(P.free(fitz.Rect(*(a+(b-a)*f-1), *(a+(b-a)*f+1)), 1.2) for f in np.arange(0, max(L-end, 1), 2.5)/L)
    for l in S['levels'][::-1]:
        for x in l['exits']:
            if any(n == x['no'] and np.hypot(*(np.array(x['xy'][:2])-c)) < 30 for n, c in tagged): continue      # two openings of one exit: one sign
            if not x['no'] or len(x['no']) > 3 or (len(x['no']) == 1 and any(o.startswith(x['no']) and len(o) > 1 for o in allno)): continue
            twin = [(o, m) for m in S['levels'] for o in m['exits'] if o['no'] == x['no'] and o is not x]
            if 'street' not in x and any('street' in o for o, _ in twin) or 'street' not in x and any((abs(m['z']-float(H(np.array(o['xy'])[None])[0])), id(o)) < (abs(l['z']-float(H(np.array(x['xy'])[None])[0])), id(x)) for o, m in twin): continue
            top_ = [np.asarray(max(c['p'], key=lambda q: q[2]), float) for c in S.get('conn', [])] if S.get('reg') == 'SC' else []; own_ = any(np.hypot(*(t[:2]-x['xy'][:2])) < 9 and abs(t[2]-x.get('street', l['z'])) < 5 for t in top_)      # its stairs are drawn, also over the opening
            if S['q'] and not own_ and not I['block'].buffer(1.).contains(Point(x['xy'])): continue      # mapped exit outside the block, nothing joins it to the station
            if S['q'] and not own_ and not I['ground'].buffer(2.).contains(Point(x['xy'])) and (S.get('reg') == 'SC' or not any(m['poly'].distance(Point(x['xy'])) < 1. and abs(m['z']-float(H(np.array(x['xy'])[None])[0])) < 9 for m in S['levels'])): continue      # stands over the opening, where nothing of it is drawn
            if S.get('covers') and any(k > x.get('street', l['z'])+2 and shapely.contains_xy(g, *V.uv(V.world(np.array([[*x['xy'][:2], x.get('street', l['z']), 0.]])))[0]) for k, g in S['covers']): continue
            zz = x.get('street', l['z']); zz = min([zz]+[t[2] for t in top_ if np.hypot(*(t[:2]-x['xy'][:2])) < 9 and abs(t[2]-zz) < 5]) if own_ else zz; p = uv(*x['xy'], zz, 4.4 if 'street' in x else 2.4); w = max(P.tw(x['no'], 10.5, 'B')+8, 15); q = None; hid = before(x['xy'][:2], p)
            if not hid.is_empty:                                       # nearest free place off that front, joined by a short line
                best = None
                for off in range(8, 340, 6):
                    if best is not None and off > best[0]: break
                    for an in np.radians((90, 60, 120, 30, 150, 0, 180, -30, 210, -60, 240, -90)):
                        c_ = p+np.array([np.cos(an), -np.sin(an)])*off; r = fitz.Rect(c_[0]-w/2, c_[1]-7.5, c_[0]+w/2, c_[1]+7.5)
                        if not P.free(r, .6) or hid.distance(box(*r)) <= 1.5: continue
                        k_ = off+(0 if clear(p, c_, 14) else 70)     # a longer line rather than one across other lettering
                        if best is None or k_ < best[0]: best = (k_, r)
                q = best[1] if best else None
                if q is not None:
                    e_ = (float(np.clip(p[0], q.x0, q.x1)), float(np.clip(p[1], q.y0, q.y1))); P.p.draw_line(tuple(p), e_, color=(1, 1, 1) if not dark else (.1, .1, .1), width=2.4, stroke_opacity=.7); P.p.draw_circle(tuple(p), 2.4, color=(1, 1, 1), width=.8, fill=(.15, .17, .19)); own = [fitz.Rect(p[0]*(1-f)+e_[0]*f-1.6, p[1]*(1-f)+e_[1]*f-1.6, p[0]*(1-f)+e_[0]*f+1.6, p[1]*(1-f)+e_[1]*f+1.6) for f in np.linspace(0, .9, 12)]; [P.take(v) for v in own]
            for dx, dy in () if q is not None else ((0, -13), (0, -24), (14, -16), (-14, -16), (0, -38), (22, -28), (-22, -28), (0, -52), (34, -18), (-34, -18), (34, -40), (-34, -40), (26, 6), (-26, 6), (0, 20)):
                r = fitz.Rect(p[0]+dx-w/2, p[1]+dy-7.5, p[0]+dx+w/2, p[1]+dy+7.5)
                if P.free(r, .6): q = r; break
            if q is None: print('NOSIGN',x['no'],p,[b for b in P.occ if b.intersects(fitz.Rect(p[0]-30,p[1]-50,p[0]+30,p[1]+5))][:9]) if DBG else None; continue
            P.p.draw_line(tuple(p), (float(np.clip(p[0], q.x0, q.x1)), float(np.clip(p[1], q.y0, q.y1))) if not hid.is_empty else ((q.x0+q.x1)/2, q.y1), color=P.ink, width=.7); P.p.draw_rect(q, color=(1, 1, 1), width=.8, fill=(.15, .17, .19), radius=.16); P.text((q.x0+q.x1)/2, q.y1-3.8, x['no'], 10.5, 'B', (1, 1, 1), 1); P.take(q); P.exits.add(x['no']); tagged.append((x['no'], np.array(x['xy'][:2])))
    # ---- storeys in the middle of the picture: name beside the slab
    for l, zh, en, dt, *t_ in mids:
        if t_: continue
        zh, en = ''.join(zh), ' '.join(en); w1 = P.tw(zh, 11, 'M'); w = max(w1+8+P.tw(dt, 10), P.tw(en, 9.))+10; h = 27; best = None
        for p in [p for v in l for p in spots(S, V, v, uv, 16)]:
            for dx, dy in ((14, -h/2), (-14-w, -h/2), (10, 8), (10, -8-h), (-10-w, 8), (-10-w, -8-h), (30, 24), (30, -24-h), (-30-w, 24), (-30-w, -24-h), (60, -h/2), (-60-w, -h/2)):
                r = fitz.Rect(p[0]+dx, p[1]+dy, p[0]+dx+w, p[1]+dy+h)
                c_ = abs(dx)+abs(dy)+(0 if clear(p, (np.clip(p[0], r.x0, r.x1), np.clip(p[1], r.y0, r.y1))) else 400)
                if P.free(r, 3) and (best is None or c_ < best[0]): best = (c_, r, p)
        if best is None: continue
        _, r, p = best; P.p.draw_line(tuple(p), (float(np.clip(p[0], r.x0, r.x1)), float(np.clip(p[1], r.y0, r.y1))), color=P.ink, width=.7); P.p.draw_circle(tuple(p), 3., color=(1, 1, 1) if not dark else (.1, .1, .1), width=.9, fill=P.ink); P.p.draw_rect(r, color=None, fill=(1, 1, 1) if not dark else (.05, .06, .08), fill_opacity=.82, radius=.12); P.text(r.x0+5, r.y0+12, zh, 11, 'M'); P.text(r.x0+5+w1+8, r.y0+12, dt, 10, 'R', P.soft); P.text(r.x0+5, r.y0+22.5, en, 9.); P.take(r)
    # ---- buildings by name
    for nm_zh, nm_en, xy, zg, h, *full in S.get('bnames', []):
        nm_en = {'CCB': 'CCB Tower'}.get(nm_en, nm_en)                 # short in the source
        p = uv(*xy, zg, h); z1, z2 = 9.6, 7.9
        for _ in range(80):
            if sm(*p): break
            p = p+(0, 2.5)
        w = max(P.tw(nm_zh, z1, 'M'), P.tw(nm_en, z2))+8; full = f'{full[0]} m' if full and full[0] else ''; hh_ = (12.4 if nm_zh else 3)+(9.6 if nm_en else 0)+(9. if full else 0)
        for dy in (0, -14, 14, -30, 30):
            r = fitz.Rect(p[0]-w/2, p[1]-hh_/2+dy, p[0]+w/2, p[1]+hh_/2+dy)
            if P.free(r, 2): break
        else: continue
        q = np.asarray(im.crop([int(v) for v in ((r.x0-mx)/k, (r.y0-top)/k, (r.x1-mx)/k, (r.y1-top)/k)]).convert('RGBA'), float); L_ = (q[..., :3]@(.299, .587, .114))*q[..., 3]/255+(255-q[..., 3])*(0 if dark else 1); calm = np.percentile(L_, 4) > 150 if not dark else np.percentile(L_, 96) < 90      # plain roof: no plate behind the name
        if not calm: P.p.draw_rect(r, color=None, fill=(1, 1, 1) if not dark else (.05, .06, .08), fill_opacity=.80, radius=.14)
        if nm_zh: P.text(p[0], r.y0+10., nm_zh, z1, 'M', None, 1)
        if nm_en: P.text(p[0], r.y1-2.9-(9. if full else 0), nm_en, z2, 'R', None, 1)
        if full: P.text(p[0], r.y1-2.9, full, 7.4, 'R', P.soft, 1)
        P.take(r)
    # ---- scale, north, source line
    y = Hp-34; m = 50 if ph(50) < 420 else 20; xs = W-mr-ph(m) if cor != ('r', 'b') else mx; P.p.draw_line((xs, y-14), (xs+ph(m), y-14), color=P.ink, width=1.6)
    for f in (0, .5, 1): P.p.draw_line((xs+ph(m)*f, y-14), (xs+ph(m)*f, y-19), color=P.ink, width=1.)
    P.text(xs, y, '0', 9.5); P.text(xs+ph(m), y, f'{m} m', 9.5, al=2); d = uv(0, 100, 0)-uv(0, 0, 0); d = d/np.linalg.norm(d); o = np.array([xs-34 if cor != ('r', 'b') else xs+ph(m)+34, y-14.]); n = np.array([-d[1], d[0]]); P.p.draw_polyline([tuple(o+d*16), tuple(o-d*9+n*6.5), tuple(o-d*5), tuple(o-d*9-n*6.5)], color=None, fill=P.ink, closePath=True); q = o+d*24; P.text(q[0], q[1]+3.5, 'N', 9.5, 'B', al=1)
    P.text(mx if cor != ('r', 'b') else mx+ph(m)+90, y, credit(S), 8.2, 'R', P.soft)
    P.doc.set_metadata(dict(title=f"{S['zh']} {S['en']}", subject='Station cut-away')); 
    if not out: return P
    P.doc.save(out, garbage=3, deflate=True)
    if png: z = im.width/(im.width*k); x = P.p.get_pixmap(matrix=fitz.Matrix(z, z), alpha=False); b = np.frombuffer(x.samples_mv, np.uint8).reshape(x.height, x.stride)[:, :x.width*3].reshape(x.height, x.width, 3).copy(); b[-1], b[:, -1] = b[-2], b[:, -2]; Image.fromarray(b).save(png, compress_level=3)      # last row and column: only partly covered by the page
    return P
