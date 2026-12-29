"""Cleans names before they are placed: characters the font lacks or sets too wide, spelling, notes and catalogue numbers that are no names, names under ground.
All sheets, the wall, the overview and the viewer read their names through points(), lines() and stations()."""
import re, os, json, unicodedata, functools
from text import _f100
_C = str.maketrans({'’': "'", '‘': "'", 'ʼ': "'", '´': "'", '`': "'", '′': "'", '“': '"', '”': '"', '⋅': '·', '•': '·', '・': '·', '‧': '·', '∙': '·', '●': '·', '‐': '-', '‑': '-', '−': '-', '\u00a0': ' ', '\u3000': ' ', '\t': ' ', '\n': ' ', '™': None, '®': None, '啓': '啟', '\ue40c': '衞', '\ue05f': '綜'})
_Q = {ord(c) for c in '‘’“”'}
@functools.lru_cache(20000)
def has(c, reg): return _f100(1 if reg else 0, 'M').unicharToGlyph(ord(c)) != 0
def chars(t, reg=0):
    """characters every font of the maps has; None if nothing is left"""
    if not t: return None
    if re.search('[\u3400-\u9fff]', t): t = t.translate({k: v for k, v in _C.items() if k not in _Q})      # Chinese quotation marks stay
    t = unicodedata.normalize('NFC', t.translate(_C) if not re.search('[\u3400-\u9fff]', t) else t)
    if not re.search('[\u3400-\u9fff]', t): t = re.sub('[\u2160-\u217f]', lambda m: unicodedata.normalize('NFKC', m[0]), t)      # Roman numbers as letters
    if any(unicodedata.category(c) == 'Co' for c in t): return None      # a character is lost
    t = ''.join(c for c in t if unicodedata.category(c) not in ('Cc', 'Cf', 'Cn', 'Cs')); out = []
    for c in t:
        if has(c, reg): out.append(c); continue
        out += [d for d in unicodedata.normalize('NFKD', c) if not unicodedata.combining(d) and has(d, reg)]
    return re.sub(r'(?<=[a-z\u4e00-\u9fff])TM$', '', re.sub(r'\s*·\s*', '·', ' '.join(''.join(out).split()))) or None
_HAN = re.compile('[\u3005-\u3007\u2e80-\u2fdf\u3400-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]')
@functools.lru_cache(4000)
def _other(c): return c.isalpha() and not _HAN.match(c) and not unicodedata.name(c, '').startswith(('LATIN', 'FULLWIDTH LATIN', 'MODIFIER', 'FEMININE', 'MASCULINE'))
def script(z, e):
    """names are Chinese, or in Latin letters: words of any other script behind the Chinese name go, a second name with one goes as a whole"""
    if z and any(map(_other, z)): z = ' '.join(w for w in z.split(' ') if _HAN.search(w) or not any(map(_other, w))) or None
    return z, None if e and any(_other(c) or _HAN.match(c) for c in e) and (z or any(map(_other, e))) else e
