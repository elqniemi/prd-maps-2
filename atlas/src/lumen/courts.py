"""courts.py: sports courts of the ground layer (ar_items class 5 and 6) with their line markings, surrounds, fences, hoops, nets and goals.
Position, outline and sport are mapped (OpenStreetMap). Lines follow the rules of the sport, fitted to the mapped size; colours, fences and equipment are set by rule."""
import numpy as np, shapely
S0=240                                                     # colour slots 240-251 of the ground index
PAIR=[(0x4f7d5c,0xa5604a),(0x47708f,0x5a8060),(0xa8674c,0x52785a),(0x557f58,0x3f6350),(0x4a7398,0x99604c)]   # field, surround
def lut(l):
    for i,(a,b) in enumerate(PAIR):
        for j,h in enumerate((a,b)): l[S0+2*i+j]=(h>>16&255,h>>8&255,h&255,8)
    l[S0+10]=(228,229,224,0); l[S0+11]=(172,184,170,0)     # line paint, and line paint thinner than a cell
def frame(g):
    """centre, long axis, length and width of the smallest rectangle around the court"""
    q=np.array(shapely.oriented_envelope(g).exterior.coords)[:4]; a,b=q[1]-q[0],q[2]-q[1]; la,lb=np.hypot(*a),np.hypot(*b)
    return (q.mean(0),a/la,la,lb) if la>=lb else (q.mean(0),b/lb,lb,la)
def arc(cx,cy,r,a0,a1,n=20): a=np.radians(np.linspace(a0,a1,n)); return np.c_[cx+r*np.cos(a),cy+r*np.sin(a)]
def box(x0,y0,x1,y1): return np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]],float)
def lines(sport,L,W):
    """markings in court coordinates: x along, y across, origin in the middle"""
    a,b=L/2-.12,W/2-.12; o=[box(-a,-b,a,b)]
    if sport==1:
        k=min(1.,L/28,W/15); r=1.8*k; o+=[[[0,-b],[0,b]],arc(0,0,r,0,360,28)]
        for s in(-1,1):
            f=lambda p:np.asarray(p,float)*[s,1]; h=a-1.575*k; R=min(6.75*k,b-.6); d=np.degrees(np.arccos(min(1.,(a-h+1.4*k)/R))); o+=[f(box(a-5.8*k,-2.45*k,a,2.45*k)),f(arc(a-5.8*k,0,r,90,270)),f(np.r_[[[a,R]],arc(h,0,R,90,270),[[a,-R]]])]
    elif sport==3:
        k=L/23.77; c=b-1.37*k; o+=[[[-a,c],[a,c]],[[-a,-c],[a,-c]],[[-6.4*k,-c],[-6.4*k,c]],[[6.4*k,-c],[6.4*k,c]],[[-6.4*k,0],[6.4*k,0]]]
    elif sport in(2,10,20):
        k=min(1.,L/40)if L<60 else L/105; r=(3. if L<60 else 9.15)*k; o+=[[[0,-b],[0,b]],arc(0,0,r,0,360,36)]
        for s in(-1,1):
            f=lambda p:np.asarray(p,float)*[s,1]
            if L<60: R=min(6*k,b-.4); o+=[f(arc(a,0,R,90,270))]
            else: o+=[f(box(a-16.5*k,-20.15*k,a,20.15*k)),f(box(a-5.5*k,-9.16*k,a,9.16*k)),f(arc(a-11*k,0,9.15*k,127,233))]
    elif sport==4: o+=[[[-a,b*.85],[a,b*.85]],[[-a,-b*.85],[a,-b*.85]],[[-a*.29,-b],[-a*.29,b]],[[a*.29,-b],[a*.29,b]],[[-a,0],[-a*.29,0]],[[a,0],[a*.29,0]]]
    elif sport==6: o+=[[[0,-b],[0,b]],[[-a/3,-b],[-a/3,b]],[[a/3,-b],[a/3,b]]]
    elif sport==8: o+=[[[0,-b],[0,b]],arc(0,0,1.8,0,360,28)]
    return o
