"""links_page.py: writes out/final/downloads.html, one page with every link, from the list of stored files (store.py) and the link list. Every link is tested first.
The page holds the links with their passwords: for the owner only, never into git or a package."""
import re,html,subprocess,datetime as D,store
from concurrent.futures import ThreadPoolExecutor as T
L={}
for l in open(store.LINKS):
    p=l.rstrip('\n').split('\t')
    if len(p)>=5: L[p[1]]=p[-1]
O=[]
for o in store.ls():
    if not o['key'].startswith(('park_','prd_handover_')): O.append((o['key'],o['size'],D.datetime.fromisoformat(o['uploaded'].replace('Z','+00:00'))))
def ok(o):
    r=subprocess.run(['curl','-sSI','--retry','3','-o','/dev/null','-w','%{http_code} %header{content-length}',L.get(o[0],'')],capture_output=True,text=True).stdout.split()
    return o[0],r==['200',str(o[1])],r
with T(12) as t: R=list(t.map(ok,O))
bad=[r for r in R if not r[1]]; print('files',len(O),'bad',bad[:9])
if bad: raise SystemExit(1)
def size(b): return f'{b/1e9:.1f} GB' if b>=1e9 else f'{b/1e6:.0f} MB'
ED=[('L','Line ribbons'),('R','Cut-aways and station names'),('Rn','Cut-aways, no names'),('R0','No cut-aways, fewer names')]
ST=[('L','Line ribbons'),('R','Cut-aways and station names'),('R0','No cut-aways, fewer names')]
I={n:(b,d) for n,b,d in O}; used=set()
def a(n,t=None):
    if n not in I: return '–'
    used.add(n); return f'<a href="{html.escape(L[n])}">{t or "PDF"}</a> <small>{size(I[n][0])}</small>'
def table(head,rows): return '<table><tr>'+''.join(f'<th>{h}</th>' for h in head)+'</tr>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)+'</table>'
def name(s,e,pl,dn,suf): return f"{s}_{'R' if e=='Rn' else e}{'_planned' if pl else ''}_{dn}{'_nolabels' if e=='Rn' else ''}{suf}.pdf"
B=[]
B.append('<h2>Wall map, 1:20,000</h2><p>105 A0 sheets in five sections, from west to east. Each section has a northern file (9 sheets) and a southern file (12 sheets).</p>')
B.append('<h3>The whole wall as one picture, 8000 px wide, with planned lines</h3>'+table(['Edition','Day','Night'],[[en]+[a(name('wall',e,1,dn,'_8000').replace('.pdf','.jpg'),'JPG') for dn in('day','night')] for e,en in ED]))
for k,t in ((1,'Far west: Zhaoqing, Sihui, Gaoming, Kaiping, Enping'),(2,'Qingyuan, Guangzhou, Foshan, Jiangmen'),(3,'Conghua, Zengcheng, Nansha, Zhongshan, Zhuhai, Macau'),(4,'Dongguan, Shenzhen, Hong Kong'),(5,'Huizhou, Daya Bay, Dapeng, Sai Kung')):
    rows=[]
    for pl in (1,0):
        for e,en in (ED if pl else ST):
            rows.append([('With planned lines' if pl else 'Without planned lines'),en]+[a(name('wall',e,pl,dn,f'_section{k}_panels_{h}of2')) for dn in('day','night') for h in(1,2)])
    B.append(f'<h3>{k}. {t}</h3>'+table(['','Edition','Day, north','Day, south','Night, north','Night, south'],rows))
B.append('<h2>City maps, 1:5,000</h2>')
for s,t in (('hk-harbour','Hong Kong harbour'),('hk-shatin','Sha Tin'),('hk-tuenmun','Tuen Mun'),('shenzhen-xl','Shenzhen'),('guangzhou','Guangzhou'),('foshan','Foshan'),('dongguan','Dongguan'),('macau','Macau')):
    if not any(n.startswith(s+'_') for n in I): continue
    P=any(n.startswith(s+'_') and n.endswith('_8000.jpg') for n in I)
    pic=lambda e,dn: [a(name(s,e,1,dn,'_8000').replace('.pdf','.jpg'),'JPG')] if P else []
    B.append(f'<h3>{t}</h3>'+table(['Edition','Day, one sheet','Day, A0 sheets']+['Day, picture']*P+['Night, one sheet','Night, A0 sheets']+['Night, picture']*P,[[en]+[a(name(s,e,1,'day',x)) for x in('','_panels')]+pic(e,'day')+[a(name(s,e,1,'night',x)) for x in('','_panels')]+pic(e,'night') for e,en in ED]))
