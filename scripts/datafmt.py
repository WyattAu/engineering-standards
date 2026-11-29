#!/usr/bin/env python3
"""datafmt — the estate.data envelope for durable JSON state (the
estate.data v1 mandate from AGENTS.md).

Canonical Python reference for engineering-standards scripts; mirrors
clawdius-driver's clawdius-core::datafmt (Rust) and trade-tester's
scripts/datafmt.py (the sibling copy). Contract changes amend all three
in the same commit.

Every durable JSON state file uses the envelope, never a bare payload:
  {"fmt": "estate.data", "ver": 1, "kind": "<crate>.<purpose>",
   "updated_at": "RFC3339", "data": {...}}

Contract (mirrors clawdius-core datafmt):
  - save(): atomic (tmp + os.replace), deterministic (sort_keys),
    envelope-wrapped, kind-namespaced.
  - load(): envelope-aware with LEGACY fallback (bare payloads load
    fine and wrap on the next save — the zero-touch migration);
    corrupt files return default but LOUD (state loss is never
    silent — printed to stderr); wrong kind -> default + loud;
    newer ver -> default + loud (reject versions you don't know).
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

FMT = "estate.data"
VER = 1


def _loud(msg):
    print(f"[datafmt] LOUD: {msg}", file=sys.stderr)


def envelope(kind, data):
    return {"fmt": FMT, "ver": VER, "kind": kind,
            "updated_at": datetime.now(timezone.utc)
            .isoformat(timespec="seconds").replace("+00:00", "Z"),
            "data": data}


def save(path, kind, data):
    """atomic, deterministic, envelope-wrapped write"""
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(envelope(kind, data), f, sort_keys=True)
    os.replace(tmp, path)


def load(path, kind, default=None):
    """load a state file: envelope (kind-validated) or legacy bare
    payload. Corrupt/wrong-kind/newer-ver -> default, LOUD on stderr.
    Legacy bare payloads are returned as-is (they wrap on next save)."""
    try:
        with open(path) as f:
            d = json.load(f)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as e:
        _loud(f"{path}: corrupt JSON ({e}) — starting from default")
        return default
    if isinstance(d, dict) and d.get("fmt") == FMT:
        if d.get("kind") != kind:
            _loud(f"{path}: kind mismatch ({d.get('kind')!r} != {kind!r}) "
                  "— starting from default")
            return default
        ver = d.get("ver", 0)
        if not isinstance(ver, int) or ver > VER:
            _loud(f"{path}: ver {ver!r} newer than known {VER} — "
                  "defaulting (upgrade this reader)")
            return default
        return d.get("data", default)
    # legacy bare payload: accept as-is (the zero-touch migration path)
    return d


def migrate(path, kind):
    """read (either shape) and rewrite wrapped — the explicit migration"""
    d = load(path, kind)
    save(path, kind, d)
    return d
