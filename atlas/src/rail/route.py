"""Route every service path of the network over the physical graph, both directions. -> raw/rail/routes.pkl"""
import os,pickle,json,math,heapq,sys,re,collections,time
import numpy as np
from scipy.spatial import cKDTree
import opencc
sys.path.insert(0,'/home/user/prd-atlas/src/common')
from proj import ll2xy,xy2ll,EXTENT
from linecfg import *
t2s=opencc.OpenCC('t2s').convert
R='/home/user/prd-atlas/data/raw/rail/'
G=pickle.load(open(R+'graph.pkl','rb')); XY=G['xy'];ADJ=G['adj'];WT=G['ways']
OW,ON,ORL=pickle.load(open(R+'osm.pkl','rb'))
STOPV={'stop','tram_stop','station','halt'}
def isstop(t): return t.get('railway') in STOPV or t.get('public_transport')=='stop_position' or any(t.get(p+':railway') in STOPV or t.get(p+':public_transport')=='stop_position' for p in('construction','proposed','planned'))
def key(z):
    z=re.sub(r'\s*[（(]([南北])[)）]',r'\1',z or ''); z=re.sub(r'（.*?）|\(.*?\)|\u200e','',z).strip(); m=re.match(r'^([^A-Za-z]*[\u3400-\U0003ffff0-9）)]+)\s+([A-Z].*)$',z); z=t2s(m.group(1) if m else z).strip()
    if z.startswith('地铁') and len(z)>3: z=z[2:]
    if z.startswith('西丽高铁'): return '西丽高铁'
    return re.sub('(火车站|高铁站|总站|铁路站|站)$','',z) if len(z)>2 else z
KIND={'metro':{'subway':1,'yes':1,'rail':2.2,'railway':1.,'light_rail':3,'monorail':9,'tram':9},'ic':{'rail':1,'yes':1.2,'railway':1,'subway':4},'hsr':{'rail':1,'yes':1.2,'railway':1},
 'lrt':{'light_rail':1,'yes':1,'tram':2,'monorail':2},'tram':{'tram':1,'light_rail':1,'monorail':1,'yes':1.1,'funicular':1},'apm':{'light_rail':1,'yes':1}}
WN=collections.defaultdict(set)
for a,l in ADJ.items():
    for _,w_,_ in l: WN[w_].add(a)
stops=collections.defaultdict(list)
for i,(lo,la,t) in ON.items():
    if i in ADJ and isstop(t):
        for nm in {t.get('name'),t.get('name:zh'),t.get('alt_name'),t.get('old_name')}:
            if nm: 
                for q in nm.split(';'): stops[key(q)].append(i)
def relset(lid):
    """directional relation way sets -> list of (stopkeys, wayset)"""
    c=W.get(lid); out=[]
    if not c or not c['rels']: return out
    for r,(t,m) in ORL.items():
        if t.get('type')=='route' and c['rels'].search(t.get('name','')):
            if lid[:2]=='SZ' and t.get('operator','').startswith('广') or lid[:2]=='GZ' and '深圳' in t.get('operator','')+t.get('network',''): continue
            ws={k for ty,k,ro in m if ty=='w' and k in WT}
            st=[ON[k][2].get('name') for ty,k,ro in m if ty=='n' and k in ON and ro.startswith('stop')]
            if ws: out.append((r,[key(s) for s in st if s],ws,t.get('name')))
    return out
def order(keys,st):
    ix=[keys.index(s) for s in st if s in keys]; up=sum(b>a for a,b in zip(ix,ix[1:])); dn=sum(b<a for a,b in zip(ix,ix[1:])); return (up,dn)
