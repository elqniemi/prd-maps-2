import json,pickle,re,sys,time,math,numpy as np,shapely
from collections import defaultdict,Counter
from html import escape
from net import L; from geo import *; from octi_poly import clean
from layout import D8
import labels as LB; from palette import paint,tone
from pypinyin import lazy_pinyin
from scipy.spatial import cKDTree
from PIL import Image,ImageDraw
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'; t0=time.time()
PW,PH=1189.,841.
import os
OPEN=bool(os.environ.get('OPENONLY')); SUFX='_open' if OPEN else ''
lay=json.load(open(D+'lay.json')); n=lay['net']; N=n['nodes']; R=n['real']
if OPEN:   # version without planned lines: same layout, planned paths and what only they use are dropped
    kp=[i for i,p in enumerate(n['paths']) if p['status']!='P']; n['paths']=[n['paths'][i] for i in kp]; n['full']=[n['full'][i] for i in kp]
    us_={i for p in n['paths'] for i in p['nodes']}; n['links']=[e for e in n['links'] if e[0] in us_ and e[1] in us_]
have={p['line'] for p in n['paths']}
for k_ in [k_ for k_ in L if k_ not in have]: L.pop(k_)
P=np.array(lay['P']); P[:,1]=PH-P[:,1]
bd=pickle.load(open(D+'backdrop.pkl','rb')); C=json.load(open(D+'cells.json')); pts=json.load(open(D+'points.json'))
INK='@ink'; SEA='#C9E1EA'; LAND='#F6F3EC'; HILL='#D9E4CE'
FEN="'Barlow Semi Condensed'"; FENC="'Barlow Condensed'"; FZH="'Noto Sans CJK SC'"
out=[]; A=out.append
f=lambda v:('%.2f'%v).rstrip('0').rstrip('.')
# ---------------- geometry helpers
def rpath(q,Rr,closed=False):
    q=[np.asarray(p,float) for p in q]
    if closed: q=clean(q)
    else:
        r=[q[0]]
        for p in q[1:]:
            if np.hypot(*(p-r[-1]))>.05: r.append(p)
        q=r
        ch=True
        while ch and len(q)>2:
            ch=False
            for i in range(1,len(q)-1):
                u=q[i]-q[i-1];v=q[i+1]-q[i]
                if abs(u[0]*v[1]-u[1]*v[0])<.004*np.hypot(*u)*np.hypot(*v) and u@v>0: q.pop(i); ch=True; break
    m=len(q); o=[]
    if m<2: return ''
    if closed and m<3: return ''
    if not closed: o.append(f'M{f(q[0][0])} {f(q[0][1])}')
    first=closed
    for i in (range(m) if closed else range(1,m-1)):
        a,b,c=q[i-1],q[i],q[(i+1)%m]; u=a-b;v=c-b; lu,lv=np.hypot(*u),np.hypot(*v)
        th=np.arccos(np.clip(u@v/lu/lv,-1,1)); 
        if th>np.pi-.01 or th<.02: o.append(('M' if first else 'L')+f'{f(b[0])} {f(b[1])}'); first=False; continue
        t=min((Rr if th>1.35 else .9)/math.tan(th/2),lu*.48,lv*.48); rr=t*math.tan(th/2); p=b+u/lu*t; e=b+v/lv*t; sw=1 if (-u[0]*v[1]+u[1]*v[0])>0 else 0
        o.append(('M' if first else 'L')+f'{f(p[0])} {f(p[1])}A{f(rr)} {f(rr)} 0 0 {sw} {f(e[0])} {f(e[1])}'); first=False
    o.append('Z' if closed else f'L{f(q[-1][0])} {f(q[-1][1])}'); return ''.join(o)
def geoms(g): return [p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.geom_type=='Polygon' and p.area>.5]
def poly(g,Rr=1.6): return ''.join(rpath(np.array(r.coords)[:-1],Rr,True) for p in geoms(g) for r in [p.exterior,*[i for i in p.interiors if shapely.Polygon(i).area>.5]])
def text(x,y,s,size,fam=FEN,w=500,fill=INK,anchor='start',extra=''):
    return f'<text x="{f(x)}" y="{f(y)}" font-family="{fam}" font-weight="{w}" font-size="{f(size)}" fill="{fill}"'+(f' text-anchor="{anchor}"' if anchor!='start' else '')+f' {extra}>{escape(s)}</text>'
pg=np.load(D+'page.npz') if False else None
from field import field
_X,_Y,tk,_Q,_G,_ok=field(2.,smooth=3.); _a,_b=tk(_X,_Y); fT=cKDTree(np.c_[_a.ravel(),_b.ravel()])
def fwd(lon,lat): x,y=km(lon,lat); return fwdk(x,y)
def fwdk(x,y): d,i=fT.query([float(x),float(y)]); return float(_X.ravel()[i]),float(_Y.ravel()[i]),d
# ---------------- city of each cell
import pyarrow.parquet as pq
from shapely import transform
adm=[]
for r in pq.read_table(D+'ov_division_area.parquet').to_pylist():
    if r['class']=='land' and r['country']=='CN' and r['subtype'] in('county','localadmin'):
        adm.append((r['subtype'],r['names']['primary'],dict(r['names']['common'] or []).get('en'),transform(shapely.from_wkb(r['geometry']),lambda a:np.column_stack(km(a[:,0],a[:,1])))))
TINT={'广州市':'#F1D6CB','佛山市':'#F3E2BF','东莞市':'#E4D8E8','深圳市':'#EFD2D8','惠州市':'#DDDCEC','中山市':'#F1D9CB','珠海市':'#E6DCEB','江门市':'#EFE0CC','肇庆市':'#EAD9CF','清远市':'#EFDCC2','HK':'#F4DDC0','MO':'#EFD2D8'}
def city(i):
    c=C[i-1]
    if c['k'][0]!='CN': return c['k'][0]
    if c['k'][1]=='county': return c['n']
    if c['k'][1]=='localadmin':
        q=next(g for s_,nm,en,g in adm if nm==c['n'] and s_=='localadmin').buffer(0); w=[(g.buffer(0).intersection(q).area,nm) for s_,nm,en,g in adm if s_=='county']; m=max(w)
        return m[1] if m[0]>.2*q.area or m[0]>40 else ('清远市' if c['y']>50 else '其他')
    p=shapely.Point(c['x'],c['y'])
    for s,nm,en,g in adm:
        if s=='county' and g.contains(p): return nm
    return '清远市' if c['y']>50 and c['x']<-20 else '其他'
cc={i:city(i) for i in bd['cell'] if i>0}
print({C[i-1]['n']:cc[i] for i in cc if C[i-1]['k'][1]=='localadmin'}); cities=defaultdict(list)
for i,g in bd['cell'].items(): cities[cc.get(i,'其他')].append(g)
cities={k:shapely.unary_union(v).buffer(.02) for k,v in cities.items()}
# ---------------- backdrop
A(f'<rect width="{PW}" height="{PH}" fill="{LAND}"/>')
A(f'<path d="{poly(bd["forest"],1.8)}" fill="{HILL}" fill-rule="evenodd"/>')
for k,g in cities.items():
    u=bd['urban'].intersection(g).buffer(-.4,join_style='mitre').buffer(.4,join_style='mitre')
    A(f'<path d="{poly(u,1.2)}" fill="{TINT.get(k,"#EFE0CC")}" fill-rule="evenodd"/>')
# neighbourhood borders
wt=bd['water'].buffer(-.32,join_style='mitre').buffer(.32,join_style='mitre'); ws=shapely.prepared.prep(wt.buffer(.25))
A('<path d="'+''.join(rpath(q,1.2) for q in bd['arc'] if len(q)>1 and not ws.contains(shapely.LineString(q)))+'" fill="none" stroke="@cell" stroke-width=".55" stroke-linejoin="round"/>')
# water with shoreline rings
wp=poly(wt,1.8); 
A(f'<clipPath id="w"><path d="{wp}" clip-rule="evenodd"/></clipPath><path d="{wp}" fill="{SEA}" fill-rule="evenodd"/>')
A(f'<g clip-path="url(#w)" fill="none" stroke-linejoin="round"><path d="{wp}" stroke="#B4D3DF" stroke-width="1.5"/>')
big=shapely.unary_union([p for p in geoms(wt) if p.area>900])
for d_,o_ in((3,.9),(6,.6),(9.5,.38),(13.5,.22)):
    b_=big.buffer(-d_,join_style='mitre'); A(f'<path d="{poly(b_,3)}" stroke="@wave" stroke-width=".4" opacity="{o_}"/>')
