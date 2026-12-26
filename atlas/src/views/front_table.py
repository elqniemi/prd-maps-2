"""Writes src/lumen/fronts.json: light fronts and lamps seen from two viewpoints, set by hand (own observation, q "o").
Each row names the box a light takes in a picture of a camera (pixels of a picture PW wide); the ray through it meets our own building, whose wall gives plane and distance.
usage: front_table.py <camera> <scene dir of the camera>   (rows of the other camera stay)"""
import json,sys,os,numpy as np,numba as nb
H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path[:0]=[H,H+'../common']; from proj import ll2xy
import mood,shapely
def lin(h): c=np.array([h>>16&255,h>>8&255,h&255])/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
W0,W1,CY,GR,RD,BL,TQ,LI=0xfff3dc,0xffffff,0xffc24a,0x3cff5a,0xff3a30,0x3c52ff,0x38e8d8,0xc8b8ff
CAM='hk_braemar_wide'; PW=2576.
# id, box u0,v0,u1,v1, colour, level, pattern, options (at = point where the wall is taken, d = distance, face = turned to the camera, be = panel light, free default 1)
R=[
('park hotel blue',(1090,973,1188,1052),0x4438ff,.80,[['dots',36,20,1.1,1.75,.97,11]],dict(be=(0x141470,.07),free=0)),
('park hotel rooms',(1090,973,1188,1052),0xffe8c0,.9,[['dots',36,20,.9,1.1,.035,4]],dict(off=.4)),
('park hotel warm bars',(1090,973,1188,1052),0xffc090,.9,[['rect',.165,.0,.172,.7],['rect',.335,0,.342,1],['rect',.40,0,.407,.75],['rect',.60,.05,.607,1],['rect',.78,0,.787,.85],['rect',.93,0,.937,.6]],dict(off=.5)),
('park hotel base',(1090,1053,1189,1084),0xf0e4ff,.95,[['dots',46,8,.7,1.1,.72,7]],dict(be=(0x7068b0,.09),free=0)),
('park hotel side',(1076,976,1088,1078),0xfff0d0,.07,None,dict(be=(0xfff0d0,.07),free=0)),
('slab sign',(991,909,998,949),W1,3.2,[['text','CHUBB',0,0,1,1,2]],{}),
('slab screen',(955,908,984,927),W1,4.5,None,dict(be=(W1,4.5),free=0,face=1)),
('slab lower screen',(963,994,985,1010),0xf4fbff,1.5,None,dict(be=(0xbfe0ff,1.5),free=0,k=3)),
('bank tower roof line',(711,718.5,741,720.5),W0,2.2,[['rect',0,0,1,1]],dict(at=(726,724))),
('bank tower sign',(736,718,742,725),RD,3.,[['rect',.1,.1,.9,.9]],{}),
('plaza gold bars',(798,738,814,786),0xffa020,1.5,[['organ',6,.45,.32]],{}),
('plaza gold top',(803,735,807,745),0xffa020,1.5,[['dots',2,5,.7,.8,1]],{}),
('plaza left line',(776,746,779.5,787),0xffa020,1.5,[['bars',2,.6,0,1]],{}),
('plaza crown',(781,709,814,723),0xf6e3a0,.75,[['hbars',4,1.0,0,1]],{}),
('plaza mast',(792,655,795,668),0xffe0f4,1.4,[['hbars',4,1.6,0,1]],{}),
('front block top',(791,790,832,805),GR,2.6,[['bars',11,.9,0,.95],['rect',0,0,1,.12]],{}),
('front block edge',(791,790,798,860),GR,1.9,[['bars',2,.7,0,1]],{}),
('front block dots',(799,806,832,858),0xc8f0b0,.8,[['dots',10,20,.5,.7,.8,2]],{}),
('front block low',(780,786,784,806),GR,1.6,[['rect',0,0,.8,1]],{}),
('square sign',(848,778,861,790),0xffc030,2.4,[['frame',1.1],['line',1.1,[[.72,.22],[.3,.3],[.68,.55],[.3,.78]]]],{}),
('pink edge',(837,773,868,858),0xffa0b4,1.0,[['line',.9,[[0,1],[0,0],[1,0],[1,.12]]]],{}),
('red roof sign',(740,846,755,860),0xff4a3a,3.2,[['rect',0,0,1,1]],dict(be=(RD,2.),free=0)),
('zigzag line',(747,872,756,955),TQ,1.7,[['line',.22,[[.9,0],[.1,.1],[.9,.3],[.1,.5],[.9,.7],[.1,.88],[.9,1]]],['line',.22,[[.1,0],[.1,1]]]],dict(soft=.7)),
('bank sign a',(708,811,724,818),0xffd8f0,3.2,None,dict(be=(0xffc8ee,3.2),free=0,face=1)),
('upright letters',(713,820,718,850),W1,2.6,[['text','中國光大',0,0,1,1,1]],{}),
('roof sign red',(735,766,748,781),0xffffff,2.6,[['dots',3,2,2.2,2.6,1]],dict(be=(0xff3040,2.2),free=0)),
('roof sign w1',(607,750,620,761),W1,3.6,None,dict(be=(W1,3.6),free=0,face=1)),
('hotel letters',(577,750,600,756),0xffc030,2.4,[['text','SHANGRI-LA',0,0,1,1]],{}),
('roof sign w2',(757,769,771,778),0xdfe8ff,3.,None,dict(be=(0xdfe8ff,3.),free=0,face=1)),
('roof sign w3',(774,748,780,757),W1,3.,None,dict(be=(0xffeef4,3.),free=0,face=1)),
('roof sign w4',(818,756,830,763),0xc0d8ff,2.8,None,dict(be=(0xb8d0ff,2.8),free=0,face=1)),
# 'roof letters c' (LIPPO, second face at 704,769) left out: the tower in front cuts it
('roof letters d',(721,777,733,782),W1,2.6,[['text','LIPPO',0,0,1,1]],{}),
('roof sign e',(762,760,774,766),0xa0c8ff,2.4,None,dict(be=(0x90b8ff,2.4),free=0,face=1)),
('sign letters x',(793,868,802,874),W1,2.6,[['text','DBS',0,0,1,1]],{}),
('sign blue',(828,863,841,872),W1,3.,[['text','黄道',.05,.1,.95,.9]],dict(be=(0x3a70ff,2.8),free=0)),
('roof screen',(1139,859,1196,873),0x5a50b8,.5,[['text','ANT GROUP',.25,.25,.76,.75]],dict(be=(0xccd4ff,2.3),free=0)),
('cross white',(948,1032,957,1051),W1,2.4,[['rect',.46,.1,.54,.9],['rect',.30,.31,.70,.35]],dict(soft=.4)),
('cross yellow',(622,934,624,966),0xffe070,2.4,[['rect',.3,0,.7,1],['rect',0,.25,1,.32]],{}),
('blue edge',(925,926,927,970),0x30b0ff,2.2,[['rect',.2,0,.8,1]],{}),
('ifc2 crown',(1015,661,1033,668),0xffe070,2.2,[['bars',9,1.6,0,1]],{}),
('ifc1 crown',(988,749,1007,755),0xffe070,2.0,[['bars',9,1.4,0,1]],{}),
('center red tip',(957,700,960,714),0xff3828,2.6,[['rect',.3,0,.7,1]],dict(at=(958.5,722))),
('center figures a',(953,730,958,754),0xe8f0ff,1.3,[['ribbon',1.3,[[.2,0],[.8,.2],[.2,.45],[.9,.7],[.3,1]]]],{}),
('center figures b',(965,726,970,750),0xe8f0ff,1.3,[['ribbon',1.3,[[.8,0],[.2,.25],[.9,.5],[.2,.75],[.7,1]]]],{}),
('west roof sign',(1074,765,1082,769),0xffe0e8,3.,None,dict(be=(0xffe0e8,3.),free=0,face=1)),
('wheel',(1029,819,1051,843),0xff5a68,1.8,[['ring',1.2]],dict(d=3813,at=(1040,831))),
('banded office a',(302,912,358,1100),0xf0ecb0,.34,[['bands',21,1.35,0,1,.72,3,1.6]],{}),
('banded office b',(385,915,436,1095),0xf0ecb0,.34,[['bands',21,1.35,0,1,.70,4,1.6]],{}),
('framed block top',(441,995,560,999),0xffd890,1.3,[['rect',0,0,1,1]],{}),
('framed block mid',(441,1050,532,1054),0xffd890,.8,[['rect',0,0,1,1]],{}),
('framed block piers',(441,1055,532,1160),0xffe8c0,.16,[['bars',7,.7,0,1],['hbars',4,.5,0,1]],{}),
('grid block',(665,1012,734,1100),0xe8ecf0,.09,[['bars',8,.8,0,1],['hbars',4,.8,0,1]],{}),
('library entry',(963,1160,1000,1200),0xffd070,.55,[['bands',9,1.7,.02,.30,.95,3,1.4],['bands',9,1.7,.36,.64,.85,4,1.4],['bands',9,1.7,.70,.98,.90,5,1.4]],{}),
('library corner',(1032,1136,1062,1222),0xffe6a0,.30,[['dots',7,10,2.6,1.3,.8,5]],{}),
('library wall',(948,1150,1030,1232),0xffd890,.20,[['dots',9,6,1.6,1.0,.55,6]],{}),
('library cornice',(947,1118,1060,1123),0xffd070,.9,[['dots',26,1,1.2,1.2,1]],{}),
# Kowloon
('icc hours',(1817,640,1832,654),0xf4f6b8,2.3,[['seg','18',0,0,1,1,2.2]],dict(views=[CAM],face=1)),
('icc minutes',(1813,655,1830,668),0xf4f6b8,2.3,[['seg','46',0,0,1,1,2.4]],dict(views=[CAM],face=1,at=(1824,648))),
('icc lower pattern',(1813,753,1835,790),0xd8ffd0,1.3,[['text','擁',0,0,1,1,0,'Light']],dict(face=1)),
('museum screen',(1676,784,1704,809),0xffe0c0,1.6,None,dict(be=(0xffdcb8,1.7),free=0,k=3)),
('terminal screen',(1644,820,1673,827),0xffe0f0,4.5,None,dict(be=(0xffd8ea,4.5),free=0,face=1)),
('kowloon roof a',(1752,769,1769,782),W1,3.6,None,dict(be=(W1,3.6),free=0,face=1)),
('kowloon gold tower',(1749,793,1765,830),0xffc850,.8,[['dots',11,14,1.7,1.6,.85,3]],{}),
('kowloon blue sign',(1846,793,1858,799),0x60e0ff,3.,None,dict(be=(0x60e0ff,3.),free=0,face=1)),
('kowloon upright',(1862,800,1868,814),W1,2.,[['dots',2,5,2.4,2.4,.9]],{}),
('kowloon red line',(1774,784,1878,786),0xff4050,1.2,[['rect',0,0,1,1]],dict(face=1)),
('kowloon roof b',(1793,828,1813,836),W1,3.2,None,dict(be=(W1,3.2),free=0,face=1)),
('kowloon roof c',(2039,760,2063,768),W1,4.0,None,dict(be=(W1,4.0),free=0,face=1)),
('kowloon amber tower',(2038,793,2056,844),0xffa820,1.0,[['bands',13,.9,0,1,.62,6,1.5]],{}),
('waterfront tower a',(1911,731,1941,740),0xffd890,.6,[['dots',14,2,.8,1.8,.8,9]],{}),
('waterfront tower grid',(1899,778,1945,1004),0xffcc60,.42,[['dots',23,40,.7,1.1,.45,97]],dict(at=(1922,809))),
('waterfront tower b',(1896,754,1943,765),0xffc850,.55,[['bands',3,1.7,.02,.98,.72,1,1.1]],{}),
('waterfront tower c',(1898,805,1945,813),0xffc850,.55,[['bands',2,1.8,.0,1,.80,2,1.1]],{}),
('waterfront tower d',(1898,836,1946,844),0xffc850,.55,[['bands',2,1.8,.0,1,.74,3,1.1]],{}),
('waterfront tower e',(1898,863,1946,872),0xffc850,.50,[['bands',2,1.8,.0,1,.66,4,1.1]],{}),
('hotel dots',(2086,854,2141,879),0xff9a50,1.2,[['dots',24,8,1.,2.2,.85,3]],{}),
('hotel name',(2104,849,2124,854),0xffc030,2.6,[['text','SHANGRI-LA',0,0,1,1]],{}),
('large screen',(2168,855,2229,882),0xb880ff,2.6,None,dict(be=(0xa078ff,2.6),free=0,k=3,face=1)),
('blue screen',(2259,857,2289,884),0x70b8ff,3.2,None,dict(be=(0x5a94ff,3.4),free=0,k=3,face=1)),
('hotel gold',(2346,856,2387,877),0xffc860,1.1,[['dots',20,7,1.4,1.6,.7,5]],{}),
('hotel blue name',(2391,854,2413,861),0xd0dcff,2.6,[['dots',9,1,2.4,2.6,1]],{}),
('turquoise screen',(2442,887,2469,900),0x50f0e0,4.6,None,dict(be=(0x50f0e0,4.6),free=0,face=1)),
# yacht club shed in turquoise light
('club shed',(1423,971,1451,990),0x80ffe8,.5,[['bands',6,1.5,0,1,.8,3,3.]],dict(be=(0x50d8c0,.16),free=0,face=1)),
]
# ground: coloured lantern lights on the lawn of the park, lines in shares of a field given by its outline in the picture
G=[('club pier',(1451,985,1488,998),0x58f0d8,.35,[['rect',0,.3,1,.7]]),
('lawn yellow',(1122,1131,1300,1172),0xffe860,2.2,[['ribbon',1.6,[[.0,.2],[.2,.1],[.42,.3],[.5,.55]]],['ribbon',2.6,[[.05,.45],[.25,.35],[.42,.42],[.52,.6],[.7,.8]]],['ribbon',1.2,[[.1,.7],[.3,.55],[.5,.7]]]]),
('lawn green',(1122,1131,1300,1172),0x60ffb0,1.7,[['ribbon',1.4,[[.0,.3],[.22,.05],[.5,.35],[.8,.45],[1.,.5]]],['ribbon',1.4,[[.1,.62],[.3,.8],[.55,.72]]]]),
('lawn pink',(1122,1131,1300,1172),0xff70c0,1.7,[['ribbon',1.5,[[.5,.62],[.7,.55],[.85,.62],[1.,.66]]],['ribbon',1.3,[[.55,.8],[.75,.7],[.95,.8]]],['ribbon',1.,[[.0,.5],[.12,.7],[.3,.9]]]]),
('lawn white',(1122,1131,1300,1172),0xffe8d0,1.9,[['ribbon',1.2,[[.5,.45],[.7,.4],[.9,.52]]],['ribbon',1.2,[[.6,.95],[.8,.85],[1.,.9]]]]),
('lawn 2 green',(1343,1163,1415,1188),0x70ffc0,1.7,[['ribbon',1.5,[[0,.2],[.3,.1],[.7,.3],[.95,.6]]],['ribbon',1.3,[[.0,.7],[.4,.45],[.8,.7]]]]),
('lawn 2 yellow',(1343,1163,1415,1188),0xffe070,1.8,[['ribbon',1.5,[[.05,.45],[.4,.3],[.75,.5],[.9,.95]]],['ribbon',1.2,[[.1,.9],[.5,.75],[.8,.9]]]])]
# round towers with a ring of lamps under the edge of the roof: a point on the tower
RI=[(778,1318),(898,1296),(1075,1272),(1187,1296)]
# lamps standing free: boxes on the ground, number, colour, light
LA=[('peak houses',(6,630,170,652),20,0xffd890,16),('peak road',(175,652,330,692),18,0xffc870,14),('peak top',(420,650,475,668),9,0xffd890,16),('peak path',(505,665,665,700),7,0xffd890,10),('library foot',(945,1224,1026,1244),24,0xffd060,11),('park corner',(1010,1066,1085,1098),36,0xfff2c0,15),('tst shore',(1650,872,2570,888),110,0xffd070,110),('tst front',(1900,862,2570,874),40,0xffe8b0,130),('club glow',(1450,985,1530,1012),10,0x50ffd8,12),('lanterns',(1125,1136,1300,1170),40,0xffd0a0,7),('park paths',(1262,1090,1382,1116),22,0xffc060,14),('park paths east',(1405,1102,1475,1118),10,0xffc060,14),('park glow',(1262,1088,1385,1116),70,0xffb848,30,.04),('park glow east',(1400,1100,1478,1118),34,0xffb848,30,.04),('garden glow',(1130,1122,1400,1240),60,0xffc860,14,.04),('lawn edge',(1125,1118,1330,1134),34,0xffd080,16),('club shore',(1330,965,1420,985),26,0xffd890,18),('west of the club',(1210,955,1320,968),18,0xfff0d0,20),('shopping street',(990,1070,1080,1092),24,0xfff2dc,30)]
HK=(2576.,R,G,LA,RI); AM=0xff8a2a
SZ=(1512.,[
('news tower board',(301,1433,379,1457),0x14130f,.0,[['text','新闻大厦',.27,.22,.93,.85]],dict(be=(0xc9bf9c,.085),free=0)),
('tower red light',(725,643,739,650),0xff1408,.30,[['rect',.12,.2,.88,.8]],dict(be=(0xff1004,.10),free=0,face=1,glow=(0xff1408,420,.5))),
('roof sign red a',(338,694,347,699),0xff1408,.26,[['rect',.12,.2,.88,.8]],dict(be=(0xff1004,.09),free=0,face=1,glow=(0xff1408,150,.4))),
('upright yellow sign',(101,877,109,920),0xfff040,2.6,[['dots',1,7,2.6,2.6,1]],dict(be=(0xc8b000,.5),free=0)),
('arena roof',(0,733,106,768),0xffd890,1.4,[['ribbon',1.6,[[0,.35],[.3,.2],[.7,.3],[1,.1]]],['ribbon',1.6,[[0,.55],[.35,.4],[.7,.5],[1,.35]]],['ribbon',1.6,[[0,.75],[.4,.62],[.75,.7],[1,.6]]],['ribbon',1.6,[[0,.95],[.4,.85],[.75,.9],[1,.82]]]],dict(face=1)),
('roof sign red b',(453,988,470,997),0xff8c78,.50,[['rect',.08,.24,.92,.76]],dict(be=(0xff1c0c,.20),free=0,face=1,soft=.5,glow=(0xff2010,40,.3))),
('green disc',(789,911,799,921),0x30f098,.42,[['disc']],dict(face=1,glow=(0x30f090,30,.4))),
('green tube',(809,908,812,923),0x30f898,.40,[['rect',.25,0,.75,1]],dict(wall=1)),
('green flood',(797,891,807,898),0x28e88c,0,None,dict(wall=1,flood=70)),
('roof sign lilac',(1229,838,1262,846),0xb8b0ff,2.4,[['dots',7,1,2.6,2.8,1]],dict(face=1)),
('amber roof sign',(1059,759,1075,768),0xff9a20,3.,None,dict(be=(0xff8a18,3.),free=0,face=1)),
('orange screen',(947,913,970,927),0xffa060,1.1,None,dict(be=(0xff8a50,1.25),free=0,k=3)),
('mall entrance',(431,1137,453,1145),0xff5a28,.55,[['bars',2,3.4,.25,.75]],dict(wall=1,glow=(0xff4818,40,.04))),
('street front white',(530,975,538,985),0xffe8f0,4.,None,dict(be=(0xffd8e8,4.),free=0,face=1)),
('citic gap',(605,782,614,975),0xf4f0e6,.42,[['dots',2,26,1.0,3.6,.6,8]],{}),
('citic lower floors',(578,880,655,972),0xdce8ff,1.3,[['bands',16,1.4,0,1,.52,5,1.8]],{}),
('citic upper floors',(616,744,650,790),0xd8f0e8,.6,[['bands',6,1.5,0,1,.6,6,1.8]],{}),
('citic red sign',(613,833,621,844),0xff1a0c,.14,[['rect',.1,.1,.9,.9]],dict(face=1)),
('red sign west',(586,865,602,873),0xff8c78,.55,[['rect',.08,.22,.92,.78]],dict(be=(0xff1a0c,.20),free=0,face=1,soft=.5,glow=(0xff2010,60,.35))),
('red sign west 2',(570,838,583,851),0xff1a0c,.28,[['rect',.1,.1,.9,.42],['rect',.1,.56,.9,.9]],dict(face=1,glow=(0xff2010,45,.3))),
('red sign east',(653,768,667,773),0xff1408,.30,[['rect',.05,.2,.95,.8]],dict(face=1,glow=(0xff2010,90,.35))),
('round tower crown',(864,667,893,680),0xe8ecf0,.42,[['hbars',3,.45,0,1]],dict(face=1)),
('street front red',(1118,890,1146,905),0xff4060,2.6,[['dots',5,2,3.,2.4,.9]],dict(face=1)),
],[('plaza spiral',(450,1150,516,1190),0xfff0c8,1.5,[['ribbon',.9,[[round(.5+.47*(1-.62*t/20)*__import__('math').cos(t*.55),3),round(.5+.47*(1-.62*t/20)*__import__('math').sin(t*.55),3)] for t in range(21)]]])],
[('park orange',[(780,1865),(865,1845),(910,1825),(963,1790),(1000,1753),(1015,1695),(1033,1655),(1060,1570),(1072,1580),(1098,1480),(1290,1415),(1330,1390),(1350,1350),(1370,1330),(585,1855),(522,1858),(560,1912),(1400,1320),(1452,1300),(1490,1280),(1440,1310),(1310,1405),(1280,1418),(975,1772),(1046,1752),(992,1822),(1012,1862),(1050,1800),(1030,1720),(1075,1690)],0,AM,26),
('plaza lamps',(430,1140,540,1200),26,0xfff0d0,26),('campus paths',(745,1370,1005,1490),34,0xffe8b8,14),('pitch lamps',[(735,1204),(748,1217),(761,1204),(775,1217),(838,1203),(852,1215),(866,1203),(880,1215)],0,0xfff8c0,40),('lit yard',(965,1290,1035,1340),16,0xf0f8ff,40),('campus street',(690,1345,1140,1392),40,0xffe8b0,20),('shopping lane',(1112,880,1150,960),30,0xffd8e0,30),('shopping lane west',(505,930,545,985),16,0xffd8e8,30),('crossing road',(880,1085,1512,1112),46,0xffe070,18)],[])
# what the upright pictures show besides: places in a picture 1932 px wide
HL=(1932.,[
('icc light points',(1617,1251,1642,1400),0xc8b0ff,.6,[['dots',9,46,1.2,1.7,.20,5]],dict(face=1)),
('icc light band',(1617,1251,1642,1400),0xe8dcff,.85,[['slants',24,1.05,3]],dict(face=1)),
('icc top light',(1618,1248,1641,1272),0xf4f0ff,.8,[['hbars',4,1.5,0,1]],dict(face=1)),
('pier flood',(1443,1430,1478,1440),0xe8dcff,1.5,[['rect',0,0,1,1]],dict(face=1,glow=(0xd8c8ff,900,.8))),
('slab curtain',(754,1536,784,1690),0xf4ffd4,.50,[['bands',30,1.9,0,1,.66,9,1.15]],dict(be=(0xc8c090,.012),free=0)),
('slab side',(788,1520,829,1684),0xffe8c0,.10,[['bars',15,.7,0,1],['hbars',30,1.5,0,1]],dict(wall=1)),
('red lines',(543,1476,553,1562),0xff2c48,.40,[['bars',2,.4,0,1]],dict(wall=1,glow=(0xff2040,40,.04))),
('blue front lines',(886,1590,986,1662),0x8a84ff,.45,[['bars',24,.4,0,1]],dict(off=.5)),
],[('pitch green cover',(935,1748,1010,1770),0x50ffa8,.45,[['ribbon',6.,[[0,.2],[.3,.15],[.6,.35],[1,.2]]],['ribbon',5.,[[.1,.5],[.45,.45],[.8,.6]]],['ribbon',4.,[[.3,.8],[.6,.75],[.95,.7]]]]),
('pitch violet edge',(1145,1783,1207,1800),0xc868ff,1.0,[['ribbon',3.2,[[0,.3],[.4,.2],[1,.35]]],['ribbon',2.4,[[.5,.6],[.8,.7],[1,.95]]],['ribbon',2.,[[.05,.6],[.35,.7]]]]),
('pitch white edge',(1025,1758,1095,1778),0xffeeff,1.1,[['ribbon',2.4,[[0,.35],[.4,.5],[1,.6]]],['ribbon',1.6,[[.3,.8],[.7,.9],[1,.95]]]]),
('pitch violet west',(900,1742,925,1752),0xd888e8,.8,[['ribbon',2.,[[0,.5],[1,.6]]]])],
[('pitch flood',(908,1750,1095,1800),30,0xecffd4,120,.04),('pitch flood east',(1145,1787,1232,1812),14,0xf2ffe4,110,.04),('lawn lanterns',(905,1738,1092,1762),34,0xffe2b8,12),('hotel foot street',(850,1702,1010,1718),28,0xffd8a4,30),('plaza red lamps',[(538,1415),(560,1432),(612,1435),(590,1470),(548,1500),(630,1400),(520,1440)],0,0xff2048,75,.2),('plaza pink lamps',[(575,1520),(605,1465),(530,1470),(646,1450),(566,1395)],0,0xff50b4,60,.2),('tst violet',(1592,1492,1668,1500),14,0x7a34ff,420,.04),('tst violet east',(1885,1492,1931,1500),10,0x7a34ff,420,.04)],[])
TAB={'hk_braemar_wide':HK,'sz_st_regis':SZ,'hk_braemar_hill':HL}
@nb.njit(fastmath=True)
def cast(T,K,o,D,best,idx):
    for i in range(len(T)):
        if K[i]>>28 in(5,7): continue
        a=T[i,0]; e1x,e1y,e1z=T[i,1,0]-a[0],T[i,1,1]-a[1],T[i,1,2]-a[2]; e2x,e2y,e2z=T[i,2,0]-a[0],T[i,2,1]-a[1],T[i,2,2]-a[2]; sx,sy,sz=o[0]-a[0],o[1]-a[1],o[2]-a[2]; qx,qy,qz=sy*e1z-sz*e1y,sz*e1x-sx*e1z,sx*e1y-sy*e1x; t0=e2x*qx+e2y*qy+e2z*qz
        for r in range(len(D)):
            dx,dy,dz=D[r]; hx,hy,hz=dy*e2z-dz*e2y,dz*e2x-dx*e2z,dx*e2y-dy*e2x; de=e1x*hx+e1y*hy+e1z*hz
            if abs(de)<1e-9: continue
            u=(sx*hx+sy*hy+sz*hz)/de
            if u<0 or u>1: continue
            v=(dx*qx+dy*qy+dz*qz)/de
            if v<0 or u+v>1: continue
            t=t0/de
            if 1<t<best[r]: best[r]=t; idx[r]=i
