"""The wall map in five vertical sections of three panel columns: writes scenes/tiles_wall.json and scenes/wall_s1 … wall_s5 (_base, _cut), s1 = west.
Each section holds every page tile that its panels touch, plus one tile more on both sides, because the change from 1.6 to 3.2 m/px looks at the
neighbour tiles. Tiles that two sections share are drawn once as long as they have not been deleted."""
import json, math
A = "/home/user/prd-atlas/"; O = A + "src/renderer/scenes/"; P = A + "src/carto/products/"
g = json.load(open(P + "tiles.json")); w = g["grids"]["wall"]; s = json.load(open(P + "sheets.json"))["wall"]; k = g["tile_px"] * w["m_per_px"]
nc, W = s["panels"][0], s["paper"][0] * s["S"]; left = s["centre"][0] * 1000 - nc * W / 2   # left and right margins are equal
own = {}; T = dict(origin=g["origin"], tile_px=g["tile_px"], grids={"wall_whole": w})
for i in range(5):
    a, b = left + i * 3 * W, left + (i + 1) * 3 * W; c0, c1 = math.floor((a + 157286.4) / k) - 1, math.floor((b + 157286.4) / k) + 1; n = f"wall_s{i + 1}"
    runs = [[r, max(p, c0), min(q, c1)] for r, p, q in w["runs"] if max(p, c0) <= min(q, c1)]; T["grids"][n] = dict(w, runs=runs, tiles=sum(q - p + 1 for _, p, q in runs))
    own[n] = {(c, r) for r, p, q in runs for c in range(p, q + 1)}; print(n, "u %.0f … %.0f km," % (a / 1000, b / 1000), "columns", c0, "to", c1, "-", len(own[n]), "tiles")
    for x in ("base", "cut"):
        d = json.load(open(O + f"wall_{x}.json")); d["out"].update(tiles=O + "tiles_wall.json", set=[n]); d["look"].update({3: {"slope_cls": 5}, 1: {}}.get(i, {"pitch": True})); json.dump(d, open(O + f"{n}_{x}.json", "w"), indent=1)
json.dump(T, open(O + "tiles_wall.json", "w")); l = [own[f"wall_s{i}"] for i in range(1, 6)]
print("all", len(set().union(*l)), "of", sum(q - p + 1 for _, p, q in w["runs"]), "; shared:", [len(a & b) for a, b in zip(l, l[1:])], "columns", [sorted({c for c, _ in a & b}) for a, b in zip(l, l[1:])])
