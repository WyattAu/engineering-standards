#!/usr/bin/env python3
"""Self-test for estate-health-history.py: the history file is
idempotent per date.

One record per date: re-running the script the same day replaces
today's record (corrections win), never duplicates it, and keeps other
dates' records sorted by date. The merge is a pure function; these
tests pin it without touching the real history file or the network.
"""

import importlib.util
import pathlib
import unittest

_SPEC = importlib.util.spec_from_file_location(
    "estate_health_history",
    pathlib.Path(__file__).resolve().parent / "estate-health-history.py",
)
ehh = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(ehh)


def record(date: str, errors: int) -> dict:
    return {
        "date": date,
        "repos": 430,
        "crates_published": 324,
        "adoption_ratio": 0.66,
        "findings_error": errors,
    }


class MergeHistory(unittest.TestCase):
    def test_same_date_record_replaces_not_duplicates(self):
        existing = [
            ehh.json.dumps(record("2026-12-20", 1)),
            ehh.json.dumps(record("2026-12-21", 0)),
        ]
        merged = ehh.merge_history(existing, record("2026-12-21", 0))
        self.assertEqual(len(merged), 2, "no duplicate date rows")
        dates = [ehh.json.loads(line)["date"] for line in merged]
        self.assertEqual(dates, ["2026-12-20", "2026-12-21"])

    def test_records_sort_by_date(self):
        existing = [ehh.json.dumps(record("2026-12-21", 0))]
        merged = ehh.merge_history(existing, record("2026-12-20", 3))
        dates = [ehh.json.loads(line)["date"] for line in merged]
        self.assertEqual(dates, ["2026-12-20", "2026-12-21"], "out-of-order run sorts")

    def test_blank_lines_are_dropped(self):
        merged = ehh.merge_history(["", ehh.json.dumps(record("2026-12-20", 1)), ""],
                                   record("2026-12-21", 0))
        self.assertEqual(len(merged), 2)


if __name__ == "__main__":
    unittest.main()
