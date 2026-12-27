#!/bin/bash
# finals.sh names NAME | jpg NAME | sheets NAME | panels NAME | overview    the finished products of one sheet as delivered; everything with planned lines, day and night
C=/home/user/prd-atlas/src/carto; cd $C; F=../../out/final; N=$2; L="L R R0 RX"; [ "$N" = wall ] && export SLOT_MEM=3000
q(){ SLOT_SHORT=1 SLOT_MEM=${SLOT_MEM:-1900} bash ../common/slot.sh ./run.sh "$@"; }
case $1 in
 names) for r in L R Q; do q sheet.py place $N $r; done; ./run.sh overlaps.py $N; ./run.sh check.py $N;;             # again whenever tiles have changed
 jpg) for m in $L; do for n in 0 1; do q sheet.py jpg $N $m $n 1 8000; done; done;;
 sheets) for m in $L; do for n in 0 1; do q sheet.py whole $N $m $n 1 158; done; done;;                            # one page, half the resolution of the panels
 panels) P=$(./run.sh sheet.py info | awk -v n=$N '$1 == n {for (i = 1; i < NF; i++) if ($i == "panels") print $(i+1)}'); [ $N = hk-harbour ] || L="L R"; [ -n "$3" ] && L=$3      # 317 dpi, one PDF per edition; finals.sh panels NAME "MODES"
  for m in $L; do for n in day night; do d=${N}_${m/RX/R}_planned_$n; [ $m = RX ] && d=${d}_nolabels; for r in $(seq ${P#*×}); do for c in $(seq ${P%×*}); do q sheet.py panel $N $m $([ $n = night ] && echo 1 || echo 0) 1 $(printf "\\x$(printf %x $((64+r)))")$c; done; done; SLOT_MEM=2500 q merge.py $F/$N/panels_$d 5000; done; done;;
 overview) q sheet.py place overview; for p in 1 0; do for m in L R; do for n in 0 1; do q sheet.py jpg overview $m $n $p 8000; q sheet.py whole overview $m $n $p 300; done; done; done
  for n in 0 1; do q sheet.py jpg overview RX $n 1 8000; q sheet.py whole overview RX $n 1 300; done; for m in L R; do for n in 0 1; do for p in A1 A2 B1 B2; do q sheet.py parts overview $m $n 1 $p; done; done; done;;
esac
