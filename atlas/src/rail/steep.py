"""gradients, vertical steps, joins and dents of the physical tracks, per system. Prints a table and the worst places, writes data/raw/rail/steep.json. usage: steep.py [n worst per system] [z.pkl: a solver state instead of the exported tracks]"""
import json,sys,collections,pickle
import numpy as np
from scipy.spatial import cKDTree
D='/home/user/prd-atlas/data/derived/'; N=int(sys.argv[1]) if len(sys.argv)>1 else 3
LIM={'subway':.04,'rail':.025,'light_rail':.06,'tram':.07,'monorail':.06}      # over 50 m
R_='/home/user/prd-atlas/data/raw/rail/'; J=json.load(open(D+'rail.json')); g_=pickle.load(open(R_+'geom.pkl','rb')); AX=np.concatenate(g_['pos']); AN=np.concatenate(g_['chains']); NT=cKDTree(AX)
def tracks():
    if len(sys.argv)<3:
        PH=np.load(D+'rail_phys.npy',mmap_mode='r')
        for o in J['phys']: yield o,np.asarray(PH[o['v0']:o['v0']+o['nv'],:3],float)
        return
    Z=pickle.load(open(sys.argv[2],'rb')); used=g_['used']; WT=g_['ways']; ew=g_['ew']
    WD={w[0]:w for w in WT} if isinstance(WT,list) else WT
    for c,ch in enumerate(g_['chains']):
        e=[(min(a,b),max(a,b)) for a,b in zip(ch,ch[1:])]; k=[(WD[ew[x]][2].get('service') or 'main',WD[ew[x]][0],WD[ew[x]][1],tuple(sorted(used.get(x,()))),WD[ew[x]][2].get('name')) for x in e]; i=0; P=np.c_[g_['pos'][c],Z['z'][c]]
        while i<len(e):
            j=i
            while j<len(e) and k[j]==k[i]: j+=1
            q=k[i]; yield dict(kind=q[0],status=q[1],rail=q[2],lines=list(q[3]),name=q[4]),P[i:j+1]; i=j
SY={l['id']:(l['system'],l['cls']) for l in J['lines']}
def group(o):
    if o['kind']!='main': return 'sidings, depots'
    if not o['lines']: return 'main line without a service line' if o['rail']=='rail' else 'track without a line'
    s,c=SY[o['lines'][0]]
    if c in('tram','lrt','apm'): return s+' '+c
    return {'IC':'intercity','HSR':'high speed'}.get(s,s+' metro')
T=collections.defaultdict(lambda:dict(km=0.,steep=[],step=[],dent=[],join=[])); E=[]
TR=[]
for n,(o,X) in enumerate(tracks()):
    TR.append(o)
    if o['rail']=='funicular' or o['lines']==['PEAK']: continue
    if len(X)<2: continue
    d=np.hypot(*np.diff(X[:,:2],axis=0).T); X=X[np.r_[True,d>.05]]; d=np.hypot(*np.diff(X[:,:2],axis=0).T); s=np.r_[0,np.cumsum(d)]; g=T[group(o)]; g['km']+=s[-1]/1000
    if len(X)<2: continue
    L=LIM.get(o['rail'],.04); at=lambda t:[round(float(np.interp(t,s,X[:,i])),1) for i in(0,1,2)]
    if o['rail']=='rail' and set(o['lines'])&{'GZ18','GZ22','GH','GZ18S'}: L=.03        # 160 km/h metro lines, assumed class limit
    if L==.04 and o['lines'] and SY[o['lines'][0]][1] in('ic','hsr'): L=.025
    if L==.04 and o['lines'] and SY[o['lines'][0]][1]=='tram': L=.07
    tag=(','.join(o['lines']) or (o['name'] or o['kind']),o['status'])
    if s[-1]>=50:
        q=np.arange(0,s[-1]-50+1e-6,5.); G=np.abs(np.interp(q+50,s,X[:,2])-np.interp(q,s,X[:,2]))/50; b=G>L+.0005
        for a,e in np.flatnonzero(np.diff(np.r_[0,b.astype(int),0])).reshape(-1,2): k=a+int(G[a:e].argmax()); g['steep'].append((round(float(G[k])*100,1),round(float(q[e-1]-q[a]+50)),*tag,at(q[k]+25)))
    z=np.abs(np.diff(X[:,2])); k=np.flatnonzero((z>.5)&(z/d>1.5*L))
    for i in k: g['step'].append((round(float(z[i]),2),round(float(d[i]),1),*tag,at(s[i])))
    if len(X)>4:                                             # dent or hump: 1 m and more off the chord of 60 m
        q=np.arange(0,s[-1]-60,5.)
        if len(q): c=np.interp(q+30,s,X[:,2])-(np.interp(q,s,X[:,2])+np.interp(q+60,s,X[:,2]))/2; b=np.abs(c)>.6; [g['dent'].append((round(float(c[a+int(np.abs(c[a:e]).argmax())]),1),round(float((e-a)*5)),*tag,at(q[a+int(np.abs(c[a:e]).argmax())]+30))) for a,e in np.flatnonzero(np.diff(np.r_[0,b.astype(int),0])).reshape(-1,2)]
    E+=[(*X[0],n),(*X[-1],n)]
E=np.array(E); tr=cKDTree(E[:,:2]); nj=0
for i,j in tr.query_pairs(.3):
    if len(set(AN[NT.query_ball_point(E[i,:2],.45)].tolist()))>1: continue      # two mapped points on one spot: tracks above each other, no join
    dz=abs(E[i,2]-E[j,2]); nj+=1
    if dz>.1: o=TR[int(E[i,3])]; T[group(o)]['join'].append((round(float(dz),2),0,','.join(o['lines']) or o['kind'],o['status'],[round(float(v),1) for v in E[i,:3]]))
print('%-34s %7s | steeper than limit, 50 m: places, km, worst %% | steps >0.5 m | joins >0.1 m | dents >0.6 m on 60 m'%('system','km'))
for k,g in sorted(T.items(),key=lambda t:-t[1]['km']):
    print('%-34s %7.0f | %4d %7.2f %6.1f | %4d %5.1f | %4d %5.1f | %4d %5.1f'%(k,g['km'],len(g['steep']),sum(q[1] for q in g['steep'])/1000,max([q[0] for q in g['steep']],default=0),len(g['step']),max([q[0] for q in g['step']],default=0),len(g['join']),max([q[0] for q in g['join']],default=0),len(g['dent']),max([abs(q[0]) for q in g['dent']],default=0)))
print('joins tested',nj)
for k,g in T.items():
    for w in('steep','step','join','dent'):
        for q in sorted(g[w],key=lambda q:-abs(q[0]))[:N]: print('  ',k,w,*q)
json.dump(T,open('/home/user/prd-atlas/data/raw/rail/steep.json','w'),ensure_ascii=False)
