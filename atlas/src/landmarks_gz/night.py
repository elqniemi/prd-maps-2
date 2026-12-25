"""Night floodlighting of landmarks without own light design: slug regex -> (rgb, amount, mode, note). Applied to faces that have no emission yet.
wash = up-lighting of opaque walls, strongest at the foot of each building part; roof = roofs weakly as well; both and pylon reflect the surface colour (linear, 60 % mixed towards its luminance); shell = wash with the pure surface colour; line = metal parts above the deck (arches, cables), opaque pylons get a wash; sign-free, no media shows"""
import re,numpy as np
W27=(1,.52,.20);W3=(1,.74,.48);W4=(1,.80,.58);W5=(1,.93,.84);GOLD=(1,.70,.28)
R=[('gz_(aiqun|sacred_heart|shamian|post_office|nanfang$|dongya|xinhua|xidi|taying|yongantang|guangzhou_hotel)',W3,.28,'wash','heritage front floodlit'),
('gz_(sys_memorial|zhenhai|six_banyan|chigang|pazhou_pagoda|lotus_pagoda|nansha_tin_hau)|zq_(meian|liqiao|star)|zs_sys_(mem|res)',W3,.32,'roof','warm floodlight on walls and eaves'),
('gz_(five_rams|lotus_hill_guanyin)|fs_xiqiao_guanyin|zh_fisher_girl',W3,.3,'wash','statue floodlit'),
('gz_(liede|haiyin|haizhu|jiefang|haixin|xinguang|hedong|yajisha)',W4,1.3,'line','structure lines lit warm white'),
('fs_dongping|zh_hzmb_(qing|jiang|jiu)',W5,.9,'line','cables and pylons lit'),
('.*(humen|nansha_bridge|huangpu|panyu_bridge|panzhong)|zs_(shenzhong|zhongshan)|zh_(honghe|jinhai|gaolangang)|jm_huangmaohai|fs_fulong',W4,.25,'pylon','pylons floodlit'),
('gz_mingzhuwan',W4,.35,'arch','red arch lit; integrated LED lighting reported (China Daily, Dec 2025), colour and strength assumed'),
('zh_opera_house',W5,.95,'shell','shells lit white'),('zh_zhuhai_center',W5,.7,'wash','white facade lines'),
('gz_(white_swan|garden_hotel|china_hotel|chimelong)|zh_(chimelong|penguin)|qy_giraffe',W3,.22,'wash','hotel and park warm wash'),
('gz_canton_fair_[a-d]|gz_poly_expo|gz_haixinsha',W5,.35,'edge','roof edge light'),
('gz_(tv_tower)|fs_tv_tower|gz_childrens|gz_citic',W4,.9,'edge','upper part and crown lit'),
('fs_(lingnan|century|grand|arena|shunde_theatre)|zh_(hzmb_(west|east|port)|stadium|convention|sheraton|spaceship|hengqin)|zs_|jm_|zq_|qy_',W4,.14,'wash','modest wash'),
('gz_(pearl_river|leatop|pinnacle|yuexiu|bank_of|rf_ying|gf_)',W5,.8,'edge','crown and upper edge lit'),
('gz_(.*station|airport|baiyun_c|baiyun_i|tianhe_s|tianhe_g|tianhe_n|olympic|utown|science|asian|guangzhou_gym)|fs_west|gz_nansha_ferry',W5,.16,'wash','entrance and roof edge wash')]
def foot(t,wall,H=15.,g=2.):
    """relative height 0-1 of each face above the foot of its own building part (parts = connected walls in plan, grid g m, walls lower than 1.5 m such as terraces do not connect), over the part height, at most H m; middle of the z range, so both halves of a rectangle get the same light"""
    from scipy.ndimage import label,maximum_filter
    lo=t.min(1); hi=t.max(1); k=wall&(hi[:,2]-t[:,:,2].min()>1.5)
    if not k.any(): return np.zeros(len(t))
    o=lo[:,:2].min(0)-2*g; n=((hi[:,:2].max(0)-o)/g).astype(int)+3; G=np.zeros(n,bool); L=np.linspace(0,1,1+int(min(60,np.ceil(np.ptp(t[k][:,:,:2],axis=1).max()/g))))
    for a,b in((0,1),(1,2),(2,0)):
        for x in L: i=((t[k,a,:2]*(1-x)+t[k,b,:2]*x-o)/g).astype(int); G[i[:,0],i[:,1]]=True
    lab,N=label(G,np.ones((3,3))); full=lab.copy()
    for _ in range(4): full=np.where(full==0,maximum_filter(full,3),full)            # eaves stand out over the walls
    i=((t[:,:,:2].mean(1)-o)/g).astype(int); q=full[i[:,0],i[:,1]]; z0=np.full(N+1,np.inf); z1=np.full(N+1,-np.inf); np.minimum.at(z0,q[k],lo[k,2]); np.maximum.at(z1,q[k],hi[k,2]); a,b=lo[k,2].min(),hi[k,2].max(); z0=np.where(np.isfinite(z0),z0,a); z1=np.where(np.isfinite(z1),z1,b)
    if np.isfinite(z0[0]) and q[~k].size: z0[0],z1[0]=a,b
    return np.clip(((lo[:,2]+hi[:,2])/2-z0[q])/np.clip(z1[q]-z0[q],2.,H),0,1)
