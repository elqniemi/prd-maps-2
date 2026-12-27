#!/bin/bash
# make.sh viewer    the offline viewer from the tiles that exist; run again when more tiles are there. Printed sheets: finals.sh
R=/home/user/prd-atlas/src/carto/run.sh; set -e
case $1 in viewer) $R viewer/build.py tiles city wall wall_far overview; $R viewer/build.py coarse; $R viewer/build.py labels all; $R viewer/build.py stations; $R viewer/build.py fonts; $R viewer/build.py app;; esac
