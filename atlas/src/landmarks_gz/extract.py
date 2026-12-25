"""Pull named / tall / big footprints out of the Overture building file to a light local table (gz_bld.parquet)."""
import duckdb,sys
A="/home/user/prd-atlas"
c=duckdb.connect();c.execute("set threads=2;set memory_limit='3GB'")
c.execute(f"""copy (select id,names.primary as name,height,min_height,num_floors,subtype,class,roof_shape,facade_color,has_parts,
 sources[1].dataset ds, sources[1].record_id rid, bbox.xmin x0,bbox.ymin y0,bbox.xmax x1,bbox.ymax y1,geometry g
 from read_parquet('{A}/data/raw/ov_building.parquet') where bbox.xmin<113.95 and (names.primary is not null or height>60 or num_floors>20 or
 (bbox.xmax-bbox.xmin)*(bbox.ymax-bbox.ymin)>2.2e-7 or has_parts)) to '{A}/data/raw/landmarks_gz/gz_bld.parquet'""")
print(c.execute(f"select count(*),count(name),count(height),sum(has_parts::int) from '{A}/data/raw/landmarks_gz/gz_bld.parquet'").fetchall())
