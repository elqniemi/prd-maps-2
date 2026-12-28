"""boats.py: small craft for typhoon shelters and yacht harbours. Generic shapes, no real boats.
Which boat lies where is a rule (q = rule): view key "moorings": [{"poly": [[lon,lat],…], "gap": metres, "hdg": degrees, "mix": {"yacht": share, …}, "fill": share of places taken, "play": spread of the headings, "moving": share under way, "lamps": 1}]."""
import numpy as np,shapely
from meshes import hx,box,quad,join
def hull(pm,l,w,fb,col,deck,bow=.42,n=9,boot=None):
    """hull of length l, beam w, freeboard fb: full stern, pointed bow with sheer"""
    L=[]; xs=np.linspace(-l/2,l/2,n+1); hw=lambda x: w/2*np.clip((1-np.clip((x/l+.5-(1-bow))/bow,0,1)**2.1),0,1)*(.86+.14*np.clip((x/l+.5)*4,0,1)); fz=lambda x: fb*(1+.38*np.clip(x/l+.5,0,1)**2)
    for a,b in zip(xs[:-1],xs[1:]):
        for s in(-1,1):
            q=[[a,s*hw(a)*.80,-.4],[b,s*hw(b)*.74,-.4],[b,s*hw(b),fz(b)],[a,s*hw(a),fz(a)]]; L.append(quad(*(q if s<0 else q[::-1]),col))
        L.append(quad([a,-hw(a),fz(a)-.12],[b,-hw(b),fz(b)-.12],[b,hw(b),fz(b)-.12],[a,hw(a),fz(a)-.12],deck))
    L.append(quad([-l/2,hw(-l/2)*.8,-.4],[-l/2,-hw(-l/2)*.8,-.4],[-l/2,-hw(-l/2),fb],[-l/2,hw(-l/2),fb],col)); return L
def cabin(L,x0,x1,w,z,h,wh,gl,rake=.8,glass=.55):
    """deck house with a raked front, dark window band and thin roof"""
    y=w/2; a=z+h*(1-glass)*.75; b=z+h*.9; f=lambda t: x1-rake*(t-z)/h
    for lo,hi,p,o in((z,a,wh,0),(a,b,gl,.05),(b,z+h,wh,0)):
        q=y-o
        for s in(-1,1): r=[[x0+o,s*q,lo],[f(lo)-o,s*q*.86,lo],[f(hi)-o,s*q*.86,hi],[x0+o,s*q,hi]]; L.append(quad(*(r if s<0 else r[::-1]),p))
        L.append(quad([f(lo)-o,-q*.86,lo],[f(lo)-o,q*.86,lo],[f(hi)-o,q*.86,hi],[f(hi)-o,-q*.86,hi],p)); L.append(quad([x0+o,q,lo],[x0+o,-q,lo],[x0+o,-q,hi],[x0+o,q,hi],p))
    L.append(box(x0-.5,-y-.1,z+h,f(z+h)+.35,y+.1,z+h+.12,wh))
def rail(L,l,w,z,p,x0=.05):
    for s in(-1,1):
        L.append(box(l*x0,s*w*.44-.02,z+.75,l*.36,s*w*.44+.02,z+.79,p))
        for x in np.linspace(l*x0,l*.36,5): L.append(box(x-.02,s*w*.44-.02,z,x+.02,s*w*.44+.02,z+.77,p))
def yacht(pm,l=17.,w=4.9,lit=0,hue=0xf1f1ee):
    wh=pm(hx(hue)); dk=pm(hx(0xa88a62)); gl=pm((.02,.025,.03),(1.1,.85,.5) if lit else (0,0,0)); g=pm(hx(0x9aa0a4)); k=l/17; L=hull(pm,l,w,1.7*k,wh,dk); cabin(L,-l*.30,l*.20,w*.82,1.75*k,1.75*k,wh,gl,rake=1.9*k); cabin(L,-l*.18,l*.06,w*.62,3.6*k,.95*k,wh,gl,rake=.9*k,glass=.75)
    L.append(box(-l*.17,-w*.33,5.5*k,l*.02,w*.33,5.62*k,wh)); 
    for s in(-1,1): L.append(box(-l*.16,s*w*.30-.05,4.55*k,-l*.15,s*w*.30+.05,5.5*k,wh)); L.append(box(l*.005,s*w*.30-.05,4.55*k,l*.015,s*w*.30+.05,5.5*k,wh))
    L.append(box(-l*.09,-.5,5.62*k,-l*.07,.5,6.5*k,wh)); L.append(box(-l*.085,-.03,6.5*k,-l*.08,.03,8.2*k,g)); rail(L,l,w,2.1*k,g); L.append(box(-l*.56,-w*.38,.25,-l*.495,w*.38,.4,dk)); return join(L)
