"""tracks that lie on top of each other in plan without a height difference (stacked platforms and tunnels). usage: overlap.py [z.pkl]; writes data/raw/rail/overlap.json"""
import json,sys,pickle,collections
import numpy as np
from scipy.spatial import cKDTree
R='/home/user/prd-atlas/data/raw/rail/'
def layer(t):
    try: return int(float(str(t.get('layer','0')).split(';')[0]))
    except ValueError: return 0
def pairs(g,Z,dmax=2.5,lmin=30.):
    """runs of >lmin m where two tracks are closer than dmax in plan and share no mapped point nearby: list of dict(a,b chains, sa sb ranges, dz, layers, lines, xy)"""
    WD=g['ways'] if isinstance(g['ways'],dict) else {w[0]:w for w in g['ways']}; ew=g['ew']; used=g['used']; S=[];CI=[];XY=[];ZZ=[];EI=[];TH=[]
    for c,P in enumerate(g['pos']):
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
        if s[-1]<20: continue
        q=np.arange(0,s[-1],5.); x=np.c_[np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1])]; S.append(q);CI.append(np.full(len(q),c));XY.append(x);ZZ.append(np.interp(q,Z['s'][c],Z['z'][c])); EI.append(np.clip(np.searchsorted(s,q,side='right')-1,0,len(P)-2)); d=np.gradient(x,axis=0) if len(q)>1 else np.zeros_like(x); TH.append(np.arctan2(d[:,1],d[:,0]))
    S,CI,XY,ZZ,EI,TH=map(np.concatenate,(S,CI,XY,ZZ,EI,TH)); T=cKDTree(XY); P=T.query_pairs(dmax,output_type='ndarray'); a,b=P.T
    k=(CI[a]!=CI[b])&(np.abs(np.sin(TH[a]-TH[b]))<.2); a,b=a[k],b[k]; sw=CI[a]>CI[b]; a,b=np.where(sw,b,a),np.where(sw,a,b)
    G=collections.defaultdict(list); [G[(int(CI[i]),int(CI[j]))].append((float(S[i]),float(S[j]),float(ZZ[i]-ZZ[j]),i,j,float(np.hypot(*(XY[i]-XY[j]))))) for i,j in zip(a,b)]
    out=[]
    for (c,e),v in G.items():
        v.sort(); q=np.array(v); cut=np.flatnonzero(np.diff(q[:,0])>16)+1
        shared=set(g['chains'][c])&set(g['chains'][e]); sn=np.array([Z['s'][c][j] for j,n in enumerate(g['chains'][c]) if n in shared])
        for p in np.split(np.arange(len(q)),cut):
            u=q[p]; l=u[:,0].max()-u[:,0].min()
            if l<lmin: continue
            m=v[int(p[len(p)//2])]; f=lambda c_,i:(lambda x:(WD[ew[x]],used.get(x,())))((min(g['chains'][c_][EI[i]],g['chains'][c_][EI[i]+1]),max(g['chains'][c_][EI[i]],g['chains'][c_][EI[i]+1]))); (w1,u1),(w2,u2)=f(c,m[3]),f(e,m[4])
            out.append(dict(a=c,b=e,dist=float(np.median(u[:,5])),sa=(float(u[:,0].min()),float(u[:,0].max())),sb=(float(u[:,1].min()),float(u[:,1].max())),len=l,dz=float(np.median(u[:,2])),dzmin=float(np.abs(u[:,2]).min()),la=(layer(w1[2]),layer(w2[2])),lines=(sorted(u1),sorted(u2)),way=(int(w1[3]) if len(w1)>3 and isinstance(w1[3],int) else 0,),st=(w1[0],w2[0]),serv=(w1[2].get('service',''),w2[2].get('service','')),xy=[float(t) for t in XY[m[3]]],z=float(ZZ[m[3]]),swd=float(np.abs(sn-u[:,0].mean()).min()) if len(sn) else 1e9))
    return out
GAP=6.0        # rail to rail between two stacked tunnel tracks, m (rule; Hong Kong's stacked platforms measure 5.1 to 7.5)
HK=lambda x,y:12000<x<72000 and -90000<y<-42500 and y+42500<(x-39000)*.28+1500
def stacked(g):
    """pairs of tunnel tracks outside Hong Kong that need two levels: dict(a,b,sa,sb,up: chain on top, src, lines, len, xy)"""
    Z=dict(s=[np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))] for P in g['pos']]); Z['z']=[np.zeros(len(s)) for s in Z['s']]
    WD=g['ways']; ew=g['ew']; E=lambda a,b:(a,b) if a<b else (b,a); tr={}                  # travel direction: edge -> (sign along the chain, direction 0/1)
    for r in g['routes']:
        for d,u in enumerate(r['runs'][:2]):
            P=u.get('path') or []
            for x,y in zip(P,P[1:]):
                if E(x,y) in g['ci'] and (E(x,y),r['line']) not in tr: c,i=g['ci'][E(x,y)]; tr[(E(x,y),r['line'])]=(1 if g['chains'][c][i]==x else -1,d)
    tn=[np.array([layer(WD[ew[E(a,b)]][2])<0 or WD[ew[E(a,b)]][2].get('tunnel','no')!='no' for a,b in zip(c,c[1:])]) for c in g['chains']]; out=[]
    for q in pairs(g,Z):
        if HK(*q['xy']) or bool(q['lines'][0])!=bool(q['lines'][1]) or any(s in('yard','siding','crossover','spur') for s in q['serv']): continue
        ok=True
        for c,(s0,s1) in((q['a'],q['sa']),(q['b'],q['sb'])):
            i0,i1=np.clip(np.searchsorted(Z['s'][c],(s0,s1))-1,0,len(tn[c])-1); ok&=tn[c][i0:i1+1].mean()>.8
        if not ok: continue
        diff=q['la'][0]!=q['la'][1]; near=q['swd']<=q['len']/2+60
        if near and not(q['len']>100 and (diff or q['dist']<1.5)): continue               # two tracks that meet at a switch
        out.append(q)
    def head(q,c):                                                                        # unit vector of travel of the track, direction 0/1
        s=q['sa'] if c==q['a'] else q['sb']; i=int(np.clip(np.searchsorted(Z['s'][c],sum(s)/2)-1,0,len(g['chains'][c])-2)); L=(q['lines'][0 if c==q['a'] else 1] or [''])[0]; e=E(g['chains'][c][i],g['chains'][c][i+1]); t=tr.get((e,L),(1,0)); v=g['pos'][c][i+1]-g['pos'][c][i]; return v/max(np.hypot(*v),1e-6)*t[0],t[1]
    G=collections.defaultdict(list); [G[(q['a'],q['b'])].append(q) for q in out]; K=[]
    for v in G.values():                                                                  # one order for consecutive runs of the same two tracks
        v.sort(key=lambda q:q['sa'][0]); cur=[v[0]]; K.append(cur)
        for q in v[1:]:
            o=(q['la'][0]-q['la'][1])*(cur[-1]['la'][0]-cur[-1]['la'][1]); gp=q['sa'][0]-cur[-1]['sa'][1]
            if gp<500 and not(o<0 and gp>180): cur.append(q)
            else: cur=[q]; K.append(cur)
    un=[]
    for v in K:
        d=sum((q['la'][0]-q['la'][1])*q['len'] for q in v)
        for q in v: q['up'],q['src']=((q['a'] if d>0 else q['b']),'layer tags') if d else (None,'')
        if not d: un.append(v)
    far=lambda k,w:np.hypot(k['xy'][0]-w['xy'][0],k['xy'][1]-w['xy'][1])-(k['len']+w['len'])/2
    kn=[q for q in out if q['up'] is not None and q['len']>100 and q['lines'][0] and q['lines'][0]==q['lines'][1]]
    def cut(q,c):                                                                         # the piece of the track in this run, with its direction of travel
        s=q['sa'] if c==q['a'] else q['sb']; m=np.arange(s[0],s[1]+1,10.); P=g['pos'][c]; x=np.c_[np.interp(m,Z['s'][c],P[:,0]),np.interp(m,Z['s'][c],P[:,1])]; return x,np.gradient(x,axis=0)*(1 if head(q,c)[0]@np.array([np.interp(sum(s)/2+5,Z['s'][c],P[:,i])-np.interp(sum(s)/2-5,Z['s'][c],P[:,i]) for i in(0,1)])>0 else -1)
    for v in sorted(un,key=lambda v:-max(q['len'] for q in v)):
        q=max(v,key=lambda q:q['len']); da,db=head(q,q['a'])[1],head(q,q['b'])[1]; up=None; same=bool(q['lines'][0]) and q['lines'][0]==q['lines'][1]
        if same and da!=db:
            k=[k for k in kn if k['lines'][0]==q['lines'][0] and min(far(k,w) for w in v)<1000]
            if k: k=min(k,key=lambda k:min(far(k,w) for w in v)); du=head(k,k['up'])[1]; up=q['a'] if da==du else q['b']; src='order of the next section of the line with layer tags'
            for k in kn if up is None else ():
                if k['lines'][0]==q['lines'][0] or min(far(k,w) for w in v)>50: continue
                x,h=cut(k,k['up'])
                for w in v:
                    xa,h1=cut(w,w['a']); xb,h2=cut(w,w['b']); D=np.hypot(xa[:,None,0]-x[None,:,0],xa[:,None,1]-x[None,:,1]); i,j=np.unravel_index(D.argmin(),D.shape); i2=int(np.hypot(*(xb-xa[i]).T).argmin()); u=lambda t:t/max(np.hypot(*t),1e-6); c1,c2=u(h1[i])@u(h[j]),u(h2[i2])@u(h[j])
                    if D.min()<90 and c1*c2<0 and abs(c1)>.6: up=q['a'] if c1>0 else q['b']; src='same direction on the same level as '+k['lines'][0][0]+' (interchange across the platform, estimated)'; break
        if up is None: up=q['a'] if (da,q['a'])<=(db,q['b']) else q['b']; src='default: first direction on top'
        for w in v: w['up'],w['src']=up,src
        if same and 'default' not in src: kn.append(q)
    return out
