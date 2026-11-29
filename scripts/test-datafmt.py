#!/usr/bin/env python3
"""Self-test for datafmt.py (the estate.data v1 envelope)."""
import importlib.util as importlib_util
import json
import sys
import tempfile
from pathlib import Path

spec = importlib_util.spec_from_file_location(
    "datafmt", Path(__file__).resolve().parent / "datafmt.py"
)
datafmt = importlib_util.module_from_spec(spec)
spec.loader.exec_module(datafmt)


def expect(cond, what):
    if not cond:
        print(f"FAIL: {what}")
        sys.exit(1)
    print(f"ok: {what}")


with tempfile.TemporaryDirectory() as td:
    path = str(Path(td) / "state.json")

    # roundtrip: envelope write -> validated read
    datafmt.save(path, "test.kind", {"b": 2, "a": 1})
    expect(datafmt.load(path, "test.kind") == {"b": 2, "a": 1}, "roundtrip")

    # deterministic bytes: same state -> same file, sorted keys
    first = Path(path).read_bytes()
    datafmt.save(path, "test.kind", {"a": 1, "b": 2})
    expect(Path(path).read_bytes() == first, "deterministic serialization (sort_keys)")

    # the envelope is on disk with the mandated fields
    on_disk = json.loads(Path(path).read_text())
    expect(on_disk["fmt"] == "estate.data", "fmt marker")
    expect(on_disk["kind"] == "test.kind", "kind recorded")
    expect(isinstance(on_disk["ver"], int) and on_disk["ver"] >= 1, "ver recorded")
    expect("updated_at" in on_disk and on_disk["updated_at"].endswith("Z"), "RFC3339 utc stamp")

    # atomicity shape: no leftover tmp after a clean save
    expect(not Path(path + ".tmp").exists(), "no tmp residue after save")

    # kind validation: one kind never loads as another
    expect(datafmt.load(path, "other.kind", default={"x": 0}) == {"x": 0}, "kind mismatch -> default")

    # newer ver rejected
    wrapped = json.loads(Path(path).read_text())
    wrapped["ver"] = 99
    Path(path).write_text(json.dumps(wrapped))
    expect(datafmt.load(path, "test.kind", default=None) is None, "newer ver -> default")

    # corrupt JSON -> default (the stderr loud line is the contract)
    Path(path).write_text("{not json")
    expect(datafmt.load(path, "test.kind", default=None) is None, "corrupt -> default")

    # legacy bare payload: accepted as-is (zero-touch migration)
    Path(path).write_text(json.dumps({"legacy": True}))
    expect(datafmt.load(path, "test.kind") == {"legacy": True}, "legacy bare payload loads")

    # migrate(): read either shape, rewrite wrapped
    datafmt.migrate(path, "test.kind")
    on_disk = json.loads(Path(path).read_text())
    expect(on_disk["fmt"] == "estate.data" and on_disk["data"] == {"legacy": True}, "migrate wraps")

    # missing file -> default, silent (absence is normal)
    expect(datafmt.load(str(Path(td) / "absent.json"), "test.kind", default=[]) == [], "missing -> default")

print("datafmt self-test: clean")
