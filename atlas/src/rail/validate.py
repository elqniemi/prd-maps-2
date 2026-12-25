"""checks on data/derived/rail.json; prints tables, writes data/raw/rail/validate.json. usage: validate.py"""
import json,math,sys,collections
import numpy as np
from scipy.spatial import cKDTree
D='/home/user/prd-atlas/data/derived/'
# published operating lengths, km (operator / encyclopaedia figures, route length between termini)
PUB={'GZ1':18.5,'GZ2':31.8,'GZ4':60.0,'GZ5':41.7,'GZ6':41.7,'GZ7':None,'GZ9':20.1,'GZ13':35.3,'GZ21':61.5,'GZ22':29.7,'GZ18':58.3,'APM':3.9,'GF':39.6,'FS2':32.4,'FS3':69.5,'DG1':57.5,
'SZ1':41.0,'SZ3':None,'SZ4':31.3,'SZ5':50.3,'SZ13':41.7,'SZ7':None,'SZ8':None,'SZ9':36.2,'SZ10':29.3,'SZ12':48.6,'SZ14':50.3,'SZ16':38.7,'ISL':16.3,'TWL':16.0,'TCL':31.1,'AEL':35.2,'SIL':7.4,'TML':56.4,'DRL':3.5}
def main():
    J=json.load(open(D+'rail.json')); V=np.load(D+'rail_verts.npy'); A=np.load(D+'rail_vattr.npy'); TR=J['tracks']; ST={s['id']:s for s in J['stations']}; out={}
    print('NaN',int(np.isnan(V).sum()),'verts',len(V))
    # vertex spacing on curves
    bad=0;mx=0
    for t in TR:
        P=V[t['v0']:t['v0']+t['nv'],:2].astype(float); d=np.hypot(*np.diff(P,axis=0).T); u=np.diff(P,axis=0)/np.maximum(d,1e-9)[:,None]
        if len(u)<2: continue
        th=np.arccos(np.clip((u[:-1]*u[1:]).sum(1),-1,1)); k=(th>.01)&(np.maximum(d[:-1],d[1:])>15.5); bad+=k.sum(); mx=max(mx,d.max())
    print('vertices >15 m apart on curves:',int(bad),'max spacing %.0f'%mx)
    # gaps + z steps + grades along runs
    gaps=[];steps=[];gr=[];order=[];dist=[];kms=collections.defaultdict(list)
    lim={'metro':4.5,'ic':3.5,'hsr':3.2,'tram':8,'lrt':8,'apm':10}; cls={l['id']:l['cls'] for l in J['lines']}
    for pi,p in enumerate(J['paths']):
        for j,d in enumerate(p['dirs']):
            if not d: continue
            Q=[]
            for ti,rv in d['tracks']:
                t=TR[ti]; X=V[t['v0']:t['v0']+t['nv']].astype(float); X=X[::-1] if rv else X
                if Q:
                    e=X[0]-Q[-1][-1]; h=math.hypot(e[0],e[1])
                    if h>1.5: gaps.append((p['line'],p['status'],j,round(h,1),[round(v) for v in X[0][:2]]))
                    elif abs(e[2])>.15: steps.append((p['line'],round(float(e[2]),2)))
                Q.append(X)
            X=np.vstack(Q); keep=np.r_[True,np.hypot(*np.diff(X[:,:2],axis=0).T)>.05]; X=X[keep]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
            g=np.arange(0,s[-1],50.); z=np.interp(g,s,X[:,2]); G=np.abs(np.diff(z))*2; L=lim[cls[p['line']]]; k=np.where(G>L)[0]
            if len(k): i=k[np.argmax(G[k])]; gr.append((p['line'],p['status'],j,round(float(G[i]),1),len(k)*50,[round(float(np.interp(g[i],s,X[:,c]))) for c in(0,1)]))
            T=cKDTree(X[:,:2]); seq=[]
            for sid in p['stations']:
                S=ST.get(sid); L_=S and next((l for l in S['lines'] if l['line']==p['line']),None)
                if not L_: continue
                if sid in d.get('s',{}): seq.append((d['s'][sid],S['zh'],0))
                dist.append((p['line'],S['zh'],min(float(T.query(q['xy'])[0]) for q in L_['stops'])))
            ss=[q[0] for q in seq]; 
            if len(ss)>2 and p['stations'][0]!=p['stations'][-1]:
                m=np.diff(ss)
                if not((m>0).all() or (m<0).all()): order.append((p['line'],p['status'],j,[seq[i][1] for i in np.where(np.sign(m)!=np.sign(np.median(m)))[0]][:6]))
            if ss: kms[(p['line'],p['status'])].append((pi,j,abs(ss[-1]-ss[0]) if p['stations'][0]!=p['stations'][-1] else s[-1]))
    print('GAPS >1.5 m',len(gaps),gaps[:25]); print('Z STEPS >0.15',len(steps),steps[:15]); print('GRADE over limit',len(gr)); [print('  ',x) for x in sorted(gr,key=lambda x:-x[4])[:30]]
    print('ORDER',order); far=[x for x in dist if x[2]>3]; print('STOPS >3 m off track',len(far),'of',len(dist),far[:10])
    print('phys tracks',len(J['phys']),'km %.0f'%(sum(o['len'] for o in J['phys'])/1000),'(Hong Kong platforms: hkcheck.py)')
    PH=np.load(D+'rail_phys.npy',mmap_mode='r'); lim={'rail':.03,'light_rail':.07,'tram':.08,'monorail':.07}; r=[]
    for o in J['phys']:
        X=np.asarray(PH[o['v0']:o['v0']+o['nv'],:3],float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
        if o['rail']=='funicular' or s[-1]<60: continue
        q=np.arange(0,s[-1]-39,20.); g=(np.interp(q+40,s,X[:,2])-np.interp(q,s,X[:,2]))/40; k=int(np.argmax(abs(g)))
        if abs(g[k])>lim.get(o['rail'],.045): r.append((round(float(abs(g[k])),3),o['rail'],o['status'],o['lines'],o['name'],[round(float(np.interp(q[k],s,X[:,i]))) for i in(0,1)]))
    r.sort(key=lambda t:-t[0]); print('tracks steeper than the limit over 40 m:',len(r),'of',len(J['phys']))
    for t in r[:12]: print('  ',*t)
    print('LENGTHS'); 
    for l,pub in PUB.items():
        if pub is None: continue
        v=kms.get((l,'O'),[]); by=collections.defaultdict(list); [by[a].append(c) for a,b,c in v]; m=[np.mean(x)/1000 for x in by.values()]; tot=max(m) if m else 0; 
        print('  %-5s %6.1f published %6.1f  %+5.1f%% %s'%(l,tot,pub,100*(tot/pub-1),'<<<' if abs(tot/pub-1)>.04 else ''), [round(x,1) for x in m] if len(m)>1 else '')
    n=sum(t['nv'] for t in TR); a=A[:n]; print('line-track vertices q_xy',np.bincount(a[:,1],minlength=4)/n,'q_z',np.bincount(a[:,2],minlength=4)/n); print('struct',np.bincount(a[:,0],minlength=5)/n)
    dep=V[:n,3]-V[:n,2]; tun=a[:,0]==1; print('tunnel vertices with rail above ground-3:',int((dep[tun]<3).sum()),'of',int(tun.sum()),'; viaduct below ground:',int((dep[a[:,0]==2]>0).sum()),'of',int((a[:,0]==2).sum()))
    # crossing clearances between tracks of different lines
    try:
        import pickle; Z=pickle.load(open('/home/user/prd-atlas/data/raw/rail/z.pkl','rb')); print('crossings in solver',len(Z['cl']) if hasattr(Z['cl'],'__len__') else Z['cl'])
    except Exception as e: print(e)
    json.dump(dict(gaps=gaps,steps=steps,grades=gr,order=order),open('/home/user/prd-atlas/data/raw/rail/validate.json','w'),ensure_ascii=False,default=float)
main()
