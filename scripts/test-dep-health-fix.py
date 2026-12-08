#!/usr/bin/env python3
"""Self-test for scripts/dep-health-fix.py (parsing + planning + rendering).

Pure-function coverage only: no network, no cargo, no clones. The
network/tool paths are exercised by the opt-in fix job in deps-health.yml
and by a manual dry-run against a real kit repo.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import tomllib
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("dep_health_fix", HERE / "dep-health-fix.py")
_mod = importlib.util.module_from_spec(_spec)
# Required before exec_module: dataclass processing resolves string
# annotations through sys.modules[cls.__module__].
sys.modules["dep_health_fix"] = _mod
_spec.loader.exec_module(_mod)
dhf = _mod

# Trimmed real diagnostics from cargo-deny 0.20 and cargo-audit 0.22.
DENY_JSON = "\n".join([
    '{"fields":{"advisory":{"id":"RUSTSEC-2020-0159","package":"chrono",'
    '"title":"Potential segfault in `localtime_r` invocations"}},'
    '"code":"vulnerability","graphs":[{"Krate":{"name":"chrono","version":"0.4.19"}}],'
    '"notes":["ID: RUSTSEC-2020-0159","Solution: Upgrade to >=0.4.20 (try `cargo update -p chrono`)"],'
    '"type":"diagnostic"}',
    '{"fields":{"advisory":{"id":"RUSTSEC-2026-0543","package":"chrono",'
    '"title":"chrono is unmaintained"}},'
    '"code":"unmaintained","graphs":[{"Krate":{"name":"chrono","version":"0.4.19"}}],'
    '"notes":["ID: RUSTSEC-2026-0543","Solution: No safe upgrade is available!"],'
    '"type":"diagnostic"}',
    '{"fields":{"code":"yanked","graphs":[{"Krate":{"name":"pin-project-lite","version":"0.2.13"}}],'
    '"message":"detected yanked crate (try `cargo update -p pin-project-lite`)"},'
    '"type":"diagnostic"}',
    # Non-diagnostic lines must be ignored, not crash.
    '{"stats":{"advisories":{"errors":2}}}',
    "not json at all",
])

AUDIT_JSON = """{
  "vulnerabilities": {"found": true, "count": 1, "list": [
    {"advisory": {"id": "RUSTSEC-2020-0159", "package": "chrono", "title": "segfault"},
     "versions": {"patched": [">=0.4.20"], "unaffected": []},
     "package": {"name": "chrono", "version": "0.4.19"}}
  ]},
  "warnings": {
    "unmaintained": [
      {"advisory": {"id": "RUSTSEC-2026-0543", "package": "chrono", "title": "chrono is unmaintained"},
       "package": {"name": "chrono", "version": "0.4.19"}, "versions": {"patched": null}}
    ],
    "yanked": [
      {"advisory": null, "package": {"name": "pin-project-lite", "version": "0.2.13"},
       "versions": null}
    ]
  }
}"""


def test_parse_deny_json() -> None:
    findings = dhf.parse_deny_json(DENY_JSON)
    by_key = {(f.code, f.crate): f for f in findings}
    vuln = by_key[("vulnerability", "chrono")]
    assert vuln.advisory_id == "RUSTSEC-2020-0159"
    assert vuln.version == "0.4.19"
    assert vuln.fix_floor == "0.4.20"
    unmaint = by_key[("unmaintained", "chrono")]
    assert unmaint.advisory_id == "RUSTSEC-2026-0543"
    assert unmaint.fix_floor is None
    yanked = by_key[("yanked", "pin-project-lite")]
    assert yanked.advisory_id == ""
    assert yanked.fix_floor == "0.2.13"
    assert len(findings) == 3


def test_parse_audit_json() -> None:
    findings = dhf.parse_audit_json(AUDIT_JSON)
    by_key = {(f.code, f.crate): f for f in findings}
    assert by_key[("vulnerability", "chrono")].fix_floor == "0.4.20"
    assert by_key[("unmaintained", "chrono")].fix_floor is None
    assert by_key[("yanked", "pin-project-lite")].fix_floor == "0.2.13"
    assert len(findings) == 3


def test_solution_floor() -> None:
    assert dhf.solution_floor(["Solution: Upgrade to >=1.6.1, <2.0.0"]) == "1.6.1"
    assert dhf.solution_floor(["Solution: No safe upgrade is available!"]) is None
    assert dhf.solution_floor(["ID: RUSTSEC-2020-0159"]) is None


def test_candidate_versions() -> None:
    versions = [
        {"num": "0.5.0", "yanked": False},
        {"num": "0.4.21", "yanked": True},   # yanked: never a target
        {"num": "0.4.20", "yanked": False},  # the floor itself
        {"num": "0.4.19", "yanked": False},  # current pin
        {"num": "0.4.18", "yanked": False},  # below the floor
        {"num": "0.3.9", "yanked": False},
    ]
    assert dhf.candidate_versions(versions, "0.4.20", "0.4.19") == ["0.5.0", "0.4.20"]
    # A yanked-only finding has floor == current: anything non-yanked above it.
    assert dhf.candidate_versions(versions, "0.4.19", "0.4.19")[0] == "0.5.0"


def test_plan_fixes_keeps_highest_floor() -> None:
    findings = [
        dhf.Finding("vulnerability", "RUSTSEC-1", "chrono", "0.4.19", "", "0.4.20"),
        dhf.Finding("vulnerability", "RUSTSEC-2", "chrono", "0.4.19", "", "0.4.22"),
        dhf.Finding("unmaintained", "RUSTSEC-3", "chrono", "0.4.19", "", None),
    ]
    assert dhf.plan_fixes(findings) == {("chrono", "0.4.19"): "0.4.22"}


def test_insert_ignore() -> None:
    body = "\n".join([
        "[advisories]",
        "version = 2",
        "ignore = [",
        '  "RUSTSEC-2025-0141",',
        "]",
        "",
        "[licenses]",
        "allow = []",
    ])
    block = dhf.ignore_block("RUSTSEC-2026-0543", "chrono is unmaintained", "2027-03-08")
    updated = dhf.insert_ignore(body, "advisories", block)
    assert updated is not None
    # The entry must land INSIDE the array: parse the result as TOML.
    parsed = tomllib.loads(updated)
    assert parsed["advisories"]["ignore"] == ["RUSTSEC-2025-0141", "RUSTSEC-2026-0543"]
    assert "Owner: WyattAu estate ops. Expiry: 2027-03-08." in updated
    assert dhf.existing_ignore(updated, "RUSTSEC-2026-0543")
    # A second block appends after the first, still inside the array.
    block2 = dhf.ignore_block("RUSTSEC-2026-0173", "proc-macro-error2 is unmaintained", "2027-03-08")
    updated2 = dhf.insert_ignore(updated, "advisories", block2)
    assert tomllib.loads(updated2)["advisories"]["ignore"] == [
        "RUSTSEC-2025-0141", "RUSTSEC-2026-0543", "RUSTSEC-2026-0173"]
    # Missing section: the caller keeps the finding as a residual.
    assert dhf.insert_ignore(body, "bans", block) is None


def test_insert_ignore_creates_array() -> None:
    body = "[advisories]\nyanked = \"deny\"\n\n[licenses]\n"
    block = dhf.ignore_block("RUSTSEC-2026-0543", "chrono is unmaintained", "2027-03-08")
    updated = dhf.insert_ignore(body, "advisories", block)
    assert updated is not None
    assert tomllib.loads(updated)["advisories"]["ignore"] == ["RUSTSEC-2026-0543"]
    assert updated.index("RUSTSEC-2026-0543") < updated.index("[licenses]")


def test_bump_exemption() -> None:
    body = "\n".join([
        "[[exemptions.chrono]]",
        'version = "0.4.19"',
        'criteria = "safe-to-run"',
        "",
        "[[exemptions.serde]]",
        'version = "1.0.0"',
        'criteria = "safe-to-run"',
    ])
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "supply-chain").mkdir()
        (repo / "supply-chain" / "config.toml").write_text(body, encoding="utf-8")
        assert dhf.bump_exemption(repo, "chrono", "0.4.19", "0.4.20")
        text = (repo / "supply-chain" / "config.toml").read_text(encoding="utf-8")
        assert '[[exemptions.chrono]]\nversion = "0.4.20"' in text
        assert '[[exemptions.serde]]\nversion = "1.0.0"' in text
        assert not dhf.bump_exemption(repo, "chrono", "9.9.9", "10.0.0")


def test_pin_in_lockfile() -> None:
    lock = '[[package]]\nname = "serde"\nversion = "1.0.229"\n\n[[package]]\nname = "serde"\nversion = "1.0.230"\n'
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "Cargo.lock").write_text(lock, encoding="utf-8")
        assert dhf.pin_in_lockfile(repo, "serde", "1.0.229")
        assert not dhf.pin_in_lockfile(repo, "serde", "9.9.9")


def test_render_summary_marks_failures() -> None:
    today = date(2026, 12, 8)
    ok = dhf.RepoOutcome(repo="algo-kit", tool="cargo deny")
    fixed = dhf.RepoOutcome(repo="type-kit", tool="cargo deny",
                            fixes=[("chrono", "0.4.19", "0.4.20")])
    bad = dhf.RepoOutcome(repo="num-kit", tool="cargo audit",
                          residuals=["RUSTSEC-2026-0543"], failed=True)
    text = dhf.render_summary([ok, fixed, bad], today, write=False)
    assert "| algo-kit | cargo deny | 0 | 0 | 0 | pass |" in text
    assert "| type-kit | cargo deny | 1 | 0 | 0 | pass |" in text
    assert "| num-kit | cargo audit | 0 | 0 | 1 | FAIL |" in text
    assert "would fix: `chrono` 0.4.19 -> 0.4.20" in text
    assert "residual: RUSTSEC-2026-0543" in text
    assert "Working trees" not in text


def main() -> int:
    test_parse_deny_json()
    test_parse_audit_json()
    test_solution_floor()
    test_candidate_versions()
    test_plan_fixes_keeps_highest_floor()
    test_insert_ignore()
    test_insert_ignore_creates_array()
    test_bump_exemption()
    test_pin_in_lockfile()
    test_render_summary_marks_failures()
    print("test-dep-health-fix: all tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
