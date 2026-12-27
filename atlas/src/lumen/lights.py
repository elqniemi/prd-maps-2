"""lights.npy: every outdoor point light of the atlas (street lamps, pitches, ports, airports, platforms, beacons). See docs/lumen.md.
Colours are linear rgb with luminance 1; `power` is luminous flux in lumen; z = lamp head above mean sea level (PRDTM metres)."""
import os,sys,json,time,glob,csv,numpy as np,numba as nb,rasterio,pyarrow.parquet as pq,shapely
sys.path.insert(0,'/home/user/prd-atlas/src/common'); from proj import ll2xy,EXTENT,A
OUT=os.environ.get('LIGHTS_OUT',A+'/data/derived/'); D=A+'/data/derived/'; R=A+'/data/raw/'; t0=time.time(); X0,Y0,X1,Y1=EXTENT
# lights.py --edge: the wider extent. Reads the longer files of data/staging_edge, keeps the records of data/derived/lights.npy first and unchanged and appends the lights outside the old extent
EDGE='--edge' in sys.argv; ST=A+'/data/staging_edge/'
if EDGE: X0,Y0=-158520.,-135540.
def F(n): return ST+n if EDGE and os.path.exists(ST+n) else D+n
DT=np.dtype([('x','f4'),('y','f4'),('z','f4'),('r','f4'),('g','f4'),('b','f4'),('power','f4'),('kind','u1'),('dirx','f4'),('diry','f4'),('q','u1')])
def rast(n):
    with rasterio.open(F(n)) as d:
        a=d.read(1); i,j=round((d.bounds.left-X0)/d.res[0]),round((Y1-d.bounds.top)/d.res[0])
        if i or j or d.bounds.bottom>Y0:   # not available for the wider extent (region: the strips are mainland and sea)
            if n!='region_30.tif': raise SystemExit(n+' does not cover the extent')
            a=np.pad(a,((j,round((d.bounds.bottom-Y0)/d.res[0])),(i,0)))
        return a
def lum(c): c=np.array(c,'f4'); return c/(c@np.array([.2126,.7152,.0722],'f4'))
PAL=np.stack([lum(c) for c in [(1,.42,.10),(1,.62,.30),(1,.72,.44),(1,.80,.58),(1,.93,.84),(.93,.96,1.)]]).astype('f4')   # 0 sodium 1 3000K 2 3500K 3 4000K 4 5000K 5 6500K
# road class: spacing m, head height m, lumen, VIIRS level at which half of the roads of this class are lit (rule)
SP=np.zeros((60,4),'f4')
for c,v in {1:(36,12,20000,14),2:(35,11,17000,8),3:(33,10,13000,5),4:(32,9.5,10500,4),5:(31,8.5,8000,5),6:(29,7,5200,7),7:(30,6,3000,14),8:(24,4.5,2200,7),10:(26,4,1400,32),12:(18,3.8,1000,32),13:(28,4.5,1600,25),14:(33,11,15000,8),15:(33,10.5,14000,7),16:(31,9.5,10500,5),17:(30,8,8000,5)}.items(): SP[c]=v
@nb.njit(cache=True)
def h01(a,b):
    M=np.uint64(0xffffffff); x=(np.uint64(a)*np.uint64(2654435761)+np.uint64(b)*np.uint64(40503)+np.uint64(977))&M; x^=x>>np.uint64(15); x=(x*np.uint64(2246822519))&M; x^=x>>np.uint64(13); x=(x*np.uint64(3266489917))&M; x^=x>>np.uint64(16); return float(x)/4294967296.0
@nb.njit(cache=True)
def bil(a,x,y,x0,y1,r):
    fx=(x-x0)/r-.5; fy=(y1-y)/r-.5; i=int(np.floor(fx)); j=int(np.floor(fy)); u=fx-i; v=fy-j; h,w=a.shape
    i=min(max(i,0),w-2); j=min(max(j,0),h-2); return (a[j,i]*(1-u)+a[j,i+1]*u)*(1-v)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*v