A('</g>')
# city borders
cb=[]
for k,g in cities.items():
    if k=='其他': continue
    cb.append(g.buffer(.3).simplify(.2))
bl=shapely.unary_union([g.boundary for g in cb]).difference(wt.buffer(.6))
A('<path d="'+''.join(rpath(np.array(q.coords),1) for q in (bl.geoms if hasattr(bl,'geoms') else [bl]) if q.geom_type=='LineString' and q.length>4)+'" fill="none" stroke="#B9A79A" stroke-width=".5" stroke-dasharray="2.6 .9 .5 .9"/>')
mark_big=len(out); A('')   # big names inserted later
# ---------------- network
W={'metro':2.5,'lrt':1.7,'apm':1.7,'tram':1.25,'ic':1.9,'hsr':1.5}
order={l:i for i,l in enumerate(L)}
SEQ=['tram','hsr','ic','lrt','apm','metro']
ST={'O':0,'U':1,'P':2}
def splitall():
    global P
    key={}; rep=list(range(len(P))); used={i for q in n['full'] for i in q}
    T_=cKDTree(P); 
    for i in range(len(P)):
        if i in used: rep[i]=min([j for j in T_.query_ball_point(P[i],.12) if j in used])
    E_=sorted({(min(u,v),max(u,v)) for q in n['full'] for u,v in zip(q,q[1:]) if rep[u]!=rep[v]})
    A_=P[[e[0] for e in E_]];B_=P[[e[1] for e in E_]];M_=np.hypot(*(B_-A_).T);U_=(B_-A_)/M_[:,None]; cut={}
    for a in range(len(E_)):
        d=U_[a];k=np.array([-d[1],d[0]]);t0_=(A_-A_[a])@d;t1_=(B_-A_[a])@d;of=(A_-A_[a])@k
        ov=np.minimum(M_[a],np.maximum(t0_,t1_))-np.maximum(0,np.minimum(t0_,t1_)); c=[]
        for b in np.where((np.abs(U_@k)<.02)&(np.abs(of)<.12)&(ov>1.))[0]:
            if b==a: continue
            c+=[(t,rep[i]) for t,i in((t0_[b],E_[b][0]),(t1_[b],E_[b][1])) if .3<t<M_[a]-.3]
        if c:
            z=[]
            for t,i in sorted(set(c)):
                if not z or t-z[-1][0]>.3: z.append((t,i))
            cut[E_[a]]=[i for t,i in z]
    Q=[]
    for q in n['full']:
        o=[q[0]]
        for u,v in zip(q,q[1:]):
            c=cut.get((min(u,v),max(u,v)),[]); 
            for i in (c if u<v else c[::-1]): Q.append(P[i]); o.append(len(P)+len(Q)-1); rep.append(i)
            o.append(v)
        yield_.append(o)
    if Q: P=np.r_[P,np.array(Q)]
    print('shared-corridor splits',len(Q)); return rep
yield_=[]; REP=splitall(); FULL=yield_
ek=lambda u,v:(min(REP[u],REP[v]),max(REP[u],REP[v]))
est={}  # edge->line->status
for p,q in zip(n['paths'],FULL):
    for u,v in zip(q,q[1:]):
        e=ek(u,v); d=est.setdefault(e,{}); d[p['line']]=min(d.get(p['line'],9),ST[p['status']])
def canon(d):
    n_=np.array([-d[1],d[0]]); 
    return n_ if (d[0]>1e-6 or (abs(d[0])<=1e-6 and d[1]>0)) else -n_
# merge same-colour same-system lines on an edge into one stroke? keep separate ids but identical colours collapse
off={}
for e,ls in est.items():
    d=P[e[1]]-P[e[0]]; m=np.hypot(*d); 
    if m<1e-6: d=np.array([1.,0]); m=1
    g={}
    for l in sorted(ls,key=lambda l:order[l]): g.setdefault((L[l]['col'],L[l]['sys']),[]).append(l)
    ks=list(g); w=[max(W[L[l]['cls']] for l in g[k]) for k in ks]; tot=sum(w)+.55*(len(w)-1); x=-tot/2
    for k,wi in zip(ks,w):
        for l in g[k]: off[e,l]=(x+wi/2)*canon(d/m)
        x+=wi+.55
nodeoff=defaultdict(dict)  # node->line->list of offsets
def offpath(p,q,upto=None):
    pt=[]; S=[]
    for u,v in zip(q,q[1:]):
        e=ek(u,v); d=P[v]-P[u]; m=np.hypot(*d)
        if m<.2 or REP[u]==REP[v]: continue
        S.append((u,v,d/m,off[e,p['line']],m))
    pt.append(P[S[0][0]]+S[0][3]); nodeoff[S[0][0]].setdefault(p['line'],[]).append(S[0][3])
    for a,b in zip(S,S[1:]):
        k=a[1]; c=a[2][0]*b[2][1]-a[2][1]*b[2][0]
        if abs(c)>.05:
            x=a[3]; y=b[3]; # solve k+a3+s*da = k+b3+t*db
            s=((y-x)[0]*b[2][1]-(y-x)[1]*b[2][0])/c; z=P[k]+x+np.clip(s,-6,6)*a[2]; pt.append(z); nodeoff[k].setdefault(p['line'],[]).append(z-P[k])
        else:
            if np.hypot(*(a[3]-b[3]))<.05: pt.append(P[k]+a[3])
            else:
                j=min(2.2,a[4]*.4,b[4]*.4); pt+= [P[k]+a[3]-0*j*a[2],P[k]+b[3]+j*b[2]]
            nodeoff[k].setdefault(p['line'],[]).append(a[3])
    pt.append(P[S[-1][1]]+S[-1][3]); nodeoff[S[-1][1]].setdefault(p['line'],[]).append(S[-1][3]); return pt
geo=[]
for p,q in zip(n['paths'],FULL): geo.append(offpath(p,q))
idx=sorted(range(len(geo)),key=lambda i:(SEQ.index(L[n['paths'][i]['line']]['cls']),-ST[n['paths'][i]['status']],order[n['paths'][i]['line']]))
def stroke(d,col,w,cls,st,cas=True):
    s=''
    if cas: s+=f'<path d="{d}" stroke="@case" stroke-linecap="{"butt" if cls=="hsr" or st==2 else "round"}" stroke-width="{f(w+.95)}" opacity=".92"/>'
    if cls=='hsr':
        if st==0: s+=f'<path d="{d}" stroke="{col}" stroke-width="{w}"/><path d="{d}" stroke="@hol" stroke-width="{f(w*.5)}" stroke-dasharray="3 3"/>'
        elif st==1: s+=f'<path d="{d}" stroke="#8C979F" stroke-width="{w}"/><path d="{d}" stroke="@hol" stroke-width="{f(w*.5)}" stroke-dasharray="1.2 1.2"/>'
        else: s+=f'<path d="{d}" stroke="#8C979F" stroke-width="{f(w*.7)}" stroke-dasharray="2 1.3"/>'
        return s
    if st==0: s+=f'<path d="{d}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
    elif st==1: s+=f'<path d="{d}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/><path d="{d}" stroke="@hol" stroke-width="{f(w*.42)}"/>'
    else: s+=f'<path d="{d}" stroke="{col}" stroke-width="{f(w*.72)}" stroke-dasharray="{f(w*.95)} {f(w*.5)}"/>'
    if cls=='ic' and st==0: s+=f'<path d="{d}" stroke="@hol" stroke-width=".32" opacity=".9"/>'
    return s
