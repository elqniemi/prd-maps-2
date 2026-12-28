import re,collections,sys
T='/home/user/prd-atlas/data/tmp_renderer/'; suf='_old'
for k in sys.argv[1:]:
    S=collections.defaultdict(collections.Counter)
    for l in open(T+f'hs_{k}{suf}.log'):
        m=re.match(r'HOLE (\S+) (.*?) \[(.*)\]',l)
        if m:
            q=m[2].split()
            for a,b in zip(q[::2],q[1::2]): S[m[1]][a]+=int(b)
    print('==',k,len(S),'stations')
    for s,c in sorted(S.items(),key=lambda t:-t[1]['railhall']/t[1]['seen']):
        t=sum(c.values())-c['seen']; r=c['railhall']+c['railpit']+c['railfront']
        if c['road']/c['seen']>0.05 or r: print(f"  {s} seen {c['seen']} rail {r} ({100*r/c['seen']:.1f}%) road {c['road']} ({100*c['road']/c['seen']:.1f}%)",{a:b for a,b in c.items() if b and a!='seen'})
