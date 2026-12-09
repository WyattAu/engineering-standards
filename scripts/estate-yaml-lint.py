#!/usr/bin/env python3
"""estate-yaml-lint: reject duplicate keys in estate.yml.

yaml.safe_load silently lets the LAST duplicate key win, which twice
bit the registry (sat-kit 2026-12-04, keymoat 2026-12-09: a stale
entry shadowed fresh data via last-wins). This lint parses with a
strict loader that raises on any duplicate mapping key.

Exit 0 clean; exit 1 with a list of dupes otherwise. estate-audit.py
runs this before parsing so shadowed data can never pass an audit.
"""
import sys
import pathlib

import yaml


class StrictSafeLoader(yaml.SafeLoader):
    """SafeLoader that errors on duplicate mapping keys."""


def _no_duplicate_keys(loader: StrictSafeLoader, node: yaml.Node, deep: bool = False):
    seen = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise ValueError(
                f"duplicate mapping key {key!r} "
                f"(lines {seen[key] + 1} and {key_node.start_mark.line + 1})"
            )
        seen[key] = key_node.start_mark.line
    return loader.construct_mapping(node, deep)


StrictSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _no_duplicate_keys
)


def main() -> int:
    target = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "estate.yml")
    try:
        with target.open() as f:
            yaml.load(f, Loader=StrictSafeLoader)
    except (ValueError, yaml.YAMLError) as e:
        print(f"estate-yaml-lint: FAIL {target}: {e}", file=sys.stderr)
        return 1
    print(f"estate-yaml-lint: OK {target} (no duplicate keys)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
