"""v1 layout -> v2 network + start layout.  Lines are lists of items: int = existing station id, str = new station, (x,y) = bend (page mm, y up)."""
import json,sys,numpy as np
IN,OUT,SCR=(sys.argv[1:] if len(sys.argv)>3 else ('lay_v1.json','lay_e.json','edit_sz.py,edit_rest.py'))   # edit.py lay_s.json lay_e2.json edit_fix.py = second round
from trk import track,at
from geo import KX,KY,LON0,LAT0
D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'
l=json.load(open(D+IN)); n=l['net']; N=n['nodes']; R=n['real']; P=[list(p) for p in l['P']]
paths=n['paths']; full=[list(q) for q in n['full']]
B={i:tuple(P[i]) for i in range(R,len(P))}            # bends as coordinates
F=[[i if i in p['nodes'] else tuple(P[i]) for i in q] for p,q in zip(paths,full)]    # item lists
new={}; pos={i:tuple(P[i]) for i in range(R)}
def S(zh,en,lon,lat,q='osm',alt=()):
    k=zh
    while k in new: k+="'"
    new[k]=dict(zh=zh.split('@')[0],en=en,alt=list(alt),x=(lon-LON0)*KX,y=(lat-LAT0)*KY,src=q); return k
def ren(i,zh=None,en=None,ll=None,alt=None,src=None):
    if zh: N[i]['zh']=zh
    if en: N[i]['en']=en
    if ll: N[i]['x'],N[i]['y']=(ll[0]-LON0)*KX,(ll[1]-LAT0)*KY
    if alt is not None: N[i]['alt']=list(alt)
    if src: N[i]['src']=src
def mv(d):
    for k,v in d.items(): pos[k]=v
def path(line,st=None,k=0): return [i for i,p in enumerate(paths) if p['line']==line and st in(None,p['status'])][k]
def items(q):
    """station entries may be (station,(x,y)) = station with a new page position"""
    o=[]
    for t in q:
        if isinstance(t,tuple) and isinstance(t[1],tuple): pos[t[0]]=t[1]; o.append(t[0])
        else: o.append(t)
    return o
def put(k,q): F[k]=items(q)
def add(line,st,q,**kw): paths.append(dict(line=line,status=st,nodes=[],**kw)); F.append(items(q))
def merge(a,b):
    for q in F:
        for j,t in enumerate(q):
            if t==a: q[j]=b
    n['links'][:]=[[b if u==a else u,b if v==a else v] for u,v in n['links']]
def seg(k,a,b,q,keep=False):
    """replace the part of path k strictly between stations a and b"""
    f=F[k]; i,j=f.index(a),f.index(b); assert i<j,(k,a,b); F[k]=f[:i+1]+items(q)+f[j:]
closed=[tuple(q) for q in n.get('closed',[])]                                             # (line, station): not open although the line is
LK=n['links']
for s_ in SCR.split(','): exec(open(s_).read())
# ---------- write back
def dd(q):
    o=[]
    for t in q:
        if not o or o[-1]!=t: o.append(t)
    return o
F=[dd(items(q)) for q in F]
keys=list(new); nid={k:R+j for j,k in enumerate(keys)}; R2=R+len(keys)
used={t for q in F for t in q if not isinstance(t,tuple)}
miss=[k for k in keys if k not in used]; assert not miss,miss
nopos=[t for t in used if t not in pos]; assert not nopos,nopos
NN=N[:R]+[new[k] for k in keys]
PP=[list(pos[i]) for i in range(R)]+[list(pos[k]) for k in keys]; bi={}
def idx(t):
    if isinstance(t,tuple):
        t=(round(t[0],3),round(t[1],3))
        if t not in bi: bi[t]=len(PP); PP.append(list(t))
        return bi[t]
    return nid.get(t,t)
ff=[[idx(t) for t in q] for q in F]
# a bend that coincides with a station of another line stays a separate point; drop bends lying on their own neighbours
def simp(q):
    ch=True
    while ch:
        ch=False
        for j in range(1,len(q)-1):
            if q[j]>=R2:
                a,b,c=(np.array(PP[q[j+d]]) for d in(-1,0,1)); u,v=b-a,c-b; lu,lv=np.hypot(*u),np.hypot(*v)
                if min(lu,lv)<.6 or abs(u[0]*v[1]-u[1]*v[0])<.02*lu*lv and u@v>0: del q[j]; ch=True; break
    return q
ff=[simp(q) for q in ff]
for p,q in zip(paths,ff): p['nodes']=[i for i in q if i<R2]
E={}
for p,q in zip(paths,ff):
    for u,v in zip(q,q[1:]): E.setdefault((min(u,v),max(u,v)),[u,v,set()])[2].add(p['line'])
for u,v in LK: E.setdefault((min(u,v),max(u,v)),[u,v,set()])[2].add('link')
PA=np.array(PP); U=[];V=[];lab=[];ls=[]
for u,v,s in E.values():
    d=PA[v]-PA[u]; k=int(round(np.degrees(np.arctan2(d[1],d[0]))/45))%8
    if k>=4: u,v,k=v,u,k-4
    U.append(u);V.append(v);lab.append(k);ls.append(sorted(s))
w=list(l['w'])[:R]; w+=[float(np.median(w))]*(R2-R)
n.update(nodes=NN,paths=paths,full=ff,links=LK,real=R2,closed=[[a,nid.get(b,b)] for a,b in closed])
l.update(P=PP,P0=PP,U=U,V=V,lab=lab,lines=ls,off=[0.]*len(U),w=w); json.dump(l,open(D+OUT,'w'),ensure_ascii=False)
off=[]; 
for u,v,k,s in zip(U,V,lab,ls):
    d=PA[v]-PA[u]; a=k*np.pi/4; o=abs(-np.sin(a)*d[0]+np.cos(a)*d[1])
    if o>2 and s!=['link']: off.append((round(o,1),s[0],NN[u]['zh'] if u<R2 else 'b',NN[v]['zh'] if v<R2 else 'b'))
print('nodes',R2,'pts',len(PP),'edges',len(U)); print('off-axis start edges',len(off),sorted(off,reverse=True)[:40])
