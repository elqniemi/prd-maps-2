"""Readers for the packs of the user's project generated-hk-twin-game (read-only copy, see docs/hktwin.md). World there: x east, y HKPD, z south of 835000/820000 (EPSG:2326)."""
import struct,zlib,numpy as np,collections
SRC='/home/user/elqniemi/generated-hk-twin-game/data/'; T=160; HKPD=-1.23; TAG=b'\xffXY1'
def pages(name):
    with open(SRC+name+'.hk','rb') as f:
        n,=struct.unpack('<I',f.read(4)); E=list(struct.iter_unpack('<hhIII',f.read(16*n)))
        for x,z,o,s,l in E: f.seek(o); b=zlib.decompress(f.read(s)); assert len(b)==l; yield (x,z),expand(b)
def expand(d):
    if not d.startswith(TAG): return d
    n,=struct.unpack_from('<I',d,4); o=len(d)-12*n; w=np.frombuffer(d,'u1',12*n,o).reshape(12,n).T.reshape(n,3,4).copy().view('<u4')[:,:,0]; w=(w>>1)^(0-(w&1)).astype('u4'); xyz=np.cumsum(w,0,dtype='u4').astype('<u4').tobytes(); m=d[8:o]; out=bytearray(); p=q=0
    while p<len(m):
        k=m[p]; c,nm=struct.unpack_from('<HH',m,p+16); e=p+20+nm; out+=m[p:e]+xyz[q*12:(q+c)*12]; q+=c; t=e
        if k==1:
            s,=struct.unpack_from('<H',m,t); t+=2
            for _ in range(s): t+=9+struct.unpack_from('<H',m,t+7)[0]
        elif k==7: t+=2+2*struct.unpack_from('<H',m,t)[0]
        out+=m[e:t]; p=t
    assert q==n; return bytes(out)
def records(d):
    """k, sub, flags, id, a, b, name, xyz (x, HKPD, z), extra"""
    o=0; N=len(d)
    while o<N:
        k,t,f,i,a,b,n,nm=struct.unpack_from('<BBHIffHH',d,o); o+=20; s=d[o:o+nm].decode('utf8','replace'); o+=nm; p=np.frombuffer(d,'<f4',3*n,o).reshape(-1,3); o+=12*n; ex=()
        if k==1:
            c,=struct.unpack_from('<H',d,o); o+=2
            for _ in range(c): o+=9+struct.unpack_from('<H',d,o+7)[0]
        elif k==7: c,=struct.unpack_from('<H',d,o); ex=struct.unpack_from('<%dH'%c,d,o+2); o+=2+2*c
        yield k,t,f,i,a,b,s,p,ex
def features(name):
    for key,d in pages(name):
        for r in records(d): yield (key,)+r
SHAPE={1,2,3,16,17,18,21,22}
def streetscape():
    """layer, sub, xz (metres, ring ends marked for polygons), extra ; layers see tools/streetscape.py of the source project"""
    for (tx,tz),d in pages('streetscape'):
        o=0; N=len(d); org=np.array([tx*T,tz*T],float)
        while o<N:
            L=d[o]; s=d[o+1]
            if L in SHAPE:
                n,=struct.unpack_from('<H',d,o+2); o+=4; ph=None
                if L==16: ph,=struct.unpack_from('<H',d,o); o+=2
                p=np.frombuffer(d,'<u2',2*n,o).reshape(-1,2); o+=4*n
                if L<=3: e=(p[:,0]&0x8000)>0; yield (tx,tz),L,s,(p&np.array([0x7fff,0xffff],'u2'))/50.+org,e
                else: yield (tx,tz),L,s,p/50.+org,ph
            elif L==38: yield (tx,tz),L,s,None,struct.unpack_from('<HH',d,o+2); o+=6
            else:
                u,v=struct.unpack_from('<HH',d,o+2); o+=6; ex=None
                if L in(32,33): ex,=struct.unpack_from('<H',d,o); o+=2
                elif L==37: ex=tuple(d[o:o+3]); o+=3
                elif L==35: n,=struct.unpack_from('<H',d,o); ex=d[o+2:o+2+n].decode(); o+=2+n
                elif L not in(34,36): raise ValueError((L,s,tx,tz,o))
                yield (tx,tz),L,s,np.array([[u/50.,v/50.]])+org,ex
def luminaires():
    P=dict(pages('luminaires')); K=list(struct.iter_unpack('<hhI',P[0,0])); n=len(P[0,2])//4; b=P[0,1]; an=np.frombuffer(b,'<u2',2*n).reshape(2,n); aim=np.frombuffer(b,'u1',2*n,4*n).reshape(2,n); lab=np.frombuffer(P[0,2],'u1').reshape(4,n).T.copy().view('<u4')[:,0]
    st=np.array([k[2] for k in K]+[n]); org=np.repeat(np.array([k[:2] for k in K])*T,np.diff(st),axis=0); return an.T/50.+org,aim[0],aim[1]&7,(aim[1]>>3)&3,aim[1]>>5,lab
def highways():
    P=dict(pages('highways')); plan={}; d=P[1000,0]; o=0
    while o<len(d):
        i,ph,n,c=struct.unpack_from('<IfhB',d,o); o+=11; p=None
        if n>0: p=np.frombuffer(d,'<f4',3*n,o).reshape(-1,3); o+=12*n
        plan[i,ph]=(n,p,np.frombuffer(d,'<f4',c,o)); o+=4*c
    run=collections.defaultdict(list); d=P[1000,4]; o=0
    while o<len(d):
        i,ph,n=struct.unpack_from('<IfH',d,o); o+=10
        for _ in range(n): q,m=struct.unpack_from('<fH',d,o); o+=6; run[i,ph].append((q,np.frombuffer(d,'<f4',2*m,o).reshape(-1,2))); o+=8*m
    return plan,run
def en(x,z): return np.asarray(x,float)+835000,820000-np.asarray(z,float)