A('<g fill="none" stroke-linejoin="round" stroke-linecap="butt">')
occ_im=Image.new('L',(int(PW*2),int(PH*2)),0); od=ImageDraw.Draw(occ_im)
for i in idx:
    p=n['paths'][i]; l=L[p['line']]; w=W[l['cls']]; 
    if p['line']=='LR': w=1.6
    d=rpath(geo[i],3.4 if l['cls'] in('metro','ic','hsr') else 2.)
    A(stroke(d,l['col'],w,l['cls'],ST[p['status']]))
    od.line([(x*2,y*2) for x,y in geo[i]],fill=170 if l['cls']=='hsr' else 255,width=max(3,int(round((w+.7)*2))))
A('</g>')
# walking links
A('<g fill="none" stroke-linecap="round">')
for u,v in n['links']:
    a,b=P[u],P[v]; 
    A(f'<path d="M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}" stroke="{INK}" stroke-width="1.5"/><path d="M{f(a[0])} {f(a[1])}L{f(b[0])} {f(b[1])}" stroke="@hol" stroke-width=".7"/>'); od.line([(a[0]*2,a[1]*2),(b[0]*2,b[1]*2)],fill=255,width=4)
A('</g>')
SPC={'涌':'chong','滘':'jiao','塱':'lang','圳':'zhen'}
def py(z): return [SPC.get(c,q) for c,q in zip(z,lazy_pinyin(z))] if len(lazy_pinyin(z))==len(z) else lazy_pinyin(z)
CITY={'广州':'Guangzhou','深圳':'Shenzhen','东莞':'Dongguan','佛山':'Foshan','惠州':'Huizhou','珠海':'Zhuhai','中山':'Zhongshan'}
SUF=[('高新区','High-tech Zone'),('大学城','University Town'),('大道','Avenue'),('公园','Park'),('机场','Airport'),('广场','Square'),('中心','Center'),('客运站','Coach Terminal'),('医院','Hospital'),('学院','College'),('大学','University'),('路','Road')]
def cap1(l):
    o=''
    for q in l: o+=("'" if o and q[0] in 'aeo' else '')+q
    return o.capitalize()
def norm(z,e):
    MAN={'羅湖':'Lo Wu','文化中心':'Cultural Center','体育中心':'Sports Center' if 'zhong' in e.lower() else e,'季华六路':'Jihua 6th Road','德胜西路':'Desheng West Road','广州大道中':'Guangzhou Avenue Middle','中山八':'Zhongshanba','北滘西':'Beijiao West','东莞西':'Dongguan West','东莞滨海湾':'Dongguan Binhai Bay','葵涌':'Kuichong' if e=='Kuiyong' else e}
    if z in MAN: return MAN[z]
    if re.search('(East|West|South|North)$',e) and not re.search('[Dd]adao|gongyuan|jichang',e): return e
    raw=re.sub('[^a-z]','',e.lower().replace('ü','v')); full=''.join(lazy_pinyin(z)); 
    pinyinish=raw==full or re.sub('(east|west|south|north)$','',raw)==''.join(lazy_pinyin(z[:-1])) or 'dadao' in raw or 'gongyuan' in raw or 'jichang' in raw
    if not pinyinish or not re.match('^[\u4e00-\u9fff]+$',z): return e
    r=z; tail=[]; head=''
    if len(r)>3 and r[-1] in '东南西北': tail.insert(0,dict(zip('东南西北',('East','South','West','North')))[r[-1]]); r=r[:-1]
    for a_,b_ in SUF:
        if r.endswith(a_) and len(r)>len(a_)+(0 if a_!='路' else 1): tail.insert(0,b_); r=r[:-len(a_)]; break
    if r[:2] in CITY and len(r)>2: head=CITY[r[:2]]; r=r[2:]
    elif r in CITY: head=CITY[r]; r=''
    if not tail and not head: return cap1(py(z)) if any(c in SPC for c in z) else e
    if not head and tail and tail==[tail[-1]] and tail[0] in('East','South','West','North') : return ' '.join([cap1(py(r))]+tail) if any(c in SPC for c in r) or raw==full else e
    return ' '.join(x_ for x_ in [head,cap1(py(r)) if r else '']+tail if x_)
chg=[]
for a in N[:R]:
    if a['zh'] and a['en']:
        e=norm(a['zh'],a['en'])
        if e!=a['en']: chg.append(a['zh']+': '+a['en']+' > '+e); a['en']=e
json.dump([(a['zh'],a['en']) for a in N[:R]],open(D+'names_out.json','w'),ensure_ascii=False)
print(len(chg),'; '.join(chg))
# ---------------- stations
nl=defaultdict(dict)
for p in n['paths']:
    for i in p['nodes']: nl[i][p['line']]=min(nl[i].get(p['line'],9),ST[p['status']])
for l_,i_ in n.get('closed',[]):
    if i_ in nl and l_ in nl[i_]: nl[i_][l_]=max(nl[i_][l_],1)
def fam(l): return (L[l]['sys'],L[l]['badge'] or l) if L[l]['cls']!='hsr' else ('HSR','HSR')
nodes=[i for i in range(R) if i in nl and N[i]['src']!='exit']
rad={}; term=defaultdict(int)
for p in n['paths']: term[p['nodes'][0],p['line']]+=1; term[p['nodes'][-1],p['line']]+=1
sA=[];sB=[]
for i in nodes:
    ls=nl[i]; fs={fam(l) for l in ls}; st=min(ls.values()); k=len(fs); c0=P[i]
    if not nodeoff[i]: print('no geometry at',N[i]['zh'],nl[i]); nodeoff[i]={'x':[np.zeros(2)]}
    os_=[np.mean(v,axis=0) for l,v in nodeoff[i].items()]; O=np.array(os_); 
    sp=np.array([[a,b] for a in O for b in O]); dd=np.hypot(*(sp[:,0]-sp[:,1]).T); m=sp[dd.argmax()]
    c=c0+(m[0]+m[1])/2
    major=k>=2; ho=bool([l for l in ls if L[l]['cls']=='hsr']); small=all(L[l]['cls'] in('tram','lrt') for l in ls)
    col=L[min(ls,key=lambda l:(ls[l],order[l]))]['col']
    if major:
        r=1.75 if k==2 else 2.05 if k==3 else 2.4
        if small: r=1.3
        a,b=c0+m[0],c0+m[1]; ring=INK if st==0 else '#7C878F'
        dd_=f'M{f(a[0])} {f(a[1])}L{f(b[0]+.001)} {f(b[1])}'
        sB.append(f'<path d="{dd_}" stroke="@case" stroke-width="{f(2*r+.9)}"/><path d="{dd_}" stroke="{ring}" stroke-width="{f(2*r)}"/><path d="{dd_}" stroke="@hol" stroke-width="{f(2*r-1.15)}"/>')
        if ho or k>=4: sB.append(f'<circle cx="{f(c[0])}" cy="{f(c[1])}" r="{f(r*.32)}" fill="{ring}"/>')
        od.line([(a[0]*2,a[1]*2),(b[0]*2,b[1]*2)],fill=255,width=int(4*r+2)); od.ellipse([(c[0]-r-.3)*2,(c[1]-r-.3)*2,(c[0]+r+.3)*2,(c[1]+r+.3)*2],fill=255); rad[i]=(c,r+.25,abs(a-b)/2)
    else:
        l=min(ls,key=lambda l:(ls[l],order[l])); w=W[L[l]['cls']]; x,y=c
        if st==0:
            if L[l]['cls']=='metro': sA.append(f'<circle cx="{f(x)}" cy="{f(y)}" r=".78" fill="@dot"/>'); r=1.25
            elif L[l]['cls']=='tram': sA.append(f'<circle cx="{f(x)}" cy="{f(y)}" r=".72" fill="@dot" stroke="{col}" stroke-width=".42"/>'); r=.95
            elif L[l]['cls'] in('hsr','ic'): sA.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="1.25" fill="@hol" stroke="{col}" stroke-width=".6"/>'); r=1.55
            else: sA.append(f'<circle cx="{f(x)}" cy="{f(y)}" r=".62" fill="@dot"/>'); r=.9
        else:
            r=1.3 if w>1.5 else .95; cc_='#8C979F' if L[l]['cls']=='hsr' else col
            sA.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r-.2)}" fill="@dot" stroke="{cc_}" stroke-width=".5"/>')
        od.ellipse([(x-r)*2,(y-r)*2,(x+r)*2,(y+r)*2],fill=255); rad[i]=(c,r,np.zeros(2))
