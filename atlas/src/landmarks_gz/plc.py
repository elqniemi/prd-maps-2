"""names of mapped places inside a footprint (+15 m): plc.py id8..."""
import sys; from kit import *; import duckdb
c=duckdb.connect(); P=A+'/data/raw/landmarks_gz/place.parquet'
for i in sys.argv[1:]:
    g=ov(i)[1].buffer(12); x,y=g.centroid.coords[0]; lo,la=map(float,xy2ll(x,y)); d=.0012
    R=c.execute(f"select names.primary,basic_category,confidence,(bbox.xmin+bbox.xmax)/2,(bbox.ymin+bbox.ymax)/2 from '{P}' where bbox.xmin>{lo-d} and bbox.xmax<{lo+d} and bbox.ymin>{la-d} and bbox.ymax<{la+d}").fetchall()
    n=[f"{r[0]}({(r[1] or '')[:9]})" for r in R if g.contains(shapely.Point(*np.ravel(np.array(ll2xy(r[3],r[4])))))]
    print(i,f"{lo:.5f},{la:.5f}",' | '.join(n)[:600])
