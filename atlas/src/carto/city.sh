# city.sh NAME : every print file of a city sheet, new: 8 sets of A0 pages, 8 one-page PDFs, 8 pictures of 8000 px -> out/final/NAME
#   NAME: hk-harbour guangzhou shenzhen-xl foshan dongguan macau hk-shatin hk-tuenmun. Goes on where it was stopped; begin again: rm data/tmp_carto/city_NAME.done
#   needs: the tiles of the sheet in out/tiles/city (products/layers.json, "final": first and last column, first and last row), data/tmp_carto/sheets/NAME (name lists). About 3.5 GB memory, 15 to 35 min on one core
[ -z "$1" ] && { grep '^#' "$0"; exit 1; }
H=$(cd "$(dirname "$0")" && pwd); D=$H/../../data/tmp_carto/city_$1.done; touch $D; cd $H
P=$(python3 -c "import json;c,r=json.load(open('products/sheets.json'))['$1']['panels'];print(','.join('ABCDEFGH'[j]+str(i+1) for j in range(r) for i in range(c)))") || exit 1
do1() { grep -qxF -- "$*" $D && return; echo "$*"; ./run.sh "$@" < /dev/null && echo "$*" >> $D || { echo "FAILED $*"; exit 1; }; }
rm -rf ../../data/tmp_carto/graded/city
for n in 0 1; do for m in L R R0 RX; do do1 sets.py $1 $n "$m 1" $P panels; do1 sheet.py jpg $1 $m $n 1 8000; do1 sheet.py whole $1 $m $n 1 158; done; done; echo "DONE $1"
