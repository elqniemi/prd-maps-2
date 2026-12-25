import sys; from q import *
b=list(map(float,sys.argv[1].split(',')))
for k in sys.argv[2:]:
    n=c.execute(f"select count(*) from '{A}gz_bld.parquet' where regexp_matches(name,'{k}') and x0>{b[0]} and y0>{b[1]} and x1<{b[2]} and y1<{b[3]}").fetchone()[0]
    print('##',k,n); show(f"regexp_matches(name,'{k}') and x0>{b[0]} and y0>{b[1]} and x1<{b[2]} and y1<{b[3]} order by (x1-x0)*(y1-y0) desc",7)
