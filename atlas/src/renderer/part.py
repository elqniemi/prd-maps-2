"""part.py SCENE OUT.json C_R [C_R ...]      Scene for a partial redraw: the full tile table plus one more grid `part` with these tiles, so that anchors.json and
manifest.json of the folder still cover every sheet. Render with --force; without it only the two files are written if the tiles are up to date."""
import json, os, sys
A = '/home/user/prd-atlas/'
def make(scene, out, tiles, dir=None):
    s = json.load(open(scene if '/' in scene else A+f'src/renderer/scenes/{scene}.json')); G = json.load(open(A+'src/carto/products/tiles.json')); k = s['out']['set'][0]
    if k not in G['grids']: G = json.load(open(s['out']['tiles']))   # sections of the wall have a table of their own
    b = G['grids'][k]
    G['grids']['part'] = dict(b, runs=[[r, c, c] for c, r in sorted(set(tiles), key=lambda t: t[::-1])], tiles=len(set(tiles))); out = os.path.abspath(out); t = out.replace('.json', '_tiles.json')
    json.dump(G, open(t, 'w')); s['out'].update(tiles=t, set=['part']); s['out'].update({'dir': dir} if dir else {}); json.dump(s, open(out, 'w')); return s
if __name__ == '__main__': make(sys.argv[1], sys.argv[2], [tuple(map(int, t.split('_'))) for t in sys.argv[3:]])
