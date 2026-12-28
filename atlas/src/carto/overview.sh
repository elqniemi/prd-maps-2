# overview.sh : every print file of the overview, new, with the present name lists: 10 one-page PDFs and pictures of 8000 px, 4 PDFs of 2 x 2 A0 parts -> out/final/overview
#   Goes on where it was stopped; begin again: rm data/tmp_carto/overview.done. needs: all tiles in out/tiles/overview, data/tmp_carto/sheets/overview. About 3.5 GB memory, 80 min on one core
#   The day parts are named …_4xA0.pdf and the night parts …_panels.pdf, as delivered before
H=$(cd "$(dirname "$0")" && pwd); D=$H/../../data/tmp_carto/overview.done; F=../../out/final/overview; cd $H; [ "$1" = help ] && { grep '^#' "$0"; exit; }; touch $D
do1() { grep -qxF -- "$*" $D && return; echo "$*"; ./run.sh "$@" < /dev/null && echo "$*" >> $D || { echo "FAILED $*"; exit 1; }; }
python3 manifest.py overview; do1 grade.py prep overview
for n in 0 1; do for e in "L 1" "R 1" "L 0" "R 0" "RX 1"; do set -- $e; do1 sheet.py jpg overview $1 $n $2 8000; do1 sheet.py whole overview $1 $n $2 300; done; done
for n in 0 1; do for m in L R; do for p in A1 A2 B1 B2; do do1 sheet.py parts overview $m $n 1 $p; done; d=overview_${m}_planned_$([ $n = 1 ] && echo night || echo day); do1 merge.py $F/panels_$d 2000; [ $n = 0 ] && [ -e $F/${d}_panels.pdf ] && mv $F/${d}_panels.pdf $F/${d}_4xA0.pdf; done; done; echo DONE overview
