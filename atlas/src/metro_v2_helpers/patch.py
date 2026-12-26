import json
D=__import__('os').environ['V2_WORK']+'/data/'
n=json.load(open(D+'net.json')); N=n['nodes']; ix=lambda z,p:next(i for i in p['nodes'] if N[i]['zh']==z)
for p in n['paths']:
    if p['line']=='GZ12':
        q=p['nodes']; a,b,c=(ix(z,p) for z in('建设六马路','麓湖','烈士陵园')); k=min(q.index(a),q.index(c),q.index(b)); rest=[x for x in q if x not in(a,b,c)]
        prev=N[q[k-1]]['zh']; new=[c,a,b] if prev=='东湖' else [b,a,c]; p['nodes']=rest[:k]+new+rest[k:]; print([N[i]['zh'] for i in p['nodes']])
EN={'官湖':'Guanhu','承景街':'Shing King Street','啟德郵輪碼頭':'Kai Tak Cruise Terminal','珠海长隆':'Zhuhai Chimelong','珠海机场':'Zhuhai Airport','左炮台东':'Zuopaotai East'}
for a in N:
    if a['zh'] in EN: a['en']=EN[a['zh']]
    a['alt']=[t for t in a['alt']]
json.dump(n,open(D+'net.json','w'),ensure_ascii=False)
