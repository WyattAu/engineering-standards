#!/usr/bin/env python3
"""Self-test for ci-audit-diff.py and check-target-mount.py. Stdlib only."""
from __future__ import annotations
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

failures = 0


def expect(label, cond):
    global failures
    print(("PASS" if cond else "FAIL"), label)
    if not cond:
        failures += 1


def load(fname, alias):
    spec = importlib.util.spec_from_file_location(alias, Path(__file__).with_name(fname))
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


diff = load("ci-audit-diff.py", "ci_audit_diff")
tm = load("check-target-mount.py", "check_target_mount")

with tempfile.TemporaryDirectory() as tmp:
    before = {"results": [{"repo": "a", "findings": [{"code": "ci-timeout"}]},
                          {"repo": "b", "findings": [{"code": "ci-cache"}]}]}
    after = {"results": [{"repo": "a", "findings": [{"code": "ci-timeout"}, {"code": "ci-permissions"}]},
                         {"repo": "b", "findings": []}]}
    (Path(tmp) / "b.json").write_text(json.dumps(before))
    (Path(tmp) / "a.json").write_text(json.dumps(after))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.argv = ["ci-audit-diff.py", str(Path(tmp) / "b.json"), str(Path(tmp) / "a.json"), "--json"]
        rc = diff.main()
    report = json.loads(buf.getvalue())
    expect("diff exits 1 on new findings", rc == 1)
    expect("diff names the new code", any(r["new"] == ["ci-permissions"] for r in report))
    expect("diff names the resolved code", any(r["resolved"] == ["ci-cache"] for r in report))

    # target-mount: a plain dir (not a mount of /fast) is a regression
    fake = Path(tmp) / "cargo-target"
    fake.mkdir()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.argv = ["check-target-mount.py", "--path", str(fake), "--expect", str(Path(tmp) / "elsewhere"), "--json"]
        rc = tm.main()
    result = json.loads(buf.getvalue())
    expect("plain dir is a regression", rc == 1 and result["ok"] is False)

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        sys.argv = ["check-target-mount.py", "--path", str(fake), "--expect", str(fake), "--json"]
        rc = tm.main()
    expect("matching path is ok", rc == 0)

print("FAIL" if failures else "ALL PASS", f"({failures} failures)")
raise SystemExit(1 if failures else 0)