@nb.njit(cache=True)
def sections(V,a,m,X,vi,x0,y1,seed,bs,on):
    """pieces of a road of about 300 m, cut at crossings where there is one; lamps burn in a piece whose mean radiance reaches 1.0 to 1.3 nW (soft start)"""
    n=0; s=0.; sb=0.; su=0.; k=0
    for i in range(a,a+m-1):
        dx=V[i+1,0]-V[i,0]; dy=V[i+1,1]-V[i,1]; l=np.hypot(dx,dy)
        if l<1e-3: continue
        c=max(1,int(np.ceil(l/30.)))
        for j in range(c):
            f=(j+.5)/c; q=min(max(int((y1-V[i,1]-dy*f)/30),0),vi.shape[0]-1); p=min(max(int((V[i,0]+dx*f-x0)/30),0),vi.shape[1]-1); su+=vi[q,p]; k+=1; s+=l/c
            if n<len(bs)-1 and (s-sb>=420. or (j==c-1 and X[i+1] and s-sb>=200.)): on[n]=su/k>=1.+.3*h01(seed,n+7000); bs[n]=s; n+=1; sb=s; su=0.; k=0
    if k>0 or n==0: on[n]=(su/max(k,1)>=1.+.3*h01(seed,n+7000)) if (s-sb>=120. or n==0) else on[n-1]; bs[n]=1e12; n+=1
    else: bs[n-1]=1e12
    return n
