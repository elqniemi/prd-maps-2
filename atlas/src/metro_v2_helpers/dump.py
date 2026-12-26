import json,sys
from net import L
D=sys.argv[1]
n=json.load(open(D))['net'];N=n['nodes']
for p in n['paths']:
    l=L[p['line']]; print(f"## {p['line']} {p['status']} [{l['badge']}] {l['zh']} | {l['en']} {l['col']} n={len(p['nodes'])} {p.get('exit','')}"); print(' · '.join(f"{N[i]['zh']}{'('+'/'.join(a[0] for a in N[i]['alt'])+')' if N[i]['alt'] else ''} {N[i]['en']}" for i in p['nodes']))
print('LINKS',[(N[a]['zh'],N[b]['zh']) for a,b in n['links']]); print(n.keys(),n['real'],len(N))
