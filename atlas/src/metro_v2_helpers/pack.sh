#!/bin/bash
set -e
M=${V2_WORK%/}; O=${V2_OUT%/}; B=$O/src
mkdir -p $B/src $B/data $B/fonts
for f in net geo layout octi_poly trk edit edit_sz edit_rest edit_fix solve_e solve2 field backdrop cells labels panels palette render netjson check netcheck osmpos back diffv1; do cp $M/src/$f.py $B/src/; done
cp $M/src/{go.sh,crop.sh,tiles.sh,pdf.js} $B/src/; cp $M/README.md $B/README.md; cp $M/fonts/*.ttf $B/fonts/
for f in lay_v1.json lay_e.json lay_s.json lay_e2.json lay.json backdrop.pkl cells.json cells.npz points.json ras.npz ext.json ov_division_area.parquet names.json names_out.json label_pins.json; do cp $M/data/$f $B/data/; done
sed -i "s#^D='$M/data/'#D=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../data/'#; s#^F='$M/fonts/'#F=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../fonts/'#" $B/src/*.py
sed -i "s#$M/data#\$(cd \"\$(dirname \"\$0\")/../data\" \&\& pwd)#" $B/src/*.sh
sed -i "s#'\$(cd[^']*'#os.path.join(os.getcwd(),'../data/')#; s#^import sys\$#import sys,os#" $B/src/tiles.sh
sed -i "s#open('$O/network.json','w')#open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../../network.json','w')#" $B/src/netjson.py
cp $M/data/map.pdf $O/prd-rail-map-with-planned-A0.pdf; cp $M/data/map_open.pdf $O/prd-rail-map-open-and-construction-A0.pdf
cp $M/data/map_night.pdf $O/prd-rail-map-with-planned-night-A0.pdf; cp $M/data/map_open_night.pdf $O/prd-rail-map-open-and-construction-night-A0.pdf
cp $M/data/full.png $O/prd-rail-map-with-planned-preview.png; cp $M/data/full_open.png $O/prd-rail-map-open-and-construction-preview.png
cp $M/data/full_night.png $O/prd-rail-map-with-planned-night-preview.png; cp $M/data/full_open_night.png $O/prd-rail-map-open-and-construction-night-preview.png
grep -rln "$M" $B/src $B/README.md || echo "no private paths"
for p in $O/*.pdf; do echo $p; pdfinfo $p | grep -E "Pages|Page size"; done