def sailboat(pm,l=11.,w=3.4,mast=14.5,col=0xf3f3f0):
    wh=pm(hx(col)); dk=pm(hx(0xb29a74)); gl=pm((.02,.025,.03)); al=pm(hx(0xc2c6c8)); cv=pm(hx(0x2c4a72)); L=hull(pm,l,w,1.05,wh,dk,bow=.55); cabin(L,-l*.10,l*.24,w*.55,1.15,.62,wh,gl,rake=1.2)
    L.append(box(l*.07,-.07,1.1,l*.082,.07,1.1+mast,al)); L.append(box(-l*.33,-.13,2.35,l*.075,.13,2.72,cv))     # mast; boom with the furled sail under its cover
    for z in(.45,.72): L.append(box(l*.07,-w*.30*(1.2-z),1.1+mast*z,l*.08,w*.30*(1.2-z),1.14+mast*z,al))
    def wire(a,b,r=.018): a,b=np.array(a,float),np.array(b,float); n=np.cross(b-a,[0,0,1.]); n=n/max(np.linalg.norm(n),1e-6)*r; m=np.cross(b-a,n); m=m/np.linalg.norm(m)*r; L.append(quad(a-n,b-n,b+n,a+n,al)); L.append(quad(a-m,b-m,b+m,a+m,al))
    top=[l*.076,0,1.1+mast]; wire([l*.49,0,1.5],top,.05); wire([-l*.48,0,1.1],top)
    for s in(-1,1): wire([l*.05,s*w*.46,1.1],top)
    rail(L,l,w,1.25,al,.12); return join(L)
def sampan(pm):
    """wooden harbour boat with a rounded awning, 8 x 2.6 m"""
    wd=pm(hx(0x6d4b33)); dk=pm(hx(0x8a6a48)); aw=pm(hx(0x4c6f5c)); L=hull(pm,8.2,2.7,.75,wd,dk,bow=.5,n=6); a=np.linspace(0,np.pi,7); y,z=-1.15*np.cos(a),.95+1.25*np.sin(a)**.7
    for i in range(6): L.append(quad([-2.7,y[i],z[i]],[1.7,y[i],z[i]],[1.7,y[i+1],z[i+1]],[-2.7,y[i+1],z[i+1]],aw))
    for x in(-2.6,-.5,1.6):
        for s in(-1,1): L.append(box(x-.04,s*1.12-.04,.6,x+.04,s*1.12+.04,1.3,wd))
    for x in(-3.6,-1.2,1.2): L+=[box(x-.28,s*1.32-.1,.15,x+.28,s*1.32+.12,.7,pm(hx(0x1c1c1c))) for s in(-1,1)]     # tyres as fenders
    return join(L)
def launch(pm):
    """working launch of the harbour, 14 x 4.2 m, with wheelhouse and lit saloon"""
    h=pm(hx(0x2d4f63)); wh=pm(hx(0xe6e3d8)); dk=pm(hx(0x75695c)); gl=pm((.03,.03,.03),(1.3,1.05,.62)); L=hull(pm,14.,4.2,1.25,h,dk,bow=.38); cabin(L,-4.6,1.8,3.1,1.3,1.7,wh,gl,rake=.1); cabin(L,1.2,3.6,2.4,1.3,2.9,wh,gl,rake=.35,glass=.38); L.append(box(2.2,-.05,4.2,2.3,.05,7.4,pm(hx(0x9aa0a4))))
    for x in(-4,-1.5,1): L+=[box(x-.35,s*2.1-.1,.2,x+.35,s*2.1+.14,1.,pm(hx(0x1c1c1c))) for s in(-1,1)]
    return join(L)