class Cost:
    def __init__(s,lid,cls,status,keys,rels):
        c=W.get(lid,{}); s.k=KIND.get(cls,KIND['metro']); s.st=status; s.nm=c.get('names'); s.c={}; s.fw=set();s.bw=set();s.any=set()
        s.rel=bool(rels); s.hs=cls in('hsr','ic')
        for r,st,ws,_ in rels:
            u,d=order(keys,st)
            if u+d==0: s.any|=ws
            elif u>=d: s.fw|=ws
            else: s.bw|=ws
        s.used={}
    def base(s,w,rev):
        q=(w,rev); v=s.c.get(q)
        if v is not None: return v
        st,k,t=WT[w]; f=s.k.get(k)
        if f is None: s.c[q]=1e9; return 1e9
        A,B=(s.bw,s.fw) if rev else (s.fw,s.bw)
        nm=any(s.nm.search(t.get(x,'')) for x in('name','alt_name','description','note','name:zh')) if s.nm else False
        if w in A and s.fw and s.bw or w in s.any: g=1.
        elif w in A: g=1.
        elif w in B: g=2.5 if s.fw and s.bw else 1.0
        elif nm: g=1.15
        else: g=5. if (t.get('name') or t.get('ref')) else 2.6 
        if st=='O':
            if s.st!='O' and not nm and s.nm is not None: g*=2.
        else:
            if s.st=='O': g*=3. if not nm else 1.3
            elif st=='P' and s.st=='U': g*=1.15
        if t.get('service') in('yard','siding','spur','crossover'): g*=2.5 if g>1 else 1.05
        if g==1. or nm: f=min(f,1.1)
        v=g*f; s.c[q]=v; return v
    def edge(s,a,b,w,d,rev,pen):
        v=s.base(w,rev)
        t=WT[w][2]; o=t.get('oneway')
        if o in('yes','1','true') and d<0 or o=='-1' and d>0: v*=4
        p=t.get('railway:preferred_direction')
        if p=='forward' and d<0 or p=='backward' and d>0: v*=2.
        if pen and ((a,b) in s.used or (b,a) in s.used): v*=pen
        return v
def leg(src,tgt,C,rev,cosmax,limit,pen):
    """src: {(prev,node):cost}; tgt:{node:extra}. returns {(prev,node):cost}, back"""
    D={};B={};H=[];done={}
    for st,c in src.items(): D[st]=c; heapq.heappush(H,(c,st[0] or 0,st[1],st))
    best=None;got=collections.Counter()
    while H:
        c,_,_,st=heapq.heappop(H)
        if c>D.get(st,1e18)+1e-9: continue
        if c>limit or (best is not None and c>best+2500): break
        p,n=st
        if n in tgt and got[n]<2 :
            got[n]+=1; done[st]=c+tgt[n]; best=c if best is None else best
        x,y=XY[n]
        if p: ux,uy=x-XY[p][0],y-XY[p][1]; ul=math.hypot(ux,uy) or 1e-9
        for m,w,d in ADJ[n]:
            if m==p: continue
            X,Y=XY[m]; vx,vy=X-x,Y-y; vl=math.hypot(vx,vy)
            if p and vl>1e-6 and ul>1e-6 and (ux*vx+uy*vy)<(cosmax if ul>8 and vl>8 else -.25)*ul*vl: continue
            f=C.edge(n,m,w,d,rev,pen)
            if f>1e8: continue
            nc=c+vl*f; s2=(n,m)
            if nc<D.get(s2,1e18): D[s2]=nc;B[s2]=(st,w); heapq.heappush(H,(nc,n,m,s2))
    return done,B
def bestways(own,OWN,KD,x,y,r):
    """nearest own node per way within r -> [(d,node)]"""
    dd,ii=KD.query((x,y),k=160,distance_upper_bound=r); g={}
    for d,j in zip(dd,ii):
        if not np.isfinite(d): break
        for _,w,_ in ADJ[own[j]]:
            if w in OWN and w not in g: g[w]=(d,own[j])
    return g.values()
def cand(node,C,rev,KD,own,OWN,r=450.):
    """candidate graph nodes for a station"""
    x,y=node['xy']; out={}; bs=[]
    for k in node['keys']:
        for i in stops.get(k,()):
            d=math.hypot(XY[i][0]-x,XY[i][1]-y)
            if d<2500:
                b=min(C.base(w,rev) for _,w,_ in ADJ[i])
                if b<((5.6 if C.hs and C.st=='O' else 4) if d<900 else 2.6): out[i]=min(out.get(i,1e9),d*.15+(b-1)*300); bs.append(b)
    if out and C.hs and min(bs)>2.4 and KD is not None:      # stop only mapped on another railway: prefer the line's own track nearby
        o={q:d*4 for d,q in bestways(own,OWN,KD,x,y,r)}
        if o: return o,'near'
    if out:
        m=min(out.values()); out={i:c for i,c in out.items() if c<m+1500}
        if KD is not None:
            for i in list(out):
                for d,q in bestways(own,OWN,KD,*XY[i],45.): 
                    if q not in out: out[q]=out[i]+d+15
        return out,'stop'
    if KD is not None:
        out={q:d*4 for d,q in bestways(own,OWN,KD,x,y,r)}
        if out: return out,'near'
    return {},'none'
