#!/bin/bash
# Path-traced pictures of the cameras in src/views/cams. One view after the other; every step can be interrupted and started again.
#   run.sh [-w px] [-l day|night|both] [-d spp_day] [-n spp_night] [-o out dir] [-k] [-r] name…
# -k keeps the scene directory, -r builds the scene again. Tiles stay until the picture is resolved. LT = threads (default 1). KEEPTILES=1 keeps the tiles after the picture.
A=/home/user/prd-atlas; cd $A/src/views; W=1200 L=both SD=4 SN=8 OUT=$A/out/views/preview K= RB=
ARGS=("$@"); while getopts w:l:d:n:o:kr f; do case $f in w) W=$OPTARG;; l) L=$OPTARG;; d) SD=$OPTARG;; n) SN=$OPTARG;; o) OUT=$OPTARG;; k) K=1;; r) RB=1;; esac; done; OPTS=("${ARGS[@]:0:OPTIND-1}"); shift $((OPTIND-1))
# pictures over 1000 px: one slot per view for scene, day and night
if [ $W -gt 1000 ] && [ -z "$INSLOT" ]; then for N in "$@"; do INSLOT=1 SLOT_MEM=2800 $A/src/common/slot.sh $A/src/views/run.sh "${OPTS[@]}" $N; done; exit; fi
[ $L = both ] && L="day night"; T=$A/data/tmp_views; B=${LUMEN:-$A/data/tmp_lumen/target/release/lumen}; mkdir -p $T $OUT
python3 mood.py views $T/views.json
# scene building (one thread) runs inside the slot of its view if there is one; else in the short lane if the last measured peak of this view was under 1.9 GB, in a heavy slot if it was higher or is unknown; pictures up to 1000 px are rendered without a slot (one at a time, 1 thread), larger ones with one; both wait until 3 GB of memory are free
# slot.sh already starts its job at nice 10, and nice adds up: inside a slot nothing is lowered again
[ -n "$INSLOT" ] && SLOT= || SLOT="nice -n 10"
bslot(){ [ -n "$INSLOT" ] && return; local p=$(cat $T/$1_[0-9]*.log 2>/dev/null | grep -o "peak MB [0-9]*" | awk '$3>m{m=$3}END{print m+0}'); [ $p -gt 0 ] && [ $p -lt 1900 ] && echo "env SLOT_SHORT=1 SLOT_MEM=1900 $A/src/common/slot.sh" || echo "env SLOT_MEM=2800 $A/src/common/slot.sh"; }
mem(){ while [ $(free -m | awk '/^Mem/{print $7}') -lt 3000 ]; do sleep 5; done; }
# camera key "crop_day" / "crop_night": [top, bottom] shares of the picture height that are cut off
crop(){ python3 -c "
import json,sys; from PIL import Image; Image.MAX_IMAGE_PIXELS=None; n,m,p=sys.argv[1:]; c=json.load(open('cams/'+n+'.json')).get('crop_'+m)
if c: i=Image.open(p); i.load(); i.crop((0,round(i.height*c[0]),i.width,i.height-round(i.height*c[1]))).save(p,**{k:v for k,v in i.info.items() if k in('icc_profile','dpi')})" "$@"; }
# exposure, contrast, lift of the lights, colour of the lights, glare: keys <name>_day / <name>_night, see mood.py
evn(){ python3 mood.py args $1 $2; }
for N in "$@"; do S=$T/${N}_$W; T0=$(date +%s); BSLOT=$(bslot $N)
  if [ -n "$RB" ] || [ ! -f $S/ok ]; then rm -rf $S ${S}_day ${S}_night; mkdir -p $S; for try in 1 2 3; do mem; until python3 -c "import ast; [ast.parse(open(p).read()) for p in('$A/src/lumen/build_scene.py','$A/src/lumen/meshes.py','rail_mesh.py')]" 2>/dev/null; do sleep 10; done; $BSLOT python3 $A/src/lumen/build_scene.py $T/views.json $N $S --w $W > $S.log 2>&1 && { touch $S/ok; break; }; echo "$N BUILD FAILED ($try)"; tail -2 $S.log | cut -c1-200; sleep 60; done; [ -f $S/ok ] || continue; fi
  # keys of sky and haze that the builder does not pass on
  python3 mood.py scene $S/scene.json $N || echo "$N keys not written"
  T1=$(date +%s); F=; X=; [ $W -gt 2000 ] && X="--extra 8"   # large pictures: at least 12 looks per pixel at edges, paint and thin parts
  for m in $L; do s=$([ $m = day ] && echo $SD || echo $SN)
    mem; $SLOT $B render $S ${S}_$m --light $m --spp $s $X --threads ${LT:-1} >> $S.log 2>&1 && $SLOT $B resolve $S ${S}_$m $OUT/${N}_$m.png --light $m $(evn $N $m) >> $S.log 2>&1 && crop $N $m $OUT/${N}_$m.png && { [ -n "$KEEPTILES" ] || rm -rf ${S}_$m; } || { echo "$N $m RENDER FAILED"; tail -3 $S.log; F=1; }; done
  echo "$N build $((T1-T0)) s render $(( $(date +%s)-T1 )) s $(grep -o 'railways.*' $S.log | head -1)"; [ -z "$K$F" ] && rm -rf $S; done
