"""relief.py: relief of the near walls of official building models by rule (q 3). surf.rs draws windows, pipes and air conditioners on these walls as pictures with parallax; from the street
the wall itself stays flat. This module sets solid parts on the same windows (same hashes, same bays as facade.rs): concrete hoods, floor ledges, window frames, window cages, projecting balconies with
parapets, drain pipes, metal awnings. A part stands only where the wall is really there (four points around it lie on its triangles) and never in front of a sign. Camera key `relief` = range in metres."""
import numpy as np, numba as nb
M32=0xffffffff
def hsh(x): x&=M32; x^=x>>16; x=x*0x7feb352d&M32; x^=x>>15; x=x*0x846ca68b&M32; return x^(x>>16)
def h2(a,b): q=b*0x9e3779b9&M32; q=(q<<7|q>>25)&M32; return hsh(a^((q+0x3c6ef372)&M32))
def rnd(a,b): return (h2(a,b)>>8)/16777216.
@nb.njit(cache=False)
def cover(T,F,u,z):
    """shop value of the triangle at (u,z) in wall axes, -1 = no wall there"""
    for k in range(len(T)):
        a=T[k]; d=(a[1,0]-a[0,0])*(a[2,1]-a[0,1])-(a[2,0]-a[0,0])*(a[1,1]-a[0,1])
        if abs(d)<1e-9: continue
        p=((u-a[0,0])*(a[2,1]-a[0,1])-(a[2,0]-a[0,0])*(z-a[0,1]))/d; q=((a[1,0]-a[0,0])*(z-a[0,1])-(u-a[0,0])*(a[1,1]-a[0,1]))/d
        if p>=-1e-3 and q>=-1e-3 and p+q<=1.002: return F[k]
    return -1
FL=2.85
def anchor(T,I,L,BAYS):
    """storeys of the flat walls start at the foot of the wall or above its shop storeys and end below its top: BAYS[k][5] = offset of the storey lines, [6] = height above which the wall is plain.
    Walls of one building share the offset of the largest wall whose foot is at or below theirs, unless their own foot makes up a good part of the building."""
    mat=I&0xfffffff; k6=np.nonzero((I>>28)==6)[0]; mm=L[mat[k6],6].astype(np.int64); co=mm>>20; g=(co>400)&((mm&255)==6)&(co-400<len(BAYS)); k6=k6[g]; mm=mm[g]; co=co[g]-400; B=np.asarray(BAYS,float); g=(B[co][:,4]<0)&(B[co][:,7]==0); k6=k6[g]; mm=mm[g]; co=co[g]
    if not len(k6): return 0
    t=np.asarray(T[k6],float); n=len(BAYS); z0=np.full(n,9e9); z1=np.full(n,-9e9); ar=np.zeros(n); sh=np.zeros(n); sd=np.zeros(n); np.minimum.at(z0,co,t[...,2].min(1)); np.maximum.at(z1,co,t[...,2].max(1)); np.add.at(ar,co,np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2); np.maximum.at(sh,co,(mm>>8&0xfff).astype(float)); sd[co]=L[mat[k6],7]
    f=np.where(sh>0,sh*.5-50+11.8,z0)
    for s in np.unique(sd[co]):
        w=np.nonzero((sd==s)&(ar>0))[0]; o=w[np.argsort(-ar[w])]; tot=ar[w].sum()
        for i in w:
            near=o[np.abs(f[o]-f[i])<.35]; own=ar[near].sum()
            if own<.15*tot: q=[j for j in o if f[j]<=f[i]+.35]; f0=f[q[0]] if q else f[o[0]]
            else: f0=f[near[0]]
            off=f0%FL-FL; off+=FL*(off<=-FL+1e-6); top=off+np.floor((z1[i]-off-2.75)/FL+1)*FL; BAYS[i][5]=float(off); BAYS[i][6]=float(max(top,z0[i]+.01))
    return int((ar>0).sum())
