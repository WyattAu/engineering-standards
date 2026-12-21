#!/usr/bin/env bash
# settle waiter: poll the latest run per repo until all complete or 120 min.
FTHOST=192.168.0.120:3000
TOK=$(cat ~/.config/opencode/keys/forgejo-api)
HERE=$(cd "$(dirname "$0")" && pwd)
REPOS="salting text-kit idempotency-kit dsp-spectral sieve-kit"
deadline=$(( $(date +%s) + 7200 ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  pending=0
  for r in $REPOS; do
    st=$(curl -s -m 15 -H "Authorization: token $TOK" "http://$FTHOST/api/v1/repos/wyatt_admin/$r/actions/runs?limit=1" | python3 "$HERE/runstat.py" 2>/dev/null)
    case "$st" in
      running*|waiting*|queued*|none*|"") pending=$((pending+1)) ;;
    esac
    printf '  %s: %s\n' "$r" "$st"
  done
  echo "=== $(date -u +%H:%M) pending=$pending"
  [ "$pending" -eq 0 ] && { echo "ALL SETTLED"; exit 0; }
  sleep 120
done
echo "TIMEOUT after 120 min: pending=$pending"
