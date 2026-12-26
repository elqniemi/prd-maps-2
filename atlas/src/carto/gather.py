"""Collects all names for the labels: data/derived/carto_pts.parquet (points) and carto_lines.npz + carto_lines.parquet (streets, rivers).
Real mapped names only; a missing English name stays missing."""
import json, re, os, unicodedata, sys, collections, numpy as np, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
A = '/home/user/prd-atlas/'; D = A+'data/derived/'; sys.path.insert(0, A+'src/common')
from proj import ll2xy, xy2ll
import rasterio
CJK = '\u2e80-\u2fdf\u3005\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffff'
_h = re.compile('['+CJK+']'); _lat = re.compile(r'[A-Za-z\u00c0-\u024f]')
SMALL = {'of', 'the', 'and', 'de', 'do', 'da', 'dos', 'das', 'e', 'to', 'at', 'in', 'on', 'for', 'by', 'a'}
KEEP = {'IFC', 'HSBC', 'KMB', 'MTR', 'YMCA', 'YWCA', 'SKH', 'TWGHS', 'II', 'III', 'IV', 'VI', 'HK', 'CLP', 'MGM', 'AIA', 'BOC', 'CITIC', 'PLA', 'ICC', 'K11', 'DBS', 'TWGH', 'HKU', 'HKUST', 'HKCEC', 'CCC', 'PLK', 'HKSKH', 'NTT', 'YOHO', 'LOHAS', 'AXA'}
def title(s):
    if not s or s.upper() != s or len(re.sub('[^A-Z]', '', s)) < 6: return s
    out = []
    for i, w in enumerate(s.split(' ')):
        if w.strip('().,') in KEEP or re.search(r'\d', w): out.append(w)
        elif i and w.lower() in SMALL: out.append(w.lower())
        else: out.append(re.sub(r"[A-Z][A-Z']*", lambda m: m[0][0]+m[0][1:].lower(), w))
    return ' '.join(out)
def split(name, en=None, tags=None, reg=0):
    """(zh, en) of an OSM or official name."""
    t = tags or {}; name = (name or '').strip(); zh = None
    for k in (('name:zh-Hant', 'name:zh-HK', 'name:zh') if reg else ('name:zh', 'name:zh-Hans')):
        if t.get(k) and _h.search(t[k]): zh = t[k].strip(); break
    en = (en or t.get('name:en') or '').strip() or None
    if _h.search(name):
        m = re.match(r'^(.*['+CJK+r'][^A-Za-z\u00c0-\u024f]*?)[\s/\-–(（]+([A-Za-z\u00c0-\u024f][^'+CJK+']*)$', name)
        if m:
            zh = zh or m[1].strip(' /-–'); e = m[2].strip(' )）')
            n_ = re.search(r'[號号]\s+(\d+[A-Z]?)$', m[1])      # 皇后大道中八號 8 Queen's Road Central
            if n_: e = n_[1]+' '+e; zh = m[1][:n_.start()+1]
            if not en and len(e) > 2: en = e
        zh = zh or name
    else: en = en or name or None
    if zh and en and en in zh and len(en) > 3 and _h.search(zh.replace(en, '')): zh = zh.replace(en, '').strip(' /-–()（）')
    if zh: zh = zh.split(';')[0].split(' / ')[0].strip()
    if en: en = title(en.split(';')[0].strip()); en = None if _h.search(en) else en
    return zh or None, en or None
