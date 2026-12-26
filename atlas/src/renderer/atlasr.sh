#!/bin/bash
# run the renderer: the frozen build of the long runs, or your own one (cd src/renderer; cargo build --release) with BIN=…/target/release/atlasr
exec nice -n 10 ${BIN:-/home/user/prd-atlas/data/tmp_renderer/atlasr_final} "$@"
