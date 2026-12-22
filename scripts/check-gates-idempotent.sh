#!/usr/bin/env bash
# check-gates-idempotent: every READ-ONLY gate run twice yields identical
# output (the idempotency contract, item 64). A gate whose output changes
# between identical runs is stateful and cannot be trusted as a gate.
set -uo pipefail
cd "$(dirname "$0")/.."
fail=0
for gate in "python3 scripts/check-adr.py" \
            "python3 scripts/check-doc-style.py README.md AGENTS.md" \
            "python3 scripts/estate-yaml-lint.py estate.yml" \
            "python3 scripts/check-layers-graph.py" \
            "python3 scripts/check-typosquat.py"; do
  first=$($gate 2>&1 | sort)
  second=$($gate 2>&1 | sort)
  if [ "$first" != "$second" ]; then
    echo "FAIL (not idempotent): $gate"
    diff <(echo "$first") <(echo "$second") | head -6
    fail=1
  else
    echo "idempotent: $gate"
  fi
done
exit $fail
