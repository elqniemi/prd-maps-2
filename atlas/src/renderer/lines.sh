#!/bin/bash
# Draws only the ribbon layers of a product, in the bold style of the overview. lines.sh PRODUCT WIDTH_MM OUTDIR [TILES] [real|dark|slim]
# Layers, lowest first: rail (open high-speed and mainline rail), planned, uc, lines. With `real`: plain colour without edge for the editions without
# lines, ghost* = stretches below ground, track* = the others. With `dark`: edge in the darkened colour of the line, for the day edition. With `slim`: layers as with `real`, but narrow; below ground
# plain and without edge, the others as a light deck with a coloured core; WIDTH_MM = width below ground, the deck is 1.29 times as wide (overview 0.483). TILES may be "" for all.
# PRODUCT = overview, wall ... or several city sheets a,b,c in one run (one anchors.json for all); TILES = a tiles.json with fewer tiles for a sample. Pictures are not touched; bundles and dashes scale with the width.
# With CUT=1 the ribbons end at the openings of the stations, as in the cut scene of the product; only tiles with openings are drawn.
# SNAP=snapP reads the frozen inputs of data/tmp_renderer/snapP instead of snap.
# ALL=1 with CUT=1 draws every tile of the list, also those where the ribbons meet no opening (a cut picture may exist there because of a building in front of one).
# With `dark` and EDGE_MM="0.3,0.2" the edges of metro and main line have these widths; WIDTH_MM then includes both edges (city sheets: 4.4 = 3.8 mm colour).
A=/home/user/prd-atlas; T=$A/data/tmp_renderer; [ -n "$3" ] || { sed -n 2,10p "$0"; exit 1; }; O=$(realpath -m "$3")
case "$O" in $A/out/*|$A/data/*) ;; *) echo "output folder must be below out or data"; exit 1;; esac
[ -n "$(ls "$O" 2>/dev/null | grep -m1 '^base_')" ] && { echo "that folder holds base tiles"; exit 1; }
P=${1%%,*}; S=$T/lines_$P$5$CUT.json; python3 - "$A/src/renderer/scenes/${P}_$([ -n "$CUT" ] && echo cut || echo base).json" "$S" "$2" "$O" "${4:-$A/src/carto/products/tiles.json}" "$5" "$CUT" "$EDGE_MM" "$1" <<'P' || exit 1
import json, os, sys
a, b, w, o, t, m, cut, edge, prod = sys.argv[1:]; s = json.load(open(a)); s["out"]["set"] = prod.split(",") if "," in prod else s["out"]["set"]; s["out"].update(dir=o, prefix="x", jpeg=1, aux=False, symbols=["ghost", "ghost_uc", "ghost_planned", "track", "track_uc", "track_planned"] if m in ("real", "slim") else ["rail", "lines", "uc", "planned"], plain=m in ("real", "slim"), slim=m == "slim", dark=m == "dark", ribbon_mm=float(w), bold=True, tiles=t)
s["layers"] = {k: False for k in "terrain water buildings trees areas lines decks meshes rooftop facades outline contours shadows ao points containers rail vehicles signs stations".split()}; s["look"] = {"light": ["day"]}; s["tile"] = 1024
if cut: s["layers"]["stations"] = True
if os.environ.get("ALL"): s["out"]["sparse"] = False
if edge: s["out"]["edge_mm"] = [float(q) for q in edge.split(",")]
q = json.dumps(s); q = q.replace("tmp_renderer/snap/", "tmp_renderer/%s/" % os.environ["SNAP"]) if os.environ.get("SNAP") else q; open(b, "w").write(q)
P
W="env SLOT_SHORT=1 SLOT_MEM=2000 bash $A/src/common/slot.sh"; [ -n "$IN_SLOT" ] && W=   # IN_SLOT=1: the caller holds a slot already
$W ${BIN:-$T/atlasr_final} render $S --threads ${THREADS:-2} --force; r=$?
python3 - "$O" <<'P'
import glob, os, sys   # the empty pictures of this run
for f in glob.glob(sys.argv[1] + "/x_*.jpg") + glob.glob(sys.argv[1] + "/x_*.sig"): os.remove(f)
P
exit $r
