#!/usr/bin/env python3
"""Self-test for check-cacheline-discipline.py: the advisory cacheline scan.

Each rule has a PASS case and a FAIL case: adjacent unpadded atomics are
flagged while CachePadded-wrapped or pad-separated fields are not, a
non-64 alignment is flagged unless a comment explains it, and an ad-hoc
`[u8; 64]` field is flagged while the same text in a comment is not.
"""

import importlib.util
import pathlib
import tempfile
import unittest

_spec = importlib.util.spec_from_file_location(
    "check_cacheline_discipline",
    pathlib.Path(__file__).resolve().parent / "check-cacheline-discipline.py",
)
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


class CachelineDisciplineTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def write(self, name: str, text: str) -> pathlib.Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_adjacent_unpadded_atomics_fail(self):
        p = self.write(
            "bad.rs",
            "struct Counters {\n    hits: AtomicU64,\n    misses: AtomicU64,\n}\n",
        )
        findings = mod.check_file(p)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("CL-A", findings[0])
        self.assertTrue(findings[0].startswith(f"{p}:3:"), findings[0])

    def test_cache_padded_atomics_pass(self):
        p = self.write(
            "good.rs",
            "struct Counters {\n"
            "    hits: CachePadded<AtomicU64>,\n"
            "    misses: CachePadded<AtomicU64>,\n"
            "}\n",
        )
        self.assertEqual(mod.check_file(p), [])

    def test_pad_field_between_atomics_passes(self):
        p = self.write(
            "pad.rs",
            "struct Split {\n    head: AtomicUsize,\n    _pad: [u8; 64],\n    tail: AtomicUsize,\n}\n",
        )
        # _pad separates the atomics for CL-A; its byte array is CL-C.
        findings = mod.check_file(p)
        self.assertFalse(any("CL-A" in f for f in findings), findings)
        self.assertTrue(any("CL-C" in f for f in findings), findings)

    def test_single_atomic_passes(self):
        p = self.write("one.rs", "struct One {\n    hits: AtomicU64,\n}\n")
        self.assertEqual(mod.check_file(p), [])

    def test_repr_align_64_passes(self):
        p = self.write("align64.rs", "#[repr(align(64))]\nstruct Cell(AtomicU64);\n")
        self.assertEqual(mod.check_file(p), [])

    def test_repr_align_other_without_comment_fails(self):
        p = self.write("align128.rs", "#[repr(align(128))]\nstruct Cell(AtomicU64);\n")
        findings = mod.check_file(p)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("CL-B", findings[0])

    def test_repr_align_other_with_comment_passes(self):
        p = self.write(
            "align128c.rs",
            "// aarch64 big cores pull 128-byte pairs; see tokio-wasm cacheline.rs\n"
            "#[repr(align(128))]\nstruct Cell(AtomicU64);\n",
        )
        self.assertEqual(mod.check_file(p), [])

    def test_cfg_attr_align_with_comment_block_passes(self):
        p = self.write(
            "cfgattr.rs",
            "// s390x has 256-byte cachelines\n"
            "#[cfg_attr(\n"
            "    target_arch = \"s390x\",\n"
            "    repr(align(256))\n"
            ")]\n"
            "struct Cell(AtomicU64);\n",
        )
        self.assertEqual(mod.check_file(p), [])

    def test_ad_hoc_u8_pad_fails(self):
        p = self.write("u8pad.rs", "struct Pad {\n    _pad: [u8; 64],\n}\n")
        findings = mod.check_file(p)
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("CL-C", findings[0])

    def test_u8_pad_in_comment_passes(self):
        p = self.write("u8padc.rs", "// never do `[u8; 64]` padding\nstruct Pad;\n")
        self.assertEqual(mod.check_file(p), [])

    def test_non_rust_files_are_ignored(self):
        self.write("notes.md", "struct Bad {\n hits: AtomicU64,\n misses: AtomicU64,\n}\n")
        self.assertEqual(mod.files_from([self.root]), [])

    def test_walks_directories(self):
        self.write("a.rs", "struct A;\n")
        self.write("sub/b.rs", "struct B;\n")
        names = [f.name for f in mod.files_from([self.root])]
        self.assertEqual(names, ["a.rs", "b.rs"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
