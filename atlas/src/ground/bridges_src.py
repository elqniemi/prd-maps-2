"""Documented big-bridge data -> bridges_src.json (deck control for build.py) and data/derived/bridges.json (modelling). z = m above sea level.
pq: pylon position quality 0 official outline, 1 mapped in OSM or measured on Sentinel-2 (about 10 m), 2 derived from span length + imagery/channel marks, hq: height quality 1 published, 2 estimated."""
import json,sys,math,numpy as np
A='/home/user/prd-atlas'; sys.path.insert(0,A+'/src/common'); from proj import ll2xy,xy2ll
def along(p,q,d):   # point at distance d from p toward q
    a=np.array(ll2xy(*p),float);b=np.array(ll2xy(*q),float); c=a+(b-a)/np.hypot(*(b-a))*d; lo,la=xy2ll(*c); return [round(float(lo),6),round(float(la),6)]
B=[]
def add(name,en,typ,pyl,deck,spans,planes,status='open',rail=False,shape='H',base=None,bname=None,r=45,note='',**k):
    """pyl: list of (lon,lat,top z,pq,hq); spans: list of (list of lon/lat axis, deck z)"""
    B.append(dict(name=name,en=en,type=typ,status=status,rail=rail,pylons=[dict(lon=p[0],lat=p[1],top=p[2],pos_q=p[3],h_q=p[4],shape=p[5] if len(p)>5 else shape) for p in pyl],deck_z=deck,cable_planes=planes,spans=[dict(axis=s[0],deck=s[1],r=r) for s in spans],base_z=base,name_match=bname,note=note,**k))
