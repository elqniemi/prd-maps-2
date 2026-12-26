"""signs.npy + signs.parquet: signboards. Real names (OpenStreetMap, Overture places), real panels in Hong Kong (Buildings Department signboard database). docs/lumen.md"""
# after this script: sign_walls.py check, sign_walls.py write (walls and roofs of the real meshes, rooftop names)
import sys,json,re,time,numpy as np,numba as nb,rasterio,pyarrow as pa,pyarrow.parquet as pq,shapely
sys.path.insert(0,'/home/user/prd-atlas/src/common'); sys.path.insert(1,'/home/user/prd-atlas/data/raw/lumen/py'); from proj import ll2xy,EXTENT,A; from opencc import OpenCC
D=A+'/data/derived/'; R=A+'/data/raw/'; X0,Y0,X1,Y1=EXTENT; t0=time.time(); H,O,K_=0,0,0
DT=np.dtype([('x','f4'),('y','f4'),('z','f4'),('nx','f4'),('ny','f4'),('w','f4'),('h','f4'),('kind','u1'),('r','f4'),('g','f4'),('b','f4'),('bg','u1',3),('fg','u1',3),('lb','f4'),('lf','f4'),('flags','u1'),('tid','i4'),('bld','i4'),('q','u1')])
HARBOUR=[('','HSBC',-508,4276.8,-539,4268.2,155.8,8.4,0,0xff121b,3),('','AIA',-258.9,4159.1,-286.9,4151.,163.8,8.6,0,0xff1350,2),('萬通保險','YF LIFE',524.8,4413.,478.6,4409.6,99.,12.,1,0xff841b,2),('','FWD',889.4,4318.2,843.,4321.8,182.,13.4,1,0xff760e,2),
 ('','PRUDENTIAL',425.5,2720.18,499.5,2704.96,60.8,15.2,1,0xff1531,2),('中國建設銀行','China Construction Bank',827.,2667.7,907.,2661.55,60.6,17.4,1,0x31aaff,2),('','CITIC',289.8,4234.1,256.8,4222.4,119.9,9.3,0,0xff1a18,2),('華潤','CHINA RESOURCES',1145.6,4295.1,1100.,4298.7,169.3,11.5,0,0xff2728,3),
 ('新鴻基地產','SUN HUNG KAI PROPERTIES',1294.6,4264.45,1251.6,4268.58,199.2,11.4,1,0xffdd94,3),('','COSCO',-1188.5,3676.15,-1209.2,3670.74,202.2,5.86,0,0xff4034,3),('永安','WING ON',-1168,3562.79,-1206,3552.69,95.6,8.8,0,0xff5146,3),('','ICBC',-364,4454.,-389,4481.2,166.8,8.9,0,0xff1e27,3),
 ('','Standard Chartered',-563.4,4270.,-579.2,4265.8,176.5,5.5,0,0x18eb85,3),('','LEAD CAPITAL',-1639.87,3442.44,-1648.45,3440.54,85.1,4.1,1,0xffd24b,2),('時捷電氣','S.A.S.',1494.2,4306.2,1473.,4312.2,108.5,6.6,1,0xffd778,2)]
t2s=OpenCC('t2s'); s2hk=OpenCC('s2hk')
CJK=r'\u3400-\u9fff\uf900-\ufaff'
def split(n,tz=None,te=None):
    n=re.sub(r'[\(（\[【].*?[\)）\]】]','',n or ''); n=re.sub(r'\s+',' ',n).strip(' -–|/·,'); z=tz; e=te
    if not z: m=re.findall(f'[{CJK}][{CJK}0-9·・&\\-]*',n); z=max(m,key=len) if m else ''
    if not e: m=re.sub(f'[{CJK}（）]+',' ',n); m=re.sub(r'\s+',' ',m).strip(' -–|/·,&.:'); e=m if re.search('[A-Za-z]{2}',m) else ''
    z=re.sub(r'[\(（].*?[\)）]','',z or ''); e=re.sub(r'\(.*?\)','',e or '').strip()
    if len(z)>12: z=''
    if len(e)>30: e=' '.join(e[:30].split(' ')[:-1])
    return z,e
