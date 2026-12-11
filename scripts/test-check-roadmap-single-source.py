#!/usr/bin/env python3
"""Self-test for check-roadmap-single-source.py (house pattern: scripts ship
their own tests). Builds throwaway trees and asserts pass/fail cases."""

import importlib.util
import sys
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "checker", Path(__file__).with_name("check-roadmap-single-source.py")
)
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def tree(files: dict[str, str]) -> Path:
    root = Path(tempfile.mkdtemp())
    (root / "docs").mkdir()
    for name, body in files.items():
        (root / "docs" / name).write_text(body)
    return root


def expect(name: str, root: Path, ok: bool) -> None:
    findings = checker.check(root)
    passed = not findings
    assert passed == ok, f"{name}: expected ok={ok}, got {findings}"
    print(f"ok {name}")


expect(
    "one active per domain",
    tree({
        "ROADMAP.md": "Status: LEDGER\n# ledger\n",
        "ROADMAP-A.md": "Status: ACTIVE (estate)\n# a\n",
        "ROADMAP-B.md": "Status: ACTIVE (quant)\n# b\n",
    }),
    True,
)

expect(
    "two active in one domain",
    tree({
        "ROADMAP-A.md": "Status: ACTIVE (estate)\n# a\n",
        "ROADMAP-B.md": "Status: ACTIVE (estate)\n# b\n",
    }),
    False,
)

expect(
    "superseded target missing",
    tree({"ROADMAP-A.md": "Status: SUPERSEDED by docs/NOPE.md\n# a\n"}),
    False,
)

expect(
    "missing status line",
    tree({"ROADMAP-A.md": "# no status\n"}),
    False,
)

expect(
    "no active plan",
    tree({"ROADMAP.md": "Status: LEDGER\n# ledger\n"}),
    False,
)

print("all roadmap single-source tests passed")
sys.exit(0)
