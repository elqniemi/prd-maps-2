import json,sys
d=json.load(open('rels.json')); nm=d['nm']; R={r[0]:r for r in d['rel']}
for i in map(int,sys.argv[1:]):
    r=R[i]; s=[nm.get(ty+str(k),['?'])[0] for ty,k,ro in r[2] if ro.startswith('stop')]
    print(i,r[1].get('name'),':',' '.join(str(x) for x in s))
