"""python3 manifest.py wall wall_far overview : manifest.json of the tile folders of a grid where it is missing (parked archives do not contain it), from products/tiles.json.
Only what this module reads: view, scale, tile size, range. A manifest that exists stays as it is."""
import json, os, sys
A = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))+'/'
def write(g):
    G = json.load(open(A+'src/carto/products/tiles.json')); q = G['grids'][g]; R = q['runs']; L = json.load(open(A+'src/carto/products/layers.json'))[g]
    for k in ('base', 'cut'):
        d = A+L[k] if k in L else ''
        if not d or not os.path.isdir(d) or os.path.exists(d+'/manifest.json'): continue
        m = dict(aux_div=4, camera=dict(S=float(q['S']), heading=12., phi=55., u0=-157286.4, v0=104857.6, ve=1., ve_b=1.), m_per_px=q['m_per_px'], tile=G['tile_px'], dpi=25.4*q['S']/q['m_per_px'], cols=[min(r[1] for r in R), max(r[2] for r in R)],
                 rows=[min(r[0] for r in R), max(r[0] for r in R)], name=k+'_{col}_{row}.jpg, _z.png; (u0,v0) = top-left of col 0,row 0', z='value*0.1-1000, 0 empty')
        json.dump(m, open(d+'/manifest.json', 'w'), indent=1); print('written', d+'/manifest.json')
if __name__ == '__main__': [write(g) for g in sys.argv[1:]] if len(sys.argv) > 1 else print(__doc__)
