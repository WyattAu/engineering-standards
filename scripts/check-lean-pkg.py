#!/usr/bin/env python3
"""check-lean-pkg: LEAN-PKG oracle — packaging, toolchain, gates, inventory.

Validates Lean proof packages against docs/lean-pkg.md (LEAN-PKG):
  LP-1 lakefile.toml metadata: name, version, description, license
  LP-2 lean-toolchain pinned and equal to the fleet baseline (--baseline)
  LP-3 a CI workflow gates on the sorry grep ("declaration uses")
  LP-4 README postulate/native_decide inventory exists when axioms exist
  LP-6 every proof file under the library source dir is covered by a
       lakefile.toml roots entry (orphans fail; lakefile.lean -> REVIEW note)
  LP-7 every git [[require]] is pinned to a tag or commit, never a branch
  LP-9 no non-proof module imports a proof module (interface/proof split)
  LP-10 module budgets (proof modules --max-proof-lines, all --max-lines)
  LP-11 import minimality: no umbrella import, aggregators are capstones,
        no cross-domain proof imports
  LP-12 CI computes an affected set and caches .lake keyed on the pin
  LP-13 *-spec/*-proofs packages carry a README '## Consuming' section

Packages are discovered by scanning a directory root for repos containing
lean-toolchain. Packages using lakefile.lean (Lean-DSL config) are reported
as REVIEW rather than failed: their shape cannot be parsed here without a
Lean toolchain, and guessing would be the false confidence this oracle
exists to prevent.

Usage:
    check-lean-pkg.py [--root DIR] [--baseline VER] [--json]
Exit codes: 0 clean, 1 findings, 2 usage error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

DEFAULT_BASELINE = "leanprover/lean4:v4.35.0"
DEFAULT_ROOT = os.path.expanduser("~/dev/src/github.com/WyattAu")
TOOLCHAIN_RE = re.compile(r"^leanprover/lean4:v\d+\.\d+\.\d+$")
META_FIELDS = ("name", "version", "description", "license")
IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z0-9_.'!]+)")
SKIP_DIRS = {".lake", ".git", "build", "target"}


def lean_modules(pkg: Path, srcdir: Path) -> dict[str, Path]:
    mods: dict[str, Path] = {}
    if not srcdir.is_dir():
        return mods
    for p in srcdir.rglob("*.lean"):
        parts = p.relative_to(pkg).parts
        if any(part.startswith(".") or part in SKIP_DIRS for part in parts):
            continue
        rel = p.relative_to(srcdir).with_suffix("")
        mods[".".join(rel.parts)] = p
    return mods


def is_proof(module: str) -> bool:
    parts = module.split(".")
    return any(p.lower() == "proofs" for p in parts[:-1]) or \
        parts[-1].lower().startswith("proof_")


def is_test(module: str) -> bool:
    return any(p.lower() in {"test", "tests"} for p in module.split(".")[:-1])


def proof_domain(module: str) -> str:
    parts = module.split(".")
    for i, p in enumerate(parts[:-1]):
        if p.lower() == "proofs":
            return parts[i + 1] if i + 1 < len(parts) - 1 else "root"
    return "root"


def import_graph(mods: dict[str, Path]) -> dict[str, list[str]]:
    graph: dict[str, list[str]] = {}
    for name, path in mods.items():
        targets = []
        for line in path.read_text(errors="replace").splitlines():
            m = IMPORT_RE.match(line)
            if m and m.group(1) in mods:
                targets.append(m.group(1))
        graph[name] = targets
    return graph



def graph_findings(pkg_name: str, mods: dict[str, Path],
                   graph: dict[str, list[str]], lib_names: set[str],
                   max_proof_lines: int, max_lines: int) -> list[str]:
    """LP-9, LP-10, LP-11: the import graph as an isolation contract."""
    findings: list[str] = []
    importers: dict[str, list[str]] = {}
    for src, targets in graph.items():
        for t in targets:
            importers.setdefault(t, []).append(src)

    # LP-9: proof modules are leaves for everyone outside the proof/test layer
    bad9 = [(s, t) for s, ts in graph.items() for t in ts
            if is_proof(t) and not is_proof(s) and not is_test(s)]
    if bad9:
        ex = ", ".join(f"{s} -> {t}" for s, t in bad9[:3])
        findings.append(f"{pkg_name}: {len(bad9)} non-proof imports of proof "
                        f"modules (LP-9; e.g. {ex})")

    # LP-10: module budget
    lines = {m: sum(1 for _ in p.open("rb")) for m, p in mods.items()}
    over_proof = {m: n for m, n in lines.items()
                  if is_proof(m) and n > max_proof_lines}
    over_any = {m: n for m, n in lines.items() if n > max_lines}
    if over_proof:
        worst = max(over_proof, key=over_proof.get)
        findings.append(f"{pkg_name}: {len(over_proof)} proof modules over "
                        f"{max_proof_lines} lines (LP-10; worst {worst} "
                        f"{over_proof[worst]})")
    if over_any:
        worst = max(over_any, key=over_any.get)
        findings.append(f"{pkg_name}: {len(over_any)} modules over "
                        f"{max_lines} lines (LP-10; worst {worst} "
                        f"{over_any[worst]})")

    # LP-11: umbrella imports, capstone quarantine, cross-domain proofs
    for lib in sorted(lib_names):
        hit = [m for m, ts in graph.items() if m != lib and lib in ts]
        if hit:
            findings.append(f"{pkg_name}: {len(hit)} modules import the "
                            f"umbrella root {lib} (LP-11)")
    aggs = [m for m in graph
            if is_proof(m) and sum(1 for t in graph[m] if is_proof(t)) >= 5]
    bad_agg = [(a, i) for a in aggs for i in importers.get(a, []) if is_proof(i)]
    if bad_agg:
        ex = ", ".join(f"{a} <- {i}" for a, i in bad_agg[:3])
        findings.append(f"{pkg_name}: {len(bad_agg)} proof imports of capstone "
                        f"aggregators (LP-11; e.g. {ex})")
    cross = [(s, t) for s, ts in graph.items() for t in ts
             if is_proof(s) and is_proof(t)
             and proof_domain(s) != proof_domain(t)]
    if cross:
        ex = ", ".join(f"{s} -> {t}" for s, t in cross[:3])
        findings.append(f"{pkg_name}: {len(cross)} cross-domain proof imports "
                        f"(LP-11; e.g. {ex})")
    return findings


def ci_findings(pkg_name: str, pkg: Path) -> list[str]:
    """LP-12: affected-set build and olean cache in CI."""
    findings: list[str] = []
    wf_dir = pkg / ".github" / "workflows"
    bodies = [wf.read_text(errors="replace") for wf in wf_dir.glob("*.y*ml")] \
        if wf_dir.is_dir() else []
    text = "\n".join(bodies)
    if not ("lean-import-graph" in text or "--changed" in text):
        findings.append(f"{pkg_name}: CI builds the whole package, no affected "
                        f"set (LP-12)")
    if not ((".lake" in text and "cache" in text.lower())
            or "lake-manifest" in text):
        findings.append(f"{pkg_name}: no .lake olean cache keyed on toolchain "
                        f"and manifest (LP-12)")
    return findings


def reuse_findings(pkg_name: str, pkg: Path, text: str) -> list[str]:
    """LP-7 pins and LP-13 consuming surface for shared proof packages."""
    findings: list[str] = []
    if re.search(r"-(spec|proofs)$", pkg_name):
        readme = pkg / "README.md"
        body = readme.read_text(errors="replace") if readme.is_file() else ""
        if "## Consuming" not in body:
            findings.append(f"{pkg_name}: proof package without README "
                            f"'## Consuming' section (LP-13)")
    for block in re.split(r"\[\[require\]\]", text)[1:]:
        body = block.split("[[")[0]
        if not re.search(r"^git\s*=", body, re.M):
            continue
        rev = re.search(r'^rev\s*=\s*"([^"]+)"', body, re.M)
        if not rev:
            findings.append(f"{pkg_name}: git require without rev pin (LP-7)")
        elif not re.match(r"^(v\d+\.\d+\.\d+|[0-9a-f]{40})$", rev.group(1)):
            findings.append(f"{pkg_name}: git require pinned to "
                            f"'{rev.group(1)}', not a tag or commit (LP-7)")
    return findings


def check_package(pkg: Path, baseline: str, siblings: set[Path],
                  max_proof_lines: int = 400, max_lines: int = 800) -> list[str]:
    findings: list[str] = []
    name = pkg.name

    # git worktree of another scanned repo? Its branch state is historical;
    # report the main repo instead of four duplicate findings.
    dotgit = pkg / ".git"
    if dotgit.is_file():
        gitdir = dotgit.read_text().strip()
        m = re.match(r"gitdir: (.+)/\.git/worktrees/", gitdir)
        if m and Path(m.group(1)) in siblings:
            return [f"{name}: worktree of {Path(m.group(1)).name} — see main repo"]

    # LP-2 toolchain pin
    tc = pkg / "lean-toolchain"
    if not tc.is_file():
        return [f"{name}: no lean-toolchain (LP-2 FAIL)"]
    pin = tc.read_text().strip()
    if not TOOLCHAIN_RE.match(pin):
        findings.append(f"{name}: toolchain pin '{pin}' not leanprover/lean4:vX.Y.Z (LP-2)")
    elif pin != baseline:
        findings.append(f"{name}: toolchain {pin} != baseline {baseline} (LP-2 drift)")

    lf_toml = pkg / "lakefile.toml"
    lf_lean = pkg / "lakefile.lean"
    if lf_lean.is_file() and not lf_toml.is_file():
        findings.append(f"{name}: lakefile.lean: REVIEW (LP-1/LP-6 not machine-checkable)")
        mods = lean_modules(pkg, pkg)
        graph = import_graph(mods)
        findings.extend(graph_findings(name, mods, graph, set(),
                                       max_proof_lines, max_lines))
        findings.extend(ci_findings(name, pkg))
        return findings
    if not lf_toml.is_file():
        findings.append(f"{name}: no lakefile (LP-1 FAIL)")
        return findings
    text = lf_toml.read_text()

    has_requires = "[[require]]" in text or "[require]" in text
    has_libs = "[[lean_lib]]" in text or "[lean_lib]" in text
    if has_requires and not has_libs:
        # Consumer shim: requires proof packages, owns no proof source.
        # LP-2/LP-3 still apply; LP-1/LP-4/LP-6 are package concerns.
        if pin != baseline:
            findings.append(f"{name}: consumer toolchain {pin} != baseline {baseline} (LP-2)")
        ci_ok = False
        wf_dir = pkg / ".github" / "workflows"
        if wf_dir.is_dir():
            for wf in wf_dir.glob("*.y*ml"):
                if ("lean-action" in wf.read_text(errors="replace")
                        or "elan" in wf.read_text(errors="replace")) \
                        and "declaration uses" in wf.read_text(errors="replace"):
                    ci_ok = True
                    break
        if not ci_ok:
            findings.append(f"{name}: consumer shim lacks CI sorry gate (LP-3)")
        findings.extend(reuse_findings(name, pkg, text))
        if findings:
            return findings
        return []

    # LP-1 metadata
    for field in META_FIELDS:
        if not re.search(rf"^{field}\s*=", text, re.M):
            findings.append(f"{name}: lakefile.toml missing '{field}' (LP-1)")

    # LP-3 sorry gate in CI
    ci_ok = False
    wf_dir = pkg / ".github" / "workflows"
    if wf_dir.is_dir():
        for wf in wf_dir.glob("*.y*ml"):
            body = wf.read_text(errors="replace")
            if ("lean-action" in body or "elan" in body) and "declaration uses" in body:
                ci_ok = True
                break
    if not ci_ok:
        findings.append(f"{name}: no CI sorry gate (lean-action/elan + 'declaration uses') (LP-3)")

    # LP-4 postulate inventory when axioms exist
    src_axioms = 0
    for lean in pkg.glob("src/**/*.lean"):
        src_axioms += len(re.findall(r"^axiom\b", lean.read_text(errors="replace"), re.M))
    readme = pkg / "README.md"
    if src_axioms and readme.is_file():
        body = readme.read_text(errors="replace")
        if "ostulate" not in body and "xiom" not in body:
            findings.append(f"{name}: {src_axioms} axioms, no README inventory (LP-4)")

    # LP-6 roots coverage (lakefile.toml only)
    # Parse [[lean_lib]] blocks: explicit `roots`, else the lib name is the
    # umbrella root (module L.lean + L/**). [[lean_exe]] root modules count.
    lib_blocks = re.split(r"\[\[lean_lib\]\]", text)[1:]
    covered_roots: set[str] = set()
    for block in lib_blocks:
        stop = block.find("[[")
        body = block[:stop] if stop != -1 else block
        lib_name = re.search(r'^name\s*=\s*"([^"]+)"', body, re.M)
        roots_m = re.search(r'roots\s*=\s*\[([^\]]*)\]', body, re.S)
        explicit = re.findall(r'"([^"]+)"', roots_m.group(1)) if roots_m else []
        if explicit:
            covered_roots.update(explicit)
        elif lib_name:
            covered_roots.add(lib_name.group(1))
    for exe_root in re.findall(r'\[\[lean_exe\]\][^[]*?root\s*=\s*"([^"]+)"', text, re.S):
        covered_roots.add(exe_root)
    root_norm = {r.replace(".", "/").removesuffix(".lean") for r in covered_roots}
    srcdir = Path(pkg)
    m = re.search(r'^srcDir\s*=\s*"([^"]+)"', text, re.M)
    if m:
        srcdir = pkg / m.group(1)
    if srcdir.is_dir():
        files = {
            str(p.relative_to(srcdir))
            for p in srcdir.rglob("*.lean")
            if not any(part.startswith(".") or part in SKIP_DIRS
                       for part in p.relative_to(pkg).parts)
        }
        for f in sorted(files):
            stem = f.removesuffix(".lean")
            ok = any(
                stem == r or stem.startswith(r + "/") or stem.endswith("/" + r)
                for r in root_norm
            )
            if not ok:
                findings.append(f"{name}: {f} not covered by any lakefile root (LP-6)")

    # LP-9/LP-10/LP-11: the import graph as an isolation contract
    lib_names: set[str] = set()
    for block in lib_blocks:
        lm = re.search(r'^name\s*=\s*"([^"]+)"', block, re.M)
        if lm:
            lib_names.add(lm.group(1))
    mods = lean_modules(pkg, srcdir)
    graph = import_graph(mods)
    findings.extend(graph_findings(name, mods, graph, lib_names,
                                   max_proof_lines, max_lines))
    findings.extend(ci_findings(name, pkg))
    findings.extend(reuse_findings(name, pkg, text))
    return findings


def main() -> int:
    ap = argparse.ArgumentParser(description="LEAN-PKG oracle")
    ap.add_argument("--root", default=DEFAULT_ROOT, help="directory scanned for packages")
    ap.add_argument("--baseline", default=DEFAULT_BASELINE, help="fleet toolchain baseline")
    ap.add_argument("--max-proof-lines", type=int, default=400,
                    help="LP-10 budget for proof modules")
    ap.add_argument("--max-lines", type=int, default=800,
                    help="LP-10 budget for any module")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if not Path(args.root).is_dir():
        print(f"check-lean-pkg: root not found: {args.root}", file=sys.stderr)
        return 2

    pkgs = sorted(
        p.parent for p in Path(args.root).glob("*/lean-toolchain")
    )
    if not pkgs:
        print(f"check-lean-pkg: no lean packages under {args.root}")
        return 0

    siblings = {p.parent.resolve() for p in Path(args.root).glob("*/lean-toolchain")}
    all_findings: dict[str, list[str]] = {}
    for pkg in pkgs:
        f = check_package(pkg, args.baseline, siblings,
                          args.max_proof_lines, args.max_lines)
        if f:
            all_findings[pkg.name] = f

    if args.json:
        print(json.dumps({"baseline": args.baseline, "packages": len(pkgs),
                          "findings": all_findings}, indent=2))
    else:
        print(f"check-lean-pkg: {len(pkgs)} packages, baseline {args.baseline}")
        for pkg, f in all_findings.items():
            for line in f:
                print(f"  ✗ {line}")
        clean = len(pkgs) - len(all_findings)
        print(f"  {clean}/{len(pkgs)} clean" if clean else "  0 packages clean")
    return 1 if all_findings else 0


if __name__ == "__main__":
    sys.exit(main())