P1,P2=(113.72936,22.28303),(113.73386,22.28305)
add('港珠澳大桥 青州航道桥','HZMB Qingzhou Channel Bridge','cable-stayed',[(*P1,163,1,1),(*P2,163,1,1)],46,[([P1,P2],46)],2,main_span=458,shape='H (Chinese-knot top)',base=16,bname='港珠澳大桥')
J=[(113.64705,22.24806),(113.64947,22.24866),(113.6519,22.24928)]
add('港珠澳大桥 江海直达船航道桥','HZMB Jianghai Direct Ship Channel Bridge','cable-stayed',[(*p,110,1,1) for p in J],30,[([J[0],J[2]],30)],1,main_span=258,shape='dolphin (single steel mast)')
K=[(113.5954,22.21978),(113.59753,22.22116)]
add('港珠澳大桥 九洲航道桥','HZMB Jiuzhou Channel Bridge','cable-stayed',[(*p,120,1,1) for p in K],44,[([K[0],K[1]],44)],1,main_span=268,shape='sail')
E=(113.7334,22.55786); W=(113.71809,22.55312)
add('深中大桥 (伶仃洋大桥)','Shenzhen–Zhongshan Bridge (Lingdingyang Bridge)','suspension',[(*E,270,1,1),(*W,270,1,1)],91,[([W,E],89)],2,main_span=1666,side_spans=[580,580],shape='portal',base=20,bname='深中大桥|深中通道',anchorages=[along(E,W,-580),along(W,E,-580)])
Z=[(113.63341,22.55676),(113.62793,22.55533)]
add('中山大桥 (深中通道)','Zhongshan Bridge (Shenzhen–Zhongshan Link)','cable-stayed',[(*p,213.5,1,2) for p in Z],62,[([Z[0],Z[1]],62)],2,main_span=580,shape='diamond')
add('虎门大桥','Humen Pearl River Bridge','suspension',[(113.6121,22.7950,150,1,1),(113.6194,22.7992,150,1,1)],66,[([(113.6121,22.7950),(113.6194,22.7992)],66)],2,main_span=888,shape='portal',base=20,bname='虎门大桥')
add('虎门大桥辅航道桥','Humen Bridge auxiliary channel bridge','girder',[],49,[([(113.60305,22.7894),(113.6050,22.7909)],49)],0,main_span=270)
xy=lambda x,y:[round(float(v),6) for v in xy2ll(x,y)]
add('南沙大桥 坭洲水道桥','Nansha Bridge – Nizhou Channel','suspension',[(113.55746,22.88623,260,1,1),(113.57354,22.88318,260,1,1)],68,[([(113.55746,22.88623),(113.57354,22.88318)],68)],2,main_span=1688,side_spans=[658,522],shape='portal',base=22,bname='南沙大桥')
add('南沙大桥 大沙水道桥','Nansha Bridge – Dasha Channel','suspension',[(113.51359,22.88088,193,1,1),(113.52414,22.88551,193,1,1)],57,[([(113.51359,22.88088),(113.52414,22.88551)],57)],2,main_span=1200,side_spans=[360,480],shape='portal')
add('狮子洋大桥','Shiziyang Bridge','suspension',[(113.55363,22.85062,342,2,1),(113.57397,22.85626,342,2,1)],70,[([(113.55363,22.85062),(113.57397,22.85626)],70)],2,main_span=2180,shape='portal, double-deck truss girder',status='construction',base=24,bname='狮子洋大桥|狮子洋通道',note='towers topped out 2026-03-26; no main cables yet (2026-10); opening planned 2028')
HM=[(113.08418,22.00726),(113.09081,22.00933),(113.09748,22.01136)]; GP=[(113.11813,22.01958),(113.12436,22.02263)]
add('黄茅海大桥','Huangmaohai Bridge','cable-stayed',[(*p,254.7,1,1) for p in HM],66,[([HM[0],HM[1],HM[2]],66)],2,main_span=720,shape='single column, narrow waist',base=20,bname='黄茅海大桥')
add('高栏港大桥','Gaolan Port Bridge','cable-stayed',[(*p,254.7,1,1) for p in GP],70,[([GP[0],GP[1]],70)],2,main_span=700,shape='single column, narrow waist')
T=[((114.06759+114.0677)/2,(22.34951+22.34916)/2),((114.0804+114.08051)/2,(22.35308+22.35273)/2)]
add('青馬大橋','Tsing Ma Bridge','suspension',[(*p,206,0,0) for p in T],70,[([T[0],T[1]],70)],2,main_span=1377,shape='portal',rail=True,rail_deck_drop=7)
S=[(114.05722,22.34527),(114.05382,22.34304)]
add('汲水門大橋','Kap Shui Mun Bridge','cable-stayed',[(*S[0],150,0,0),(*S[1],150,0,0)],56,[([S[0],S[1]],56)],2,main_span=430,shape='H',rail=True,rail_deck_drop=7)
Q=[(114.07788,22.36762),(114.0798,22.364),(114.08185,22.36015)]
add('汀九橋','Ting Kau Bridge','cable-stayed',[(*Q[0],170,0,0),(*Q[1],198,0,0),(*Q[2],163,0,0)],70,[([Q[0],Q[2]],70)],4,main_span=475,side_spans=[127,448,475,127],shape='single mast')
C=[(114.12236,22.32283),(114.11474,22.32868)]
add('昂船洲大橋','Stonecutters Bridge','cable-stayed',[(*p,298,0,0) for p in C],80,[([C[0],C[1]],80)],2,main_span=1018,shape='single tapered mast (steel top)')
add('深圳灣公路大橋','Shenzhen Bay Bridge','cable-stayed',[(113.95592,22.47591,158.7,0,0),(113.94833,22.48537,139,1,1)],42,[([(113.9549,22.4772),(113.9569,22.4747)],42),([(113.9492,22.4843),(113.9474,22.4865)],42)],1,main_span=210,shape='single inclined mast',base=14,bname='深圳灣公路大橋|深圳湾公路大桥|深圳灣大橋|深圳湾大桥')
SV=[(113.534283,22.176143),(113.535027,22.174699)]   # Sentinel-2 (four quarters): bright pylon heads 177 m apart
add('西灣大橋','Sai Van Bridge','cable-stayed',[(*p,85,1,1) for p in SV],36,[(SV,36)],2,main_span=180,shape='M-shaped twin',rail=True,rail_deck_drop=6.4,note='clearance 28 m above the highest tide (Macau Official Gazette 2022/50) = 29.6 m msl + double-deck box girder')
FB=[[(113.56334,22.18948),(113.56334,22.19048)],[(113.56336,22.17990),(113.56336,22.18090)]]
add('友誼大橋','Friendship Bridge','cable-stayed',[],34,[(q,34) for q in FB],2,main_span=112,note='two humps; clearance 30 m above the highest tide (Macau Official Gazette 2022/50) + girder c. 2.4 m; navigation openings read from Sentinel-2')
add('澳門大橋','Macau Bridge','truss girder',[],36,[([(113.57302,22.1850),(113.57327,22.1763)],36)],0,main_span=280,note='two navigation spans of 280 m (centres 22.1837 and 22.1775 N, Sentinel-2), clearance 30 m above 2.344 m msl, structures below 53 m (dsop.gov.mo monitoring report 2025); girder c. 3.5 m')
add('珠江黄埔大桥 南汊悬索桥','Huangpu Bridge – south branch','suspension',[(113.47298,23.06715,192.5,1,2),(113.47857,23.07544,192.5,1,2)],66,[([(113.47298,23.06715),(113.47857,23.07544)],66)],2,main_span=1108,shape='portal',base=16,bname='黄埔大桥')
if __name__=='__main__':
    json.dump(B,open(A+'/src/ground/bridges_src.json','w'),ensure_ascii=False,indent=1); print(len(B)); [print(b['name'],[round(math.dist(ll2xy(p['lon'],p['lat']),ll2xy(q['lon'],q['lat']))) for p,q in zip(b['pylons'],b['pylons'][1:])],b['main_span']) for b in B]
