"""Per block: match GBA heights to footprints + shape / landuse / neighbourhood features -> raw/buildings/feat/{by}_{bx}.parquet"""
import sys,os,glob,json,shapely,numpy as np,pyarrow as pa,pyarrow.parquet as pq,time,re
from scipy.spatial import cKDTree
A='/home/user/prd-atlas'; R=A+'/data/raw/buildings/'; os.makedirs(R+'feat',exist_ok=True)
LU=['none','residential','industrial','commercial','school','farm','construction','military','green','transport','religious','hospital','sport','utility','village']
def landuse():
    T=pq.read_table(A+'/data/raw/ground/areas.parquet'); k=T['k'].to_pylist(); tg=T['tags'].to_pylist(); o=[]
    for i,(a,t) in enumerate(zip(k,tg)):
        t=json.loads(t); l=t.get('landuse'); am=t.get('amenity'); n=(t.get('name') or '')+' '+(t.get('name:zh') or ''); c=0
        vill=bool(re.search(r'(村|圍|围|旧村|老围|坊)\s*$|村$|村 ',n)) and not re.search('花园|小区|公寓|邨|新邨|度假|工业|园区|广场',n)
        if l in('residential',): c=14 if vill else 1
        elif t.get('place') in('village','hamlet'): c=14
        elif t.get('place') in('neighbourhood','quarter') : c=14 if vill else 1
        elif l in('industrial','warehouse','port','depot'): c=2
        elif l in('commercial','retail'): c=3
        elif am in('school','university','college','kindergarten') or l in('education','institutional'): c=4
        elif l in('farmland','aquaculture','farmyard','orchard','greenhouse_horticulture','plant_nursery'): c=5
        elif l in('construction','brownfield'): c=6
        elif l=='military': c=7
        elif t.get('leisure') in('park','garden','nature_reserve','golf_course') or l in('forest','grass','cemetery','recreation_ground'): c=8
        elif l=='railway' or am in('bus_station','parking','ferry_terminal') or t.get('aeroway') in('aerodrome','terminal','apron'): c=9
        elif am=='place_of_worship' or l=='religious': c=10
        elif am in('hospital','clinic'): c=11
        elif t.get('leisure') in('stadium','sports_centre','track','sports_hall'): c=12
        elif am in('fuel',) or t.get('power') in('substation','plant') or t.get('man_made') in('works','wastewater_plant','water_works'): c=13
        if c: o.append((i,c,bool(re.search('花园|花園|小区|公寓|邨|苑|豪庭|公馆|府|湾|居|estate|court|garden',n.lower())) if c==1 else False))
    ix=[x[0] for x in o]; g=shapely.from_wkb(np.array(T['geom'].take(pa.array(ix)).to_pylist(),object)); return g,np.array([x[1] for x in o],'u1'),np.array([x[2] for x in o],'u1')
def rd(kind,by,bx,cols=None):
    p=f'{R}blk/{kind}_{by}_{bx}.parquet'; return pq.read_table(p,columns=cols) if os.path.exists(p) else None
