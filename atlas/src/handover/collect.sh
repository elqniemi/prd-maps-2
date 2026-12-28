#!/bin/bash
# collect.sh FOLDER [keep] : looks at every PDF of a folder (pages, trim box), stores it under its name, tests the link and deletes the local file when the stored one has the same size (keep: leaves it).
# For a file that is stored already the link stays the same. Needs the settings of store.py. To save disk while a long run writes files, call it now and then.
cd "$(dirname "$0")"; L=${LINKS:-../../data/handover/links.tsv}; [ -d "$1" ] || { sed -n 2,4p "$0"; exit 2; }
for f in "$1"/*.pdf; do [ -f "$f" ] || continue; [ $(($(date +%s)-$(stat -c %Y "$f"))) -ge 10 ] || continue      # still being written
 b=$(basename "$f"); n=$(stat -c %s "$f"); p=$(pdfinfo "$f" 2>/dev/null | awk '/^Pages/{print $2}'); [ -n "$p" ] || { echo "!! $b cannot be read, left there"; continue; }
 old=$(awk -F'\t' -v b="$b" '$2==b{s=$3}END{print s}' "$L" 2>/dev/null); python3 store.py up "$f" >/dev/null || { echo "!! $b not stored"; continue; }
 h=$(awk -F'\t' -v b="$b" '$2==b{u=$5}END{print "url = \"" u "\""}' "$L" | curl -sSI -K - | tr -d '\r' | awk '/^HTTP/{a=$2}tolower($1)=="content-length:"{l=$2}END{print a, l}')
 [ "$h" = "200 $n" ] && { [ "$2" = keep ] || rm -f "$f"; r=ok; } || r="!! the link answers $h"; echo "$(date -u +%H:%M) $b, $p pages, $(pdfinfo -box "$f" 2>/dev/null | awk '/TrimBox/{print $4, $5}') before ${old:--}, now $n: $r"
done
