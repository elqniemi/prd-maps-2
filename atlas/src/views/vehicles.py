"""road vehicles for close views (generic shapes, no makes): saloon, hatch/SUV, taxi, light bus or van, single and double deck bus, lorry; 1500 to 5000 triangles.
x = driving direction, y = left, z 0 = road, metres. vehicles(pm,left) -> [(triangles [n,3,3], pm index)], names in NAMES, same form as lumen/meshes.py. Paint = material seed 1 (colour per instance)."""
import numpy as np
from people import tube,_hx
def grid(P,m,flip=False):
    """P [i,j,3] -> triangles; m = one material or [i-1,j-1]"""
    P=np.asarray(P,float); a,b,c,d=P[:-1,:-1],P[1:,:-1],P[1:,1:],P[:-1,1:]; t=np.stack([np.stack([a,b,c],2),np.stack([a,c,d],2)],2).reshape(-1,3,3); q=np.repeat(np.broadcast_to(np.asarray(m),a.shape[:2]).ravel(),2); return (t[:,::-1] if flip else t),q
def bx(x0,x1,y0,y1,z0,z1,m):
    c=np.array([[x,y,z] for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)],float); f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; t=[]
    for a,b,d,e in f: t+= [c[[a,b,d]],c[[a,d,e]]]
    return np.array(t),np.full(12,m)
def ring(x0,x1,w,r,k=4,nx=1,ny=1):
    """rounded rectangle from x0 to x1, half width w, corner radius r; counter-clockwise, starts at the middle of the front edge"""
    p=[]; a=np.linspace(0,np.pi/2,k+1); side=np.linspace(x1-r,x0+r,nx+1); fr=np.linspace(0,w-r,ny+1)
    p+= [(x1,y) for y in fr[:-1]]+[(x1-r+r*np.cos(t),w-r+r*np.sin(t)) for t in a]+[(x,w) for x in side[1:-1]]+[(x0+r-r*np.sin(t),w-r+r*np.cos(t)) for t in a]+[(x0,y) for y in fr[::-1][1:]]
    p=np.array(p); q=p[::-1][1:-1]*[1,-1]; return np.concatenate([p,q])
def stack(R,Z,m):
    """rings R [k][n,2] at heights Z (number or [n]); m [k-1][n] or number"""
    n=len(R[0]); P=np.stack([np.c_[r,np.broadcast_to(z,n)] for r,z in zip(R,Z)]); P=np.concatenate([P,P[:,:1]],1); M=np.zeros((len(R)-1,n),int); M[:]=np.asarray(m) if np.ndim(m)!=1 else np.asarray(m)[:,None]; return grid(P,M,True)
def cap(r,z,m,crown=0.,down=False):
    c=np.r_[r.mean(0),np.mean(z)+crown]; i=np.c_[(r*.72+c[:2]*.28),np.broadcast_to(z,len(r))+crown*.8]; o=np.c_[r,np.broadcast_to(z,len(r))]; f=lambda a: np.concatenate([a,a[:1]]); A=[grid(np.stack([f(o),f(i)]),m,not down),grid(np.stack([f(i),np.broadcast_to(c,(len(r)+1,3))]),m,not down)]; return np.concatenate([a for a,_ in A]),np.concatenate([b for _,b in A])
def wheel(x,y,r,w,ty,ri,dk,s,spokes=7):
    a=np.linspace(0,2*np.pi,25); L=[]; P=lambda rad,yy: np.c_[x+np.cos(a)*rad,np.full(25,y+s*yy),r+np.sin(a)*rad]; L.append(grid(np.stack([P(r,-w),P(r,-.02),P(r*.95,0),P(r*.70,0),P(r*.66,-.03)]),ty)); L.append(grid(np.stack([P(r*.66,-.03),P(r*.60,-.05),P(.0,-.05)]),dk))
    for i in range(spokes):
        t=i/spokes*2*np.pi; d=np.array([np.cos(t),0,np.sin(t)]); n=np.array([-np.sin(t),0,np.cos(t)]); c=np.array([x,y-s*.028,r]); q=[c+n*.028*r/.31,c-n*.028*r/.31,c+d*r*.66-n*.04*r/.31,c+d*r*.66+n*.04*r/.31]; L.append((np.array([[q[0],q[1],q[2]],[q[0],q[2],q[3]]]),np.full(2,ri)))
    L.append(grid(np.stack([P(r*.67,-.018),P(r*.60,-.022)]),ri)); L.append(grid(np.stack([P(r*.17,-.02),P(0,-.015)]),ri)); return np.concatenate([a for a,_ in L]),np.concatenate([b for _,b in L])
