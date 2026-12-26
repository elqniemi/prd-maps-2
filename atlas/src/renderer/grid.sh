#!/bin/bash
# Render a page grid from frozen inputs, one thread, resuming after a kill (at most 3 starts): grid.sh scene.json log [binary]
# The renderer keeps the low priority (nice 10) that slot.sh gives it, also with 4 threads.
# Finished tiles stay on disk and are skipped at the next start. Run it through src/common/slot.sh with SLOT_MEM=<peak MB>.
A=/home/user/prd-atlas; B=${3:-$A/data/tmp_renderer/target/release/atlasr}; L=$2; : > $L
export MALLOC_ARENA_MAX=2 MALLOC_MMAP_THRESHOLD_=1048576 MALLOC_TRIM_THRESHOLD_=4194304   # give freed buffers back at once
export ATLASR_MAXMB=${ATLASR_MAXMB:-$((${SLOT_MEM:-3400}-700))}   # above this only one thread starts new tiles; the log ends with the time this cost
for try in 1 2 3; do
  $B render $1 --threads ${THREADS:-1} >> $L 2>&1 & p=$!; m=0; s=$SECONDS; trap "kill $p 2>/dev/null; exit 143" TERM
  while kill -0 $p 2>/dev/null; do r=$(awk '/RssAnon/{print int($2/1024)}' /proc/$p/status 2>/dev/null); [ "${r:-0}" -gt $m ] && m=$r; sleep 1; done
  wait $p; rc=$?; echo "start $try: rc $rc, peak $m MB, $((SECONDS-s)) s" >> $L; [ $rc = 0 ] && exit 0; sleep 10
done; exit 1
