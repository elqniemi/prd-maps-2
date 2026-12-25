#!/bin/bash
# Render one built scene; interrupted runs continue where they stopped.
#   view.sh <name> day|night|both [spp day=8] [spp night=16] [output prefix]     full size of the scene
#   view.sh <name> preview [day|night|both]                                      960 px, 3 and 6 samples, denoised, always redone
# <name> = scene directory below data/tmp_lumen made by build_scene.py. LT=threads (default 1). LW=width in px.
cd /home/user/prd-atlas/data/tmp_lumen; L=target/release/lumen; N=$1; M=$2; D=${3:-8}; E=${4:-16}; P=${5:-/home/user/prd-atlas/out/preview/lumen_wip}; W=; X=; SL=/home/user/prd-atlas/src/common/slot.sh
if [ "$M" = preview ]; then M=${3:-both}; D=3; E=6; P=${4:-/home/user/prd-atlas/out/preview/lumen_pre}; W="--w ${LW:-960}"; X=p; SL="nice -n 10"; elif [ -n "$LW" ]; then W="--w $LW"; X=$LW; fi
for m in $([ "$M" = both ] && echo day night || echo $M); do s=$([ $m = day ] && echo $D || echo $E); T=t_${N}_$m$X; T0=$(date +%s); [ "$X" = p ] && rm -rf $T
export SLOT_MEM=${SM:-1000}; $SL $L render $N $T --light $m --spp $s $W --threads ${LT:-1} 2>&1 | grep -v "tile "; [ ${PIPESTATUS[0]} = 0 ] || { echo "render failed"; exit 1; }
nice -n 10 $L resolve $N $T ${P}_${N}_$m.png --light $m; echo "$N $m $(( $(date +%s)-T0 )) s"; done