# misspelt in the source: whole words
SPELL = dict(p.split('=') for p in '''Guangzhuo=Guangzhou Futien=Futian Pennisula=Peninsula Labortory=Laboratory Shoping=Shopping Telent=Talent Mansio=Mansion Automative=Automotive Buiding=Building Tortise=Tortoise Reservior=Reservoir Govermment=Government Treatrment=Treatment Treatmaent=Treatment Parimary=Primary Seconday=Secondary Enviromental=Environmental Enviornmental=Environmental
 Buidling=Building Builing=Building Builiding=Building Kimited=Limited Limtied=Limited Jobilee=Jubilee Caverdish=Cavendish Cornwal=Cornwall Resiednce=Residence Cheeful=Cheerful Municpal=Municipal Childen=Children Siiting=Sitting
 Stting=Sitting Hennesy=Hennessy Unitied=United Sponsered=Sponsored Buddhish=Buddhist Buddist=Buddhist Nusery=Nursery Emmauel=Emmanuel Misson=Mission Tample=Temple Catholice=Catholic Bapist=Baptist Arberdeen=Aberdeen Pavillion=Pavilion
 Pavillon=Pavilion Vidlet=Violet Magnolla=Magnolia Intergrated=Integrated Masion=Mansion Dormintory=Dormitory Convertion=Convention Adminstration=Administration Administeration=Administration Headquaters=Headquarters Industrlal=Industrial
 Rehabilitaion=Rehabilitation Luthern=Lutheran Hopsital=Hospital Hosptial=Hospital Technoloy=Technology Chruch=Church Chaple=Chapel Metropolitian=Metropolitan Vechicle=Vehicle Memeorial=Memorial Stutents=Students Kindergarden=Kindergarten
 Ancilliary=Ancillary Quartersy=Quarters Assoication=Association Holines=Holiness Chmmber=Chamber Examinatiion=Examination Commerical=Commercial Bradury=Bradbury Habour=Harbour Dragor=Dragon Farden=Garden Secton=Section Barbeque=Barbecue
 Chueng=Cheung Shueng=Sheung HongKong=Hong_Kong KaiFong=Kaifong PetrolChina=PetroChina WareHouse=Warehouse MountainBike=Mountain_Bike MuiWo=Mui_Wo ChiSeng=Chi_Seng TongTak=Tong_Tak Shaukeiwan=Shau_Kei_Wan Shaukiwan=Shau_Kei_Wan Csw=Cheung_Sha_Wan Affilated=Affiliated Affliated=Affiliated Appartment=Apartment Aventue=Avenue Birdge=Bridge Boulervard=Boulevard Boulvard=Boulevard Bridege=Bridge Brillance=Brilliance Buisiness=Business Buliding=Building
 Chlidren's=Children's Combustiveis=Combustíveis Commerial=Commercial Commiunity=Community Commiunityy=Community Costuoms=Customs Cotal=Cotai Cultral=Cultural Demonstraion=Demonstration Easr=East Edificío=Edifício
 Educaiton=Education Engineerers=Engineers Expermiental=Experimental Expessway=Expressway Gardennn=Garden Gardenv=Garden Genral=General Houbour=Harbour Industy=Industry Institude=Institute Intechange=Interchange
 Inteligent=Intelligent Internation=International Internetional=International Kindegarden=Kindergarten Labotaroties=Laboratories Marítimio=Marítimo Midtwon=Midtown Neibourhood=Neighbourhood Nouth=North Panarama=Panorama
 Pentacostal=Pentecostal Pinapple=Pineapple Plaze=Plaza Praca=Praça Raod=Road Recreatation=Recreation Resevoir=Reservoir Reshersal=Rehearsal Restdential=Residential Roadc=Road Rpad=Road Sideroad=Side_Road Sqaure=Square
 Steet=Street Techology=Technology Tempary=Temporary Traning=Training Universitiy=University Unversity=University Vilage=Village Widsom=Wisdom'''.split())
PLACED = {'Guandong': ('Guangdong', re.compile('[观觀关關官冠管贯馆莞][东東洞冻栋董动]')), 'Dongguang': ('Dongguan', re.compile('[东東洞冻][光广廣]'))}      # only when the Chinese name does not say that the spelling is right: 观洞水库 is Guandong Reservoir
_PW = re.compile(r'\b('+'|'.join(PLACED)+r')\b')
_W = re.compile(r'\b('+'|'.join(SPELL)+r')\b')
WHOLE = {'Tung chun Court': 'Tung Chun Court', "Raphael's Catholic Cemetery (Cheung Sha Wan)": "St. Raphael's Catholic Cemetery", 'NWFB and Citybus Wong Chuk Hang Depot': 'Citybus Wong Chuk Hang Depot', 'Citybus/NWFB Wong Chuk Hang Depot': 'Citybus Wong Chuk Hang Depot',
         'Union Square towers': 'Union Square', 'Shun Hing Square (Diwang)': 'Shun Hing Square', 'OCT Tower (KPF)': 'OCT Tower', 'Ping An Bank Building (former SDB)': 'Ping An Bank Building',
         'Wanzi Port': 'Wanzai Port', 'Wanzi South Road': 'Wanzai South Road', 'Wānzǐ South Road': 'Wanzai South Road', 'Wanzi Seafood Street': 'Wanzai Seafood Street'}      # 湾仔, Zhuhai: the pinyin is Wanzai, as the station Wanzai North