def run(seq,lid,C,rev,pen,cosmax,KD,own,OWN,exits):
    """seq list of node dicts -> list of legs (nodes list|None), stop node per station"""
    cs=[cand(n,C,rev,KD,own,OWN,(4000. if C.hs else 1900.) if j in(0,len(seq)-1) else 2200. if C.hs else 450.) for j,n in enumerate(seq)]
    if exits:
        ax={'N':(1,EXTENT[3],1),'W':(0,EXTENT[0],-1),'E':(0,EXTENT[2],1)}[exits]
        ex={}
        for j,i in enumerate(own):
            e=(XY[i][ax[0]]-ax[1])*ax[2]
            if e>0 or e>-2500 and len({b for b,_,_ in ADJ[i]})==1: ex[i]=0.
        (cs.insert(0,(ex,'exit')) if rev else cs.append((ex,'exit')))
    segs=[];cur=None;path=[];n=len(cs); picks=[None]*n
    # layered dijkstra with restarts
    i=0; layers=[]
    def flush(layers):
        if len(layers)<2: return None
        (st,_,_)=layers[-1]; e=min(st,key=st.get); legs=[];pk={}
        for L in range(len(layers)-1,0,-1):
            sts,B,j=layers[L]; pk[j]=e[1]; nod=[e[1]];ws=[]; src=layers[L-1][0]
            while e not in src or (nod and len(nod)==1 and e in src and False):
                e,wy=B[e]; nod.append(e[1]);ws.append(wy)
            legs.append((layers[L-1][2],j,nod[::-1],ws[::-1]))
        pk[layers[0][2]]=e[1]
        return legs[::-1],pk
    out=[]
    for j in range(n):
        if not cs[j][0]: 
            continue   # position unknown on track: bridged by the next leg, placed later by chainage
        if not layers: layers=[({(None,a):c for a,c in cs[j][0].items()},{},j)]; continue
        p=layers[-1]; 
        if exits: lim=1e9
        else: ch=[seq[q]['xy'] for q in range(p[2],j+1)]; d=sum(math.dist(u,v) for u,v in zip(ch,ch[1:])); lim=min(p[0].values())+ (d*3.+4000)*2.2
        done,B=leg(p[0],cs[j][0],C,rev,cosmax,lim,pen)
        if not done and cs[j][1]=='near' and j<n-1: continue
        if not done and cs[j][1]=='stop' and C.hs: done,B=leg(p[0],cs[j][0],C,rev,-1.1,lim,pen)
        if not done:   # allow reversal at the stop
            done,B=leg({(None,s[1]):c+500 for s,c in p[0].items()},cs[j][0],C,rev,cosmax,lim+500,pen)
            if done:
                r=flush(layers); 
                if r: out.append(r)
                layers=[({(None,s[1]):c for s,c in p[0].items()},{},p[2]),(done,B,j)]; continue
            r=flush(layers)
            if r: out.append(r)
            layers=[({(None,a):c for a,c in cs[j][0].items()},{},j)]; continue
        layers.append((done,B,j))
    r=flush(layers)
    if r: out.append(r)
    legs={};pk={}
    for lg,p in out:
        for a,b,nod,ws in lg: legs[(a,b)]=(nod,ws)
        pk.update(p)
    return legs,pk,[c[1] for c in cs]
