#!/bin/bash
# look.sh : small pictures of a finished PDF, to look at before it is delivered. They go to data/handover/look.
# look.sh pages FILE.pdf COLS                      all pages small, laid out as the sheet (COLS = pages side by side)
# look.sh crops FILE.pdf COLS PAGE:X:Y ...         the corner where four pages meet (K=column) and details of 950 x 700 at 150 dpi; places: pos.py
# look.sh stored NAME.pdf OUT.jpg PAGE:XMM:YMM ... details of a stored PDF, places in mm on the page
set -e; H="$(cd "$(dirname "$0")" && pwd)"; O="$H/../../data/handover/look"; mkdir -p "$O"; m=$1; f=$2; [ -n "$f" ] || { grep '^# ' "$0"; exit 2; }; T=$(mktemp -d "$O/t.XXXX"); trap 'rm -rf "$T"' EXIT
r(){ pdftoppm -f $1 -l $1 -r 150 -x $2 -y $3 -W $4 -H $5 -png -singlefile "$f" $T/$6 2>/dev/null; }
case $m in
 pages) C=$3; n=$(pdfinfo "$f" | awk '/^Pages/{print $2}'); seq $n | xargs -P $(nproc) -I{} pdftoppm -f {} -l {} -r 14 -png -singlefile "$f" $T/w{} 2>/dev/null; o=$O/$(basename "$f" .pdf)_pages.jpg
  python3 - $T $n $C "$o" <<'P'
import sys; from PIL import Image
T, n, C, o = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; p = [Image.open(f'{T}/w{i+1}.png').convert('RGB') for i in range(n)]; w, h = p[0].size; k = round(28.35*14/72) if n > 1 else 0; R = -(-n//C); s = Image.new('RGB', (C*(w-2*k), R*(h-2*k)))
for i, q in enumerate(p): s.paste(q.crop((k, k, w-k, h-k)), (i % C*(w-2*k), i//C*(h-2*k)))
m = min(1., 1950/s.width, 1500/s.height); s.resize((int(s.width*m), int(s.height*m)), Image.LANCZOS).save(o, quality=92); print(n, 'pages ->', o)
P
  ;;
 crops) C=$3; shift 3; read W Q < <(pdfinfo "$f" | awk '/^Page size/{print int($3*150/72+.5), int($5*150/72+.5)}'); c=${K:-$((C/2))}; B=59; i=0
  r $c $((W-B-475)) $((Q-B-300)) 475 300 k0; r $((c+1)) $B $((Q-B-300)) 475 300 k1; r $((C+c)) $((W-B-475)) $B 475 300 k2; r $((C+c+1)) $B $B 475 300 k3
  for p in "$@"; do IFS=: read a x y <<<$p; r $a $x $y 950 700 d$i; i=$((i+1)); done; o=$O/$(basename "$f" .pdf)_crops.jpg
  python3 - $T $i "$o" <<'P'
import os, sys; from PIL import Image
T, n = sys.argv[1], int(sys.argv[2]); o = Image.new('RGB', (1910, ((n+2)//2)*710), (200, 0, 200))
for i in range(4):
    if os.path.exists(f'{T}/k{i}.png'): o.paste(Image.open(f'{T}/k{i}.png').convert('RGB'), (i % 2*475, i//2*300))
for i in range(n): o.paste(Image.open(f'{T}/d{i}.png').convert('RGB'), ((i+1) % 2*960, (i+1)//2*710))
o.save(sys.argv[3], quality=92); print(sys.argv[3])
P
  ;;
 stored) n=$f; o=$3; shift 3; python3 "$H/store.py" get "$n" $T/f.pdf; f=$T/f.pdf; i=0
  for p in "$@"; do IFS=: read a x y <<<$p; X=$(awk "BEGIN{v=int($x*5.9055)-450;print v<0?0:v}"); Y=$(awk "BEGIN{v=int($y*5.9055)-330;print v<0?0:v}"); r $a $X $Y 900 660 q$(printf %02d $i); i=$((i+1)); done
  python3 - $T "$o" <<'P'
import glob, sys; from PIL import Image
L = sorted(glob.glob(sys.argv[1]+'/q*.png')); n = len(L); c = 3 if n > 4 else 2; W = Image.new('RGB', (908*c-8, 668*((n+c-1)//c)-8), (200, 0, 200))
for i, f in enumerate(L): W.paste(Image.open(f).convert('RGB'), (i % c*908, i//c*668))
W.save(sys.argv[2], quality=92); print(sys.argv[2])
P
  ;;
 *) grep '^# ' "$0"; exit 2;; esac
