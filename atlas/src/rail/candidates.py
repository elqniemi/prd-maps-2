"""rank stations outside Hong Kong for 3D cut-aways by the richness of their mapped data -> data/derived/station_candidates.json"""
import json,numpy as np
D='/home/user/prd-atlas/data/derived/'; J=json.load(open(D+'rail.json')); LN={l['id']:l for l in J['lines']}
IMP={'车公庙':9,'福田':10,'岗厦北':10,'前海湾':9,'深圳北':10,'黄木岗':9,'老街':6,'国贸':5,'罗湖':7,'大剧院':6,'会展中心':7,'世界之窗':6,'后海':7,'西丽':5,'布吉':6,'嘉禾望岗':9,'体育西路':10,'珠江新城':9,'广州南':10,'琶洲':8,'广州塔':8,'公园前':9,'广州东':8,'广州火车站':8,'客村':7,'昌岗':5,'磨碟沙':6,'天河公园':9,'燕塘':6,'车陂南':6,'彩虹桥':6,'冼村':6,'番禺广场':7,'沥滘':6,'赤岗':6,'佛山西':7,'祖庙':6,'张槎':5,'东莞火车站':6,'虎门火车站':6,'媽閣':8,'關閘':7,'橫琴':7,'氹仔碼頭':6,'金融城':6,'滨海湾':5,'机场东':7,'机场':6}
out=[]
for s in J['stations']:
    ls=[l for l in s['lines'] if l['status']=='O']
    if not ls or all(LN[l['line']]['system']=='HK' for l in s['lines']): continue
    mapped=[p for l in ls for p in l['platforms'] if p.get('q',9)<=1 and 'poly' in p]; ids={p['id'] for p in mapped}; lv={p.get('level') for p in mapped if p.get('level')}; ent=s.get('entrances',[]); box=[l for l in ls if 'box' in l]; pas=s.get('passages',[])
    ld=len({l['line'] for l in ls if any(p.get('q',9)<=1 for p in l['platforms'])}); ul=any(l.get('ulev') for l in ls); z=sorted({round(l['z_rail'],1) for l in ls})
    q=4*min(len(ids),6)+3*min(len(lv),4)+min(len(ent),12)*.8+4*bool(box)+2*bool(ul)+min(len(pas),20)*.4+3*ld; imp=IMP.get(s['zh'],0)+1.5*len({l['line'] for l in ls})
    out.append(dict(id=s['id'],zh=s['zh'],en=s['en'],lon=s['lon'],lat=s['lat'],xy=s['xy'],lines=[l['line'] for l in ls],score=round(q+2*imp,1),data_score=round(q,1),importance=round(imp,1),mapped_platforms=len(ids),platform_levels=sorted(lv),entrances=len(ent),entrances_with_ref=sum(bool(e['ref']) for e in ent),box_mapped=bool(box),underground_levels=next((l['ulev'] for l in ls if l.get('ulev')),None),passages=len(pas),rail_z=z,z_quality=max(l['qz'] for l in ls)))
out.sort(key=lambda o:-o['score']); json.dump(dict(note='score = data richness + 2 x importance; z_quality 0 official 1 mapped/documented 2 rule',stations=out),open(D+'station_candidates.json','w'),ensure_ascii=False,indent=0); print(len(out)); [print(o['zh'],o['score'],o['data_score'],o['lines'],o['mapped_platforms'],o['platform_levels'],o['entrances'],o['box_mapped'],o['passages']) for o in out[:25]]
