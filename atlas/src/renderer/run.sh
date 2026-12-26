#!/bin/bash
# One command for a long render. run.sh fresh NAME...  freezes the inputs, prepares them (bake) and renders; run.sh NAME...  continues after
# a stop or a container restart: the frozen inputs stay as they are and finished tiles are skipped. NAME = scene in src/renderer/scenes.
# run.sh prepare NAME freezes and prepares only. THREADS (default 4), MEM = declared peak in MB (default 3400), BIN = renderer. State: data/tmp_renderer/snap, the output folders, run_*.log
A=/home/user/prd-atlas; T=$A/data/tmp_renderer; S=$T/snap; export THREADS=${THREADS:-4}; M=${MEM:-3400}; B=${BIN:-$T/atlasr_final}; cd $A
slot(){ SLOT_MEM=$M bash $A/src/common/slot.sh "$@"; }
if [ "$1" = fresh -o "$1" = prepare ]; then P=$1; shift
  rm -f $S/READY $S/COPIED; python3 $A/src/renderer/snapshot.py > $T/run_snapshot.log 2>&1 || { echo "inputs are still being written, see $T/run_snapshot.log"; exit 1; }
  python3 $A/src/renderer/snapshot.py --list > $T/run_inputs.txt   # the bake makes only what changed and removes what is no longer used
  (cd $S && find derived models mesh -type f -print0 | sort -z | xargs -0 nice md5sum) > $T/run_inputs.md5   # check later with: cd snap; md5sum -c --quiet ../run_inputs.md5
  touch $S/COPIED
fi
# bake NAME: prepares what changed in the frozen inputs (after edge.py update). bake_edge NAME: the same for the second set of edge.py, before edge.py merge
if [ "$1" = bake_edge -o "$1" = bake ]; then slot $B bake $A/src/renderer/scenes/$2.json --threads 2 > $T/run_$1.log 2>&1 && ! grep -E "No such file|is missing|^error" $T/run_$1.log; exit $?; fi
[ -f $S/COPIED ] || { echo "no frozen inputs: start with run.sh fresh"; exit 1; }
if [ ! -f $S/READY ]; then slot $B bake $A/src/renderer/scenes/$1.json --threads 2 > $T/run_bake.log 2>&1 && ! grep -E "No such file|is missing|^error" $T/run_bake.log && touch $S/READY || { echo "bake failed, see $T/run_bake.log"; exit 1; }; fi
[ "$P" = prepare ] && { echo PREPARED; exit 0; }
r=0; for n in "$@"; do python3 $A/src/renderer/cache_limit.py ${CACHE_MB:-1000}; slot $A/src/renderer/grid.sh $A/src/renderer/scenes/$n.json $T/run_$n.log $B; c=$?; echo "$n rc $c"; [ $c = 0 ] || r=1; done; echo RUN_DONE; exit $r
