#!/usr/bin/env python3
"""scaffold-kit: generate a new estate kit repo from the OmniRust template,
with every lesson from the Dec-2026 kit wave encoded (ADR-0038/0039/0040/0041
and the fleet-kit reference repo).

What it does, in order:
  1. validates the name (kebab-case, not in estate.yml, crates.io free)
  2. refuses without --consumer (ADR-0040: no kit without a named consumer)
  3. runs copier (OmniRust-template, --defaults) into the dev root
  4. applies the fleet-kit adaptation: crate rename, zero-dep contract
     surface, forgejo mirror, coverage regex, fuzz repoint, build script
  5. writes the four contract docs with the consumer named
  6. prints the estate.yml entry block for the operator (reservation
     per ADR-0037; landing it is the operator's commit)

What it does NOT do: create the GitHub repo, push, or touch estate.yml -
those stay operator actions (ADR-0037 §2: reservation lands with the
manifest entry, in the operator's commit).

Usage:
  python3 scripts/scaffold-kit.py NAME --consumer REPO [--area AREA]
      [--crates NAME2,...] [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = pathlib.Path.home() / "dev/src/github.com/WyattAu/OmniRust-template"
MANIFEST = HERE.parent / "estate.yml"
UA = "estate-scaffold-kit (+https://github.com/WyattAu/engineering-standards)"

NAME_RE = re.compile(r"^[a-z][a-z0-9-]*[a-z0-9]$")


def fail(msg: str) -> None:
    print(f"scaffold-kit: REFUSED: {msg}", file=sys.stderr)
    sys.exit(1)


def crates_io_free(name: str) -> bool:
    req = urllib.request.Request(
        f"https://crates.io/api/v1/crates/{name}", headers={"User-Agent": UA}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.load(resp).get("crate") is None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return True
        raise SystemExit(f"scaffold-kit: crates.io probe failed ({e.code}); retry")
    except Exception as e:
        raise SystemExit(f"scaffold-kit: crates.io unreachable: {e}")


def in_manifest(needle: str) -> bool:
    return needle in MANIFEST.read_text()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", help="kit/repo name, kebab-case")
    ap.add_argument("--consumer", required=True,
                    help="named first consumer repo (ADR-0040)")
    ap.add_argument("--area", default="infra", help="estate.yml area")
    ap.add_argument("--crates", default="",
                    help="comma-separated planned crate names (default: the kit name)")
    ap.add_argument("--out", default="",
                    help="destination (default: ~/dev/src/github.com/WyattAu/NAME)")
    args = ap.parse_args()

    name = args.name
    if not NAME_RE.match(name):
        fail(f"name '{name}' is not kebab-case")
    if in_manifest(f"\n  {name}:"):
        fail(f"'{name}' already has an estate.yml entry")
    planned = [c.strip() for c in args.crates.split(",") if c.strip()] or [name]
    for crate in planned:
        if not NAME_RE.match(crate):
            fail(f"crate name '{crate}' is not kebab-case")
        if in_manifest(f"- {crate}\n") or f"- {crate}\n" in MANIFEST.read_text():
            fail(f"crate '{crate}' already appears in the manifest")
        if not crates_io_free(crate):
            fail(f"crates.io name '{crate}' is taken; rename before scaffolding "
                 f"(money -> decimal-money is the precedent)")

    dest = pathlib.Path(args.out or str(
        pathlib.Path.home() / f"dev/src/github.com/WyattAu/{name}"))
    if dest.exists():
        fail(f"destination {dest} exists")

    subprocess.run(["copier", "copy", "--defaults", str(TEMPLATE), str(dest)],
                   check=True)

    # --- the fleet-kit adaptation, parameterized ------------------------
    root = dest / "Cargo.toml"
    root.write_text(re.sub(
        r"\[workspace\.dependencies\][\s\S]*?(?=\n# Estate release profile)",
        "# Zero runtime dependencies at 0.1.0-dev: pure types and explicit-\n"
        "# parameter logic; deps enter when a crate actually uses them.\n",
        root.read_text(), count=1))
    root.write_text(root.read_text().replace(
        "https://github.com/WyattAu/OmniRust-template",
        f"https://github.com/WyattAu/{name}"))
    for omni in (dest / "crates").glob("omni-*"):
        import shutil
        shutil.rmtree(omni)
    (dest / "crates" / name).mkdir(parents=True)
    description = ("TODO: one paragraph; the consumer (see AGENTS.md) "
                   "is the acceptance bar (ADR-0040).")
    (dest / "crates" / name / "Cargo.toml").write_text(
        f'[package]\nname = "{name}"\ndescription = "{description}"\n'
        'version.workspace = true\nedition.workspace = true\n'
        'rust-version.workspace = true\nlicense.workspace = true\n'
        'authors.workspace = true\nrepository.workspace = true\n\n'
        '[features]\ndefault = ["std"]\nstd = []\n\n[lints]\nworkspace = true\n')
    (dest / "crates" / name / "src").mkdir()
    (dest / "crates" / name / "src" / "lib.rs").write_text(
        '#![forbid(unsafe_code)]\n#![cfg_attr(not(feature = "std"), no_std)]\n'
        f'//! {name}: contract crate. See AGENTS.md; consumer per ADR-0040.\n\n'
        'extern crate alloc;\n')
    scripts = dest / "scripts" / "reproducible-build.sh"
    scripts.write_text(scripts.read_text().replace("-p omni-core", f"-p {name}"))
    fuzz_toml = dest / "fuzz" / "Cargo.toml"
    fuzz_toml.write_text(fuzz_toml.read_text()
                         .replace("omnirust-fuzz", f"{name}-fuzz")
                         .replace("[dependencies.omni-core]", "[dependencies." + name + "]")
                         .replace('"../crates/omni-core"', f'"../crates/{name}"'))
    for stale in (dest / "fuzz" / "fuzz_targets").glob("*.rs"):
        stale.unlink()
    ci = dest / ".github" / "workflows" / "ci.yml"
    ci.write_text(ci.read_text().replace(
        "coverage-ignore-regex: xtask/src|omni-service/src/main.rs",
        "coverage-ignore-regex: xtask/src"))
    forgejo = dest / ".forgejo" / "workflows"
    forgejo.mkdir(parents=True, exist_ok=True)
    (forgejo / "ci.yml").write_text(
        "# Forgejo-side CI (ADR-0035: Forgejo is CI origin, GitHub is mirror).\n"
        "name: CI\n\non:\n  push:\n    branches: [main]\n  pull_request:\n\n"
        "permissions:\n  contents: read\n\njobs:\n  quality:\n"
        "    uses: WyattAu/engineering-standards/.forgejo/workflows/rust-kit.yml"
        "@kit-fj-v1\n    with:\n      tier: a\n      all-features: true\n")

    # --- contract docs (consumer named per ADR-0040) --------------------
    crates_block = ", ".join(f"`{c}`" for c in planned)
    (dest / "AGENTS.md").write_text(
        f"# AGENTS.md — instructions for AI coding agents\n\n"
        f"Project: **{name}** — estate contract kit.\n\n"
        f"Provenance: namespace ADR-0037 (crates_planned: {crates_block}; "
        "measured free at scaffold time) · consumer cap ADR-0040 (named first "
        f"consumer: {args.consumer}) · semver ADR-0041 (0.x, breaking = MINOR; "
        "1.0 earned) · scope recorded in the operating ADR.\n\n"
        "## Non-negotiable contract\n\n"
        "1. **Scripts are canonical.** make wraps scripts; CI runs the same "
        "scripts. NEVER add CI-only steps.\n"
        "2. **Pure contract.** No IO in the lib; clocks and transport are "
        "arguments or feature-gated adapters.\n"
        "3. **Never weaken the gates.** Coverage, lints, policy lower only via "
        "an ADR with justification.\n"
        "4. **Decisions get ADRs.** docs/adr/NNNN-*.md, Status/Context/"
        "Decision/Consequences.\n\n"
        "## Commands\n\n- `make ci` — the merge gate\n- `make vet` — keep "
        "supply-chain/ committed\n")
    (dest / "README.md").write_text(
        f"# {name}\n\nEstate contract kit (ADR-0040 consumer: {args.consumer}).\n\n"
        "```sh\nmake ci   # contract + fmt-check + lint + test + vet\n```\n")
    (dest / "REQUIREMENTS.md").write_text(
        "# Requirements\n\n| ID | Requirement | Priority |\n|----|-------------|"
        "----------|\n| REQ-001 | Fill before implementation: the contract "
        "surface and its named consumer | MUST |\n")
    (dest / "ARCHITECTURE.md").write_text(
        "# Architecture\n\nLane 4 (io-lanes): pure logic; transport is a "
        "feature-gated adapter.\n")

    entry = (f"  {name}:\n"
             f"    area: {args.area}\n"
             f"    status: support\n"
             f"    notes: \"Contract kit (ADR-0040 consumer: {args.consumer}). "
             f"Created 2026-12-17. Names reserved per ADR-0037.\"\n"
             f"    crates_planned:\n" +
             "".join(f"      - {c}\n" for c in planned))
    print("scaffold-kit: OK", dest)
    print("\n--- paste into estate.yml (repos: section) ---\n")
    print(entry, end="")
    print("\nnext: run the gates in the new repo, create the GitHub repo, "
          "and land the manifest entry in the same commit as the repo's "
          "first push (ADR-0037 §2).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
