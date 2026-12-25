"""Known towers vs the derived data: highest item within r metres."""
import numpy as np,sys,pyarrow.parquet as pq; A='/home/user/prd-atlas'; sys.path.insert(0,A+'/src/common'); from proj import ll2xy
K=[('IFC2',114.1593,22.2851,412),('ICC',114.1602,22.3034,484),('Central Plaza',114.1736,22.2800,374),('Bank of China',114.1615,22.2793,367),('Ping An',114.0502,22.5365,599),('KK100',114.1007,22.5455,442),('Shun Hing Sq',114.1052,22.5436,384),('China Resources',113.9414,22.5177,393),('Canton Tower',113.3191,23.1091,600),('CTF Guangzhou',113.3218,23.1187,530),('GZ IFC',113.3178,23.1203,440),('CITIC Plaza',113.3196,23.1441,390),('Dongguan Intl Trade',113.7580,23.0141,427),('Macau Tower',113.5369,22.1797,338),('Pearl River Tower',113.3174,23.1267,309),('Yuexiu Financial',113.3210,23.1266,309),('Zhuhai Centre',113.5215,22.1746,329),('Hengqin IFC',113.5294,22.1664,339),('Grand Lisboa',113.5434,22.1910,258),('GITIC',113.2776,23.1411,200),('SEG Plaza',114.0822,22.5439,356)]
I=np.load(A+'/data/derived/bld_items.npy',mmap_mode='r');T=np.load(A+'/data/derived/bld_tiles.npy')
for n,lo,la,h in K:
    x,y=map(float,ll2xy(lo,la)); b=[]
    for j in range(int((y+119900)//2000)-0,int((y+120100)//2000)+1):
        for i in range(int((x+149900)//2000),int((x+150100)//2000)+1): s,c=T[j,i]; q=I[s:s+c]; k=np.nonzero(np.hypot((q['x0']+q['x1'])/2-x,(q['y0']+q['y1'])/2-y)<75)[0]; b+=[(float(q['h'][z]),int(q['q'][z]),int(q['lm'][z])) for z in k]
    b=max(b) if b else None; print('%-20s known %4d  data %s'%(n,h,b))
