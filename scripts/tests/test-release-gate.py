#!/usr/bin/env python3
"""Seeded tests for release-gate.py's pure functions: the URL shaper and the
manifest pin parser. Network-dependent gates (cargo runs) are out of scope
here; they fail loudly in the gate itself.

Usage: python3 scripts/tests/test-release-gate.py
Exit 0 clean, 1 failures.
"""
import importlib.util
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "release_gate",
    Path(__file__).resolve().parent.parent / "release-gate.py")
release_gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(release_gate)
crate_exact_pins = release_gate.crate_exact_pins
sparse_index_url = release_gate.sparse_index_url

fails = []


def eq(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r}, want {want!r}")


# sparse_index_url: the resolvable-URL rules
eq("1char", sparse_index_url("a"), "https://index.crates.io/3/a")
eq("2char", sparse_index_url("ab"), "https://index.crates.io/2/ab")
eq("3char", sparse_index_url("abc"), "https://index.crates.io/3/a/abc")
eq("4char", sparse_index_url("abcd"),
   "https://index.crates.io/ab/cd/abcd")
eq("9char", sparse_index_url("fernflower"),
   "https://index.crates.io/fe/rn/fernflower")

# crate_exact_pins: parse exact pins, ignore caret reqs
manifest = """
[dependencies]
double-entry = "=0.3.1"
decimal-money = "0.2"
serde = { version = "1.0.210", features = ["derive"] }
fx-kit = { version = "=1.2.0", default-features = false }
"""
pins = crate_exact_pins(manifest)
eq("exact double-entry", pins.get("double-entry"), "0.3.1")
eq("exact fx-kit", pins.get("fx-kit"), "1.2.0")
eq("caret not exact", pins.get("decimal-money"), None)
eq("serde caret not exact", pins.get("serde"), None)

print("test-release-gate: %d failure(s)" % len(fails))
for f in fails:
    print("FAIL:", f)
sys.exit(1 if fails else 0)
