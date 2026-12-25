import numpy as np
def panels(PAN,L,n,nl,text,stroke,badge,rpath,f,LB,K):
    INK,FEN,FZH=K['INK'],K['FEN'],K['FZH']; o=[]; A=o.append; GREY='#5C6770'
    def card(b,c=5):
        x0,y0,x1,y1=b
        A(f'<path d="M{x0+c} {y0}H{x1-c}L{x1} {y0+c}V{y1-c}L{x1-c} {y1}H{x0+c}L{x0} {y1-c}V{y0+c}Z" fill="@card" fill-opacity=".96" stroke="{INK}" stroke-width=".5"/>')
    st={}
    for p in n['paths']: st.setdefault(p['line'],set()).add('OUP'.index(p['status']))
    W={'metro':2.5,'lrt':1.7,'apm':1.7,'tram':1.25,'ic':1.9,'hsr':1.5}
    # ---- title
    x0,y0,x1,y1=PAN['title']; card(PAN['title'],7)
    cols=['#C5003E','#FAC525','#00AB39','#00A2E1','#9950B2','#F7943E']
    A('<g fill="none" stroke-linejoin="round" stroke-linecap="round">')
    for i,c in enumerate(cols):
        q=[(x0+11,y0+13+i*3.1),(x1-41-i*1.284+0,y0+13+i*3.1),(x1-14-i*3.1-0,y0+13+i*3.1+27-i*1.816),(x1-14-i*3.1,y1-11)]
        A(f'<path d="{rpath(q,9-i*.9+3)}" stroke="{c}" stroke-width="2.5"/>')
        A(f'<circle cx="{f(x0+11)}" cy="{f(y0+13+i*3.1)}" r=".8" fill="@dot"/><circle cx="{f(x1-14-i*3.1)}" cy="{f(y1-11)}" r=".8" fill="@dot"/>')
    A('</g>')
    A(text(x0+9.5,y0+55.5,'珠江三角洲',25.6,FZH,900,INK,extra='letter-spacing=".6"'))
    A(text(x0+10,y0+72,'轨道交通全图',14.2,FZH,700,INK,extra='letter-spacing="1.1"'))
    A(text(x0+10.4,y0+84.4,'PEARL RIVER DELTA',10.6,FEN,700,INK,extra='letter-spacing=".95"'))
    A(text(x0+10.6,y0+91.4,'Rail transit map: metro, tram, intercity and high-speed rail',4.55,FEN,500,GREY,extra='letter-spacing=".05"'))
    A(text(x0+10.6,y0+98,f'{len(L)} 条线路及支线 lines and branches · {K["nst"]:,} 座车站 stations · {"含在建" if K["OPEN"] else "含在建与规划"} · 2026-12-25',3.35,FZH,500,GREY))
    # ---- index
    x0,y0,x1,y1=PAN['index']; card(PAN['index'],5)
    A(text(x0+8,y0+10.2,'线路索引',5.6,FZH,900,INK)+text(x0+33,y0+10.2,'LINE INDEX',5.2,FEN,700,INK,extra='letter-spacing=".5"'))
    xx=x1-8
    G=dict(GZ=('广州','Guangzhou'),FS=('佛山','Foshan'),DG=('东莞','Dongguan'),SZ=('深圳','Shenzhen'),HK=('香港','Hong Kong'),MO=('澳門','Macao'),IC=('城际铁路','Intercity'),HSR=('高速铁路','High-speed'),ZH=('其他城市','Other cities'))
    by={}
    for l,v in L.items(): by.setdefault('ZH' if v['sys'] in('HZ','QY') else v['sys'],[]).append(l)
    seq=[]
    for g in('GZ','FS','DG','SZ','HK','MO','ZH','IC','HSR'): seq.append(('h',g)); seq+=[('l',l) for l in by[g]]
    HH,RH=6.4,4.92; ncol=8; cw=(x1-x0-14)/ncol; top=y0+15.5; bot=y1-4; col=0; y=top; cur=None
    for i,(t,v) in enumerate(seq):
        need=HH+2*RH if t=='h' else RH
        if y+need>bot+.01:
            col+=1; y=top
            if t=='l':
                A(text(x0+8+col*cw,y+4.1,G[cur][0],3.3,FZH,700,GREY)+text(x0+8+col*cw+LB.width(G[cur][0],'zhB')*3.3+1.4,y+4.1,G[cur][1]+' (cont.)',2.8,FEN,600,GREY)); y+=HH
        X=x0+8+col*cw
        if t=='h':
            cur=v
            if y>top: y+=1.2
            A(text(X,y+4.1,G[v][0],3.5,FZH,900,INK)+text(X+LB.width(G[v][0],'zhB')*3.5+1.4,y+4.1,G[v][1],3.0,FEN,700,INK)+f'<path d="M{f(X)} {f(y+5.3)}h{f(cw-5)}" stroke="{INK}" stroke-width=".25"/>'); y+=HH; continue
        d=L[v]; s=sorted(st.get(v,{0})); ym=y+RH/2; w=min(W[d['cls']],2.0); tx=X+9.4
        if d['badge']:
            bw,b=badge(0,0,v,2.75); A(f'<g transform="translate({f(X+bw/2)} {f(ym)})">{b}</g>'); tx=X+max(bw+1.3,6.2) if bw<9 else X+bw+1.2
        else: tx=X+6.2; A(f'<g fill="none"><path d="M{f(X)} {f(ym)}h4.8" stroke="{d["col"]}" stroke-width="{w}"/></g>')
        zh=d['zh'].replace('（',' (').replace('）',')'); en=d['en']; maxw=cw-(tx-X)-(5.6+4.2*len(s))
        fz=min(2.35,maxw/LB.width(zh,'zh')); fe=min(1.75,maxw/LB.width(en,'BarlowSemiCondensed-Medium'))
        ff="'Noto Sans CJK HK'" if d['sys'] in('HK','MO') else FZH
        A(text(tx,ym-.05,zh,fz,ff,500,INK)+text(tx,ym+1.85,en,fe,FEN,500,GREY))
        sx=X+cw-5; k=len(s); seg=4.2
        A('<g fill="none">'+''.join((stroke(f'M{f(sx-(k-j)*seg)} {f(ym)}h{f(seg-.6)}',d['col'],min(w,1.7),d['cls'],q,False).replace('stroke-linecap="round"','').replace('stroke-dasharray="3 3"','stroke-dasharray="1.2 1.2" stroke-dashoffset=".6"') if q<2 else f'<path d="M{f(sx-(k-j)*seg)} {f(ym)}h{f(seg-.6)}" stroke="{d["col"] if d["cls"]!="hsr" else "#8C979F"}" stroke-width="{f(min(w,1.7)*.72)}" stroke-dasharray=".8 .6"/>') for j,q in enumerate(s))+'</g>')
        y+=RH
    print('index columns',col+1,'of',ncol,'last y',round(y,1),'bot',bot)
    # ---- legend
    x0,y0,x1,y1=PAN['legend']; card(PAN['legend'],5)
    A(text(x0+8,y0+10,'图例',5.6,FZH,900,INK)+text(x0+21,y0+10,'LEGEND',5.2,FEN,700,INK,extra='letter-spacing=".5"'))
    cx=x0+8; yy=y0+17.5
    def hd(x,y,z,e): A(text(x,y,z,2.9,FZH,700,INK)+text(x+LB.width(z,'zhB')*2.9+1.2,y,e,2.6,FEN,700,INK))
    def tx(x,y,z,e): A(text(x,y+.1,z,2.6,FZH,500,INK)+text(x,y+2.5,e,2.05,FEN,500,GREY))
    cols=[('运营','Open'),('在建','Under construction'),('规划','Planned')][:2 if K['OPEN'] else 3]
    lx=[cx+37,cx+58,cx+79][:len(cols)]
    for X,(z,e) in zip(lx,cols): A(text(X+8,yy-1.8,z,2.6,FZH,700,INK,'middle')+text(X+8,yy+.7,e,2.0,FEN,600,GREY,'middle'))
    rows=[('metro','地铁','Metro','#C5003E'),('lrt','轻轨 / 旅客捷运','Light rail / people mover','#96C93C'),('tram','有轨电车 / 中低运量','Tram / medium capacity','#43B02A'),('ic','城际铁路','Intercity railway','#2F6DB5'),('hsr','高速铁路','High-speed railway','#3C4650')]
    for i,(c,z,e,cl) in enumerate(rows):
        y=yy+6.2+i*6.6; tx(cx,y,z,e)
        for s_,X in enumerate(lx):
            if c=='hsr' and False: continue
            A('<g fill="none">'+stroke(f'M{f(X)} {f(y+.6)}h16',cl,W[c],c,s_,False)+'</g>')
    y=yy+6.2+5*6.6+.6
    s0=[]
    X=cx
    def ring(x,y,r,dot=False,x2=None,col=INK):
        x2=x if x2 is None else x2; d=f'M{f(x)} {f(y)}L{f(x2+.001)} {f(y)}'
        A(f'<g fill="none" stroke-linecap="round"><path d="{d}" stroke="{col}" stroke-width="{f(2*r)}"/><path d="{d}" stroke="@hol" stroke-width="{f(2*r-1.15)}"/></g>'+(f'<circle cx="{f((x+x2)/2)}" cy="{f(y)}" r="{f(r*.32)}" fill="{col}"/>' if dot else ''))
    sx=cx+106; hd(sx,yy-.6,'车站','Stations')
    ys=[yy+6.2+i*6.6 for i in range(6)]
    A(f'<path d="M{f(sx)} {f(ys[0]+.6)}h8" stroke="#00629B" stroke-width="2.5"/><circle cx="{f(sx+4)}" cy="{f(ys[0]+.6)}" r=".78" fill="@dot"/>'); tx(sx+11,ys[0],'普通车站','Station')
    ring(sx+4,ys[1]+.6,1.75); tx(sx+11,ys[1],'换乘站','Interchange')
    ring(sx+4,ys[2]+.6,2.05,True); tx(sx+11,ys[2],'铁路枢纽 / 大型换乘站','High-speed or major hub')
    A(f'<path d="M{f(sx+1)} {f(ys[3]+.6)}h6" stroke="{INK}" stroke-width="1.5" stroke-linecap="round"/><path d="M{f(sx+1)} {f(ys[3]+.6)}h6" stroke="@hol" stroke-width=".7" stroke-linecap="round"/>'); tx(sx+11,ys[3],'步行接驳','Walking connection')
    A(f'<circle cx="{f(sx+4)}" cy="{f(ys[4]+.6)}" r="1.1" fill="@dot" stroke="#8C5E3C" stroke-width=".5"/>'); tx(sx+11,ys[4],'未开通或暂停车站（灰色站名）','Station not in service (grey name)')
    # land swatches, one row across the bottom left
    y=yy+6.2+5*6.6+3.4; X=cx
    for c,z,e,w_ in(('#F1D6CB','建成区','Built-up area',0),('#D9E4CE','山林','Hills and woodland',0),('#C9E1EA','水域','Water',0)):
        A(f'<path d="M{f(X+1.2)} {f(y-2)}h5l1.2 1.2v3l-1.2 1.2h-5l-1.2 -1.2v-3Z" fill="{c}" stroke="@cell" stroke-width=".4"/>'); tx(X+9.2,y,z,e); X+=32
    A(f'<path d="M{f(X)} {f(y+.5)}h8" stroke="#B9A79A" stroke-width=".6" stroke-dasharray="2.6 .9 .5 .9"/>'); tx(X+10,y,'城市边界','City boundary'); X+=32
    A(f'<path d="M{f(X-1)} {f(y-2)}h9v5.4h-9Z" fill="#F1D6CB"/><path d="M{f(X-1)} {f(y+2)}l3.4-3.4h2.6l3-.6" stroke="@cell" stroke-width=".7" fill="none"/>'); tx(X+10,y,'街道 / 镇界线与名称','Subdistrict and town cells')
    # attribution
    A(text(cx,y1-4.2,'© OpenStreetMap contributors (ODbL) · Overture Maps Foundation',2.2,FEN,500,GREY))
    # compass
    X,Y=x1-13,y0+15
    A(f'<path d="M{f(X)} {f(Y-6.5)}L{f(X+2.6)} {f(Y+3.6)}L{f(X)} {f(Y+1.8)}L{f(X-2.6)} {f(Y+3.6)}Z" fill="{INK}"/>'+text(X,Y+7.8,'N',3.6,FEN,700,INK,'middle'))
    return ''.join(o)