def panel(q):
    """a lit panel without readable text: about 60 % of the light, dark case, soft colour bands or a soft moving picture"""
    id_,b,col,lev,pat,op=q; be=op.get('be')
    if not be or be[1]<1.2 or op.get('free',1): return q
    op=dict(op,be=(be[0],round(be[1]*.6,2)),box=1); op.pop('face',None); sd=sum(map(ord,id_))
    if op.get('k')==3: return (id_,b,col,round(lev*.6,2),pat,op)
    if pat is None: pat=[['field',sd]]; k_=[0xffe2b8,0xffc8d0,0xb8d4ff,0xc4f0e0][sd%4]; col=int(sum(int((be[0]>>s_&255)*(k_>>s_&255)/255)<<s_ for s_ in(16,8,0))); lev=round(be[1]*.6*.75,2)
    else: lev=round(lev*.7,2)
    return (id_,b,col,lev,pat,op)
HILL=['hk_braemar_hill','hk_braemar_hill_night']
def variants(R):
    """what looked different on the evenings of the upright pictures: clock one minute later, block front in gold at dusk, foot of the violet front in orange, wide screens darker violet"""
    import copy; o=[]
    for q in R:
        o.append(q); i=q['id']; c=None; v=HILL; lum=lambda c_,l_: [round(float(x),4) for x in lin(c_)*(l_/float(np.dot(lin(c_),[.2126,.7152,.0722])))]
        if i.startswith(('icc','lawn')) and i!='lawn edge' or i in('slab screen','slab lower screen','zigzag line','roof screen','park hotel warm bars'): q['not']=HILL; continue
        if i in('large screen','blue screen','tst shore','tst front','park hotel base'): # colour of these lights differs between the two evenings
            q['not']=HILL
            for v,k in((HILL[:1],0),(HILL[1:],1)):
                c=copy.deepcopy(q); c.pop('not',None); c['views']=v; o.append(c)
                if 'screen' in i: c['be']=lum((0xa070ff,0x9cc4f4)[k],(1.6,.85)[k]); c['fe']=lum((0xd090ff,0xfff0e4)[k],(1.6,2.1)[k]); c['k']=3 if k else c['k']
                elif i=='park hotel base':
                    if k==0: c['c'][2]-=c['h']*.19; c['h']=round(c['h']*.62,2); c['fe']=lum(0xff8440,.16); c['be']=lum(0xa03c18,.035); c['pat']=[['bars',30,.7,0,1]]
                    else: c['c'][2]-=c['h']*.31; c['h']=round(c['h']*.38,2); c['fe']=lum(0xffa048,.42); c['be']=lum(0xa04818,.02); c['pat']=[['dots',52,4,.8,1.0,.8,7]]
                else: c['fe']=lum((0xf0d8ff,0xfff2e0)[k],float(np.dot(q['fe'],[.2126,.7152,.0722]))*2.4)
            continue
        if i.startswith('front block'): c=copy.deepcopy(q); v=HILL[:1]; k=float(np.dot(q['fe'],[.2126,.7152,.0722])); g=lin(0xffb840); c['fe']=[round(float(x),4) for x in g*(k/float(np.dot(g,[.2126,.7152,.0722])))]; q['not']=v
        if c: c['views']=v; c.pop('not',None); o.append(c)
    return calm(o)
