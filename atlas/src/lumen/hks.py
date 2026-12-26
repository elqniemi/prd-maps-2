"""Hong Kong street level from the official survey layers hks_* (docs/ground.md): pavement polygons, lane paint, road symbols, kerbs, railings, walls, name plates"""
import numpy as np,shapely,shapely.ops
from PIL import Image,ImageDraw,ImageFont
D='/home/user/prd-atlas/data/derived/'; F='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
AI=np.load(D+'hks_ar_items.npy',mmap_mode='r');AR=np.load(D+'hks_ar_rings.npy',mmap_mode='r');AV=np.load(D+'hks_ar_verts.npy',mmap_mode='r');SE=np.load(D+'hks_ar_seam.npy',mmap_mode='r');LI=np.load(D+'hks_ln_items.npy',mmap_mode='r');LV=np.load(D+'hks_ln_verts.npy',mmap_mode='r')
AB=[np.asarray(AI[k]) for k in('x0','y0','x1','y1')]; LB=[np.asarray(LI[k]) for k in('x0','y0','x1','y1')]; AC_=np.asarray(AI['cls']); LC_=np.asarray(LI['cls'])
# class -> colour, ground kind (2 asphalt, 5 paving, 0 plain, 4 paint)
COL={101:(0x5b5c5e,2),102:(0x7b7a76,2),103:(0xaaa7a0,5),104:(0xa97e6d,5),105:(0xa39e97,5),106:(0xb5b1a9,5),107:(0xa09f98,5),108:(0x8a5548,2),109:(0xa19f95,2),110:(0x7f7d78,2),111:(0xd8b04a,4),112:(0xc3a052,5),113:(0x9d7a56,0)}
DASH={101:(2,4),102:(3,6),103:(4,8),104:(4,2),105:(6,3),7:(1,1),48:(1,1),106:(1,1),107:(1,1),108:(1,3.5),178:(.72,.64),54:(.53,.51),55:(.53,.51),58:(.53,.51),161:(.53,.51),13:(.6,.3),15:(.6,.3)}
def q(b,x0,y0,x1,y1): return np.nonzero((b[0]<x1)&(b[2]>x0)&(b[1]<y1)&(b[3]>y0))[0]
def ring(i): a=AR[AI['ring0'][i]:AI['ring0'][i]+AI['nring'][i]]; return shapely.Polygon(AV[a[0][0]:a[0][0]+a[0][1]],[AV[s:s+c] for s,c in a[1:] if c>3])
_S=[]
def closed(g):
    """True where a piece of old road paint lies on a mapped building site: the surface is dug up there"""
    if not _S:
        import works; _S.append(works); _S.append({})
    c=shapely.centroid(g); k=(int(c.x//800),int(c.y//800))
    if k not in _S[1]: u=shapely.union_all([a for a,_ in _S[0].sites(k[0]*800+400,k[1]*800+400,420.)]); shapely.prepare(u); _S[1][k]=u
    return bool(shapely.contains_xy(_S[1][k],c.x,c.y))
def areas(x0,y0,x1,y1,mina): return [(g,k) for g,k in areas_(x0,y0,x1,y1,mina) if k<160 or k>161 or not closed(g)]
def areas_(x0,y0,x1,y1,mina): return [(ring(i),150+int(AC_[i])-101) for i in sorted(q(AB,x0,y0,x1,y1),key=lambda i:(AC_[i]>=111,AI['pr'][i])) if AI['area'][i]>mina]
def lut(l):
    for c,(h,k) in COL.items(): l[150+c-101]=(h>>16&255,h>>8&255,h&255,k)
    l[163]=(74,74,72,2)
def paint(x0,y0,x1,y1,res,cam,far=420.):
    """painted lines as polygons; dashes with their true rhythm and phase"""
    o=[]
    for i in q(LB,x0,y0,x1,y1):
        c=int(LC_[i])
        if c not in(120,121,122,126): continue
        v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i],:2]).astype('f8'); w=float(LI['width'][i])
        if len(v)<2: continue
        d=np.hypot(*(v-cam).T).min()
        if d>far and w<.28: continue
        g=shapely.LineString(v); code=int(LI['lanes'][i]); v_=163 if c==126 else 201 if c==120 else 202; sw=.11 if w<.2 or code in(1,2,3,12,14,40) else w
        if g.length<.05: continue
        hw=max(sw/2,res*.5) if c!=126 else w/2; parts=[(g,DASH.get(code))]
        if code in(1,2,3,12,13,14,15,40) and w>.2 and d<far:
            e=max(w/2-.055,.09); parts=[(g.offset_curve(e),(4,2) if code==3 else DASH.get(code)),(g.offset_curve(-e),(4,2) if code==2 else DASH.get(code))]; hw=max(.055,res*.42)
        for k,ds in parts:
            if k.is_empty: continue
            if ds is None or c==126: o.append((k.buffer(hw,cap_style='flat',join_style='mitre'),v_)); continue
            for p in(k.geoms if hasattr(k,'geoms') else [k]):
                s=-(float(LI['h'][i])%sum(ds))
                while s<p.length:
                    a,b=max(s,0),min(s+ds[0],p.length)
                    if b-a>.05: o.append((shapely.ops.substring(p,a,b).buffer(hw,cap_style='flat'),v_))
                    s+=sum(ds)
    return [t for t in o if not t[0].is_empty and not closed(t[0])]