# ---- numbered parts of a complex: Chinese and English name the same thing
_NZ = '0-9一二三四五六七八九十甲乙丙丁A-ZⅠ-Ⅹ東西南北东'; _NE = r'(?:[0-9]{1,3}[A-Za-z]?|[A-Z][0-9]{0,2}|I{1,3}|IV|VI{0,3}|IX|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|North|South|East|West)'
_PZ = re.compile('[ ,，、·\\-]*[(（]?(?:第?['+_NZ+r']{1,3} ?(?:號|号)? ?(?:座|期|栋|幢|棟|楼|樓|塔|翼)(?![\u3400-\u9fff])|(?<=[\u3400-\u9fff]) ?(?:[A-Z]?[0-9]{1,3}[A-Z]?|I{1,3}|IV|VI{0,3}|[Ⅰ-Ⅹ]))[)）]?$')
_PE = re.compile(r'(?i:[ ,(\-–]+(?:tower|block|blk\.?|phase|building|bldg\.?|bloco|stage)s?) *(?:(?i:no)\.? *)?'+_NE+r'\)?$|[ ,]+'+_NE+r'(?i: (?:tower|block|wing))$|[ ,\-]+(?:[0-9]{1,2}[A-Za-z]?|[A-Z][0-9]{1,3}[A-Z]?|II{1,2}|IV|VI{0,3}|IX|(?i:One|Two|Three|Four|Five|Six))$|(?<!Cheng) I$')
_LE = re.compile(r'^(One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten)\b(?! &| and )', re.I)
_TZ = re.compile('[0-9]|第?一城$|第[一二三四五六七八九十]|[一二三四五六七八九十]{1,3}[號号期座棟栋幢代]|[A-ZⅠ-Ⅹ][座栋棟塔]'); _TE = re.compile(r'\d|\b(?:I{1,3}|IV|VI{0,3}|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|[B-Z])\b')
_OZ = re.compile(r'第?[\dA-Z一二三四五六七八九十#~\-]{0,6}(?:區|区)?第?[\dA-Z一二三四五六七八九十#~\-]{1,6}(?:號|号)?(?:座|期|栋|幢|棟|楼|樓|塔|区|區)?(?:[\d一二三四五六七八九十]*(?:单元|座))?')      # nothing but a number
def _cut(t, p):
    for _ in range(3):
        u = p.sub('', t).strip(' -·,(（')
        if u == t or len(u) < 2: break
        t = u
    return t
def pair(z, e, model=0):
    """(zh, en) without the number of a tower when only one of them has it, or when it is one of many towers of an estate; numbered in both: One Pacific Place 太古廣場一座"""
    if z: z = unicodedata.normalize('NFKC', z).replace('塲', '場'); z = ' '.join(z.split())
    if e:
        e = ' '.join(unicodedata.normalize('NFKC', e).split())
        if model:
            if ' / ' in e: e = max(re.sub(r' \(.*', '', e).split(' / '), key=len)
            e = re.sub(r' \([^)]*( m\b|/|[A-Z][a-z]+ [A-Z])[^)]*\)$', '', e); e = re.sub(r' parcel \d+ tower ', ' Tower ', e)
        e = re.sub(r' \([A-Z]\d{1,2}\)$', '', e)
    if e and re.fullmatch(r'(?i:(?:tower|block|blk\.?|phase|building|bldg\.?|zone)(?: ?no\.?)?) *(?:\d[\w\-~#]*|[A-Z][\d\-~]*|[IVX]+)(?i: (?:unit|block|tower) *\w+)?', e): e = None
    if z and _OZ.fullmatch(z): z = None
    if not z or not e: return (z and (z if model else _cut(z, _PZ))) or None, (e and (e if model else _cut(e, _PE))) or None
    z2, e2 = _cut(z, _PZ), _cut(e, _PE); lead = _LE.match(e); pz, pe = z2 != z, e2 != e
    if lead: return (z, e) if pz or not pe else (z, e2)      # own official name
    if model and pz == pe: return z, e
    if pz != pe and (_TE.search(e) if pz else _TZ.search(z)): return z, e      # the other name carries the number elsewhere
    if pz and pe and re.search(r'[^A-Z\d][ ]?(\d{1,2}|[IV]{1,4})$', z) and re.search(r' (\d{1,2}|[IV]{1,4})$', e): return z, e      # second phase with a name of its own
    if e2 and e2 != e: e2 = title(e2)
    if pz and pe or pz or pe:
        if re.fullmatch(r'(?i)(tower|block|blk\.?|phase|building|bldg\.?)( no\.?)? *'+_NE, e.strip()): e2 = None
        return z2, e2
    if re.fullmatch(r'(?i)(tower|block|blk\.?|phase|building|bldg\.?)( no\.?)? *'+_NE, e.strip()): e = None
    return z, e