def calm(o):
    import copy
    for q in list(o): # at dusk and in the dark picture screens keep their colour: no sheet of plain white
        if q.get('lamps') or HILL[0] in q.get('not',()) and HILL[1] in q.get('not',()) or 'pat' not in q or q.get('flat'): continue
        sh=q['pat'] and q['pat'][0][0] in('text','seg'); a,b=max(q['fe']),max(q.get('be') or [0]); ka,kb=min(1,(1.1 if sh else .7)/max(a,1e-6)),min(1,.45/max(b,1e-6))
        if min(ka,kb)>=1: continue
        old=q.get('views'); c=copy.deepcopy(q); c['fe']=[round(v*ka,4) for v in q['fe']]; c['be']=[round(v*kb,4) for v in(q.get('be') or [0,0,0])]; c['views']=[v for v in HILL if (not old or v in old) and v not in q.get('not',())]; c.pop('not',None)
        if c['id']=='square sign' or c['id']=='sign blue': c['pat']=[['field',5]]; c['free']=0; c['be']=[round(v*.35,4) for v in c['fe']]
        if old: q['views']=[v for v in old if v not in HILL]
        else: q['not']=sorted(set(q.get('not',[]))|set(HILL))
        o.append(c)
    return [q for q in o if q.get('views')!=[]]