_c={}
def symbol(code):
    """road symbols drawn from their description: 40 px per metre, driving direction up"""
    if code in _c: return _c[code]
    S=40; im=None
    def text(rows,W,H):
        im=Image.new('L',(int(W*S),int(H*S)),0); h=int(H*S/len(rows))
        for i,t in enumerate(rows):
            f=ImageFont.truetype(F,120,index=3); d=ImageDraw.Draw(im); b=d.textbbox((0,0),t,font=f); k=Image.new('L',(b[2]-b[0],b[3]-b[1]),0); ImageDraw.Draw(k).text((-b[0],-b[1]),t,font=f,fill=255); im.paste(k.resize((int(W*S*.94),int(h*.86))),(int(W*S*.03),int(i*h+h*.07)))
        return im
    if 17<=code<=30:
        L=4. if code%2 else 6.; W=2.4; im=Image.new('L',(int(W*S),int(L*S)),0); d=ImageDraw.Draw(im); m=W*S/2; H=L*S; k=(code-17)//2; st=k in(0,3,4,6); lt=k in(1,3,5,6); rt=k in(2,4,5,6)
        d.rectangle([m-3,H*(.30 if st else .42),m+3,H-1],fill=255)
        if st: d.polygon([(m,0),(m-11,H*.32),(m+11,H*.32)],fill=255)
        for on,s in((lt,-1),(rt,1)):
            if on: y=H*.42; d.polygon([(m,y+H*.10),(m+s*22,y),(m+s*22,y+H*.07),(m,y+H*.20)],fill=255); d.polygon([(m+s*20,y-H*.08),(m+s*20,y+H*.15),(m+s*46,y+H*.02)],fill=255)
    elif code==33: im=text(['巴士線','LANE','BUS'],2.6,6.5)
    elif code==34: im=text(['電車線','LANE','TRAM'],2.6,6.5)
    elif code==47: im=text(['巴士站','STOP','BUS'],2.6,6.5)
    elif code==135: im=text(['望右','LOOK RIGHT'],2.2,1.3)
    elif code==136: im=text(['望左','LOOK LEFT'],2.2,1.3)
    elif code==115: im=Image.new('L',(48,120),0); ImageDraw.Draw(im).polygon([(1,1),(47,1),(24,119)],outline=255,width=6)
    _c[code]=None if im is None else np.asarray(im)
    return _c[code]
_p={}
def symbol_polys(cam,P,A,far=700.):
    """road symbols as polygons (outline of the drawn symbol, 2.5 cm cells smoothed)"""
    from rasterio.features import shapes
    o=[]
    for i in np.nonzero((P['cls']==50)&(np.hypot(P['x']-cam[0],P['y']-cam[1])<far)&np.isfinite(A['dir']))[0]:
        c=int(A['sub'][i]); im=symbol(c)
        if im is None: continue
        if c not in _p:
            H,W=im.shape; m=(im>110).astype('u1'); g=shapely.union_all([shapely.geometry.shape(q) for q,v in shapes(np.pad(m,1),mask=np.pad(m,1)>0) if v]); _p[c]=[shapely.transform(q.simplify(.9),lambda v: np.c_[(v[:,0]-1-W/2)/40,(H/2+1-v[:,1])/40]) for q in shapely.get_parts(g) if q.area>12]
        a=np.radians(float(A['dir'][i])); u=np.array([np.cos(a),np.sin(a)])
        if c==135: u=np.array([u[1],-u[0]])
        if c==136: u=np.array([-u[1],u[0]])
        r=np.array([u[1],-u[0]]); z=np.array([float(P['x'][i]),float(P['y'][i])]); o+=[(shapely.transform(q,lambda v: z+v[:,:1]*r+v[:,1:]*u),201) for q in _p[c]]
    return [t for t in o if not closed(t[0])]
