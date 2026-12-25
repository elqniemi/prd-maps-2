"""Line table: ids from the schematic network + how to recognise each line's own tracks in OSM."""
import json,sys,os,re; sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/metro-map/src')
from net import L as L0
NET2='/home/user/metro-map/v2/network.json'; NET1='/home/user/metro-map/data/net.json'
# way-name regexes (O = operating track, F = construction / proposed track); relation ids or relation-name regexes
W={}
def w(i,names,rels='',**k): W[i]=dict(names=re.compile(names) if names else None,rels=re.compile(rels) if rels else None,**k)
w('GZ1','广州市轨道交通一号线','^地铁 1号线：.*(西塱)')
for n in(2,3,4,5,6,7,8,9,10,11,12,13,14,21): w(f'GZ{n}',f'广州地铁{n}号线',f'^地铁 {n}号线')
for i,p in {'GZ2':'嘉禾望岗|广州南站','GZ7':'燕山','GZ9':'飞鹅岭','GZ10':'西塱','GZ12':'浔峰岗|二沙岛','GZ4':'黄村','GZ5':'滘口','GZ6':'香雪','GZ3':'机场北|海傍|番禺|天河客运站|同和|永泰|白云大道北|嘉禾','GZ11':'环','GZ13':'新沙','GZ14':'乐嘉路|镇龙','GZ21':'增城','GZ8':'万胜围'}.items():
    W[i]['rels']=re.compile(rf'^地铁 {i[2:]}号线.*({p})')
