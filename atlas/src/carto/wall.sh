#!/bin/bash
# wall.sh SECTION small | viewer | set MODE NIGHT [PLANNED]      the wall is drawn in five sections of three panel columns each (tile columns 6–22, 20–38, 36–53, 51–69, 67–83)
# small: copies at an eighth of the size for the picture of the whole wall; viewer: picture levels of the viewer; set: 21 panels and their joined PDF, two files above 1 GB. After all three the tiles of the section may go, base_*_z.png stay
cd "$(dirname "$(readlink -f "$0")")"; s=$1; F=../../out/final/wall; a=(0 6 20 36 51 67); b=(0 22 38 53 69 83)
q(){ while [ $(df --output=avail -k . | tail -1) -lt 3984588 ]; do echo "$(date +%T) disk below 3.8 GB, waiting"; sleep 60; done; SLOT_SHORT=1 SLOT_MEM=${M:-1900} bash ../common/slot.sh "$@"; }
many(){ for x in "$@"; do ./run.sh sheet.py $x || return 1; done; }; export -f many
case $2 in
 small) for m in RX R0 R L; do for n in 0 1; do q ./run.sh sheet.py small wall $m $n 1 ${a[$s]} ${b[$s]}; done; done;;
 viewer) for i in 1 2 3 4 5; do VIEWER_Q=72 q ./run.sh viewer/build.py tiles wall wall_far && break; done;;      # goes on where it was stopped
 set) m=$3; n=$([ $4 = 1 ] && echo night || echo day); pl=${5:-1}; D=wall_${m/RX/R}$([ $pl = 1 ] && echo _planned)_$n; [ $m = RX ] && D=${D}_nolabels; P=(); k=$((3*s))
  for r in A B C D E F G; do for c in $((k-2)) $((k-1)) $k; do P+=("panel wall $m $4 $pl $r$c"); done; done
  for i in 0 5 10 15 20; do q bash -c 'many "$@"' x "${P[@]:$i:5}"; done
  [ $(ls $F/panels_$D/*.pdf | wc -l) = 21 ] || { echo "MISSING wall $*"; exit 1; }
  M=2500 q ./run.sh merge.py $F/panels_$D 1000 section$s; echo "SET wall $s $m $4 $pl $(date +%T)";;
esac
