#!/usr/bin/env python3
"""Self-test for check-lock-drift: prerelease detection, findings,
baseline round-trip via the estate.data envelope."""
import importlib.util as importlib_util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib_util.spec_from_file_location("check_lock_drift", HERE / "check-lock-drift.py")
_mod = importlib_util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def expect(cond, what):
    if not cond:
        print(f"FAIL: {what}")
        sys.exit(1)
    print(f"ok: {what}")


with tempfile.TemporaryDirectory() as td:
    # a minimal Cargo.lock in the real format
    lock = Path(td) / "Cargo.lock"
    lock.write_text("""
[[package]]
name = "imap-codec"
version = "2.0.0-alpha.10"

[[package]]
name = "imap-types"
version = "2.0.0-alpha.8"

[[package]]
name = "serde"
version = "1.0.229"
""")
    parsed = _mod.parse_lock(lock)
    expect(parsed["imap-types"] == "2.0.0-alpha.8", "parse: single version")
    expect(parsed["serde"] == "1.0.229", "parse: stable version")

    expect(_mod.is_prerelease("2.0.0-alpha.8"), "alpha detected")
    expect(_mod.is_prerelease("2.0.0-rc.1"), "rc detected")
    expect(not _mod.is_prerelease("1.0.229"), "stable not flagged")
    expect(not _mod.is_prerelease("1.0.229+build.meta"), "build metadata ignored")

    # baseline: green state at alpha.7
    baseline = Path(td) / "baseline.json"
    _mod.datafmt.save(str(baseline), _mod.BASELINE_KIND, {
        "imap-codec": "2.0.0-alpha.9",
        "imap-types": "2.0.0-alpha.7",
        "serde": "1.0.229",
    })

    # findings: codec moved alpha.9->alpha.10, types moved alpha.7->alpha.8
    found = _mod.findings(_mod.datafmt.load(str(baseline), _mod.BASELINE_KIND), parsed)
    expect(any("imap-codec" in f for f in found), "codec drift found")
    expect(any("imap-types" in f for f in found), "types drift found")
    expect(not any("serde" in f for f in found), "stable move not flagged")

    # the envelope round-trips through datafmt
    on_disk = json.loads(baseline.read_text())
    expect(on_disk["fmt"] == "estate.data", "baseline carries the envelope")

print("check-lock-drift self-test: clean")