WHOLEZ = {'城巴新巴黃竹坑車廠': '城巴黃竹坑車廠', '黄大仙信俗文化馆': '黃大仙信俗文化館', '佳宝集團中心': '佳寶集團中心', '逸豪洒店': '逸豪酒店', '港莲二村': '港蓮二村', '青州湾码头': '青洲灣碼頭', '中英街警世钟': '中英街警世鐘', '中国石化': '中國石化', '十三皇宫': '十三皇宮'}
# corrected second names, each only on its own side of the border: Chinese name|name in the source -> name, or null for the Chinese name alone (misspelt proper names, Cantonese or old spellings on the mainland)
NAMES = [json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'names.json')))[k] for k in ('mainland', 'hong_kong_macau')]
PLACES = {'area', 'quarter', 'hood', 'village', 'hamlet', 'locality', 'district', 'town', 'city', 'island'}
_COMM = re.compile(r'(?i)\b(residential|community|communities|neighbou?rhood|committee|village|administrative|service|cent(?:er|re)|sub-?district)\b')
_HALF = re.compile(r'(?i)(.{2,}?)(?:\s*[/·–-]\s*|\s+)(\1)'); TWICE = {'中国联通佛山佛山分公司': '中国联通佛山分公司', '开创大道大道辅路': '开创大道辅路', '云庆璐': '云庆路'}
_STR = re.compile(r'\b(Road|Street|Avenue|Lane|Highway)(?: \1\b)+')
def once(t):
    """a name that is the same text twice: one of them (OMA OMA is called so)"""
    m = _HALF.fullmatch(t.strip()); return t if not m or t.upper() == 'OMA OMA' else m[2] if m[1].isupper() else m[1]
def name(z, e, kind='', reg=0):
    """second name after the corrections; areas of the mainland called 社区 have it without the word for it; reg: 0 mainland, 1 Hong Kong and Macau"""
    N = NAMES[1 if reg else 0]
    z = z and once(TWICE.get(z, z)); e = e and _STR.sub(r'\1', once(e)); e = e and _PW.sub(lambda m: m[1] if z and PLACED[m[1]][1].search(z) else PLACED[m[1]][0], e)
    if z and e and z+'|'+e in N: return z, N[z+'|'+e]
    fix = lambda t: _W.sub(lambda m: SPELL[m[1]].replace('_', ' '), t); e = fix(e) if e else e; z = fix(z) if z else z
    if z and e and z.casefold() == e.casefold(): z, e = (e if z.isupper() else z), None
    if z and e and z+'|'+e in N: return z, N[z+'|'+e]
    if e and z and kind in PLACES and z.endswith(('社区', '社区居委会')): e = ' '.join(_COMM.sub('', e).split()) or None; e = e and e[:1].upper()+e[1:]
    if e and z and kind == 'estate' and z.endswith('社区') and re.fullmatch(r"[A-Z][a-z']+ (Community|Neighbou?rhood)", e): e = e.split()[0]
    return z, e
_FORM = re.compile(r'(?i)[\s,.&-]*((co|ltd|limited|kimited|company|corporation|inc|industries)\b[\s,.]*)*')
def bracket(t):
    """without the bracket at the end of a name; one in the middle goes only when nothing but the form of the company follows"""
    m = re.match(r'(.*?)\s*[(（]([^()（）]*)[)）]\s*(.*)$', t)
    if not m or t.count('(') > 1 and ')' in m[3] or _FORM.fullmatch(m[3]): return re.sub(r'\s*[(（].*$', '', t) or t
    return f'{m[1]} ({m[2]}) {m[3]}'.strip()
def english(t):
    if not t: return t
    t = re.sub(r'^(.{5,}?)\1+$', r'\1', t); t = _W.sub(lambda m: SPELL[m[1]].replace('_', ' '), t); t = WHOLE.get(t, t)
    t = re.sub(r'([a-z])((?:Tower|Block|Laboratory|College|House)(?: \d+)?)$', r'\1 \2', t); t = re.sub(r'([a-z])(Laboratory Block)', r'\1 \2', t); t = re.sub(r'\bSt\.(?=[A-Z])', 'St. ', t)
    if t == t.lower() and re.search('[a-z]{3}', t): t = ' '.join(w if i and w in ('of', 'the', 'and', 'at', 'in', 'on', 'de', 'do', 'da') else w[:1].upper()+w[1:] for i, w in enumerate(t.split(' ')))
    return t or None
