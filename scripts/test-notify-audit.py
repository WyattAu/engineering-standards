#!/usr/bin/env python3
"""Self-test for notify-audit.findings(): section parsing, never network."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("notify_audit", HERE / "notify-audit.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
PAGED_SECTIONS = _mod.PAGED_SECTIONS
findings = _mod.findings

SAMPLE = """== estate audit ============================================

--- UNREGISTERED (2) ------------------------------------------
  pcb-card: repo is missing from estate.yml
  pgrust: repo is missing from estate.yml

--- DRIFT (2) ---------------------------------------------------
  flag-kit: pins =1.0.0 but crates.io has 2.0.0
      -> bump the pin to =2.0.0
  uring-kit: pins =0.1.1 but crates.io has 0.1.3

--- DEBT (3) ----------------------------------------------------
  omni-block: published, composed by no repo listed in CONSUMERS

--- DORMANT (0) -------------------------------------------------
  none

--- INFO (4) ----------------------------------------------------
  sg-core: skygauge exact-pins sg-core but no such crate is published
"""

CLEAN = """--- DORMANT (0) -------------------------------------------------
  none

--- INFO (4) ----------------------------------------------------
  sg-core: informational only
"""


def main() -> int:
    pages = findings(SAMPLE)
    drift = [p for p in pages if p.startswith("DRIFT")]
    debt = [p for p in pages if p.startswith("DEBT")]
    dormant = [p for p in pages if p.startswith("DORMANT")]

    assert len(drift) == 2, drift
    assert "-> bump the pin to =2.0.0" in drift[0], "continuation must merge into its finding"
    assert "-> " not in "".join(pages[1:]), "no continuation may start a new page entry"
    assert len(debt) == 1, debt
    assert dormant == [], "'none' under a zero-count section must not page"
    assert not any(p.startswith("UNREGISTERED") for p in pages), "only PAGED_SECTIONS page"
    assert not any(p.startswith("INFO") for p in pages), "INFO never pages"
    assert findings(CLEAN) == [], "clean audit must produce no pages"
    assert PAGED_SECTIONS == ("DRIFT", "DEBT", "DORMANT")
    print("notify-audit self-test: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