A('<g>'+''.join(sA)+'</g><g fill="none" stroke-linecap="round">'+''.join(sB)+'</g>')
# ---------------- panels reserved
PAN=dict(title=(18,18,212,122),index=(757,16,1173,131),legend=(18,749,206,825))
RES_=.5; occ=np.asarray(occ_im,dtype='f4')/255.
def reserve(b,v=3.): x0,y0,x1,y1=[int(q*2) for q in b]; occ[y0:y1,x0:x1]=np.maximum(occ[y0:y1,x0:x1],v)
for b in PAN.values(): reserve(b)
BH=3.5
def badge(x,y,l,h=BH,st=0,small=False):
    b=L[l]['badge']; fs=h*.78; w=max(h*1.25,LB.width(b,'BarlowSemiCondensed-Bold')*fs+h*.55); col=L[l]['col']
    r_,g_,b_=[int(col[j:j+2],16) for j in(1,3,5)]; tc=tone(col)
    return w,f'<rect x="{f(x-w/2)}" y="{f(y-h/2)}" width="{f(w)}" height="{f(h)}" rx="{f(h*.28)}" fill="{col}" stroke="@case" stroke-width=".4"/>'+text(x,y+fs*.36,b,fs,FEN,700,tc,'middle')
# mid-line badges occupy the raster first
mid=[]
for p,q in zip(n['paths'],FULL):
    l=p['line']; run=60.
    if not L[l]['badge'] or L[l]['cls']=='tram': continue
    for u,v in zip(q,q[1:]):
        e=ek(u,v); d=P[v]-P[u]; m=np.hypot(*d); run+=m; w,_=badge(0,0,l,2.9)
        need=(w if abs(d[0])>abs(d[1])*1.1 else 2.9 if abs(d[1])>abs(d[0])*1.1 else w)+5
        if run>115 and m>need and len(est[e])==1:
            z=(P[u]+P[v])/2; b_=(z[0]-w/2-.4,z[1]-1.8,z[0]+w/2+.4,z[1]+1.8); s=occ[int(b_[1]*2):int(b_[3]*2),int(b_[0]*2):int(b_[2]*2)]
            tot=(s>0).sum()*.25; exp=(3.4*(w if abs(d[0])>abs(d[1])*1.1 else 3.6 if abs(d[1])>abs(d[0])*1.1 else 5.6)); 
            if tot>exp*1.12 or min(np.hypot(*(c_-z)) for c_,_,_ in rad.values())<5.2: continue
            if any(abs(z[0]-y[0])<11 and abs(z[1]-y[1])<6 for y,_ in mid): continue
            mid.append((z,l)); reserve(b_,2.); run=0
A('<g>'+''.join(badge(z[0],z[1],l,2.9)[1] for z,l in mid)+'</g>'); print('mid badges',len(mid))
# ---------------- label items
items=[];meta=[];lead=[]
NI=list(rad); NC=np.array([rad[i][0] for i in NI]); nT=cKDTree(NC)
def cap(z): return z
def cands(c,r,ext,zh,en,zs,es,zf,ef,wraps_,near=.55,only=None):
    o=[]; x,y=c; ex,ey=ext
    for wi,ln in enumerate(wraps_):
        wz=LB.width(zh,zf)*zs; we=max([LB.width(t,ef)*es for t in ln] or [0]); w=max(wz,we); h=zs*1.0+len(ln)*es*1.04
        g=near
        for (dx,dy,cost) in ((1,0,0),(-1,0,.4),(0,-1,1.6),(0,1,1.6),(1,-1,.7),(1,1,.7),(-1,-1,1.1),(-1,1,1.1),(1,-.5,.35),(1,.5,.35),(-1,-.5,.7),(-1,.5,.7),(.45,-1,1.7),(.45,1,1.7),(-.45,-1,1.7),(-.45,1,1.7)):
            for far in (0,1.3,3.,5.,7.5):
                rr=r+g+far
                if abs(dx)==1 and abs(dy)==1: X=x+dx*(r*.72+ex+g*.6+far*.75); Y=y+dy*(r*.72+ey+g*.4+far*.75)
                elif abs(dx)==1: X=x+dx*(rr+ex); Y=y
                else: X=x+dx*w; Y=y+dy*(rr+ey)
                if dx==1: x0=X; an='start'
                elif dx==-1: x0=X-w; an='end'
                elif dx==0: x0=X-w/2; an='middle'
                else: x0=x+dx*w-w/2; an='middle'
                if dy==1: y0=Y
                elif dy==-1: y0=Y-h
                elif dy==0: y0=Y-h/2
                else: y0=Y-h/2+dy*h*.75
                o.append((x0,y0,x0+w,y0+h,cost+far*1.9+wi*.55+(0 if only is None or any(dx==a_ and dy==b_ and (c_[0]<=far<=c_[1] if isinstance(c_,tuple) else far<=c_) for a_,b_,c_ in only) else 150),(ln,an)))
    return o
