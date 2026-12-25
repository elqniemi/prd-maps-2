import sys,json,re,collections,math
sys.path.insert(0,sys.argv[1]); D=sys.argv[2]+'/'
from net import L,SAME,LINK; from future import FUT; from geo import km,ll
import opencc; from pypinyin import lazy_pinyin
t2s=opencc.OpenCC('t2s').convert
S=json.load(open(D+'stn.json'));R=json.load(open(D+'rels.json'));N=json.load(open(D+'names.json'));WS=json.load(open(D+'wstn.json'))
rel={r[0]:r for r in R['rel']};nm=R['nm']
def split(n):
    n=re.sub(r'（.*?）|\(暂定\)|\u200e','',n).strip()
    m=re.match(r'^([^A-Za-z]*[\u3400-\U0003ffff0-9）)]+)\s+([A-Z].*)$',n)
    z,e=(m.group(1).strip(),m.group(2)) if m else (n,None)
    z=re.sub(r'\s*\((南|北)\)',r'（\1）',z)
    if z.startswith('地铁') and len(z)>3: z=z[2:]
    if z.endswith('站') and len(z)>2 and not z.endswith('总站') and not z.endswith('客运站') and not z.endswith('總站') and not z.endswith('汽车站'): z=z[:-1]
    return z,e
def key(z): return t2s(split(z)[0])
P=collections.defaultdict(list); EN={}
def add(n,lon,lat,en,src):
    z,e=split(n); k=t2s(z); x,y=km(lon,lat); P[k].append((float(x),float(y),src,z)); e=e or en
    if e: EN.setdefault(k,[]).append((float(x),float(y),e.strip()))
for r in S:
    if r[3] in('abandoned',) : continue
    if r[3]=='disused' and r[4]['name'] in('西丽','塘朗','深圳西','三眼桥'): continue
    add(r[4]['name'],r[1],r[2],r[4].get('name:en'),r[3])
for k,(n,e,p) in nm.items():
    if n and p: add(n,p[0],p[1],e,'stop')
for n,p in WS.items(): add(n,p[0],p[1],None,'construction')
T2N=collections.defaultdict(list)
for n,v in N.items():
    T2N[t2s(n)]+= v