def load_net():
    if os.path.exists(NET2):
        v=json.load(open(NET2)); ids=list(v['stations']); ix={k:i for i,k in enumerate(ids)}; SR={'osm':'O','osm-place':'name:','interpolated':'interp','manual':'manual'}
        N=[dict(sid=k,zh=a['zh'],en=a['en'],alt=[(q,'') if isinstance(q,str) else (q['zh'],q.get('en','')) if isinstance(q,dict) else tuple(q) for q in a['alt']],lonlat=(a['lon'],a['lat']),src=SR[a['position']]) for k,a in v['stations'].items()]
        P=[]
        for l in v['lines']:
            for q in l['sections']: P.append(dict(line=l['id'],status={'open':'O','construction':'U','planned':'P'}[q['status']],nodes=[ix[t['id']] for t in q['stations']],exit=EXIT.get(l['id']) if q.get('continues_beyond_map') else None))
        n=dict(nodes=N,paths=P,links=[[ix[a],ix[b]] for a,b in v['walking_links']],closed=[(l['id'],ix[t['id']]) for l in v['lines'] for q in l['sections'] for t in q['stations'] if t.get('in_service') is False])
    else:
        n=json.load(open(NET1)); KX=111.320*np.cos(np.radians(22.85))
        for i,a in enumerate(n['nodes']): a['lonlat']=(a['x']/KX+113.55,a['y']/110.76+22.85); a['sid']='s%d'%i
        n['paths']=[dict(p,exit=EXIT.get(p['line'],p.get('exit')) if p.get('exit') else None) for p in n['paths']]
    N=n['nodes']
    for (l,st),o in ORDER.items():          # station order as mapped along the OSM alignment
        for p in n['paths']:
            if p['line']==l and p['status']==st:
                nm={N[i]['zh']:i for i in p['nodes']}
                if set(o)<=set(nm): k=[i for i in p['nodes'] if N[i]['zh'] not in o]; at=min(j for j,i in enumerate(p['nodes']) if N[i]['zh'] in o); p['nodes']=k[:at]+[nm[z] for z in o]+k[at:]
    for (l,st,pos_),xy in VIA.items():
        for p in n['paths']:
            if p['line']==l and p['status']==st: N.append(dict(sid='via%d'%len(N),zh='~',en='',alt=[],lonlat=tuple(map(float,xy2ll(*xy))),src='O',via=1)); p['nodes']=p['nodes'][:pos_]+[len(N)-1]+p['nodes'][pos_:]
    for a in N: X,Y=ll2xy(*a['lonlat']); a['xy']=(float(X),float(Y)); a['keys']=list({key(a['zh'])}|{key(q[0]) for q in a['alt']}); 
    # stations whose position was only interpolated must not fold a planned line back on itself
    for p in n['paths']:
        ns=p['nodes']
        for i in range(1,len(ns)-1):
            a=N[ns[i]]; 
            if a['src']!='interp': continue
            l_=next((N[k] for k in ns[i-1::-1] if N[k]['src']!='interp'),None); r_=next((N[k] for k in ns[i+1:] if N[k]['src']!='interp'),None)
            if l_ is None or r_ is None: continue
            u=np.subtract(a['xy'],l_['xy']);v=np.subtract(r_['xy'],a['xy']); c=float(u@v)/(np.hypot(*u)*np.hypot(*v)+1e-9)
            if c<-.3: a['xy']=tuple(np.mean([l_['xy'],r_['xy']],0)); print('interpolated station put between its neighbours',p['line'],a['zh'])
    # nodes whose position was only guessed: use the same-named OSM station where it fits the sequence
    S=collections.defaultdict(list)
    for i,(lo,la,t) in ON.items():
        if (isstop(t) or t.get('railway') in('construction','proposed') or t.get('public_transport')=='station' and (t.get('train') or t.get('subway') or t.get('station'))) and t.get('name'): S[key(t['name'])].append(tuple(map(float,ll2xy(lo,la))))
    LN=lines(); nb=collections.defaultdict(set); far=set()
    for p in n['paths']:
        q=p['nodes']
        for a,b in zip(q,q[1:]): nb[a].add(b);nb[b].add(a)
        if LN[p['line']]['cls'] in('hsr','ic'): far|=set(q)
    for i,a in enumerate(N):
        a['moved']=0
        if a['src'] in('O','stop'): continue   # v2 positions are already matched
        c=[xy for k in a['keys'] for xy in S.get(k,())]
        if a['src']=='construction': c=[q for q in c if math.dist(q,a['xy'])<600]
        if not c: continue
        if i in far and min(math.dist(q,a['xy']) for q in c)<36000 and a['src']!='construction': b=min(c,key=lambda q:math.dist(q,a['xy']))
        else:
            co=lambda q:sum(math.dist(q,N[j]['xy']) for j in nb[i]); b=min(c,key=co)
            if co(b)>co(a['xy'])*1.25+3500 or math.dist(b,a['xy'])>30000: continue
        a['moved']=round(math.dist(b,a['xy'])); a['xy']=b
    return n
