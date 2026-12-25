"""write the cleaned network (line -> sections -> ordered stations) for other consumers"""
import json,sys
from net import L; from geo import *
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
l=json.load(open(D+'lay.json')); n=l['net']; N=n['nodes']; R=n['real']; EN=dict(enumerate(json.load(open(D+'names_out.json'))))
Q={'O':'osm','osm':'osm','construction':'osm','osm place':'osm-place','interp':'interpolated','interpolated':'interpolated','manual':'manual'}
def q(s): return Q.get(s) or ('osm-place' if str(s).startswith('name:') else 'osm' if s else 'manual')
closed={(a,b) for a,b in n.get('closed',[])}; ST={'O':'open','U':'construction','P':'planned'}
nl={}
for p in n['paths']:
    for i in p['nodes']: nl.setdefault(i,set()).add(p['line'])
SY=dict(GZ='Guangzhou',FS='Foshan',DG='Dongguan',SZ='Shenzhen',HK='Hong Kong',MO='Macao',IC='Intercity',HSR='High-speed',HZ='Huizhou',QY='Qingyuan')
def ll(a): return round(LON0+a['x']/KX,6),round(LAT0+a['y']/KY,6)
S={}
for i in sorted(nl):
    a=N[i]
    if a['src']=='exit': continue
    lo,la=ll(a); S[f's{i}']=dict(zh=a['zh'],en=EN[i][1] or a['en'],alt=[list(x) for x in a['alt'] if x[0]!=a['zh']],lon=lo,lat=la,position=q(a['src']),lines=sorted(nl[i]))
out=[]
for k,v in L.items():
    sec=[]
    for p in n['paths']:
        if p['line']!=k: continue
        s=[]
        for i in p['nodes']:
            if f's{i}' not in S: continue
            o=dict(id=f's{i}',**{z:S[f's{i}'][z] for z in('zh','en','lon','lat','position')})
            if (k,i) in closed: o['in_service']=False
            s.append(o)
        sec.append(dict(status=ST[p['status']],stations=s,**({'continues_beyond_map':True} if 'exit' in p else {})))
    out.append(dict(id=k,badge=v['badge'],zh=v['zh'],en=v['en'],system=SY.get(v['sys'],v['sys']),**{'class':v['cls']},colour=v['col'],sections=sec))
json.dump(dict(date='2026-12-25',crs='WGS84 lon/lat',position_quality=dict(osm='mapped station, stop or construction site',**{'osm-place':'mapped place, road or bus stop of the same name'},interpolated='estimated along the described or mapped route',manual='placed by hand from descriptions'),walking_links=[[f's{a}',f's{b}'] for a,b in n['links']],stations=S,lines=out),open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../../network.json','w'),ensure_ascii=False,indent=1)
print(len(out),'lines',len(S),'stations')
