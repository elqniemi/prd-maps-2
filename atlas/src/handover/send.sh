#!/bin/bash
# send.sh NAME STATE.json : sends one package to the private storage, then reads it back once in full as a stream (nothing is kept here) and compares SHA-256.
# Start it again after a stop: finished parts are kept. NEW=1 starts over (after a new index).
# From the environment, never from a file here: PACK_URL (https address of the service), PACK_SECRET (upload key), PACK_DL (download password).
# LINKS=FILE (optional): a line "time, name, size, SHA-256, link" is added there, the form that fetch.py reads. The link holds the password: keep this file out of every package and of git.
set -e -o pipefail; cd "$(dirname "$0")/../.."; n=$1; s=$2; [ -n "$n" ] && [ -f "$s" ] || { sed -n 2,5p "$0"; exit 2; }
: "${PACK_URL:?}" "${PACK_SECRET:?}" "${PACK_DL:?}"; export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1; w=$(mktemp -d "$(dirname "$s")/send.XXXX"); trap 'rm -rf "$w"' EXIT
nice -n 5 python3 src/pack/pack.py send "$s" --to http --key "$n.zip" --work "$w" --skip ${NEW:+--new} | grep -vE '^part [0-9]*[1-9],'
nice -n 5 python3 src/pack/pack.py check "$s" --to http --key "$n.zip" | tail -4
python3 - "$n.zip" "$s" <<'P'
import json, os, sys, time, urllib.parse
n, s = sys.argv[1:]; d = [json.loads(l) for l in open(s+'.journal') if '"done"' in l][-1]
print('STORED', n, d['size'], 'bytes, SHA-256', d['sha'], time.strftime('%F %T UTC', time.gmtime()))
if os.environ.get('LINKS'): open(os.environ['LINKS'], 'a').write('\t'.join([time.strftime('%F %T', time.gmtime()), n, str(d['size']), d['sha'], f"{os.environ['PACK_URL'].rstrip('/')}/d/{urllib.parse.quote(n)}?t={urllib.parse.quote(os.environ['PACK_DL'])}"])+'\n')
P
