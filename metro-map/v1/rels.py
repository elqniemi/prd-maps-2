import osmium,json,sys
RT={'subway','light_rail','tram','train','monorail','railway','funicular','tracks','construction','proposed'}
rel=[];need=set()
for o in osmium.FileProcessor('prd.osm.pbf',osmium.osm.RELATION):
    t=dict(o.tags); ty=t.get('type')
    if ty in('route','route_master','disused:route','construction:route','proposed:route') and (t.get('route') in RT or t.get('route_master') in RT or t.get('construction:route') in RT or t.get('construction') in RT or t.get('proposed:route')or t.get('state')in('proposed','construction')):
        if t.get('route') in('bus','hiking','bicycle','road','ferry','foot','mtb'): continue
        rel.append((o.id,t,[(m.type,m.ref,m.role) for m in o.members]))
for r in rel:
    for ty,i,ro in r[2]:
        if ro.startswith(('stop','platform')) or ty=='n': need.add((ty,i))
nm={}
for o in osmium.FileProcessor('prd.osm.pbf').with_locations():
    k=('n' if o.is_node() else 'w' if o.is_way() else 'r',o.id)
    if k in need:
        t=dict(o.tags); p=None
        if k[0]=='n': p=(o.location.lon,o.location.lat)
        elif k[0]=='w':
            q=[x.location for x in o.nodes if x.location.valid()]
            if q: p=(q[0].lon,q[0].lat)
        nm[k[0]+str(k[1])]=(t.get('name'),t.get('name:en'),p)
json.dump({'rel':rel,'nm':nm},open('rels.json','w'),ensure_ascii=False)
for i,t,m in sorted(rel,key=lambda r:(r[1].get('network') or '',r[1].get('ref') or '',r[1].get('name') or '')):
    st=[nm.get(ty+str(k),(None,))[0] for ty,k,ro in m if ro.startswith('stop')]
    print(i,t.get('type'),t.get('route') or t.get('route_master'),t.get('state') or '',t.get('ref'),t.get('name'),t.get('colour'),len(m),'stops',len(st))
