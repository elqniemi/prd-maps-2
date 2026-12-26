"""gradefix.py [dir [x0,y0,x1,y1]]: last height step of the road layer (after hkmerge.py lines, before detail.py).
Gradient limit for motorway, trunk and primary bridges: heights change as little as possible (sum of absolute changes, linear program), end points shared by several ways stay shared.
A too short ramp gets an embankment on the adjoining ground way: that way is split, the raised part has z and flags 1|64 (1 alone when more than 8 m high), a sunken part 1|128 (never a tunnel: no such tunnel is mapped). Compliant heights are not touched."""
import sys,os,json,numpy as np,shapely,rasterio,pyarrow as pa,pyarrow.parquet as pq
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra,connected_components; from scipy.spatial import cKDTree; from scipy.optimize import linprog
A='/home/user/prd-atlas'; sys.path[:0]=[A+'/src/ground',A+'/src/common']; import build; from build import D,R,Dem,say; from deckfix import official; from proj import ll2xy
LIM={1:.06,2:.08,3:.105,4:.13,14:.12,15:.12,16:.12}; ROAD=(1,2,3,4,5,6,7,14,15,16,17); REACH,GR=300.,160.; EMB,CUT=64,128
key=lambda q:(np.round(q[:,0]*4).astype('i8')+10**7)*(2*10**8)+np.round(q[:,1]*4).astype('i8')+10**7
def runs(k): e=np.diff(np.r_[0,k.astype(int),0]); return list(zip(np.nonzero(e==1)[0],np.nonzero(e==-1)[0]))
def ground():
    d=Dem(); h=rasterio.open(D+'dem_hk5.tif'); a=h.read(1); T=h.transform; nd=h.nodata
    def f(x,y):
        z=d(x,y); c=((x-T.c)/T.a).astype(int); r=((y-T.f)/T.e).astype(int); k=(c>=0)&(r>=0)&(c<a.shape[1])&(r<a.shape[0]); v=np.full(len(x),np.nan); v[k]=a[r[k],c[k]]; ok=np.isfinite(v)&(v>-50)&((v!=nd) if nd is not None else True); return np.where(ok,v,z)
    return f
def solve(z0,wu,wd,fl,ce,a,b,lim):
    """min sum wu*raise+wd*lower + 30*(shortfall below floor / excess over ceiling), |z_a-z_b|<=lim"""
    n=len(z0); hf=np.nonzero(np.isfinite(fl))[0]; hc=np.nonzero(np.isfinite(ce))[0]; nf,nc,m=len(hf),len(hc),len(a); N=2*n+nf+nc; r=np.arange(m); one=np.ones
    E=coo_matrix((np.r_[one(m),-one(m),-one(m),one(m)],(np.r_[r,r,r,r],np.r_[a,a+n,b,b+n])),(m,N)); d=z0[a]-z0[b]; q=np.arange(nf); F=coo_matrix((np.r_[-one(nf),one(nf),-one(nf)],(np.r_[q,q,q],np.r_[hf,hf+n,2*n+q])),(nf,N)); q=np.arange(nc); C=coo_matrix((np.r_[one(nc),-one(nc),-one(nc)],(np.r_[q,q,q],np.r_[hc,hc+n,2*n+nf+q])),(nc,N))
    from scipy.sparse import vstack
    s=linprog(np.r_[wu,wd,np.full(nf+nc,300.)],A_ub=vstack([E,-E,F,C]).tocsr(),b_ub=np.r_[lim-d,lim+d,(z0-fl)[hf],(ce-z0)[hc]],bounds=(0,None),method='highs'); assert s.status==0,s.message; return z0+s.x[:n]-s.x[n:2*n]
