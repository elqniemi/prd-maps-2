"""nightdoc.py: night light of well-known buildings whose facade lighting is described in a source. Used by both builds (landmarks_gz/build.py, landmarks_sz/reg.py), last word over their general rules.
nightdoc.py preview DIR | write DIR [slug…] : apply to the finished data/models (only the array `e` and the index entry `night` change). DIR takes copies (preview) or the backup (write).
What the source says is in `src`; colour temperature, level and exact extent are estimates where the text says (est.). Weekday evening, no shows, no signs or logos.
Rule: (colours or None, z0, z1, side, rgb, amount, option) ; side: wall, up, down, all; option: own = light on the surface, multiplied with its colour; foot = strongest at the foot; rise = stronger towards z1, rise0 from almost nothing; cap = no faces that reach above z1; west/ew/ns = only walls facing there; glass = also glass faces (crowns whose inner face lies on the glass: both sides the same); metal = only faces of metal; cut = nothing tilted upwards at all; shell = curved skin, lit on its upper side too.
Horizontal faces never carry light, other upper sides fade out with their tilt, small parts standing on a roof (fans, plant) stay dark."""
import sys,os,json,shutil,numpy as np
A=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'; W27,W3,W4,W5,W6=(1,.52,.20),(1,.74,.48),(1,.80,.58),(1,.93,.84),(.93,.96,1); GOLD=(1,.70,.28)
R={
'gz_library':([('d2ccbe d9d3c5 cec8bb a9a498',2,50.5,'wall',W3,.75,'own')],'warm white','small lamps set into the stone facade give a soft light that draws the outline of the building','thepaper.cn 12254939; xkb.com.cn 302665'),
'gz_xinghai_hall':([('e4e3dd f0efea d6d5cf',5,32,'wall',W3,.85,'own cut'),('dcdad2 c9ced1',0,9.5,'wall',W3,.5,'own foot')],'warm white','landmark culture buildings of Ersha island brighter, riverside buildings mainly in warm yellow light; on the walls and the upright edges of the roof (est.), the roof itself dark as no source describes it lit','gf.lightingchina.com.cn (lighting of key areas of Guangzhou, 2023 award); dayoo.com 54846453'),
'gz_museum_of_art':([('cfc9ba d8d2c4 c2bcad',0,24,'wall',W3,.6,'own foot')],'warm white','landmark culture buildings of Ersha island brighter, riverside buildings mainly in warm yellow light (est. on the walls)','gf.lightingchina.com.cn (lighting of key areas of Guangzhou, 2023 award)'),
'gz_circle':([('c89a3e caa04a d8b05a',0,138.2,'all',GOLD,1.0,'own shell'),('b98a33 8f6a2a',0,138.2,'all',GOLD,.6,'own shell')],'warm gold','disc lit in warm gold with many LED points; described in travel guides only, colour programmes left out','qualla.com guangzhou-circle; seasia.co; topologica.co'),
'gz_canton_fair_westin':([('dcdedb d3d5d2',0,26.5,'wall',W4,.8,'own foot')],'warm white','sloping stone panels of the podium washed by about 1,500 linear floodlights, uplights at the south columns; the tower itself not described','lightingchina.com 48114'),
'gz_alibaba':([('eceeed',10,202,'wall',W5,.22,'own'),('9aa0a3 eceeed',196,208,'wall',W5,.5,'own')],'neutral white (est.)','own facade lighting of Pazhou West, linked with the city control (27 projects, 31 towers); this tower named; bands and level est.','huacheng.gz-cmc.com 2020-12-07; Guangzhou Daily 2025-02-19; nfnews.com 96q1eZkv6M'),
'gz_tencent':([('d5dfe2',8,198,'wall',W4,.18,'own'),('e9ecec',196,208,'wall',W4,.6,'own')],'warm white (est.)','own facade lighting of Pazhou West, tower named; the coloured light on the terraces (Ateliers Jean Nouvel) is not in the model','huacheng.gz-cmc.com 2020-12-07; nfnews.com 96q1eZkv6M; archiposition.com 0ab77bbec4'),
'sz_oct_tower':([('e4eaeb',0,301,'wall',W4,.62,'own'),('a8b4b8',279,294,'all',W4,.5,'')],'warm white (est.)','stone-clad core glows at night, diamond shape of the top floor event space glows','kpf.com oct-tower; aiahk.org honor award OCT Tower'),
'sz_raffles':([('d8d4ca c1c6c2 dfe2df c2c3bc f0f0ec c1cdd0',4,26.5,'wall',W5,.55,'west cap'),('dfe2df f0f0ec d8d4ca',26.5,121,'wall',W5,.16,'own')],'neutral white (est.)','LED screen behind the wave-shaped perforated panels towards the main road (Nanhai Boulevard, west side), shown as even light without pictures; curved metal bands of the towers softly lit (est.)','hangjianet.com 15133383395300000 (lighting design bpi); Benoy'),
'sz_honkwok':([('e4e6e3',0,330,'wall',W5,.42,'')],'neutral white (est.)','dense LED lights on the facade frame of all four sides; shown as even white, the moving pictures belong to the show','zhihu.com 72634431; gf.lightingchina.com 2441; sz.gov.cn (landmarks lit, Aug 2025)'),
'sz_galaxy_twin':([('e3e9ea',0,330,'wall',W5,.24,''),('e3e9ea',330,357,'all',W5,.75,''),('9dbac8 a8b4b8',330,357,'all',W5,.4,'glass')],'neutral white (est.)','both towers lit after sunset, facade show 19:00-21:30; vertical frame and crown (est.)','zjj.sz.gov.cn 12302792; zhaoguang.com 1309'),
'sz_prince_plaza':([('e7e2d6 d9d4c7',0,206,'wall',(1,.70,.34),.7,'own')],'gold','described by the lighting designer as a layer of gilt on the tower','litawards.com 3548 (Top-Designer International Lighting)'),
'sz_baidu':([('d9dbd6',4,196,'wall',W5,.5,'ew'),('d9dbd6',4,196,'wall',W5,.17,'ns')],'neutral white (est.)','lighting concentrated on the east and west facades, even floodlight on the north and south sides','lightingchina.com 55496; gdhongcai.com 1108139'),
'sz_bytedance':([('aeb4b4',4,150,'down',W4,.55,''),('eceeec',0,159,'wall',W4,.4,'')],'warm white (est.)','LEDs in the horizontal sun shades light the building','architecturalrecord.com 18166'),
'sz_shimao_qianhai':([('e9eeee dfe5e6',100,301,'wall',(.42,.62,1.),.66,'rise0')],'cold white to blue','fittings above one third of the height, denser towards the top; blue is the main colour of the Qianhai programme, shown paler outside the show (est.)','b2b.alighting.com newsdetail-13319 (Traxon e:cue)'),
'sz_art_museum_new':([('bbb9a9',0,35,'wall',W3,.95,''),('d9ccb2 d5c7ab',0,35,'wall',W3,.3,'own')],'warm white','light passes between the stone elements, the facade glows like a jewel box at night','goldmantis.com case 248; IFLA public library award 2024 (dayoo.com 54717234)'),
'sz_science_museum':([(None,0,50,'all',W6,.95,'own metal')],'cold white (est.)','floodlit skin of about 95,000 coloured steel panels','xinhuanet.com, opening report May 2025; exterior lighting GD-Lighting Design (archello.com)'),
'sz_qianhai_museum':([('ddd6c5 d6d0c0',0,62,'wall',W3,.6,'own'),('c9bfa9',10,62,'down',W3,.6,'own')],'warm white','warm light after dark, "a gentle lamp on the coast"; design idea of a lamp','ourchinastory.com 17557'),
'sz_mixc':([('dcd8cd cfc9bb',0,28.5,'wall',W4,.7,'own cap')],'warm white (est.)','bright outer walls of the shopping centre; towers not described','lightingchina.com art253'),
'sz_minghua':([('f2f2ee f6f6f2',3,24,'wall',W4,.6,'own')],'warm white (est.)','ship brightly lit in the evening; the projection show of 2021 left out','trip.com and hk01.com reports; digitaling.com 639561'),
'sz_k11_ecoast':([('e6dccb',0,25.5,'wall',W3,.45,'own')],'warm white','light draws the outline of the building, warm light through the glass','trip.com guide to K11 ECOAST'),
'sz_citymark':([('e6ecee',0,366,'wall',W5,.38,'rise'),('707b80',60,305,'wall',W3,.6,''),('e6ecee 9cb0b8',366,389,'all',W5,.78,'')],'neutral white, warm sky lobbies','vertical strips along the facade folds, warm horizontal strips at the sky lobbies, lit triangles in the crown','kpf.com behind-the-design-citymark-tower (lighting LPA)'),
'sz_vanke_center':([('d98f3c 5f6856',12,14,'down',(1.,.55,.18),.55,''),('a8c0c8',2,12.9,'wall',W4,.6,'glass')],'own colours + warm white','coloured glow on the undersides, lift cores lit from inside like lanterns','stevenholl.com; lobsintl.com (L\'Observatoire International)'),
'sz_huanggang_center':([('dce1e2',10,266,'wall',W5,.15,'')],'neutral white (est.)','LED points and lines along the folds of the diamond-shaped facade, shown as soft light on the frame (est.)','ledinside.cn 28737; lightingchina.com 50050 (Excellence Century Center)'),
'sz_xiandai':([('cfd6d8',10,209,'wall',W5,.3,'')],'neutral white (est.)','LED lines on the facade edges; the source describes the group of towers, not this one alone','ledinside.cn 28737; lightingchina.com 50050 (Excellence Century Center)'),
'sz_grand_theatre':([('cfcac0 dcdeda',0,28,'wall',W4,.55,'own foot')],'warm white (est.)','named in the light corridor of Shennan Avenue; washed walls (est.)','news.china.com 2026-11-13; sina.com.cn 2018-05-09')}
def on_roof(v,f,t,n,ar,lit):
    """faces of small lit parts (under 15 m wide, under 8 m high) that stand on a flat face"""
    import shapely; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    g=np.unique(np.round(v,2),axis=0,return_inverse=True)[1].ravel()[f]; k=g.max()+1; c=connected_components(coo_matrix((np.ones(2*len(g)),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,2]])),shape=(k,k)),directed=False)[1][g[:,0]]; m=c.max()+1
    lo=np.full((m,3),9e9); hi=-lo
    for j in range(3): np.minimum.at(lo,c,t[:,j]); np.maximum.at(hi,c,t[:,j])
    has=np.zeros(m,bool); has[c[lit]]=True; d=hi-lo; q=np.nonzero(has&(d[:,:2].max(1)<15)&(d[:,2]<8)&(lo[:,2]>3))[0]; fl=(n[:,2]>.95)&(ar>8); hit=np.zeros(m,bool)
    if len(q) and fl.any(): a,b=shapely.STRtree(shapely.polygons(t[fl][:,:,:2])).query(shapely.points((lo+hi)[q,:2]/2),predicate='intersects'); hit[q[a[abs(t[fl][:,:,2].mean(1)[b]-lo[q[a],2])<1.2]]]=True
    return hit[c]
