"""qp.py part|infra lon lat r : building parts / infrastructure lookup"""
import duckdb,sys,numpy as np,warnings
sys.path.insert(0,"/home/user/prd-atlas/src/landmarks_gz"); from q import _tr,A; from shapely import wkb
a=sys.argv; lo,la,r=map(float,a[2:5]); d=r/111000; c=duckdb.connect()
w=f"bbox.xmax>{lo-d*1.08} and bbox.xmin<{lo+d*1.08} and bbox.ymax>{la-d} and bbox.ymin<{la+d}"
if a[1]=='part':
    for r in c.execute(f"select id,names.primary,height,min_height,num_floors,min_floor,building_id,roof_shape,facade_color,geometry from '{A}building_part.parquet' where {w}").fetchall():
        g=_tr(wkb.loads(bytes(r[9]))); p=wkb.loads(bytes(r[9])).centroid
        print(r[0][:8],r[1],'h',r[2],r[3],'f',r[4],r[5],'of',r[6][:8],r[7],r[8],f"{p.x:.5f},{p.y:.5f} A{g.area:.0f}")
elif a[1]=='infra':
    for r in c.execute(f"select id,names.primary,height,subtype,class,geometry from '{A}infrastructure.parquet' where {w} and (names.primary is not null or height is not null or subtype in ('tower','bridge','pier')) and subtype not in ('transit') limit 150").fetchall():
        g=wkb.loads(bytes(r[5])); G=_tr(g);p=g.centroid
        print(r[0][:8],r[1],'h',r[2],r[3],r[4],g.geom_type,f"{p.x:.5f},{p.y:.5f} A{G.area:.0f} L{G.length:.0f}")
elif a[1]=='place':
    for r in c.execute(f"select names.primary,basic_category,confidence,geometry from '{A}place.parquet' where {w} and regexp_matches(names.primary,'{a[5] if len(a)>5 else '.'}') limit 100").fetchall():
        p=wkb.loads(bytes(r[3])); print(r[0],r[1],round(r[2],2),f"{p.x:.5f},{p.y:.5f}")