def catferry(pm):
    """plain passenger catamaran, 28 x 8 m, for ferry routes outside the Star Ferry lines: two slim hulls, bridging deck, one long saloon, wheelhouse; generic shape without name or company colours"""
    wh=pm(hx(0xe9ebea)); gy=pm(hx(0x5f7078)); dk=pm(hx(0x8d9294)); gl=pm((.03,.03,.03),(.26,.19,.10)); g=pm(hx(0x9aa0a4)); L=[]
    def rk(v): k=np.clip((v[...,0]-3.)/11.,0,1)**2; v[...,0]+=k*(.75*np.clip(v[...,2]+.4,0,None)-1.3); return v      # stem raked forward
    for s in(-1,1):
        for h_ in(hull(pm,28.,2.3,1.9,wh,dk,bow=.42,n=14),hull(pm,28.06,2.34,.42,gy,gy,bow=.42,n=14)):      # white topsides over a dark waterline
            for q in h_: v=rk(np.array(q[0],float)); v[...,1]+=s*2.85; L.append((v,*q[1:]))
    L.append(box(-13.2,-3.9,1.45,10.6,3.9,2.05,wh)); cabin(L,-9.8,9.2,7.6,2.05,2.35,wh,gl,rake=2.2); cabin(L,1.4,5.6,4.6,4.5,2.1,wh,gl,rake=.9,glass=.5)
    L.append(box(2.4,-.09,6.7,2.58,.09,9.6,g)); L.append(box(1.9,-1.1,8.5,3.1,1.1,8.62,g)); L.append(box(2.42,-.08,9.6,2.56,.08,9.78,pm((.4,.4,.4),(9.,8.6,7.8))))     # mast with radar bar and masthead light
    for s in(-1,1): L.append(box(-8.6,s*2.5-.5,4.5,-6.2,s*2.5+.5,5.3,wh)); L.append(box(-13.1,s*3.75-.03,2.85,-9.9,s*3.75+.03,2.9,g)); L+=[box(x-.03,s*3.75-.03,2.05,x+.03,s*3.75+.03,2.88,g) for x in np.linspace(-13,-10,5)]
    # windows: single panes with slightly different light behind them, posts between, doors, side lights
    rn=np.random.default_rng(3); E=np.array([.26,.19,.10])   # dim enough that the single panes stay apart at night
    for x0,x1,w,z,h,rake,glass,st in((-9.8,9.2,7.6,2.05,2.35,2.2,.55,1.55),(1.4,5.6,4.6,4.5,2.1,.9,.5,1.0)):
        a=z+h*(1-glass)*.75; b=z+h*.9; f=lambda t: x1-rake*(t-z)/h; X=np.linspace(x0+.25,f(b)-.1,int(round((f(b)-x0-.35)/st))+1); y=w/2+.012; yy=lambda q: y-(w*.07)*np.clip((q-x0)/(f(a)-x0),0,1)
        for i in range(len(X)-1):
            g_=pm((.03,.03,.03),tuple(np.round(E*rn.choice([.62,.8,1.,1.15]),2)))
            for s in(-1,1): q=[[X[i]+.09,s*yy(X[i]+.09),a+.06],[X[i+1]-.09,s*yy(X[i+1]-.09),a+.06],[X[i+1]-.09,s*yy(X[i+1]-.09),b-.04],[X[i]+.09,s*yy(X[i]+.09),b-.04]]; L.append(quad(*(q if s<0 else q[::-1]),g_))
        for x in X:
            for s in(-1,1): L.append(box(x-.09,s*yy(x)-.03,a,x+.09,s*yy(x)+.03,b,wh))
        for t_ in np.linspace(-.42,.42,5): L.append(quad([f(a)+.02,t_*w-.05,a],[f(a)+.02,t_*w+.05,a],[f(b)+.02,t_*w+.05,b],[f(b)+.02,t_*w-.05,b],wh))
    for x0,w,z,h,glass in((-9.8,7.6,2.05,2.35,.55),(1.4,4.6,4.5,2.1,.5)):      # posts and panes of the windows in the rear wall
        a=z+h*(1-glass)*.75; b=z+h*.9; Y=np.linspace(-w/2+.35,w/2-.35,6 if w>6 else 4)
        for i in range(len(Y)-1): L.append(quad([x0-.015,Y[i+1]-.08,a+.06],[x0-.015,Y[i]+.08,a+.06],[x0-.015,Y[i]+.08,b-.04],[x0-.015,Y[i+1]-.08,b-.04],pm((.03,.03,.03),tuple(np.round(E*rn.choice([.62,.8,1.,1.15]),2)))))
        for y in(-w/2+.12,*Y,w/2-.12): L.append(box(x0-.05,y-.1,a-.05,x0+.02,y+.1,b+.05,wh))
    for s in(-1,1): L.append(box(-8.3,s*3.82-.03,2.15,-7.3,s*3.82+.03,4.05,dk)); L.append(box(4.0,s*2.42-.08,6.05,4.25,s*2.42+.08,6.25,pm((.1,.1,.1),(.1,1.6,.5) if s<0 else (1.9,.08,.05))))
    return join(L)
