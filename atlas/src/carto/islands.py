"""Names of islands, bays and channels mapped as areas, which the point extract lacks -> data/derived/carto_isl.parquet (same columns as carto_pts).
Needs osmium-tool."""
import json, os, re, subprocess, sys, tempfile, unicodedata, numpy as np, pyarrow as pa, pyarrow.parquet as pq
from shapely.geometry import shape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gather import ll2xy, region
A = os.path.dirname(os.path.abspath(__file__))+'/../../'; D = A+'data/derived/'
# position by hand: names whose area has its middle under another name, or that the extract does not hold as a feature
BY_HAND = {'伶仃洋': ('bay', 'Lingdingyang', 113.71, 22.47, 92), '珠江口': ('bay', 'Pearl River Estuary', 113.80, 22.04, 92), '南海': ('bay', 'South China Sea', 114.52, 22.06, 95), '深圳湾': ('bay', 'Shenzhen Bay', 113.975, 22.50, 80), '后海灣': ('bay', 'Deep Bay', 113.915, 22.452, 74), '西貢半島': ('island', 'Sai Kung Peninsula', 114.36, 22.415, 78)}
def main():
    t0 = pq.read_table(D+'carto_pts.parquet'); have = {(r['zh'], round(r['x']/2e4), round(r['y']/2e4)) for r in t0.to_pylist() if r['kind'] in ('island', 'islet', 'quarter')}
    seas = {r['zh'] for r in t0.to_pylist() if r['kind'] in ('bay', 'strait')}
    near = lambda z, x, y: any((z, round(x/2e4)+i, round(y/2e4)+j) in have for i in (-1, 0, 1) for j in (-1, 0, 1))
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['osmium', 'tags-filter', A+'data/raw/osm/prd.osm.pbf', 'wr/place=island,archipelago', 'wr/natural=bay,strait', '-o', d+'/a.osm.pbf'], check=True); subprocess.run(['osmium', 'export', d+'/a.osm.pbf', '-o', d+'/a.geojson', '--geometry-types=polygon'], check=True)
        T = json.load(open(d+'/a.geojson'))['features']; G = [f for f in T if f['properties'].get('place') in ('island', 'archipelago')]; W = [f for f in T if f['properties'].get('natural') in ('bay', 'strait') and f['properties'].get('name')]
    G = [(shape(f['geometry']), f['properties']) for f in G]; G = sorted([(g.area*1.14e4, g, p) for g, p in G], key=lambda q: q[0]); O = []; used = set()
    for a, g, p in G:
        z = p.get('name') or p.get('name:zh') or ''; z = '' if re.search('[\u3400-\u9fff][A-Za-z0-9]', z) else ''.join(re.findall('[\u3400-\u9fff]', z)); e = p.get('name:en')
        if a < .5 or not z or len(z) > 6 or z in used: continue
        q = g.representative_point(); ll = (round(q.x, 4), round(q.y, 4))
        if any(math_near(ll, v) for v in used if isinstance(v, tuple)): continue      # a group whose largest member is named
        x, y = (float(v[0]) for v in ll2xy([q.x], [q.y])); used |= {z, ll}
        if near(z, x, y): continue
        r = bool(region(np.array([x]), np.array([y]))[0]); e = None if not e or ';' in e or re.search('[\u3400-\u9fff]', e) else e if r else ''.join(c for c in unicodedata.normalize('NFD', e) if not unicodedata.combining(c))
        O.append(dict(kind='island', zh=z, en=e, x=x, y=y, rank=88. if a > 60 else 78. if a > 15 else 72. if a > 4 else 64. if a > 1.5 else 60., h=float('nan'), dz=float('nan'), reg=r, r=float(np.sqrt(a/np.pi)*1e3), src='place=island', ai=-1))
    def add(kind, z, e, x, y, rank, a, src): O.append(dict(kind=kind, zh=z, en=e, x=x, y=y, rank=float(rank), h=float('nan'), dz=float('nan'), reg=bool(region(np.array([x]), np.array([y]))[0]), r=float(np.sqrt(a/np.pi)*1e3), src=src, ai=-1))
    for a, g, p in sorted([(shape(f['geometry']).area*1.14e4, shape(f['geometry']), f['properties']) for f in W], key=lambda q: -q[0]):
        n = p['name']; z = re.findall('[\u3400-\u9fff]+', n) or re.findall('[\u3400-\u9fff]+', p.get('name:zh') or ''); m = re.search("[A-Z][A-Za-z' ]+$", n); e = p.get('name:en') or (m and m[0])
        if a < 1 or not z or z[-1] in seas or z[0] in seas or z[-1] in BY_HAND: continue
        seas |= {z[0], z[-1]}; q = g.representative_point(); x, y = (float(v[0]) for v in ll2xy([q.x], [q.y])); add(p['natural'], z[-1], e, x, y, 88 if a > 300 else 80 if a > 60 else 74 if a > 15 else 68 if a > 4 else 58, a, 'natural=bay')
    for z, (kind, e, lon, lat, rank) in BY_HAND.items():
        x, y = (float(v[0]) for v in ll2xy([lon], [lat])); add(kind, z, e, x, y, rank, 1., 'hand')
    pq.write_table(pa.Table.from_pylist(O).select(t0.column_names).cast(t0.schema), D+'carto_isl.parquet'); print(len(O), [(o['zh'], o['en'], o['rank'], int(o['reg'])) for o in O[::-1]])
def math_near(a, b): return abs(a[0]-b[0]) < .003 and abs(a[1]-b[1]) < .003
if __name__ == '__main__': main()
