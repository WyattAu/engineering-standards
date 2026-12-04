#!/usr/bin/env python3
"""Self-test for scripts/dep-health-sweep.py (parsing + classification + render).

Pure-function coverage only: no network, no cargo, no clones. The
network/tool paths are exercised by the scheduled sweep itself.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dep_health_sweep", HERE / "dep-health-sweep.py")
_mod = importlib.util.module_from_spec(_spec)
# Required before exec_module: dataclass processing resolves string
# annotations through sys.modules[cls.__module__] and dies on None
# (observed on Python 3.14) when the module is not registered.
sys.modules["dep_health_sweep"] = _mod
_spec.loader.exec_module(_mod)
dhs = _mod


def test_classify_expiry() -> None:
    today = date(2026, 12, 4)
    assert dhs.classify_expiry(date(2026, 12, 3), today) == "expired"
    assert dhs.classify_expiry(date(2026, 12, 4), today) == "expiring"
    assert dhs.classify_expiry(date(2027, 1, 3), today) == "expiring"  # 30th day
    assert dhs.classify_expiry(date(2027, 1, 4), today) == "ok"


def test_scan_expiry_comments() -> None:
    today = date(2026, 12, 4)
    body = "\n".join([
        "[advisories]",
        "ignore = [",
        '    # Owner: WyattAu estate ops. Expiry: 2027-03-04.',
        '    "RUSTSEC-2026-0620",',
        '    # Expiry: 2026-11-01.',
        '    "RUSTSEC-2020-0001",',
        "]",
    ])
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "deny.toml").write_text(body, encoding="utf-8")
        entries, owner_warnings = dhs.scan_expiry_comments(repo, today)
    classes = sorted(e.cls for e in entries)
    assert classes == ["expired", "ok"], classes
    assert entries[0].file == "deny.toml"
    assert owner_warnings == []


def test_scan_missing_owner_warns() -> None:
    today = date(2026, 12, 4)
    body = '[advisories]\nignore = [\n    # Expiry: 2027-03-04.\n    "RUSTSEC-2026-0620",\n]\n'
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / ".cargo" / "audit.toml").parent.mkdir(parents=True)
        (repo / ".cargo" / "audit.toml").write_text(body, encoding="utf-8")
        entries, owner_warnings = dhs.scan_expiry_comments(repo, today)
    assert len(entries) == 1 and entries[0].cls == "ok"
    assert owner_warnings and "no Owner" in owner_warnings[0]


def test_scan_unparseable_expiry() -> None:
    today = date(2026, 12, 4)
    body = '# Owner: ops. Expiry: 2027-13-99.\nignore = []\n'
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "deny.toml").write_text(body, encoding="utf-8")
        entries, _ = dhs.scan_expiry_comments(repo, today)
    assert entries[0].cls == "unparseable"


def test_render_summary_marks_failures() -> None:
    today = date(2026, 12, 4)
    ok = dhs.RepoResult(repo="algo-kit", audit="pass", deny="pass")
    bad = dhs.RepoResult(repo="num-kit", audit="fail", deny="pass",
                         detail="audit/deny reported findings", failed=True)
    stale = dhs.RepoResult(repo="ds-kit", audit="pass", deny="pass", failed=True)
    stale.expiries = [dhs.ExpiryEntry("deny.toml", 9, "2026-01-01", "expired")]
    text = dhs.render_summary([ok, bad, stale], today)
    assert "| algo-kit | pass | pass | 0 | 0 | pass |" in text
    assert "| num-kit | fail | pass | 0 | 0 | FAIL |" in text
    assert "| ds-kit | pass | pass | 1 | 0 | FAIL |" in text
    assert "deny.toml:9" in text


def main() -> int:
    test_classify_expiry()
    test_scan_expiry_comments()
    test_scan_missing_owner_warns()
    test_scan_unparseable_expiry()
    test_render_summary_marks_failures()
    print("test-dep-health-sweep: all tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
