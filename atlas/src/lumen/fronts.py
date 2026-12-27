"""fronts.py: light fronts, light lines and large screens on real buildings that no open data set contains.
fronts.json is written by src/views/front_table.py (place, size, colour and brightness = own observation, q "o"). Patterns are drawn here from simple shapes; no picture, no logo.
Row: id, c [x,y,z] in map metres, n [nx,ny] facing (flat: 1 = lies on the ground, n = direction of its upper edge), w, h, fe / be = light of pattern and panel (linear RGB, 1 = 60 cd/m2), free = no panel, k 3 = screen with slow colour fields,
pat = shapes in shares of the front (x to the right, y down). Rows "lamps": points with light. "views" limits a row to certain cameras, "not" excludes some."""
import json,os,numpy as np
from PIL import Image,ImageDraw,ImageFont
P=os.path.dirname(os.path.abspath(__file__))+'/fronts.json'; FN='/usr/share/fonts/opentype/noto/NotoSansCJK-'
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcfgd'}
def shapes(d,pat,W,H,mpx,mn):
    """mpx = pixels per metre, mn = least width of a line in pixels"""
    lw=lambda m: max(m*mpx,mn)
    def rect(x0,y0,x1,y1,v=255): d.rectangle((x0,y0,max(x1-1,x0),max(y1-1,y0)),fill=int(v))
    for s in pat:
        k,a=s[0],s[1:]
        if k=='rect': rect(a[0]*W,a[1]*H,a[2]*W,a[3]*H,a[4] if len(a)>4 else 255)
        elif k=='bars':                       # n bars of width m between y0 and y1
            n,m,y0,y1=a[:4]; x0,x1=a[4:6] if len(a)>5 else (0,1)
            for i in range(n): x=(x0+(x1-x0)*(i+.5)/n)*W; w=lw(m)/2; rect(x-w,y0*H,x+w,y1*H)
        elif k=='organ':                      # bars that end at different heights, highest in the middle
            n,m,lo=a[:3]
            for i in range(n): x=(i+.5)/n*W; w=lw(m)/2; q=abs((i+.5)/n*2-1); rect(x-w,H*lo*round(q*3)/3,x+w,H)
        elif k=='hbars':
            n,m,x0,x1=a[:4]
            for i in range(n): y=(i+.5)/n*H; w=lw(m)/2; rect(x0*W,y-w,x1*W,y+w)
        elif k=='dots':                       # nx by ny lit fields of w by h metres, share p lit
            nx,ny,w,h,p=a[:5]; rn=np.random.default_rng(int(a[5]) if len(a)>5 else 1); w,h=lw(w)/2,lw(h)/2
            for j in range(ny):
                for i in range(nx):
                    if rn.random()<p: x,y=(i+.5)/nx*W,(j+.5)/ny*H; rect(x-w,y-h,x+w,y+h,255*(.55+.45*rn.random()))
        elif k=='bands':                      # floors with uneven runs of lit panes behind glass: n floors, height m, x0, x1, share lit, seed, width of a pane in metres
            n,m,x0,x1,p,sd=a[:6]; pw=a[6] if len(a)>6 else 1.5; rn=np.random.default_rng(int(sd)); X0,X1=x0*W,x1*W; c=max(pw*mpx,2.); nc=max(1,int((X1-X0)/c)); w=lw(m)/2
            for i in range(n):
                y=(i+.5)/n*H; f=.45+.55*rn.random(); q=p*(.55+.9*rn.random()); j=0
                while j<nc:
                    r=1+int(rn.integers(1,6)); on=rn.random()<q; l=f*(.55+.45*rn.random())
                    for z in range(j,min(j+r,nc)):
                        if on: rect(X0+(z+.08)*(X1-X0)/nc,y-w,X0+(z+.92)*(X1-X0)/nc,y+w,255*l*(.8+.2*rn.random()))
                    j+=r
        elif k=='slits':                      # upright lit slits between ribs, uneven in height and light, some dark: n, width m, y0, y1, share, seed
            n,m,y0,y1,p,sd=a[:6]; rn=np.random.default_rng(int(sd))
            for i in range(n):
                u,v,l=rn.random(3)
                if u<p: x=(i+.5)/n*W; w=lw(m)/2; rect(x-w,(y0+(y1-y0)*.3*v)*H,x+w,y1*H,255*(.40+.60*l))
        elif k=='slants':                     # short slanting strokes that break off, thinner and rarer towards the bottom: n, width m, seed
            n,m,sd=a[:3]; rn=np.random.default_rng(int(sd))
            for i in range(n):
                y=(i+rn.random()*.8)/n
                if rn.random()<.15+.55*y: continue
                x0=rn.uniform(-.05,.45); x1=x0+rn.uniform(.25,.65); g=rn.uniform(.010,.028); f=(1-.62*y)*rn.uniform(.55,1.); d.line([(x0*W,y*H),((x0+x1)/2*W,(y+g*.35)*H),(x1*W,(y+g)*H)],fill=int(255*f),width=max(1,int(round(lw(m)*rn.uniform(.6,1.2)))))
        elif k=='frame': w=lw(a[0]); rect(0,0,W,w); rect(0,H-w,W,H); rect(0,0,w,H); rect(W-w,0,W,H)
        elif k=='line':
            q=[(x*(W-1),y*(H-1)) for x,y in a[1]]; d.line(q,fill=255,width=max(1,int(round(lw(a[0])))),joint='curve')
        elif k=='ribbon':                     # soft curve through points (Catmull-Rom)
            q=np.array(a[1],float)*[W-1,H-1]; q=np.r_[2*q[:1]-q[1:2],q,2*q[-1:]-q[-2:-1]]; o=[]
            for i in range(1,len(q)-2):
                t=np.linspace(0,1,14)[:,None]; o.append(.5*(2*q[i]+(q[i+1]-q[i-1])*t+(2*q[i-1]-5*q[i]+4*q[i+1]-q[i+2])*t**2+(3*q[i]-q[i-1]-3*q[i+1]+q[i+2])*t**3))
            d.line([tuple(p) for p in np.concatenate(o)],fill=255,width=max(1,int(round(lw(a[0])))),joint='curve')
        elif k=='ring': w=lw(a[0])/2; d.ellipse((w,w,W-w,H-w),outline=255,width=max(1,int(round(w*2))))
        elif k=='disc': d.ellipse((W*.04,H*.04,W*.96,H*.96),fill=255)
        elif k=='seg':                        # digits in seven segments: text, x0,y0,x1,y1, line width in metres
            t,x0,y0,x1,y1,m=a; n=len(t); cw=(x1-x0)*W/n; w=lw(m); X0,Y0,h=x0*W,y0*H,(y1-y0)*H
            for i,c in enumerate(t):
                l,r=X0+i*cw+cw*.14,X0+i*cw+cw*.86; ym=Y0+h/2; b={'a':(l,Y0,r,Y0+w),'g':(l,ym-w/2,r,ym+w/2),'d':(l,Y0+h-w,r,Y0+h),'f':(l,Y0,l+w,ym),'e':(l,ym,l+w,Y0+h),'b':(r-w,Y0,r,ym),'c':(r-w,ym,r,Y0+h)}
                for s_ in SEG.get(c,''): rect(*b[s_])
        elif k=='text':                       # words, x0,y0,x1,y1, upright 0/1
            t,x0,y0,x1,y1=a[:5]; up=len(a)>5 and a[5]; n=len(t); face=FN+(a[6] if len(a)>6 else 'Bold')+'.ttc'; 
            def fit(s,bx,by,bw,bh):
                z=max(5,int(bh*1.3)); f=ImageFont.truetype(face,z,index=3); b=d.textbbox((0,0),s,font=f); g=min(bw/max(b[2]-b[0],1),bh/max(b[3]-b[1],1)); f=ImageFont.truetype(face,max(5,int(z*g)),index=3); b=d.textbbox((0,0),s,font=f); d.text((bx+(bw-b[2]+b[0])/2-b[0],by+(bh-b[3]+b[1])/2-b[1]),s,fill=255,font=f)
            if up==1: ch=(y1-y0)*H/n; [fit(c,x0*W,y0*H+ch*i+ch*.05,(x1-x0)*W,ch*.9) for i,c in enumerate(t)]
            elif up==2:                       # word turned by 90 degrees, reading upwards
                w,h=int((y1-y0)*H),int((x1-x0)*W); im=Image.new('L',(max(w,1),max(h,1)),0); e=ImageDraw.Draw(im); z=max(5,int(h*1.3)); f=ImageFont.truetype(face,z,index=3); b=e.textbbox((0,0),t,font=f); g=min(w/max(b[2]-b[0],1),h/max(b[3]-b[1],1)); f=ImageFont.truetype(face,max(5,int(z*g)),index=3); b=e.textbbox((0,0),t,font=f); e.text(((w-b[2]+b[0])/2-b[0],(h-b[3]+b[1])/2-b[1]),t,fill=255,font=f); d._image.paste(im.rotate(90,expand=True),(int(x0*W),int(y0*H)))
            else: fit(t,x0*W,y0*H,(x1-x0)*W,(y1-y0)*H)
