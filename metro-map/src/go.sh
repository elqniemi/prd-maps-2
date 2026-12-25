#!/bin/bash
# go.sh [iterations]: render + pdf, day and night edition (OPENONLY=1: without planned lines)
D=$(cd "$(dirname "$0")/../data" && pwd); S=""; [ -n "$OPENONLY" ] && S=_open
for k in 1 2 3 4 5; do python3 render.py ${1:-11e6} > $D/render$S.log 2>&1 && break; sleep 20; done; tail -n +4 $D/render$S.log | cut -c1-2500; for s in "$S" ${S}_night; do rm -f $D/map$s.pdf; for k in 1 2 3 4 5 6 7 8; do node pdf.js $D $s 2>/dev/null && break; echo retry $s; sleep 15; done; done