def main(CAM,S):
    PW,R,G,LA,RI=TAB[CAM]; J=json.load(open(S+'/scene.json')); O=np.array(J['origin'],float) if 'origin' in J else None; c=J['cam']; o,r,u,f=(np.array(c[k],float) for k in('p','r','u','f')); W,Hh=c['w'],c['h']; k=W/PW
    if O is None: V=mood.cam(CAM); x,y=map(float,ll2xy(V['lon'],V['lat'])); O=np.array([x-o[0],y-o[1]])
    ro_=np.radians(json.load(open(H+'cams/'+CAM+'.json')).get('table_roll',0)); cr_,sr_=np.cos(ro_),np.sin(ro_)   # the boxes were read in a picture that is turned a little
    def ray(x,y): dx,dy=x-PW/2,y-Hh*c['cy']/k; return ray1(PW/2+cr_*dx+sr_*dy,Hh*c['cy']/k-sr_*dx+cr_*dy)
    ray1=lambda x,y: (lambda d: d/np.linalg.norm(d))(f+r*((x*k-W*c['cx'])*2*c['t']/W)+u*((Hh*c['cy']-y*k)*2*c['t']/W))
    T=np.fromfile(S+'/tri.bin','f4').reshape(-1,3,3).astype('f8'); K=np.fromfile(S+'/tinfo.bin','u4')
    R=[panel(q) for q in R]
    P=[]; own=[]
    for i,q in enumerate(R):
        b=q[1]; at=q[5].get('at'); pts=[at] if at else [(b[0]+(b[2]-b[0])*a,b[1]+(b[3]-b[1])*e) for a in(.06,.28,.5,.72,.94) for e in((.08,.35,.5,.65,.8,.92) if q[5].get('wall') else (.08,.35,.65,.92,1.35,1.8))] if q[5].get('box') or q[5].get('wall') else [(b[0]+(b[2]-b[0])*a,b[1]+(b[3]-b[1])*e) for a in(.2,.5,.8) for e in(.25,.6,.9)]; P+=pts; own+=[i]*len(pts)
    nR=len(P); GP=[]
    for i,q in enumerate(G): b=q[1]; GP.append(((b[0]+b[2])/2,(b[1]+b[3])/2))
    rn=np.random.default_rng(5); LP=[]; lo=[]
    for i,q in enumerate(LA):
        b=q[1]
        if isinstance(b,list): LP+=b; lo+=[i]*len(b); continue
        for _ in range(q[2]): LP.append((rn.uniform(b[0],b[2]),rn.uniform(b[1],b[3]))); lo.append(i)
    D=np.array([ray(*p) for p in P+GP+LP]); best=np.full(len(D),1e9); idx=np.full(len(D),-1,'i8'); cast(T,K,o,D,best,idx); own=np.r_[np.array(own),np.full(len(D)-len(own),-1)]; OUT=[]
    N=np.cross(T[idx,1]-T[idx,0],T[idx,2]-T[idx,0]); N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
    for i,q in enumerate(R):
        id_,b,col,lev,pat,op=q; m=np.nonzero((own==i)&(best<2e4))[0]
        if not len(m): print('no wall',id_); continue
        wall=m[np.abs(N[m,2])<.5]; m=wall if len(wall) else m; md=np.sort(best[m])[(len(m)-1)//2]; m=m[np.abs(best[m]-md)<max(25,md*.02)]; j=m[np.argsort(best[m])[len(m)//2]]; p0=o+D[j]*op.get('d',best[j]); n=N[j].copy() if 'd' not in op else np.zeros(3); n[2]=0
        if np.linalg.norm(n)<.3 or op.get('face'): n=np.array([-D[j][0],-D[j][1],0])
        n/=np.linalg.norm(n); n=-n if n@D[j]>0 else n
        box=op.get('box',0)
        if box or op.get('wall'): # a lit panel hangs on the wall behind it, or stands on posts above a roof: it takes the direction of that wall and lies in front of all parts of the building it covers
            al=np.nonzero((own==i)&(best<2e4))[0]; ib=al if op.get('wall') else al[(al-np.nonzero(own==i)[0][0])%6<5]; ib=ib if len(ib) else al; cn=[((np.abs(best[ib]-best[a_])<20).sum(),-best[a_]) for a_ in ib]; cg=[-c_[1] for c_ in cn if c_[0]>3]; md=min(cg) if cg else -max(cn)[1]; ne=al[np.abs(best[al]-md)<35]; wa=[a_ for a_ in ne if abs(N[a_,2])<.3]; H_=o+D[ne]*best[ne][:,None]
            if wa:
                nn=N[wa].copy(); nn[:,2]=0; nn/=np.linalg.norm(nn,axis=1)[:,None]; nn*=-np.sign((nn*D[wa]).sum(1))[:,None]; sc=[(((nn@v)>.985).sum()*max(0.,-(v@D[wa[0]])-.45),i_) for i_,v in enumerate(nn)]; s_,i_=max(sc)
            else: s_=0.
            v_=-D[ne].mean(0); v_[2]=0; n=nn[i_].copy() if s_>0 else v_/np.linalg.norm(v_)
            pr=H_@n; p0=H_[pr.argmax()]+n*.5; top=[a_ for a_ in np.nonzero(own==i)[0][::6]]; box=0 if op.get('wall') else 2 if np.mean([abs(best[a_]-md)>35 for a_ in top])>.5 else 1
        elif op.get('face'): p0=p0-D[j]*3
        if -(n@D[j])<.12: n=n*.5-np.array([D[j][0],D[j][1],0]); n/=np.linalg.norm(n)
        hit=lambda x,y: (lambda d: o+d*(((p0-o)@n)/(d@n)))(ray(x,y)); xm,ym=(b[0]+b[2])/2,(b[1]+b[3])/2; a,e,t,l=hit(b[0],ym),hit(b[2],ym),hit(xm,b[1]),hit(xm,b[3]); w=float(np.hypot(*(e-a)[:2])); h=float(t[2]-l[2]); ce=np.array([*(a+e)[:2]/2,(t[2]+l[2])/2])+n*(.6+op.get('off',0))
        L_=lambda c_,e_: [round(float(v),3) for v in lin(c_)/max(lin(c_))*e_]
        if 'flood' in op: # lamps on the roof edge that light the wall below, themselves hidden
            sd_=np.array([-n[1],n[0],0]); OUT.append(dict(id=id_,lamps=[[round(float(v),1) for v in(*(ce+n*3.5+sd_*w*a_)[:2]+O,ce[2]+h/2)] for a_ in(-.35,0,.35)],fe=L_(col,op['flood']),r=.04,k=0,q='o')); print(id_,'d %.0f'%best[j],'w %.1f'%w,n.round(2)); continue
        if 'glow' in op: q_=ce+n*2.; OUT.append(dict(id=id_+' glow',lamps=[[round(float(q_[0]+O[0]),1),round(float(q_[1]+O[1]),1),round(float(q_[2]),1)]],fe=L_(op['glow'][0],op['glow'][1]),r=op['glow'][2],k=0,q='o'))
        be=op.get('be'); OUT.append(dict(id=id_,c=[round(float(ce[0]+O[0]),2),round(float(ce[1]+O[1]),2),round(float(ce[2]),2)],n=[round(float(n[0]),4),round(float(n[1]),4)],w=round(w,2),h=round(h,2),fe=[round(float(v),4) for v in lin(col)*lev],be=[round(float(v),4) for v in lin(be[0])*be[1]] if be else [0,0,0],free=int(op.get('free',1)),k=op.get('k',4),pat=pat,q='o',**({'box':box} if box else {}),**({'soft':op['soft']} if 'soft' in op else {}),**({'views':op['views']} if 'views' in op else {}))); print('%-22s d %6.0f w %6.1f h %6.1f z %5.1f  hits %d kind %d'%(id_,best[j],w,h,ce[2],len(m),K[idx[j]]>>28))
    for i,q in enumerate(G):
        j=nR+i; b=q[1]; z=float((o+D[j]*best[j])[2]); z=min(z,9.); hit=lambda x,y: (lambda d: o+d*((z-o[2])/d[2]))(ray(x,y)); ym=(b[1]+b[3])/2; xm=(b[0]+b[2])/2; a,e,t,l=hit(b[0],ym),hit(b[2],ym),hit(xm,b[1]),hit(xm,b[3]); n=(t-l)[:2]; h=float(np.hypot(*n)); n/=h; w=float(np.hypot(*(e-a)[:2])); ce=(a+e+t+l)/4
        OUT.append(dict(id=q[0],flat=1,c=[round(float(ce[0]+O[0]),2),round(float(ce[1]+O[1]),2),round(z+1.2+.05*i,2)],n=[round(float(v),4) for v in n],w=round(w,1),h=round(h,1),fe=[round(float(v),4) for v in lin(q[2])*q[3]],free=1,k=4,pat=q[4],q='o')); print(q[0],'w %.0f h %.0f z %.1f'%(w,h,z))
    lo=np.array(lo); B=nR+len(G)
    for i,q in enumerate(LA):
        m=B+np.nonzero(lo==i)[0]; hz=(o+D[m]*np.where(best[m]<3e4,best[m],0)[:,None]); ok=best[m]<3e4; z=float(np.median(hz[ok][:,2])) if ok.any() else 2.; hill=z>25 or q[0].startswith(('plaza red','plaza pink')); z=min(z,8.); X=[hz[n_]-D[m[n_]]*3. for n_ in range(len(m)) if ok[n_]] if hill else [o+D[j]*((z-o[2])/D[j][2]) for j in m]; zz=[p_[2] if hill else z for p_ in X]; OUT.append(dict(id=q[0],lamps=[[round(float(p[0]+O[0]),1),round(float(p[1]+O[1]),1),round(float(h_)+4.2,1)] for p,h_ in zip(X,zz)],fe=[round(float(v),3) for v in lin(q[3])*q[4]],r=q[5] if len(q)>5 else .18,k=2,q='o')); print(q[0],len(m),'z',round(z,1))
    D=np.array([ray(*p) for p in RI]).reshape(-1,3); best=np.full(len(D),1e9); idx=np.full(len(D),-1,'i8'); cast(T,K,o,D,best,idx); A='/home/user/prd-atlas/data/derived/'; I_=np.load(A+'bld_items.npy',mmap_mode='r'); Rg=np.load(A+'bld_rings.npy',mmap_mode='r'); Vt=np.load(A+'bld_verts.npy',mmap_mode='r'); done=set()
    for j,p_ in enumerate(RI):
        q=o+D[j]*(best[j]+2); x,y=q[0]+O[0],q[1]+O[1]; k=np.nonzero((I_['x0']<x+3)&(I_['x1']>x-3)&(I_['y0']<y+3)&(I_['y1']>y-3)&(I_['h']>50))[0]
        for i in k:
            s_,n=int(Rg[I_['ring0'][i],0]),int(Rg[I_['ring0'][i],1]); g=shapely.Polygon(np.asarray(Vt[s_:s_+n]).astype('f8')); m1=shapely.maximum_inscribed_circle(g,.2)
            if i in done or not 9<m1.length<19 or n<30: continue
            done.add(i); q1=shapely.Point(m1.coords[0]); r=m1.length; m2=shapely.maximum_inscribed_circle(g.difference(q1.buffer(r*1.02)),.2); cs=[q1]+([shapely.Point(m2.coords[0])] if m2.length>.6*r else [])     # towers that stand in pairs share one outline
            for c_ in cs: m=np.hypot(T[...,0]+O[0]-c_.x,T[...,1]+O[1]-c_.y).max(1)<r*1.05; zt=np.percentile(T[m][...,2],99) if m.any() else q[2]+20; rv=np.hypot(T[...,0]+O[0]-c_.x,T[...,1]+O[1]-c_.y); v_=rv[(rv<r*1.25)&(np.abs(T[...,2]-zt+1.8)<1.9)]; ro=float(np.percentile(v_,96)) if len(v_) else r; print('rim',round(ro,2),end=' '); n=64; a=np.arange(n)/n*2*np.pi; OUT.append(dict(id='roof ring %d'%i,lamps=[[round(c_.x+(ro+.25)*np.cos(t),2),round(c_.y+(ro+.25)*np.sin(t),2),round(float(zt)-2.1,2)] for t in a[::2]],fe=[round(float(v),3) for v in lin(0xffb050)*.075],r=.12,k=2,q='o')); print('roof ring',i,'r %.1f top %.1f'%(r,zt))
    F=H+'../lumen/fronts.json'; old=[q for q in(json.load(open(F)) if os.path.exists(F) else []) if q.get('cam',CAM)!=CAM]
    for q in OUT:
        q['cam']=CAM
        if CAM=='hk_braemar_hill': q['views']=HILL[:1] if q['id'].startswith('tst violet') else HILL
        if q['id'].startswith('pitch flood'): q['lamps']=[[x,y,round(z+9.,1)] for x,y,z in q['lamps']]
        if q['id']=='park orange': q['lamps']=[[x,y,round(z+17.,1)] for x,y,z in q['lamps']]; q['fe']=[round(v*.7,3) for v in q['fe']]   # seen between and above the crowns
    OUT=old+variants(OUT) if CAM=='hk_braemar_wide' else old+OUT; json.dump(OUT,open(F+'.tmp','w'),ensure_ascii=False,indent=0); os.replace(F+'.tmp',F); print(len(OUT),'rows')
if __name__=='__main__': main(*sys.argv[1:3])