# hand-set label sides: station -> [(dx,dy,max distance)]
NOB={('落馬洲','EAL'),('广州北','GDE'),('广州北','GFW'),('佛山西','GDE'),('佛山西','GFW'),('花園道','PEAK')}   # termini without an end badge (a badge on the line is close by)
WRAP={309}   # English name on two lines
SCALE={309:.76,244:.76,165:.86}   # labels that only fit smaller
SIDE={5:[(-1,0,7.5),(-1,-.5,7.5),(-1,.5,7.5)],521:[(-1,-1,1.3),(-1,-.5,1.3),(-1,-1,3.)],495:[(1,1,1.3),(1,.5,1.3),(1,1,3.)],665:[(-1,1,1.3),(-.45,1,1.3),(0,1,1.3)],627:[(-1,-1,1.3),(-1,-.5,1.3),(-1,-1,3.)],746:[(1,-1,3.),(1,-1,5.),(1,-1,1.3)],745:[(1,0,0),(1,-.5,0),(1,-1,0)],747:[(1,-.5,0),(1,0,0),(1,-1,0)],13:[(0,-1,5.),(-.45,-1,5.)],309:[(1,0,0),(1,.5,0)],1211:[(1,0,0),(1,.5,0),(1,.5,1.3)],1384:[(-1,0,7.5),(-1,-.5,7.5),(-1,.5,7.5)],1392:[(0,1,1.3),(.45,1,1.3),(-.45,1,1.3)],244:[(0,1,0)],165:[(-1,1,3.),(-1,.5,3.),(-1,1,1.3),(-1,.5,1.3)],312:[(1,0,0),(1,.5,0),(1,-.5,0)],51:[(1,1,(3.,5.))],314:[(0,1,1.3),(.45,1,1.3),(-.45,1,1.3)],310:[(-1,0,0),(-1,.5,0),(-1,-.5,0)],311:[(1,0,0),(1,.5,0),(1,-.5,0)],175:[(0,1,0),(-.45,1,0),(0,1,1.3),(-1,1,1.3)],6:[(1,1,0),(1,.5,0),(1,1,1.3)]}
BFIX={('岗厦北','SZ14'):(847.6,611.4),('万胜围', 'GZ8'):(523.9, 304.0),('上沙', 'SZ22'):(804.1, 623.3),('福田口岸', 'SZ4'):(853.7, 649.3),('松岗', 'SZ12'):(671.4, 411.2),('松岗', 'SZ6'):(672.8, 415.6),('山頂','PEAK'):(833.0,771.),('万胜围','THZ1'):(528.2,304.),('石牌桥','GZ10'):(452.1,267.2),('广州塔','THZ1'):(422.9,307.8),('广州塔','APM'):(422.3,312.1),('皇岗口岸','NOL'):(861.2,625.),('科学馆','SZ6'):(893.4,615.2),('香港','TCL'):(853.9,757.7),('香港','AEL'):(867.6,757.7)}   # end badges at a fixed place (page mm)
def clean_en(e): return e.replace('Railway Station','Rwy Stn').strip()
for i in nodes:
    a=N[i]; zh=a['zh']; en=clean_en(a['en'] or cap1(py(zh)))
    c,r,ext=rad[i]; k=len({fam(l) for l in nl[i]}); st=min(nl[i].values()); small=all(L[l]['cls'] in('tram','lrt') or l=='LR' for l in nl[i])
    zs,es,zf,ef=(3.1,2.15,'zhB','BarlowSemiCondensed-SemiBold') if k>=3 else (2.8,1.95,'zhB','BarlowSemiCondensed-SemiBold') if k==2 else (2.5,1.75,'zh','BarlowSemiCondensed-Medium')
    if small: zs,es=min(zs,2.15),min(es,1.5)
    alts=[]
    for z,e in a['alt']:
        if zh in z or z in zh: continue
        alts.append(z)
    if alts and k>=2: zh=zh+'（'+'/'.join(alts)+'）'
    cs=[]
    for sc,cx_ in((1,0),(.86,2.6),(.76,6.)) if i not in SCALE else((SCALE[i],0),): cs+=[(*c_[:4],c_[4]+cx_,(*c_[5],zh,sc)) for c_ in cands(c,r,ext,zh,en,zs*sc,es*sc,zf,ef,LB.wraps(en)[1 if i in WRAP else 0:],only=SIDE.get(i))]
    if alts and k>=2:
        z0=a['zh']; cs+=[(*c_[:4],c_[4]+3.5,(*c_[5],z0,1)) for c_ in cands(c,r,ext,z0,en,zs,es,zf,ef,LB.wraps(en))]
    J=[j for j in nT.query_ball_point(c,26) if NI[j]!=i]
    if J:
        Bx=np.array([c_[:4] for c_ in cs]); Q_=NC[J]; 
        def rd(q): return np.hypot(np.maximum(np.maximum(Bx[:,None,0]-q[None,:,0],q[None,:,0]-Bx[:,None,2]),0),np.maximum(np.maximum(Bx[:,None,1]-q[None,:,1],q[None,:,1]-Bx[:,None,3]),0))
        oth=(rd(Q_)-np.array([rad[NI[j]][1] for j in J])[None]).min(1); own=rd(np.array([c-ext,c,c+ext])).min(1)-r
        pen=np.where(oth<own-.2,13.,np.where(oth<own+.7,5.,0)); cs=[(*c_[:4],c_[4]+p_,c_[5]) for c_,p_ in zip(cs,pen)]
    if J:
        Bx=np.array([c_[:4] for c_ in cs]); en_=np.array([c-ext,c,c+ext]); tq=np.clip(en_[:,None,:],Bx[None,:,:2],Bx[None,:,2:]); dq=np.hypot(*(tq-en_[:,None]).transpose(2,0,1)); kk=dq.argmin(0); a0=en_[kk]; b0=tq[kk,np.arange(len(cs))]; vv=b0-a0; L2=np.maximum((vv**2).sum(1),1e-9)
        far_=dq.min(0)-r>2.4; tt=np.clip(((Q_[None]-a0[:,None])*vv[:,None]).sum(2)/L2[:,None],0,1); ds=np.hypot(*(a0[:,None]+tt[...,None]*vv[:,None]-Q_[None]).transpose(2,0,1))-np.array([rad[NI[j]][1] for j in J])[None]
        ts_=np.linspace(.0,1,24)[None,:,None]; pp_=a0[:,None]+ts_*vv[:,None]; oi=occ[np.clip((pp_[...,1]*2).astype(int),0,occ.shape[0]-1),np.clip((pp_[...,0]*2).astype(int),0,occ.shape[1]-1)]
        ink=np.maximum((oi>0).mean(1)*np.sqrt(L2)-r-2.2,0)*1.6+((oi>1.5).any(1))*8     # leader over lines / badges
        cs=[(*c_[:4],c_[4]+((14 if m_<.5 else 0)+k_ if fz else 0),c_[5]) for c_,fz,m_,k_ in zip(cs,far_,ds.min(1),ink)]
        lead.append((a0,b0,far_))
    else: lead.append((np.zeros((len(cs),2)),np.zeros((len(cs),2)),np.zeros(len(cs),bool)))
    items.append(cs); meta.append(('st',i,zh,zs,es,st,k,ext))
# terminus badges
seen=set(); tb=0
for p,q in zip(n['paths'],FULL):
    l=p['line']
    if not L[l]['badge']: continue
    for a_,b_ in((0,1),(-1,-2)):
        i=q[a_]
        if i not in rad or term[i,l]!=1 or (i,L[l]['badge']) in seen or (N[i]['zh'],l) in NOB: continue
        if sum(1 for e in est if i in e and l in est[e])>1: continue
        seen.add((i,L[l]['badge'])); d=P[i]-P[q[b_]]; d=d/max(np.hypot(*d),1e-6); w,_=badge(0,0,l); o=[]; c,r,ext=rad[i]
        for k in range(16):
            for far in(0,.8,1.8,3,4.5,6.5,9):
                t_=k*math.pi/8; v=np.array([math.cos(t_),math.sin(t_)]); hw=w/2;hh=BH/2; z=c+ext*np.sign(v)*(np.abs(v)>.3)+v*(r+.6+far+1/max(abs(v[0])/hw,abs(v[1])/hh)*(1 if k%4==0 else .85)); o.append((z[0]-hw,z[1]-hh,z[0]+hw,z[1]+hh,(1-v@d)*2.2+far*1.7-1,z))
        if (N[i]['zh'],l) in BFIX: z=np.array(BFIX[N[i]['zh'],l]); o=[(z[0]-w/2,z[1]-BH/2,z[0]+w/2,z[1]+BH/2,-1.,z)]
        items.append(o); meta.append(('bd',l)); tb+=1; lead.append((np.zeros((len(o),2)),np.zeros((len(o),2)),np.zeros(len(o),bool)))
print('labels',len(items),'cands',sum(map(len,items)),'badges',tb,time.time()-t0)
# keep earlier placements where they still fit (stable between runs and between editions)
PINF=D+'label_pins.json'; PIN=json.load(open(PINF)) if os.path.exists(PINF) else {}
key=lambda m: m[1] if m[0]=='bd' else f's{m[1]}'
for j,(it,m) in enumerate(zip(items,meta)):
    pb=PIN.get(key(m),[])
    if pb: items[j]=[(*c_[:4],c_[4]-(4. if any(max(abs(c_[k]-b[k]) for k in range(4))<.06 for b in pb) else 0),c_[5]) for c_ in it]
pay,cost,ov,B=LB.solve(items,occ,RES_,n_it=int(float(sys.argv[1])) if len(sys.argv)>1 else 12_000_000,LD=[np.concatenate([q[k] for q in lead]) for k in range(3)])
print('label overlaps',ov,'cost>15:',(cost>15).sum(),'cost>8',(cost>8).sum(),time.time()-t0)
bad=[(meta[j][2],round(float(cost[j]),1)) for j in np.argsort(-cost)[:25] if meta[j][0]=='st']; print(bad)
if not OPEN:
    PIN={}
    for m,b in zip(meta,B): PIN.setdefault(key(m),[]).append([round(float(v),3) for v in b[:4]])
    json.dump(PIN,open(PINF,'w'))
drop=set(); pair=[]
for a_ in range(len(B)):
    h_=np.where((B[:,0]<B[a_,2]-.1)&(B[:,2]>B[a_,0]+.1)&(B[:,1]<B[a_,3]-.1)&(B[:,3]>B[a_,1]+.1))[0]
    for b_ in h_:
        if b_>a_: pair.append((meta[a_],meta[b_])); 
        if b_!=a_ and meta[a_][0]=='bd' and b_ not in drop and sum(l_==meta[a_][1] for _,l_ in mid)+sum(m_==meta[a_] for m_ in meta)>1: drop.add(a_)
