#!/bin/bash
# rerun a resumable step while it gets killed for lack of memory on the shared machine
for i in 1 2 3; do nice -n 10 "$@"; c=$?; [ $c -ne 137 ] && exit $c; echo "killed, resume"; sleep 45; done
