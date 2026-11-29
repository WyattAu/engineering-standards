#!/usr/bin/env python3
"""Self-test for check-budgets.parse_budget_lines: grammar, comments, caps."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("check_budgets", HERE / "check-budgets.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
parse_budget_lines = _mod.parse_budget_lines

GOOD = """
# comment line
hot-path-iter max_allocs=0 max_live_bytes=0
ring-new max_allocs=1
uncapped max_allocs=18446744073709551615 max_live_bytes=18446744073709551615
"""

BAD_NAME_ONLY = "just-a-name\n"
BAD_KV = "x max_allocs=nope\n"
BAD_KEY = "x bogus=1\n"


def main() -> int:
    assert parse_budget_lines(GOOD, "good.budget") == [], parse_budget_lines(GOOD, "good.budget")
    assert len(parse_budget_lines(BAD_NAME_ONLY, "a")) == 1, "capless name must error"
    assert len(parse_budget_lines(BAD_KV, "a")) >= 1, "non-numeric cap must error"
    assert len(parse_budget_lines(BAD_KEY, "a")) >= 1, "unknown key must error"
    empty = parse_budget_lines("", "empty")
    assert empty == [], "empty file is well-formed"
    commented = parse_budget_lines("# only a comment\n", "c")
    assert commented == []
    print("check-budgets self-test: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
