#!/bin/bash
# usage: slot.sh cmd args…   runs cmd in one of the machine-wide slots for heavy jobs.
# Number of slots: SLOTS, else one for every 2 cores and 7 GB of memory, whichever gives less (4 cores and 16 GB: 2). SLOTS_SHORT: short lanes, else the number in data/locks/short, else one for every 8 cores.
# SLOT_SHORT=1: extra lane for jobs under ~10 min that others wait for (stopped after 15 min, SLOT_LIMIT=seconds changes that). It also uses the last slot while no heavy job is waiting.
# data/locks/prio: while this file exists, only commands matching its regular expression (one line) may start in slots 1 and 2.
# SLOT_MEM (MB, default 3000): expected peak. The job starts only when that much + 700 MB is available; a guard stops it if it grows beyond SLOT_MEM*1.3.
A=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../.." && pwd)/data/locks; mkdir -p $A; M=${SLOT_MEM:-3000}; T=0
c=$(nproc); g=$(awk '/MemTotal/{print int($2/1048576+.5)}' /proc/meminfo); N=${SLOTS:-$((c/2 < g/7 ? c/2 : g/7))}; [ $N -ge 1 ] || N=1; L=$(seq 1 $N); LANE=12
[ -n "$SLOT_SHORT" ] && { k=${SLOTS_SHORT:-$(cat $A/short 2>/dev/null || echo $((c/8)))}; L=s; for i in $(seq 2 $k); do L="$L s$i"; done; T=${SLOT_LIMIT:-900}; LANE=s; }
avail(){ awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
# first come, first served: every waiting job holds a ticket (time.pid); only the oldest living, allowed one of its lane may start.
Q=$A/queue_$LANE; mkdir -p $Q; K=$Q/$(date +%s%N).$$; echo "$*" >$K; trap 'rm -f "$K"' EXIT
# data/locks/first: while this file exists, waiting jobs matching its regular expression go ahead of the others in their lane.
order(){ local a; if [ -s $A/first ]; then a=$(cd $Q && grep -lE -- "$(cat $A/first)" * 2>/dev/null | sort -n); echo "$a"; ls $Q | sort -n | grep -vxF -- "${a:-none}"; else ls $Q | sort -n; fi; }
first(){ local t p; for t in $(order); do p=${t##*.}; [ "$Q/$t" = "$K" ] && return 0
  kill -0 $p 2>/dev/null || { rm -f "$Q/$t"; continue; }
  if [ -z "$SLOT_SHORT" ] && [ -s $A/prio ] && ! grep -qE -- "$(cat $A/prio)" "$Q/$t" 2>/dev/null; then continue; fi; return 1; done; return 0; }
tree(){ local p; echo "$1"; for p in $(pgrep -P "$1"); do tree "$p"; done; }
while :; do if [ -z "$SLOT_SHORT" ] && [ -s $A/prio ] && ! grep -qE -- "$(cat $A/prio)" <<<"$*"; then sleep 5; continue; fi; first || { sleep 3; continue; }; X=; [ -n "$SLOT_SHORT" ] && [ -z "$(ls $A/queue_12)" ] && [ ! -s $A/prio ] && X=$N; for i in $L $X; do exec 9>$A/slot$i
  if flock -n 9; then
    if [ "$(avail)" -ge $((M+700)) ]; then
      rm -f "$K"; nice -n $((10-$(nice))) "$@" 9>&- & J=$!; S0=$SECONDS
      while kill -0 $J 2>/dev/null; do
        R=0; for p in $(tree $J); do r=$(awk '/RssAnon/{print int($2/1024)}' /proc/$p/status 2>/dev/null); R=$((R+${r:-0})); done
        if [ $R -gt $((M*13/10)) ]; then echo "slot.sh: stopped, job uses $R MB, declared SLOT_MEM=$M" >&2; kill $(tree $J) 2>/dev/null; wait $J; exit 137; fi
        if [ $T -gt 0 ] && [ $((SECONDS-S0)) -gt $T ]; then echo "slot.sh: short lane limit reached" >&2; kill $(tree $J) 2>/dev/null; wait $J; exit 124; fi
        sleep 2; done
      wait $J; exit $?
    fi
    flock -u 9
  fi; done; sleep 5; done
