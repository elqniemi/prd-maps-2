"""Line identities, colours, rolling stock used by the station generator."""
# id: (zh, en, colour, cars, car length m, car width m, doors per side, livery)
HK = {
 'TWL': ('荃灣綫','Tsuen Wan Line','#ED1D24',8,22.5,3.1,5,'mtr'),   'KTL': ('觀塘綫','Kwun Tong Line','#00AB4E',8,22.5,3.1,5,'mtr'),
 'ISL': ('港島綫','Island Line','#007DC5',8,22.5,3.1,5,'mtr'),     'TKL': ('將軍澳綫','Tseung Kwan O Line','#7D499D',8,22.5,3.1,5,'ktrain'),
 'EAL': ('東鐵綫','East Rail Line','#53B7E8',9,24.0,3.1,5,'eal'),   'TML': ('屯馬綫','Tuen Ma Line','#923011',8,24.0,3.1,5,'tml'),
 'TCL': ('東涌綫','Tung Chung Line','#F7943E',8,22.5,3.1,5,'tcl'),  'AEL': ('機場快綫','Airport Express','#00888A',8,22.5,3.1,2,'ael'),
 'DRL': ('迪士尼綫','Disneyland Resort Line','#F173AC',4,22.5,3.1,5,'drl'), 'SIL': ('南港島綫','South Island Line','#BAC429',3,22.5,3.1,5,'sil'),
 'LRT': ('輕鐵','Light Rail','#D3A809',1,20.2,2.65,3,'lrt'),      'HSR': ('高速鐵路','High Speed Rail','#9A9C9D',8,25.0,3.38,1,'hsr'),
}
def norm(s): return (s or '').replace('线','綫').replace('線','綫').replace(' ','').lower()
KEYS = [(norm(k), i) for i, v in HK.items() for k in v[:2]] + [('islandline','ISL'),('airportexpress','AEL'),('tungchungline','TCL'),('disneyland','DRL'),('高速','HSR')]
def hk_line(text):
    """all line ids named in a text, in order of appearance"""
    t = norm(text); f = {}
    for k, i in KEYS:
        p = t.find(k)
        while p >= 0:
            if not (k == 'islandline' and t[max(0, p-5):p] == 'south') and not (k == norm('港島綫') and t[max(0, p-1):p] == '南'): f[i] = min(p, f.get(i, 9999)); break
            p = t.find(k, p+1)
    return [i for i, _ in sorted(f.items(), key=lambda a: a[1])]
# lines at each HK station (fallback when a platform text carries no line name); EN venue name without "Station"
_seq = {
 'TWL': 'Central|Admiralty|Tsim Sha Tsui|Jordan|Yau Ma Tei|Mong Kok|Prince Edward|Sham Shui Po|Cheung Sha Wan|Lai Chi Kok|Mei Foo|Lai King|Kwai Fong|Kwai Hing|Tai Wo Hau|Tsuen Wan',
 'KTL': 'Whampoa|Ho Man Tin|Yau Ma Tei|Mong Kok|Prince Edward|Shek Kip Mei|Kowloon Tong|Lok Fu|Wong Tai Sin|Diamond Hill|Choi Hung|Kowloon Bay|Ngau Tau Kok|Kwun Tong|Lam Tin|Yau Tong|Tiu Keng Leng',
 'ISL': 'Kennedy Town|HKU|Sai Ying Pun|Sheung Wan|Central|Admiralty|Wan Chai|Causeway Bay|Tin Hau|Fortress Hill|North Point|Quarry Bay|Tai Koo|Sai Wan Ho|Shau Kei Wan|Heng Fa Chuen|Chai Wan',
 'TKL': 'North Point|Quarry Bay|Yau Tong|Tiu Keng Leng|Tseung Kwan O|Hang Hau|Po Lam|LOHAS Park',
 'EAL': 'Admiralty|Exhibition Centre|Hung Hom|Mong Kok East|Kowloon Tong|Tai Wai|Sha Tin|Fo Tan|Racecourse|University|Tai Po Market|Tai Wo|Fanling|Sheung Shui|Lo Wu|Lok Ma Chau',
 'TML': 'Wu Kai Sha|Ma On Shan|Heng On|Tai Shui Hang|Shek Mun|City One|Sha Tin Wai|Che Kung Temple|Tai Wai|Hin Keng|Diamond Hill|Kai Tak|Sung Wong Toi|To Kwa Wan|Ho Man Tin|Hung Hom|East Tsim Sha Tsui|Austin|Nam Cheong|Mei Foo|Tsuen Wan West|Kam Sheung Road|Yuen Long|Long Ping|Tin Shui Wai|Siu Hong|Tuen Mun',
 'TCL': 'Hong Kong|Kowloon|Olympic|Nam Cheong|Lai King|Tsing Yi|Sunny Bay|Tung Chung', 'AEL': 'Hong Kong|Kowloon|Tsing Yi|Airport|AsiaWorld-Expo',
 'DRL': 'Sunny Bay|Disneyland Resort', 'SIL': 'Admiralty|Ocean Park|Wong Chuk Hang|Lei Tung|South Horizons'}