def main(S,box=None,far=None):
    ft=cKDTree(far) if far is not None else None; FR,NEAR=600.,600.          # places that stay too steep get a longer reach in a second pass
    I=np.load(S+'ln_items.npy'); V=np.load(S+'ln_verts.npy'); T=pq.read_table(S+'ln_names.parquet'); ex=np.load((S if S!=D else R)+'hk_ln_extra.npy'); c=I['cls']; f=I['flags']; assert not (f&(EMB|CUT)).any(),'already done: run build.py lines and hkmerge.py lines first'
    v0=I['v0'].astype('i8'); nv=I['nv'].astype('i8'); G=lambda i:V[v0[i]:v0[i]+nv[i]].astype(float); fin=np.add.reduceat(np.isfinite(V[:,2]).astype(int),v0)==nv
    road=np.isin(c,ROAD)&((f&2)==0)&(ex['sub']!=33)&(nv>1); road&=True if box is None else ((I['x0']+I['x1'])/2>box[0])&((I['x0']+I['x1'])/2<box[2])&((I['y0']+I['y1'])/2>box[1])&((I['y0']+I['y1'])/2<box[3]); bi=np.nonzero(road&((f&1)>0)&fin)[0]; dem=ground(); say('bridge road lines',len(bi))
    co=np.concatenate([G(i) for i in bi]); own=np.repeat(bi,nv[bi]); sm=own[1:]==own[:-1]; L=np.hypot(*np.diff(co[:,:2],axis=0).T); dz=abs(np.diff(co[:,2])); g=np.array([LIM.get(k,.16) for k in range(256)]); big=np.isin(c[own[1:]],(1,2,3)); bad=sm&big&(dz-g[c[own[1:]]]*np.maximum(L,.2)>.1); 
    k_=key(co); u,inv=np.unique(k_,return_inverse=True); lo=np.full(len(u),np.inf); hi=-lo; np.minimum.at(lo,inv,co[:,2]); np.maximum.at(hi,inv,co[:,2]); stp=(hi-lo)>.3
    seeds=np.concatenate([co[1:][bad][:,:2],co[:-1][bad][:,:2],co[stp[inv]&np.isin(c[own],(1,2,3))][:,:2]]); say('edges over the limit',int(bad.sum()),'on lines',len(np.unique(own[1:][bad])),'shared points with a height step',int(stp.sum()))
    # all road lines near a fault, ground ways cut into 10 m pieces
    t=cKDTree(seeds); rd=np.nonzero(road&(((f&1)==0)|fin))[0]; cx=np.c_[(I['x0'][rd]+I['x1'][rd])/2.,(I['y0'][rd]+I['y1'][rd])/2.]; hd=np.hypot(I['x1'][rd]-I['x0'][rd],I['y1'][rd]-I['y0'][rd])/2.; ds,_=t.query(cx); kf=ft.query(cx)[0]<hd+NEAR+FR if ft else np.zeros(len(rd),bool); m=(ds<hd+REACH+20)|kf; rd,kf=rd[m],kf[m]; keep=[]
    for i,w in zip(rd,kf):
        if w and ft.query(G(i)[:,:2])[0].min()<NEAR+100: keep.append(True); continue
        # bounding circles are generous: test the line itself
        q=G(i)[:,:2]; keep.append(shapely.length(shapely.LineString(q))<60 or t.query(q if f[i]&1 else shapely.get_coordinates(shapely.segmentize(shapely.LineString(q),60.)))[0].min()<(REACH if f[i]&1 else GR+60)+30)
    rd=rd[np.array(keep)]
    P=[];O=[]
    for i in rd:
        q=G(i)
        if not f[i]&1: p=shapely.get_coordinates(shapely.segmentize(shapely.LineString(q[:,:2]),10.)); q=np.c_[p,np.full(len(p),np.nan)]
        P.append(q); O.append(np.full(len(q),i))
    cnt=np.array([len(p) for p in P]); st=np.r_[0,np.cumsum(cnt)]; P=np.concatenate(P); O=np.concatenate(O); isb=(f[O]&1)>0; zg=dem(P[:,0],P[:,1]); u,inv=np.unique(key(P),return_inverse=True); n=len(u); nb=np.bincount(inv[isb],minlength=n); zb=np.zeros(n); zs=np.bincount(inv[isb],P[isb,2],n); hasb=nb>0; zb[hasb]=zs[hasb]/nb[hasb]; gz=np.bincount(inv,zg,n)/np.bincount(inv,minlength=n); xy=np.zeros((n,2)); xy[inv]=P[:,:2]
    # a point where ways of different height meet: take the height that most neighbouring points agree with (the outlier fit loses)
    z0=np.where(hasb,zb,gz); sm=O[1:]==O[:-1]; a,b=inv[:-1][sm],inv[1:][sm]; cl=c[O[1:]][sm]; eb=isb[1:][sm]; el=np.maximum(np.hypot(*(xy[a]-xy[b]).T),.2); ok=a!=b; a,b,cl,eb,el=(q[ok] for q in(a,b,cl,eb,el)); lo=np.full(n,np.inf); hi=-lo; np.minimum.at(lo,inv[isb],P[isb,2]); np.maximum.at(hi,inv[isb],P[isb,2])
    WI=T['osm_way_id'].to_numpy()[O]
    for o in json.load(open(A+'/src/ground/bridge_overrides.json')).get('refit',[]):   # wrong survey fit: straight between the ends of the given chain of ways
        r=np.nonzero(np.isin(WI,o['ways'])&isb)[0]
        if not len(r): continue
        e=np.nonzero(np.isin(WI[1:],o['ways'])&(O[1:]==O[:-1]))[0]; q=np.unique(inv[r]); lo_=np.full(n,-1); lo_[q]=np.arange(len(q)); x,y=lo_[inv[e]],lo_[inv[e+1]]; w=np.hypot(*(P[e,:2]-P[e+1,:2]).T); H=coo_matrix((w,(x,y)),(len(q),)*2).tocsr(); H=H.maximum(H.T); en=np.nonzero(np.diff(H.indptr)==1)[0]; assert len(en)==2,(o['bridge'],len(en)); d=dijkstra(H,False,en); z0[q]=(z0[q[en[0]]]*d[1]+z0[q[en[1]]]*d[0])/d[:,en[1]].max(); say('refit',o['bridge'],len(q),'points',z0[q[en]].round(1))
    lim=g[cl]*el; cur=abs(z0[a]-z0[b]); hard=eb&np.isin(cl,(1,2,3)); lim=np.where(hard,lim,np.maximum(lim,cur+.01)); viol=hard&(cur-lim>.1); src=np.unique(np.r_[a[viol],b[viol],np.nonzero(hasb&(hi-lo>.3))[0]]); W=coo_matrix((el,(a,b)),(n,n)).tocsr(); W=W.maximum(W.T); q=W.tocoo(); W2=coo_matrix((np.r_[q.data,np.full(len(src),1e-3)],(np.r_[q.row,np.full(len(src),n)],np.r_[q.col,src])),(n+1,n+1)).tocsr(); dist=dijkstra(W2,True,n,limit=FR if ft else REACH)[:n]; nr=ft.query(xy)[0]<NEAR if ft else np.zeros(n,bool); RB=np.where(nr,FR,REACH); RG=np.where(nr,FR,GR); reg=(dist<=RB)&hasb; r=np.nonzero(reg)[0]; W3=coo_matrix((np.r_[q.data,np.full(len(r),1e-3)],(np.r_[q.row,np.full(len(r),n)],np.r_[q.col,r])),(n+1,n+1)).tocsr(); dg=dijkstra(W3,True,n,limit=FR if ft else GR)[:n]; reg|=(dg<=RG)&~hasb; left=np.where(hasb,RB-dist,RG-dg)          # way left to the edge of the solved area
    k=~eb&np.isin(cl,(1,2,3))&(np.minimum(left[a],left[b])>50); lim[k]=np.clip(cur[k],(g[cl]*el)[k],.115*el[k])   # ground part of the same road: terrain slope up to 11.5 % stays (30 m terrain is rough), except the last 50 m where it returns to the terrain
    say('points',n,'in reach of a fault',int(reg.sum()),'of them ground',int((reg&~hasb).sum()))
    # weights: length each point stands for; surveyed / published decks and water spans stay, floors and ceilings at crossings
    ln=np.bincount(a,el/2,n)+np.bincount(b,el/2,n); wu=ln.copy(); wd=ln.copy(); wd[~hasb]*=1.5; hk=(xy[:,0]>12000)&(xy[:,0]<82000)&(xy[:,1]<-36500)&(xy[:,1]>-84000)&hasb; wu[hk]*=2; wd[hk]*=2; wt=np.zeros(n,bool); r=np.nonzero(reg&hasb)[0]; r=r[np.argsort(-xy[r,1])]; wt[r]=np.array([v[0] for v in rasterio.open(D+'landcover_10.tif').sample(xy[r])])==1; fl=np.full(n,-np.inf); ce=np.full(n,np.inf); fl[wt&hasb]=z0[wt&hasb]
    fix=np.zeros(n,bool); m1=np.zeros(n,bool); m1[inv[isb&(c[O]==1)]]=True; r=np.nonzero(m1)[0]; fix[r]=np.isfinite(official(xy[r],1,ll2xy)); pt=shapely.points(xy); OV=json.load(open(A+'/src/ground/bridge_overrides.json')); SP=[(s['axis'],s['deck'],s.get('r',45)) for B in json.load(open(A+'/src/ground/bridges_src.json')) for s in B['spans']]+[(o['axis'],o['deck_z'],o['r']) for o in OV['shared_deck']]
    for ax,dk,r_ in SP:
        l=shapely.LineString(np.column_stack(ll2xy(*np.array(ax,float).T))); k=np.nonzero(shapely.dwithin(l,pt,r_+20)&hasb)[0]; fix[k]|=abs(z0[k]-np.interp(shapely.line_locate_point(l,pt[k],normalized=True),np.linspace(0,1,np.size(dk)),np.atleast_1d(dk)))<.4
    wu[fix]=wd[fix]=500*np.maximum(ln[fix],1); edge=np.zeros(n,bool); q=reg[a]&~reg[b]; edge[a[q]]=True; q=reg[b]&~reg[a]; edge[b[q]]=True; edge|=reg&(left<15); wu[edge]=wd[edge]=500*np.maximum(ln[edge],1)
    ae,be=np.nonzero(reg[a]&reg[b]&eb)[0],None; sg=shapely.linestrings(np.stack([xy[a[ae]],xy[b[ae]]],1)); al=np.nonzero(np.isin(c,ROAD+(18,22,23,24,25))&((f&2)==0)&(nv>1))[0]; ds,_=t.query(np.c_[(I['x0'][al]+I['x1'][al])/2.,(I['y0'][al]+I['y1'][al])/2.]); al=al[ds<np.hypot(I['x1'][al]-I['x0'][al],I['y1'][al]-I['y0'][al])/2.+(NEAR+FR if ft else REACH)+50]
    XA=[G(i) for i in al]; ls=np.array([shapely.LineString(q[:,:2]) for q in XA],object); i1,i2=shapely.STRtree(sg).query(ls,predicate='crosses'); cp=shapely.centroid(shapely.intersection(sg[i2],ls[i1])); pc=shapely.get_coordinates(cp); fz=dem(pc[:,0],pc[:,1]); e=ae[i2]; tt=np.clip(np.hypot(*(pc-xy[a[e]]).T)/el[e],0,1); zu=z0[a[e]]*(1-tt)+z0[b[e]]*tt; zl=fz.copy()
    for j in range(len(i1)):
        i=al[i1[j]]
        if f[i]&1 and fin[i]: q=XA[i1[j]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(q[:,:2],axis=0).T))]; zl[j]=np.interp(shapely.line_locate_point(ls[i1[j]],cp[j]),s,q[:,2])
    up=zu-zl>3; dn=zl-zu>3
    for q in(a[e],b[e]): np.maximum.at(fl,q[up],np.minimum(z0[q],zl+5.8)[up]); np.minimum.at(ce,q[dn],np.maximum(z0[q],zl-5.8)[dn])
    say('crossings below',int(up.sum()),'above',int(dn.sum()),'fixed points',int((fix&reg).sum()))
    ke=np.nonzero(reg[a]&reg[b])[0]; nc,lab=connected_components(coo_matrix((np.ones(len(ke)),(a[ke],b[ke])),(n,n)),False); z=z0.copy(); hv=np.zeros(nc,bool); hv[lab[src]]=True; od=np.argsort(lab[a[ke]],kind='stable'); lb=lab[a[ke]][od]; se=np.searchsorted(lb,np.arange(nc+1)); no=np.argsort(lab,kind='stable'); sn=np.searchsorted(lab[no],np.arange(nc+1)); loc=np.zeros(n,int); mx=0
    for h in np.nonzero(hv)[0]:
        q=no[sn[h]:sn[h+1]]; ed=ke[od[se[h]:se[h+1]]]
        if not len(ed): continue
        loc[q]=np.arange(len(q)); z[q]=solve(z0[q],wu[q],wd[q],fl[q],ce[q],loc[a[ed]],loc[b[ed]],lim[ed]); mx=max(mx,len(q))
    ch=z-z0; m=reg&(abs(ch)>.05); say('areas solved',int(hv.sum()),'largest',mx,'points; bridge points changed',int((m&hasb).sum()),'raised q50/95/max',np.percentile(ch[m&hasb&(ch>0)],[50,95,100]).round(2),'lowered',np.percentile(-ch[m&hasb&(ch<0)],[50,95,100]).round(2),'| ground points raised',int((m&~hasb&(ch>0)).sum()),'lowered',int((m&~hasb&(ch<0)).sum()),'| fixed points moved >0.3 m',int((fix&(abs(ch)>.3)).sum()),'below floor >0.5 m',int(((fl-z>.5)&reg).sum()))
    k=np.isin(cl,(1,2,3))&reg[a]&reg[b]&(abs(z[a]-z[b])>.13*el+.15)&(eb|(np.maximum(abs(z[a]-gz[a]),abs(z[b]-gz[b]))>1.5)); say('edges left above 12 %',int(k.sum()),'length',round(el[k].sum()))
    if ft is None and k.any(): return (xy[a[k]]+xy[b[k]])/2
    # write back; ground ways with raised or sunken parts are split
    new=[]; drop=[]; z_=z[inv]; hg=z_-zg; km=dict(emb=0.,via=0.,cut=0.,deep=0.); mv=m[inv]; HI=[]
    def pieces(st_,s,least):
        """states per point -> [(start,stop,state)], neighbours share a point; pieces shorter than `least` m join the longer neighbour"""
        c_=[[x,y,int(st_[x])] for x,y in zip(*(lambda b:(np.r_[0,b],np.r_[b,len(st_)]))(np.nonzero(np.diff(st_))[0]+1))]
        while len(c_)>1:
            l=[s[min(q[1],len(s)-1)]-s[max(q[0]-1,0)] for q in c_]; k=int(np.argmin(l))
            if l[k]>=least: break
            o_=1 if k==0 else k-1 if k==len(c_)-1 or l[k-1]>=l[k+1] else k+1; c_[k][2]=c_[o_][2]; e_=[]
            for q in c_:
                if e_ and e_[-1][2]==q[2]: e_[-1][1]=q[1]
                else: e_.append(q)
            c_=e_
        return c_
    def cut_up(i,p,zz,h,sta,s,least):
        c_=pieces(sta,s,least)
        if len(c_)==1 and c_[0][2]==0: return False
        for k,(x,y,w) in enumerate(c_):                        # the shared point belongs to the piece above the ground
            if k and not(w==0 and not f[i]&1): x-=1
            elif k: x-=1
            q=np.c_[p[x:y,:2],zz[x:y]]; l=s[y-1]-s[x]; fl_=int(f[i])
            if len(q)<2: continue
            if w==0 and not fl_&1: q[:,2]=np.nan
            elif w==1: hi_=np.median(h[x:y]); HI.append((hi_,l)); fl_|=1 if hi_>8 else 1|EMB; km['via' if hi_>8 else 'emb']+=l/1e3
            elif w==2: fl_|=1|CUT; km['cut']+=l/1e3; km['deep']+=l/1e3*(np.median(h[x:y])<-20)
            new.append((i,q,fl_))
        drop.append(i); return True
    for j,i in enumerate(rd):
        s0,s1=st[j],st[j+1]; p=P[s0:s1]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))]
        if f[i]&1:
            V[v0[i]:v0[i]+nv[i],2]=z_[s0:s1]; h=np.where(mv[s0:s1],hg[s0:s1],0.)
            if h.min()<-1.5: cut_up(i,p,z_[s0:s1],h,np.where(h<-1.5,2,0),s,25)
            continue
        h=np.where(hasb[inv[s0:s1]]|mv[s0:s1],hg[s0:s1],0.); r=abs(h)>.35
        if not r.any(): continue
        zz=np.where(r|(abs(h)>.05),z_[s0:s1],zg[s0:s1]+.05); cut_up(i,p,zz,h,np.where(h>.35,1,np.where(h<-.35,2,0)),s,12)
    HI=np.array(HI) if HI else np.zeros((1,2)); say('raised ground ways: height q50/90/99/max',np.percentile(HI[:,0],[50,90,99,100]).round(1))
    kp=np.ones(len(I),bool); kp[drop]=False; old=np.nonzero(kp)[0]; sr=np.r_[old,np.array([x[0] for x in new],int)]; J=I[sr].copy(); geo={len(old)+k:x for k,x in enumerate(new)}
    for k,(i,q,fl_) in geo.items(): J['flags'][k]=fl_; J['nv'][k]=len(q); J['x0'][k],J['y0'][k]=q[:,:2].min(0); J['x1'][k],J['y1'][k]=q[:,:2].max(0)
    o=np.argsort(np.clip(((J['y0']+J['y1'])/2-build.Y0)//2000,0,build.NTY-1)*build.NTX+np.clip(((J['x0']+J['x1'])/2-build.X0)//2000,0,build.NTX-1),kind='stable'); s=np.r_[0,np.cumsum(J['nv'][o].astype('i8'))]; U=np.full((s[-1],3),np.nan,'f4')
    for k,j in enumerate(o): U[s[k]:s[k+1]]=geo[j][1] if j in geo else V[v0[sr[j]]:v0[sr[j]]+nv[sr[j]]]
    J=J[o]; J['v0']=s[:-1]; build.D=S; hs=np.load(S+'ln_hks.npy') if os.path.exists(S+'ln_hks.npy') else None
    build.save('ln_verts.npy',U); build.save('ln_items.npy',J); build.tileindex(J,'ln'); hs is not None and build.save('ln_hks.npy',np.where((J['flags']&3)>0,0,hs[sr[o]]).astype('u1')); np.save((S if S!=D else R)+'hk_ln_extra.npy',ex[sr[o]]); E=T.take(pa.array(sr[o])); E=E.set_column(E.schema.get_field_index('i'),'i',pa.array(np.arange(len(J)),pa.uint32())); pq.write_table(E,S+'ln_names.parquet.tmp',compression='zstd'); os.replace(S+'ln_names.parquet.tmp',S+'ln_names.parquet')
    say('ways split',len(drop),'into',len(new),'km:',{k:round(v,1) for k,v in km.items()},'lines now',len(J))
if __name__=='__main__':
    arg=(sys.argv[1] if len(sys.argv)>1 else D,[float(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else None); far=main(*arg)
    if far is not None: main(*arg,far)
