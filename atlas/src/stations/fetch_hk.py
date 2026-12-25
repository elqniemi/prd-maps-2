"""Polite sequential download of the LandsD 3D Indoor MTR Station Map (WFS) → data/raw/stations/<layer>/<venue_id>.json"""
import json, os, time, urllib.parse, urllib.request
A = "/home/user/prd-atlas"; R = A+"/data/raw/stations"; B = "https://mapapi.hkmapservice.gov.hk/ogc/wfs/indoor/"
LAY = ['mtr_level_polygon','mtr_unit_polygon','mtr_opening_line','mtr_amenity_point','mtr_occupant_point']
def get(layer, venue=None, start=0):
    q = dict(service='WFS', version='1.1.0', request='GetFeature', outputFormat='application/json')
    if venue: q['cql_filter'] = f"venue_id='{venue}'"
    if start: q['startIndex'] = start
    for k in range(4):
        try:
            with urllib.request.urlopen(B+layer+'?'+urllib.parse.urlencode(q), timeout=90) as r: return json.load(r)
        except Exception as e: print('retry', layer, venue, e, flush=True); time.sleep(4*(k+1))
    raise SystemExit('failed '+layer)
if __name__ == '__main__':
    os.makedirs(R, exist_ok=True); p = R+'/mtr_venue_polygon.json'
    if not os.path.exists(p): json.dump(get('mtr_venue_polygon'), open(p, 'w'), ensure_ascii=False)
    V = [f['properties']['venue_id'] for f in json.load(open(p))['features']]; print(len(V), 'venues', flush=True)
    for l in LAY:
        os.makedirs(R+'/'+l, exist_ok=True); n = 0
        for v in V:
            f = f'{R}/{l}/{v}.json'
            if not os.path.exists(f):
                d = get(l, v)
                while len(d['features']) >= 5000 and len(d['features']) % 5000 == 0:
                    m = get(l, v, len(d['features']))['features']
                    if not m: break
                    d['features'] += m
                t = d.get('totalFeatures', d.get('numberMatched'))
                if isinstance(t, int) and t != len(d['features']): print('COUNT', l, v, t, len(d['features']), flush=True)
                json.dump(d, open(f+'.t', 'w'), ensure_ascii=False); os.replace(f+'.t', f); time.sleep(.25)
            n += 1
        print(l, n, flush=True)
