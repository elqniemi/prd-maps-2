#!/bin/bash
# crop.sh name x y w h(mm) dpi
D=$(cd "$(dirname "$0")/../data" && pwd); r=${6:-170}; k() { python3 -c "print(int($1*$r/25.4))"; }
pdftoppm -r $r -x $(k $2) -y $(k $3) -W $(k $4) -H $(k $5) -png -singlefile $D/map${SFX}.pdf $D/c${SFX}_$1
