#!/bin/bash
# retrace.sh VIEW WIDTH LIGHT SPP EXPOSURE "r_c,r_c,…" : after a small repair of the scene only some tiles of a finished trace are traced again, all others stay.
# The tiles of the first trace must still be there (run.sh with KEEPTILES=1 and -k) and the scene must have been built again with the same camera. Tile r_c covers x = 256 c … and y = 256 r …
# Exposure: line "exposure" in data/tmp_views/VIEW_WIDTH.log. Result: data/tmp_views/fin/VIEW_LIGHT_n.png. Run it through src/common/slot.sh.
A=$(cd "$(dirname "$0")/../../.." && pwd); cd $A; N=$1 D=data/tmp_views/$1_$2 L=$3 S=$4 E=$5 TL=$6; X=${D}_$L; B=${LUMEN:-data/tmp_lumen/target/release/lumen}; mkdir -p data/tmp_views/fin
python3 src/views/mood.py scene $D/scene.json $N; st=$(python3 -c "import json;print(json.load(open('$D/scene.json'))['stamp'])"); sed -i "s/^[0-9a-f]\{16\}/$st/" $X/stamp; rm -f $X/splat.bin; for t in ${TL//,/ }; do rm -f $X/t_$t.bin; done
$B render $D $X --light $L --spp $S --extra 8 --threads ${LT:-3} --tiles $TL && $B resolve $D $X data/tmp_views/fin/${N}_${L}_n.png --light $L $(python3 src/views/mood.py args $N $L) --exp $E
