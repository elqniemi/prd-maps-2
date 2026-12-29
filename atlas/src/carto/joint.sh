# joint.sh : corrected names and exchanged tiles in stored files of the wall, one read and one write per file (repic.py, relabel.py)
#   bash joint.sh blocks SECTION NIGHT [ROWS]       SECTION 1 to 5, NIGHT 0 or 1: the changed picture blocks of all seven editions -> data/tmp_carto/joint/sectionS_N_ROWS
#       needs: old tiles of the section in out/tiles/wall and wall_far (which: need.py), new ones in data/tmp_renderer/newtiles/{wall_sS,wall_far} with table_*.json
#   bash joint.sh file STORED.pdf OUT.pdf     one stored file (its name says section, light and edition); nothing is written unless names and pictures of the stored file are found exactly as expected
#       needs: the blocks, data/tmp_carto/oldlists/wall.*.jsonl (name lists the stored files were made with), data/tmp_carto/sheets/wall/labels.jsonl (names of today)
#   bash joint.sh drop SECTION NIGHT          the blocks go
#       JOINT_EDITIONS=L1,L0 makes only the blocks of these editions (mode, 1 with and 0 without planned lines)
#       JOINT_LIST=old or mid tries that list first: mid for the L files without planned lines that were renewed on 28 December (sections 1 to 5 by day, 1 and 2 by night), old for all others
# prints FILE … (written), NO CHANGE (the stored file is right as it is) or STOP (last lines say why). About 2.5 GB memory.
H=$(cd "$(dirname "$0")" && pwd); T=$H/../../data/tmp_carto; J=$T/joint; mkdir -p $J
case $1 in
blocks) s=$2; n=$3; python3 $H/manifest.py wall wall_far; (cd $H && python3 overlay.py $J/overlay$s $(for q in wall_s$((s-1)) wall_s$s wall_s$((s+1)) wall_far; do [ -e $T/../tmp_renderer/newtiles/table_$q.json ] && echo $q; done)) || exit 1
 for r in ${4:-ABC DEFG}; do d=$J/section${s}_${n}_$r; rm -rf "$d"; bash $H/run.sh repic.py wall $n ${JOINT_EDITIONS:-L1,L0,R1,R0,R01,R00,RX1} @$J/overlay$s/cells.txt $r $J/overlay$s/layers.json $d $((3*s-2))-$((3*s)) || exit 1; done;;
file) b=$(basename "$2"); s=$(echo $b | sed -E 's/.*section([0-9]).*/\1/'); case $b in *night*) n=1;; *) n=0;; esac; case $b in *1of2*) r=ABC;; *) r=DEFG;; esac      # first file: panel rows A to C, second: D to G
 for l in ${JOINT_LIST:+$T/oldlists/wall.$JOINT_LIST.jsonl} $T/oldlists/wall.*.jsonl; do o=$(bash $H/run.sh relabel.py "$2" $l "$3" $J/section${s}_${n}_$r 2>&1); echo "$o" | grep -q "^FILE\|NO CHANGE" && break; echo "$o" | grep "nothing written\|rror"; done
 echo "$o" | grep -v -i "xcept\|fontconfig"; echo "$o" | grep -q "^FILE\|NO CHANGE" || { echo "STOP $b"; exit 1; };;
drop) rm -rf "$J/section$2_$3_ABC" "$J/section$2_$3_DEFG";;
*) sed -n '2,/^H=/p' "$0" | grep '^#'; exit 1;; esac
