#!/bin/bash
# profile guided build. usage: build.sh <target dir> [training scene.scn ...]
set -e; cd "$(dirname "$0")"; T=$1; shift; export CARGO_TARGET_DIR=$T
if [ $# -gt 0 ]; then
  P=$T/pgo; rm -rf "$P"; mkdir -p "$P"; B="-Ctarget-cpu=native"
  RUSTFLAGS="$B -Cprofile-generate=$P" CARGO_TARGET_DIR=$T/gen cargo build --release -q
  for s in "$@"; do "$T/gen/release/stnrt" "$s" "$P/x.rgba" 2; done; rm -f "$P/x.rgba"
  "$(rustc --print sysroot)/lib/rustlib/x86_64-unknown-linux-gnu/bin/llvm-profdata" merge -o "$P/all.profdata" "$P"/*.profraw
  RUSTFLAGS="$B -Cprofile-use=$P/all.profdata" cargo build --release -q; rm -rf "$P"/*.profraw "$T/gen"
else cargo build --release -q; fi
