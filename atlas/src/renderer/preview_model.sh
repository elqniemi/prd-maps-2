#!/bin/bash
# preview_model.sh <slug|path.npz> out.png [heading 12] [elev 35] [size_px 1100] [ve 1.0]
A=/home/user/prd-atlas; m="$1"; [ -f "$m" ] || m="$A/data/models/$1"; [ -f "$m" ] || m="$m.npz"; shift
B=$A/data/tmp_renderer/target/release/atlasr; [ -x "$B" ] || (cd $A/src/renderer && nice cargo build --release -j2)
exec nice -n 10 "$B" preview "$m" "$@"
