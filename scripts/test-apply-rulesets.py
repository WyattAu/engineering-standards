#!/usr/bin/env python3
"""Self-test for scripts/apply-rulesets.py. No network: the API readers are stubbed."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("apply_rulesets", Path(__file__).with_name("apply-rulesets.py"))
mod = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(mod)

failures = 0


def expect(label, cond):
    global failures
    print(("PASS" if cond else "FAIL"), label)
    if not cond:
        failures += 1


def types(payload):
    return [r["type"] for r in payload["rules"]]


# with measured checks: required checks filled verbatim, merge queue present
mod.latest_check_names = lambda repo: ["quality / ci-audit", "gate / check"]
items = mod.desired_rulesets("x", True)
tier_a = next(i["payload"] for i in items if i["payload"]["name"] == "tier-a-main")
expect("merge queue present with checks", "merge_queue" in types(tier_a))
checks = next(r for r in tier_a["rules"] if r["type"] == "required_status_checks")
expect("only the CI-CORE gate is required", [c["context"] for c in checks["parameters"]["required_status_checks"]] == ["quality / ci-audit"])

# without measured checks: never invent names, drop merge queue
mod.latest_check_names = lambda repo: []
items = mod.desired_rulesets("x", True)
tier_a = next(i["payload"] for i in items if i["payload"]["name"] == "tier-a-main")
expect("no invented checks", "required_status_checks" not in types(tier_a))
expect("no merge queue without checks", "merge_queue" not in types(tier_a))
expect("protection always present", "non_fast_forward" in types(tier_a))

# private repo: merge queue withheld
mod.latest_check_names = lambda repo: ["quality / ci-audit"]
items = mod.desired_rulesets("x", True, private=True)
tier_a = next(i["payload"] for i in items if i["payload"]["name"] == "tier-a-main")
expect("no merge queue when private", "merge_queue" not in types(tier_a))

# non tier-a: only the protection ruleset
items = mod.desired_rulesets("x", False)
expect("non tier-a gets one ruleset", len(items) == 1 and items[0]["payload"]["name"] == "protect-main")

print("FAIL" if failures else "ALL PASS", f"({failures} failures)")
raise SystemExit(1 if failures else 0)