def ring(lid,seq):
    """closed ring lines mapped as closed ways (SZ15): one whole circuit per direction"""
    out=[]; ws=[w for w,(st,k,t) in WT.items() if W[lid]['names'].search(t.get('name','')) and OW[w][0][0][0]==OW[w][0][-1][0]]
    nl=[]
    for w in ws:
        r=[a[0] for a in OW[w][0]]; full=[r[0]]
        for a,b in zip(r,r[1:]):
            # walk the densified edges between two OSM nodes
            cur,prev=a,None
            while cur!=b:
                nx=[m for m,ww,d in ADJ[cur] if ww==w and m!=prev and (m==b or m<0) and (d>0)]
                prev,cur=cur,nx[0]; full.append(cur)
        nl.append((w,full[:-1]))
    area=lambda P:sum(XY[a][0]*XY[b][1]-XY[b][0]*XY[a][1] for a,b in zip(P,P[1:]+P[:1]))
    sa=sum(a['xy'][0]*b['xy'][1]-b['xy'][0]*a['xy'][1] for a,b in zip(seq,seq[1:]+seq[:1])); nl.sort(key=lambda q:-abs(area(q[1])))
    if len(nl)==1: nl=nl*2
    for r,(w,P) in enumerate(nl[:2]):                       # right-hand running: outer ring runs with the interior on its left (anticlockwise)
        ns=[a for a in seq if a['src'] in('O','stop','construction') or a['moved']]
        Q=np.array([XY[a] for a in P]); ii=[int(np.argmin(np.hypot(*(Q-np.array(a['xy'])).T))) for a in ns if np.hypot(*(Q-np.array(a['xy'])).T).min()<900]
        up=sum(((b-a)%len(P))<len(P)/2 for a,b in zip(ii,ii[1:])); print(lid,'ring order votes',up,'of',len(ii)-1)
        if r==0: sa=area(P)*(1 if up*2>len(ii)-1 else -1)
        ccw=(sa>0)!=bool(r); P=P if (area(P)>0)==ccw else P[::-1]
        s0=seq[0]['xy']; i=min(range(len(P)),key=lambda q:math.dist(XY[P[q]],s0)); P=P[i:]+P[:i]+[P[i]]
        out.append(dict(legs={(0,len(seq)-1):(P,[w]*(len(P)-1))},pick={0:P[0]},src=['near']*len(seq),rev=r,miss=[],skip=list(range(1,len(seq)))))
    return out
def osmseq(r):
    seqs=[]
    for run in r['runs']:
        P=[]
        for k,v in sorted(run['legs'].items()): P+=v[0][1:] if P and P[-1]==v[0][0] else v[0]
        s=0;out=[]
        for a,b in zip(P,P[1:]+P[-1:]):
            if a in ON and isstop(ON[a][2]) and ON[a][2].get('name'):
                k=key(ON[a][2]['name'])
                if not any(o[0]==k for o in out): out.append((k,s,a,ON[a][2]))
            s+=math.dist(XY[a],XY[b])
        if run['rev']: out=[(k,sa,a,t) for k,sa,a,t in out[::-1]]
        seqs.append((out,P,s))
    return seqs
