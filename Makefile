# CI-CORE C6: the standard-bearer consumes the OMNI verb set.
# Scripts are canonical (AGENTS.md contract 5); these verbs only sequence them.
# Networked/advisory gates (check-pin-consistency, audit-repo-settings,
# zizmor, scorecard) stay in their workflows, not in `make ci`.

CRATE := .

.PHONY: build test lint fmt fmt-check coverage contract trend survey ci

build:
	python3 -m compileall -q scripts
	python3 -c "import yaml, pathlib, sys; \
		[ yaml.safe_load(p.read_text()) for p in pathlib.Path('.github/workflows').glob('*.y*ml') ]; \
		print('workflows parse OK')"

test:
	@fail=0; for t in scripts/test-*.py; do \
		python3 "$$t" >/dev/null 2>&1 || { echo "FAIL $$t"; fail=1; }; \
	done; [ $$fail -eq 0 ] && echo "all script self-tests pass" || exit 1

lint:
	python3 scripts/check-adr.py --dir docs/adr
	python3 scripts/check-standards-index.py
	python3 scripts/check-llms-links.py llms.txt
	python3 scripts/estate-yaml-lint.py estate.yml
	python3 scripts/check-estate-schema.py
	python3 scripts/check-gate-help.py
	@for f in .github/workflows/*.yml; do python3 scripts/estate-yaml-lint.py "$$f" || exit 1; done

secrets:
	python3 scripts/check-secrets-hygiene.py

registry-drift:
	python3 scripts/check-registry-drift.py

survey:
	# Estate-level analysis reports (each prints its own numbers).
	python3 scripts/gate-roi.py
	python3 scripts/check-cron-collisions.py --threshold 8 || true
	python3 scripts/check-crate-duplication.py || true
	python3 scripts/check-target-mount.py
	python3 scripts/check-stuck-work.py || true
	python3 scripts/check-incident-gates.py || true
	python3 scripts/check-exceptions.py || true

fmt:
	python3 scripts/sweep-doc-style.py --write docs *.md

fmt-check:
	python3 scripts/check-doc-style.py

coverage:
	python3 scripts/check-standards-index.py

contract:
	python3 scripts/check-adr.py --dir docs/adr
	python3 scripts/check-provenance.py

trend:
	# Appends one ci-audit line to docs/metrics/ci-audit-history.jsonl.
	# Local-only by design: the audit needs the estate checked out beside us.
	python3 scripts/ci-audit.py --exclude-forks --json | python3 scripts/ci-audit-trend.py

ci: build test lint coverage contract
	@python3 scripts/check-doc-style.py >/dev/null 2>&1 || \
		echo "ADVISORY: em-dash findings remain (mirrors doc-style.yml continue-on-error until the estate ledger sweep graduates)"
	@echo "CI-CORE canon gates: all green"
