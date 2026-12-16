#!/usr/bin/env python3
"""Self-test for the ADR-0037 namespace reservation check.

A crates.io name can only be registered once, by whoever gets there
first: the estate's `math-kit` repo cannot exist as a `math-kit` crate
because another owner holds the name. `crates_planned:` is the
reservation of record, and `namespace_findings` is the check that keeps
a reservation honest. These tests drive the pure function with fake
resolvers — no network — and pin the graduated contract: foreign-owned
reservations fail the gate (`error`) as of Round 46's opening,
2026-12-16, per ADR-0037. Lowering the severity back is an ADR plus a
same-commit change to `test_graduation_is_recorded`.
"""

import importlib.util
import pathlib
import unittest
from unittest import mock

import urllib.error

_SPEC = importlib.util.spec_from_file_location(
    "estate_audit",
    pathlib.Path(__file__).resolve().parent / "estate-audit.py",
)
estate_audit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(estate_audit)


def _fake_resolve(states: dict):
    return lambda name: states.get(name, "free")


class NamespaceFindings(unittest.TestCase):
    def test_free_reservation_is_silent(self):
        findings = estate_audit.namespace_findings(
            {"enc-kit": "enc-kit"}, {}, {}, _fake_resolve({"enc-kit": "free"}))
        self.assertEqual(findings, [])

    def test_foreign_reservation_is_advisory_with_rename_fix(self):
        findings = estate_audit.namespace_findings(
            {"math-kit": "math-kit"}, {}, {}, _fake_resolve({"math-kit": "foreign"}))
        self.assertEqual(len(findings), 1)
        f = findings[0]
        self.assertEqual(f["kind"], estate_audit.NAMESPACE_KIND)
        self.assertIn("held by another owner", f["message"])
        self.assertIn("decimal-money", f["fix"])

    def test_owned_reservation_must_move_to_crates(self):
        findings = estate_audit.namespace_findings(
            {"fetch-kit": "fetch-kit"}, {}, {"fetch-kit": {"max_stable": "0.2.4"}},
            _fake_resolve({}))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "error")
        self.assertIn("move it from crates_planned to crates", findings[0]["fix"])

    def test_reserved_and_published_is_a_manifest_contradiction(self):
        findings = estate_audit.namespace_findings(
            {"money": "money"}, {"money": "money"}, {}, _fake_resolve({}))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "error")
        self.assertIn("drop the crates_planned entry", findings[0]["fix"])

    def test_unknown_network_state_is_info_not_punishment(self):
        findings = estate_audit.namespace_findings(
            {"time-kit": "time-kit"}, {}, {}, _fake_resolve({"time-kit": "unknown"}))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "info")
        self.assertIn("could not be verified", findings[0]["message"])

    def test_ownership_beats_the_resolver(self):
        # A name in the account's published set is "owned" without a
        # resolver call; the resolver must not override it.
        calls = []
        def resolving(name):
            calls.append(name)
            return "foreign"
        findings = estate_audit.namespace_findings(
            {"sql-kit": "sql-kit"}, {}, {"sql-kit": {}}, resolving)
        self.assertEqual(calls, [])
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "error")


class ResolverClassifier(unittest.TestCase):
    def test_200_is_foreign(self):
        with mock.patch.object(estate_audit, "_get_json", return_value={"crate": {}}):
            resolve = estate_audit.make_namespace_resolver({})
            self.assertEqual(resolve("math-kit"), "foreign")

    def test_404_is_free(self):
        err = urllib.error.HTTPError("u", 404, "not found", {}, None)
        with mock.patch.object(estate_audit, "_get_json", side_effect=err):
            resolve = estate_audit.make_namespace_resolver({})
            self.assertEqual(resolve("enc-kit"), "free")

    def test_other_http_error_is_unknown(self):
        err = urllib.error.HTTPError("u", 503, "unavailable", {}, None)
        with mock.patch.object(estate_audit, "_get_json", side_effect=err):
            resolve = estate_audit.make_namespace_resolver({})
            self.assertEqual(resolve("x"), "unknown")

    def test_network_failure_is_unknown(self):
        with mock.patch.object(estate_audit, "_get_json", side_effect=OSError("timeout")):
            resolve = estate_audit.make_namespace_resolver({})
            self.assertEqual(resolve("x"), "unknown")


class AdvisoryContract(unittest.TestCase):
    def test_graduation_is_recorded(self):
        # Contract 3 (AGENTS.md): new jobs land advisory for exactly one
        # loop, then graduate. The namespace gate landed advisory in
        # Round 45 and graduated to "error" at Round 46's opening
        # (2026-12-16) per ADR-0037. This assertion pins the graduated
        # state: lowering NAMESPACE_KIND back to "debt" requires an ADR
        # and changes this test in the same commit.
        self.assertEqual(estate_audit.NAMESPACE_KIND, "error")


if __name__ == "__main__":
    unittest.main()
