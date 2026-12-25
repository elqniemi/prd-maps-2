"""PBF -> python pickle of every rail-related way / node / relation (raw/rail/osm.pkl)."""
import osmium,pickle,sys
sys.path.insert(0,'/home/user/prd-atlas/src/common')
R='/home/user/prd-atlas/data/raw/rail/'
ways={};nodes={};rels={}
for o in osmium.FileProcessor(R+'rail.osm.pbf').with_locations():
    t=dict(o.tags)
    if o.is_node():
        if t: nodes[o.id]=(o.location.lon,o.location.lat,t)
    elif o.is_way():
        n=[(x.ref,x.lon,x.lat) for x in o.nodes if x.location.valid()]
        ways[o.id]=(n,t)
    else: rels[o.id]=(t,[(m.type,m.ref,m.role) for m in o.members])
pickle.dump((ways,nodes,rels),open(R+'osm.pkl','wb'),4)
print(len(ways),len(nodes),len(rels))