print('overlapping',[(a_[1] if a_[0]=='bd' else a_[2],b_[1] if b_[0]=='bd' else b_[2]) for a_,b_ in pair],'dropped badges',[meta[a_][1] for a_ in drop])
sl=[];sb=[];ld=[];LSEG=[]
for j,(m,pl) in enumerate(zip(meta,pay)):
    x0,y0,x1,y1=B[j]
    if j in drop: continue
    if m[0]=='bd': sb.append(badge(pl[0],pl[1],m[1])[1]); continue
    _,i,zh,zs,es,st,k,ext=m; ln,an,zh,sc=pl; zs*=sc; es*=sc; X={'start':x0,'end':x1,'middle':(x0+x1)/2}[an]; col=INK if st==0 else '#6A747C'; fw=700 if k>=2 else 500
    lang='zh-HK' if (nl[i] and all(L[l]['sys'] in('HK','MO') for l in nl[i])) else 'zh-CN'; ff="'Noto Sans CJK HK'" if lang=='zh-HK' else FZH
    s=text(X,y0+zs*.88,zh,zs,ff,fw,col,an)
    for t,e in enumerate(ln): s+=text(X,y0+zs*1.0+es*(.80+1.04*t),e,es,FEN,600 if k>=2 else 500,col if k>=2 else ('#4A555E' if st==0 else '#7C858C'),an)
    sl.append(s)
    c,r,ext=rad[i]; e_=max((c-ext,c,c+ext),key=lambda q:-np.hypot(max(x0-q[0],q[0]-x1,0),max(y0-q[1],q[1]-y1,0))); t=np.array([np.clip(e_[0],x0,x1),np.clip(e_[1],y0,y1)]); dl_=np.hypot(*(t-e_))-r
    if dl_>2.4:
        v=(t-e_)/np.hypot(*(t-e_)); a_=e_+v*(r+.1); b_=t-v*.25; LSEG.append((a_,b_)); ld.append(f'<path d="M{f(a_[0])} {f(a_[1])}L{f(b_[0])} {f(b_[1])}"/>')
LAB=f'<g stroke="@halo" stroke-width=".75">{"".join(ld)}</g><g stroke="{INK}" stroke-width=".28">{"".join(ld)}</g>'+'<g stroke="@halo" stroke-opacity=".85" stroke-width=".7" stroke-linejoin="round" paint-order="stroke">'+''.join(sl)+'</g><g>'+''.join(sb)+'</g>'
# ---------------- exits
DEST={'JGH':'北京 Beijing','GGH':'贵阳 · 南宁 Guiyang · Nanning','GZJ':'湛江 Zhanjiang','JZH':'湛江 Zhanjiang','XSH':'汕头 · 厦门 Shantou · Xiamen','GSH':'赣州 · 南昌 Ganzhou · Nanchang','GST':'汕尾 · 汕头 Shanwei · Shantou'}
ex=[]
occ2=occ.copy()
for b in B: x0,y0,x1,y1=[int(q*2) for q in b]; occ2[max(y0,0):y1+1,max(x0,0):x1+1]=np.maximum(occ2[max(y0,0):y1+1,max(x0,0):x1+1],1)
for (t_,e2_) in LSEG:
    for z in np.linspace(0,1,40): q=t_+(e2_-t_)*z; occ2[int(q[1]*2-.6):int(q[1]*2+1.6),int(q[0]*2-.6):int(q[0]*2+1.6)]=1
def intg(o): I=np.zeros((o.shape[0]+1,o.shape[1]+1)); I[1:,1:]=o.cumsum(0).cumsum(1); return I
for p,q in zip(n['paths'],FULL):
    if 'exit' not in p: continue
    a=P[q[-1]];d=a-P[q[-2]]; d=d/np.hypot(*d); m=np.array([-d[1],d[0]]); t_=a+d*2.6
    ex.append(f'<path d="M{f(t_[0])} {f(t_[1])}L{f((a+m*1.9)[0])} {f((a+m*1.9)[1])}L{f((a-m*1.9)[0])} {f((a-m*1.9)[1])}Z" fill="#3C4650"/>')
    zt,et=DEST[p['line']].split(' ',1) if '·' not in DEST[p['line']] else re.match(r'([^A-Z]+) (.+)',DEST[p['line']]).groups()
    w=max(LB.width(zt,'zh')*2.5,LB.width(et,'BarlowSemiCondensed-Medium')*1.8); best=None
    I=intg(occ2)
    for k in range(16):
        an_=k*math.pi/8; 
        for rr in(4,6,8,11):
            cx=t_[0]+math.cos(an_)*(rr+w/2*abs(math.cos(an_)));cy=t_[1]+math.sin(an_)*rr; bx=[cx-w/2,cy-2.6,cx+w/2,cy+2.4]
            if bx[0]<9 or bx[2]>PW-9 or bx[1]<9 or bx[3]>PH-9: continue
            j=[int(v*2) for v in bx]; s=I[j[3],j[2]]-I[j[1],j[2]]-I[j[3],j[0]]+I[j[1],j[0]]+rr*.8
            if best is None or s<best[0]: best=(s,cx,cy,j)
    _,cx,cy,j=best; occ2[j[1]:j[3],j[0]:j[2]]=1
    ex.append(text(cx,cy-.2,zt,2.5,FZH,500,'#3C4650','middle')+text(cx,cy+1.9,et,1.8,FEN,500,'#3C4650','middle','font-style="italic"'))
# ---------------- place names
I=intg(occ2)
occ_place=occ2.astype(np.float32); cellid=bd['id']
for b in PAN.values(): occ_place[int(b[1]*2)-3:int(b[3]*2)+4,int(b[0]*2)-3:int(b[2]*2)+4]=60   # no name under a panel edge
def best_in(mask_fn,x0,y0,x1,y1,w,h,cx,cy,maxf=.05,step=1.):
    """best free spot for a w*h box centred within the bbox"""
    I=IP[0]; xs=np.arange(max(x0+w/2,9+w/2),min(x1-w/2,PW-9-w/2)+.01,step); ys=np.arange(max(y0+h/2,9+h/2),min(y1-h/2,PH-9-h/2)+.01,step)
    if len(xs)==0 or len(ys)==0: return None
    X,Y=np.meshgrid(xs,ys); X=X.ravel();Y=Y.ravel()
    a=((X-w/2)*2).astype(int);b=((X+w/2)*2).astype(int);c=((Y-h/2)*2).astype(int);d=((Y+h/2)*2).astype(int)
    s=(I[d,b]-I[c,b]-I[d,a]+I[c,a])/((b-a)*(d-c)); ok=mask_fn(X,Y,w,h)
    k=s*60+np.hypot(X-cx,Y-cy)*.08+(~ok)*1e3; j=k.argmin()
    return None if (not ok[j]) or s[j]>maxf else (X[j],Y[j])
IP=[I]
def put(x,y,w,h):
    occ_place[int((y-h/2)*2):int((y+h/2)*2)+1,int((x-w/2)*2):int((x+w/2)*2)+1]=1.
pl=[];cnt=Counter(); used=[]
FIXEN={'坪地':'Pingdi','霞涌':'Xiachong','长岭':'Changling','勒流':'Leliu','石湾镇':'Shiwan','银盏林场':'Yinzhan Forest Farm'}
def en_of(z,e):
    for k_ in FIXEN:
        if z.startswith(k_): return FIXEN[k_]
    if e: return re.sub(r' (Subdistrict|Sub-[Dd]istrict|Town|Township|Residential District|Street)$','',e)
    return cap1(py(z))
def flush(): IP[0]=intg(occ_place)
def place(zh,en,x0,y0,x1,y1,cx,cy,mask_fn,sz,col,ff=FZH,it=False,maxf=.05):
    for fz,fe in((sz,sz*.7),(sz*.88,sz*.62),(sz*.88,0)):
        w=max(LB.width(zh,'zh')*fz,LB.width(en,'BarlowSemiCondensed-Medium')*fe)+.6; h=fz*1.0+fe*1.0+.4
        r=best_in(mask_fn,x0,y0,x1,y1,w,h,cx,cy,maxf)
        if r:
            x,y=r; s=text(x,y-h/2+.2+fz*.88,zh,fz,ff,400,col,'middle'); 
            if fe: s+=text(x,y+h/2-.2-fe*.2,en,fe,FEN,500,col,'middle','font-style="italic"' if it else '')
            pl.append(s); put(x,y,w,h); return True
    return False
