import osmium,collections
c=collections.Counter(); ex=collections.defaultdict(list)
try:
    for o in osmium.FileProcessor('prd.osm.pbf'):
        t=o.tags
        for k in('railway','construction:railway','proposed:railway','construction','proposed','place','disused:railway'):
            if k in t:
                if k in('construction','proposed') and 'railway' not in t: continue
                key=(k,t[k],t.get('station'),t.get('construction') or t.get('proposed')); c[key]+=1
                if len(ex[key])<4: ex[key].append((t.get('name'),t.get('name:en'),t.get('network'),t.get('line')))
except Exception as e: print(e)
for k,v in c.most_common(60): print(v,k,ex[k][:3])
