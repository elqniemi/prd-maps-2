import json
d=json.load(open('rels.json')); used=set()
for r in d['rel']:
    for ty,k,ro in r[2]:
        v=d['nm'].get(ty+str(k))
        if v and v[0]: used.add(v[0].replace('站',''))
S=json.load(open('stn.json')); seen=set()
for r in sorted(S,key=lambda r:-r[2]):
    n=r[4]['name']; 
    if n.replace('站','') in used or n in seen or r[3] in('abandoned','disused'): continue
    seen.add(n); t=r[4]
    print(n,'|',t.get('name:en') or '','|',r[3],t.get('station') or '',t.get('line') or '',t.get('network') or '',t.get('opening_date') or t.get('start_date') or '',f'{r[1]:.3f},{r[2]:.3f}')
