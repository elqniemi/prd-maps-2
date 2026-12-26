import numpy as np
from PIL import Image,ImageFilter
import scipy.ndimage as nd
D='out/tiles/overview/base/'; S='/tmp/prd/'
def mos(pre,c0,c1,r0,r1,k):
    o=Image.new('RGB',((c1-c0)*2048//k,(r1-r0)*2048//k))
    for c in range(c0,c1):
        for r in range(r0,r1):
            i=Image.open(f'{D}{pre}_{c}_{r}.jpg').convert('RGB'); o.paste(i.reduce(k),((c-c0)*2048//k,(r-r0)*2048//k))
    return o
d=mos('base',4,12,3,8,8); n=mos('basen',4,12,3,8,8)
def lin(a): a=a/255.; return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a): a=np.clip(a,0,1); return (np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)*255).astype('u1')
N=lin(np.asarray(n,float)); 
g=sum(w*np.stack([nd.gaussian_filter(N[...,k],s) for k in range(3)],-1) for w,s in((.5,3),(.35,12),(.25,40)))
lum=N.mean(-1,keepdims=True); base=np.minimum(N,.02)
x=N*5+g*4*np.array([1.15,.95,.7]); x=x-0.012; x=np.clip(x,0,None); x=x/(1+x*.6)
Image.fromarray(srgb(x)).save(S+'g_n.jpg',quality=92)
A=lin(np.asarray(d,float)); L=A.mean(-1,keepdims=True)
y=(A/.36)**1.45*.33; m=y.mean(-1,keepdims=True); y=m+(y-m)*1.15
Image.fromarray(srgb(y)).save(S+'g_d.jpg',quality=92); print(d.size,N.mean(),x.mean())
def grade_n(N,k):
    amb=nd.minimum_filter(N.mean(-1),3)[...,None]
    e=np.clip(N-np.array([.0165,.0165,.0165]),0,None)
    bl=lambda s:np.stack([nd.gaussian_filter(e[...,c],s) for c in range(3)],-1)
    warm=np.array([1.2,.92,.62])
    x=N*1.0*np.array([.7,.85,1.1])+e*7+bl(4*k)*warm*5+bl(20*k)*warm*4
    return x/(1+x*.7)
Image.fromarray(srgb(grade_n(N,1))).save(S+'g_n2.jpg',quality=92)
A=lin(np.asarray(d,float))
y=(A/.36)**1.3*.29; m=y.mean(-1,keepdims=True); y=np.clip(m+(y-m)*1.05,0,None); y=y/(1+np.clip(y-.55,0,None)*.6)
Image.fromarray(srgb(y)).save(S+'g_d2.jpg',quality=92)
i=Image.open(D+'basen_8_7.jpg').convert('RGB').crop((300,300,1500,1100)); M=lin(np.asarray(i,float))
o=Image.new('RGB',(2400,800)); o.paste(i,(0,0)); o.paste(Image.fromarray(srgb(grade_n(M,6))),(1200,0)); o.save(S+'g_n100.jpg',quality=92)
