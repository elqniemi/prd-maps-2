#!/bin/bash
# make.sh sheet NAME [panels] | make.sh viewer    finished products from the tiles that exist; run again when more tiles are there
C=/home/user/prd-atlas/src/carto; R=$C/run.sh; set -e
case $1 in
 sheet) N=$2; $R sheet.py place $N
  for m in L R R0 L0; do for n in 0 1; do for p in 0 1; do $R sheet.py jpg $N $m $n $p 12000; [ "$3" = panels ] && $R sheet.py panel $N $m $n $p all; done; done; done;;
 viewer) $R viewer/build.py tiles city wall wall_far overview; $R viewer/build.py labels all; $R viewer/build.py stations; $R viewer/build.py fonts; $R viewer/build.py app;;
esac
