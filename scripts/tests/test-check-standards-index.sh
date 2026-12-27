#!/usr/bin/env bash
# Seeded-violation tests for scripts/check-standards-index.py: a gate that
# cannot fail is not a gate. Builds fixture indexes in a temp dir and asserts
# the checker's verdicts.
# Usage: bash scripts/tests/test-check-standards-index.sh
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd)
CHK="$REPO/scripts/check-standards-index.py"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
PASS=0 FAILS=0
D=""

ok()  { PASS=$((PASS + 1)); }
bad() { FAILS=$((FAILS + 1)); echo "FAIL: $*"; }

new_case() { D="$TMP/$1"; mkdir -p "$D"; }

run_case() { # name want_rc pattern
  local name=$1 want=$2 pat=${3:-}
  local out rc
  out=$(python3 "$CHK" "$D/STANDARDS-INDEX.md" 2>&1); rc=$?
  if [ "$rc" -ne "$want" ]; then
    bad "$name: exit $rc, want $want. $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"
    return
  fi
  if [ -n "$pat" ] && ! printf '%s' "$out" | grep -qF "$pat"; then
    bad "$name: missing '$pat'. $(printf '%s' "$out" | tail -2 | tr '\n' ' ')"
    return
  fi
  ok
}

HEADER='
## Totals

| Metric | Value |
|---|---|
| Concerns listed | 1 |
| With a standard | 1 |
| With a machine check | 0 |
| Gated | 0 |
| Advisory | ADVICE |
| Declared only | 0 |
| No standard | 0 |

## Quality

| Concern | Standard | Requirements | Gate | Enforcement | Adoption |
|---|---|---|---|---|---|
'

# 1 clean index passes (needs an existing standard file with a Status stamp)
new_case clean
printf '# A standard\n\n> **Status: CURRENT (v1.0.0).**\n' > "$D/docs-standard.md"
printf '%s| Thing | docs-standard.md | X-1 | none | advisory | 0 (2026-12-27) |\n' "$HEADER" | sed 's/ADVICE/1/' > "$D/STANDARDS-INDEX.md"
run_case clean 0 "0 findings"

# 2 totals mismatch fails
new_case totals
printf '# A\n\n> **Status: CURRENT.**\n' > "$D/docs-standard.md"
printf '%s| Thing | docs-standard.md | X-1 | none | advisory | 0 (2026-12-27) |\n' "$HEADER" | sed 's/ADVICE/2/' > "$D/STANDARDS-INDEX.md"
run_case totals 1 "totals: Advisory says 2, rows produce 1"

# 3 missing standard path fails
new_case missing
printf '%s| Thing | docs/NOPE.md | X-1 | none | advisory | 0 (2026-12-27) |\n' "$HEADER" > "$D/STANDARDS-INDEX.md"
run_case missing 1 "standard path missing: docs/NOPE.md"

# 4 bogus enforcement fails
new_case bogus
printf '# A\n\n> **Status: CURRENT.**\n' > "$D/docs-standard.md"
printf '%s| Thing | docs-standard.md | X-1 | none | mandatory | 0 (2026-12-27) |\n' "$HEADER" > "$D/STANDARDS-INDEX.md"
run_case bogus 1 "enforcement 'mandatory' not in"

# 5 gated without a standard fails
new_case gatednone
printf '%s| Thing | none | X-1 | none | gated | 0 (2026-12-27) |\n' "$HEADER" > "$D/STANDARDS-INDEX.md"
run_case gatednone 1 "gated without a standard"

# 6 standard without a Status stamp fails (ADR-0053 header check)
new_case nostamp
printf '# A\n' > "$D/docs-standard.md"
printf '%s| Thing | docs-standard.md | X-1 | none | advisory | 0 (2026-12-27) |\n' "$HEADER" > "$D/STANDARDS-INDEX.md"
run_case nostamp 1 "has no Status stamp (SM-2)"

# 7 gated with gate none fails
new_case gatednogate
printf '# A\n\n> **Status: CURRENT.**\n' > "$D/docs-standard.md"
printf '%s| Thing | docs-standard.md | X-1 | none | gated | 0 (2026-12-27) |\n' "$HEADER" > "$D/STANDARDS-INDEX.md"
run_case gatednogate 1 "gated without an estate gate"

echo "test-check-standards-index: $PASS passed, $FAILS failed"
[ "$FAILS" -eq 0 ]