def draw(c,rng):
    from meshes import hx
    T,I,L,BAYS,C,pm,obox,sg=(c[k] for k in('T','I','pmt','bays','C','pm','obox','sg')); mat=I&0xfffffff; k6=np.nonzero((I>>28)==6)[0]; mm=L[mat[k6],6].astype(np.int64); co=mm>>20; g=(co>400)&((mm&255)==6); k6=k6[g]; mm=mm[g]; co=co[g]-400
    ce=np.asarray(T[k6]).mean(1); B=np.asarray(BAYS,float); ok=(np.hypot(*(ce[:,:2]-C[:2]).T)<rng+25)&(co<len(B)); k6=k6[ok]; mm=mm[ok]; co=co[ok]; ok=(B[co][:,4]<0)&(B[co][:,7]==0); k6=k6[ok]; mm=mm[ok]; co=co[ok]; o=np.argsort(co,kind='stable'); k6=k6[o]; mm=mm[o]; co=co[o]; st=np.r_[0,np.nonzero(np.diff(co))[0]+1,len(co)]
    awn=[pm(hx(h),seed=8) for h in(0x8fa39a,0xa39a8c,0x7f8c99,0x9a7f6a)]; met=[pm(hx(h),seed=8) for h in(0xb9bcbc,0x8f9698,0x6f7a72)]; O=[]; n=0
    s_c=sg['c'].astype(float) if len(sg) else np.zeros((0,3)); s_u=sg['u'].astype(float) if len(sg) else s_c; s_v=np.abs(sg['v'][:,2].astype(float)) if len(sg) else np.zeros(0); near=np.hypot(*(s_c[:,:2]-C[:2]).T)<rng+30; s_c=s_c[near]; s_u=s_u[near]; s_v=s_v[near]
    for a,b in zip(st[:-1],st[1:]):
        if b<=a: continue
        w=B[co[a]]; P=np.array([w[0],w[1],0.]); N=np.array([w[2],w[3],0.]); l=-w[4]; t=np.asarray(T[k6[a:b]],float); nn=np.cross(t[0,1]-t[0,0],t[0,2]-t[0,0]); N=N if nn@N>0 else -N; D=np.array([-N[1],N[0],0.])
        if l<2.6 or (C-P)@N<0 or np.hypot(*(P-C)[:2])>rng: continue
        dist=float(np.hypot(*(P-C)[:2])); Q=np.stack([(t-P)@D+l/2,t[:,:,2]],2); F=(mm[a:b]>>8&0xfff).astype(np.int64); seed=int(L[mat[k6[a]],7])&M32; s=h2(seed,int(co[a])+400); z0,z1=Q[:,:,1].min(),Q[:,:,1].max(); e1=Q[:,1]-Q[:,0]; e2=Q[:,2]-Q[:,0]; area=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/2
        if area<12 or z1-z0<4: continue
        # signs in front of this wall: their extent in wall axes
        r=s_c-P; dd=r@N; e=np.abs(s_u@D); f=np.abs(s_u@N); i=np.nonzero((dd<7)&(dd>-1)&(np.abs(r@D)<l/2+2))[0]; Z=np.c_[(r@D)[i]+l/2-e[i],(r@D)[i]+l/2+e[i],s_c[i,2]-s_v[i],s_c[i,2]+s_v[i]]
        free=lambda u0,u1,a0,a1: not ((Z[:,0]<u1+.1)&(Z[:,1]>u0-.1)&(Z[:,2]<a1+.1)&(Z[:,3]>a0-.1)).any()
        def on(u0,u1,a0,a1,v): return all(cover(Q,F,u,z)==v for u,z in((u0,a0),(u1,a0),(u0,a1),(u1,a1),((u0+u1)/2,(a0+a1)/2)))
        def put(u,o,z,hu,ho,hz,m): p=P+D*(u-l/2)+N*o; O.append((*p[:2],z,hu,ho,hz,D[0],D[1],m))
        off,top=w[5],w[6]; own=h2(seed,4100); cw=np.array(L[mat[k6[a]],:3]); cm=lambda k,h: pm(tuple(np.clip(cw*(1-k)+np.array(hx(h))*k,0,.9)),seed=8); hood=rnd(own,1)<.6; ledge=rnd(own,2)<.6; balc=rnd(own,3)<.45 and z1-z0>11; cage=rnd(own,4)<.7; mc=cm(.30,(0xa8a49a,0xb5b0a4,0x98958c)[int(rnd(own,5)*3)]); mp=cm(.7,(0x8f9290,0xb8b4a8,0x7a6a5c)[int(rnd(own,6)*3)]); mb=met[int(rnd(own,7)*3)]; vs=sorted(set(F.tolist()))
        for v in vs:
            zs=v*.5-50 if v else 0.
            for com in((True,False) if v else(False,)):
                fl=3.7 if com else 2.85; bay=3.4 if com else 2.9+rnd(s,7); nb_=max(1,int(np.floor(l/bay+.5))); bw=l/nb_; y0=.95 if com else .55 if rnd(s,13)<.35 else .95; base=zs+4.4 if com else off; ks=range(2) if com else range(max(int(np.floor((zs+11.8-off)/fl+.02)) if v else int(np.floor((z0-off)/fl+.02)),0),int(np.floor((top-off)/fl+.02)))
                for i in range(nb_):
                    ci=h2(h2(s,i),5); q=rnd(ci,1); blank=q<.10 and l>5; small=not com and q<.34; hw=min(bw*(.46+.22*rnd(ci,2)),2.4)/2 if not(com or small) else .36 if small else bw/2-.35; um=(i+.5)*bw; ya,yb=(1.25,2.15) if small else (y0,2.85 if com else fl-.45); pipe=i>0 and rnd(s,i+700)<.35; col=balc and not small and not blank and not com and rnd(h2(own,i),8)<.55
                    for k in ks:
                        z=base+k*fl; e=h2(h2(s,i+6000),k)
                        if v and not com and z<zs+11.75: continue
                        if ledge and on(i*bw+.05,(i+1)*bw-.05,z+.02,z+fl*.5,v) and free(i*bw,(i+1)*bw,z-.1,z+.1): put(um,.05,z,bw/2,.05,.07,mc)
                        if pipe and on(i*bw+.05,i*bw+.12,z+.05,z+fl-.05,v) and free(i*bw-.2,i*bw+.2,z,z+fl):
                            put(i*bw,.10,z+fl/2,.055,.055,fl/2,mp); put(i*bw,.10,z+.45,.078,.078,.07,mp)
                            if rnd(e,9)<.5: put(i*bw+.45,.075,z+.32,.45,.035,.035,mp)
                            if rnd(s,i+730)<.5: put(i*bw+.19,.08,z+fl/2,.035,.035,fl/2,mp)
                        if blank or not on(um-hw-.15,um+hw+.15,z+.15,z+yb+.2,v): continue
                        if col:
                            if on(um-bw/2+.1,um+bw/2-.1,z+.05,z+1.,v) and free(i*bw,(i+1)*bw,z-.15,z+1.2):   # balcony: slab, parapet on three sides, some closed by window frames
                                hb=bw/2-.14; put(um,.45,z+.03,hb,.45,.06,mc); put(um,.87,z+.50,hb,.035,.42,mc); [put(um+g*(hb-.035),.45,z+.50,.035,.40,.42,mc) for g in(-1,1)]; put(um,.87,z+.95,hb+.02,.06,.025,mp)
                                if rnd(e,3)<.35:
                                    for g in np.linspace(-hb+.03,hb-.03,5): put(um+g,.87,z+1.75,.022,.022,.80,mb)
                                    put(um,.87,z+2.56,hb,.03,.03,mb); put(um,.45,z+2.62,hb+.05,.50,.02,awn[int(rnd(e,4)*4)])
                            continue
                        if not free(um-hw-.2,um+hw+.2,z+ya-.2,z+yb+.4): continue
                        if cage and not small and not com and rnd(e,5)<.20 and dist<90:       # window cage of flat bars
                            zc,hc=z+(ya+yb)/2,(yb-ya)/2+.06; [put(um,.44,zc+g*hc,hw+.05,.016,.016,mb) for g in(-1,-.33,.33,1)]; [put(um+g*(hw+.05),.22,zc+j*hc,.014,.22,.014,mb) for g in(-1,1) for j in(-1,-.33,.33,1)]; [put(um+g,.44,zc,.009,.009,hc,mb) for g in np.linspace(-hw-.05,hw+.05,max(4,int(hw*2/.16)))]; put(um,.22,zc-hc,hw+.04,.21,.012,mb); continue
                        if hood: put(um,.17,z+yb+.09,hw+.14,.17,.04,mc)
                        elif not small:
                            for g in(-1,1): put(um+g*(hw+.06),.11,z+(ya+yb)/2,.05,.11,(yb-ya)/2+.1,mc)
                            for g in(ya-.06,yb+.06): put(um,.11,z+g,hw+.11,.11,.05,mc)
                        if not small and rnd(e,3)<.13: put(um,.36,z+yb+.17,hw+.16,.36,.016,awn[int(rnd(e,4)*4)])
        n+=1
    if O: q=np.array(O,float); obox(q[:,:3],q[:,3:6],q[:,6],q[:,7],q[:,8].astype(int))
    return n,len(O)
