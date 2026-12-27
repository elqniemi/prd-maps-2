"""Wall, list R: the direction tags of two railways that found no room (XRL at 广州南站, XSH at 深圳北站) stand at the station's name or beside the tag of the railway that leaves the same way.
lasttags.py ; then sheet.py place wall X"""
import sys,json,math,os; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),'/home/user/prd-atlas/src/common']
import numpy as np, place as M
D='/home/user/prd-atlas/data/tmp_carto/sheets/wall/R/'; s=M.Placer(json.load(open(D+'product.json'))); s.sc=1; s.network(); L=[json.loads(l) for l in open(D+'labels.jsonl')]
H=3.2*s.tx; fs=H*.74; pad=H*.26; aw=H*.62
for i,li in (('s16','XRL'),('s591','XSH')):
    [s.mark(o['b'],.2) for o in L if o['k'] not in ('leader','area')]
    a=next(a for a in s.arrows if a['station']==i and a['line']==li); d=np.array(a['to'],float); d/=np.hypot(*d); nd=np.array([-d[1],d[0]]); l=s.lines[li]; c=M.full(l['colour']); bt=(l['badge'] or M.clean.BADGE.get(li,'') or l['zh'].split(' ')[0]).partition('|')[0]; W=M.width(bt,fs,0,'B')+2*pad+aw+pad*.6
    if any(o['k']=='tag' and o['id']==i and any(q[0]=='t' and q[6]==bt for q in o['p']) for o in L): print(i,bt,'is there'); continue
    p=next(o['b'] for o in L if o['k']=='station' and o['id']==i); best=None
    for x0 in (p[0],p[2]-W,p[0]+1,p[0]-3,p[0]+4):
        for y0 in (p[3]+.5,p[1]-H-.5):
            b=(x0,y0,x0+W,y0+H); dn=y0>p[1]; t=s.test((b[0],b[1]+(.45 if dn else 0),b[2],b[3]-(0 if dn else .45)),.1); print(i,li,bt,[round(v,1) for v in b],t)
            if not t[0] and not t[3] and best is None: best=b
    if best is None:                               # right beside the chip of the railway that leaves the same way, as one block
        n=next(o['b'] for o in L if o['k']=='tag' and o['id']==i and any(q[0]=='t' and q[6]=='广深港高铁' for q in o['p'])); b=(n[2]+.3,n[1],n[2]+.3+W,n[1]+H); near=[o['k'] for o in L if o['k']!='area' and o['b'][0]<b[2]+.2 and o['b'][2]>b[0]+.2 and o['b'][1]<b[3]+.2 and o['b'][3]>b[1]-.2 and (o['m']&M.R)]; print('beside',b,near,s.test(b,0)[3]); assert not near and not s.test(b,0)[3]; best=b
    b=best; assert b; m=np.array([b[2]-pad*.8-aw/2,(b[1]+b[3])/2]); q=aw*.55
    pr=[['r',round(b[0],2),round(b[1],2),W,H,H*.16,c,None,0,None],['t',b[0]+pad,b[1]+H/2+fs*.362,fs,'B',0,bt,M.on(c),0,None],['p',M.on(c),None,0,[(m+d*x*q+nd*y*aw*.5).tolist() for x,y in ((1,0),(-.8,.9),(-.35,0),(-.8,-.9))]]]
    k=max(n for n,o in enumerate(L) if o['k']=='tag')+1; L.insert(k,dict(k='tag',m=M.R,pl=0,id=i,r=30,b=[round(v,2) for v in b],p=pr)); print('SET',i,li,bt,L[k]['b'])
open(D+'labels.jsonl.t','w').writelines(json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n' for o in L); os.replace(D+'labels.jsonl.t',D+'labels.jsonl')
