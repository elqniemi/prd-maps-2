# from filtered rail pbf -> json of nodes/ways/relations
import osmium,json,sys
N={};W={};R={}
class A(osmium.SimpleHandler):
    def node(s,n):
        N[n.id]=(round(n.location.lon,6),round(n.location.lat,6),dict(n.tags) if len(n.tags) else None)
    def way(s,w): W[w.id]=([x.ref for x in w.nodes],dict(w.tags))
    def relation(s,r): R[r.id]=([(m.type,m.ref,m.role) for m in r.members],dict(r.tags))
A().apply_file(sys.argv[1]); json.dump({'N':N,'W':W,'R':R},open(sys.argv[2],'w'),ensure_ascii=False)
print(len(N),len(W),len(R))