AMT=dict(wash=.6,roof=.6,pylon=.5,shell=1.,arch=1.)                              # set after a check in the path tracer
def high(v,f,t,k,top):
    """faces k that belong to parts rising above .6 of the model top: pieces that high plus the lower pieces standing at the same place (legs under the deck); girders, approach piers and abutments stay dark"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _,w=np.unique(np.round(v,2),axis=0,return_inverse=True); g=w.ravel()[f]; n=g.max()+1; lab=connected_components(coo_matrix((np.ones(2*len(g)),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,2]])),(n,n)),False)[1][g[:,0]]; N=lab.max()+1
    lo=np.full((N,3),np.inf); hi=-lo; np.minimum.at(lo,lab[k],t[k].min(1)); np.maximum.at(hi,lab[k],t[k].max(1)); u=np.isfinite(lo[:,0]); u[u]=np.hypot(*(hi[u]-lo[u])[:,:2].T)<90; on=u&(hi[:,2]>.6*top); S=on.copy()
    for i in np.nonzero(u&~on)[0]: S[i]=(on&(lo[:,:2]<hi[i,:2]+1).all(1)&(hi[:,:2]>lo[i,:2]-1).all(1)).any()
    return S[lab]
def apply(slug,v,f,c,m,e):
    if re.match('gz_(customs_house|post_office)',slug):                    # colonnade light does not reach the flat roofs
        t=v[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); e=e.copy(); e[n[:,2]>.8*np.linalg.norm(n,axis=1)]=0
    for p,rgb,a,mode,note in R:
        if re.match(p,slug): break
    else: return e,None
    t=v[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-9; z=t[:,:,2].mean(1); top=v[:,2].max(); h=np.clip(z/top,0,1); cl=(c.astype(float)/255)**2.2; cl=cl if mode=='shell' else .4*cl+.6*(cl@[.2126,.7152,.0722])[:,None]; a=a*AMT.get(mode,1); op=(m==0)|(m==2)|(m==3); w=np.zeros(len(f)); wall=np.abs(n[:,2])<.6
    if mode in('wash','roof','shell'): w=np.where(op&(wall|(mode=='roof')),1.6*(1-.55*foot(t,wall&op)),0); w=np.where((mode=='roof')&~wall&(n[:,2]>0),w*.12,w)
    elif mode=='line': w=np.where((m==2)&(z>.32*top),1.,np.where(op&wall&(z>.2*top),.2,0))
    elif mode=='pylon': zm=(t[:,:,2].min(1)+t[:,:,2].max(1))/2; k=op&(m!=2); w=np.where(k&wall&(zm>.12*top)&high(v,f,t,k,top),1.6*(1-.55*np.clip(zm/top,0,1)),0)
    elif mode=='arch': w=np.where((m==2)&(z>.36*top),1.,0)
    elif mode=='edge': w=np.where(op&wall&(h>.80),1.,np.where(op&wall&(z<12),.2,0))
    q=(e.sum(1)==0)&(w>0); e=e.copy(); e[q]=np.asarray(rgb)*(a*w[q])[:,None]*(cl[q] if mode in AMT else 1); return e,dict(palette='%.2f %.2f %.2f'%tuple(rgb),description=note+' (extent assumed)',q=2)