def chinese(t, reg):
    if not t: return t
    t = WHOLEZ.get(t, t); t = re.sub(r'(?<![\d-])(\d[\dA-Za-z\-]*)[號号]? \1[號号]?$', r'\1', t)      # 大埔道8623 8623
    return t.replace('哥連臣', '歌連臣') if reg else t
# descriptions, building sites, codes, climbing rocks: no names
_NOZ = re.compile(r'工地|地盤辦公室|地盘办公室|项目部|售楼|营销中心|指挥部$|样板|^(燒烤|烧烤)(地點|场|場|區|区|点)$|(入口|出口|崖底)$|^[\dA-Za-z] ?字石$|自殺崖|^无名|待建|废弃|规划中|在建|拟建|公厕|厕所|已停运|空地|紧[急级]出口')
_NOE = re.compile(r"(?i)site office|\bAOP\b|^intake\b|lawn area|open area|wire mesh|\bBBQ site$|^(upper|lower) bbq|^bbq|^barbecue (area|site)s?$|unnamed|storey tower|\bto let\b|^for sale|^\d[\d\-.,/)#]*$")
_ROCK = re.compile(r"(?i)^pillbox\b|\b(crag|buttress|outcrop|flakes|slab)\b|^split boulder$|sir cecil's stump|suicide wall")      # Hong Kong only: climbing rocks, codes of pillboxes
_PART = re.compile(r'^(第?[一二三四五六七八九十]|第?\d{1,2}|[A-Z]\d?|东|西|南|北|中|主|副|裙|新|旧|前|后|後|東|左|右)?(号|號|栋|棟|座)?\s*(学生|教师|行政|门诊|住院|急诊|医技|综合|教学|实验|办公|理科|文科|高中|初中|男生|女生|科研|辦公|教學|大學)*(区|區|期|座|栋|棟|幢|塔|楼|樓|大楼|大樓|翼|门|門|门楼|宿舍|宿舍楼)$|^(食堂|饭堂|仓库|车间|办公室|岗亭|门|会所|操场|游泳池|泳池|篮球场|足球场|网球场|凉亭|亭子|幼儿园|服务中心|游客中心|公园|广场)$')      # part of a place whose own name is missing: 南塔, 二期, 教学楼
_NOL = re.compile(r'\d|[左右中]源|[左右]支|支$|(?<!花)源$|[左右][坑澗涧溪]$|左左|右右|/|供水計劃|供水计划')
PLACE = {('打鼓嶺', 57, -61): 'hamlet'}      # took the rank of the better known place of the same name (kilometres east, north)
TWIN = re.compile('(市中心|城中心|中心|中|市)$')
def twin(T):
    """names of Hong Kong and Macau made of a larger name beside them and 市中心, 中 or 市: only the larger one stays; market villages (… Shi) are places of their own"""
    A = {}; out = set()
    for r in T:
        if r['reg'] and r['zh'] and r['kind'] in PLACES and not (r['en'] or '').endswith(' Shi'): A.setdefault(r['zh'], []).append(r)
    for z, R in A.items():
        m = TWIN.search(z)
        if m and any(b['rank'] > r['rank'] and abs(b['x']-r['x']) < 1500 and abs(b['y']-r['y']) < 1500 for b in A.get(z[:m.start()], ()) for r in R): out.add(z)
    return out