if __name__=='__main__':
    g=pickle.load(open(R+'geom.pkl','rb')); Z=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else R+'z.pkl','rb')); o=pairs(g,Z); hk=lambda x,y:12000<x<72000 and -90000<y<-42500 and y+42500<(x-39000)*.28+1500
    print('runs',len(o),'with less than 4.5 m',sum(abs(q['dz'])<4.5 for q in o)); st=[s for s in json.load(open('/home/user/prd-atlas/data/derived/rail.json'))['stations']]; X=np.array([[s['x'],s['y']] if 'x' in s else s['xy'] for s in st]); T=cKDTree(X)
    for q in o: d,i=T.query(q['xy']); q['station']=st[i]['zh']; q['sd']=round(float(d)); q['hk']=hk(*q['xy'])
    json.dump(o,open(R+'overlap.json','w'),ensure_ascii=False)
    for q in sorted((q for q in o if abs(q['dz'])<4.5 and q['swd']>q['len']/2+60),key=lambda q:-q['len']): print('HK' if q['hk'] else '  ',q['station'],q['sd'],'m |',','.join(q['lines'][0]) or '-','/',','.join(q['lines'][1]) or '-','layers',*q['la'],'status',*q['st'],*q['serv'],'len %d apart %.1f dz %.1f z %.0f'%(q['len'],q['dist'],q['dz'],q['z']),[round(t) for t in q['xy']],'switch %d m'%min(q['swd'],99999))
