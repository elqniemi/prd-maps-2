import pyarrow.parquet as pq, collections
a=pq.read_table('ov_division_area.parquet').to_pylist()
print(collections.Counter((r['country'],r['subtype'],r['class']) for r in a))
import random
random.seed(1)
for st in ['county','localadmin','locality','neighborhood','macrohood','region']:
    x=[r for r in a if r['subtype']==st]; print(st,len(x),[r['names']['primary'] for r in random.sample(x,min(18,len(x)))])
d=pq.read_table('ov_division.parquet').to_pylist()
print(collections.Counter((r['subtype'],r['class']) for r in d))
x=[r for r in d if r['subtype'] in('neighborhood','macrohood','microhood')]; print(random.sample([ (r['names']['primary'],dict(r['names']['common'] or []).get('en')) for r in x],40))
w=pq.read_table('ov_water.parquet').to_pylist(); print(collections.Counter((r['subtype'],r['class']) for r in w).most_common(30))
l=pq.read_table('ov_land_cover.parquet').to_pylist(); print(collections.Counter((r['subtype'],str(r['cartography'])) for r in l).most_common(40))