def arch(x,y,r,dk,s): a=np.linspace(-.12,np.pi+.12,17); f=lambda q: np.c_[x+np.cos(a)*q,np.full(17,y+s*.004),r+np.sin(a)*q]; return grid(np.stack([f(r*1.17),f(0)]),dk)
def mats(pm):
    return dict(p=pm((.5,.5,.5),seed=1),gl=pm((.03,.035,.04),m=1),ty=pm((.018,.018,.02)),dk=pm((.02,.02,.022)),ri=pm((.55,.56,.57),m=2),hl=pm((.8,.8,.8),(60,56,48)),tl=pm((.4,.02,.02),(9,.35,.15)),am=pm((.7,.25,.03)),wt=pm(_hx(0xe4e4df)),ye=pm(_hx(0xe8b71c)),gr=pm(_hx(0x55595c)),ch=pm((.6,.6,.62),m=2))
def car(M,left,kind='saloon',paint=None,roof=None,sign=None):
    p=M['p'] if paint is None else paint; rf=p if roof is None else roof; L=[]; suv=kind=='suv'; l,w=(4.55,.885) if not suv else (4.50,.92); up=.17 if suv else 0; F,B=l/2,-l/2
    X=np.array([B,B+.05,B+.16,B+.42,-1.78,-1.35,-.6,.1,.75,1.05,1.40,1.75,F-.30,F-.12,F-.04,F]); top=np.interp(X,[B,B+.05,B+.16,-1.6,-.4,.9,1.15,1.6,F-.12,F],[.80,.90,.965,.985,.965,.935,.91,.86,.76,.66])+up; wd=np.interp(X,[B,B+.05,B+.16,B+.42,-1.35,1.05,1.75,F-.30,F-.12,F-.04,F],[.80,.88,.94,.98,1,1,.985,.93,.86,.78,.70])*w; bot=np.interp(X,[B,B+.3,-1.7,1.8,F-.2,F],[.36,.22,.17,.17,.20,.28])+up*.6
    s=[]
    for x,t,h,b in zip(X,top,wd,bot): m=(t+b)/2+.06; s.append([[x,0,b],[x,h*.86,b],[x,h*.97,b+.10],[x,h,m-.12],[x,h*.995,m+.08],[x,h*.955,t-.09],[x,h*.90,t-.02],[x,h*.60,t+.012],[x,0,t+.022]])
    s=np.array(s); mt=np.full((len(X)-1,8),p); mt[:,0]=M['dk']; mt[:,1]=M['dk'] if suv else p
    for g,f in((s,False),(s*[1,-1,1],True)): L.append(grid(g,mt,not f)); 
    for i,f in((0,True),(-1,False)): q=np.concatenate([s[i],(s[i]*[1,-1,1])[::-1]]); c=q.mean(0); L.append((np.array([[c,a,b] if not f else [c,b,a] for a,b in zip(q[:-1],q[1:])]),np.full(len(q)-1,p)))
    b0,b1=((-1.82,1.12) if not suv else (-2.10,1.02)); t0,t1=((-1.02,.30) if not suv else (-1.78,.15)); zt=1.445+up*1.05; zb=.955+up; nx=8; R=lambda q: ring(b0+(t0-b0)*q,b1+(t1-b1)*q,(w-.075)*(1-q)+(w-.265)*q+.05*np.sin(q*np.pi),.16+.05*q,3,nx,2); r0=R(0.); n=len(r0); lv=[0,.10,.5,.92,1.]; Z=[zb+(zt-zb)*q for q in lv]; mid=(r0+np.roll(r0,-1,0))/2; seg=np.full(n,M['gl']); side=np.abs(mid[:,1])>w-.13; k=np.nonzero(side&(mid[:,1]>0))[0]; k2=np.nonzero(side&(mid[:,1]<0))[0]
    ii=np.arange(n); corner=~side&(np.abs(mid[:,1])>w-.36); seg[corner&(np.abs(mid[:,1])>w-.26)]=p
    for kk in(k,k2): o=kk[np.argsort(mid[kk,0])]; seg[o[len(o)//2]]=M['dk']
    ms=np.stack([np.full(n,M['dk']),np.where(seg==M['gl'],seg,seg),seg,np.full(n,rf)]); L.append(stack([R(q) for q in lv],Z,ms)); L.append(cap(R(1.),zt,rf,.045))
    for S in(-1,1):
        for x in(-1.32,1.40): L.append(arch(x,S*(w+.0),.315+up*.12,M['dk'],S)); L.append(wheel(x,S*(w+.045),.315+up*.12,.20,M['ty'],M['ri'],M['dk'],S))
        y=S*w; L.append(bx(.80,1.0,min(y*.98,y*.98+S*.17),max(y*.98,y*.98+S*.17),.93+up,1.05+up,p)); L.append(bx(.795,.80,min(y*1.0,y*.98+S*.16),max(y*1.0,y*.98+S*.16),.945+up,1.04+up,M['ch']))
        for x in(.86,-.18,-1.12 if not suv else -1.15): z0,z1=(.30+up*.6,.93+up); L.append((np.array([[[x-.006,y*1.002,z0],[x+.006,y*1.002,z0],[x+.006,y*.965,z1]],[[x-.006,y*1.002,z0],[x+.006,y*.965,z1],[x-.006,y*.965,z1]]]),np.full(2,M['dk'])))
        for x in(-.05,-1.0): L.append(bx(x,x+.15,min(y*.985,y*1.012),max(y*.985,y*1.012),.80+up,.825+up,p if paint is None else M['ch']))
        ya,yb=sorted((S*.42,S*(w*.80))); L.append(bx(F-.17,F-.035,ya,yb,.62+up,.735+up,M['hl'])); L.append(bx(F-.24,F-.10,*sorted((S*w*.80,S*w*.90)),.62+up,.72+up,M['am'])); ya,yb=sorted((S*.44,S*(w*.875))); L.append(bx(B+.0,B+.10,ya,yb,.70+up,.84+up,M['tl']))
    L.append(bx(F-.05,F+.004,-.36,.36,.56+up,.70+up,M['dk'])); L.append(bx(F-.03,F+.012,-.36,.36,.625+up,.64+up,M['ch'])); L.append(bx(F-.05,F+.006,-.55,.55,.30+up*.6,.42+up*.6,M['dk'])); L.append(bx(F,F+.02,-.26,.26,.44+up*.6,.55+up*.6,M['wt'])); L.append(bx(B-.02,B,-.26,.26,.50+up,.61+up,M['ye'] if left else M['wt'])); L.append(bx(B-.03,B+.02,-.70,.70,.34+up*.6,.40+up*.6,M['dk']))
    if sign is not None: L.append(bx(-.42,-.24,-.30,.30,zt+.06,zt+.20,sign))
    return L
def coach(M,left,h,decks,paint,band,lit,amb,ad):
    lit,low=lit                                                                # upper half of the windows: lit ceiling and wall, lower half: seats and people in shade
    l,w=(12.,1.255); L=[]; rr=.30; nx=8; R=lambda i,rc=rr: ring(-l/2+i,l/2-i,w-i,rc,3,nx,1); n=len(R(0)); r0=R(0); mid=(r0+np.roll(r0,-1,0))/2; side=np.abs(mid[:,1])>w-.01; win=np.where(side|(mid[:,0]>l/2-.2),lit,paint); win=np.where((mid[:,0]<-l/2+.2),paint,win); fr=mid[:,0]>l/2-.35; wlo=np.where(win==lit,low,win)
    zs=[(.32,paint,0),(.42,paint,0),(1.02,paint,0),(1.06,M['dk'],.012)]; z=1.06
    for d in range(decks): zs+= [(z+.36,wlo,.012),(z+.92,win,.012),(z+.98,M['dk'],0)]; z+=.98; zs+= [((z+.70) if d<decks-1 else h-.16,paint if d<decks-1 else band,0)]; z=zs[-1][0]
    zs+= [(h-.05,band,.06),(h,band,.18)]; Z=[a[0] for a in zs]; L.append(stack([R(a[2]) for a in zs],Z,np.stack([np.broadcast_to(a[1],n) for a in zs[1:]]))); L.append(cap(R(.18),h,band,.03)); L.append(cap(R(0),.32,M['dk'],0,True)); z=1.06
    for d in range(decks):                                                     # posts between the windows, wide front glass
        for x in np.linspace(-l/2+rr,l/2-rr,nx+1):
            for S in(-1,1): L.append(bx(x-.035,x+.035,*sorted((S*(w-.02),S*(w+.004))),z,z+.92,M['dk']))
        L.append(bx(l/2-.004,l/2+.012,-w+.20,w-.20,z-(.22 if d==0 else 0),z+.94,M['gl'])); z+=1.68
    zd=1.06+.98+.10 if decks>1 else h-.62; L.append(bx(l/2-.01,l/2+.03,-.85,.85,zd,zd+.38,M['dk'])); L.append(bx(l/2+.03,l/2+.036,-.70,.70,zd+.07,zd+.31,amb)); K=1 if left else -1
    for x in(4.55,-.1): y0,y1=sorted((K*(w-.01),K*(w+.012))); L.append(bx(x-.62,x+.62,y0,y1,.40,2.02,M['gl'])); L.append(bx(x-.02,x+.02,y0,y1+.004 if K>0 else y1,.40,2.02,M['dk'])); L.append(bx(x-.66,x-.62,y0,y1,.38,2.06,M['dk'])); L.append(bx(x+.62,x+.66,y0,y1,.38,2.06,M['dk']))
    if decks>1:                                                                # plain coloured panel where the side advertisement is
        for S in(-1,1): L.append(bx(-3.6,2.6,*sorted((S*(w-.01),S*(w+.010))),2.12,2.68,ad))
    for S in(-1,1):
        for x in((-3.4,3.45) if decks==1 else (-4.35,-3.15,3.45)): L.append(arch(x,S*(w+.002),.49,M['dk'],S)); L.append(wheel(x,S*(w+.05),.49,.28,M['ty'],M['ri'],M['dk'],S,10))
        L.append(bx(l/2-.03,l/2+.02,*sorted((S*.72,S*1.08)),.62,.78,M['hl'])); L.append(bx(-l/2-.02,-l/2+.03,*sorted((S*.95,S*1.12)),.80,1.25,M['tl'])); L.append(bx(l/2+.02,l/2+.30,*sorted((S*1.12,S*1.18)),2.25,2.30,M['dk'])); L.append(bx(l/2+.24,l/2+.32,*sorted((S*1.10,S*1.38)),1.78,2.26,M['dk']))
    L.append(bx(l/2,l/2+.02,-.26,.26,.46,.57,M['wt'])); L.append(bx(-l/2-.02,-l/2,-.26,.26,.60,.71,M['ye'] if left else M['wt'])); L.append(bx(-l/2-.012,-l/2,-.95,.95,1.35,1.95,M['gr'])); L.append(bx(-5.,-3.2,-.8,.8,h,h+.22,M['wt'])); return L
def minibus(M,left,paint,roof,lit,amb):
    l,w=7.0,1.03; L=[]; nx=6; R=lambda i,f=0.: ring(-l/2+i,l/2-i-f,w-i,.24,3,nx,1); r0=R(0); n=len(r0); mid=(r0+np.roll(r0,-1,0))/2; fr=mid[:,0]>l/2-.3; win=np.where(np.abs(mid[:,1])>w-.01,lit,np.where(fr,M['gl'],paint)); T=[(.30,0,0,paint),(.42,0,0,paint),(1.16,0,.10,paint),(1.20,.01,.13,M['dk']),(1.92,.05,.52,win),(1.98,.05,.56,M['dk']),(2.20,.07,.66,roof),(2.42,.12,.78,roof),(2.50,.24,.95,roof)]; L.append(stack([R(a,f) for _,a,f,_ in T],[t[0] for t in T],np.stack([np.broadcast_to(t[3],n) for t in T[1:]]))); L.append(cap(R(.24,.95),2.50,roof,.03)); L.append(cap(R(0),.30,M['dk'],0,True)); K=1 if left else -1
    for x in np.linspace(-l/2+.24,l/2-.95,nx):
        for S in(-1,1): L.append(bx(x-.03,x+.03,*sorted((S*(w-.07),S*(w-.004))),1.18,1.95,paint))
    L.append(bx(1.05,1.95,*sorted((K*(w-.03),K*(w+.01))),.36,1.95,M['gl'])); L.append(bx(1.48,1.52,*sorted((K*(w-.03),K*(w+.016))),.36,1.95,paint)); L.append(bx(l/2-.72,l/2-.60,-.45,.45,2.22,2.44,amb))
    for S in(-1,1):
        for x in(-1.9,2.25): L.append(arch(x,S*(w+.002),.36,M['dk'],S)); L.append(wheel(x,S*(w+.05),.36,.22,M['ty'],M['ri'],M['dk'],S,6))
        L.append(bx(l/2-.03,l/2+.02,*sorted((S*.55,S*.88)),.72,.90,M['hl'])); L.append(bx(-l/2-.02,-l/2+.02,*sorted((S*.80,S*.95)),.85,1.15,M['tl'])); L.append(bx(l/2-.45,l/2-.37,*sorted((S*1.02,S*1.27)),1.35,1.72,M['dk']))
    L.append(bx(l/2-.01,l/2+.012,-.45,.45,.72,.88,M['dk'])); L.append(bx(l/2,l/2+.02,-.26,.26,.46,.57,M['wt'])); L.append(bx(-l/2-.02,-l/2,-.26,.26,.55,.66,M['ye'] if left else M['wt'])); L.append(bx(-l/2-.012,-l/2,-.72,.72,1.25,1.85,M['gl'])); return L
def lorry(M,left,box,frame):
    l,w=8.4,1.19; L=[]; R=lambda i,f,x0=l/2-1.95: ring(x0,l/2-f,w-.06-i,.16,3,2,1); r0=R(0,0); n=len(r0); mid=(r0+np.roll(r0,-1,0))/2; fr=mid[:,0]>l/2-.25; back=mid[:,0]<l/2-1.8; win=np.where(back,M['p'],M['gl']); win=np.where((np.abs(mid[:,1])>w-.07)&(mid[:,0]<l/2-1.0),M['p'],win); T=[(.48,0,.02,M['dk']),(.80,0,0,M['dk']),(1.42,0,.03,M['p']),(1.48,0,.05,M['p']),(2.22,.05,.24,win),(2.44,.09,.36,M['p']),(2.52,.18,.48,M['p'])]; L.append(stack([R(a,f) for _,a,f,_ in T],[t[0] for t in T],np.stack([np.broadcast_to(t[3],n) for t in T[1:]]))); L.append(cap(R(.18,.48),2.52,M['p'],.02)); L.append(bx(-l/2,l/2-2.1,-w,w,1.02,3.35,box)); L.append(bx(-l/2+.1,l/2-1.9,-.42,.42,.62,.96,M['dk']))
    for S in(-1,1):
        for x in np.linspace(-l/2,l/2-2.1,8): L.append(bx(x-.03,x+.03,*sorted((S*(w-.01),S*(w+.018))),1.02,3.35,frame))
        for z in(1.02,3.29): L.append(bx(-l/2,l/2-2.1,*sorted((S*(w-.01),S*(w+.022))),z,z+.07,frame))
        L.append(bx(-1.4,1.0,*sorted((S*(w-.06),S*w)),.45,.52,frame)); L.append(bx(-1.4,1.0,*sorted((S*(w-.06),S*w)),.72,.79,frame))
        for x in(-2.75,3.05): L.append(wheel(x,S*(w-.03),.47,.42 if x<0 else .26,M['ty'],M['gr'],M['dk'],S,8))
        L.append(bx(l/2-.03,l/2+.02,*sorted((S*.62,S*1.0)),.62,.80,M['hl'])); L.append(bx(-l/2-.03,-l/2+.02,*sorted((S*.80,S*1.08)),.78,.93,M['tl'])); L.append(bx(l/2-.02,l/2+.10,*sorted((S*1.18,S*1.40)),1.55,2.15,M['dk'])); L.append(bx(-l/2-.03,-l/2,*sorted((S*.02,S*.05)),1.06,3.3,frame)); L.append(bx(-l/2-.03,-l/2,*sorted((S*(w-.07),S*w)),1.02,3.35,frame))
    L.append(bx(l/2-.03,l/2+.012,-.75,.75,1.02,1.30,M['dk'])); L.append(bx(l/2,l/2+.02,-.26,.26,.60,.71,M['wt'])); L.append(bx(-l/2-.03,-l/2,-.26,.26,.80,.91,M['ye'] if left else M['wt'])); return L
NAMES=['car_n','suv_n','taxi_n','van_n','bus_n','dbus_n','truck_n']
def vehicles(pm,left,macau=False):
    M=mats(pm); li=pm((.05,.05,.05),(.17,.155,.125)); lo=pm((.05,.05,.05),(.045,.04,.03)); L2=(li,lo); am=pm((.1,.08,.02),(5,2.7,.35)); cream=pm(_hx(0xe9dfb9)); rd=pm(_hx(0x121214 if macau else 0xb5221f)); gn=pm(_hx(0x1f7a4a)); sil=pm(_hx(0xe0d9bf if macau else 0xd4d5d3)); O=[car(M,left),car(M,left,'suv'),car(M,left,paint=rd,roof=sil,sign=pm((.9,.9,.85),(5,4.5,3.4))) if left else car(M,left,paint=pm(_hx(0x2c6fae)),roof=pm(_hx(0x2c6fae)),sign=pm((.9,.9,.85),(5,4.5,3.4))),minibus(M,left,pm(_hx(0xdfe2df)) if macau else cream if left else sil,pm(_hx(0xdfe2df)) if macau else gn if left else sil,li,am),coach(M,left,3.15,1,pm(_hx(0xdfe2df)) if macau else rd if left else pm(_hx(0x2f7d6a)),sil,L2,am,None),coach(M,left,3.15,1,pm(_hx(0xdfe2df)),sil,L2,am,None) if macau else coach(M,left,4.38,2,rd if left else pm(_hx(0x2a6f9e)),rd if left else sil,L2,am,pm(_hx(0xe6d9b0))),lorry(M,left,pm(_hx(0xdadbd8)),pm(_hx(0xa9acad),m=2))]
    return [(np.concatenate([a for a,_ in L]),np.concatenate([b for _,b in L])) for L in O]
if __name__=='__main__':                                                       # picture of all vehicles: vehicles.py out.png
    import sys; from PIL import Image; pal=[]
    def pm(c,e=(0,0,0),m=0,seed=0): pal.append((.45,.47,.50) if seed==1 else (.10,.13,.16) if m==1 else (.95,.93,.85) if e[0]>20 else (.8,.35,.08) if e[0]>4 and c[0]<.2 else (.28,.28,.26) if .2<e[0]<1 else c); return len(pal)-1
    V=vehicles(pm,True); print({n:len(a) for n,(a,_) in zip(NAMES,V)}); W,H=1900,1250; im=np.full((H,W,3),.55); zb=np.full((H,W),-1e9); pal=np.array(pal,float); n_deg=0
    P=[(0,250,260,75,-38),(1,650,260,75,-38),(2,1050,260,75,-38),(0,1420,260,75,140),(2,1750,260,75,140),(3,330,620,75,-38),(6,900,640,75,-38),(6,1500,640,75,140),(4,450,1130,60,-38),(5,1330,1130,60,-38)]
    for i,cx,cy,s,a in P:
        t,m=V[i]; a=np.radians(a-90); R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); v=t@R.T; e=np.radians(14); D=v[...,0]*0; n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
        X=cx+v[...,0]*s*1.0; Y=cy-(v[...,2]*np.cos(e)+v[...,1]*np.sin(e))*s; Dp=-v[...,1]*np.cos(e)+v[...,2]*np.sin(e); view=np.array([0,-np.cos(e),np.sin(e)])
        for x,y,d,nn,c in zip(X,Y,Dp,n,m):
            x0,x1,y0,y1=int(max(x.min(),0)),int(min(x.max()+2,W)),int(max(y.min(),0)),int(min(y.max()+2,H)); ar=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0])
            if abs(ar)<1e-6 or x1<=x0 or y1<=y0: continue
            gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-x[0])*(y[2]-y[0])-(x[2]-x[0])*(gy-y[0]))/ar; g=((x[1]-x[0])*(gy-y[0])-(gx-x[0])*(y[1]-y[0]))/ar; k=(b>=-1e-3)&(g>=-1e-3)&(b+g<=1.001); z=d[0]+b*(d[1]-d[0])+g*(d[2]-d[0]); sub=zb[y0:y1,x0:x1]; k&=z>sub+1e-6; sub[k]=z[k]; f=nn if nn@view>0 else -nn; im[y0:y1,x0:x1][k]=np.clip(pal[c]*(.40+.8*max(0,f@np.array([.35,-.45,.82]))),0,1)**(1/2.2)
    Image.fromarray((im*255).astype('u1')).save(sys.argv[1])
