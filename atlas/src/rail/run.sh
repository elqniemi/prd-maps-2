#!/bin/bash
# run.sh <peak MB> cmd…: short lane of slot.sh (others wait for rail.json), retried when the kernel or the guard stops the job
export SLOT_SHORT=1 SLOT_MEM=$(( $1 > 2600 ? 2600 : $1 )); shift
for k in 1 2 3; do "$(dirname "$0")/../common/slot.sh" "$@"; r=$?; [ $r -eq 137 ] || exit $r; echo "stopped for memory, retry $k" >&2; sleep 15; done; exit 137
