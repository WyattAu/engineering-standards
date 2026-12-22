#!/usr/bin/env python3
"""Whole-step transformer: converts a GitHub Actions workflow to a Forgejo
Actions workflow with zero line splicing.

Rules:
- Drop whole steps: harden-runner, rust-cache, taiki-e, stable-dtolnay
- Keep whole steps: nightly-dtolnay (miri/features-matrix need it)
- Rewrite URLs: actions/checkout + upload/download-artifact → code.forgejo.org
- Validate: YAML parse, orphan-with scan, empty-with scan, github-relative scan

Usage:
  kit-transform.py --input <github.yml> --output <forgejo.yml> [--validate]
  kit-transform.py --validate <forgejo.yml>  # validate an existing file
  kit-transform.py --golden <input> <expected-output>  # test against a golden file
"""
import re, sys, yaml

DROP_BLOBS = [
    "step-security/harden-runner",
    "Swatinem/rust-cache",
    "taiki-e/install-action",
]
KEEP_BLOBS = ["toolchain: nightly"]
URL_REWRITES = [
    ("uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1  # v7.0.1",
     "uses: https://code.forgejo.org/actions/checkout@v4"),
    ("uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9  # v7.0.2",
     "uses: https://code.forgejo.org/actions/upload-artifact@v4"),
    ("uses: actions/download-artifact@3e5f45b2cfb9172054b4087a40e8e0b5a5461e7c  # v8.0.1",
     "uses: https://code.forgejo.org/actions/download-artifact@v4"),
]

def is_step_start(line):
    return line.strip().startswith('- ') and line.startswith('      ')

def transform(lines, stats=None):
    stats = stats or {}
    out = []
    i = 0
    while i < len(lines):
        l = lines[i]
        if is_step_start(l):
            step = [l]
            i += 1
            while i < len(lines) and lines[i].startswith('        '):
                step.append(lines[i]); i += 1
            blob = ''.join(step)
            if any(d in blob for d in DROP_BLOBS):
                for d in DROP_BLOBS:
                    if d in blob: stats[f'dropped:{d.split("/")[0]}'] = stats.get(f'dropped:{d.split("/")[0]}', 0) + 1
                continue
            if 'dtolnay/rust-toolchain' in blob and 'toolchain: nightly' not in blob:
                stats['dropped:dtolnay-stable'] = stats.get('dropped:dtolnay-stable', 0) + 1
                continue
            for old, new in URL_REWRITES:
                step = [x.replace(old, new) for x in step]
            out.extend(step); stats['kept'] = stats.get('kept', 0) + 1
            continue
        out.append(l); i += 1
    return out, stats

def validate(path):
    """Structural validation: YAML, orphan-with, empty-with, github-relative."""
    errors = []
    text = open(path).read()
    try:
        yaml.safe_load(text)
    except yaml.YAMLError as e:
        errors.append(f'YAML: {e}')
    else:
        try:
            doc = yaml.safe_load(text)
            on = doc.get(True) or doc.get('on') or {}
            inputs = (on.get('workflow_call') or {}).get('inputs') or {}
            bad = [k for k, v in inputs.items() if v.get('type') not in ('string', 'boolean', 'number')]
            if bad:
                errors.append(f'workflow_call inputs missing type (forgejo schema): {bad}')
        except Exception:
            pass
    ls = text.splitlines(True)
    for n, l in enumerate(ls, 1):
        if l.count('${{') != l.count('}}'):
            errors.append(f'unbalanced expression braces at line {n}')

    for i, l in enumerate(ls):
        if l.rstrip('\n') == '        with:':
            j = i - 1
            while j >= 0 and ls[j].strip() == '': j -= 1
            prev = ls[j] if j >= 0 else ''
            if prev.startswith('      #'):
                errors.append(f'orphan-with at line {i+1}')
            if i+1 < len(ls) and ls[i+1].startswith('      - '):
                errors.append(f'empty-with at line {i+1}')
    for i, l in enumerate(ls):
        m = re.match(r'\s+uses: (actions/\S+)', l)
        if m:
            errors.append(f'github-relative uses at line {i+1}: {m.group(1)}')
    return errors

def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', '-i', help='GitHub Actions workflow to transform')
    ap.add_argument('--output', '-o', help='Forgejo Actions workflow output')
    ap.add_argument('--validate', '-V', metavar='FILE', help='Validate a Forgejo workflow')
    ap.add_argument('--golden', metavar=('INPUT', 'EXPECTED'), nargs=2, help='Test against a golden file')
    args = ap.parse_args()

    if args.validate:
        errors = validate(args.validate)
        if errors:
            for e in errors: print(f'FAIL: {e}', file=sys.stderr)
            sys.exit(1)
        print('OK')
        return

    if args.golden:
        inp, expected_path = args.golden
        lines = open(inp).readlines()
        result, stats = transform(lines)
        header = ('# kit-fj-v1 (forgejo): ported from .github/workflows/rust-kit.yml@kit-v1\n'
                  '# by the estate-image transformer.\n')
        result_text = header + ''.join(result)
        expected = open(expected_path).read()
        if result_text != expected:
            import difflib
            for line in difflib.unified_diff(expected.splitlines(True), result_text.splitlines(True), 'expected', 'actual'):
                print(line, end='')
            sys.exit(1)
        print('golden OK')
        return

    if args.input and args.output:
        lines = open(args.input).readlines()
        result, stats = transform(lines)
        header = ('# kit-fj-v1 (forgejo): ported from .github/workflows/rust-kit.yml@kit-v1\n'
                  '# by the estate-image transformer.\n')
        open(args.output, 'w').write(header + ''.join(result))
        errors = validate(args.output)
        if errors:
            for e in errors: print(f'FAIL: {e}', file=sys.stderr)
            sys.exit(1)
        print('OK:', stats)
        return

    ap.print_help()

if __name__ == '__main__':
    main()
