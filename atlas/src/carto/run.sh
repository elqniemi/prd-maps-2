#!/bin/bash
# usage: run.sh script.py args…   python with the drawing library (skia) from data/tmp_carto; setup.sh installs it
A=/home/user/prd-atlas; export LD_LIBRARY_PATH=$A/data/tmp_carto/lib PYTHONPATH=$A/data/tmp_carto/py:$A/src/common NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_CACHE_DIR=$A/data/tmp_carto/nb
S=$1; shift; N=10; [ "$(nice)" -ge 10 ] && N=0; exec nice -n $N python3 $A/src/carto/$S "$@" 2> >(grep -v ontconfig >&2)