Hc,Wc=cellid.shape
def incell(i):
    def m(X,Y,w,h):
        o=np.ones(len(X),bool)
        for dx,dy in((0,0),(-.42,0),(.42,0),(0,-.4),(0,.4)):
            o&=cellid[((Y+dy*h)*2).astype(int).clip(0,Hc-1),((X+dx*w)*2).astype(int).clip(0,Wc-1)]==i
        return o
    return m
_wt=shapely.prepared.prep(wt.buffer(1.2))
anyland=lambda X,Y,w,h: cellid[(Y*2).astype(int).clip(0,Hc-1),(X*2).astype(int).clip(0,Wc-1)]!=0
OCC_WATER=lambda X,Y,w,h: np.array([_wt.contains(shapely.box(x-w*.46,y-h*.45,x+w*.46,y+h*.45)) for x,y in zip(X,Y)])
# water & hills & airports first
WN=[('珠江口','Pearl River Estuary',113.72,22.45,6),('伶仃洋','Lingding Yang',113.75,22.28,5),('狮子洋','Shizi Yang',113.55,22.93,2.8),('南海','South China Sea',114.1,22.02,9),('大亚湾','Daya Bay',114.68,22.62,5),('大鹏湾','Mirs Bay',114.42,22.54,3.2),('深圳湾','Shenzhen Bay',113.98,22.47,2.8),('维多利亚港','Victoria Harbour',114.17,22.29,2.4),('珠江','Pearl River',113.36,23.10,2.6),('西江','Xi River',112.95,22.75,2.6),('北江','Bei River',112.98,23.2,2.6),('东江','Dong River',114.2,23.12,2.6),('磨刀门','Modaomen',113.42,22.12,2.6),('红海湾','Honghai Bay',115.0,22.65,3),('牛尾海','Port Shelter',114.3,22.34,2.4)]
for z,e,lo,la,sz in WN:
    x,y,_=fwd(lo,la); x,y={'西江':(66,440),'珠江':(382.5,366.8)}.get(z,(x,y)); q=max(20,sz*6); w=max(LB.width(z,'zh')*sz*1.25,LB.width(e,'BarlowSemiCondensed-Medium')*sz*.62*1.1)
    for sc_,mf in((1,.04),(.8,.05),(.8,.12),(.65,.15)):
        r=best_in(OCC_WATER,x-q-w/2,y-q,x+q+w/2,y+q,w*sc_,sz*1.8*sc_,x,y,mf)
        if r: w*=sc_; sz*=sc_; break
    if not r: cnt['water skip '+z]+=1; continue
    X,Y=r; put(X,Y,w,sz*1.8); pl.append(text(X,Y+sz*.05,z,sz,FZH,400,'#5E93A8','middle',f'letter-spacing="{f(sz*.2)}"')+text(X,Y+sz*.75,e,sz*.62,FEN,500,'#6FA1B4','middle','font-style="italic" letter-spacing=".1"')); flush()
HN=[('白云山','Baiyun Shan',113.297,23.185),('帽峰山','Maofeng Shan',113.46,23.30),('罗浮山','Luofu Shan',114.03,23.28),('南昆山','Nankun Shan',113.86,23.63),('梧桐山','Wutong Shan',114.2,22.58),('大帽山','Tai Mo Shan',114.124,22.411),('鳳凰山','Lantau Peak',113.92,22.25),('西樵山','Xiqiao Shan',112.97,22.93),('鼎湖山','Dinghu Shan',112.54,23.18),('圭峰山','Guifeng Shan',113.01,22.55),('阳台山','Yangtai Shan',113.96,22.655),('大岭山','Daling Shan',113.79,22.86),('银瓶山','Yinping Shan',114.22,22.90),('莲花山','Lianhua Shan',113.5,22.98),('五桂山','Wugui Shan',113.44,22.43),('凤凰山','Phoenix Hill',113.55,22.32),('马峦山','Maluan Shan',114.31,22.64),('七娘山','Qiniang Shan',114.55,22.53),('獅子山','Lion Rock',114.185,22.352),('馬鞍山','Ma On Shan',114.25,22.407),('古兜山','Gudou Shan',112.93,22.24),('火炉山','Huolu Shan',113.39,23.19),('皂幕山','Zaomu Shan',112.72,22.70),('石门国家森林公园','Shimen Forest Park',113.8,23.63),('白水寨','Baishuizhai',113.77,23.55)]
for z,e,lo,la in HN:
    x,y,dk=fwd(lo,la); y+=14*(z=='南昆山'); w=max(LB.width(z,'zh')*2.3,LB.width(e,'BarlowSemiCondensed-Medium')*1.65)+.4; h=6.8
    r=best_in(anyland,x-14-w/2,y-13,x+14+w/2,y+13,w,h,x,y,.03)
    if not r or dk>4: cnt['hill skip']+=1; continue
    X,Y=r; put(X,Y,w,h); pl.append(f'<path d="M{f(X-2)} {f(Y-1.2)}L{f(X-.4)} {f(Y-3.4)}L{f(X+.4)} {f(Y-2.5)}L{f(X+.9)} {f(Y-3)}L{f(X+2.2)} {f(Y-1.2)}Z" fill="#8FAE86"/>'+text(X,Y+1.1,z,2.3,"'Noto Sans CJK HK'" if la<22.45 and lo>113.8 else FZH,500,'#5F7F58','middle')+text(X,Y+2.9,e,1.65,FEN,500,'#6F8E68','middle','font-style="italic"')); flush()
AP=[('广州白云国际机场','Guangzhou Baiyun Int\'l',113.30,23.39),('深圳宝安国际机场','Shenzhen Bao\'an Int\'l',113.81,22.64),('香港國際機場','Hong Kong Int\'l',113.915,22.308),('澳門國際機場','Macau Int\'l',113.59,22.15),('珠海金湾机场','Zhuhai Jinwan',113.376,22.006),('惠州平潭机场','Huizhou Pingtan',114.60,23.05)]
PLANE='M0-2.2C.35-2.2.45-1.7.45-1.3V-.55L2.2.55V1.05L.45.5V1.45L1 1.9V2.25L0 1.95L-1 2.25V1.9L-.45 1.45V.5L-2.2 1.05V.55L-.45-.55V-1.3C-.45-1.7-.35-2.2 0-2.2Z'
for z,e,lo,la in AP:
    x,y,dk=fwd(lo,la); w=max(LB.width(z,'zh')*2.4,LB.width(e,'BarlowSemiCondensed-Medium')*1.7)+.5; h=9.6
    r=best_in(lambda X,Y,w,h:np.ones(len(X),bool),x-40-w/2,y-34,x+40+w/2,y+34,w,h,x,y,.1)
    if not r: cnt['airport skip '+z]+=1; continue
    X,Y=r; put(X,Y,w,h); pl.append(f'<circle cx="{f(X)}" cy="{f(Y-2.2)}" r="2.5" fill="#4C6A86"/><path transform="translate({f(X)} {f(Y-2.2)}) scale(.82)" d="{PLANE}" fill="@hol"/>'+text(X,Y+2.6,z,2.4,"'Noto Sans CJK HK'" if '國' in z else FZH,500,'#4C6A86','middle')+text(X,Y+4.5,e,1.7,FEN,500,'#4C6A86','middle')); flush()