def ok(cls,sport,L,W): return (cls==6 and L<70 and W>4) or (cls==5 and sport in(2,10) and L>36 and W>18)
def paint(items,res,hw=None):
    """items: (polygon, class, sport, seed); returns (geometry, slot) lists for areas and for lines"""
    ar,ln=[],[]
    for g,c,sp,sd in items:
        m,u,L,W=frame(g)
        if not ok(c,sp,L,W): continue
        n=np.array([-u[1],u[0]]); p=int(sd)%len(PAIR)
        if c==6: ar.append((-1,g.buffer(2.6,join_style='mitre'),S0+2*p+1)); ar.append((0,g,S0+2*p))
        if (sp or c==5) and res<1:
            for q in lines(sp,L,W): q=np.asarray(q,float); ln.append((shapely.LineString(m+q[:,:1]*u+q[:,1:]*n).buffer(hw or max(.10,res)*.5,cap_style='flat',quad_segs=1),S0+(10 if res<.3 else 11)))
    ar.sort(key=lambda t:t[0]); return [(g,k) for _,g,k in ar],ln
def furniture(items,zat,obox,pm,hx,far=1100.):
    """items in scene coordinates with the camera at the distance d: (polygon, class, sport, seed, d)"""
    st=pm(hx(0x5e6b66)); wh=pm((.75,.75,.73)); gl=pm((.55,.57,.58)); nt=pm((.07,.08,.08)); B=[]; hard=[]
    def bx(c,h,u,p): B.append((c,h,u[0],u[1],p))
    for g,c,sp,sd,d in items:
        m,u,L,W=frame(g)
        if d>far or not ok(c,sp,L,W): continue
        n=np.array([-u[1],u[0]]); z=float(zat(m[0],m[1])[0]); at=lambda x,y,h:(m[0]+u[0]*x+n[0]*y,m[1]+u[1]*x+n[1]*y,z+h)
        if c==6: hard.append((g.buffer(3.2,join_style='mitre'),3.8 if sp==3 else 4.2))
        if sp in(1,8):
            for s in(-1,1): e=s*(L/2-.1); bx(at(e+s*1.,0,1.6),(.09,.09,1.6),u,st); bx(at(e-s*.1,0,3.1),(1.15,.05,.05),u,st); bx(at(e-s*1.15,0,3.4),(.03,.9,.53),u,wh); bx(at(e-s*1.45,0,3.05),(.23,.23,.015),u,pm((.60,.12,.03)))
        elif sp in(3,4,6):
            h={3:1.0,4:1.5,6:2.3}[sp]; w=W/2+(.9 if sp==3 else .3); lo=.0 if sp==3 else h-.75
            for s in(-1,1): bx(at(0,s*w,h/2),(.05,.05,h/2),u,st)
            bx(at(0,0,h-.03),(.02,w,.035),u,wh)
            for k in np.arange(lo+.12,h-.05,.12): bx(at(0,0,k),(.008,w,.008),u,nt)
        elif sp in(2,10):
            big=L>60; w,h=(3.66,2.44) if big else (1.5,2.)
            for s in(-1,1):
                e=s*(L/2-.1)
                for t in(-1,1): bx(at(e,t*w,h/2),(.05,.05,h/2),u,wh); bx(at(e+s*.7,t*w,h*.5),(.7,.02,.02),u,wh)
                bx(at(e,0,h),(.05,w,.05),u,wh)
    if hard: # one fence around courts that touch each other
        for q in shapely.get_parts(shapely.union_all([g for g,_ in hard])):
            h=max(b for g,b in hard if g.intersects(q)); r=q.simplify(.8).exterior
            v=np.array(r.coords)
            for a,b in zip(v[:-1],v[1:]):
                l=np.hypot(*(b-a))
                if l<1: continue
                t=(b-a)/l; k=np.arange(0,l,3.) if l>3 else np.array([0.]); p=a+t*k[:,None]; zz=zat(p[:,0],p[:,1])
                for (x,y),z in zip(p,zz): bx((x,y,z+h/2),(.04,.04,h/2),t,st)
                za,zb=float(zat(*a)[0]),float(zat(*b)[0]); c=(a+b)/2; zm=(za+zb)/2
                for f in(.03,.5,1.): bx((c[0],c[1],zm+h*f),(l/2,.025,.025),t,st)
                for f in np.arange(.08,1.,.075): bx((c[0],c[1],zm+h*f),(l/2,.004,.004),t,st)   # wire mesh
    for p in sorted({b[4] for b in B}):
        q=[b for b in B if b[4]==p]; obox(np.array([b[0] for b in q]),np.array([b[1] for b in q]),np.array([b[2] for b in q]),np.array([b[3] for b in q]),p)
    return len(B),len(hard)
