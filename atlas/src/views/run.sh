#!/bin/bash
# Path-traced pictures of the cameras in src/views/cams. One view after the other; every step can be interrupted and started again.
#   run.sh [-w px] [-l day|night|both] [-d spp_day] [-n spp_night] [-o out dir] [-k] [-r] name…
# -k keeps the scene directory, -r builds the scene again. Tiles stay until the picture is resolved. LT = threads (default 1).
A=/home/user/prd-atlas; cd $A/src/views; W=1200 L=both SD=4 SN=8 OUT=$A/out/views/preview K= RB=
ARGS=("$@"); while getopts w:l:d:n:o:kr f; do case $f in w) W=$OPTARG;; l) L=$OPTARG;; d) SD=$OPTARG;; n) SN=$OPTARG;; o) OUT=$OPTARG;; k) K=1;; r) RB=1;; esac; done; OPTS=("${ARGS[@]:0:OPTIND-1}"); shift $((OPTIND-1))
# pictures over 1000 px: one slot per view for scene, day and night
if [ $W -gt 1000 ] && [ -z "$INSLOT" ]; then for N in "$@"; do INSLOT=1 SLOT_MEM=2800 $A/src/common/slot.sh $A/src/views/run.sh "${OPTS[@]}" $N; done; exit; fi
[ $L = both ] && L="day night"; T=$A/data/tmp_views; B=${LUMEN:-$A/data/tmp_lumen/target/release/lumen}; mkdir -p $T $OUT
python3 -c "
import json,glob,os; d=json.load(open('default.json')); json.dump({'default':d,**{os.path.basename(p)[:-5]:json.load(open(p)) for p in sorted(glob.glob('cams/*.json'))}},open('$T/views.json','w'),ensure_ascii=False,indent=1)"
# scene building (up to 2.7 GB) goes through slot.sh; pictures up to 1000 px are rendered without a slot (one at a time, 1 thread), larger ones with one; both wait until 3 GB of memory are free
SLOT="nice -n 10"; [ -n "$INSLOT" ] && BSLOT="nice -n 10" || BSLOT=$A/src/common/slot.sh
mem(){ while [ $(free -m | awk '/^Mem/{print $7}') -lt 3000 ]; do sleep 5; done; }
# camera key "crop_day" / "crop_night": [top, bottom] shares of the picture height that are cut off
crop(){ python3 -c "
import json,sys; from PIL import Image; Image.MAX_IMAGE_PIXELS=None; n,m,p=sys.argv[1:]; c=json.load(open('cams/'+n+'.json')).get('crop_'+m)
if c: i=Image.open(p); i.load(); i.crop((0,round(i.height*c[0]),i.width,i.height-round(i.height*c[1]))).save(p,**{k:v for k,v in i.info.items() if k in('icc_profile','dpi')})" "$@"; }
for N in "$@"; do S=$T/${N}_$W; T0=$(date +%s)
  if [ -n "$RB" ] || [ ! -f $S/ok ]; then rm -rf $S ${S}_day ${S}_night; mkdir -p $S; for try in 1 2 3; do mem; until python3 -c "import ast; [ast.parse(open(p).read()) for p in('$A/src/lumen/build_scene.py','$A/src/lumen/meshes.py','rail_mesh.py')]" 2>/dev/null; do sleep 10; done; SLOT_MEM=2800 $BSLOT python3 $A/src/lumen/build_scene.py $T/views.json $N $S --w $W > $S.log 2>&1 && { touch $S/ok; break; }; echo "$N BUILD FAILED ($try)"; tail -2 $S.log | cut -c1-200; sleep 60; done; [ -f $S/ok ] || continue; fi
  # keys of sky and haze that the builder does not pass on
  python3 -c "
import json,sys; p,n='$S/scene.json','$N'; v=json.load(open('$T/views.json')); v={**v['default'],**v[n]}; d=json.load(open(p)); d.update({k:v[k] for k in('vis_day','clouds','clouds_night','dusk') if k in v}); json.dump(d,open(p,'w'))" || echo "$N keys not written"
  T1=$(date +%s); F=
  for m in $L; do s=$([ $m = day ] && echo $SD || echo $SN)
    mem; SLOT_MEM=1000 $SLOT $B render $S ${S}_$m --light $m --spp $s --threads ${LT:-1} >> $S.log 2>&1 && nice -n 10 $B resolve $S ${S}_$m $OUT/${N}_$m.png --light $m >> $S.log 2>&1 && crop $N $m $OUT/${N}_$m.png && rm -rf ${S}_$m || { echo "$N $m RENDER FAILED"; tail -3 $S.log; F=1; }; done
  echo "$N build $((T1-T0)) s render $(( $(date +%s)-T1 )) s $(grep -o 'railways.*' $S.log | head -1)"; [ -z "$K$F" ] && rm -rf $S; done
