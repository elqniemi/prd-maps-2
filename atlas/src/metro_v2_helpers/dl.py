import json,sys
l=json.load(open('../data/lay.json'));N=l['net']['nodes'];P=l['P']
for i,p in enumerate(l['net']['paths']):
    if p['line'] in sys.argv[1:]: print(i,p['line'],p['status'],' '.join(f"{j}{N[j]['zh'] if j<l['net']['real'] else '-'}({P[j][0]:.1f},{P[j][1]:.1f})" for j in l['net']['full'][i]))