rows=[]
for pl in(1,0):
    for e,en in (ED if pl else ST[:2]): rows.append([('With planned lines' if pl else 'Without planned lines'),en]+[a(name('overview',e,pl,dn,suf)) for dn,suf in(('day',''),('day','_4xA0'),('night',''),('night','_panels'))])
B.append('<h2>Overview of the whole region, 1:110,000</h2>'+table(['','Edition','Day','Day, four A0','Night','Night, four A0'],rows))
B.append('<h2>Metro map</h2><ul>'+''.join(f'<li>{t}: {a(n)}</li>' for n,t in (('prd-rail-map-with-planned-A0.pdf','With planned lines, day'),('prd-rail-map-with-planned-night-A0.pdf','With planned lines, night'),('prd-rail-map-open-and-construction-A0.pdf','Open and under construction, day'),('prd-rail-map-open-and-construction-night-A0.pdf','Open and under construction, night')))+'</ul>')
B.append('<h2>Station maps and assets</h2><ul>'+''.join(f'<li>{t}: {a(n,"ZIP")}</li>' for n,t in (('prd_station_plates_hong_kong.zip','3D station maps, Hong Kong'),('prd_station_plates_mainland.zip','3D station maps, mainland'),('prd_atlas_assets.zip','Data and models needed to rebuild everything')))+'</ul>')
V={'hk_braemar_hill':'Braemar Hill','hk_braemar_wide':'Braemar Hill, wide','hk_causeway_bay':'Causeway Bay','hk_che_kung_viaduct':'Che Kung viaduct, Sha Tin','hk_kwun_tong_b':'Kwun Tong','hk_mongkok':'Mong Kok','hk_north_point':'North Point','hk_peak_front':'The Peak','hk_sha_tin':'Sha Tin','hk_tsing_ma':'Tsing Ma Bridge','hk_tst_promenade':'Tsim Sha Tsui promenade','hk_west_kowloon':'West Kowloon','gz_canton_tower':'Canton Tower','gz_haixinsha':'Haixinsha','mo_peninsula':'Macau peninsula','mo_cotai':'Cotai, Macau','sz_futian_aerial':'Futian from the air','sz_houhai':'Houhai','sz_luohu':'Luohu','sz_st_regis':'St. Regis, 87th floor'}
rows=[]
for k,t in V.items():
    c=[]
    for w in ('day','dusk','night'):
        c.append(' '.join(a(n,n[-3:].upper()) for n in sorted(I) if re.fullmatch(k+'(_night)?_'+w+r'\.(png|jpg)',n)) or '–')
    rows.append([t]+c)
B.append('<h2>Pictures</h2>'+table(['View','Day','Dusk','Night'],rows))
left=sorted(set(I)-used); print('not on the page',left)
if left: raise SystemExit(2)
first=min(d for _,_,d in O)+D.timedelta(days=7)
css='''body{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1b1f24;background:#fff}h1{font-size:1.7rem}h2{font-size:1.3rem;margin-top:2.5rem;border-bottom:1px solid #d5d9de;padding-bottom:.3rem}h3{font-size:1.05rem;margin-top:1.6rem}table{border-collapse:collapse;width:100%;font-size:.92rem;display:block;overflow-x:auto}th,td{text-align:left;padding:.35rem .9rem .35rem 0;border-bottom:1px solid #eceff2;white-space:nowrap}th{font-weight:600}small{color:#5b6570}a{color:#0b57a4}@media(prefers-color-scheme:dark){body{background:#14171a;color:#e4e7ea}h2{border-color:#363c43}th,td{border-color:#262b30}small{color:#9aa4ae}a{color:#7db8f0}}'''
open(store.A+'/out/final/downloads.html','w').write(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pearl River Delta: downloads</title><style>{css}</style><h1>Pearl River Delta: downloads</h1><p>{len(O)} files, {sum(b for _,b,_ in O)/1e9:.0f} GB. Each file is deleted 7 days after its upload, the first ones on {first:%-d %B} at {first:%H:%M} UTC. Anyone with a link can open that file.</p>'+''.join(B)+'</html>')
print('written',first)