# ---------------- big city & district names (under the network)
bigs=[]
CN={'广州市':('广州','GUANGZHOU'),'佛山市':('佛山','FOSHAN'),'东莞市':('东莞','DONGGUAN'),'深圳市':('深圳','SHENZHEN'),'惠州市':('惠州','HUIZHOU'),'中山市':('中山','ZHONGSHAN'),'珠海市':('珠海','ZHUHAI'),'江门市':('江门','JIANGMEN'),'肇庆市':('肇庆','ZHAOQING'),'清远市':('清远','QINGYUAN'),'HK':('香港','HONG KONG'),'MO':('澳門','MACAO')}
Ib=[intg(occ2)]
def free(x0,y0,x1,y1,w,h,poly_,cx,cy,k=1.):
    xs=np.arange(max(x0,10+w/2),min(x1,PW-10-w/2)+.01,1.5);ys=np.arange(max(y0,10+h/2),min(y1,PH-10-h/2)+.01,1.5)
    if not len(xs) or not len(ys): return None
    X,Y=np.meshgrid(xs,ys);X=X.ravel();Y=Y.ravel(); I=Ib[0]; a=((X-w/2)*2).astype(int);b=((X+w/2)*2).astype(int);c=((Y-h/2)*2).astype(int);d=((Y+h/2)*2).astype(int)
    s=(I[d,b]-I[c,b]-I[d,a]+I[c,a])/((b-a)*(d-c)); ins=shapely.contains_xy(poly_,X,Y)&shapely.contains_xy(poly_,X-w*.4,Y)&shapely.contains_xy(poly_,X+w*.4,Y)
    pn=np.zeros(len(X),bool)
    for p0,p1,p2,p3 in PAN.values(): pn|=(X+w/2>p0-1)&(X-w/2<p2+1)&(Y+h/2>p1-1)&(Y-h/2<p3+1)
    v=s*7+np.hypot(X-cx,Y-cy)*.012*k+(~ins)*3+pn*50; j=v.argmin(); SHARE[0]=s[j]; return None if pn[j] else (X[j],Y[j])
SHARE=[0]; occ_b=occ2.copy()
def bput(x,y,w,h): occ_b[int((y-h/2)*2):int((y+h/2)*2),int((x-w/2)*2):int((x+w/2)*2)]+=1.2; Ib[0]=intg(occ_b)
for k,(z,e) in CN.items():
    if k not in cities: continue
    g=cities[k]; b=g.bounds; q=max(geoms(g),key=lambda p:p.area); cp=q.centroid; sz=17 if k in('广州市','深圳市','HK','佛山市','东莞市') else 7 if k=='MO' else 12
    w=sz*2.35;h=sz*1.5; r=free(*b,w,h,g,cp.x,cp.y)
    if not r: print('no city',k); continue
    x,y=r; bput(x,y,w,h); bigs.append(text(x+sz*.1,y+sz*.2,z,sz,"'Noto Sans CJK HK'" if k in('HK','MO') else FZH,900,'#8E7866','middle',f'opacity=".34" letter-spacing="{f(sz*.2)}"')+text(x+sz*.06,y+sz*.62,e,sz*.32,FEN,700,'#8E7866','middle',f'opacity=".5" letter-spacing="{f(sz*.075)}"'))
kc=np.c_[_a.ravel(),_b.ravel()]
dn=0
dl=[(nm,en,g) for s,nm,en,g in adm if s=='localadmin' and nm!='香洲区']
for i,c in enumerate(C):
    if c['k'][0]=='HK' and i+1 in bd['cell']: m_=re.match(r'^(\S+) (.*)$',c['n']); dl.append((m_[1],m_[2],bd['cell'][i+1]))
for nm,en,g in dl:
    if nm.endswith('區'): poly_=g; hk=True
    else:
        hk=False; ins=shapely.contains_xy(g,kc[:,0],kc[:,1]); 
        if ins.sum()<150: continue
        q=np.c_[_X.ravel(),_Y.ravel()][ins]; poly_=shapely.union_all(shapely.box(q[:,0]-1.05,q[:,1]-1.05,q[:,0]+1.05,q[:,1]+1.05))
    if poly_.area<500: continue
    b=poly_.bounds; q=max(geoms(poly_),key=lambda p:p.area); cp=q.centroid; sz=float(np.clip(poly_.area**.5*.055,4.2,7)); e=re.sub(' (District|County)$','',en).upper(); z=nm if hk else re.sub('(区|市|县)$','',nm); 
    w=max(LB.width(z,'zhB')*sz*1.15,LB.width(e,'BarlowSemiCondensed-SemiBold')*sz*.38*1.2);h=sz*1.5; r=free(*b,w,h,poly_,cp.x,cp.y)
    if not r or SHARE[0]>.2: print('district name left out',z,round(float(SHARE[0]),2)); continue
    x,y=r; bput(x,y,w,h); dn+=1; bigs.append(text(x+sz*.07,y+sz*.2,z,sz,"'Noto Sans CJK HK'" if hk else FZH,700,'#8E7866','middle',f'opacity=".42" letter-spacing="{f(sz*.14)}"')+text(x,y+sz*.62,e,sz*.38,FEN,600,'#8E7866','middle',f'opacity=".6" letter-spacing="{f(sz*.05)}"'))
print('districts',dn,'leaders',len(ld))
occ_place=np.maximum(occ_place,np.minimum((occ_b-occ2)*.4,.5)); flush()
# neighbourhoods : polygons (街道/镇) and point places
job=[]
names=set()
for i,g in bd['cell'].items():
    if i<=0 or C[i-1]['k']!=['CN','locality']: continue
    c=C[i-1]; nm=re.sub(r'街道(办事处)?$','',c['n']); nm=nm if len(nm)>1 else c['n']
    b=max(geoms(g),key=lambda p:p.area,default=None)
    if b is None: continue
    p=b.representative_point(); job.append((0,b.area,nm,en_of(nm,c['en']),b.bounds,(p.x,p.y),incell(i),'#8A7A6C',FZH)); names.add(nm)
for x,y,sub,cl,nm,en,pop in pts:
    if sub!='macrohood' and not(sub=='locality' and cl=='town'): continue
    m_=re.match(r'^([^\x00-\x7f]+) ([A-Z].*)$',nm); hk=bool(m_)
    if m_: z,e=m_.groups()
    else:
        z=re.sub(r'街道$','',nm); e=en_of(z,en)
        if not re.match(r'^[\u4e00-\u9fff]+$',z): continue
        if not (nm.endswith('街道') or nm.endswith('镇') or z in('车公庙','华侨城','深圳中心区')): continue
    if hk and re.search('(市中心|市|區)$',z): z2=re.sub('(市中心|市)$','',z); e=re.sub(' (Town Centre|Town)$','',e); z=z2
    if z in names or len(z)>7: continue
    names.add(z); X,Y,d=fwdk(x,y)
    if d>3: continue
    job.append((1,0,z,e,(X-17,Y-11,X+17,Y+11),(X,Y),anyland,'#8A7A6C',"'Noto Sans CJK HK'" if hk else FZH))
job.sort(key=lambda j:(j[0],j[1])); stn_names={N[i]['zh'] for i in nodes}
for k,(kind,ar,z,e,b,c,fn,col,ff) in enumerate(job):
    if kind==1 and z in stn_names: cnt['same as station']+=1; continue
    sz=2.2 if kind==1 else float(np.clip(1.9+ar**.5*.018,2.1,3.0)); r=place(z,e,*b,*c,fn,sz,col,ff); cnt[('cell','point')[kind]+(' ok' if r else ' skip')]+=1
    if r: flush()
print(cnt,time.time()-t0)
out[mark_big]='<g>'+''.join(bigs)+'</g>'
A('<g stroke="@halo" stroke-opacity=".55" stroke-width=".45" stroke-linejoin="round" paint-order="stroke">'+''.join(pl)+'</g>')
A(''.join(ex)); A(LAB)
from panels import panels
A(panels(PAN,L,n,nl,text,stroke,badge,rpath,f,LB,dict(INK=INK,FEN=FEN,FENC=FENC,FZH=FZH,nst=len(nodes),OPEN=OPEN)))
A(f'<rect x="7" y="7" width="{PW-14}" height="{PH-14}" fill="none" stroke="{INK}" stroke-width=".9"/><path d="M0 0H{PW}V{PH}H0ZM7 7V{PH-7}H{PW-7}V7Z" fill="@page" fill-rule="evenodd"/>')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{PW}mm" height="{PH}mm" viewBox="0 0 {PW} {PH}" text-rendering="geometricPrecision">'+'\n'.join(out)+'</svg>'
for sfx,svg in((SUFX,paint(svg)),(SUFX+'_night',paint(svg,True))):
    open(D+f'map{sfx}.svg','w').write(svg)
    open(D+f'map{sfx}.html','w').write('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>珠江三角洲轨道交通全图 Pearl River Delta Rail Transit Map</title><style>@page{size:1189mm 841mm;margin:0}html,body{margin:0;padding:0}svg{display:block}</style></head><body>'+svg+'</body></html>')
print('svg MB',len(svg)/1e6,time.time()-t0)
