import struct,zlib,numpy as np
R='/home/user/elqniemi/generated-hk-twin-game/data/terrain.hk'
def load():
    f=open(R,'rb'); n,=struct.unpack('<I',f.read(4)); D=list(struct.iter_unpack('<hhIII',f.read(16*n)))
    G=np.zeros((9728,12800+256),'f4'); K=np.zeros(G.shape,bool); bad=0
    for x,z,pos,size,raw in D:
        f.seek(pos); b=zlib.decompress(f.read(size))
        if b[:1]!=b'D' or len(b)!=2049: bad+=1; continue
        lo=np.frombuffer(b,'u1',1024,1).astype('u2'); hi=np.frombuffer(b,'u1',1024,1025).astype('u2'); u=(lo|(hi<<8)); d=((u>>1)^(0-(u&1)).astype('u2')).astype('i2').reshape(32,32).astype('i4')
        h=np.cumsum(np.cumsum(d,0),1).astype('i2')/10.
        c,r=x*32+7000,z*32+5600; a0,b0=max(0,r),max(0,c); hh=h[a0-r:,b0-c:]; hh=hh[:G.shape[0]-a0,:G.shape[1]-b0]
        G[a0:a0+hh.shape[0],b0:b0+hh.shape[1]]=hh; K[a0:a0+hh.shape[0],b0:b0+hh.shape[1]]=True
    print('tiles',n,'bad',bad,'range',G.min(),G.max()); return G,K
