#!/usr/bin/env python3
"""check-estate-schema: validate estate.yml against docs/estate.schema.json.

Stdlib-only subset validator (type, required, properties, additionalProperties
as a schema, items, enum) - the estate's Python policy allows no jsonschema
dependency in CI.

Usage: check-estate-schema.py [--schema PATH] [--estate PATH]
Exit: 0 valid, 1 violations, 2 input error.
"""
from __future__ import annotations
import argparse, json, pathlib, sys
import yaml

ES = pathlib.Path(__file__).resolve().parents[1]
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}


def validate(value, schema, path: str, out: list[str]) -> None:
    t = schema.get("type")
    if isinstance(t, list):  # standard multi-type form: any one matches
        if not any(isinstance(value, TYPES[x]) for x in t):
            out.append(f"{path}: expected one of {t}, got {type(value).__name__}")
            return
        t = None
    if t:
        expected = TYPES[t]
        if t == "integer" and isinstance(value, bool):  # bool is an int subclass
            out.append(f"{path}: expected integer, got boolean")
            return
        if not isinstance(value, expected):
            out.append(f"{path}: expected {t}, got {type(value).__name__}")
            return
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{path}: {value!r} not in {schema['enum']}")
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                out.append(f"{path}: missing required key '{req}'")
        props = schema.get("properties") or {}
        extra = schema.get("additionalProperties", True)
        for k, v in value.items():
            if k in props:
                validate(v, props[k], f"{path}.{k}", out)
            elif isinstance(extra, dict):
                validate(v, extra, f"{path}.{k}", out)
            elif extra is False:
                out.append(f"{path}: unexpected key '{k}'")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            validate(item, schema["items"], f"{path}[{i}]", out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema", type=pathlib.Path, default=ES / "docs/estate.schema.json")
    ap.add_argument("--estate", type=pathlib.Path, default=ES / "estate.yml")
    args = ap.parse_args()
    try:
        schema = json.loads(args.schema.read_text())
        data = yaml.safe_load(args.estate.read_text())
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"check-estate-schema: {exc}", file=sys.stderr)
        return 2
    errors: list[str] = []
    validate(data, schema, "estate", errors)
    for e in errors[:20]:
        print(f"FAIL {e}")
    print(f"\nestate.yml vs schema: {len(errors)} violation(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