w('GZ8B','广州地铁24号线'); W['GZ8']['names']=re.compile('广州地铁(8号线(北延段)?|24号线)$'); w('GZ18','广州地铁18号线','^地铁 18号线|广州地铁18号线')
w('GZ18S','18号线南延|南沙至珠海|南珠中城际','南珠中城际'); w('GH','广州地铁18号线$'); w('FB','广州地铁22号线','广州地铁22号线')
w('GZ22','广州地铁22号线','^地铁 22号线'); w('GZ23','23号线（预留）'); w('GZ28','佛穗莞城际'); w('GZ19',None); w('GZ26',None); w('GZ15',None); w('GZ24','广州地铁24号线')
w('APM','珠江新城旅客','APM线：'); w('GF','广佛地铁','广佛线'); w('THZ1','海珠有轨','海珠有轨'); w('THP1','黄埔有轨电车1','黄埔有轨电车1'); w('THP2','黄埔有轨电车2','黄埔有轨电车2')
w('FS2','佛山地铁2号线','地铁 2号线：.*南庄'); w('FS3','佛山地铁3号线','地铁 3号线：.*顺德学院'); w('FS4','佛山地铁4号线'); w('FS11','佛山地铁11号线'); w('FS13','佛山地铁13号线')
w('TNH1','南海有轨电车1','南海有轨电车1'); w('TNH2','南海有轨电车2'); w('TGM1','高明区','高明区')
w('DG1','东莞轨道交通1号线','地铁 1号线：.*梅塘'); w('DG2','东莞轨道交通2号线','地铁 2号线：.*虎门火车站'); w('DG3','^3号线$'); w('DG4','^4号线 Line 4$')
for n in(1,2,3,4,5,7,9,10,11,12,13,14,15,16,17,18,19,20,21,22,25,27,29,32): w(f'SZ{n}',f'深圳地铁{n}号线')
R={'SZ1':'地铁 1号线：.*罗湖','SZ2':'2&8号线','SZ3':'地铁 3号线: .*福保','SZ4':'地铁 4号线：.*福田口岸','SZ5':'地铁 5号线：.*赤湾','SZ7':'地铁 7号线: ','SZ9':'地铁 9号线：.*文锦','SZ10':'地铁 10号线：.*双拥街','SZ11':'地铁 11号线: ','SZ12':'地铁 12号线: ','SZ13':'深圳地铁13号线: ','SZ14':'地铁 14号线: .*沙田','SZ16':'地铁 16号线: ','SZ17':'深圳地铁17号线','SZ19':'深圳地铁19号线','SZ20':'地铁 20号线: ','SZ29':'深圳地铁29号线'}
for i,r in R.items() : W[i]['rels']=re.compile(r)
W['SZ2']['names']=re.compile('深圳地铁[28]号线')
w('SZ6','深圳地铁6号线$','地铁 6号线：.*松岗'); w('SZ6B','深圳地铁6号线支线','6号线支线'); w('SZ14E','深圳地铁14号线')
w('TLH','深圳有轨电车','深圳有轨电车'); w('SKY','坪山云巴1号线','坪山云巴'); w('HZ1',None)
w('AEL','Airport Express|Lantau and Airport','^機場快綫'); w('TCL','Tung Chung Line|Lantau and Airport|東涌線','^東涌綫'); w('DRL','Disneyland Resort','Disneyland Resort')
w('EAL','東鐵綫 MTR East Rail Line$','東鐵綫.*East Rail Line'); w('KTL','Kwun Tong Line','Kwun Tong Line'); w('TWL','Tsuen Wan Line','Tsuen Wan Line'); w('ISL','港鐵港島綫','Island Line$')
w('TKL','Tseung Kwan O Line','Tseung Kwan O Line$'); w('TML','Tuen Ma Line','Tuen Ma Line'); w('SIL','South Island Line( \\(|$)','^南港島綫'); w('SILW','西段'); w('NOL','Northern Link','北環綫'); w('NIL','North Island')
w('HSWRL','港深西部'); w('EKL','東九龍智慧|East Kowloon|East Ko'); w('KTG','Kai Tak'); w('LR','輕鐵|Light Rail','Light Rail \\d'); w('HKT','電車|Tramways|Happy Valley','香港電車.*(至)'); w('PEAK','Peak Tram','Peak Tram')
w('MOT','氹仔線','Linha da Taipa'); w('MOH','橫琴線','Linha de Hengqin'); w('MOSP','石排灣線','Seac Pai Van'); w('MOE','東線'); w('MOS',None); w('MOW',None); w('HQ1',None); w('QYM','清远.*磁','清远长隆')
w('S5','穗深城际线','穗深城际：'); w('SS','穗深城际铁路南延|穗深城际线'); w('GDE','广州东环|广佛南环|广佛环线','广州东环-广佛南环-广肇'); w('PLF','琶莲|佛莞','琶莲-佛莞城际：')
w('GZQ','广肇城际','广州东环-广佛南环-广肇'); w('GHZ','广惠城际|佛莞','^广惠城际: '); w('GQY','广清城际','^广清城际：'); w('GZH','广珠城际|江门线','^广珠城际铁路|^江门线'); w('ZJ','珠机城际','珠机城际')
w('GSR','广深线|广茂线|京广线','广深城际：'); w('GFW','广佛西环'); w('SH','深惠城际线|深惠城际(铁路)?$','深惠城际线'); w('SHD','大鹏支线','大鹏支线'); w('SD','深大城际','深大城际'); w('GZL','荔南联络线')
w('XRL','广深港高速|廣深港高速','G6581|G6582|廣深港高鐵香港段'); w('JGH','京广高速线'); w('GGH','贵广客专|南广线'); w('GZJ','广湛高速'); w('JZH','深湛线|江门线'); w('XSH','杭深线|厦深'); w('GSH','京港高速线|龙龙|深圳北联络'); w('GST','甬广高速|广汕')
w('HSJ','深湛线|深江|深圳机场东'); w('SSH','深汕高速'); w('HZZ','珠肇高速|江门疏解'); w('HGH','广河高速|永清广|广河'); w('HGZA','广中澳|广中珠澳'); w('NZH','南珠高速线')
RING={'SZ15'}; EXIT={'GSH':'E','JGH':'N','GGH':'W','GZJ':'W','JZH':'W','XSH':'E','GST':'E','SSH':'E'}
NOTWO={'PEAK','HKT','LR','THP1','THP2','TLH','TGM1','DRL'}         # single track / loops: never duplicate sideways
LEFT={'HK','IC','HSR','MO'}                                           # systems running on the left (national railway, MTR)
ORDER={('GZ8','U'):['凤翔路','江高','江村','江府']}
VIA={('HGH','U',1):(-49700.,43800.)}
SYSN={'Guangzhou':'GZ','Foshan':'FS','Dongguan':'DG','Shenzhen':'SZ','Huizhou':'HZ','Hong Kong':'HK','Macao':'MO','Zhuhai':'ZH','ZH':'ZH','Qingyuan':'QY','Intercity':'IC','High-speed':'HSR'}
def lines():
    out={k:{a:b for a,b in v.items() if a!='open'} for k,v in L0.items()}
    if os.path.exists(NET2):
        for l in json.load(open(NET2))['lines']: out[l['id']]=dict(id=l['id'],badge=l['badge'],zh=l['zh'],en=l['en'],sys=SYSN.get(l['system'],l['system']),col=l['colour'],cls=l['class'])
    return out
