#!/bin/bash
# Rebuild of the ground layers in the right order (about 5 min, up to 3 GB: not beside another heavy job).  all.sh <osm.pbf> [skip-areas]
set -e; cd /home/user/prd-atlas; P="nice -n 10 python3 -W ignore src/ground"
[ "$2" = skip-areas ] || { $P/build.py areas; }
$P/build.py lines; $P/build.py bridges points
[ "$2" = skip-areas ] || $P/hkstreet.py
$P/hkmerge.py lines; $P/gradefix.py; $P/detail.py "$1" lines areas points; $P/hkmerge.py points
python3 src/ground/gendoc.py