def note(slug): _,p,d,s=R[slug]; return dict(mode='static',palette=p,description=d,sources=s.split('; ') if slug.startswith('sz') else s,q=2)
def faces(slug,v,f,c,m,e):
    """emission array of one model; faces lit by earlier rules are replaced only where a rule here hits them"""
    if slug not in R: return e
    v=np.asarray(v,float); t=v[np.asarray(f)]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); ar=np.linalg.norm(n,axis=1)/2; n/=2*ar[:,None]+1e-9; z=(t[:,:,2].min(1)+t[:,:,2].max(1))/2; C=np.asarray(c).astype(int); m=np.asarray(m); e=np.array(e,float) if len(e) else np.zeros((len(t),3)); lin=(C/255.)**2.2
    for col,a,b,side,rgb,k,o in R[slug][0]:
        q=(z>=a)&(z<=b)&{'wall':abs(n[:,2])<.6,'up':n[:,2]>.6,'down':n[:,2]<-.4,'all':np.ones(len(t),bool)}[side]
        q&=np.any([(abs(C-[int(h[i:i+2],16) for i in(0,2,4)])<=8).all(1) for h in col.split()],0) if col else m!=1
        if col is None or side=='all': q&=(m!=1)|('glass' in o)
        if 'metal' in o: q&=m==2
        if 'west' in o: q&=n[:,0]<-.35
        if 'cap' in o: q&=t[:,:,2].max(1)<=b+1.5
        if 'ew' in o.split(): q&=abs(n[:,0])>=abs(n[:,1])
        if 'ns' in o.split(): q&=abs(n[:,0])<abs(n[:,1])
        w=np.full(len(t),float(k)); s=np.clip((z-a)/max(b-a,1),0,1)
        if 'foot' in o: w*=1-.6*s
        if 'rise' in o: w*=(.03+.97*s if 'rise0' in o else .35+.65*s)
        x=np.asarray(rgb)*w[:,None]
        if 'own' in o: x=x*(.4*lin+.6*(lin@[.2126,.7152,.0722])[:,None])*np.where(n[:,2]>.8,.35,1.)[:,None]
        x=x*(np.ones(len(t)) if 'shell' in o else np.clip((.7-n[:,2])/.4,0,1))[:,None]; x[(n[:,2]>(.3 if 'cut' in o else .9995))&('shell' not in o)]=0; e[q]=x[q]
    e[on_roof(v,np.asarray(f,int),t,n,ar,e.sum(1)>0)]=0; return e