def image(r,pxm):
    """mask of a front with pxm pixels per metre and the factor that keeps its light although thin lines are drawn wider"""
    w,h=max(3,int(np.ceil(r['w']*pxm))),max(3,int(np.ceil(r['h']*pxm))); s=3
    if not r.get('pat'): return np.full((3,3),255,'u1'),1.
    if r['pat'][0][0]=='field':               # calm lit panel: one or two soft bands of a second colour and a gentle gradient
        rn=np.random.default_rng(int(r['pat'][0][1])); y,x=np.mgrid[0:h,0:w]; y=(y+.5)/h; x=(x+.5)/w; m=.30*(y if rn.random()<.5 else x)
        for _ in range(int(rn.integers(1,3)) if len(r['pat'][0])<3 else r['pat'][0][2]): c,b=rn.uniform(.2,.8),rn.uniform(.07,.16); m=m+.75*np.exp(-(((x if rn.random()<.3 else y)-c)/b)**2)
        return (np.clip(m,0,.9)*255).astype('u1'),1.
    def draw(mn): im=Image.new('L',(w*s,h*s),0); shapes(ImageDraw.Draw(im),r['pat'],w*s,h*s,s*w/r['w'],mn); return im
    a=draw(1.35*s)
    if r.get('soft'): from PIL import ImageFilter; b=np.asarray(a.resize((w,h),Image.BOX)).astype(float); q=np.asarray(Image.fromarray(b.astype('u1')).filter(ImageFilter.GaussianBlur(float(max(1.5,r['soft']*pxm))))).astype(float); return np.maximum(b,np.minimum(q*.5,60)).astype('u1'),1.     # slight glow around thin tubes
    m=np.asarray(a.resize((w,h),Image.BOX)); big=(np.asarray(a)>127).mean(); thin=(np.asarray(draw(1.))>127).mean(); return m,float(np.clip(thin/max(big,1e-6),.12,1))
