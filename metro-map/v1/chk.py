import sys,json; sys.path.insert(0,sys.argv[1]); from future import FUT
names={}
for r in json.load(open('stn.json')):
    if r[3] in('abandoned','disused'): continue
    n=r[4]['name'].replace('(暂定)','').replace('（预留）','')
    for k in {n,n.split(' ')[0],n.rstrip('站') if len(n)>2 else n,n+'站'}: names.setdefault(k,[]).append((round(r[1],4),round(r[2],4),r[3],r[4].get('name:en')))
tot=miss=0
for l,s,t in FUT:
    m=[]
    # tokenise: english part may include spaces
    toks=[];cur=''
    for w in t.split(' '):
        if any('\u4e00'<=c<='\u9fff' for c in w): toks.append(w)
        else: toks[-1]+=' '+w
    for k in toks:
        n=k.split('|')[0]; tot+=1
        if n not in names: m.append(n); miss+=1
    print(l,s,len(toks),'missing:',' '.join(m))
print(tot,miss)
