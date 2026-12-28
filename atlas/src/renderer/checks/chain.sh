# wall scenes one after the other, one large slot, two threads; waits while less than MINF MB are free and stops its own renderer below that (finished tiles stay). chain4.sh NAME...
cd /home/user/prd-atlas; T=data/tmp_renderer; export ATLASR_MAXMB=2600 ATLASR_MAPMB=1500 BIN=${BIN:-atlasr_final} MINF=${MINF:-5600}
fr(){ df --output=avail -m /home | tail -1; }
run(){ while :; do w=0; while [ $(fr) -lt $((MINF+300)) ]; do [ $w = 0 ] && echo "$1 waits, free $(fr) $(date +%T)"; w=1; sleep 30; done
  rm -f $T/PAUSE_$1; ( while sleep 20; do python3 src/renderer/cache_limit.py 350 >/dev/null; [ $(fr) -lt $MINF ] && { touch $T/PAUSE_$1; pkill -TERM -f "^/bin/bash src/renderer/grid.sh $T/$1.json"; }; done ) & p=$!
  SLOT_MEM=3400 THREADS=2 bash src/common/slot.sh src/renderer/grid.sh $T/$1.json $T/$1.log $T/$BIN; r=$?; kill $p; echo "$1 rc $r $(date +%T) free $(fr)"; python3 src/renderer/cache_limit.py 100 >/dev/null
  [ -f $T/PAUSE_$1 ] || break; done; rm -f $T/PAUSE_$1; }
for s in "$@"; do run $s; done; echo CHAIN_DONE
