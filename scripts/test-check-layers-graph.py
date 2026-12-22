#!/usr/bin/env python3
"""Self-test for check-layers-graph.py: the layer law is pure.

L0 must not depend on L1; untiered repos are coverage gaps, not
violations; unrelated deps are ignored. No files, no network.
"""

import importlib.util
import pathlib
import unittest

_SPEC = importlib.util.spec_from_file_location(
    "check_layers_graph",
    pathlib.Path(__file__).resolve().parent / "check-layers-graph.py",
)
clg = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(clg)


class LayerLaw(unittest.TestCase):
    def test_l0_depends_on_l1_is_a_violation(self):
        repos = {
            "substrate": {"kind": "crate", "estate_deps": ["some-kit"]},
            "some-kit": {"kind": "crate", "estate_deps": []},
        }
        tiers = {"substrate": "L0", "some-kit": "L1"}
        violations, untiered = clg.check(repos, tiers)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0]["repo"], "substrate")
        self.assertEqual(untiered, [])

    def test_untiered_is_coverage_gap_not_violation(self):
        repos = {"new-repo": {"kind": "crate", "estate_deps": ["some-kit"]},
                 "some-kit": {"kind": "crate", "estate_deps": []}}
        tiers = {"some-kit": "L1"}
        violations, untiered = clg.check(repos, tiers)
        self.assertEqual(violations, [])
        self.assertEqual(untiered, ["new-repo"])

    def test_l0_to_l0_is_fine(self):
        repos = {
            "a": {"kind": "crate", "estate_deps": ["b"]},
            "b": {"kind": "crate", "estate_deps": []},
        }
        tiers = {"a": "L0", "b": "L0"}
        violations, untiered = clg.check(repos, tiers)
        self.assertEqual(violations, [])

    def test_non_l0_sources_are_not_checked(self):
        repos = {
            "an-app": {"kind": "crate", "estate_deps": ["some-kit"]},
            "some-kit": {"kind": "crate", "estate_deps": []},
        }
        tiers = {"an-app": "L3", "some-kit": "L1"}
        violations, untiered = clg.check(repos, tiers)
        self.assertEqual(violations, [], "apps may import kits; only L0 is constrained")


if __name__ == "__main__":
    unittest.main()