AT = {}
for l, s in _seq.items():
    for n in s.split('|'): AT.setdefault(n, []).append(l)
# approximate finish colour of each Hong Kong station (after Liang & Xiang, JAIC 39, 2025, fig. 6, and the project generated-hk-twin-game)
HUE = {'admiralty': '#0085B5', 'airport': '#979E9F', 'asiaworld-expo': '#E6E5E0', 'austin': '#B75F34', 'causeway-bay': '#AD8195', 'central': '#D31927', 'chai-wan': '#6A6B45', 'che-kung-temple': '#EEB370', 'cheung-sha-wan': '#B09250', 'choi-hung': '#346694', 'city-one': '#E6AD24', 'diamond-hill': '#28252C', 'disneyland-resort': '#175E4A', 'east-tsim-sha-tsui': '#F0CD32', 'exhibition-centre': '#AEBABC', 'fanling': '#94B84A', 'fo-tan': '#EB962B', 'fortress-hill': '#288043', 'hku': '#CBDB92', 'hang-hau': '#44B4D7', 'heng-fa-chuen': '#C73829', 'heng-on': '#82BBDD', 'hin-keng': '#84B268', 'ho-man-tin': '#A2ADA5', 'hong-kong': '#E6E4DB', 'hung-hom': '#D96E67', 'jordan': '#257254', 'kai-tak': '#E98A24', 'kam-sheung-road': '#B85D2A', 'kennedy-town': '#70B5B2', 'kowloon-bay': '#B50C30', 'kowloon': '#BC2132', 'kowloon-tong': '#00A4C6', 'kwai-fong': '#365427', 'kwai-hing': '#64502A', 'kwun-tong': '#CBD6D6', 'lohas-park': '#857586', 'lai-chi-kok': '#F0531B', 'lai-king': '#CF253C', 'lam-tin': '#1397BF', 'lei-tung': '#F88C1B', 'lo-wu': '#8EBA73', 'lok-fu': '#817E3C', 'lok-ma-chau': '#12938F', 'long-ping': '#E897A8', 'ma-on-shan': '#B992C4', 'mei-foo': '#219EC1', 'mong-kok-east': '#226648', 'mong-kok': '#D52F23', 'nam-cheong': '#E4DD89', 'ngau-tau-kok': '#818E71', 'north-point': '#EA8507', 'ocean-park': '#3FABE2', 'olympic': '#497BA9', 'po-lam': '#E58319', 'prince-edward': '#936B7E', 'quarry-bay': '#058582', 'racecourse': '#258A60', 'sai-wan-ho': '#DEAA13', 'sai-ying-pun': '#968DA9', 'sha-tin': '#B77694', 'sha-tin-wai': '#E6AAB0', 'sham-shui-po': '#038772', 'shau-kei-wan': '#353972', 'shek-kip-mei': '#747C26', 'shek-mun': '#E2CE59', 'sheung-shui': '#E9A528', 'sheung-wan': '#DFB07E', 'siu-hong': '#6AC9AF', 'south-horizons': '#939627', 'sung-wong-toi': '#C48A34', 'sunny-bay': '#8C9395', 'tai-koo': '#BC1721', 'tai-po-market': '#936B9A', 'tai-shui-hang': '#49B8B2', 'tai-wai': '#273B85', 'tai-wo-hau': '#B6BF55', 'tai-wo': '#C79727', 'tin-hau': '#F24F19', 'tin-shui-wai': '#E68C31', 'tiu-keng-leng': '#E5DC25', 'to-kwa-wan': '#94CFE3', 'tseung-kwan-o': '#C8271A', 'tsim-sha-tsui': '#F6D806', 'tsing-yi': '#90B6BC', 'tsuen-wan': '#B71E49', 'tsuen-wan-west': '#B13A29', 'tuen-mun': '#216794', 'tung-chung': '#7365B0', 'university': '#26AACF', 'wan-chai': '#D3DB69', 'whampoa': '#70A2D9', 'wong-chuk-hang': '#ECE3CD', 'wong-tai-sin': '#F6C710', 'wu-kai-sha': '#914737', 'yau-ma-tei': '#BCB8A4', 'yau-tong': '#E2C725', 'yuen-long': '#55C9CE'}