BAD=re.compile(r'^([A-Za-z]?\d+[A-Za-z]?|[A-Z])?(座|栋|棟|幢|号|號|楼|樓|单元)?$|^\d+(号|號|座|栋|幢|楼)|^(Block|House|Tower|Building) ?\w{0,3}$|公廁|公厕|Public Toilet|^第?[一二三四五六七八九十\d]+[座栋幢期]$|大牌|停车场出|待定|未命名')
PERSON=re.compile(r'\bDr\b|\bDoctor\b|Solicitor|醫生|医生|醫師|医师|牙醫|牙医|律師|律师')   # practices that carry the name of a private person
# category -> group: 0 retail 1 food 2 bar/night 3 pharmacy/health 4 bank/office 5 hotel 6 mall 7 civic 8 beauty 9 education 10 fuel 11 big office/company tower 12 convenience
def grp_osm(k,v):
    if k=='shop': return 6 if v in('mall','department_store') else 12 if v in('convenience','supermarket') else 3 if v in('chemist','medical_supply','herbalist') else 8 if v in('beauty','hairdresser','massage','cosmetics') else 0
    if k=='amenity': return {'restaurant':1,'cafe':1,'fast_food':1,'food_court':1,'ice_cream':1,'bar':2,'pub':2,'nightclub':2,'karaoke_box':2,'bank':4,'pharmacy':3,'clinic':3,'dentist':3,'doctors':3,'hospital':7,'fuel':10,'cinema':2,'theatre':7,'kindergarten':9,'marketplace':12,'post_office':4,'bureau_de_change':4,'pawnbroker':2,'casino':2,'language_school':9,'library':7,'community_centre':7,'police':7}.get(v,-1)
    if k=='tourism': return {'hotel':5,'guest_house':5,'hostel':5,'motel':5,'museum':7,'gallery':7}.get(v,-1)
    if k=='office': return 4
    if k=='craft': return 0
    if k=='healthcare': return 3
    if k=='leisure': return 8 if v in('fitness_centre','sports_centre') else 2 if v in('amusement_arcade','dance') else -1
    if k=='building': return 11 if v in('office','commercial') else 6 if v=='retail' else 5 if v=='hotel' else 13 if v in('apartments','residential') else 14 if v in('industrial','warehouse','factory') else -1
    return -1
OG={'restaurant':1,'casual_eatery':1,'coffee_shop':1,'cafe':1,'fast_food_restaurant':1,'non_alcoholic_beverage_venue':1,'food_and_drink':1,'food_service':1,'food_and_beverage_store':12,'convenience_store':12,'warehouse_club_store':12,'bar':2,'lounge':2,'music_venue':2,'arts_and_entertainment':2,'movie_theater':2,'hotel':5,'lodging':5,'shopping_mall':6,'department_store':6,'pharmacy_and_drug_store':3,'dental_clinic':3,'complementary_and_alternative_medicine':3,'outpatient_care_facility':3,'health_care':3,'financial_service':4,'bank_or_credit_union':4,'real_estate_service':4,'professional_service':4,'travel_service':4,'personal_or_beauty_service':8,'wellness_service':8,'personal_care_and_beauty_store':8,'gym':8,'fitness_studio':8,'specialty_school':9,'tutoring_service':9,'educational_service':9,'preschool':9,'gas_station':10,'corporate_or_business_office':4,'home_service':0,'laundry_service':0,'printing_service':0,'automotive_service':0,'auto_dealer':0,'vehicle_parts_store':0,'animal_or_pet_service':0,'technical_service':0,'jewelry_store':0,'shopping':0,'event_or_party_service':8,'design_service':4,'media_service':4}
def grp_ov(c): return OG.get(c,0 if c and c.endswith('_store') else -1)
@nb.njit(cache=True)
def csr(x0,y0,x1,y1,X0,Y0,nx,ny,c,cnt,idx,fill):
    for i in range(len(x0)):
        a=max(int((x0[i]-X0)/c),0); b=min(int((x1[i]-X0)/c),nx-1); d=max(int((y0[i]-Y0)/c),0); e=min(int((y1[i]-Y0)/c),ny-1)
        for j in range(d,e+1):
            for k in range(a,b+1):
                g=j*nx+k
                if fill: idx[cnt[g]]=i
                cnt[g]+=1
def grid(x0,y0,x1,y1,c):
    nx,ny=int((X1-X0)/c),int((Y1-Y0)/c); n=np.zeros(nx*ny+1,'i8'); csr(x0,y0,x1,y1,X0,Y0,nx,ny,c,n,np.zeros(1,'i4'),False); s=np.r_[0,np.cumsum(n[:-1])]; idx=np.zeros(s[-1],'i4'); csr(x0,y0,x1,y1,X0,Y0,nx,ny,c,s.copy(),idx,True); return s,idx,nx,ny,c
