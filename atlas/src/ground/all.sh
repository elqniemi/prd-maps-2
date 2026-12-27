#!/bin/bash
# Rebuild of the ground layers in the right order (about 5 min, up to 4.3 GB: run it through src/common/slot.sh with SLOT_MEM=4300).  all.sh <osm.pbf> [skip-areas | skip-hkstreet]  (skip-areas leaves out both)
set -e; cd /home/user/prd-atlas; P="nice -n 10 python3 -W ignore src/ground"
[ "$2" = skip-areas ] || { $P/build.py areas; }
$P/build.py lines; $P/build.py bridges points
[ -n "$2" ] || $P/hkstreet.py
$P/hkmerge.py lines; $P/gradefix.py; $P/detail.py "$1" lines areas points; $P/hkmerge.py points; $P/windfix.py write
python3 src/ground/gendoc.py
# after buildings and landmark models: harbours.py; portboxes.py; ports.py write
# last, after edge.py merge and the buildings: ponds.py write, ponds.py swap (fish farms, yards, dry docks; needs both table sets and starts from the tables without its own rows), then pond_tiles.py
