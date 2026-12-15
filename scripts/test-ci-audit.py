#!/usr/bin/env python3
"""Self-test for scripts/ci-audit.py. Needs PyYAML (the gate needs it too)."""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("ci_audit", Path(__file__).with_name("ci-audit.py"))
mod = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(mod)

GOOD_KIT_CALLER = """\
name: ci
on: [push]
permissions:
  contents: read
jobs:
  gate:
    runs-on: ubuntu-24.04
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@8f4b7f84864484a7bf31766abe9204da3cbe65b3  # v4
      - uses: WyattAu/engineering-standards/.github/workflows/rust-kit.yml@kit-v1
"""
BAD_INLINE = """\
name: ci
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          cargo test
      - run: cargo login ${{ secrets.CRATES_IO_TOKEN }}
"""
JOB_PERMS_ONLY = """\
name: ci
on: [push]
jobs:
  fmt:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
    steps:
      - run: cargo fmt --check
"""


def write_repo(root: Path, name: str, workflow: str, cargo: bool = True) -> Path:
    repo = root / name
    (repo / ".github/workflows").mkdir(parents=True)
    (repo / ".github/workflows/ci.yml").write_text(workflow)
    if cargo:
        (repo / "Cargo.toml").write_text("[package]\nname = \"x\"\n")
    return repo


def codes(findings):
    return sorted({f["code"] for f in findings})


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        good = write_repo(root, "good-repo", GOOD_KIT_CALLER)
        bad = write_repo(root, "bad-repo", BAD_INLINE)
        perms = write_repo(root, "job-perms-repo", JOB_PERMS_ONLY)
        nocargo = write_repo(root, "docs-repo", GOOD_KIT_CALLER, cargo=False)
        (bad / ".github/workflows/old.yml.disabled").write_text(BAD_INLINE)

        r_good = mod.scan_repo(good)
        r_bad = mod.scan_repo(bad)
        r_perms = mod.scan_repo(perms)
        r_docs = mod.scan_repo(nocargo)

        def expect(label, cond):
            nonlocal failures
            print(("PASS" if cond else "FAIL"), label)
            if not cond:
                failures += 1

        expect("good kit caller is clean", r_good["high"] == 0 and r_good["med"] == 0)
        expect("bad repo flags permissions", "ci-permissions" in codes(r_bad["findings"]))
        expect("bad repo flags timeout", "ci-timeout" in codes(r_bad["findings"]))
        expect("bad repo flags secrets-inline", "ci-secrets-inline" in codes(r_bad["findings"]))
        expect("bad repo flags cache", "ci-cache" in codes(r_bad["findings"]))
        expect("bad repo flags kit consumption", "ci-consumption" in codes(r_bad["findings"]))
        expect("job-level permissions is clean", r_perms["high"] == 0)
        expect("non-cargo repo skips consumption", "ci-consumption" not in codes(r_docs["findings"]))
        expect("disabled suffix skipped", r_bad["files"] == 1)

    # CLI end-to-end: strict mode exits 1 on a dirty repo; --json parses.
    import contextlib
    import io

    with tempfile.TemporaryDirectory() as tmp:
        bad = write_repo(Path(tmp), "bad-repo", BAD_INLINE)
        exc = Path(tmp) / "exceptions.yml"
        exc.write_text(
            "exceptions:\n"
            "  - repo: bad-repo\n"
            "    codes: [ci-permissions, ci-timeout, ci-secrets-inline, ci-cache, ci-consumption]\n"
            "    reason: test\n    revisit: never\n")
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            sys.argv = ["ci-audit.py", "--repo", str(bad), "--strict"]
            expect("strict exits 1 on dirty", mod.main() == 1)
            sys.argv = ["ci-audit.py", "--repo", str(bad), "--strict", "--exceptions", str(exc)]
            expect("declared exceptions pass strict", mod.main() == 0)
            sys.argv = ["ci-audit.py", "--repo", str(bad), "--fail-on", "high"]
            expect("fail-on high exits 1 when HIGH present", mod.main() == 1)
            sys.argv = ["ci-audit.py", "--repo", str(bad), "--json"]
            buf.seek(0)
            buf.truncate(0)
            mod.main()
        payload = json.loads(buf.getvalue())
        expect("json carries findings", payload["high"] >= 2 and payload["med"] >= 3)

    print("FAIL" if failures else "ALL PASS", f"({failures} failures)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
