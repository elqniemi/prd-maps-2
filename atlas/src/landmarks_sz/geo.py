"""Footprint access for the Shenzhen/Dongguan/Huizhou landmark models (Overture buildings + parts, PRDTM metres)."""
import os, sys, numpy as np, duckdb, shapely, shapely.affinity as aff
from shapely import wkb
A = "/home/user/prd-atlas"
sys.path.insert(0, A + "/src/common")
from proj import ll2xy, xy2ll
C = os.environ.get("LSZ_CACHE", A + "/data/raw/landmarks_sz")
_con = None
def con():
    global _con
    if _con is None:
        _con = duckdb.connect(); _con.execute("set threads=1; set memory_limit='2GB'")
    return _con
def _tm(g):
    return shapely.transform(g, lambda a: np.column_stack(ll2xy(a[:, 0], a[:, 1])))
def around(lon, lat, r):
    """footprints whose bbox centre is within r metres: list of dict(id,n,h,fl,geom[PRDTM])"""
    dx, dy = r/102800, r/110700
    q = con().execute(f"""select id,n,h,fl,hp,geometry,ds from '{C}/sz.parquet' where lon between {lon-dx} and {lon+dx} and lat between {lat-dy} and {lat+dy}""").fetchall()
    return [dict(id=a, n=b, h=c, fl=d, hp=e, g=_tm(wkb.loads(bytes(f))), ds=g) for a, b, c, d, e, f, g in q]
def byid(prefix, lon=None, lat=None):
    w = f"id like '{prefix}%'" + (f" and lon between {lon-.01} and {lon+.01} and lat between {lat-.01} and {lat+.01}" if lon else "")
    a, b, c, d, e, f, g = con().execute(f"select id,n,h,fl,hp,geometry,ds from '{C}/sz.parquet' where {w}").fetchone()
    return dict(id=a, n=b, h=c, fl=d, hp=e, g=_tm(wkb.loads(bytes(f))), ds=g)
def parts(bid):
    q = con().execute(f"""select id,names.primary,height,min_height,num_floors,min_floor,roof_shape,roof_height,facade_color,geometry,roof_color
       from '{C}/building_part.parquet' where building_id='{bid}' and coalesce(is_underground,false)=false""").fetchall()
    return [dict(id=a, n=n, h=b, h0=c, fl=d, fl0=e, rs=f, rh=g, col=i, g=_tm(wkb.loads(bytes(j))), rcol=k) for a, n, b, c, d, e, f, g, i, j, k in q]
def infra(where):
    return con().execute(f"select id,names.primary,subtype,class,height,geometry from '{C}/infrastructure.parquet' where {where}").fetchall()
def segs(where):
    return con().execute(f"select id,names.primary,class,subtype,geometry,level_rules from '{C}/segment.parquet' where {where}").fetchall()
