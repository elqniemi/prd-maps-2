#!/bin/bash
# Render a page grid from frozen inputs, resuming after a kill (at most 3 starts): grid.sh scene.json log [binary]
# THREADS=n (default 1), or THREADS=auto: 4 threads; while a view final (lumen render) runs they are held on two cores, without a restart.
# The renderer keeps the low priority (nice 10) that slot.sh gives it, also with 4 threads.
# Finished tiles stay on disk and are skipped at the next start. Run it through src/common/slot.sh with SLOT_MEM=<peak MB>.
A=/home/user/prd-atlas; B=${3:-$A/data/tmp_renderer/atlasr_final}; L=$2; : > $L
export MALLOC_ARENA_MAX=2 MALLOC_MMAP_THRESHOLD_=1048576 MALLOC_TRIM_THRESHOLD_=4194304   # give freed buffers back at once
export ATLASR_MAXMB=${ATLASR_MAXMB:-$((${SLOT_MEM:-3400}-700))}   # above this only one thread starts new tiles; the log ends with the time this cost
n=${THREADS:-1}; [ $n = auto ] && n=4
C=$(nproc); cores(){ [ "${THREADS:-1}" = auto ] && [ $C -gt 2 ] && ps -C lumen -o args= | grep -q 'lumen render' && echo "$((C-2)),$((C-1))" || echo "0-$((C-1))"; }
$B bake $1 --rasters --threads 2 >> $L 2>&1   # unpacks new or changed rasters once; without them every tile reads the packed files
try=1; while [ $try -le 3 ]; do
  $B render $1 --threads $n >> $L 2>&1 & p=$!; m=0; k=0; on="0-$((C-1))"; s=$SECONDS; trap "kill $p 2>/dev/null; exit 143" TERM
  while kill -0 $p 2>/dev/null; do r=$(awk '/RssAnon/{print int($2/1024)}' /proc/$p/status 2>/dev/null); [ "${r:-0}" -gt $m ] && m=$r
    w=$(cores); [ "$w" = "$on" ] && k=0 || k=$((k+1)); [ $k -ge 5 ] && { taskset -acp $w $p >/dev/null 2>&1; on=$w; k=0; }; sleep 1; done
  wait $p; rc=$?; echo "start $try, $n threads: rc $rc, peak $m MB, $((SECONDS-s)) s" >> $L; [ $rc = 0 ] && exit 0; try=$((try+1)); sleep 10
done; exit 1