def main(mode,out,only=()):
    D=A+'data/models/'; os.makedirs(out,exist_ok=True); done=[]
    for s in R:
        if only and s not in only: continue
        z=dict(np.load(D+s+'.npz')); e=faces(s,z['v'],z['f'],z['c'],z['m'],()); q=e.sum(1)>0; L=e@[.2126,.7152,.0722]; print(s,'lit faces',int(q.sum()),'/',len(q),'max luminance %.2f'%L.max(),flush=True); assert q.any(); z['e']=e.astype('f2')
        if mode=='preview': np.savez_compressed(out+'/'+s+'.npz',**z); continue
        shutil.copy2(D+s+'.npz',out+'/'+s+'.npz'); np.savez_compressed(D+s+'.tmpn.npz',**z); os.replace(D+s+'.tmpn.npz',D+s+'.npz'); done.append(s)
    if mode=='write':
        import fcntl; lk=open(os.environ.get('LSZ_CACHE',A+'data/raw/landmarks_sz')+'/index.lock','w'); fcntl.flock(lk,fcntl.LOCK_EX)
        for i in('gz','sz'):
            p=D+f'index_{i}.json'; h=[s for s in done if s.startswith(i)]
            if not h: continue
            J=json.load(open(p))
            if all(x['night']==note(x['slug']) for x in J if x['slug'] in h and 'night' in x): continue   # nothing new
            shutil.copy2(p,out)
            for x in J:
                if x['slug'] in h: x['night']=note(x['slug'])
            h_=open(p+'.tmpn','w'); json.dump(J,h_,ensure_ascii=False,indent=0); h_.close(); os.replace(p+'.tmpn',p)
        print('written',len(done),*done)
if __name__=='__main__': main(sys.argv[1],sys.argv[2],sys.argv[3:])
