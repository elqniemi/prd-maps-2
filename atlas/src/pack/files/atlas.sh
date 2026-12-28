#!/bin/bash
# atlas.sh STAGE [args]   one entry for every stage; run configure.py first. RECONSTRUCT.md explains the order, times and disk needs.
#   packages            Python packages and the drawing library          build               the three programs
#   inputs              freezes the inputs of the map renderer (SNAP_LINK=1: links instead of copies, saves 5 GB)
#   inputs new          the same after a change of the data: prepares lamps, signs and pier decks again
#   tile SCENE C_R ...  single map tiles, e.g. tile hk-harbour_base 268_182 ; OUT=folder (default: beside the other tiles)
#   tiles SHEET         all tiles of a city sheet: base, openings, ribbons            tiles overview     the overview            tiles wall SECTION   a section of the wall (1 to 5)
#   changed [FOLDER]    draws the tiles that are still open after the last corrections (docs/open_renderer.md)
#   sheet SHEET         places the names anew, then pictures and PDFs, out/final/SHEET  sheet overview
#   files SHEET         pictures and PDFs with the names as they are                    files overview     files wall SECTION
#   station SLUG [day|night] [WIDTH] [hk|osm|rule]    one station plate                 stations            all plates
#   view NAME [WIDTH] [day|night|both]                one path-traced view              views WIDTH         all views
#   viewer              the offline viewer                                              metro               the schematic map (PDF)
#   data ground|rail    remakes this data layer from data/raw; the other layers: section 5 of RECONSTRUCT.md
# THREADS = threads of the map renderer, LT = threads of the path tracer; both: all cores.
R="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cd "$R" || exit 1; T=$R/data/tmp_renderer; export THREADS=${THREADS:-$(nproc)} LT=${LT:-$(nproc)} STN_TMP=$R/data/work/stn PYTHONDONTWRITEBYTECODE=1
[ -f .root ] && [ "$(cat .root)" = "$R" ] || { echo "run python3 configure.py first"; exit 1; }
CITY="hk-harbour shenzhen shenzhen-xl guangzhou macau foshan dongguan hk-shatin hk-tuenmun"; slot(){ bash src/common/slot.sh "$@"; }
c=$1; shift; set -e
case $c in
 packages) python3 -m pip install -r requirements.txt; bash src/carto/setup.sh;;
 build) mkdir -p $T $STN_TMP; bash src/renderer/build_fast.sh $T/atlasr_final ${JOBS:-2}; for n in hx hz lines; do ln -sf atlasr_final $T/atlasr_$n; done   # the names the scripts use; one program
  (cd src/lumen/lumen && cargo build --release -j${JOBS:-2}); bash src/stations/stnrt/build.sh $STN_TMP/target2; echo BUILT;;
 inputs) if [ "${1:-}" = new ]; then mkdir -p $T; python3 src/renderer/snapshot.py; SLOT_MEM=3300 slot python3 src/renderer/lightprep.py; SLOT_MEM=3300 slot python3 src/renderer/decks.py; touch $T/snap/COPIED $T/snap/READY; else bash src/renderer/unpacked.sh; fi;;
 tile) s=$1; shift; mkdir -p ${OUT:=$R/out/tiles/city/${s##*_}}; python3 - "$s" "$T/one_$$.json" "$OUT" "$@" <<'P'
import json, sys; sys.path.insert(0, 'src/renderer'); import part
s = part.make(sys.argv[1], sys.argv[2], [tuple(map(int, t.split('_'))) for t in sys.argv[4:]], sys.argv[3])
if s['m_per_px'] < 1: s['look']['tone'] = 1.0; json.dump(s, open(sys.argv[2], 'w'))      # city sheets, as newsheet.py
P
  SLOT_MEM=${SLOT_MEM:-3000} slot $T/atlasr_final render $T/one_$$.json --threads $THREADS --force; rm -f $T/one_$$*.json;;
 changed) python3 src/renderer/retile.py run --threads $THREADS --no-old ${1:+--only $1}; python3 src/renderer/retile.py state;;
 tiles) if [ "$1" = wall ]; then bash src/renderer/run.sh wall_s${2:?section 1 to 5}_base wall_s$2_cut
  elif [ "$1" = overview ]; then bash src/renderer/run.sh overview_base overview_edge; for a in "1.6 lines2 -" "0.483 real2 slim" "1.6 lines2d dark"; do set -- $a; bash src/renderer/lines.sh overview $1 out/tiles/overview/$2 "" $([ $3 = - ] || echo $3); done
  else for n in "$@"; do bash src/renderer/lines.sh $n 4.4 out/tiles/city/net "" dark; CUT=1 ALL=1 EDGE_MM="0.3,0.2" bash src/renderer/lines.sh $n 4.4 out/tiles/city/net_cut "" dark; python3 src/renderer/newsheet.py $n; bash src/renderer/newsheet.sh $n; mkdir -p out/tiles/city/{base,cut}; for d in base cut; do [ -f out/tiles/city/$d/anchors.json ] || echo "[]" > out/tiles/city/$d/anchors.json; done; python3 src/renderer/swap.py $n --go; done; fi;;
 sheet) for n in "$@"; do if [ $n = overview ]; then src/carto/run.sh grade.py prep overview; bash src/carto/finals.sh overview; else for k in names jpg sheets panels; do bash src/carto/finals.sh $k $n; done; fi; done;;
 files) case ${1:?sheet} in overview) bash src/carto/overview.sh;; wall) for n in 0 1; do for m in L R R0 RX; do bash src/carto/wall.sh ${2:?section 1 to 5} set $m $n 1; done; for m in L R R0; do bash src/carto/wall.sh $2 set $m $n 0; done; done;; *) bash src/carto/city.sh $1;; esac;;
 station) s=$1; k=$2; w=${3:-5450}; g=${4:-hk}; SLOT_MEM=3000 slot python3 src/stations/make.py --set $g --only $s --stage $([ "$k" = night ] && echo night || { [ "$k" = day ] && echo json,plate || echo json,plate,night; }) --width $w --threads $THREADS;;
 stations) python3 src/stations/batch.py --set hk; python3 src/stations/batch.py --set cn;;
 view) LT=$LT bash src/views/run.sh -r -w ${2:-1000} -l ${3:-both} -d ${SD:-8} -n ${SN:-16} -o ${OUT:-$R/out/views/preview} $1;;
 views) for f in src/views/cams/*.json; do n=$(basename $f .json); LT=$LT bash src/views/run.sh -r -w ${1:-3000} -l both -d ${SD:-16} -n ${SN:-32} -o $R/out/views/final $n; done;;
 viewer) bash src/carto/make.sh viewer;;
 metro) cd metro-map/v2/src/src; bash go.sh; OPENONLY=1 bash go.sh;;
 data) case $1 in
  ground) SLOT_MEM=4300 slot src/ground/all.sh $R/data/raw/osm/prd.osm.pbf; SLOT_MEM=4300 slot python3 src/ground/edge.py extract build merge;;
  rail) bash src/rail/pipeline.sh;;
  *) sed -n "/^## 5/,\$p" RECONSTRUCT.md; exit 2;; esac;;
 *) sed -n 2,16p "$0"; exit 1;;
esac
