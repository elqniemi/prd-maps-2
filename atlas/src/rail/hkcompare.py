"""Hong Kong track heights of the user's project generated-hk-twin-game (read only): decoding and comparison with the atlas tracks.
rail.hk: floor of the train per service, HKPD (rail = floor - 1.1 m); rail_profiles.hk: rail head of trams and Light Rail, HKPD."""
import struct,zlib,json,sys,collections,numpy as np
from pyproj import Transformer
from scipy.spatial import cKDTree
sys.path.insert(0,'/home/user/prd-atlas/src/common'); import proj
T='/home/user/elqniemi/generated-hk-twin-game/data/'; D='/home/user/prd-atlas/data/derived/'; TR=Transformer.from_crs(2326,4326,always_xy=True)
def plane(x,z):
    lo,la=TR.transform(np.asarray(x,float)+835000,820000-np.asarray(z,float)); return np.column_stack(proj.ll2xy(lo,la))
def metro():
    """[(line, branch, direction, xy, rail z msl, flags)]"""
    b=open(T+'rail.hk','rb').read(); o=[0]
    def rd(f): v=struct.unpack_from('<'+f,b,o[0]); o[0]+=struct.calcsize('<'+f); return v
    def st(): n,=rd('H'); v=b[o[0]:o[0]+n].decode(); o[0]+=n; return v
    out=[]
    for _ in range(rd('I')[0]):
        l,br,d=st(),st(),st(); n,m=rd('II'); a=np.frombuffer(b,'<f4',5*n,o[0]).reshape(-1,5).astype(float); o[0]+=20*n
        for _ in range(m): rd('Iffff'); st()
        out.append((l,br,d,plane(a[:,0],a[:,2]),a[:,1]-1.1-1.23,abs(a[:,4]).astype(int)))
    return out
def light():
    """[(xy, rail head z msl)] of tram and Light Rail"""
    with open(T+'rail_profiles.hk','rb') as f:
        n,=struct.unpack('<I',f.read(4)); e=[r for r in struct.iter_unpack('<hhIII',f.read(16*n)) if r[:2]==(1000,1)][0]; f.seek(e[2]); b=zlib.decompress(f.read(e[3]))
    o=0; out=[]
    while o<len(b):
        _,_,c,p,m=struct.unpack_from('<IfHBB',b,o); a=np.frombuffer(b,'<f4',c*3,o+12).reshape(-1,3).astype(float); out.append((plane(a[:,0],a[:,2]),a[:,1]-1.23)); o+=12+c*12+(c-1)+4*(p+m)
    return out
if __name__=='__main__':
    J=json.load(open(D+'rail.json')); V=np.load(D+'rail_verts.npy'); A=np.load(D+'rail_vattr.npy'); L=J['lines']; ids=[l['id'] for l in L]
    def mine(line):
        k=[t for t in J['tracks'] if (t['line'] if isinstance(t['line'],str) else ids[t['line']])==line and t.get('status','O')=='O']; X=[];W=[]
        for t in k: X.append(V[t['v0']:t['v0']+t['nv']].astype(float)); W.append(A[t['v0']:t['v0']+t['nv'],0])
        return np.vstack(X),np.concatenate(W)
    surv=np.array([q['xy'] for s in J['stations'] for l in s['lines'] if l['qz']==0 for q in l['stops']]); KS=cKDTree(surv); acc=collections.defaultdict(list); runs=[]
    def cmp(name,line,xy,z,X,W,T_):
        d,i=T_.query(xy); ok=d<9; e=np.where(ok,X[i,2]-z,np.nan); acc[name].append((e,d,KS.query(xy)[0])); s=np.r_[0,np.cumsum(np.hypot(*np.diff(xy,axis=0).T))]; big=np.r_[0,(abs(np.nan_to_num(e))>1.5).astype(int),0]; ed=np.flatnonzero(np.diff(big)).reshape(-1,2)
        for a,b in ed:
            k=a+int(np.nanargmax(abs(e[a:b]))); runs.append((name,s[b-1]-s[a],e[k],z[k],X[i[k],2],X[i[k],3],int(W[i[k]]),xy[k].round().tolist()))
    for l,br,d,xy,z,_ in metro(): X,W=mine(l); cmp(l,l,xy,z,X,W,cKDTree(X[:,:2]))
    G=light(); X1,W1=mine('LR'); X2,W2=mine('HKT'); K1,K2=cKDTree(X1[:,:2]),cKDTree(X2[:,:2])
    for xy,z in G:
        lr=K1.query(xy[len(xy)//2])[0]<K2.query(xy[len(xy)//2])[0]; cmp('LR' if lr else 'HKT','',xy,z,*((X1,W1,K1) if lr else (X2,W2,K2)))
    print('line  samples matched  plan offset p50 p95 | mine-theirs: at platforms p50 p95abs | elsewhere p50 p95abs max  share >1.5 m')
    for n,v in acc.items():
        e=np.concatenate([a[0] for a in v]);d=np.concatenate([a[1] for a in v]);p=np.concatenate([a[2] for a in v])<60; ok=np.isfinite(e); f=lambda q:' '.join('%.2f'%x for x in(np.median(q),np.percentile(abs(q),95),abs(q).max())) if len(q) else '-'
        print('%-5s %6d %.2f  %.2f %.2f | %s | %s  %.0f%%'%(n,len(e),ok.mean(),*np.percentile(d[ok],[50,95]),f(e[ok&p]),f(e[ok&~p]),100*(abs(e[ok])>1.5).mean()))
    print('longest differences: line, length, mine-theirs, theirs, mine, ground, struct, place')
    for r in sorted(runs,key=lambda r:-r[1]*min(abs(r[2]),15))[:int(sys.argv[1]) if len(sys.argv)>1 else 45]: print('  %-4s %6.0f m %+6.1f  %6.1f %6.1f g %5.1f st %d'%r[:7],r[7])
