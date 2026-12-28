#!/bin/bash
# crop.sh VIEW WIDTH LIGHT SPP EXPOSURE x,y,w,h : one part of a view at the scale of the final (the scene must stand in data/tmp_views). The tiles stay and are used by the final. Result: data/tmp_views/check/VIEW_LIGHT_crop.png. Run it through src/common/slot.sh.
A=$(cd "$(dirname "$0")/../../.." && pwd); cd $A; N=$1 D=data/tmp_views/$1_$2 L=$3 S=$4 E=$5 Q=$6; X=${D}_$L; B=${LUMEN:-data/tmp_lumen/target/release/lumen}; mkdir -p data/tmp_views/check
T=$(python3 -c "
x,y,w,h=map(int,'$Q'.split(',')); print(','.join(f'{r}_{c}' for r in range(y//256,(y+h-1)//256+1) for c in range(x//256,(x+w-1)//256+1)))")
python3 src/views/mood.py scene $D/scene.json $N; $B render $D $X --light $L --spp $S --extra 8 --threads ${LT:-3} --tiles $T && $B resolve $D $X data/tmp_views/check/${N}_${L}_crop.png --light $L $(python3 src/views/mood.py args $N $L) --exp $E --crops $Q