NAMES=['yacht','yacht_lit','yacht_s','sailboat','sailboat_b','sampan','launch','catferry']
def boats(pm): return [yacht(pm),yacht(pm,21.,5.6,1),yacht(pm,11.,3.6,0,0xe4e8ea),sailboat(pm),sailboat(pm,9.,2.9,11.5,0x32506e),sampan(pm),launch(pm),catferry(pm)]
LEN=dict(yacht=17,yacht_lit=21,yacht_s=11,sailboat=11,sailboat_b=9,sampan=8,launch=14,catferry=28)
def moorings(V,ll2xy,O,wet,names,SEA):
    """rows x,y,z,rotation,mesh,length if under way,carries lamps for all mooring areas of the view; wet(x0,y1,res,w,h) gives water cells"""
    from scipy.ndimage import binary_erosion
    o=[]
    for t,m in enumerate(V.get('moorings',[])):
        rn=np.random.default_rng(40+t); p=shapely.Polygon([tuple(map(float,ll2xy(*q))) for q in m['poly']]); x0,y0,x1,y1=p.bounds; r=2.; w,h=int((x1-x0)/r)+4,int((y1-y0)/r)+4; W=binary_erosion(np.asarray(wet(x0,y1,r,w,h),bool),iterations=5); shapely.prepare(p); g=float(m.get('gap',20)); hd=np.radians(90-m.get('hdg',60)); a=np.array([np.cos(hd),np.sin(hd)]); b=np.array([-a[1],a[0]]); k=np.array(list(m['mix'].values()),float); kn=list(m['mix'])
        c=np.array([(x0+x1)/2,(y0+y1)/2]); n=int(max(x1-x0,y1-y0)/g)+2; pts=[]
        for i in range(-n,n):            # rows of buoys: along the wind a boat length and a half, across it a good beam distance, with play
            for j in range(-n,n): pts.append(c+a*(i+(j%2)*.5)*g*1.25+b*j*g*.62)
        pts=np.array(pts)+rn.normal(0,g*m.get('jit',.10),(len(pts),2)); u=rn.random(len(pts)); f=lambda q,l,s_: np.sin(q[...,0]/l+2.1*np.sin(q[...,1]/l*.8+s_))*np.sin(q[...,1]/l*1.3+1.7*np.sin(q[...,0]/l*.6+2*s_))
        if m.get('groups'): u=np.where(f(pts,m['groups'],t+1.)<-.18,2.,u)            # open lanes between groups of boats
        tu=.5*f(pts,m.get('groups',90.)*1.7,5.)+rn.normal(0,m.get('play',.16),len(pts))
        for q,v,w_ in zip(pts,u,tu):
            i,j=int((q[0]-x0)/r),int((y1-q[1])/r)
            if not(0<=i<w and 0<=j<h) or not W[j,i] or v>m.get('fill',.86)*(V.get('boatfill',1) if m.get('lamps') else 1) or not shapely.contains_xy(p,*q): continue
            n_=kn[rn.choice(len(kn),p=k/k.sum())]; o.append((q[0]-O[0],q[1]-O[1],SEA,hd+w_,names.index(n_),LEN.get(n_,34) if rn.random()<m.get('moving',0) else 0,1 if m.get('lamps') else 0))
    return np.array(o) if o else np.zeros((0,7))