def d(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
MANUAL={'口岸北':(113.548,22.146),'芒洲':(113.478,22.158),'添马':(114.166,22.2825),'铜锣湾北':(114.186,22.2835),'新城A区北':(113.571,22.211),'新城A区中':(113.573,22.203),'新城A区南':(113.572,22.193),'东方明珠':(113.562,22.214),'关闸':(113.5495,22.2155),'北安':(113.574,22.170),'青茂':(113.5405,22.213),'市民运动公园':(113.5445,22.214),
 '筷子基':(113.539,22.207),'内港':(113.536,22.196),'西湾':(113.534,22.186),'南湾':(113.540,22.189),'新口岸':(113.553,22.191),'港珠澳大桥':(113.585,22.207),'白石路':(113.963,22.533),'西丽南':(113.953,22.575),'南塘围':(114.300,22.668),'横栏':(113.27,22.53),'交椅湾':(113.735,22.745),'滨海湾':(113.70,22.77),'后环':(113.575,22.345),'后环东':(113.590,22.342),'石化大道':(114.51,22.74),'大亚湾区':(114.56,22.72),'沙田':(114.42,22.74),
 '兴中':(113.385,22.519),'石岐':(113.391,22.538),'黄埔':(113.462,23.103),'长安汽车总站':(113.797,22.806),'白云城市中心':(113.262,23.262),'方石':(113.262,23.300),'新塘客运站':(113.612,23.118),'坭紫':(113.66,23.13),'西丽高铁':(113.9415,22.5685),'惠州学院':(114.413,23.04),'罗湖西':(114.106,22.531),'古洞':(114.098,22.508),'人民医院':(114.345,22.695),'三水医院':(112.893,23.165)}
used=[]
def cands(t):
    """token -> (zh,en,[ (x,y,src) ])"""
    z,_,e=t.partition('|')
    if z[0]=='!': return z[1:],e,[]
    k=key(z); c=[(x,y,s) for x,y,s,_ in P.get(k,[])]
    if k in MANUAL:
        x,y=km(*MANUAL[k]); c.append((float(x),float(y),'manual'))
    q=0
    if k not in MANUAL:
        for suf in ('站','','地铁站','村','路','公园','社区','街道','镇','大道','广场','医院','山','大桥'):
            v=T2N.get(k+suf)
            if v:
                for lo,la,kd in v[:400]:
                    x,y=km(lo,la); c.append((float(x),float(y),'name:'+k+suf+':'+kd))
                q+=1
                if q>=3: break
    return z,e,c
def dedupe(c):
    out=[]
    for a in c:
        if not any(d(a,b)<.25 for b in out): out.append(a)
    return out
def route(toks,rep):
    st=[(z,e,dedupe(c)) for z,e,c in map(cands,toks)]
    known=[i for i,s in enumerate(st) if s[2]]
    # viterbi over known
    cost=[[0 if not c[2].startswith('name') else 3. for c in st[known[0]][2]]]; back=[]
    for a,b in zip(known[:-1],known[1:]):
        cur=[];bk=[]
        for c in st[b][2]:
            v=[cost[-1][i]+d(p,c)**1.15 for i,p in enumerate(st[a][2])]; i=min(range(len(v)),key=v.__getitem__); cur.append(v[i]+(3. if c[2].startswith('name') else 0)); bk.append(i)
        cost.append(cur);back.append(bk)
    i=min(range(len(cost[-1])),key=cost[-1].__getitem__); pick={}
    for j in range(len(known)-1,-1,-1):
        pick[known[j]]=st[known[j]][2][i]
        if j: i=back[j-1][i]
    # reject detours among geocoded names
    ks=sorted(pick)
    ch=True
    while ch:
        ch=False; ks=sorted(pick)
        for a,b,c in zip(ks[:-2],ks[1:-1],ks[2:]):
            if pick[b][2].startswith('name') and d(pick[a],pick[b])+d(pick[b],pick[c])>1.7*d(pick[a],pick[c])+1.6: 
                rep.append(f'   drop {st[b][0]} {pick[b][2]}'); del pick[b]; ch=True; break
    for e in (0,-1):
        ks=sorted(pick)
        if len(ks)>2 and pick[ks[e]][2].startswith('name'):
            o=ks[1] if e==0 else ks[-2]
            if d(pick[ks[e]],pick[o])>9: rep.append(f'   drop end {st[ks[e]][0]} {d(pick[ks[e]],pick[o]):.0f}km'); del pick[ks[e]]
    ks=sorted(pick); out=[]
    for i,s in enumerate(st):
        if i in pick: out.append((s[0],s[1],pick[i][0],pick[i][1],pick[i][2]))
        else:
            lo=[k for k in ks if k<i];hi=[k for k in ks if k>i]
            if lo and hi: a,b=lo[-1],hi[0]; t=(i-a)/(b-a); x=pick[a][0]*(1-t)+pick[b][0]*t;y=pick[a][1]*(1-t)+pick[b][1]*t
            elif len(ks)<2: raise SystemExit('need coords '+str(toks))
            else:
                a,b=(ks[-2],ks[-1]) if lo else (ks[1],ks[0]); f=(i-b)/(b-a) if lo else (b-i)/(a-b); f=max(min(abs(f),3),0); u=(pick[b][0]-pick[a][0],pick[b][1]-pick[a][1]); m=math.hypot(*u) or 1; st_=1.4*abs(i-b); x=pick[b][0]+u[0]/m*st_; y=pick[b][1]+u[1]/m*st_
            out.append((s[0],s[1],x,y,'interp'))
            rep.append(f'   interp {s[0]}')
    return out
nodes=[] # dict(zh,en,x,y,status,sys)
def node(z,e,x,y,src,sysm):
    k=key(z)
    if z=='羅湖': k='羅湖'
    best=None
    for i,n in enumerate(nodes):
        if n['k']==k and d((x,y),(n['x'],n['y']))<(1.6 if sysm!='LR' else .5): 
            dd=d((x,y),(n['x'],n['y']))
            if best is None or dd<best[0]: best=(dd,i)
    if best:
        i=best[1]
        if e and not nodes[i]['en']: nodes[i]['en']=e
        return i
    nodes.append(dict(k=k,zh=split(z)[0],en=e,x=x,y=y,src=src,sys=set())); return len(nodes)-1
paths=[]
def rel_path(i):
    out=[]
    for ty,k,ro in rel[i][2]:
        if not ro.startswith('stop'): continue
        v=nm.get(ty+str(k))
        if not v or not v[0] or not v[2]: continue
        z,e=split(v[0]); x,y=km(*v[2]); out.append((z,v[1] or e,float(x),float(y),'O'))
    return out
LR=[2926506,2941692,3679916,3680161,3680323,3680520,6481282]
exits={}
for lid,l in L.items():
    for o in l['open']:
        rep=[]; ex=None
        if o=='LR':
            for r in LR: paths.append([lid,'O',[node(*s,'LR') for s in rel_path(r)]])
            continue
        if isinstance(o,int): seq=rel_path(o)
        else:
            tk=o.split(' ')
            if tk[-1][0]=='>': ex=tk.pop()[1:]
            seq=route(tk,rep)
        ids=[]
        for s in seq:
            j=node(*s,l['sys'])
            if not ids or ids[-1]!=j: ids.append(j)
        paths.append([lid,'O',ids]); 
        if ex: exits[len(paths)-1]=ex
        if rep: print(lid,'\n'.join(rep))
for lid,st,t in FUT:
    toks=[]
    for w in t.split(' '):
        if any('\u3400'<=c<='\U0003ffff' for c in w): toks.append(w)
        else: toks[-1]+=' '+w
    rep=[]; seq=route(toks,rep); ids=[]
    for s in seq:
        j=node(*s,L[lid]['sys']); 
        if not ids or ids[-1]!=j: ids.append(j)
    paths.append([lid,st,ids])
    if rep: print(lid,st,'\n'.join(rep))
# merge SAME
par=list(range(len(nodes)))
def f(i):
    while par[i]!=i: i=par[i]
    return i
for grp in SAME:
    g=[t2s(x.split('@')[0]) for x in grp]; ids=[i for i,n in enumerate(nodes) if n['k'] in g or n['k']==key(grp[0].split('@')[0])]
    for a in ids:
        for b in ids:
            if a<b and nodes[a]['k']!=nodes[b]['k'] and d((nodes[a]['x'],nodes[a]['y']),(nodes[b]['x'],nodes[b]['y']))<2.2: par[f(b)]=f(a)
for p in paths:
    q=[]
    for i in p[2]:
        i=f(i)
        if not q or q[-1]!=i: q.append(i)
    p[2]=q
grp=collections.defaultdict(list)
for i in range(len(nodes)): grp[f(i)].append(i)
use=sorted({i for p in paths for i in p[2]}); re_={o:k for k,o in enumerate(use)}
def fixen(z,e,k,x,y):
    if not e:
        c=[q for q in EN.get(k,[]) if d(q,(x,y))<4]
        if c: e=c[0][2]
    py=lambda s:''.join(lazy_pinyin(s)).capitalize()
    dirs={'东':'East','西':'West','南':'South','北':'North','東':'East'}
    if z[-1:] in dirs and len(z)>2 and (not e or e.replace("'",'').lower()==py(z).lower()): e=py(z[:-1])+' '+dirs[z[-1]]
    if not e: e=py(z)
    for a,b in ((' Beilu',' North Road'),(' Nanlu',' South Road'),(' Xilu',' West Road'),(' Donglu',' East Road'),(' Zhonglu',' Middle Road'),(' Dadao',' Avenue'),(' Jie',' Street'),(' Railway Station',''),(' Subway Station',''),(' Metro Station',''),(' railway station',''),(' Station','')):
        if e.endswith(a) and not (a==' Station' and e.endswith(('Bus Station','Coach Station'))): e=e[:-len(a)]+b
    e=re.sub(r' Lu$',' Road',e); return e
out=[]
for o in use:
    n=nodes[o]; mem=[nodes[i] for i in grp[o]]; al=[]
    for m in mem:
        en=fixen(m['zh'],m['en'],m['k'],m['x'],m['y'])
        if m['zh'] not in [a[0] for a in al]: al.append((m['zh'],en))
    out.append(dict(zh=al[0][0],en=al[0][1],alt=al[1:],x=sum(m['x'] for m in mem)/len(mem),y=sum(m['y'] for m in mem)/len(mem),src=n['src']))
paths=[dict(line=l,status=s,nodes=[re_[i] for i in p]) for l,s,p in paths]
for i,e in exits.items(): paths[i]['exit']=e
links=[]
for a,b in LINK:
    A=[i for i,n in enumerate(out) if any(t2s(z)==t2s(a) and z==a or z==a for z in [n['zh']]+[q[0] for q in n['alt']])];B=[i for i,n in enumerate(out) if n['zh']==b or b in [q[0] for q in n['alt']]]
    c=[(d((out[i]['x'],out[i]['y']),(out[j]['x'],out[j]['y'])),i,j) for i in A for j in B if i!=j]
    if c and min(c)[0]<2.5: links.append(min(c)[1:])
    else: print('nolink',a,b,A,B)
json.dump(dict(nodes=out,paths=paths,links=links),open(D+'net.json','w'),ensure_ascii=False)
print(len(out),'stations',len(paths),'paths',collections.Counter(n['src'].split(':')[0] for n in out))
# suspicious hops
for p in paths:
    n=p['nodes']; dd=[d((out[a]['x'],out[a]['y']),(out[b]['x'],out[b]['y'])) for a,b in zip(n,n[1:])]
    if not dd: print('EMPTY',p); continue
    md=sorted(dd)[len(dd)//2]
    for k,q in enumerate(dd):
        if q>max(4.5*md,9) : print('hop',p['line'],p['status'],out[n[k]]['zh'],out[n[k+1]]['zh'],round(q,1),'med',round(md,1))
# zigzags
for p in paths:
    n=p['nodes']
    for a,b,c in zip(n,n[1:],n[2:]):
        A,B,C=[(out[i]['x'],out[i]['y']) for i in(a,b,c)]
        if d(A,B)+d(B,C)>2.6*d(A,C)+.8 and a!=c: print('zig',p['line'],p['status'],out[a]['zh'],out[b]['zh'],out[c]['zh'])
