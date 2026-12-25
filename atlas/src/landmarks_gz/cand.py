"""tall footprints not yet covered by a model: cand.py lon0,lat0,lon1,lat1 minH [n]"""
import json,sys,duckdb
from kit import *
B=[float(q) for q in sys.argv[1].split(',')]; h0=float(sys.argv[2]); n=int(sys.argv[3]) if len(sys.argv)>3 else 60
idx=json.load(open(A+'/data/models/index_gz.json')); cov=[]
used={i for d in idx for i in d['replaces']}
for d in idx:
    for i in d['replaces']:
        try: cov.append(ov(i[:8])[1])
        except Exception: pass
from shapely.strtree import STRtree
tr=STRtree(cov) if cov else None
q=f"select id,names.primary nm,height,num_floors,class,geometry from '{A}/data/raw/ov_building.parquet' where bbox.xmin>{B[0]} and bbox.xmax<{B[2]} and bbox.ymin>{B[1]} and bbox.ymax<{B[3]} and (coalesce(height,0)>={h0} or coalesce(num_floors,0)*3.9>={h0})"
R=[]
for i,nm,h,fl,cl,g in duckdb.sql(q).fetchall():
    if i in used: continue
    s=shapely.transform(wkb.loads(bytes(g)),lambda p:np.c_[ll2xy(p[:,0],p[:,1])]); c=s.centroid; k=[cov[j] for j in tr.query(s)]; 
    if any(s.intersection(p).area>.4*s.area for p in k): continue
    ce,w,d,t=mrr(s); lo,la=xy2ll(c.x,c.y); R.append((-(h or fl*3.9),f"{i[:8]} {(nm or '-')[:22]:22s} h{h} f{fl} {str(cl)[:6]} {float(lo):.5f},{float(la):.5f} {w:.0f}x{d:.0f}@{t:.0f} A{s.area:.0f}"))
R.sort(); print(len(R)); [print(r[1]) for r in R[:n]]
