"""Official 3D structure models (LandsD 3D Visualisation Map, ids beginning with I) of every sheet that an above-ground Hong Kong railway touches -> data/raw/rail/lsd3d/.
railsheets.py list | get [MB limit]. Sequential byte-range requests with a pause; the first refusal (HTTP 401, 403, 429) ends the run."""
import sys,json,os,time,urllib.request,urllib.error,numpy as np,shapely
A='/home/user/prd-atlas/'; sys.path[:0]=[A+'src/landmarks_hk',A+'src/common']; import fetch3d as F
from proj import ll2xy
R=A+'data/raw/rail/'; OUT=R+'lsd3d/'; F.index('nt'); F.R=OUT; SENT=[0]                 # index of the landmark module, own storage
class Refused(Exception): pass
def _get(kind,sheet,a=None,b=None,suffix=None,tries=3):
    h={'Range':f'bytes=-{suffix}' if suffix else f'bytes={a}-{b}','User-Agent':'Mozilla/5.0'}
    for k in range(tries):
        time.sleep(.3)
        try:
            with urllib.request.urlopen(urllib.request.Request(F.index(kind)[sheet]['properties']['Format_glTF'],headers=h),timeout=60) as r:
                if r.status!=206: raise RuntimeError(f'status {r.status}')
                d=r.read(); SENT[0]+=len(d)
                if len(d)!=int(r.headers['Content-Length']): raise RuntimeError('short read')
                return d,int(r.headers['Content-Range'].split('/')[1])
        except urllib.error.HTTPError as e:
            if e.code in(401,403,429): raise Refused(f'{sheet}: HTTP {e.code}')
            err=f'HTTP {e.code}'
        except Exception as e: err=type(e).__name__
        time.sleep(3*(k+1))
    raise RuntimeError(f'{sheet}: {err}')
F._get=_get
def sheets():
    """{sheet: metres of above-ground track}"""
    J=json.load(open(A+'data/derived/rail.json')); V=np.load(A+'data/derived/rail_phys.npy',mmap_mode='r'); T=np.load(A+'data/derived/rail_phys_attr.npy',mmap_mode='r'); P=[]; W=[]
    for o in J['phys']:
        if o['status']!='O' or o['kind']!='main' or o['rail'] not in('subway','rail','light_rail'): continue
        X=np.asarray(V[o['v0']:o['v0']+o['nv'],:2],float); st=np.asarray(T[o['v0']:o['v0']+o['nv'],0])
        if len(X)<2 or not(12000<X[0,0]<77000 and -85000<X[0,1]<-36000): continue
        ok=(st[:-1]!=1) if o['rail']!='light_rail' else np.isin(st[:-1],(2,4))
        for a,b in zip(X[:-1][ok],X[1:][ok]): n=max(1,int(np.hypot(*(b-a))/20)); P.append(a+(b-a)*(np.arange(n)[:,None]+.5)/n); W.append(np.full(n,np.hypot(*(b-a))/n))
    P=np.vstack(P); W=np.concatenate(W); pt=shapely.points(P); out={}
    for s,f in F.index('nt').items():
        g=shapely.geometry.shape(f['geometry']); g=shapely.transform(g,lambda q:np.column_stack(ll2xy(q[:,0],q[:,1]))); k=shapely.contains(g,pt)
        if W[k].sum()>40: out[s]=round(float(W[k].sum()))
    return out
if __name__=='__main__':
    import shapely.geometry; S=sheets(); FIRST=['11-NE-18C','11-NE-18D','11-NE-23A','11-NE-23B']; O=[s for s in FIRST if s in F.index('nt')]+sorted((s for s in S if s not in FIRST),key=lambda s:-S[s]); print('sheets',len(O),'track',round(sum(S.values())/1000,1),'km',flush=True)
    if sys.argv[1]=='list': print(O[:12]); sys.exit()
    cap=float(sys.argv[2])*1e6; t=time.time(); done=[]
    try:
        for s in O:
            M=F.models('nt',s); I=[i for i in M if i[:1]=='I']; need=sum(m[2] for i in I for m in M[i])
            if SENT[0]+need>cap: print('limit reached before',s,'needs %.1f MB'%(need/1e6)); break
            F.get('nt',s,I,gap=60000,log=False); done.append(s); json.dump(dict(done=done,left=[q for q in O if q not in done]),open(OUT+'state.json','w'))
            if len(done)%20==0 or s in FIRST: print(s,'I models',len(I),'%.1f MB of models'%(need/1e6),'; so far',len(done),'sheets %.0f MB %.0f s'%(SENT[0]/1e6,time.time()-t),flush=True)
    except Refused as e: print('REFUSED, stopped:',e)
    print('done',len(done),'of',len(O),'sheets, %.0f MB, %.0f s'%(SENT[0]/1e6,time.time()-t))
