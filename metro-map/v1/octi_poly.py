"""stylise closed polygons octilinearly, with rounded corners"""
import numpy as np
from shapely.geometry import Polygon,MultiPolygon,LineString
from shapely.ops import unary_union
from layout import directions,LP,D8
def octi_rings(rings,tol=1.6,wpos=1.,bendw=.55):
    """rings: list of Nx2 (closed w/o repeat)"""
    from shapely.geometry import LinearRing
    pts=[];U=[];V=[];ptr=[]
    for r in rings:
        q=np.array(LinearRing(r).simplify(tol).coords)[:-1]
        if len(q)<4: ptr.append(None); continue
        o=len(pts); n=len(q); pts+=list(q); U+=[o+i for i in range(n)]; V+=[o+(i+1)%n for i in range(n)]; ptr.append((o,n))
    P=np.array(pts);U=np.array(U);V=np.array(V)
    prev={v:e for e,v in enumerate(V)}
    thr={}
    for e,u in enumerate(U):
        a,b=prev[u],e; thr[(min(a,b),max(a,b))]=1
    lab=directions(P,U,V,thr,n_it=min(8_000_000,len(U)*4000),bendw=bendw)
    n=len(P); lp=LP(2*n)
    for e in range(len(U)):
        u,v=U[e],V[e];dx,dy=D8[lab[e]]
        lp.absdev([t for t in [(2*v,-dy),(2*u,dy),(2*v+1,dx),(2*u+1,-dx)] if t[1]],0.,30.)
        lp.ge([t for t in [(2*v,dx),(2*u,-dx),(2*v+1,dy),(2*u+1,-dy)] if t[1]],.2,5.)
    for i in range(n): lp.absdev([(2*i,1.)],P[i,0],wpos); lp.absdev([(2*i+1,1.)],P[i,1],wpos)
    x,st=lp.solve(50); Q=x[:2*n].reshape(-1,2)
    return [None if p is None else Q[p[0]:p[0]+p[1]] for p in ptr]
def clean(r):
    """drop collinear vertices"""
    r=[p for i,p in enumerate(r) if np.hypot(*(p-r[i-1]))>.15]
    ch=True
    while ch and len(r)>3:
        ch=False
        for i in range(len(r)):
            a,b,c=r[i-1],r[i],r[(i+1)%len(r)]; u=b-a;v=c-b
            if abs(u[0]*v[1]-u[1]*v[0])<.03*np.hypot(*u)*np.hypot(*v)+1e-9: r.pop(i); ch=True; break
    return r
def rounded_path(r,R,closed=True):
    """svg path with quadratic-free arcs (cubic approx)"""
    n=len(r); out=[]
    if n<3 and closed: return ''
    f=lambda p:f'{p[0]:.2f} {p[1]:.2f}'
    rng=range(n) if closed else range(1,n-1)
    if not closed: out.append('M'+f(r[0]))
    first=True
    for i in rng:
        a,b,c=r[i-1],r[i],r[(i+1)%n]; u=a-b;v=c-b; lu,lv=np.hypot(*u),np.hypot(*v)
        if min(lu,lv)<1e-6: continue
        cosang=np.clip(np.dot(u,v)/lu/lv,-1,1); th=np.arccos(cosang); 
        if np.pi-th<.02: 
            if first and closed: out.append('M'+f(b)); first=False
            else: out.append('L'+f(b))
            continue
        t=min(R/np.tan(th/2),lu*.5,lv*.5); rr=t*np.tan(th/2)
        p=b+u/lu*t;q=b+v/lv*t; sw=1 if (-u[0]*v[1]+u[1]*v[0])>0 else 0
        out.append(('M' if first and closed else 'L')+f(p)); first=False
        out.append(f'A{rr:.2f} {rr:.2f} 0 0 {sw} {f(q)}')
    if closed: out.append('Z')
    else: out.append('L'+f(r[-1]))
    return ''.join(out)