def merge_stations(res,net):
    """future lines with their own mapped track: take the station sequence mapped on that track, keep schematic stations it lacks"""
    N=net['nodes']; rep=[]
    for r in res:
        if r['status']=='O' or any(x['miss'] for x in r['runs']) or r['exit']: continue
        (A,PA,LA),(B,PB,LB)=osmseq(r)
        if len(A)<3 and len(B)<3: continue
        # map run B chainages to run A direction
        ent={}
        for k,s,a,t in A: ent[k]=dict(k=k,s=s,a=a,b=None,t=t)
        for k,s,a,t in B:
            if k in ent: ent[k]['b']=a
            else: ent[k]=dict(k=k,s=(LB-s)*LA/max(LB,1),a=None,b=a,t=t)
        Q=np.array([XY[a] for a in PA]); cs=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
        allk=[(i,set(N[i]['keys'])) for i in r['nodes']]; add=[];drop=[]
        for q,(i,ks) in enumerate(allk):
            m=[k for k in ks if k in ent]
            if m: ent[m[0]]['node']=i; continue
            d=np.hypot(*(Q-np.array(N[i]['xy'])).T); s=cs[d.argmin()]; gap=min(abs(e['s']-s) for e in ent.values()); end=q in(0,len(allk)-1)
            if end and d.min()<700 or d.min()<330 and gap>500 and (N[i]['src'] in('O','construction','stop') or r['line']=='FS4'): ent['+%d'%i]=dict(k=None,s=s if not end or r.get('ring') else (0 if q==0 else cs[-1]),a=None,b=None,node=i)
            else: drop.append(N[i]['zh'])
        for k,e in ent.items():
            if 'node' in e: continue
            nm=e['t']['name']; nm=re.sub(r'[（(](在建|暂定|规划|興建中)[）)]','',nm); mm=re.match(r'^([^A-Za-z]*[\u3400-\U0003ffff0-9]+)\s+([A-Z].*)$',nm); zh=mm.group(1) if mm else nm
            if len(zh)>2 and zh.endswith('站'): zh=zh[:-1]
            hit=[i for i,a in enumerate(N) if k in a['keys'] and math.dist(a['xy'],XY[e['a'] or e['b']])<700]
            if hit: e['node']=hit[0]
            else:
                x=XY[e['a'] or e['b']]; N.append(dict(zh=zh,en=e['t'].get('name:en') or (mm.group(2) if mm else ''),alt=[],xy=(float(x[0]),float(x[1])),src='osm-construction',keys=[k],moved=0,extra=1)); e['node']=len(N)-1
            add.append(N[e['node']]['zh'])
        L=sorted(ent.values(),key=lambda e:e['s']); n=len(L)
        rep.append((r['line'],r['status'],'was',len(allk),'now',n,'added',add,'dropped',drop)); r['nodes_net']=r['nodes']; r['nodes']=[e['node'] for e in L]
        for run,P,kk in((r['runs'][0],PA,'a'),(r['runs'][1],PB,'b')):
            W_=[]; pe=None
            for k,v in sorted(run['legs'].items()): W_+=([None] if pe is not None and pe!=v[0][0] else [])+list(v[1]); pe=v[0][-1]
            assert len(W_)==len(P)-1,(r['line'],len(W_),len(P)); seq=L if not run['rev'] else L[::-1]
            run['legs']={(0,n-1):(P,W_)}; run['pick']={q:e[kk] for q,e in enumerate(seq) if e[kk] is not None}; run['pick'].setdefault(0,P[0]); run['pick'].setdefault(n-1,P[-1]); run['skip']=[q for q in range(1,n-1) if q not in run['pick']]
    for x in rep: print('MERGE',*x)
    return rep
