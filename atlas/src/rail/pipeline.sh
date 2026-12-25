#!/bin/bash
# full rebuild: route -> geometry -> stations -> elevation -> export -> checks. s = from the stations on, z = from the elevation on, e = export and checks only
cd "$(dirname "$0")"; set -e; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
m=${1:-a}
if [ $m = a ]; then { ./run.sh 2500 python3 route.py > ../../data/raw/rail/route.log 2>&1; ./run.sh 2500 python3 geom.py; }; fi
if [ $m = a -o $m = s ]; then ./run.sh 2500 python3 anchors.py; fi
[ $m = e ] || { ./run.sh 2000 python3 zprep.py; ./run.sh 2600 python3 zsolve.py; }
./run.sh 2400 python3 export.py; ./run.sh 1200 python3 validate.py; ./run.sh 800 python3 candidates.py > /dev/null; ./run.sh 1200 python3 hkcheck.py
