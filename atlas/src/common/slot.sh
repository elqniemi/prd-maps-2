#!/bin/bash
# usage: slot.sh cmd args…   runs cmd in one of 2 machine-wide slots for heavy jobs.
# SLOT_SHORT=1: extra lane for jobs under ~10 min that others wait for (1 at a time, stopped after 15 min).
# data/locks/prio: while this file exists, only commands matching its regular expression (one line) may start in slots 1 and 2.
# SLOT_MEM (MB, default 3000): expected peak. The job starts only when that much + 700 MB is available; a guard stops it if it grows beyond SLOT_MEM*1.3.
A=/home/user/prd-atlas/data/locks; mkdir -p $A; M=${SLOT_MEM:-3000}; L='1 2'; T=0; [ -n "$SLOT_SHORT" ] && L=s && T=900
avail(){ awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo; }
tree(){ local p; echo "$1"; for p in $(pgrep -P "$1"); do tree "$p"; done; }
while :; do if [ -z "$SLOT_SHORT" ] && [ -s $A/prio ] && ! grep -qE -- "$(cat $A/prio)" <<<"$*"; then sleep 5; continue; fi; for i in $L; do exec 9>$A/slot$i
  if flock -n 9; then
    if [ "$(avail)" -ge $((M+700)) ]; then
      nice -n 10 "$@" 9>&- & J=$!; S0=$SECONDS
      while kill -0 $J 2>/dev/null; do
        R=0; for p in $(tree $J); do r=$(awk '/RssAnon/{print int($2/1024)}' /proc/$p/status 2>/dev/null); R=$((R+${r:-0})); done
        if [ $R -gt $((M*13/10)) ]; then echo "slot.sh: stopped, job uses $R MB, declared SLOT_MEM=$M" >&2; kill $(tree $J) 2>/dev/null; wait $J; exit 137; fi
        if [ $T -gt 0 ] && [ $((SECONDS-S0)) -gt $T ]; then echo "slot.sh: short lane limit reached" >&2; kill $(tree $J) 2>/dev/null; wait $J; exit 124; fi
        sleep 2; done
      wait $J; exit $?
    fi
    flock -u 9
  fi; done; sleep 5; done
