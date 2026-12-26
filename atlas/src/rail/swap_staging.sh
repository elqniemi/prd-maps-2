#!/bin/bash
# puts data/staging_rail in place of the published rail files, only if those are still the ones the staging was made from
set -e; cd "$(dirname "$0")/../../data/derived"; T=../staging_rail; F="rail_verts.npy rail_vattr.npy rail_phys.npy rail_phys_attr.npy rail.json"
sha256sum -c --quiet $T/base.sha256 || { echo "published files changed since the staging was made: nothing done"; exit 1; }
[ "$1" = check ] && { echo "ready to swap"; exit 0; }
for f in $F; do cp $T/$f $f.tmp; done; for f in $F; do mv $f.tmp $f; done; ls -l --time-style=+%T $F
