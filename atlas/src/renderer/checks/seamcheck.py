"""seamcheck.py NEW PLACE [OUT.png]: step across each border of the tiles in NEW (neighbour from NEW, else PLACE), 8 px blocks, minus the same border in the old pictures; lists places that got worse"""
import sys,os,re,numpy as np; from PIL import Image,ImageDraw
N,O=[p.rstrip('/')+'/' for p in sys.argv[1:3]]; T=sorted({m[1] for f in os.listdir(N) if (m:=re.match(r'base_(\d+_\d+)\.jpg$',f))}); C={}
def fn(dirs,p,c,r): return next((d+f'{p}_{c}_{r}.jpg' for d in dirs if os.path.exists(d+f'{p}_{c}_{r}.jpg')),None)
def L(dirs,p,c,r):
    f=fn(dirs,p,c,r)
    if f not in C:
        if f is None: return None
        a=np.asarray(Image.open(f).convert('RGB')).astype(np.float32); C[f]=(a[:,:3].copy(),a[:,-3:].copy(),a[:3].transpose(1,0,2).copy(),a[-3:].transpose(1,0,2).copy())
    return C[f]
def e(a,b,i,j):
    a,b=a[i],b[j]
    if i in(0,2): a=a[:,::-1]
    if j in(1,3): b=b[:,::-1]
    bl=lambda q:np.abs(q).max(1).reshape(256,8).mean(1); return bl(a[:,-1]-b[:,0])-2.2*np.maximum(bl(a[:,-1]-a[:,-2]),bl(b[:,0]-b[:,1]))
bad=[];n=0;miss=set();nob=0;seen=set()
for t in T:
    c,r=map(int,t.split('_'))
    for p in('base','basen'):
        for dx,dy,i,j in((1,0,1,0),(-1,0,0,1),(0,1,3,2),(0,-1,2,3)):
            k=(p,)+tuple(sorted(((c,r),(c+dx,r+dy))))
            if k in seen: continue
            seen.add(k); a,b=L((N,O),p,c,r),L((N,O),p,c+dx,r+dy)
            if a is None or b is None: miss.add(f'{c+dx}_{r+dy}'); continue
            n+=1; s=e(a,b,i,j); a0,b0=L((O,),p,c,r),L((O,),p,c+dx,r+dy)
            if a0 is None or b0 is None: nob+=1; g=s
            else: g=np.where(s>10,s-np.maximum(e(a0,b0,i,j),0),0)
            for q in np.where((s>10)&(g>8))[0]: bad.append((round(float(g[q]),1),p,c,r,dx,dy,int(q*8)))
bad.sort(reverse=True); m=[]
for b in bad:
    if not any(b[1:6]==o[1:6] and abs(b[6]-o[6])<60 for o in m): m.append(b)
print(len(T),'tiles',n,'borders; worse places',len(m),'; no old pair',nob,'; neighbour not here',len(miss)); [print(*b) for b in m[:24]]
if len(sys.argv)>3 and m:
    m=m[:24]; W=Image.new('RGB',(1640,((len(m)+3)//4)*206))
    for i,(g,p,c,r,dx,dy,q) in enumerate(m):
        for k,D in enumerate(((O,),(N,O))):
            P=Image.new('RGB',(200,200)); 
            for ox in(-1,0,1):
                for oy in(-1,0,1):
                    f=fn(D,p,c+ox,r+oy)
                    cx=(2048 if dx>0 else 0 if dx<0 else q); cy=(2048 if dy>0 else 0 if dy<0 else q); X,Y=ox*2048-cx+100,oy*2048-cy+100
                    if f and X<200 and Y<200 and X>-2048 and Y>-2048:
                        P.paste(Image.open(f).convert('RGB').crop((max(0,-X),max(0,-Y),min(2048,200-X),min(2048,200-Y))),(max(0,X),max(0,Y)))
            W.paste(P,(i%4*410+k*203,i//4*206))
        ImageDraw.Draw(W).text((i%4*410+2,i//4*206+2),f'{p[4:]} {c}_{r} {dx},{dy} {g}',fill=(255,0,255))
    W.save(sys.argv[3])
