"""diagnostic previews out/preview/rail_*.png"""
import json,sys,numpy as np,matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection,PolyCollection
from matplotlib import font_manager
for f in font_manager.findSystemFonts():
    if 'NotoSansCJK' in f and 'Regular' in f: font_manager.fontManager.addfont(f); plt.rcParams['font.family']=font_manager.FontProperties(fname=f).get_name(); break
D='/home/user/prd-atlas/data/derived/';O='/home/user/prd-atlas/out/preview/'
J=json.load(open(D+'rail.json'));V=np.load(D+'rail_verts.npy');A=np.load(D+'rail_vattr.npy'); LN={l['id']:l for l in J['lines']}; TR=J['tracks']
def seg(t): return V[t['v0']:t['v0']+t['nv']].astype(float)
PV=np.load(D+'rail_phys.npy',mmap_mode='r')
def pseg(t): return np.asarray(PV[t['v0']:t['v0']+t['nv'],:3],float)
def area(name,x0,y0,x1,y1,w=2000,lab=True,plat=True,lw=1.2,fs=6,base=True):
    fig=plt.figure(figsize=(w/200,w/200*(y1-y0)/(x1-x0)),dpi=200); ax=fig.add_axes([0,0,1,1]); ax.set_xlim(x0,x1);ax.set_ylim(y0,y1);ax.axis('off'); fig.patch.set_facecolor('#f7f6f2')
    hit=lambda P:((P[:,0]>x0)&(P[:,0]<x1)&(P[:,1]>y0)&(P[:,1]<y1)).any()
    if base: ax.add_collection(LineCollection([pseg(t)[:,:2] for t in J['phys'] if not t['lines'] and hit(pseg(t))],colors='#b8b4aa',lw=lw*.4))
    if plat:
        for s in J['stations']:
            if not(x0-300<s['xy'][0]<x1+300 and y0-300<s['xy'][1]<y1+300): continue
            for L in s['lines']:
                if 'box' in L: ax.add_patch(plt.Polygon(L['box']['poly'],fc='#00000008',ec='#999',lw=.3))
                for p in L['platforms']:
                    if 'poly' in p: ax.add_patch(plt.Polygon(p['poly'],fc=LN[L['line']]['colour'],alpha=.35 if p['q']<2 else .15,ec='k' if p['q']<2 else 'r',lw=.3))
                    elif 'edge' in p: ax.plot(*np.array(p['edge']).T,c='k',lw=1.4)
            for e in s.get('entrances',[]): ax.plot(*e['xy'],'^',ms=2,c='#555'); lab and ax.text(*e['xy'],e['ref'] or '',fontsize=fs*.6,color='#555')
            if lab: ax.text(*s['xy'],s['zh']+'\n'+'/'.join('%s %.0f'%(L['line'],L['z_rail']) for L in s['lines']),fontsize=fs,ha='center',va='center',clip_on=True,zorder=9)
    for t in TR:
        P=seg(t)
        if not hit(P): continue
        T=A[t['v0']:t['v0']+t['nv'],0]==1; c=LN[t['line']]['colour']; S=np.stack([P[:-1,:2],P[1:,:2]],1); 
        ax.add_collection(LineCollection(S[~T[:-1]],colors=c,lw=lw*1.5)); ax.add_collection(LineCollection(S[T[:-1]],colors=c,lw=lw if t['status']=='O' else lw*.6))
    fig.savefig(O+'rail_%s.png'%name); plt.close(fig); print(name)
def profile(name,line,pi=None,exag=None):
    ps=[p for p in J['paths'] if p['line']==line and p['status']=='O'] or [p for p in J['paths'] if p['line']==line]; p=max(ps,key=lambda p:p['dirs'][0]['len']) if pi is None else ps[pi]; S={s['id']:s for s in J['stations']}
    fig,ax=plt.subplots(figsize=(14,4),dpi=130)
    for j,d in enumerate(p['dirs']):
        X=[];W=[]
        for ti,rv in d['tracks']:
            t=TR[ti];x=seg(t);a=A[t['v0']:t['v0']+t['nv'],0]; X.append(x[::-1] if rv else x);W.append(a[::-1] if rv else a)
        X=np.vstack(X);W=np.concatenate(W); s=np.r_[0,np.cumsum(np.hypot(*np.diff(X[:,:2],axis=0).T))]/1000; s=s if j==0 else s[-1]-s
        if j==0: ax.fill_between(s,X[:,3],-150,color='#e8e2d4',lw=0); ax.plot(s,X[:,3],c='#a08',lw=.4)
        ax.plot(s,X[:,2],c=LN[line]['colour'],lw=1.4 if j==0 else .8,ls='-' if j==0 else '--')
        if j==0:
            zmin,zmax=X[:,2].min()-10,max(X[:,2].max(),np.percentile(X[:,3],97))+10
            for sid,v in d.get('s',{}).items():
                L=next(l for l in S[sid]['lines'] if l['line']==line); ax.plot(v/1000,L['z_rail'],'o',ms=3.5,c={0:'k',1:'g',2:'orange',3:'r'}[L['qz']]); ax.text(v/1000,zmax,S[sid]['zh'],rotation=90,fontsize=6,ha='center',va='top')
    ax.set_ylim(zmin,zmax); ax.set_xlim(0,s.max()); ax.set_title('%s %s  z (m msl); dots: black official, green mapped/documented, orange rule'%(line,LN[line]['zh']),fontsize=8); fig.tight_layout(); fig.savefig(O+'rail_profile_%s.png'%name); plt.close(fig); print(name)
if __name__=='__main__':
    w=sys.argv[1:]
    AR=dict(network=(-150000,-120000,135000,120000),admiralty=(46300,-69600,49700,-67500),futian=(35300,-39600,38700,-36600),zhujiang=(-40800,22000,-37200,27400),sznorth=(31300,-33000,35300,-29200),chegongmiao=(32300,-40100,34700,-38400),gzsouth=(-46500,2000,-41500,7500),qianhai=(20800,-39000,26500,-33500),kowloon=(44500,-68000,50500,-62000),macau=(-19500,-84500,-10500,-75000),shenzhen=(5000,-48000,75000,-8000),guangzhou=(-75000,-5000,-15000,50000))
    for k,b in AR.items():
        if w and k not in w: continue
        big=k in('network','shenzhen','guangzhou'); area(k,*b,w=3000 if big else 2000,lab=not big,plat=not big,lw=.7 if big else 1.4)
    for l in('ISL','TKL','SZ11','GZ18','EAL','GZ1','SZ5','GSR','HSJ','TWL','AEL','TCL','TML','KTL','XRL','GZ5','ZJ','LR','HKT','MOT','TNH1'):
        if not w or l in w: profile(l,l)
