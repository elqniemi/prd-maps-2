#!/bin/bash
# Build for long runs: link-time optimisation. build_fast.sh OUT. The pictures are the same as from a plain build (test: bench.py diff).
A=/home/user/prd-atlas; T=$A/data/tmp_renderer; O=${1:-$T/atlasr_fast}; cd $A/src/renderer; export CARGO_INCREMENTAL=0
CARGO_TARGET_DIR=$T/ftarget nice -n 5 cargo build --profile final -j${2:-2} || exit 1
cp $T/ftarget/final/atlasr $O; ls -la $O; echo FAST_DONE