def main():
    lg,lc,le=landuse(); la=shapely.area(lg); od=np.argsort(-la); lg,lc,le,la=lg[od],lc[od],le[od],la[od]; lt=shapely.STRtree(lg); print('landuse',np.bincount(lc),flush=True)
    t0=time.time()
    for p in sorted(glob.glob(R+'blk/ov_*.parquet')):
        by,bx=map(int,p[:-8].split('_')[-2:]); T=pq.read_table(p,columns=['osm','area','geom']); g=shapely.from_wkb(np.array(T['geom'].to_pylist(),object)); n=len(g); ar=T['area'].to_numpy()
        b=shapely.bounds(g); lo=b[:,:2].min(0)-400; hi=b[:,2:].max(0)+400; GG=[];GH=[];GV=[];GS=[]
        for dy in(-1,0,1):
            for dx in(-1,0,1):
                q=rd('gba',by+dy,bx+dx)
                if q is None: continue
                qg=shapely.from_wkb(np.array(q['geom'].to_pylist(),object)); qb=shapely.bounds(qg); k=(q['height'].to_numpy()>0)&(qb[:,2]>lo[0])&(qb[:,0]<hi[0])&(qb[:,3]>lo[1])&(qb[:,1]<hi[1])
                GG.append(qg[k]);GH.append(q['height'].to_numpy()[k]);GV.append(q['var'].to_numpy()[k]);GS.append(np.array(q['source'].to_pylist())[k]=='osm')
        cx,cy=(b[:,0]+b[:,2])/2,(b[:,1]+b[:,3])/2; C=np.column_stack([cx,cy]); F={}
        f0=lambda v=np.nan:np.full(n,v,'f4')
        gh_w,gh_x,gcov,gvar,gba_a=f0(),f0(),f0(0),f0(),f0(); un=np.zeros(0,int)
        if GG and sum(map(len,GG)):
            GG=np.concatenate(GG);GH=np.concatenate(GH);GV=np.concatenate(GV); ga=shapely.area(GG)
            i,j=shapely.STRtree(GG).query(g,predicate='intersects'); ia=np.empty(len(i))
            for s in range(0,len(i),200000):
                e=slice(s,s+200000)
                try: ia[e]=shapely.area(shapely.intersection(g[i[e]],GG[j[e]]))
                except Exception: ia[e]=shapely.area(shapely.intersection(shapely.buffer(g[i[e]],0),shapely.buffer(GG[j[e]],0)))
            S=np.bincount(i,ia,n); gcov=(S/ar).astype('f4'); ok=S>0.05*ar; gh_w[ok]=(np.bincount(i,ia*GH[j],n)/np.maximum(S,1e-6))[ok]
            sig=(ia>0.2*ar[i])|(ia>0.5*ga[j]); mx=np.zeros(n); np.maximum.at(mx,i[sig],GH[j[sig]]); gh_x[mx>0]=mx[mx>0]
            o=np.argsort(ia,kind='stable'); best=np.full(n,-1); best[i[o]]=j[o]; h=(best>=0)&ok; gvar[h]=GV[best[h]]; gba_a[h]=ga[best[h]]
            cg=shapely.get_coordinates(shapely.centroid(GG)); KG=cKDTree(cg)
            d,q=KG.query(C,k=min(24,len(cg)),distance_upper_bound=250,workers=2); d=d.reshape(n,-1);q=q.reshape(n,-1); hh=np.append(GH,np.nan)[q].astype('f4'); hh[~np.isfinite(d)]=np.nan; e=~np.isfinite(hh).any(1); hh[e,0]=0
            F['nb_med']=np.nanmedian(hh,1); F['nb_p90']=np.nanpercentile(hh,90,axis=1).astype('f4'); F['nb_max']=np.nanmax(hh,1)
            F['nb_med'][e]=np.nan;F['nb_p90'][e]=np.nan;F['nb_max'][e]=np.nan
            # GBA polygons without any Overture footprint -> additions
            cov=np.bincount(j,ia,len(GG)); inb=(np.floor((cg[:,0]+150000)/20000)==bx)&(np.floor((cg[:,1]+120000)/20000)==by); un=np.nonzero(inb&(cov<0.05*ga)&(ga>30))[0]
            pq.write_table(pa.table(dict(h=pa.array(GH[un],pa.float32()),var=pa.array(GV[un],pa.float32()),area=pa.array(ga[un],pa.float32()),geom=pa.array(shapely.to_wkb(GG[un]),pa.binary()))),f'{R}feat/add_{by}_{bx}.parquet',compression='zstd')
        else:
            for c in('nb_med','nb_p90','nb_max'): F[c]=f0()
        K=cKDTree(C); k0=min(13,n); d,q=K.query(C,k=k0,workers=2); d=d.reshape(n,-1);q=q.reshape(n,-1)
        F['d1']=(d[:,1] if k0>1 else f0(999)).astype('f4'); F['d12']=d[:,-1].astype('f4'); F['nb_area']=np.median(ar[q],1).astype('f4'); F['n60']=K.query_ball_point(C,60,return_length=True,workers=2).astype('f4'); F['n200']=K.query_ball_point(C,200,return_length=True,workers=2).astype('f4')
        mr=shapely.minimum_rotated_rectangle(g); mc=shapely.get_coordinates(shapely.get_exterior_ring(mr)); 
        L=np.zeros(n);Wd=np.zeros(n);ang=np.zeros(n)
        cnt=shapely.get_num_coordinates(mr); st=np.r_[0,np.cumsum(cnt)[:-1]]; ok=cnt==5
        e1=mc[st[ok]+1]-mc[st[ok]]; e2=mc[st[ok]+2]-mc[st[ok]+1]; l1=np.hypot(*e1.T);l2=np.hypot(*e2.T); L[ok]=np.maximum(l1,l2);Wd[ok]=np.minimum(l1,l2); m=np.where((l1>=l2)[:,None],e1,e2); ang[ok]=np.degrees(np.arctan2(m[:,1],m[:,0]))%180
        F['L'],F['W'],F['ang']=L.astype('f4'),Wd.astype('f4'),ang.astype('f4'); F['rect']=(ar/np.maximum(L*Wd,1)).astype('f4'); pe=shapely.length(g); F['comp']=(4*np.pi*ar/pe**2).astype('f4'); F['nv']=shapely.get_num_coordinates(g).astype('f4'); F['holes']=shapely.get_num_interior_rings(g).astype('f4')
        i,j=lt.query(shapely.points(C),predicate='intersects'); lu=np.zeros(n,'u1');es=np.zeros(n,'u1');lar=np.zeros(n,'f4')
        o=np.argsort(j,kind='stable'); i,j=i[o],j[o]; lu[i]=lc[j]; lar[i]=la[j]; np.maximum.at(es,i,le[j])  # smallest wins (sorted by size desc)
        F.update(gh_w=gh_w,gh_x=gh_x,gcov=gcov,gvar=gvar,gba_a=gba_a,lu=lu,est=es,lar=lar,x=cx.astype('f4'),y=cy.astype('f4'),area=ar.astype('f4'))
        pq.write_table(pa.table({c:pa.array(v) for c,v in F.items()}),f'{R}feat/f_{by}_{bx}.parquet',compression='zstd'); print(by,bx,n,'gba-matched %.2f'%np.mean(np.isfinite(gh_w)),'add',len(un),round(time.time()-t0),flush=True)
if __name__=='__main__': main()
