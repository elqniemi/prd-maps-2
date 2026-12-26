"""Building table at any step of 26 Dec 2026 from data/backup/bld_items_1226 (one full copy from before the first swap + row lists).
from_backup.py STEP OUT.npy [derived|staging_edge]: STEP 0 = before the first swap ... 5 = after the second one, 6 = container stacks of the ports hidden; 'verify' compares step 6 with the live tables. The table in data/derived is the first 7,398,868 rows of the one in data/staging_edge."""
import sys,glob,gzip,io,numpy as np
A='/home/user/prd-atlas/data/'; B=A+'backup/bld_items_1226/'; N=7398868
def table(step):
    with gzip.open(B+'bld_items_staging_edge.npy.gz') as f: a=np.load(io.BytesIO(f.read()))
    for k in range(1,step+1):
        L=np.load(glob.glob(B+f'{k}_*.npy')[0]); r=L['row'].astype(int); new,old=('h_old','h0_old') if k==5 else('h_new','h0_new'); a['h'][r]=L[new]; a['h0'][r]=L[old] if old in L.dtype.names else 0
        if k==2: a['q'][r[(L['limit']==3)|(L['limit']==4)]]=2
    return a
if sys.argv[1]=='verify':
    a=table(6)
    for n,m in(('staging_edge',len(a)),('derived',N)): b=np.load(A+n+'/bld_items.npy',mmap_mode='r'); print(n,'identical' if len(b)==m and all(np.array_equal(a[f][:m],b[f]) for f in a.dtype.names) else 'DIFFERS')
else: a=table(int(sys.argv[1])); np.save(sys.argv[2],a[:N] if (sys.argv+['derived'])[3]=='derived' else a)