_R = rasterio.open(D+'region_30.tif'); _RA = _R.read(1)
def region(x, y):
    c, r = ~_R.transform*(np.asarray(x, float), np.asarray(y, float)); c = np.clip(c.astype(int), 0, _R.width-1); r = np.clip(r.astype(int), 0, _R.height-1); return _RA[r, c]
def main():
    F = collections.defaultdict(list); bad = re.compile('變電站|變壓|泵房|公廁|廁所|公共厕所|配电|配電|垃圾|訊號|開關站|洗手間|水泵|Substation|Toilet|Pump|停車場|停车|车棚|門衛|门卫|保安|更亭|控制室|機房|收费站|收費', re.I)
    def add(kind, zh, en, x, y, rank, h=np.nan, dz=np.nan, reg=0, r=0., src='', ai=-1):
        if not (zh or en) or not (-150e3 < x < 135e3 and -120e3 < y < 120e3): return
        for k, v in dict(kind=kind, zh=zh, en=en, x=float(x), y=float(y), rank=float(rank), h=float(h), dz=float(dz), reg=int(reg), r=float(r), src=src, ai=int(ai)).items(): F[k].append(v)
    # ---- tags of all named places in the extract
    import osmium
    KEYS = ('place', 'natural', 'waterway', 'man_made', 'leisure', 'tourism', 'historic')
    tg = {}; en = {}
    class H(osmium.SimpleHandler):
        def do(s, o):
            n = o.tags.get('name')
            if n is None: return
            e = o.tags.get('name:en')
            if e and n not in en: en[n] = e
            if 'place' in o.tags or 'natural' in o.tags:
                t = {k.k: k.v for k in o.tags if k.k in ('place', 'natural', 'name:en', 'name:zh', 'name:zh-Hant', 'name:zh-Hans', 'ele', 'wikidata', 'population', 'wikipedia')}
                tg.setdefault(n, t)
        node = way = relation = do
    H().apply_file(A+'data/raw/osm/prd.osm.pbf'); print('tags', len(tg), len(en))
    ov = pq.read_table('/home/user/metro-map/v2/src/data/ov_division_area.parquet', columns=['names']).to_pylist(); oven = {}
    for o in ov:
        c = dict(o['names']['common'] or [])
        if 'en' in c: oven.setdefault(o['names']['primary'], re.sub(' (City|District|County|Town)$', '', c['en']))
    # ---- places and natural features (name, position from the extract)
    nm = json.load(open('/home/user/metro-map/v2/src/data/names.json')); nm = nm.items() if isinstance(nm, dict) else nm
    MAIN = dict(广州市=100, 深圳市=100, 香港=100, 佛山市=95, 东莞市=95, 珠海市=95, 澳門=95, 中山市=93, 惠州市=93, 江门市=93, 肇庆市=90, 清远市=88, 云浮市=84, 阳江市=84, 汕尾市=84, 河源市=84)
    P = {'suburb': ('quarter', 62), 'quarter': ('quarter', 52), 'neighbourhood': ('hood', 45), 'town': ('town', 66), 'village': ('village', 34), 'hamlet': ('hamlet', 24), 'locality': ('locality', 18), 'island': ('island', 60), 'islet': ('islet', 30), 'square': ('square', 22), 'county': ('district', 72)}
    N = {'peak': ('peak', 40), 'bay': ('bay', 45), 'strait': ('strait', 58), 'cape': ('cape', 32), 'beach': ('beach', 36), 'reef': ('islet', 22), 'rock': ('islet', 16), 'saddle': ('saddle', 14), 'valley': ('valley', 20), 'ridge': ('valley', 20), 'peninsula': ('island', 50), 'water': ('water', 38), 'cave_entrance': ('cave', 14)}
    pos = [(n, q) for n, v in nm for q in v if q[2].split('=')[0] in ('place', 'natural')]
    X, Y = ll2xy([q[0] for _, q in pos], [q[1] for _, q in pos]); RG = region(X, Y); seen = set()
    for (n, q), x, y, g in zip(pos, X, Y, RG):
        k, v = q[2].split('='); t = tg.get(n, {}); zh, e = split(n, en.get(n), t, g); w = 10 if 'wikidata' in t else 0; h = np.nan
        if (n, v, round(x/400), round(y/400)) in seen: continue
        seen.add((n, v, round(x/400), round(y/400)))
        if k == 'place' and v == 'city':
            z0 = zh or n
            if z0 in MAIN: kind, r = 'city', MAIN[z0]; zh = z0[:-1] if z0.endswith('市') else z0
            else: kind, r = 'district', 78
            e = e or oven.get(n)
            if e: e = re.sub(' City$', '', e)
        elif k == 'place' and v in P: kind, r = P[v]; r += w; e = e or (oven.get(n) if v in ('town', 'suburb', 'quarter') else None)
        elif k == 'natural' and v in N:
            kind, r = N[v]; r += w
            if v == 'peak':
                try: h = float(re.findall(r'[\d.]+', t.get('ele', ''))[0])
                except Exception: pass
                r = 20+w+(min(h, 1000)/20 if h == h else 0)
        else: continue
        add(kind, zh, e, x, y, r, h=h, reg=g, src=q[2])
    print('places', len(F['zh']))
    # ---- areas
    AC = {1: ('park', 30), 2: ('golf', 30), 8: ('', 0), 11: ('pier', 24), 12: ('beach', 34), 16: ('', 0), 18: ('', 0), 19: ('cemetery', 22), 20: ('port', 34), 24: ('water', 28), 34: ('estate', 16), 36: ('estate', 14), 37: ('campus', 22), 38: ('hospital', 30), 45: ('works', 12), 49: ('venue', 28), 50: ('airport', 60), 52: ('attraction', 44), 53: ('temple', 24), 28: ('forest', 22), 26: ('wetland', 24), 10: ('square', 16), 21: ('', 0), 35: ('works', 12), 5: ('venue', 12), 46: ('', 0), 57: ('park', 14), 54: ('hamlet', 18)}
    it = np.load(D+'ar_items.npy', mmap_mode='r'); t = pq.read_table(D+'ar_names.parquet'); I = t['i'].to_numpy(); S = it[I]; x = (S['x0']+S['x1'])/2.; y = (S['y0']+S['y1'])/2.; g = region(x, y); nn = t['name'].to_pylist(); ne = t['name_en'].to_pylist()
    ring = np.load(D+'ar_rings.npy', mmap_mode='r'); vv = np.load(D+'ar_verts.npy', mmap_mode='r')
    for j in range(len(I)):
        c = AC.get(int(S['cls'][j]))
        if not c or not c[0]: continue
        n = nn[j] or ''; zh, e = split(n, ne[j] or en.get(n), tg.get(n), g[j]); a = float(S['area'][j])
        if bad.search(n+' '+(e or '')) and c[0] != 'port': continue
        X1, Y1 = x[j], y[j]
        r0, m = ring[S['ring0'][j]]
        if m > 5:
            q = vv[r0:r0+m]; b = np.roll(q, -1, 0).astype('f8'); q = q.astype('f8'); o = q[0]; k = (q[:, 0]-o[0])*(b[:, 1]-o[1])-(b[:, 0]-o[0])*(q[:, 1]-o[1])
            if abs(k.sum()) > 1: X1 = o[0]+((q[:, 0]+b[:, 0]-2*o[0])*k).sum()/3/k.sum(); Y1 = o[1]+((q[:, 1]+b[:, 1]-2*o[1])*k).sum()/3/k.sum()
        add(c[0], zh, e, X1, Y1, c[1]+6*np.log10(max(a, 100)/1e4), reg=g[j], r=np.sqrt(a/np.pi), src='area', ai=I[j])
    print('areas', len(F['zh']))
    # ---- points: attractions, monuments, ferry piers, metro exits are read elsewhere
    pi = np.load(D+'pt_items.npy', mmap_mode='r'); t = pq.read_table(D+'pt_names.parquet', filters=pc.is_valid(pc.field('name'))); I = t['i'].to_numpy(); S = pi[I]; g = region(S['x'], S['y'])
    PC = {11: ('monument', 12), 29: ('ferry', 38), 4: ('lighthouse', 24), 7: ('tower', 24), 26: ('', 0)}
    for j, (n, e) in enumerate(zip(t['name'].to_pylist(), t['name_en'].to_pylist())):
        c = PC.get(int(S['cls'][j]))
        if c and c[0]: zh, e = split(n, e, None, g[j]); add(c[0], zh, e, S['x'][j], S['y'][j], c[1], reg=g[j], src='point')
    # ---- wikidata tags of buildings, attractions, public buildings
    t = pq.read_table(A+'data/raw/lumen/osm_poi.parquet', columns=['k', 'v', 'lon', 'lat', 'tags']); wd = {}
    ATT = {('tourism', 'attraction'): ('attraction', 30), ('tourism', 'museum'): ('museum', 40), ('tourism', 'theme_park'): ('attraction', 46), ('tourism', 'viewpoint'): ('viewpoint', 16), ('amenity', 'university'): ('campus', 30), ('amenity', 'hospital'): ('hospital', 28), ('amenity', 'theatre'): ('venue', 18), ('amenity', 'townhall'): ('civic', 24), ('amenity', 'library'): ('civic', 18), ('leisure', 'stadium'): ('venue', 34), ('historic', 'fort'): ('monument', 26), ('historic', 'building'): ('monument', 13), ('office', 'diplomatic'): ('civic', 42), ('amenity', 'social_centre'): ('civic', 14), ('tourism', 'gallery'): ('museum', 20), ('amenity', 'arts_centre'): ('venue', 20), ('historic', 'monument'): ('monument', 16), ('historic', 'memorial'): ('monument', 12), ('amenity', 'place_of_worship'): ('temple', 16)}
    K = t['k'].to_pylist(); V = t['v'].to_pylist(); T = t['tags'].to_pylist(); X, Y = ll2xy(t['lon'].to_numpy(), t['lat'].to_numpy()); g = region(X, Y)
    for j in range(len(K)):
        if 'name' not in T[j]: continue
        q = json.loads(T[j]); n = q.get('name')
        if not n: continue
        if 'wikidata' in q: wd.setdefault(n, []).append((X[j], Y[j]))
        c = ATT.get((K[j], V[j]))
        if c and not bad.search(n):
            zh, e = split(n, q.get('name:en'), q, g[j]); add(c[0], zh, e, X[j], Y[j], c[1]+(14 if 'wikidata' in q else 0), reg=g[j], src='poi')
    print('poi', len(F['zh']))
    # ---- landmark models
    mods = []
    for f in ('gz', 'hk', 'sz'): mods += json.load(open(A+f'data/models/index_{f}.json'))
    lmn = {}
    for m in mods:
        if not m.get('zh') and not m.get('en'): continue
        x, y = ll2xy(m['lon'], m['lat']); g = int(region(x, y)); zh, e = split(m.get('zh') or m['en'], m.get('en'), None, g)
        if zh and re.search('（', zh): zh = re.sub('（.*?）', '', zh)
        h = m.get('height_m') or 30; a = 1 if m.get('auto') else 0; top = m.get('mesh_top_m') or m.get('top_m') or h
        r = 48+min(h, 600)/8-(16 if a else 0)+(4*(m.get('rating') or 0))
        if 'bridge' in m['slug'] or (e and 'Bridge' in e): add('bridge', zh, e, x, y, 50, dz=min(h, 60), reg=g, src='model'); continue
        add('bld', zh, e, x, y, r, h=h, dz=top, reg=g, r=20, src='model'); lmn[zh] = lmn[e] = 1
    # ---- named buildings
    ok = pc.is_valid(pc.field('name')) | pc.is_valid(pc.field('name_en'))
    t = pq.read_table(D+'bld_ids.parquet', columns=['i', 'name', 'name_en'], filters=ok); I = t['i'].to_numpy(); B = np.load(D+'bld_items.npy', mmap_mode='r'); o = np.argsort(I); S = np.empty(len(I), B.dtype)
    for s in range(0, len(I), 20000): S[o[s:s+20000]] = B[I[o[s:s+20000]]]
    x = (S['x0']+S['x1'])/2.; y = (S['y0']+S['y1'])/2.; g = region(x, y); hh = S['h']; ar = (S['x1']-S['x0'])*(S['y1']-S['y0']); CW = {7: 8, 10: 26, 11: 14, 9: 12, 4: 8, 5: 6, 1: -7, 2: -5, 6: -3}
    nn = t['name'].to_pylist(); ne = t['name_en'].to_pylist()
    for j in range(len(I)):
        n = nn[j] or ne[j]
        if bad.search(n+' '+(ne[j] or '')) or re.fullmatch(r'[\dA-Za-z\-#号栋座楼幢 ]+', n): continue
        zh, e = split(n, ne[j], None, g[j]); w = 22 if n in wd and min(abs(a-x[j])+abs(b-y[j]) for a, b in wd[n]) < 400 else 0
        add('bld', zh, e, x[j], y[j], 6+min(hh[j], 500)/8+4*np.log10(max(ar[j], 50)/500)+CW.get(int(S['cls'][j]), 0)+w, h=hh[j], dz=hh[j], reg=g[j], r=np.sqrt(ar[j]/np.pi), src='bld')
    print('buildings', len(F['zh']))
    for b in json.load(open(D+'bridges.json')):
        q = np.array([[p['x'], p['y']] for p in b['pylons']]) if b.get('pylons') else None
        if q is not None:
            x, y = q.mean(0); g = int(region(x, y)); zh, e = split(b['name'], b.get('en'), None, g); add('bridge', zh, e, x, y, 62+(b.get('main_span') or 0)/60, dz=b.get('deck_z') or 30, reg=g, src='bridges')
    # one name mapped several times at one place = an important site; towers of one estate share its name
    pos = collections.defaultdict(list)
    for i in range(len(F['zh'])):
        if F['kind'][i] == 'bld' and F['src'][i] == 'bld':
            F['zh'][i], F['en'][i] = pair(F['zh'][i], F['en'][i])
        elif F['kind'][i] == 'bld': F['zh'][i], F['en'][i] = pair(F['zh'][i], F['en'][i], 1)
        k = F['zh'][i] or F['en'][i]
        if F['kind'][i] not in ('estate', 'works', 'village', 'hamlet', 'locality', 'peak', 'bay', 'water'): pos[k].append(i)
    for k, L in pos.items():
        for i in L:
            n = sum(abs(F['x'][i]-F['x'][j])+abs(F['y'][i]-F['y'][j]) < 350 for j in L[:60])
            if n >= 4 and F['src'][i] != 'model' and F['r'][i] == max(F['r'][j] for j in L if abs(F['x'][i]-F['x'][j])+abs(F['y'][i]-F['y'][j]) < 350): F['rank'][i] += 5+min(n, 10)
    T = pa.table(dict(F)); pq.write_table(T, D+'carto_pts.parquet', compression='zstd'); print('points', T.num_rows, collections.Counter(F['kind']).most_common())
    # ---- streets and rivers: ways of one name joined to long lines
    it = np.load(D+'ln_items.npy', mmap_mode='r'); vv = np.load(D+'ln_verts.npy', mmap_mode='r'); t = pq.read_table(D+'ln_names.parquet', filters=pc.is_valid(pc.field('name')) | pc.is_valid(pc.field('ref')) | pc.is_valid(pc.field('bridge_name')))
    I = t['i'].to_numpy(); S = it[I]; cl = S['cls']; keep = np.isin(cl, [1, 2, 3, 4, 5, 6, 8, 11, 12, 30, 31, 32]); G = collections.defaultdict(list); nn = t['name'].to_pylist(); ne = t['name_en'].to_pylist(); rf = t['ref'].to_pylist(); bn = t['bridge_name'].to_pylist()
    for j in np.nonzero(keep)[0]:
        c = int(cl[j]); q = 1 if c >= 30 else 0; tun = 1 if S['flags'][j] & 2 and not S['flags'][j] & 16 else 0
        if nn[j]: G[nn[j], q, tun].append(j)
        if bn[j] and bn[j] != nn[j] and c <= 6: G[bn[j], 2, 0].append(j)
        if rf[j] and c in (1, 2, 3) and not tun: G[rf[j].split(';')[0], 3, 0].append(j)
    from shapely.geometry import LineString; V = []; R = collections.defaultdict(list); nv = 0
    for (n, q, tun), L in G.items():
        ends = collections.defaultdict(list); used = set()
        for j in L:
            a = int(S['v0'][j]); b = a+int(S['nv'][j])-1
            for e_ in (a, b): ends[round(float(vv[e_, 0]), 1), round(float(vv[e_, 1]), 1)].append(j)
        def key(v): return round(float(v[0]), 1), round(float(v[1]), 1)
        for j0 in sorted(L, key=lambda j: -int(S['nv'][j])):
            if j0 in used: continue
            used.add(j0); c = vv[S['v0'][j0]:S['v0'][j0]+S['nv'][j0]]; ch = [c]; mem = [j0]
            for side in (1, 0):
                while 1:
                    e_ = ch[-1][-1] if side else ch[0][0]; e2 = ch[-1][-2] if side else ch[0][1]; d = (e_-e2)[:2]; best = None
                    for j in ends[key(e_)]:
                        if j in used: continue
                        w = vv[S['v0'][j]:S['v0'][j]+S['nv'][j]]; w = w if key(w[0]) == key(e_) else w[::-1]; d2 = (w[1]-w[0])[:2]; co = float(d@d2)/(np.hypot(*d)*np.hypot(*d2)+1e-9)
                        if co > .3 and (best is None or co > best[0]): best = (co, j, w)
                    if not best: break
                    used.add(best[1]); mem.append(best[1]); ch.append(best[2]) if side else ch.insert(0, best[2][::-1])
            p = np.concatenate([ch[0]]+[w[1:] for w in ch[1:]]); ln = float(np.hypot(*np.diff(p[:, :2], axis=0).T).sum()); m = p[len(p)//2]; g = int(region(m[0], m[1]))
            if ln < 40: continue
            j = mem[0]
            if q == 3: zh, e = n, None
            else: zh, e = split(n, (None if q == 2 else next((ne[k] for k in mem if ne[k]), None)) or en.get(n), None, g)
            for k, w in dict(zh=zh, en=e, cls=int(min(cl[k] for k in mem)), typ=['street', 'river', 'bridge', 'ref'][q], tun=tun, reg=g, len=ln, width=float(np.median(S['width'][mem])), v0=nv, nv=len(p), x0=float(p[:, 0].min()), y0=float(p[:, 1].min()), x1=float(p[:, 0].max()), y1=float(p[:, 1].max())).items(): R[k].append(w)
            V.append(p.astype('f4')); nv += len(p)
    np.save(D+'carto_line_verts.npy', np.concatenate(V)); pq.write_table(pa.table(dict(R)), D+'carto_lines.parquet', compression='zstd'); print('lines', len(V), nv, collections.Counter(R['typ']))
if __name__ == '__main__': main()
