#!/bin/bash
# One command for a long render. run.sh fresh NAME...  freezes the inputs, prepares them (bake) and renders; run.sh NAME...  continues after
# a stop or a container restart: the frozen inputs stay as they are and finished tiles are skipped. NAME = scene in src/renderer/scenes.
# THREADS (default 4), MEM = declared peak in MB (default 3400), BIN = renderer. State: data/tmp_renderer/snap, the output folders, run_*.log
A=/home/user/prd-atlas; T=$A/data/tmp_renderer; S=$T/snap; export THREADS=${THREADS:-4}; M=${MEM:-3400}; B=${BIN:-$T/atlasr_final}; cd $A
slot(){ SLOT_MEM=$M bash $A/src/common/slot.sh "$@"; }
if [ "$1" = fresh ]; then shift
  rm -f $S/READY $S/COPIED; python3 $A/src/renderer/snapshot.py > $T/run_snapshot.log 2>&1 || { echo "inputs are still being written, see $T/run_snapshot.log"; exit 1; }
  python3 $A/src/renderer/snapshot.py --list > $T/run_inputs.txt; rm -rf $S/cache/bake   # only one bake may exist
  touch $S/COPIED
fi
[ -f $S/COPIED ] || { echo "no frozen inputs: start with run.sh fresh"; exit 1; }
if [ ! -f $S/READY ]; then slot $B bake $A/src/renderer/scenes/$1.json --threads 2 > $T/run_bake.log 2>&1 && touch $S/READY || { echo "bake failed, see $T/run_bake.log"; exit 1; }; fi
r=0; for n in "$@"; do slot $A/src/renderer/grid.sh $A/src/renderer/scenes/$n.json $T/run_$n.log $B; c=$?; echo "$n rc $c"; [ $c = 0 ] || r=1; done; echo RUN_DONE; exit $r
