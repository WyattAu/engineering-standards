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
repo_identity = _mod.repo_identity

DUP = "pub fn dup() -> u32 { 42 }\n"


def make_tree(root: Path) -> None:
    for repo in ("alpha", "beta"):
        d = root / repo
        (d / "src").mkdir(parents=True)
        (d / ".git").mkdir()
        (d / "src" / "dup.rs").write_text(DUP, encoding="utf-8")
        (d / "src" / f"unique_{repo}.rs").write_text(f"// {repo}\n", encoding="utf-8")
        (root / repo / "Cargo.lock").write_text("dup\n", encoding="utf-8")
    # clone of alpha: origin resolves to the alpha name, so its copy of
    # dup.rs must collapse into alpha's identity, not form its own entry
    c = root / "alpha-xbuild"
    (c / "src").mkdir(parents=True)
    (c / ".git").mkdir()
    (c / ".git" / "config").write_text('[remote "origin"]\n\turl = /somewhere/alpha\n', encoding="utf-8")
    (c / "src" / "dup.rs").write_text(DUP, encoding="utf-8")
    # excluded: target/ dir, *.bak glob, runtime artifact dirs
    (root / "alpha" / "target").mkdir()
    (root / "alpha" / "target" / "dup.rs").write_text(DUP, encoding="utf-8")
    (root / "alpha" / "src" / "dup.rs.bak").write_text(DUP, encoding="utf-8")
    (root / "beta" / "src" / "dup.rs.bak").write_text(DUP, encoding="utf-8")
    for d in (".lake", ".hypothesis", ".fleet-worktrees"):
        (root / "beta" / d / "x").mkdir(parents=True)
        (root / "beta" / d / "x" / "dup.rs").write_text(DUP, encoding="utf-8")
    # intra-repo duplication stays a finding even without a second repo
    (root / "alpha" / "src" / "twin1.rs").write_text("twin\n", encoding="utf-8")
    (root / "alpha" / "src" / "twin2.rs").write_text("twin\n", encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        make_tree(root)
        names = {p.name for p in root.iterdir() if p.is_dir()}
        assert repo_identity(root / "alpha-xbuild", names) == "alpha", "clone resolves to canonical repo"
        assert repo_identity(root / "beta", names) == "beta", "repo without origin keeps its name"
        groups = iter_repo_files(root)
        dup_hashes = [h for h, ps in groups.items() if any(p.endswith("dup.rs") for p in ps)]
        assert len(dup_hashes) == 1, f"one dup.rs group expected, got {groups}"
        paths = groups[dup_hashes[0]]
        assert paths == ["alpha/src/dup.rs", "beta/src/dup.rs"], paths
        assert all("target" not in p and "Cargo.lock" not in p for p in paths), paths
        assert all(".bak" not in p and ".lake" not in p and ".hypothesis" not in p
                   and ".fleet-worktrees" not in p and "alpha-xbuild" not in p
                   for h, ps in groups.items() for p in ps), "excluded names, dirs, and clone copies leak"
        twin_hashes = [h for h, ps in groups.items() if any("twin" in p for p in ps)]
        assert len(twin_hashes) == 1 and len(groups[twin_hashes[0]]) == 2, "intra-repo dup kept"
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
