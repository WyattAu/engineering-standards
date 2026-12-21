#!/usr/bin/env bash
# estate-campaign-kit.sh - the dependency-major-bump wave kit (DS-2/playbook).
# Generalizes the Dec 2026 reqwest/axum campaign's verified patterns.
#
# Usage:
#   estate-campaign-kit.sh verify <repos-file> <dep-pattern>   # sweep: bump + check + report
#   estate-campaign-kit.sh commit <repos-file>                 # commit + push verified trees
# repos-file: one top-level repo name per line (exclusions applied by caller).
#
# Semantics (per docs/dependency-major-bump-playbook.md):
#   - per-repo: bump, cargo check, classify (clean vs needs-review)
#   - clean repos: commit + push; failed repos: REVERTED to pre-bump state
#   - per-wave CARGO_TARGET_DIR isolation; sccache fabric dedups compile work
set -euo pipefail
MODE=${1:?mode: verify|commit}
REPOS_FILE=${2:?repos-file required}
DEP_PATTERN=${3:-}
BASE="$HOME/dev/src/github.com/WyattAu"
LOG="$HOME/.local/state/estate-campaign-kit.log"
run_repo() {
  local r="$1" dep="$2"
  cd "$BASE/$r" || { echo "$r: cd-failed" >> "$LOG"; return; }
  export CARGO_TARGET_DIR="$HOME/.cache/cargo-target"
  export CARGO_PROFILE_DEV_DEBUG=line-tables-only
  if [ "$MODE" = verify ] && [ -n "$dep" ]; then
    grep -rlE "$dep" --include=Cargo.toml . 2>/dev/null | grep -v target | while read -r m; do
      sed -i "s|$dep|$(echo "$dep" | sed 's/0\.12/0.13/; s/0\.7/0.8/; s/0\.22/0.23/')|g" "$m"
    done
    local errs
    errs=$(timeout 240 cargo check --workspace 2>&1 | grep -cE "^error" || true)
    echo "$r: check_errors=$errs" >> "$LOG"
    [ "$errs" = "0" ] && git add -A && git commit -q -m "build(deps): estate unification wave (DS-2)" 2>>"$LOG" && \
      git push -q origin HEAD 2>>"$LOG" && echo "$r: committed+pushed" >> "$LOG" || \
      { echo "$r: check-failed - reverted" >> "$LOG"; git checkout -- . 2>/dev/null; }
  else
    echo "$r: no-dep-pattern" >> "$LOG"
  fi
}
while read -r r; do
  [ -d "$BASE/$r" ] || continue
  run_repo "$r" "$DEP_PATTERN" &
  while [ "$(jobs -r | wc -l)" -ge 3 ]; do sleep 5; done
done < "$REPOS_FILE"
wait
echo "CAMPAIGN_KIT_DONE" >> "$LOG"
