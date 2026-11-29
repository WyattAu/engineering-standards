#!/usr/bin/env python3
"""Run the estate audit and page Telegram when it is not clean.

Scripts are canonical; CI (estate-audit.yml) and cron mirror exactly this
script. Local dry-run:

    TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python3 scripts/notify-audit.py

Behavior:
- runs estate-audit.py from this repo (no arguments needed)
- a clean audit (no DRIFT, no DEBT, no DORMANT findings) exits 0 silently
- any finding page the Telegram chat (secrets via env, redacted from logs)
- unset credentials skip delivery with a warning: arming is opt-in, the
  audit still runs and the workflow still fails on findings (invariant 10
  shape: publishers stay unarmed by default, never fail silently clean)

Exit code: 0 clean (or only INFO), 1 findings (regardless of delivery).
"""

from __future__ import annotations

import os
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

PAGED_SECTIONS = ("DRIFT", "DEBT", "DORMANT")


def run_audit() -> str:
    script = Path(__file__).resolve().parent / "estate-audit.py"
    proc = subprocess.run(
        [sys.executable, str(script)],
        capture_output=True,
        text=True,
        timeout=3600,
    )
    return proc.stdout + proc.stderr


def findings(output: str) -> list[str]:
    """Extract paged findings; arrow continuations merge into their finding.

    Zero-count sections (e.g. "--- DORMANT (0)") must not arm the parser:
    their "none" body lines and any following non-paged section (INFO) are
    skipped.
    """
    pages: list[str] = []
    current: str | None = None
    for line in output.splitlines():
        for section in PAGED_SECTIONS:
            if line.startswith(f"--- {section} "):
                count = line.split("(")[-1].split(")")[0]
                current = section if count.strip() != "0" else None
                break
        else:
            if not (current and line.strip()) or line.startswith(("---", "==")):
                continue
            text = line.strip()
            if text.startswith("->") and pages:
                pages[-1] += f" {text}"
            else:
                pages.append(f"{current}: {text}")
    return pages


def send_telegram(text: str) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    if not token or not chat:
        print("warning: TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID unset; page skipped", file=sys.stderr)
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode(
        {"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}
    ).encode()
    req = urllib.request.Request(url, data=payload)
    with urllib.request.urlopen(req, timeout=30) as resp:
        ok = 200 <= resp.status < 300
    if ok:
        print(f"paged Telegram chat {chat}: {len(text)} chars")
    return ok


def main() -> int:
    output = run_audit()
    pages = findings(output)
    if not pages:
        print("estate audit clean: nothing paged")
        return 0
    send_telegram("estate audit findings ({}):\n\n{}".format(len(pages), "\n".join(pages[:40])))
    for page in pages:
        print(page)
    return 1


if __name__ == "__main__":
    sys.exit(main())