def load(name,C,O,far=11000.):
    if not os.path.exists(P): return [],[]
    F,L=[],[]
    for r in json.load(open(P))+json.load(open(os.path.join(os.path.dirname(P),'fronts_rule.json'))):   # second file: real light walls whose picture is by rule
        if ('views' in r and name not in r['views']) or name in r.get('not',()): continue
        if not name.startswith('hk_braemar') and r.get('cam')=='hk_braemar_wide':   # brightness was read in one long exposure: elsewhere crowns are white by their own floodlight, and lit roof panels stay a calm field
            if r['id'] in('ifc1 crown','ifc2 crown'): continue
            if not r.get('free') and r.get('pat') and r['pat'][0][0]=='field' and max(r['be'])>.085: f_=max(r['be']); g_=max(r['fe']); r=dict(r,be=[v*.085/f_ for v in r['be']],fe=[v*min(1,.12/max(g_,1e-6)) for v in r['fe']])
        if 'lamps' in r: L.append(r); continue
        d=np.array(r['c'],float)-[C[0]+O[0],C[1]+O[1],0]
        if np.hypot(d[0],d[1])>far or (not r.get('flat') and d[0]*r['n'][0]+d[1]*r['n'][1]>0): continue        # behind the wall
        F.append((float(np.hypot(d[0],d[1])),r))
    return sorted(F,key=lambda q: q[0]),L