@nb.njit(cache=True)
def sd(px,py,ax,ay,bx,by):
    dx=bx-ax; dy=by-ay; l=dx*dx+dy*dy; t=0. if l<=0 else min(max(((px-ax)*dx+(py-ay)*dy)/l,0.),1.); ex=ax+dx*t-px; ey=ay+dy*t-py; return np.sqrt(ex*ex+ey*ey),t
@nb.njit(cache=True)
def walls(px,py,big,ring0,nring,h,h0,R_,V_,bs,bi,nx,ny,c,sg,ss,si,X0,Y0,rad,minl):
    """best wall per point: near the point, facing a road. returns building, edge vertex, t along the edge, road distance"""
    n=len(px); B=np.full(n,-1,np.int32); E=np.zeros(n,np.int32); T=np.zeros(n,np.float32); Q=np.zeros(n,np.float32); buf=np.zeros(4096,np.int32)
    for i in range(n):
        x=px[i];y=py[i]; cx=int((x-X0)/c);cy=int((y-Y0)/c); best=1e9; m=0
        for j in range(max(cy-1,0),min(cy+2,ny)):
            for k in range(max(cx-1,0),min(cx+2,nx)):
                g=j*nx+k
                for u in range(ss[g],ss[g+1]):
                    if m<4096: buf[m]=si[u]; m+=1
        for j in range(max(cy-1,0),min(cy+2,ny)):
            for k in range(max(cx-1,0),min(cx+2,nx)):
                g=j*nx+k
                for u in range(bs[g],bs[g+1]):
                    b=bi[u]
                    if h[b]<2.8 or h0[b]>3.: continue
                    s=R_[ring0[b],0]; q=R_[ring0[b],1]; ins=False; dm=1e9
                    for e in range(q):
                        ax=V_[s+e,0];ay=V_[s+e,1];o=s+(e+1)%q;bx=V_[o,0];by=V_[o,1]
                        if (ay>y)!=(by>y) and x<(bx-ax)*(y-ay)/(by-ay)+ax: ins=not ins
                        d,_=sd(x,y,ax,ay,bx,by); dm=min(dm,d)
                    if not ins and dm>rad: continue
                    pen=0. if ins else 6.+dm
                    for e in range(q):
                        ax=V_[s+e,0];ay=V_[s+e,1];o=s+(e+1)%q;bx=V_[o,0];by=V_[o,1]; L=np.hypot(bx-ax,by-ay)
                        if L<minl: continue
                        d,t=sd(x,y,ax,ay,bx,by); lo=min(1.6/L,.5); t=min(max(t,lo),1-lo); wx=ax+(bx-ax)*t+(by-ay)/L*2.; wy=ay+(by-ay)*t-(bx-ax)/L*2.; dr=60.
                        for r in range(m):
                            f=buf[r]; dd,_=sd(wx,wy,sg[f,0],sg[f,1],sg[f,2],sg[f,3]); dd=max(dd-sg[f,4],0.)+sg[f,5]
                            if dd<dr: dr=dd
                        sc=pen+(.35 if big[i] else .8)*d+1.0*dr
                        if big[i]: sc-=min(L,40.)*.3
                        if sc<best: best=sc; B[i]=b; E[i]=e; T[i]=t; Q[i]=dr
    return B,E,T,Q
def load():
    P=[]
    for p in pq.read_table(R+'lumen/osm_poi.parquet').to_pylist():
        g=grp_osm(p['k'],p['v'])
        if g<0: continue
        t=json.loads(p['tags']); z=t.get('name:zh') or t.get('name:zh-Hant') or t.get('name:zh-Hans'); lv=t.get('level','0').split(';')[0].split('-')[0]
        try: lv=int(float(lv))
        except ValueError: lv=0
        P.append((p['lon'],p['lat'],*split(t.get('name',''),z,t.get('name:en')),g,1,lv,f"osm:{p['t']}{p['id']}"))
    T=pq.read_table(R+'lumen/places.parquet',columns=['id','names','basic_category','confidence','geometry','operating_status']); xy=shapely.get_coordinates(shapely.from_wkb(T['geometry'].to_pylist()))
    for i,(id_,n,c,cf,st) in enumerate(zip(*[T[k].to_pylist() for k in('id','names','basic_category','confidence','operating_status')])):
        g=grp_ov(c)
        if g<0 or cf<.55 or not n or (st and st!='open'): continue
        P.append((xy[i,0],xy[i,1],*split(n['primary']),g,2,0,'ov:'+id_))
    return P