@functools.lru_cache(1)
def TWINS():
    import pyarrow.parquet as pq
    return twin(pq.read_table(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../data/derived/carto_pts.parquet'), columns=['kind', 'zh', 'en', 'x', 'y', 'rank', 'reg']).to_pylist())
def _low(t): return bool(t) and not re.search(r'\b[A-Z\u00c0-\u00de]|[A-Z]', t)
def points(T):
    """list of records with kind, zh, en, reg, x, y, src"""
    out = []; W = twin(T)
    for r in T:
        reg = r['reg']
        if reg and r['zh'] in W and r['kind'] in PLACES: continue
        if not r['zh'] and _low(r['en']) and re.search('[A-Za-z]', r['en'] or ''): continue      # written small: a description
        z, e = script(chars(r['zh'], reg), chars(r['en'], reg))
        z, e = name(z, e, r['kind'], reg)
        if z and _NOZ.search(z) or e and _NOE.search(e) or reg and _ROCK.search((z if z and re.search('[A-Za-z]{4}', z) else '')+(e or '')) and not (z and (e or '').startswith('Pillbox')): continue
        if r['src'] == 'natural=rock' and not z: continue
        z = chinese(z, reg); e = english(e)
        if not z and not e: continue
        if z == e: e = None
        if z and _PART.match(z) and r['kind'] not in ('quarter', 'town', 'village', 'hamlet', 'hood', 'locality'): continue
        if z and e and re.fullmatch('[A-Z][a-z]{15,}', e): e = None      # syllables run together
        k = PLACE.get((z, round(r['x']/1e3), round(r['y']/1e3))); r = dict(r, zh=z, en=e)
        if k: r.update(kind=k, rank=24.)
        out.append(r)
    return out
def lines(T):
    out = []
    for r in T:
        if r['tun'] or r['typ'] == 'river' and _NOL.search((r['zh'] or '')+(r['en'] or '' if not r['zh'] else '')): continue      # under ground; numbered or sided branches of hiking catalogues
        z, e = chinese(chars(r['zh'], r['reg']), r['reg']), english(chars(r['en'], r['reg'])); z, e = name(*script(z, e), reg=r['reg']); z = re.sub('支叉$', '', z) if z else z
        if r['typ'] == 'river' and e and re.search(r'\b(Gap|Pass|Scheme)$', e): e = None      # name of the pass beside it
        if z and z.startswith('南湾南路') and e == 'Wanzai South Road': e = None      # the source gives it the English name of 湾仔南路
        if z or e: out.append(dict(r, zh=z, en=e))
    return out
FULL = {'广州南': ('广州南站', 'Guangzhou South Railway Station'), '广州东': ('广州东站', 'Guangzhou East Railway Station'), '广州北': ('广州北站', 'Guangzhou North Railway Station'), '广州白云': ('广州白云站', 'Guangzhou Baiyun Railway Station'), '佛山西': ('佛山西站', 'Foshan West Railway Station'),
    '佛山': ('佛山火车站', 'Foshan Railway Station'), '东莞西': ('东莞西站', 'Dongguan West Railway Station'), '深圳北': ('深圳北站', 'Shenzhen North Station')}      # written in full, as on the station plates (src/stations/equip.py)
# English names of lines, where the source has two forms for the same Chinese part
LINE_EN = {'PLF': 'Pazhou–Lianhuashan · Foshan–Dongguan Intercity', 'SS': 'Guangzhou–Shenzhen Intercity South Ext.', 'SHD': 'Shenzhen–Huizhou Intercity Dapeng Branch', 'GFW': 'Guangfo West Ring Intercity', 'GZ28': 'Line 28 · Foshan–Guangzhou–Dongguan Intercity', 'FS3E': 'Foshan Line 3 East Ext.'}
BADGE = dict(MOT='氹仔線|Taipa Line', MOH='橫琴線|Hengqin Line', MOSP='石排灣線|Seac Pai Van Line', MOE='東線|East Line', MOS='南線|South Line', MOW='西線|West Line', GZ24='24', GZ8E='8', FS13='F13', FS3E='F3')      # lines without a code in rail.json; in Macau the lines are known by name, second language after |
def stations(T):
    for x in T['stations']: x['zh'], x['en'] = chars(x['zh'], 0) or x['zh'], re.sub(r' \((Metro|Railway)\)$', '', chars(x['en'], 0) or '') or None
    for x in T['stations']:
        x['zh'], x['en'] = script(*FULL.get(x['zh'], (x['zh'], x['en'])))
        for l in x['lines']:
            for v in l.get('leaving') or []:
                for k in ('term', 'next'): v[k+'_zh'], v[k+'_en'] = FULL.get(v.get(k+'_zh'), (v.get(k+'_zh'), v.get(k+'_en')))
    for l in T['lines']: l['badge'] = l['badge'] or BADGE.get(l['id'], '')
    for l in T['lines']: l['zh'], l['en'] = chars(l['zh'], 0) or l['zh'], chars(l['en'], 0)
    return T
def key(n):
    """one key for spellings of the same name"""
    n = re.sub(r'(?i)\bs\.? ?k\.? ?h\.?\b', 'skh', n or ''); n = n.lower().replace('臺', '台').replace('saint ', 'st '); return re.sub(r'[\W_]+', '', n) or n
