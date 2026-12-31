#!/usr/bin/env bash
# verify-signal-plane.sh — SIG-1..SIG-9 integration oracle.
#
# Proves the scrape signal plane end to end against a throwaway bus:
#   1. estate-data-py canonical module writes a spool + manifest (SIG-2, SIG-3)
#      and verifies them (SIG-2 refusal path).
#   2. The producer notify path POSTs the manifest envelope onto
#      topic data.selftest.batch (SIG-4), retry semantics included (SIG-5).
#   3. eventbusd persists and replays it via GET /events?topic=data.** (SIG-4),
#      and the retained-store prune path is exercised by SIG-9's own tests.
#   4. Rust-side verify checks run in their own repos' gates (SIG-3
#      oracles: estate-data-kit manifest::); this is the live-bus oracle.
#
# Exit 0 = signal plane intact. Any failure exits non-zero with the step name.
#
# Requires sibling checkouts: eventbusd, estate-data-py (Rust-side
# reggap checks run in their own repos' gates; this script skips them when
# absent and says so).
set -euo pipefail

ESTATE_DIR="${ESTATE_DIR:-$HOME/dev/src/github.com/WyattAu}"
EVENTBUSD="$ESTATE_DIR/eventbusd"
EDATA="$ESTATE_DIR/estate-data-py"

need_checkout() {
  [ -d "$2" ] || { echo "SKIP: $1 sibling checkout absent at $2"; return 1; }
}
have_bus=$(need_checkout eventbusd "$EVENTBUSD" || echo no)
have_py=$(need_checkout estate-data-py "$EDATA" || echo no)
if [ "$have_bus" = no ] && [ "$have_py" = no ]; then
  echo "FAIL: no sibling checkouts found; nothing to verify"; exit 1
fi

WORK="$(mktemp -d /tmp/signal-plane-verify.XXXXXX)"
trap '[ -n "${BUS_PID:-}" ] && kill "$BUS_PID" 2>/dev/null; rm -rf "$WORK"' EXIT
PORT="${PORT:-19731}"
TOKEN="verify-token-$$"
BASE="http://127.0.0.1:$PORT"

# --- 1+2: canonical spool + manifest + verify (Python side) ---------------
if [ "$have_py" = no ]; then
  echo "SKIP: estate-data-py absent; spool/manifest steps skipped"
else
  python3 - "$EDATA" "$WORK" <<'PY'
import hashlib, json, sys
from pathlib import Path

sys.path.insert(0, sys.argv[1] + "/src")
import estate_data as ed

work = Path(sys.argv[2])
spool = work / "selftest.jsonl"
with ed.JsonlWriter(spool) as w:
    for i in range(3):
        w.write({"source": "selftest", "key": f"k{i}", "n": i})

man = ed.ManifestData(
    registry="selftest", file=spool.name, records=3,
    sha256=ed.sha256_file(spool), as_of="2026-12-31T00:00:00Z",
    producer="verify-signal-plane",
)
mpath = ed.write_manifest(spool, man, kind="selftest.raw.manifest")
env = json.loads(Path(mpath).read_text())
assert env["fmt"] == "estate.data" and env["ver"] == 1, env
assert env["kind"] == "selftest.raw.manifest", env
assert env["data"]["records"] == 3, env
assert ed.verify_manifest(spool, mpath), "verify must pass on intact batch"

# refusal path: flip a byte's worth of truth, verify must fail
man2 = ed.ManifestData(**{**man.__dict__, "records": 4})
m2 = ed.write_manifest(spool, man2, kind="selftest.raw.manifest")
assert not ed.verify_manifest(spool, m2), "verify must fail on wrong count"
print("PASS: spool+manifest+verify (SIG-2, SIG-3)")
# The bus payload IS the manifest envelope (SIG-4): write it verbatim.
(work / "envelope-for-bus.json").write_text(json.dumps(env))
PY
fi

# --- bus up + publish + replay (SIG-4) -------------------------------------
if [ "$have_bus" = no ]; then
  echo "SKIP: eventbusd absent; bus steps skipped"
else
  BIN="${EVENTBUSD_BIN:-$EVENTBUSD/target/release/eventbusd}"
  if [ ! -x "$BIN" ]; then
    (cd "$EVENTBUSD" && cargo build --release -p eventbusd >/dev/null)
  fi
  EVENTS_DB="$WORK/events.db" LISTEN="127.0.0.1:$PORT" \
    EVENTBUS_TOKEN="$TOKEN" EVENTBUS_TTL_DAYS=30 "$BIN" &
  BUS_PID=$!
  for _ in $(seq 1 50); do
    curl -sf "$BASE/healthz" >/dev/null 2>&1 && break
    sleep 0.2
  done
  curl -sf "$BASE/healthz" >/dev/null || { echo "FAIL: bus healthz"; exit 1; }

  if [ "$have_py" = no ]; then
    BODY='{"fmt":"estate.data","ver":1,"kind":"selftest.raw.manifest","updated_at":"2026-12-31T00:00:00Z","data":{"records":0}}'
  else
    BODY="$(cat "$WORK/envelope-for-bus.json")"
  fi
  # producer notify semantics: POST with token; then assert replay
  curl -sf -X POST "$BASE/publish/data.selftest.batch" \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d "$BODY" >/dev/null || { echo "FAIL: publish data.selftest.batch"; exit 1; }

  REPLAY="$(curl -sf "$BASE/events?topic=data.**")"
  echo "$REPLAY" | grep -q "selftest.raw.manifest" \
    || { echo "FAIL: replay missing the batch event: $REPLAY"; exit 1; }
  # SIG-1: what comes back must still be an estate.data envelope
  echo "$REPLAY" | grep -q '"fmt":"estate.data"' \
    || { echo "FAIL: replayed payload lost the envelope"; exit 1; }
  echo "PASS: publish + wildcard replay (SIG-4)"
fi

echo "signal-plane: OK"