if __name__=='__main__':
    P=load(); print('candidates',len(P),time.time()-t0,flush=True)
    x,y=ll2xy([p[0] for p in P],[p[1] for p in P]); reg=rasterio.open(D+'region_30.tif').read(1); vi=rasterio.open(D+'night_30.tif').read(1); S=lambda a,x,y: a[((Y1-y)/30).astype(int).clip(0,7999),((x-X0)/30).astype(int).clip(0,9499)]
    rg=S(reg,x,y); vv=S(vi,x,y); keep=(x>X0+50)&(x<X1-50)&(y>Y0+50)&(y<Y1-50); names=[]; seen={}; o=np.argsort([p[5] for p in P],kind='stable')
    for i in range(len(P)): names.append(('',''))
    ts=lambda s: t2s.convert(s)
    for i in o:
        z,e=P[i][2],P[i][3]
        if z: z=(s2hk.convert(z) if rg[i] in(1,2) else ts(z))
        n=z or e
        if not n or PERSON.search((z or '')+' '+(e or '')) or BAD.search(z or e) or (z and len(z)<2) or (not z and len(e)<3): keep[i]=False; continue
        if rg[i]==0 and not z and re.search(r'(Hotel|Mall|Plaza|Building)$',e)==None and P[i][5]==2 and vv[i]<30: pass
        ks=[re.sub(r'\W','',ts(z)),re.sub(r'\W','',e.lower())]; hit=False
        for k in ks:
            if len(k)<2: continue
            for q in seen.get(k,()):
                if abs(x[i]-x[q])<70 and abs(y[i]-y[q])<70: hit=True; break
            if hit: break
        if hit: keep[i]=False; continue
        for k in ks:
            if len(k)>=2: seen.setdefault(k,[]).append(i)
        names[i]=(z,e)
    ix=np.nonzero(keep)[0]; print('named, deduplicated',len(ix),np.bincount(rg[ix]),time.time()-t0,flush=True)
    I=np.load(D+'bld_items.npy',mmap_mode='r'); bx=[np.asarray(I[k]) for k in('x0','y0','x1','y1')]; Bg=grid(*bx,100.); RR=np.load(D+'bld_rings.npy',mmap_mode='r'); VV=np.load(D+'bld_verts.npy',mmap_mode='r'); RR=np.asarray(RR);VV=np.asarray(VV)
    L=np.load(D+'ln_items.npy'); LV=np.load(D+'ln_verts.npy',mmap_mode='r'); LC=np.isin(L['cls'],[2,3,4,5,6,7,8,10,15,16,17])&(L['flags']&2==0); pc={7:5.,10:7.,6:0.,8:-2.}
    n=L['nv'][LC].astype(int)-1; st=np.repeat(L['v0'][LC].astype(np.int64),n)+np.concatenate([np.arange(k) for k in n]); lid=np.repeat(np.nonzero(LC)[0],n); a=np.asarray(LV[:,:2]); sg=np.zeros((len(st),6),'f4'); sg[:,:2]=a[st]; sg[:,2:4]=a[st+1]; sg[:,4]=L['width'][lid]*.5; sg[:,5]=np.array([pc.get(c,0.) for c in L['cls'][lid]]); del a
    Sg=grid(np.minimum(sg[:,0],sg[:,2]),np.minimum(sg[:,1],sg[:,3]),np.maximum(sg[:,0],sg[:,2]),np.maximum(sg[:,1],sg[:,3]),100.); print('grids',time.time()-t0,flush=True)
    r0,nr,hh,h0=[np.asarray(I[k]) for k in('ring0','nring','h','h0')]
    G=np.array([p[4] for p in P]); big=np.isin(G,[5,6,7,11,13,14])
    # ---- official Hong Kong panels first
    F=json.load(open(R+'lumen/signb/BDLSMW.geojson'))['features']; bd=[]
    def num(s):
        try: v=float(s); return v if .2<=v<=60 else 0.
        except (TypeError,ValueError): return 0.
    for f in F:
        q=f['properties']; w,h=num(q['Dimension_Length_Meters_EN']),num(q['Dimension_Height_Meters_EN'])
        if w and h: bd.append((*f['geometry']['coordinates'],w,h,q['Signboard_Type_EN'],(q['Location_Description_EN'] or '').upper()))
    qx,qy=ll2xy([b[0] for b in bd],[b[1] for b in bd])
    nm=pq.read_table(D+'ln_names.parquet',columns=['name_en']).to_pydict()['name_en']; road={}
    for i in np.nonzero(LC&(L['x1']>12000)&(L['y0']<-36000))[0]:
        if nm[i]: road.setdefault(nm[i].upper(),[]).append(i)
    # move the query point to the named street so that the wall chosen is the documented one
    mv=0
    for i,b in enumerate(bd):
        m=re.match(r'FACING (.+)',b[5]); m=m and m.group(1).strip(); best=(45.,None)
        for l in road.get(m,()) if m else ():
            v=LV[L['v0'][l]:L['v0'][l]+L['nv'][l],:2]
            if L['x0'][l]-50>qx[i] or L['x1'][l]+50<qx[i] or L['y0'][l]-50>qy[i] or L['y1'][l]+50<qy[i]: continue
            for k in range(len(v)-1):
                d,t=sd(qx[i],qy[i],*v[k],*v[k+1])
                if d<best[0]: best=(d,v[k]+(v[k+1]-v[k])*t)
        if best[1] is not None: f=min(.75,max(best[0]-6,0)/max(best[0],.1)); qx[i]+=(best[1][0]-qx[i])*f; qy[i]+=(best[1][1]-qy[i])*f; mv+=1
    print('official panels',len(bd),'street matched',mv,time.time()-t0,flush=True)
    arg=(r0,nr,hh,h0,RR,VV,*Bg[:2],Bg[2],Bg[3],100.,sg,*Sg[:2],X0,Y0)
    QB,QE,QT,QD=walls(qx,qy,np.zeros(len(qx),bool),*arg,30.,1.5); WB,WE,WT,WD=walls(x[ix],y[ix],big[ix],*arg,25.,2.5); print('walls',(QB>=0).mean(),(WB>=0).mean(),time.time()-t0,flush=True)
    dem=rasterio.open(D+'dem_30.tif').read(1)
    with rasterio.open(D+'dem_hk5.tif') as d_: k_=d_.read(1,out_shape=(d_.height//6,d_.width//6),resampling=rasterio.enums.Resampling.average); r_,c_=int((Y1-d_.bounds.top)/30),int((d_.bounds.left-X0)/30); dem[r_:r_+k_.shape[0],c_:c_+k_.shape[1]]=k_   # Hong Kong: surveyed bare ground
    def zb(b): cx,cy=(bx[0][b]+bx[2][b])/2,(bx[1][b]+bx[3][b])/2; v=dem[int((Y1-cy)/30),int((cx-X0)/30)]; return max(float(v) if np.isfinite(v) else 2.,1.)
    rn=np.random.default_rng(11); out=[]; txt=[]; occ={}
    def geo(b,e): s,q=RR[r0[b]]; a=VV[s+e]; c=VV[s+(e+1)%q]; d=c-a; l=float(np.hypot(*d)); return a,d/l,l
    def place(b,e,s,w,z0,z1,z2,h,tag,step=.5,smax=None):
        """first free slot near s (m along the wall) within heights z1..z2; returns (s,zc) or None"""
        l=geo(b,e)[2]; k=(b,int(e)); u=occ.setdefault(k,[])
        if w>l+.4: return None
        zs=np.arange(z1+h/2,max(z2-h/2,z1+h/2)+.01,max(step,h*.55)); s=min(max(s,w/2),l-w/2)
        for dz in zs:
            for ds in (0,1,-1,2,-2,3,-3,5,-5,8,-8,12,-12):
                t=s+ds*max(w*.5,.8)
                if t<w/2-.1 or t>l-w/2+.1: continue
                if all(abs(t-a)>=(w+c)/2+.12 or abs(dz-g)>=(h+f)/2+.10 for a,g,c,f in u): u.append((t,dz,w,h)); return t,dz
        return None
    WHITE=(250,248,240)
    PALS={0:[((250,250,246),(196,30,34)),((250,250,246),(24,60,140)),((34,34,36),(250,246,235)),((178,24,30),(255,248,225)),((250,250,246),(30,30,32)),((60,44,34),(255,226,170)),((20,90,140),(250,250,246))],
      1:[((186,26,28),(255,236,150)),((60,38,26),(255,222,160)),((250,248,240),(190,28,30)),((32,30,30),(255,214,140)),((240,196,60),(170,24,22)),((30,82,60),(250,246,230)),((250,248,240),(90,50,28))],2:[((26,24,30),(255,70,60)),((26,24,30),(255,190,90)),((26,24,30),(235,240,255)),((70,16,22),(255,214,120))],
      3:[((250,252,248),(20,130,70)),((24,130,80),(250,252,248)),((250,252,248),(200,30,36)),((250,250,250),(24,80,150))],4:[((250,250,250),(24,60,130)),((22,50,100),(250,250,250)),((250,250,250),(170,28,32)),((36,40,46),(245,245,240)),((14,110,90),(250,250,250))],
      8:[((250,238,240),(200,60,110)),((40,34,38),(250,226,214)),((250,250,246),(120,90,60)),((250,250,250),(30,130,140))],9:[((250,250,246),(30,90,160)),((255,206,60),(40,60,120)),((250,250,246),(210,70,40))],10:[((250,250,250),(200,30,30)),((250,250,250),(24,100,60))],12:[((250,250,250),(20,120,70)),((250,250,250),(210,60,30)),((200,30,36),(255,255,250)),((250,250,250),(30,80,160))]}
    lin=lambda c: (np.array(c)/255.)**2.2
    def emit(b,e,s,z,w,h,kind,pal,lb,lf,fl,tid,q,off=None):
        a,d,l=geo(b,e); nrm=np.array([d[1],-d[0]]); p=a+d*s
        if fl&1: p=p+nrm*(w/2+.35); n2=d
        else: p=p+nrm*(off if off is not None else .22); n2=nrm
        m=lin(pal[0])*lb*.78+lin(pal[1])*lf*.22
        out.append((p[0],p[1],zb(b)+z,n2[0],n2[1],w,h,kind,*m,pal[0],pal[1],lb,lf,fl,tid,b,q)); return len(out)-1
    free={}
    for i in np.argsort([-b[2]*b[3] for b in bd]):
        b,e=int(QB[i]),int(QE[i]); w,h,ty=bd[i][2:5]
        if b<0: continue
        l=geo(b,e)[2]; H=hh[b]
        if ty=='SIGNBOARD ON ROOF':
            j=emit(b,e,l/2,H+1.2+h/2,w,h,4,((40,40,44),WHITE),0,5,4,-1,1); free.setdefault(b,[]).append(j); continue
        if ty.startswith('OUTDOOR'): continue
        prj=ty.startswith('PROJ')
        if prj: r=place(b,e,QT[i]*l,.6,0,3.6 if h>2.5 else 3.4,min(max(h+4,16),H),h,'p')
        else:
            w2=min(w,l)
            z1=3.0 if h<1.8 else 3.4; r=place(b,e,QT[i]*l,w2,0,z1,H if h>3 else min(H,14),h,'w'); w=w2
        if r is None: continue
        j=emit(b,e,r[0],r[1],w,h,(1 if h>w*1.2 else 0) if prj else (3 if w*h>60 else 0),((248,246,240),(60,60,64)),3.2 if w*h<40 else 1.6,0,(1 if prj else 0)|(2 if h>w*1.3 else 0)|4,-1,1); free.setdefault(b,[]).append(j)
    no=len(out); print('official placed',no,time.time()-t0,flush=True)
    prio=np.argsort([(0 if G[i] in(5,6) else 1 if P[i][5]==1 else 2) for i in ix],kind='stable'); cl=0
    for q_ in prio:
        i=ix[q_]; b,e=int(WB[q_]),int(WE[q_])
        if b<0: continue
        z,en=names[i]; g=int(G[i]); r=rg[i]; hk=r in(1,2); H=float(hh[b]); a,d,l=geo(b,e); s=WT[q_]*l; tid=len(txt); u=rn.random(5); br=vv[i]
        pal=PALS.get(g,PALS[0]); pal=pal[int(u[0]*len(pal))]; nz=len(z); ne=len(en)
        if hk and br>45 and u[3]<.34 and g in(0,1,2,8,12): pal=[((22,20,24),(255,58,40)),((22,20,24),(255,58,40)),((18,24,22),(70,235,150)),((20,22,34),(90,170,255)),((26,22,18),(255,176,60)),((150,20,26),(255,226,150)),((16,64,120),(250,250,250))][int(u[2]*7)]   # bright districts: coloured tubes and boxes among the white ones
        bright=pal[0][0]+pal[0][1]+pal[0][2]>420
        lb=float(rn.uniform(2.6,4.6)) if bright else float(rn.uniform(.25,.6)); lf=float(rn.uniform(.3,.6)) if bright else float(rn.uniform(5,8)); src=P[i][7]; j=None
        if g in(5,11,13,14):                                                      # names on the building itself: rooftop letters or a vertical name sign
            if g==13 and (hk or H<55 or u[1]>.10 or not z): continue
            if g==14 and u[1]>.35: continue
            if g==11 and (H<20 or u[1]>.6): continue
            if WD[q_]>45 and H<30: continue
            c=[(255,60,44),(255,236,205),(255,200,110),(240,244,255)][int(u[2]*4)] if g!=13 else (255,60,44); n=nz or max(ne*.55,1)
            if H>22 and l>8:
                ch=float(np.clip(H*.035,1.6,5.)); ch=min(ch,l*.9/max(n,1)/1.12)
                if ch>1.1: j=emit(b,e,l/2,H+ch*.62+.5,n*ch*1.12,ch*1.15,4,((0,0,0),c),0,rn.uniform(4,7),8,tid,2,off=-.8)
            elif g==5:
                ch=min(1.3,max(H-4,1)/max(n,1)/1.1)
                if nz and ch>.5: k=place(b,e,s,ch*1.2,0,4,H,nz*ch*1.15,'v'); j=k and emit(b,e,k[0],k[1],ch*1.2,nz*ch*1.15,1,pal,lb,lf,3,tid,2)
        elif g in(6,7,9,10) and l>6:
            n=nz or ne*.55; ch=float(np.clip(H*.09,.8,2.6)); ch=min(ch,l*.8/max(n,1)/1.15)
            if ch>.45: k=place(b,e,l*.5,n*ch*1.15,0,min(4.6,max(H-ch*1.4,2.4)),H,ch*1.35,'m'); c=(255,240,214) if g!=6 else [(255,240,214),(255,70,50),(255,206,120)][int(u[2]*3)]; j=k and emit(b,e,k[0],k[1],n*ch*1.15,ch*1.35,0,((0,0,0),c),0,rn.uniform(4,7),8,tid,2)
            if g==6 and H>16 and l>16 and br>25 and u[3]<.45:
                w=float(min(l*.5,rn.uniform(8,16))); h=w*.6; k=place(b,e,l*(.3+.4*u[4]),w,0,7,H-1,h,'led')
                if k: emit(b,e,k[0],k[1],w,h,3,((90,120,150),(220,180,120)),float(rn.uniform(3,5)),0,16,-1,2)
        else:
            # claim an official panel of the same building first
            fr=free.get(b) if hk else None
            if fr:
                k=min(fr,key=lambda j:(out[j][0]-x[i])**2+(out[j][1]-y[i])**2+400*(out[j][5]*out[j][6]>30)); fr.remove(k); q=list(out[k]); m=lin(pal[0])*lb*.78+lin(pal[1])*lf*.22; f=q[17]; sc=1. if q[5]*q[6]<30 else .5
                q[8:11]=(m*sc).tolist(); q[11],q[12],q[13],q[14]=pal[0],pal[1],lb*sc,lf*sc; q[15 if 0 else 16]=tid; 
                q[15]=q[15]; out[k]=tuple(q); j=k; cl+=1
            else:
                lvl=P[i][6]; up=lvl>=1 or (hk and P[i][5]==2 and u[1]<.35); street=WD[q_]<14
                if hk and street and H>9 and u[2]<(.42 if br>45 else .2):          # projecting sign over the street
                    if nz>=2 and u[3]<.62: cw=float(rn.uniform(.75,1.25)); w=cw*1.15; h=min(nz*cw*1.12+(.5 if en else 0),9.); fl=3
                    else: w=float(rn.uniform(1.6,3.2)); h=w*float(rn.uniform(.45,.8)); fl=1
                    k=place(b,e,s,.7,0,min(4.2+3.2*min(lvl,3),max(3.2,H-h)),min(H,26),h,'b'); neon=g==2 or (g in(1,0) and rn.random()<.10)
                    if neon: pal=((22,20,24),[(255,56,40),(255,60,110),(60,255,140),(255,170,50),(120,190,255)][int(rn.random()*5)]); lb,lf=.05,float(rn.uniform(9,14))
                    j=k and emit(b,e,k[0],k[1],w,h,2 if neon else 1,pal,lb,lf,fl,tid,2)
                if j is None:
                    ch=float(rn.uniform(.45,.8)); n=max(nz,ne*.5,2); w=min(max(n*ch*1.25+.8,2.6 if hk else 3.4),l*.96,9.); h=ch*(1.9 if nz and ne else 1.55)
                    if not hk: h=max(h,1.0)
                    z1=(2.7 if H<4.5 else 3.0)+(3.3*min(max(lvl,1),6) if up else 0); k=place(b,e,s,w,0,min(z1,max(2.3,H+.3-h)),min(H+.6,(5.2 if not up else 24)),h,'f'); j=k and emit(b,e,k[0],k[1],w,h,0,pal,lb,lf,0,tid,2)
        if j is None: continue
        txt.append((z if z else '',en,src,g,int(r)))
    # rooftop and façade signs of Victoria Harbour: host building, end points and height measured in the user's project generated-hk-twin-game
    # (src/skyline_media.hpp, docs/skyline.md). q 2 = advertiser documented there with a reference, q 3 = name of the building owner, sign assumed. Plain lettering.
    from pyproj import Transformer; tf=Transformer.from_crs(2326,4326,always_xy=True)
    for zh,en,xa,za,xb,zb_,dat,hh,roof,col,q in HARBOUR:
        lo,la=tf.transform([835000+xa,835000+xb],[820000-za,820000-zb_]); px,py=ll2xy(np.array(lo),np.array(la)); rx,ry=px[1]-px[0],py[1]-py[0]; w=float(np.hypot(rx,ry)); nx,ny=ry/w,-rx/w; z=dat-1.23+(.42+hh/2 if roof else 0); c=[(col>>16)&255,(col>>8)&255,col&255]
        out.append((float(px.mean())+nx*.6,float(py.mean())+ny*.6,z,nx,ny,w,hh,4,*[v/255. for v in c],(10,12,16),tuple(c),.02,float(min(6.5/max(float(np.dot(np.where(np.array(c)/255.<=.04045,np.array(c)/255./12.92,((np.array(c)/255.+.055)/1.055)**2.4),(.2126,.7152,.0722))),.05),22.)),8,len(txt),-1,q)); txt.append((zh,en,'harbour',2,1))
    a=np.array(out,DT)
    # rooftop letters by rule: not on buildings that have their own landmark model (their real signs are known), in Hong Kong only for hotels, never for names of the past
    import json,glob; LMK=[]
    for f in glob.glob(A+'/data/models/index_*.json'):
        for e in json.load(open(f)):
            if e.get('kind')=='tile': continue
            u_,v_=ll2xy(e['lon'],e['lat']); LMK.append((float(u_),float(v_),45.))
    from scipy.spatial import cKDTree
    LMK=np.array(LMK); dl=cKDTree(LMK[:,:2]).query(np.c_[a['x'],a['y']])[0]; tz=[(t[0] or '')+' '+(t[1] or '') for t in txt]; old=np.array([bool(re.search(r'\bFormer\b|舊址|旧址|原址',t)) for t in tz]); hot=np.array([t[3]==5 for t in txt]); rg=np.array([t[4] for t in txt]); hb=np.array([t[2]=='harbour' for t in txt]); ti=a['tid']; r4=(a['kind']==4)&~hb[ti]
    bad=old[ti]|(r4&((dl<45)|((rg[ti]==1)&~hot[ti]&(a['q']>=2)))); print('removed: names of the past',int(old[ti].sum()),'rooftop letters',int((bad&r4).sum()),'of',int(r4.sum())); a=a[~bad]
    k=((a['y']-Y0)/2000).astype(int).clip(0,119)*143+((a['x']-X0)/2000).astype(int).clip(0,142); a=a[np.argsort(k,kind='stable')]; c=np.bincount(k,minlength=120*143)
    np.save(D+'signs.npy',a); np.save(D+'signs_tiles.npy',np.stack([np.r_[0,np.cumsum(c)[:-1]],c],1).reshape(120,143,2).astype('i8')); zz=list(zip(*txt)); pq.write_table(pa.table(dict(zh=zz[0],en=zz[1],src=zz[2],group=pa.array(zz[3],pa.int8()),region=pa.array(zz[4],pa.int8()))),D+'signs.parquet',compression='zstd')
    print(len(a),'texts',len(txt),'claimed official',cl,'kinds',np.bincount(a['kind']),'q',np.bincount(a['q']),time.time()-t0)
