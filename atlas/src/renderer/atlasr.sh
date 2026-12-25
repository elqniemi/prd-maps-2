#!/bin/bash
# run the renderer (build once with: cargo build --release)
exec nice -n 10 /home/user/prd-atlas/data/tmp_renderer/target/release/atlasr "$@"
