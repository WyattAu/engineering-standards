#!/usr/bin/env bash
FTHOST=192.168.0.120:3000
TOK=$(cat ~/.config/opencode/keys/forgejo-api)
REPOS="salting text-kit idempotency-kit dsp-spectral sieve-kit"
deadline=$(( $(date +%s) + 7200 ))
while [ $(date +%s) -lt $deadline ]; do
  pending=0; out=""
  for r in $REPOS; do
    st=$(curl -s -m 15 -H "Authorization: token $TOK" "http://$FTHOST/api/v1/repos/wyatt_admin/$r/actions/runs?limit=1" \
      | python3 "$(dirname "$0")/runstat.py" 2>/dev/null
    case "$st" in running*|waiting*|queued*|none*|""*) pending=$((pending+1));; esac
    out="$out  $r: $st\n"
  done
  echo "=== $(date -u +%H:%M) pending=$pending"; printf "$out"
  [ $pending -eq 0 ] && { echo "ALL SETTLED"; exit 0; }
  sleep 120
done
echo "TIMEOUT: 120min reached with pending=$pending"
