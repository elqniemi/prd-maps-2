"""missing ends of lines: new line tracks appended to rail.json / rail_verts / rail_vattr / rail_phys (nothing that exists is moved).
Almost all of it lies on tracks mapped in OSM that no line had been given. Usage: addlink.py <in dir> <out dir>; report -> data/raw/rail/addlink.json"""
import sys,os,json,math,datetime
import numpy as np, shapely
R='/home/user/prd-atlas/data/raw/rail/'; F=('rail_verts.npy','rail_vattr.npy','rail_phys.npy','rail_phys_attr.npy')
cum=lambda X:np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]
def main(I,O):
    J=json.load(open(I+'/rail.json')); V,A,PV,PA=[np.load(I+'/'+f) for f in F]; T=J['tracks']; PH=J['phys']; ST={s['id']:s for s in J['stations']}; LI={l['id']:l for l in J['lines']}
    nV=[];nA=[];nP=[];nQ=[]; rep=[]; v0=[len(V),len(PV)]
    # pieces are x y z ground struct qxy qz
    vp=lambda i:np.c_[PV[PH[i]['v0']:PH[i]['v0']+PH[i]['nv'],:4],PA[PH[i]['v0']:PH[i]['v0']+PH[i]['nv'],:3]].astype(float)
    vt=lambda i:np.c_[V[T[i]['v0']:T[i]['v0']+T[i]['nv'],:4],A[T[i]['v0']:T[i]['v0']+T[i]['nv'],:3]].astype(float)
    def rundata(p,d): return np.vstack([vt(i)[::-1 if r else 1] if i<nt else X_[i][::-1 if r else 1] for i,r in J['paths'][p]['dirs'][d]['tracks']])
    nt=len(T); X_={}
    ends=[(PV[o['v0'],:2].astype(float),PV[o['v0']+o['nv']-1,:2].astype(float)) for o in PH]
    def ph(a,b):                                              # mapped track between two end points, in that direction
        for i,(s,e) in enumerate(ends):
            if math.dist(s,a)<4 and math.dist(e,b)<4: return i,vp(i)
            if math.dist(s,b)<4 and math.dist(e,a)<4: return i,vp(i)[::-1]
        raise SystemExit('no mapped track %s %s'%(a,b))
    def cut(X,a,b):                                           # part of X between the points opposite a and b, in that order
        L=shapely.LineString(X[:,:2]); s=cum(X); u,w=[L.project(shapely.Point(p)) for p in(a,b)]; r=u>w; u,w=min(u,w),max(u,w); k=(s>u+.5)&(s<w-.5); at=lambda q:np.r_[[np.interp(q,s,X[:,c]) for c in range(4)],X[min(np.searchsorted(s,q),len(X)-1),4:]]; Y=np.vstack([at(u),X[k],at(w)]); return Y[::-1] if r else Y
    def join(*P):
        Y=P[0]
        for Q in P[1:]: Y=np.vstack([Y,Q[1:] if math.dist(Y[-1,:2],Q[0,:2])<.6 else Q])
        return Y
    def meet(X,at_end,to,n=200.):                               # last n metres eased over to the existing end point (x y z)
        s=cum(X); d=(s[-1]-s) if at_end else s; w=np.where(d<n,.5+.5*np.cos(np.pi*np.minimum(d,n)/n),0); X=X.copy(); X[:,:3]+=w[:,None]*(np.asarray(to[:3])-X[-1 if at_end else 0,:3]); return X
    def add(line,p,d,front,X,status,why,q=None):
        k=np.r_[True,np.hypot(*np.diff(X[:,:2],axis=0).T)>.05]; X=X[k]
        if q: X[:,5]=np.maximum(X[:,5],q); X[:,6]=np.maximum(X[:,6],q)
        D=J['paths'][p]['dirs'][d]; E=rundata(p,d); g=math.dist(X[-1 if front else 0,:2],E[0 if front else -1,:2]); dz=abs(X[-1 if front else 0,2]-E[0 if front else -1,2]); assert g<.7 and dz<.35,(line,d,g,dz)
        X[-1 if front else 0,:3]=E[0 if front else -1,:3]; n=float(cum(X)[-1]); i=len(T); X_[i]=X; T.append(dict(line=line,status=status,len=round(n,1),runs=[[p,d]],id=i,v0=v0[0],nv=len(X),dir=d)); v0[0]+=len(X); nV.append(X[:,:4]); nA.append(X[:,4:7])
        D['len']=round(D['len']+n,1)
        if front: D['tracks'].insert(0,[i,0]); D['s']={a:round(b+n,1) for a,b in D['s'].items()}
        else: D['tracks'].append([i,0])
        if front:
            for s in J['stations']:
                for l in s['lines']:
                    if l['line']==line:
                        for t in l['stops']:
                            if t['path']==p and t['dir']==d: t['s']=round(t['s']+n,1)
        LI[line]['tracks'].append(i); km=LI[line]['track_km']; km[status]=round(km.get(status,0)+n/1000,2)
        g_=np.abs(np.diff(np.interp(np.arange(0,n,10.),cum(X),X[:,2]),n=1)); g5=np.interp(np.arange(0,max(n-50,1),10.)+50,cum(X),X[:,2])-np.interp(np.arange(0,max(n-50,1),10.),cum(X),X[:,2]); rep.append(dict(line=line,path=p,dir=d,track=i,len=round(n),max_gradient=round(float(np.abs(g5).max()/50*100),1),why=why,q_xy=int(X[:,5].max()),start=X[0,:3].round(1).tolist(),end=X[-1,:3].round(1).tolist())); return X
    def split(i,a,first):                                      # physical record i divided at the point opposite a; the part that belongs to the line gets it
        o=PH[i]; X=PV[o['v0']:o['v0']+o['nv'],:2].astype(float); k=int(np.hypot(*(X-np.array(a[:2])).T).argmin()); s=cum(X); n=dict(o); n['lines']=list(o['lines'])
        o.update(nv=k+1,len=round(float(s[k]),1)); n.update(v0=o['v0']+k,nv=len(X)-k,len=round(float(s[-1]-s[k]),1)); e=o['ends']; o['ends']=[e[0],None]; n['ends']=[None,e[1]]; PH.append(n); return o if first else n
    def stop(sid,line,p,d,at,plat=False):
        l=next(m for m in ST[sid]['lines'] if m['line']==line); t=next(t for t in l['stops'] if t['path']==p and t['dir']==d); X=rundata(p,d); L=shapely.LineString(X[:,:2]); s=cum(X); q=float(L.project(shapely.Point(at))); c=[float(np.interp(q,s,X[:,k])) for k in range(4)]; a,b=[np.array([np.interp(v,s,X[:,k]) for k in(0,1)]) for v in(max(q-10,0),min(q+10,s[-1]))]; old=list(t['xy']); oz=t['z']
        t.pop('off_track',None); t.update(xy=[round(c[0],2),round(c[1],2)],z=round(c[2],2),s=round(q,1),brg=round(math.degrees(math.atan2(b[0]-a[0],b[1]-a[1]))%360,1),struct=['surface','tunnel','viaduct','embankment','viaduct'][int(X[min(np.searchsorted(s,q),len(X)-1),4])]); J['paths'][p]['dirs'][d]['s'][sid]=round(q,1)
        if plat:
            for m in l['platforms']: m['poly']=[[round(x[0]+c[0]-old[0],2),round(x[1]+c[1]-old[1],2)] for x in m['poly']]; m['z']=round(m['z']+c[2]-oz,2)
        l['z_rail']=round(float(np.mean([u['z'] for u in l['stops']])),2); l['depth']=round(ST[sid]['ground']-l['z_rail'],2); l['qxy']=min(l['qxy'],2)
    def leaving(line,p):
        for sid in J['paths'][p]['stations']:
            for l in ST[sid]['lines']:
                for o in l.get('leaving',[]) if l['line']==line else []:
                    if o['path']!=p: continue
                    X=rundata(p,o['dir']); s=cum(X); q=J['paths'][p]['dirs'][o['dir']]['s'][sid]; a,b=[[float(np.interp(v,s,X[:,k])) for k in range(3)] for v in(q,min(q+160,s[-1]))]; o.update(xy=[round(v,2) for v in a[:2]],ahead=[round(v,2) for v in b])
                    if q+20<s[-1]: o['brg']=round(math.degrees(math.atan2(b[0]-a[0],b[1]-a[1]))%360,1)
    P=lambda line,sid:next(i for i,p in enumerate(J['paths']) if p['line']==line and sid in p['stations'])
    st=lambda sid,line:next(m for m in ST[sid]['lines'] if m['line']==line)
    tcl=lambda d:next(i for i,p in enumerate(J['paths']) if p['line']=='TCL' and 's855' in p['stations'])
    # ---- North Island Line: Tung Chung Line platforms, overrun tunnel, mapped proposal through Tamar
    p=P('NIL','s855'); q=tcl(0); s=[next(t for t in st('s855','TCL')['stops'] if t['path']==q and t['dir']==d) for d in(0,1)]; E0,E1=rundata(q,0),rundata(q,1); N0,N1=rundata(p,0),rundata(p,1)
    a=cut(E0,s[0]['xy'],E0[-1,:2]); i1,b=ph((47243.7,-68020.1),(47358.6,-68090.2)); i2,c=ph((47358.6,-68090.2),(48181.3,-68341.0)); i3,e=ph((48181.3,-68341.0),(48741.0,-68394.2)); why='Tung Chung Line platform and overrun, then the extension mapped as proposed'
    add('NIL',p,0,True,meet(join(a,b,c,e),True,N0[0]),'P',why)
    j1,b=ph((47349.6,-68108.3),(47233.8,-68036.5)); j2,c=ph((48178.5,-68353.1),(47349.6,-68108.3)); j3,W=ph((51030.2,-67873.7),(48178.5,-68353.1)); e=cut(W,N1[-1,:2],W[-1,:2]); a=cut(E1,E1[0,:2],s[1]['xy'])
    add('NIL',p,1,False,join(meet(e,False,N1[-1]),c,b,a),'P',why)
    for i in(i2,i3,j2): PH[i]['lines']=['NIL']
    split(j3,N1[-1],False)['lines']=['NIL']
    for d in(0,1): stop('s855','NIL',p,d,s[d]['xy'])
    x=list(st('s1461','NIL')['stops'][0]['xy']); [stop('s1461','NIL',p,d,x,plat=d==0) for d in(0,1)]; leaving('NIL',p)
    # ---- Guangzhou-Shantou line, second track into Xintang
    p=P('GST','s1053'); i,X=ph((-8134.1,26865.1),(-10895.9,26069.5)); o=rundata(p,0)[0]; Y=cut(X,X[0,:2],o[:2]); add('GST',p,1,False,Y,'O','mapped track that no line had been given'); split(i,Y[-1],False)['lines']=['GST']; t=next(t for t in st('s1053','GST')['stops'] if t['dir']==0); stop('s1053','GST',p,1,t['xy']); leaving('GST',p)
    # ---- link Guangzhou - Guangzhou South: mapped rest at both ends, in the south over the high-speed main line to its platforms
    p=P('GZL','s16'); g=[t['xy'] for t in st('s16','JGH')['stops']]; i1,b=ph((-45135.8,13124.),(-45347.5,11260.8)); i2,c=ph((-45347.5,11260.8),(-45095.8,10870.8)); k,M=ph((-44657.,10217.),(-45425.4,120005.6)); near=min(g,key=lambda v:shapely.LineString(M[:,:2]).distance(shapely.Point(v)))
    add('GZL',p,0,False,join(b,c,cut(M,c[-1,:2],near)),'U','mapped track, then the open high-speed main line into the station'); k2,M2=ph((-45432.6,120007.8),(-44662.,10213.4)); D1=rundata(p,1); near2=min(g,key=lambda v:shapely.LineString(M2[:,:2]).distance(shapely.Point(v)))
    add('GZL',p,1,True,cut(M2,near2,D1[0,:2]),'U','open high-speed main line from the platforms to the link'); i3,e=ph((-47127.9,27880.6),(-47118.,27804.7)); add('GZL',p,0,True,e,'U','mapped rest of the link'); i4,f=ph((-47275.,26728.5),(-47128.,27880.6)); add('GZL',p,1,False,f,'U','mapped rest of the link')
    for i in(i1,i2,i3,i4): PH[i]['lines']=['GZL']
    stop('s16','GZL',p,0,near,plat=True); stop('s16','GZL',p,1,near2)
    x=ST['s30']['xy']; [stop('s30','GZL',p,d,x,plat=d==0) for d in(0,1)]; leaving('GZL',p)
    # ---- Nanhai tram 2: the extension is mapped as one line; second track beside it (estimated)
    p=P('TNH2','s117'); X=rundata(p,0); e=rundata(p,1)[-1]; L=shapely.LineString(X[:,:2]); s=cum(X); u=float(L.project(shapely.Point(e[:2]))); q=np.arange(u,0,-4.); q=np.r_[q,0.]; Y=np.column_stack([np.interp(q,s,X[:,k]) for k in range(4)]+[X[np.minimum(np.searchsorted(s,q),len(X)-1),k] for k in(4,5,6)])
    Z_=lambda v:np.column_stack([np.interp(np.clip(v,0,s[-1]),s,X[:,k]) for k in(0,1)]); h=Z_(q-6)-Z_(q+6); h/=np.maximum(np.hypot(*h.T),1e-6)[:,None]; nr=np.column_stack([h[:,1],-h[:,0]]); side=float(np.sign((e[:2]-Y[0,:2])@nr[0])) or 1.; Y[:,:2]+=nr*side*4.; Y=meet(Y,False,e,120.)
    y=np.array(shapely.simplify(shapely.LineString(Y[:,:2]),.15).coords); assert shapely.LineString(Y[:,:2]).is_simple
    Y=add('TNH2',p,1,False,Y,'U','second track 4 m beside the mapped line of the extension (estimated)',3); PH.append(dict(kind='main',status='P',rail='light_rail',lines=['TNH2'],name='南海有轨电车2号线延伸段',el=None,gauge=None,volt=None,hs=0,v0=v0[1],nv=len(Y),len=round(float(cum(Y)[-1]),1),ends=[None,None])); v0[1]+=len(Y); nP.append(np.c_[Y[:,:4],np.full((len(Y),2),1.7)]); nQ.append(np.c_[Y[:,4:7],np.full(len(Y),3)])
    t=next(t for t in st('s117','TNH2')['stops'] if t['dir']==0); stop('s117','TNH2',p,1,t['xy']); leaving('TNH2',p)
    # ---- Northern Link spur: from the junction over the tracks of the main line to San Tin
    m,p=[i for i,o in enumerate(J['paths']) if o['line']=='NOL' and 's1431' in o['stations']]
    if len(J['paths'][m]['stations'])<len(J['paths'][p]['stations']): m,p=p,m
    for d in(0,1):
        X=rundata(m,d); E=rundata(p,d); t=next(t for t in st('s1431','NOL')['stops'] if t['path']==m and t['dir']==d); e=E[0] if d==0 else E[-1]
        Y=cut(X,t['xy'],e[:2]) if d==0 else cut(X,e[:2],t['xy']); w=cum(Y)/cum(Y)[-1]; za,zb=(t['z'],e[2]) if d==0 else (e[2],t['z']); Y[:,2]=za+(zb-za)*w; add('NOL',p,d,d==0,meet(Y,d==0,e,80.),'P','on the tracks of the main line from the junction to the station; height interpolated',3); stop('s1431','NOL',p,d,t['xy'])
    leaving('NOL',p)
    J['meta']['generated']=datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'); os.makedirs(O,exist_ok=True)
    for f,a in zip(F,(np.vstack([V]+nV).astype(V.dtype),np.vstack([A]+nA).astype(A.dtype),np.vstack([PV]+nP).astype(PV.dtype),np.vstack([PA]+nQ).astype(PA.dtype))):
        with open(O+'/'+f+'.tmp','wb') as h_: np.save(h_,a)
    json.dump(J,open(O+'/rail.json.tmp','w'),ensure_ascii=False,separators=(',',':')); [os.replace(O+'/'+f+'.tmp',O+'/'+f) for f in(*F,'rail.json')]; json.dump(rep,open(R+'addlink.json','w'),ensure_ascii=False,indent=0)
    for r in rep: print(r)
if __name__=='__main__': main(sys.argv[1],sys.argv[2])