def symbols(idx,x0,y1,res,cam,P,A,far=260.):
    n=idx.shape[0]; m=np.nonzero((P['cls']==50)&(np.hypot(P['x']-cam[0],P['y']-cam[1])<far)&np.isfinite(A['dir']))[0]; k_=0
    for i in m:
        im=symbol(int(A['sub'][i]))
        if im is None: continue
        a=np.radians(float(A['dir'][i])); u=np.array([np.cos(a),np.sin(a)]); c=int(A['sub'][i])
        if c==135: u=np.array([u[1],-u[0]])      # read from the kerb: letters stand upright towards the opposite side
        if c==136: u=np.array([-u[1],u[0]])
        r=np.array([u[1],-u[0]]); H,W=im.shape; rd=np.hypot(H,W)/80+.3; cx,cy=float(P['x'][i]),float(P['y'][i]); i0,i1=int((cx-rd-x0)/res),int((cx+rd-x0)/res)+1; j0,j1=int((y1-cy-rd)/res),int((y1-cy+rd)/res)+1
        if i0<0 or j0<0 or i1>=n or j1>=n: continue
        X,Y=np.meshgrid(x0+(np.arange(i0,i1)+.5)*res-cx,y1-(np.arange(j0,j1)+.5)*res-cy); a_=np.floor((X*r[0]+Y*r[1])*40+W/2).astype(int); b_=np.floor(H/2-(X*u[0]+Y*u[1])*40).astype(int); ok=(a_>=0)&(b_>=0)&(a_<W)&(b_<H); q_=np.zeros(X.shape,bool); q_[ok]=im[b_[ok],a_[ok]]>110; idx[j0:j1,i0:i1][q_]=201; k_+=1
    return k_
def pieces(v,st):
    """centres, unit directions and half lengths of pieces of about length st along a line"""
    d=np.hypot(*np.diff(v[:,:2],axis=0).T); s=np.r_[0,np.cumsum(d)]; n=max(1,int(round(s[-1]/st))); u=(np.arange(n)+.5)*s[-1]/n; j=np.clip(np.searchsorted(s,u)-1,0,len(d)-1); t=(v[j+1,:2]-v[j,:2])/np.maximum(d[j],1e-3)[:,None]; return np.c_[np.interp(u,s,v[:,0]),np.interp(u,s,v[:,1]),t,np.full(n,s[-1]/n/2)]
def kerbs(O,C,far):
    o=[]
    for i in q(AB,*(O+C-far),*(O+C+far)):
        if AC_[i] not in(103,104,105,106,107): continue
        for s,c in AR[AI['ring0'][i]:AI['ring0'][i]+AI['nring'][i]]:
            v=np.asarray(AV[s:s+c]).astype('f8')-O; e=np.asarray(SE[s:s+c]); w=np.roll(v,-1,0); l=np.hypot(*(w-v).T); m=(e==0)&(l>.05)&(np.hypot(*((v+w)/2-C).T)<far)
            for a,b,L in zip(v[m],w[m],l[m]):
                n=max(1,int(np.ceil(L/3))); t=((np.arange(n)+.5)/n)[:,None]; o.append(np.c_[a+(b-a)*t,np.repeat(((b-a)/L)[None],n,0),np.full(n,L/n/2)])
    return np.concatenate(o) if o else np.zeros((0,5))
def lines(O,C,cls,far,st):
    o=[]
    for i in q(LB,*(O+C-far),*(O+C+far)):
        if LC_[i]!=cls: continue
        v=np.asarray(LV[LI['v0'][i]:LI['v0'][i]+LI['nv'][i],:2]).astype('f8')-O
        if len(v)>1 and np.hypot(*np.diff(v,axis=0).T).sum()>.05: p=pieces(v,st); o.append(p[np.hypot(*(p[:,:2]-C).T)<far])
    return np.concatenate(o) if o else np.zeros((0,5))
