"""last checks of the written network.json: spacing and repeated names"""
import json
from collections import Counter
d=json.load(open('/home/user/metro-map/v2/network.json')); print(list(d)); S=d['stations']; print(S['s1382'])
print(Counter(s['position'] for s in S.values()))
for l in d['lines']:
    for s in l['sections']:
        for a,b in zip(s['stations'],s['stations'][1:]):
            dd=((a['lon']-b['lon'])**2*102.6**2+(a['lat']-b['lat'])**2*110.8**2)**.5
            if dd<.25 or (dd>12 and l['class'] in('metro','tram','lrt','apm')): print(l['id'],a['zh'],b['zh'],round(dd,2))
c={}
for k,s in S.items(): c.setdefault(s['zh'],[]).append((k,s['lines'],round(s['lon'],3),round(s['lat'],3)))
for z,v in c.items():
    if len(v)>1: print(z,v)
