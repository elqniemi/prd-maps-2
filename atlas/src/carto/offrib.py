"""Wall, list L: names of buildings that lie across a ribbon go to the nearest free place beside it, with a thin line to the roof; nothing else moves.
offrib.py [write]      without `write` it only lists them; then sheet.py place wall X"""
import sys,json,collections,math,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),'/home/user/prd-atlas/src/common']
import numpy as np, place as M
D='/home/user/prd-atlas/data/tmp_carto/sheets/wall/L/'; s=M.Placer(json.load(open(D+'product.json'))); s.sc=0; s.network(); L=[json.loads(l) for l in open(D+'labels.jsonl')]
P=collections.defaultdict(list)
for r in s.points():
    if r['kind']=='bld': P[r['zh'] or r['en']].append(r)
txt=lambda o:[p for p in o['p'] if p[0]=='t']; name=lambda o:txt(o)[0][6]
for o in L: s.mark(o['b'],.25)
page=lambda b:'ABCDEFG'[min(6,int(((b[1]+b[3])/2+60)//1189))]+str(int(((b[0]+b[2])/2+60)//841)+1)
n=collections.Counter(); moved=[]
for o in L:
    if o['k']!='bld' or not txt(o) or s.test(o['b'],.2)[1]==0: continue
    T=txt(o); b=o['b']
    x0=min(p[1] for p in T); W=b[2]-b[0]; H=b[3]-b[1]; q=min(P.get(name(o)) or [None],key=lambda r:math.hypot(r['p'][0]-(b[0]+b[2])/2,r['p'][1]-(b[1]+b[3])/2) if r else 0)
    if q is None: n['no point']+=1; print('no point',name(o)); continue
    x,y=q['p']; best=None
    k=s.k; Y0,Y1,X0,X1=int((b[1]-.25)*k),int((b[3]+.25)*k)+1,int((b[0]-.25)*k),int((b[2]+.25)*k)+1; keep=s.o[Y0:Y1,X0:X1].copy(); s.o[Y0:Y1,X0:X1]&=~M.HARD&255
    for i in np.arange(-34,34.1,.5):
        for j in np.arange(-26,26.1,.5):
            c=(b[0]+i,b[1]+j,b[2]+i,b[3]+j); e=(min(max(x,c[0]),c[2]),min(max(y,c[1]),c[3])); d=math.hypot(e[0]-x,e[1]-y); w=d+.25*math.hypot(i,j)
            if d>18 or best and w>=best[0]: continue
            t=s.test(c,.35)
            if t[0] or t[1] or t[3]: continue
            u=np.linspace(0,.9,30); 
            if d>1.2 and any(s.o[int((y+(e[1]-y)*v)*k),int((x+(e[0]-x)*v)*k)]&(M.HARD|M.OPEN) for v in u): continue
            best=w,c,i,j,e,d
    if not best: s.o[Y0:Y1,X0:X1]=keep; n['no room']+=1; print('no room',name(o),page(b)); continue
    _,c,i,j,e,d=best; pr=[[*p[:1],round(p[1]+i,3),round(p[2]+j,3),*p[3:]] for p in T]; col=T[0][7]
    if d>1.2: pr=[['l','halo',.5,[[x,y],list(e)]],['l',col,.2,[[x,y],list(e)]],['c',x,y,.42,col,'halo',.25]]+pr
    o['p']=pr; o['b']=[round(v,2) for v in c]; s.mark(c,.25); n['moved']+=1; moved.append((name(o),page(c),round(math.hypot(i,j),1),'line' if d>1.2 else ''))
print(dict(n)); print('MOVED',moved)
if sys.argv[1:]==['write']:
    open(D+'labels.jsonl.t','w').writelines(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n' for o in L); os.replace(D+'labels.jsonl.t',D+'labels.jsonl')
