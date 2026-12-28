#!/bin/bash
# scene.sh VIEW WIDTH : builds the scene of a view anew and runs the checks that come before every final
A=$(cd "$(dirname "$0")/../../.." && pwd); cd $A; N=$1; T=data/tmp_views; D=$T/$1_$2; rm -rf $D ${D}_night ${D}_day; mkdir -p $D; python3 src/views/mood.py views $T/views_$N.json
SLOT_MEM=2800 src/common/slot.sh python3 src/lumen/build_scene.py $T/views_$N.json $N $D --w $2 > $D.log 2>&1 && touch $D/ok || { echo "BUILD FAILED"; tail -n 3 $D.log; exit 1; }
python3 src/views/mood.py scene $D/scene.json $N; python3 src/views/sign_check.py $D | tail -n 12; python3 src/views/board_check.py $N $D | tail -n 6; python3 src/views/tools/visible_signs.py $N $2
