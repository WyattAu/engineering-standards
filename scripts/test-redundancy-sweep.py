#!/usr/bin/env python3
"""Self-test for redundancy-sweep: hash grouping, exclusion rules."""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("redundancy_sweep", HERE / "redundancy-sweep.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
iter_repo_files = _mod.iter_repo_files


def make_tree(root: Path) -> None:
    for repo in ("alpha", "beta"):
        d = root / repo
        (d / "src").mkdir(parents=True)
        (d / ".git").mkdir()
        (d / "src" / "dup.rs").write_text("pub fn dup() -> u32 { 42 }\n", encoding="utf-8")
        (d / "src" / f"unique_{repo}.rs").write_text(f"// {repo}\n", encoding="utf-8")
    # excluded: inside target/ and a lockfile
    t = root / "alpha" / "target"
    t.mkdir()
    (t / "dup.rs").write_text("pub fn dup() -> u32 { 42 }\n", encoding="utf-8")
    (root / "alpha" / "Cargo.lock").write_text("dup\n", encoding="utf-8")
    (root / "beta" / "Cargo.lock").write_text("dup\n", encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_tree(root)
        groups = iter_repo_files(root)
        dup_hashes = [h for h, ps in groups.items() if any("dup.rs" in p for p in ps)]
        assert len(dup_hashes) == 1, f"one dup.rs group expected, got {groups}"
        paths = groups[dup_hashes[0]]
        assert sorted(p.split("/")[0] for p in paths) == ["alpha", "beta"], paths
        assert all("target" not in p and "Cargo.lock" not in p for p in paths), paths
        lock_group = [h for h, ps in groups.items() if any("Cargo.lock" in p for p in ps)]
        assert lock_group == [], "lockfiles must be excluded"

        # estate.data v1: the baseline round-trips through the envelope,
        # and a legacy bare-payload baseline still loads (zero-touch
        # migration until the next --update-baseline re-wraps it).
        baseline = Path(td) / "baseline.json"
        _mod.record_baseline(baseline, groups)
        assert _mod.load_baseline(baseline) == set(groups), "envelope roundtrip"
        on_disk = json.loads(baseline.read_text())
        assert on_disk["fmt"] == "estate.data", "baseline carries the envelope"
        assert on_disk["kind"] == _mod.BASELINE_KIND, "baseline kind namespaced"
        legacy = {"deadbeef": ["alpha/src/dup.rs", "beta/src/dup.rs"]}
        baseline.write_text(json.dumps(legacy), encoding="utf-8")
        assert _mod.load_baseline(baseline) == {"deadbeef"}, "legacy bare baseline loads"
    print("redundancy-sweep self-test: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
