"""independent comparison: delivered v1 layout against the final network.json"""
import json,re,sys
from collections import defaultdict
from pypinyin import lazy_pinyin
V='/home/user/metro-map/v1/lay.json'; D='/home/user/metro-map/v2/network.json'
src=open('/home/user/metro-map/src/render.py').read(); g={'re':re,'lazy_pinyin':lazy_pinyin}
exec(src[src.index("SPC={"):src.index("chg=[]")],g)
sys.path.insert(0,'/home/user/metro-map/src'); import importlib.util
sp=importlib.util.spec_from_file_location('netold','/home/user/metro-map/src/net.py'); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); L0=m.L
a=json.load(open(V))['net']; N=a['nodes']; R=a['real']; b=json.load(open(D)); S=b['stations']; ST={'O':'open','U':'construction','P':'planned'}
def en0(i): z,e=N[i]['zh'],N[i]['en']; return g['norm'](z,e) if z and e else e
o0=defaultdict(list)
for p in a['paths']: o0[p['line']].append((ST[p['status']],[i for i in p['nodes'] if i<R and N[i]['src']!='exit']))
o1={l['id']:l for l in b['lines']}
print('== lines added:',[k for k in o1 if k not in o0]); print('== lines removed:',[k for k in o0 if k not in o1])
for k in o1:
    l=o1[k]; v=L0.get(k)
    if v:
        for t,x,y in(('badge',v['badge'],l['badge']),('zh',v['zh'],l['zh']),('en',v['en'],l['en']),('colour',v['col'],l['colour'])):
            if x!=y: print('attr',k,t,x,'->',y)
    if k not in o0: continue
    s0={(st,'-'.join(N[i]['zh'] for i in q)) for st,q in o0[k]}; s1={(s['status'],'-'.join(x['zh'] for x in s['stations'])) for s in l['sections']}
    r0={x for st,q in o0[k] for x in [N[i]['zh'] for i in q]}; r1={x['zh'] for s in l['sections'] for x in s['stations']}
    f=lambda q:min(q,'-'.join(q.split('-')[::-1]))
    s0={(st,f(q)) for st,q in s0}; s1={(st,f(q)) for st,q in s1}
    if s0!=s1:
        print('LINE',k,'| added',sorted(r1-r0),'| removed',sorted(r0-r1),'| order/status' if r0==r1 else '')
        if r0==r1 or len(sys.argv)>1:
            for x in sorted(s0-s1): print('    was',x)
            for x in sorted(s1-s0): print('    now',x)
    c=[x['zh'] for s in l['sections'] for x in s['stations'] if x.get('in_service') is False]
    if c: print('CLOSED',k,sorted(set(c)))
print('== names')
for i in range(R):
    t=S.get(f's{i}')
    if t and (t['zh']!=N[i]['zh'] or t['en']!=en0(i)): print(' ',i,N[i]['zh'],en0(i),'->',t['zh'],t['en'])
KX,KY=111.320*__import__('math').cos(__import__('math').radians(22.85)),110.76
print('== moved on the ground > 0.4 km')
for i in range(R):
    t=S.get(f's{i}')
    if t:
        d=((( t['lon']-113.55)*KX-N[i]['x'])**2+((t['lat']-22.85)*KY-N[i]['y'])**2)**.5
        if d>.4: print(' ',i,t['zh'],round(d,1),'km',t['position'])
l0={tuple(sorted(e)) for e in a['links']}; l1={tuple(sorted(int(x[1:]) for x in e)) for e in b['walking_links']}
nm=lambda e:tuple((S.get(f's{i}') or N[i])['zh'] for i in e)
print('== links added',[nm(e) for e in l1-l0],'removed',[nm(e) for e in l0-l1])
