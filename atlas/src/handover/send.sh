#!/bin/bash
# send.sh NAME STATE.json : sends one package to the private storage, then reads it back once in full as a stream (nothing is kept here) and compares SHA-256.
# It waits while the disk is short. Start it again after a stop: finished parts are kept. Exit code 0 only after STORED. NEW=1 starts over (after a new index).
# From the environment, never from a file here: PACK_URL (https address of the service), PACK_SECRET (upload key), PACK_DL (download password).
# LINKS=FILE (optional): a line "time, name, size, SHA-256, link" is added there, the form that fetch.py reads. The link holds the password: keep this file out of every package and of git.
set -e -o pipefail; cd "$(dirname "$0")/../.."; n=$1; s=$2; [ -n "$n" ] && [ -f "$s" ] || { sed -n 2,5p "$0"; exit 2; }
: "${PACK_URL:?}" "${PACK_SECRET:?}" "${PACK_DL:?}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; w=$(mktemp -d "$(dirname "$s")/send.XXXX"); trap 'rm -rf "$w"' EXIT
export PACK_WAIT=1      # with less than MIN_FREE_MB (5000) MB free it waits and looks again every 30 s
stop(){ echo "STOPPED $n: $1 ended with $2. The same command goes on after the last part." >&2; exit $2; }
nice -n 5 python3 src/pack/pack.py send "$s" --to http --key "$n.zip" --work "$w" --skip ${NEW:+--new} > >(grep --line-buffered -vE '^part [0-9]*[1-9],') || stop sending $?
nice -n 5 python3 src/pack/pack.py check "$s" --to http --key "$n.zip" > >(tail -4) || stop "reading back" $?
python3 - "$n.zip" "$s" <<'P'
import json, os, sys, time, urllib.parse
n, s = sys.argv[1:]; d = [json.loads(l) for l in open(s+'.journal') if '"done"' in l][-1]
print('STORED', n, d['size'], 'bytes, SHA-256', d['sha'], time.strftime('%F %T UTC', time.gmtime()))
if os.environ.get('LINKS'): open(os.environ['LINKS'], 'a').write('\t'.join([time.strftime('%F %T', time.gmtime()), n, str(d['size']), d['sha'], f"{os.environ['PACK_URL'].rstrip('/')}/d/{urllib.parse.quote(n)}?t={urllib.parse.quote(os.environ['PACK_DL'])}"])+'\n')
P
