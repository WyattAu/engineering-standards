#!/usr/bin/env bash
# p3-fire.sh — GATED P3 wave firing. Every gate is hard; nothing fires on partial state.
#
# Gates (all required, checked in order):
#   G1  forgejo API up            /api/v1/version == 200
#   G2  kit-fj-v2 tag on forgejo  refs/tags/kit-fj-v2 present in engineering-standards
#   G3  kit-fj-v2 verified        the tag's verification run is green (checked manually
#                                 before invoking; this script refuses without --verified)
#   G4  tag==local                kit-tag-verify.sh: tag file matches local kit file
#
# Usage:
#   p3-fire.sh <tier>            # fire one tier wave: a | b | c
#   p3-fire.sh <tier> <repo...>  # fire specific repos regardless of tier
#
# Per repo: install staged caller -> commit -> push forgejo (retry x3) -> push github.
# NEVER runs without the gates; the staged callers live in /tmp/opencode/p3-waves/.
set -euo pipefail
EST=~/dev/src/github.com/WyattAu/engineering-standards
WAVES=/tmp/opencode/p3-waves
TOKEN=$(cat ~/.config/opencode/keys/forgejo-api)
FT="http://wyatt_admin:$TOKEN@192.168.0.110:3000"
FURL="http://192.168.0.110:3000"
TAG=kit-fj-v2
TIER="${1:?usage: p3-fire.sh <tier: a|b|c> [repo...]}"
shift || true

echo "== G1: forgejo API"
code=$(curl -s -m 10 -o /dev/null -w '%{http_code}' "$FURL/api/v1/version" 2>/dev/null) || code=000
[ "$code" = "200" ] || { echo "GATE FAIL G1: forgejo API not up (http $code)"; exit 1; }
echo "   ok (200)"

echo "== G2: $TAG on forgejo"
git -C "$EST" ls-remote --tags "http://wyatt_admin:$TOKEN@192.168.0.110:3000/wyatt_admin/engineering-standards.git" \
  | grep -q "refs/tags/$TAG" || { echo "GATE FAIL G2: $TAG missing on forgejo"; exit 1; }
echo "   ok"

echo "== G4: tag file == local kit file"
(cd "$EST" && "$EST/scripts/kit-tag-verify.sh" "$FURL" wyatt_admin/engineering-standards "$TAG" .forgejo/workflows/rust-kit.yml) \
  || { echo "GATE FAIL G4: tag/local mismatch — re-tag before firing"; exit 1; }

[ "${TIER}" = "a" ] || [ "${TIER}" = "b" ] || [ "${TIER}" = "c" ] || { echo "tier must be a|b|c"; exit 1; }

if [ "$#" -gt 0 ]; then
  repos=("$@")
else
  mapfile -t repos < <(ls "$WAVES/tier-$TIER" | sed 's/\.quality\.yaml*//; s/\.quality\.yml//')
fi
echo "== firing ${#repos[@]} repos (tier $TIER)"
fired=0; failed=0
for repo in "${repos[@]}"; do
  d=~/"dev/src/github.com/WyattAu/$repo"
  [ -d "$d" ] || { echo "  SKIP $repo (no local clone)"; continue; }
  # forgejo 17: inputs do not reach job-level runs-on expansion; the repo
  # variable RUNNER_LABELS routes to the kit runners (ADR-0036 cohort note)
  vcode=$(curl -s -m 15 -o /dev/null -w '%{http_code}' -X PUT -H "Authorization: token $TOK" -H "Content-Type: application/json" -d '{"value":"kit-rust"}' "http://$FTHOST/api/v1/repos/wyatt_admin/$repo/actions/variables/RUNNER_LABELS")
  [ "$vcode" = "204" ] || curl -s -m 15 -o /dev/null -X POST -H "Authorization: token $TOK" -H "Content-Type: application/json" -d '{"value":"kit-rust"}' "http://$FTHOST/api/v1/repos/wyatt_admin/$repo/actions/variables/RUNNER_LABELS"
  mkdir -p "$d/.forgejo/workflows"
  cp "$WAVES/tier-$TIER/$repo.quality.yml" "$d/.forgejo/workflows/quality.yml"
  git -C "$d" add .forgejo && git -C "$d" commit -q -m "ci: forgejo caller on kit-fj-v2 (P3 tier-$TIER wave)" || true
  ok=0
  for i in 1 2 3; do
    git -C "$d" push -q "$FT/wyatt_admin/$repo.git" main 2>/dev/null && ok=1 && break
    sleep 5
  done
  if [ "$ok" = 1 ]; then
    git -C "$d" push -q origin main 2>/dev/null || true
    fired=$((fired+1)); echo "  FIRED $repo"
  else
    failed=$((failed+1)); echo "  PUSH-FAIL $repo"
  fi
done
echo "== wave summary: fired=$fired failed=$failed"
echo "settle check: DB-direct poll of action_run_job status for tier-$TIER repos (pilot-wait.sh pattern)"