if __name__=='__main__':
    import os
    LN=lines(); net=load_net(); N=net['nodes']; pickle.dump(net,open(R+'net.pkl','wb')); print('moved',[(a['zh'],a['moved']) for a in N if a['moved']>400]); only=set(sys.argv[1:]); res=[]; t0=time.time()
    for pi,p in enumerate(net['paths']):
        lid=p['line']; l=LN[lid]
        if only and lid not in only: continue
        seq=[N[i] for i in p['nodes']]; keys=[s['keys'][0] for s in seq]; rels=relset(lid)
        C=Cost(lid,l['cls'],p['status'],keys,rels)
        cosmax=0.2 if l['cls'] in('tram','lrt') else .55
        OWN={w for w in WT if min(C.base(w,0),C.base(w,1))<2.4}; own=sorted({a for w in OWN for a in WN[w]}) if lid in W and (W[lid]['names'] or rels) else []
        KD=cKDTree([XY[a] for a in own]) if own else None
        ex=p.get('exit')
        if lid in RING and p['status']!='O':
            rr=ring(lid,seq)
            res.append(dict(i=pi,line=lid,status=p['status'],nodes=p['nodes'],exit=None,runs=rr,shared=0.,ring=True)); print(pi,lid,'ring'); continue
        f=run(seq,lid,C,0,1,cosmax,KD,own if own else None,OWN,ex)
        for (nod,ws) in f[0].values():
            for a,b in zip(nod,nod[1:]): C.used[(a,b)]=1
        sq=seq if False else seq[::-1]
        b=run(sq,lid,C,1,2.2 if not (C.fw and C.bw) else 1.15,cosmax,KD,own if own else None,OWN,ex)
        n=len(seq)+(1 if ex else 0); out=[]
        for legs,pk,src,rv in((*f,0),(*b,1)):
            cov={q for a,b in legs for q in range(a,b)}; miss=[(a,a+1) for a in range(n-1) if a not in cov]; skip=[q for a,b in legs for q in range(a+1,b)]
            out.append(dict(legs=legs,pick=pk,src=src,rev=rv,miss=miss,skip=skip))
        # a leg found in one direction only: use that track for the other direction too
        for A,B in((0,1),(1,0)):
            for a,c in list(out[A]['miss']):
                k=(n-1-c,n-1-a); hit=[(q,v) for q,v in out[B]['legs'].items() if q[0]<=k[0] and k[1]<=q[1]]
                if hit:
                    q,(nod,ws)=hit[0]
                    out[A]['legs'][(n-1-q[1],n-1-q[0])]=(nod[::-1],ws[::-1]); out[A]['miss'].remove((a,c)); out[A].setdefault('borrow',[]).append((a,c))
        used=C.used; tot=0;sh=0
        for (nod,ws) in b[0].values():
            for a,c in zip(nod,nod[1:]):
                d=math.dist(XY[a],XY[c]);tot+=d
                if (a,c) in used or (c,a) in used: sh+=d
        if sh>.9*tot and tot and p['status']!='O' and not out[0]['miss']:      # one mapped centre line: both directions identical (offset later)
            A=out[0]; out[1]=dict(legs={(n-1-b,n-1-a):(nod[::-1],ws[::-1]) for (a,b),(nod,ws) in A['legs'].items()},pick={n-1-q:x for q,x in A['pick'].items()},src=A['src'][::-1],rev=1,miss=[],skip=[n-1-q for q in A['skip']])
        km=[sum(math.dist(XY[a],XY[c]) for nod,ws in o['legs'].values() for a,c in zip(nod,nod[1:]))/1000 for o in out]
        res.append(dict(i=pi,line=lid,status=p['status'],nodes=p['nodes'],exit=ex,runs=out,shared=sh/max(tot,1)))
        nm=lambda o:[('exit' if (len(seq)-1-x if o['rev'] else x) in(-1,len(seq)) else seq[::-1 if o['rev'] else 1][x-(1 if o['rev'] and ex else 0)]['zh']) for x,_ in o['miss']]
        print(pi,lid,p['status'],'km %.1f %.1f shared %.2f'%(*km,sh/max(tot,1)),'rels',len(rels),'src',dict(collections.Counter(f[2])),'SKIP',[(seq[::-1] if o['rev'] else seq)[q-(1 if o['rev'] and ex else 0)]['zh'] for o in out[:1] for q in o['skip']],'BORROW',[o.get('borrow') for o in out if o.get('borrow')],'MISS',nm(out[0]),nm(out[1]) if out[0]['miss']!=out[1]['miss'] else '',flush=True)
    rep=merge_stations(res,net) if not only and not os.path.exists(NET2) else None
    if rep: pickle.dump(net,open(R+'net.pkl','wb')); json.dump(rep,open(R+'station_merge.json','w'),ensure_ascii=False)
    pickle.dump(res,open(R+('routes.pkl' if not only else 'routes_part.pkl'),'wb'),4); print(round(time.time()-t0))
