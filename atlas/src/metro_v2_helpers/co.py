import json,sys
from geo import *
l=json.load(open('../data/lay.json'));N=l['net']['nodes'];P=l['P']
for t in sys.argv[1:]:
    print(' '.join(f"{i}{N[int(i)]['zh']}({LON0+N[int(i)]['x']/KX:.4f},{LAT0+N[int(i)]['y']/KY:.4f}|{P[int(i)][0]:.0f},{P[int(i)][1]:.0f}|{N[int(i)]['src'][:9]})" for i in t.split(',')))