@nb.njit(cache=True)
def road(v0,nv,cls,wid,fl,seed,lit,V,X,SP,dem,vi,reg,x0,y1,out,PAL,write):
    n=0; bs=np.zeros(4000); on=np.zeros(4000,np.bool_)
    for k in range(len(v0)):
        c=cls[k]
        if c>17 or SP[c,0]==0 or fl[k]&2 or lit[k]==2: continue
        s=SP[c]; w=wid[k]; L=s[0]*(.94+.12*h01(seed[k],1)); a=int(v0[k]); m=int(nv[k]); one=(fl[k]&4)!=0; brd=(fl[k]&1)!=0 and (fl[k]&192)==0; low=(fl[k]&128)!=0
        q=a+m//2; i=min(max(int((V[q,0]-x0)/30),0),vi.shape[1]-1); j=min(max(int((y1-V[q,1])/30),0),vi.shape[0]-1); mv=vi[j,i]; rg=reg[j,i]
        if lit[k]==0:                                                            # rule: share of lit roads grows with the observed radiance
            r=mv/s[3]; p=r*r/(1+r*r)
            if brd and c<=5: p=max(p,min(1.,mv/4))
            if h01(seed[k],2)>p*1.25: continue
        both=(w>14.5) or (w>11.5 and not one); wide=both and (w>=20 or brd); left=rg==1 or rg==2
        z=h01(int((V[q,0]-x0)//2500)*7919+int((V[q,1]+3e5)//2500),c+7)*.8+.2*h01(seed[k],3)      # mainland mix of LED and remaining sodium by district and road class
        col=(0 if z<.34 else 1 if z<.62 else 3 if z<.9 else 4) if (c<=5 or c>=14) else (0 if z<.28 else 1 if z<.55 else 3 if z<.85 else 4)
        if rg==1 and col==0 and h01(seed[k],11)>.05: col=1 if 8<=c<=13 else 2    # Hong Kong: about 95 % of the road lamps are LED (Highways Department); footways warm white
        if lit[k]==0: sections(V,a,m,X,vi,x0,y1,seed[k],bs,on)
        sc=0; s0=0.; pos=L*h01(seed[k],4); side=-1. if left else 1.; t=0; step=L*(.5 if both and not wide else 1.)
        for i in range(a,a+m-1):
            dx=V[i+1,0]-V[i,0]; dy=V[i+1,1]-V[i,1]; l=np.hypot(dx,dy)
            if l<1e-3: continue
            dx/=l; dy/=l
            while pos<l:
                bx=V[i,0]+dx*pos; by=V[i,1]+dy*pos; f=pos/l; zz=V[i,2]*(1-f)+V[i+1,2]*f; here=s0+pos; pos+=step*(.72+.56*h01(seed[k],t+4000)); t+=1
                if lit[k]==0:
                    while here>bs[sc]: sc+=1
                    if not on[sc]: continue
                # posts follow gates, bends and trees, never an exact beat
                for u in range(2 if wide else 1):
                    e=(1. if u==0 else -1.) if wide else ((1. if t&1 else -1.) if both else side)
                    if write:
                        o=w*.5+(.2 if brd else .7); x=bx+dy*o*e; y=by-dx*o*e; g=zz if zz==zz and not low else bil(dem,x,y,x0,y1,30.)
                        if low and zz==zz and zz>g: g=zz
                        if not (g==g): g=2.
                        r=out[n]; r['x']=x-dy*e*1.2; r['y']=y+dx*e*1.2; r['z']=max(g,1.2)+s[1]; r['r']=PAL[col,0]; r['g']=PAL[col,1]; r['b']=PAL[col,2]; r['power']=s[2]*((.35+.5*h01(seed[k],t+20)) if h01(seed[k],t+9000)<.22 else (.82+.36*h01(seed[k],t+20)))   # some stand half behind foliage or are old
                        r['kind']=0; r['dirx']=-dy*e; r['diry']=dx*e; r['q']=2
                    n+=1
            pos-=l; s0+=l
    return n
def pts(x,y,z,c,p,k,q,dx=0,dy=0):
    a=np.zeros(len(x),DT); a['x'],a['y'],a['z']=x,y,z; a['r'],a['g'],a['b']=np.broadcast_to(c,(len(x),3)).T; a['power']=p; a['kind']=k; a['q']=q; a['dirx']=dx; a['diry']=dy; return a
def samp(a,x,y,r=30.): return a[np.clip(((Y1-np.asarray(y))/r).astype(int),0,a.shape[0]-1),np.clip(((np.asarray(x)-X0)/r).astype(int),0,a.shape[1]-1)]
if __name__=='__main__':
    from scipy.spatial import cKDTree
    dem=rast('dem_30.tif').astype('f4'); vi=rast('night_30.tif'); reg=rast('region_30.tif'); G=lambda x,y: np.maximum(np.nan_to_num(samp(dem,x,y),nan=2.),1.2)
    if not EDGE:
         with rasterio.open(D+'dem_hk5.tif') as d_: k_=d_.read(1,out_shape=(d_.height//6,d_.width//6),resampling=rasterio.enums.Resampling.average); r_,c_=int((Y1-d_.bounds.top)/30),int((d_.bounds.left-X0)/30); dem[r_:r_+k_.shape[0],c_:c_+k_.shape[1]]=k_   # Hong Kong: surveyed bare ground
    I=np.load(F('ln_items.npy')); V=np.load(F('ln_verts.npy'),mmap_mode='r'); V=np.asarray(V); N=pq.read_table(F('ln_names.parquet')); print(N.schema.names,N.num_rows,len(I)); IA=I
    if EDGE: k=np.nonzero((I['x0']<=EXTENT[0])|(I['y0']<=EXTENT[1]))[0]; I=I[k]; N=N.take(k); print('lines reaching the strips',len(I))
    lt=pq.read_table(R+'lumen/osm_lit.parquet').to_pydict(); lm=dict(zip(lt['id'],lt['lit'])); ids=N['osm_way_id'].to_pylist()
    lit=np.array([0 if (s:=lm.get(i)) is None else 2 if s=='no' else 1 for i in ids],'u1'); print('lit',np.bincount(lit)); nm=np.array(N['name'].to_pylist(),object); del ids,N
    def keys(I):
        i=np.nonzero(I['cls']<=17)[0]; v=np.repeat(I['v0'][i].astype('i8')-np.r_[0,np.cumsum(I['nv'][i].astype('i8'))[:-1]],I['nv'][i])+np.arange(int(I['nv'][i].astype('i8').sum())); return v,np.round(V[v,0]*10.).astype('i8')*(1<<32)+np.round(V[v,1]*10.).astype('i8')
    vi_,ky=keys(IA); ky.sort(); vi_,q=keys(I); X=np.zeros(len(V),np.bool_); X[vi_]=np.searchsorted(ky,q,'right')-np.searchsorted(ky,q,'left')>1; print('crossing vertices',int(X.sum()),'of',len(vi_)); del vi_,ky,q,IA
    q=q0=(I['v0'],I['nv'],I['cls'],I['width'],I['flags'],I['seed'],lit,V,X,SP,dem,vi,reg,X0,Y1); a=np.zeros(road(*q,np.zeros(1,DT),PAL,False),DT); road(*q,a,PAL,True); print('rule lamps',len(a),time.time()-t0,flush=True)
    import dark; j=np.isin(I['cls'],dark.CLS)&(lit!=1); q=(I['v0'][j],I['nv'][j],I['cls'][j],I['width'][j],I['flags'][j],I['seed'][j],lit[j],V,X,SP,dem,vi,reg,X0,Y1); b=np.zeros(road(*q,np.zeros(1,DT),PAL,False),DT); road(*q,b,PAL,True); k=dark.drop(a,b); print('lamps in dark country left out',int(k.sum()),'of',len(b),flush=True)
    if 'dark' in sys.argv:   # the same rule on finished tables
        out={}
        for n_ in(D,ST):
            o=np.load(n_+'lights.npy'); k=dark.drop(o,b) if n_==D else np.isin(dark.key(o),out['k'])&(o['q']==2)&(o['kind']==0); out.setdefault('k',dark.key(o[k])); print(n_,len(o),'less',int(k.sum())); out[n_]=o[~k]
            if n_==D: np.save(D+'../tmp_ground/lights_dropped.npy',o[k])
        a=out[D]; k=((a['y']-EXTENT[1])/2000).astype(int).clip(0,119)*143+((a['x']-EXTENT[0])/2000).astype(int).clip(0,142); assert (np.diff(k)>=0).all(); c=np.bincount(k,minlength=120*143); t=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(120,143,2).astype('i8')
        if 'write' in sys.argv:
            for n_,q_ in((D+'lights',a),(D+'lights_tiles',t),(ST+'lights',out[ST])): np.save(n_+'.tmp.npy',q_); os.replace(n_+'.tmp.npy',n_+'.npy')
        sys.exit()
    # second rule (dark.rural): the countryside. Every lamp needs its road: count per way, then write in one go
    n=np.array([road(*(v[i:i+1] for v in q0[:7]),*q0[7:],np.zeros(1,DT),PAL,False) if I['cls'][i]<=17 and SP[I['cls'][i],0]>0 else 0 for i in range(len(I))]); w=np.repeat(np.arange(len(I)),n); assert len(w)==len(a); FT=None
    if 'rural' in sys.argv:   # finished tables: their own lamps, the road from the same lamp of this run, or from the nearest one where the network has changed since
        o=np.load(F('lights.npy'),mmap_mode='r'); r0=len(np.load(D+'lights.npy',mmap_mode='r')) if EDGE else 0; FT=r0+np.flatnonzero((np.asarray(o['kind'][r0:])==0)&(np.asarray(o['q'][r0:])==2)); o=np.asarray(o[FT]); K=dark.key(a); j=np.argsort(K,kind='stable'); K=K[j]; c=dark.key(o); p=np.searchsorted(K,c).clip(0,len(K)-1); ok=K[p]==c
        u=np.flatnonzero(~ok); d,i=cKDTree(np.c_[a['x'],a['y']]).query(np.c_[o['x'][u],o['y'][u]]); w1=w[j[p]]; w1[u]=w[i]; print('lamps of the table',len(o),'same lamp in this run',int(ok.sum()),'others: distance to the nearest',np.percentile(d,[50,90,99]).round(1) if len(u) else ''); a,w=o,w1
    rg=samp(reg,a['x'],a['y']); hk=rg==1; ax,ay=a['x'].astype('f8'),a['y'].astype('f8')
    if not EDGE: po=np.array([(float(r['LONG']),float(r['LAT'])) for r in csv.DictReader(open(glob.glob(R+'lumen/lamp/*.csv')[0],encoding='utf-8-sig')) if r['LONG'] and r['LAT']]); po=np.c_[ll2xy(po[:,0],po[:,1])]
    d,dn=np.full(len(a),1e9),np.zeros(len(a),int)
    if not EDGE: pT=cKDTree(po); d[hk]=pT.query(np.c_[ax[hk],ay[hk]])[0]; dn[hk]=pT.query_ball_point(np.c_[ax[hk],ay[hk]],400.,return_length=True)
    ru=dark.rural(ax,ay,I['cls'][w],lit[w],hk,samp(vi,ax,ay),dark.glow(vi,ax,ay,X0,Y1),d,dn,nm[w],ST if EDGE else None); print('countryside lamps left out',int(ru.sum()),'of',len(a),flush=True)
    if FT is not None: np.savez(A+'/data/tmp_ground/rural_'+('edge' if EDGE else 'main')+'.npz',row=FT[ru].astype('i4'),cls=I['cls'][w[ru]],hk=hk[ru]); sys.exit()   # then: dark.py rural
    a=a[~(k|ru)]
    E=[a]
    if not EDGE:   # neither strip touches Hong Kong
        # Hong Kong: official lamp posts (Highways Department) replace the rule on public roads
        L=np.array([(float(r['LONG']),float(r['LAT'])) for r in csv.DictReader(open(glob.glob(R+'lumen/lamp/*.csv')[0],encoding='utf-8-sig')) if r['LONG'] and r['LAT']]); x,y=ll2xy(L[:,0],L[:,1])
        m=(I['cls']<=17)&(I['flags']&2==0)&(I['x1']>12000)&(I['x0']<83000)&(I['y0']<-36000)&(I['y1']>-85000); P=[];C=[];W=[]
        for i in np.nonzero(m)[0]:
            v=V[I['v0'][i]:I['v0'][i]+I['nv'][i]]; d=np.hypot(*np.diff(v[:,:2],axis=0).T); s=np.r_[0,np.cumsum(d)]
            if s[-1]<.1: continue
            k=max(2,int(s[-1]/5)+1); u=np.linspace(0,s[-1],k); P.append(np.stack([np.interp(u,s,v[:,j]) for j in range(3)],1)); C.append(np.full(k,I['cls'][i])); W.append(np.full(k,I['width'][i]))
        P=np.concatenate(P);C=np.concatenate(C);W=np.concatenate(W); car=np.isin(C,[1,2,3,4,5,6,14,15,16,17]); ic=np.nonzero(car)[0]
        d1,j1=cKDTree(P[car,:2]).query(np.c_[x,y]); d2,j2=cKDTree(P[:,:2]).query(np.c_[x,y]); j=np.where(d1<W[ic[j1]]*.5+9,ic[j1],j2); c=C[j]
        v=P[j,:2]-np.c_[x,y]; l=np.hypot(*v.T); v/=np.maximum(l,.3)[:,None]; g=G(x,y); zb=P[j,2]; g=np.where(np.isfinite(zb)&(l<W[j]*.5+4),zb,g)
        rn=np.random.default_rng(5); H=SP[c,1]; H=np.where(H==0,4.,H); led=(rn.random(len(x))<.95)|(c>=14); col=np.where(led[:,None],PAL[2]*.75+PAL[3]*.25,PAL[0]); arm=np.where(H>7,1.8,.4); fl=np.maximum(SP[c,2],1200)
        hk=pts(x+v[:,0]*arm,y+v[:,1]*arm,g+H,col,fl*np.where(rn.random(len(x))<.2,.35+.45*rn.random(len(x)),.85+.3*rn.random(len(x))),0,0,v[:,0],v[:,1]); print('HK official',len(hk),flush=True)
        w=np.nonzero(samp(reg,a['x'],a['y'])==1)[0]; d,_=cKDTree(np.c_[x,y]).query(np.c_[a['x'][w],a['y'][w]]); a=np.delete(a,w[d<42]); print('HK rule lamps kept',(d>=42).sum()); E=[a,hk]; del P,C,W
    out=lambda q: q[(q['x']<=EXTENT[0]+50)|(q['y']<=EXTENT[1]+50)] if EDGE else q
    p=out(np.load(F('pt_items.npy'))); q=p[p['cls']==10]; q=q[samp(reg,q['x'],q['y'])!=1]; E.append(pts(q['x'],q['y'],G(q['x'],q['y'])+8,PAL[3],7000,0,1))
    q=p[p['cls']==4]; E.append(pts(q['x'],q['y'],G(q['x'],q['y'])+np.where(q['h']>0,q['h'],8),lum((1,.95,.85)),20000,6,1))
    q=p[p['cls']==15]; cc=np.where((q['seed']&1).astype(bool)[:,None],lum((1,.06,.03)),lum((.05,1,.25))); E.append(pts(q['x'],q['y'],np.full(len(q),3.5),cc,60,6,2))
    q=p[(p['cls']==5)|(p['cls']==6)]; q=q[q['h']>60]; E.append(pts(q['x'],q['y'],G(q['x'],q['y'])+q['h'],lum((1,.06,.03)),800,6,2))
    ai=np.load(F('ar_items.npy')); ai=ai[(ai['x0']<=EXTENT[0])|(ai['y0']<=EXTENT[1])] if EDGE else ai; ar=np.load(F('ar_rings.npy')); av=np.load(F('ar_verts.npy'),mmap_mode='r')
    def poly(i): s,c=ar[ai['ring0'][i]]; return shapely.make_valid(shapely.Polygon(av[s:s+c]))
    cx=(ai['x0']+ai['x1'])/2; cy=(ai['y0']+ai['y1'])/2; vv=samp(vi,cx,cy)
    for c in(5,6,7):                                                             # sports pitches: mast floodlights where the district is bright (rule)
        for i in np.nonzero((ai['cls']==c)&(vv>(18 if c!=6 else 25))&(ai['area']>350)&(ai['area']<30000))[0]:
            if (ai['seed'][i]%100)/100>(.55 if c==6 else .4): continue
            g=poly(i); r=np.array(shapely.oriented_envelope(g).exterior.coords)[:4]; e=np.linalg.norm(r[1]-r[0]),np.linalg.norm(r[2]-r[1]); L=max(e); k=2 if L<60 else 3 if L<120 else 4; b=(0,1,3,2) if e[0]>=e[1] else (1,2,0,3)
            f=((np.arange(k)+.5)/k)[:,None]; q=np.r_[r[b[0]]+(r[b[1]]-r[b[0]])*f,r[b[2]]+(r[b[3]]-r[b[2]])*f]; dn=np.array([cx[i],cy[i]])-q; dn/=np.maximum(np.linalg.norm(dn,axis=1),.1)[:,None]
            h=9 if c==6 else 16 if L<120 else 22; E.append(pts(q[:,0],q[:,1],G(q[:,0],q[:,1])+h,PAL[4],{6:16000,5:60000,7:90000}[c]*(1 if L<120 else 2),2,2,dn[:,0],dn[:,1]))
    def grid(i,s,h,c,p,k):
        g=poly(i); xx,yy=[z.ravel() for z in np.meshgrid(np.arange(ai['x0'][i]+s/2,ai['x1'][i],s),np.arange(ai['y0'][i]+s/2,ai['y1'][i],s))]; m=shapely.contains_xy(g,xx,yy) if len(xx) else np.zeros(0,bool); xx,yy=xx[m],yy[m]
        if len(xx)==0: q=g.representative_point(); xx,yy=np.array([q.x]),np.array([q.y])
        E.append(pts(xx,yy,G(xx,yy)+h,c,p,k,2))
    for i in np.nonzero((ai['cls']==20)&(vv>12))[0]: grid(i,120,32,PAL[0] if ai['seed'][i]&1 else PAL[4],160000,4)
    for i in np.nonzero(ai['cls']==16)[0]: # container yards have high masts, working quays and small yards 12 m posts with the same light per area
        if ai['area'][i]>120000: grid(i,95,24,PAL[4],90000,3)
        else: grid(i,25,12,PAL[4],6200,3)
    for i in np.nonzero(ai['cls']==51)[0]: grid(i,9,4.2,PAL[4],2600,9)
    for i in np.nonzero((ai['cls']==9)&(vv>12)&(ai['area']>500))[0]: grid(i,28,7,PAL[3],4500,0)
    for c,w_,col,s in((21,30,lum((1,.95,.8)),60),(20,12.5,lum((.05,.15,1)),30)):    # runway / taxiway edge lights
        for i in np.nonzero((I['cls']==c)&(samp(vi,I['x0'],I['y0'])>5))[0]:
            v=V[I['v0'][i]:I['v0'][i]+I['nv'][i],:2]; d=np.hypot(*np.diff(v,axis=0).T); S=np.r_[0,np.cumsum(d)]; u=np.arange(0,S[-1],s)
            if len(u)<2: continue
            x=np.interp(u,S,v[:,0]); y=np.interp(u,S,v[:,1]); tx,ty=np.gradient(x),np.gradient(y); l=np.hypot(tx,ty)+1e-6
            for e in(-1,1): xx,yy=x-ty/l*w_*e,y+tx/l*w_*e; E.append(pts(xx,yy,G(xx,yy)+.4,col,300 if c==21 else 60,3,2))
    B=np.load(F('bld_items.npy'),mmap_mode='r'); n_=len(np.load(D+'bld_items.npy',mmap_mode='r')); b=B[n_:] if EDGE else B; b=b[b['h']>150]; x=(b['x0']+b['x1'])/2; y=(b['y0']+b['y1'])/2; E.append(pts(x,y,G(x,y)+b['h']+1.5,lum((1,.06,.03)),900,6,2))   # aviation obstruction lights (rule)
    a=np.concatenate(E); a=a[np.isfinite(a['z'])&(a['x']>X0)&(a['x']<X1)&(a['y']>Y0)&(a['y']<Y1)]
    if EDGE: a=a[(a['x']<=EXTENT[0])|(a['y']<=EXTENT[1])]
    # lamps over open water need something to stand on: a road bridge, a pier or a breakwater
    import pyarrow.parquet as pq
    c=np.nonzero(np.isin(a['kind'],(0,3,4,9)))[0]; sea=np.zeros(len(a),bool); T=pq.read_table(F('water_poly.parquet')); wk=T['kind'].to_numpy(); tr=shapely.STRtree(shapely.points(a['x'][c],a['y'][c])); wet=np.zeros(len(c),bool); dry=np.zeros(len(c),bool)
    for j in range(len(T)):
        bb=[T[n][j].as_py() for n in('x0','y0','x1','y1')]; q=tr.query(shapely.box(*bb))
        if len(q)==0: continue
        g=shapely.from_wkb(T['geometry'][j].as_py()); g=g if g.is_valid else shapely.make_valid(g); shapely.prepare(g); q=q[shapely.contains_xy(g,a['x'][c[q]],a['y'][c[q]])]; (dry if wk[j]==0 else wet)[q]=True
    for i in np.nonzero(ai['cls']==11)[0]:
        q=tr.query(shapely.box(ai['x0'][i],ai['y0'][i],ai['x1'][i],ai['y1'][i])); 
        if len(q): g=poly(i).buffer(1.5); dry[q[shapely.contains_xy(g,a['x'][c[q]],a['y'][c[q]])]]=True
    s=np.nonzero(wet&~dry)[0]; P=[];W=[]
    for i in np.nonzero((I['flags']&1>0)|(I['cls']==37))[0]:
        v=V[I['v0'][i]:I['v0'][i]+I['nv'][i],:2]; d=np.hypot(*np.diff(v,axis=0).T); S=np.r_[0,np.cumsum(d)]
        if S[-1]<.1: continue
        u=np.linspace(0,S[-1],max(2,int(S[-1]/5)+1)); P.append(np.c_[np.interp(u,S,v[:,0]),np.interp(u,S,v[:,1])]); W.append(np.full(len(u),I['width'][i]))
    P=np.concatenate(P) if P else np.full((1,2),1e9);W=np.concatenate(W) if W else np.zeros(1); d,j=cKDTree(P).query(np.c_[a['x'][c[s]],a['y'][c[s]]]); s=s[d>W[j]*.5+5]; a=np.delete(a,c[s]); print('lamps over open water dropped',len(s),'of',int(wet.sum()),flush=True); del T,P,W,tr
    if EDGE:
        o=np.load(D+'lights.npy'); np.save(ST+'lights.tmp.npy',np.concatenate([o,a])); os.replace(ST+'lights.tmp.npy',ST+'lights.npy'); print('old',len(o),'new',len(a),'kinds',np.bincount(a['kind']),'q',np.bincount(a['q']),time.time()-t0); sys.exit()   # lights_tiles.npy stays with the old extent
    k=((a['y']-Y0)/2000).astype(int).clip(0,119)*143+((a['x']-X0)/2000).astype(int).clip(0,142); a=a[np.argsort(k,kind='stable')]; c=np.bincount(k,minlength=120*143); t=np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(120,143,2).astype('i8')
    for n_,q_ in(('lights',a),('lights_tiles',t)): np.save(OUT+n_+'.tmp.npy',q_)
    for n_ in('lights','lights_tiles'): os.replace(OUT+n_+'.tmp.npy',OUT+n_+'.npy')
    print(len(a),'kinds',np.bincount(a['kind']),'q',np.bincount(a['q']),time.time()-t0)
