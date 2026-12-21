#!/usr/bin/env bash
# p3-verify.sh <tag> — full kit verification round (ADR-0035/0036 pipeline).
# Encodes the hand-run sequence: lease -> push main+tag -> tag-verify ->
# flip pilot callers -> settle -> verdict table. Exit 0 = round green.
# Usage: p3-verify.sh kit-fj-v3 [--flip-from kit-fj-v2] [--skip-flip]
set -euo pipefail
TAG=${1:?usage: p3-verify.sh <tag> [--flip-from kit-fj-v2] [--skip-flip]}
FLIP_FROM=${2:-}; SKIP_FLIP=${3:-}
FTHOST=192.168.0.120:3000
TOK=$(cat ~/.config/opencode/keys/forgejo-api)
R="http://wyatt_admin:$TOK@$FTHOST"
EST=~/dev/src/github.com/WyattAu/engineering-standards
PILOTS="salting text-kit idempotency-kit dsp-spectral sieve-kit"

echo "== leases"
repo-lease held engineering-standards >/dev/null 2>&1 || repo-lease acquire engineering-standards 240
cd "$EST"
echo "== push main + $TAG"
git push "$R/wyatt_admin/engineering-standards.git" main
git push "$R/wyatt_admin/engineering-standards.git" "$TAG" 2>/dev/null || git push -f "$R/wyatt_admin/engineering-standards.git" "$TAG"
echo "== tag-verify"
"$EST/scripts/kit-tag-verify.sh" "http://$FTHOST" wyatt_admin/engineering-standards "$TAG" .forgejo/workflows/rust-kit.yml

if [ "$SKIP_FLIP" != "--skip-flip" ]; then
  FROM=${FLIP_FROM#--flip-from=}; FROM=${FROM:-kit-fj-v2}
  for r in $PILOTS; do
    repo-lease held "$r" >/dev/null 2>&1 || repo-lease acquire "$r" 240
    d=~/"dev/src/github.com/WyattAu/$r"
    sed -i "s|@$FROM|@$TAG|" "$d/.forgejo/workflows/quality.yml"
    git -C "$d" add .forgejo && git -C "$d" commit -q -m "ci: caller on $TAG (verification round, depth deep)" || true
    git -C "$d" push -q "$R/wyatt_admin/$r.git" main && git -C "$d" push -q origin main 2>/dev/null || true
    echo "flipped $r -> @$TAG"
  done
fi

echo "== settle (deep lane, up to 120 min)"
"$EST/scripts/p3-settle-wait.sh" 2>/dev/null || bash /tmp/opencode/p3-settle-wait.sh

echo "== verdict"
fail=0
for r in $PILOTS; do
  v=$(curl -s -m 15 -H "Authorization: token $TOK" "http://$FTHOST/api/v1/repos/wyatt_admin/$r/actions/runs?limit=1" \
    | python3 -c 'import json,sys;d=json.load(sys.stdin);run=(d.get("workflow_runs") or [{}])[0];print(run.get("conclusion") or run.get("status"))' 2>/dev/null)
  printf "%-18s %s\n" "$r" "$v"
  [ "$v" = "success" ] || fail=1
done
if [ $fail -eq 0 ]; then
  echo "ROUND GREEN: $TAG verified. Promote: flip pilots to depth auto, p3-fire.sh a b c"
else
  echo "ROUND RED: $fail+ repos not green. Triage via the runs API before promoting."
  exit 1
fi
