import osmium,collections
C=collections.defaultdict(lambda:[0,None,None]); 
for o in osmium.FileProcessor('prd.osm.pbf').with_locations():
    t=o.tags
    if o.is_node():
        if '2026-12' in (t.get('opening_date','')+t.get('start_date','')) or '2027' in t.get('opening_date','') : print('N',t.get('name'),t.get('railway'),t.get('opening_date'),t.get('line'),f'{o.location.lon:.3f},{o.location.lat:.3f}')
    elif o.is_way() and ('railway' in t or any(k.endswith(':railway') for k in dict(t))):
        r=t.get('railway'); 
        st=r if r in('construction','proposed','planned') else next((k for k in dict(t) if k in('construction:railway','proposed:railway','planned:railway')),None)
        if st:
            q=[x.location for x in o.nodes if x.location.valid()]
            if not q: continue
            k=(st,t.get(r) if r else '',t.get('name') or t.get('proposed:name') or t.get('construction:name'),t.get('opening_date'))
            c=C[k]; c[0]+=1; c[1]=c[1] or (round(q[0].lon,3),round(q[0].lat,3)); c[2]=(round(q[-1].lon,3),round(q[-1].lat,3))
for k,v in sorted(C.items(),key=lambda x:str(x)): print(k,v)
