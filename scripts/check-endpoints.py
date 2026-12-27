#!/usr/bin/env python3
"""check-endpoints: probe-shape conformance for estate HTTP services (EN-1..EN-3).

Verifies the EN-1 probe surface of a running service:
  /healthz   200 (liveness: the process is up)
  /readyz    200 ready, or 503 with a non-empty reason body (EN-3)
  /metrics   200 and Prometheus exposition text (a "# HELP" line)

Usage:
    check-endpoints.py --base http://127.0.0.1:8080 [--no-metrics]
Exit codes: 0 conformant, 1 drift, 2 usage error.
"""
from __future__ import annotations

import argparse
import sys
import urllib.error
import urllib.request

TIMEOUT = 5


def fetch(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as r:
            return r.status, r.read(4096).decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(4096).decode("utf-8", errors="replace")
    except (urllib.error.URLError, OSError) as e:
        return 0, str(e)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base", required=True, help="service base URL")
    ap.add_argument("--no-metrics", action="store_true",
                    help="skip /metrics (jobs without a Prometheus surface)")
    args = ap.parse_args()
    base = args.base.rstrip("/")

    fails: list[str] = []

    code, _ = fetch(f"{base}/healthz")
    if code != 200:
        fails.append(f"/healthz: got {code or 'no connection'}, want 200 (EN-1)")

    code, body = fetch(f"{base}/readyz")
    if code == 200:
        pass
    elif code == 503:
        if not body.strip():
            fails.append("/readyz: 503 with empty body; EN-3 wants a reason")
    else:
        fails.append(f"/readyz: got {code or 'no connection'}, want 200 or 503 (EN-1)")

    if not args.no_metrics:
        code, body = fetch(f"{base}/metrics")
        if code != 200 or "# HELP" not in body:
            fails.append(f"/metrics: got {code or 'no connection'} without '# HELP'; "
                         "EN-1 wants Prometheus exposition text")

    for f in fails:
        print(f"FAIL: {f}")
    print(f"check-endpoints: {'FAIL' if fails else 'PASS'} ({base})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
