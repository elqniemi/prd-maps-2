import json,sys,math
KX=111.320*math.cos(math.radians(22.85))
L=json.load(open('../data/lay.json'));N=L['net']['nodes']
use={}
for p in L['net']['paths']:
    for i in p['nodes']: use.setdefault(i,set()).add(p['line']+('' if p['status']=='O' else '/'+p['status']))
def ll(i): return round(113.55+N[i]['x']/KX,4),round(22.85+N[i]['y']/110.57,4)
if __name__=='__main__':
    print(N[0])
    for w in sys.argv[1:]:
        for i,n in enumerate(N):
            if i<1513 and n['zh'].startswith(w): print(i,n['zh'],n['en'],ll(i),[round(v) for v in L['P'][i]],sorted(use.get(i,[])),n.get('src'))
