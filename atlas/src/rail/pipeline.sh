#!/bin/bash
# full rebuild: route -> geometry -> stations -> elevation -> export -> checks. s = from the stations on, z = from the elevation on, e = export and checks only
cd "$(dirname "$0")"; set -e; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
m=${1:-a}
if [ $m = a ]; then { ./run.sh 2500 python3 route.py > ../../data/raw/rail/route.log 2>&1; ./run.sh 2500 python3 geom.py; rm -f ../../data/raw/rail/geom0.pkl; ./run.sh 1500 python3 unstack.py; }; fi
if [ $m = a -o $m = s ]; then ./run.sh 2500 python3 anchors.py; fi
[ $m = e ] || { R=../../data/raw/rail; if [ ! -f $R/tilelevels.json ] || [ $R/geom.pkl -nt $R/tilelevels.json ] || [ $R/lsd3d/state.json -nt $R/tilelevels.json ] || [ tiledeck.py -nt $R/tilelevels.json ]; then SLOT_SHORT=1 SLOT_MEM=3300 ../common/slot.sh python3 tiledeck.py levels > /dev/null; SLOT_SHORT=1 SLOT_MEM=3300 ../common/slot.sh python3 tiledeck.py; fi; ./run.sh 2000 python3 zprep.py; ./run.sh 2600 python3 zsolve.py; }
./run.sh 2400 python3 export.py; ./run.sh 1500 python3 stopfix.py; ./run.sh 1500 python3 addlink.py ../../data/derived ../../data/derived; ./run.sh 800 python3 tunnelfix.py ../../data/derived ../../data/derived; ./run.sh 1200 python3 validate.py; ./run.sh 800 python3 candidates.py > /dev/null; ./run.sh 1200 python3 hkcheck.py; ./run.sh 1500 python3 steep.py; ./run.sh 1200 python3 overlap.py > ../../data/raw/rail/overlap.txt; head -1 ../../data/raw/rail/overlap.txt
