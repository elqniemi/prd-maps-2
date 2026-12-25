"""man_made=bridge outlines -> raw/rail/bridgepoly.pkl"""
import osmium,pickle,sys,numpy as np
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy
out=[]
for o in osmium.FileProcessor(sys.argv[1]).with_areas():
    if o.is_area() and o.tags.get('man_made')=='bridge':
        for r in o.outer_rings(): out.append((np.array([ll2xy(n.lon,n.lat) for n in r],float),{k:o.tags[k] for k in('name','layer','bridge:structure') if k in o.tags}))
pickle.dump(out,open('/home/user/prd-atlas/data/raw/rail/bridgepoly.pkl','wb')); print(len(out))
