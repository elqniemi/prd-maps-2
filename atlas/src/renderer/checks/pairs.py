"""pairs.py RULE.txt OLD NEW OUTPREFIX   for each tile that changed: the changed box, old above new, contrast raised"""
import sys; from PIL import Image
L=[(l.split()[0],eval(l[l.index('('):l.index(')')+1])) for l in open(sys.argv[1]) if '(' in l]; O,N,P=sys.argv[2:5]; C,Z=9,218; K=C*2
f=lambda im:im.point([max(0,min(255,int((v-m)*2+m))) for m in(140,170,175) for v in range(256)])
for s in range(0,len(L),K):
    W=Image.new('RGB',(C*(Z+4),4*(Z+4)),(255,255,255))
    for i,(t,(x0,y0,x1,y1)) in enumerate(L[s:s+K]):
        w=min(2048,max(300,x1-x0+60,y1-y0+60)); x=min(max((x0+x1-w)//2,0),2048-w); y=min(max((y0+y1-w)//2,0),2048-w)
        for j,d in enumerate((O,N)): W.paste(f(Image.open(f'{d}/base_{t}.jpg').convert('RGB').crop((x,y,x+w,y+w)).resize((Z,Z),1)),(i%C*(Z+4),(i//C*2+j)*(Z+4)))
    W.save(f'{P}{s//K}.png'); print(s//K,*[t for t,_ in L[s:s+K]])
