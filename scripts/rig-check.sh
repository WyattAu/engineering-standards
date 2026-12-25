#!/usr/bin/env bash
# rig-check: the environment freshness gate before any diagnostic or
# measurement run (CAMPAIGN-PROCEDURE CP-3, INV-1, INV-3).
#
# Verifies, and fails loudly on:
#   1. the binary under test is built from the current head: the mtime is
#      not older than the last commit that touches its sources, or a
#      --expect-hash matches the actual sha256;
#   2. the box load is under the declared ceiling (shared boxes inflate
#      tick latencies: the load is the measurement's validity, not a detail);
#   3. the ports the run needs are free.
#
# usage:
#   rig-check.sh --binary ./tide-server --repo . [--expect-hash <sha256>]
#               [--max-load 8] [--ports 7100-7115] [--sources crates/server/src]
#
# exit codes: 0 clean, 1 a check failed (the run must not start), 2 usage.
set -euo pipefail

BIN=""
REPO="."
EXPECT_HASH=""
MAX_LOAD=""
PORTS=""
SOURCES=""

while [ $# -gt 0 ]; do
  case "$1" in
    --binary) BIN=$2; shift 2 ;;
    --repo) REPO=$2; shift 2 ;;
    --expect-hash) EXPECT_HASH=$2; shift 2 ;;
    --max-load) MAX_LOAD=$2; shift 2 ;;
    --ports) PORTS=$2; shift 2 ;;
    --sources) SOURCES=$2; shift 2 ;;
    *) echo "rig-check: unknown arg $1" >&2; exit 2 ;;
  esac
done

[ -n "$BIN" ] || { echo "rig-check: --binary is required" >&2; exit 2; }
FAIL=0

# 1. the binary exists and (optionally) its hash matches the expectation
[ -x "$BIN" ] || { echo "FAIL: $BIN is not executable" >&2; FAIL=1; }
if [ -n "$EXPECT_HASH" ] && [ "$FAIL" = 0 ]; then
  ACTUAL=$(sha256sum "$BIN" | cut -d' ' -f1)
  if [ "$ACTUAL" != "$EXPECT_HASH" ]; then
    echo "FAIL: $BIN hash $ACTUAL != expected $EXPECT_HASH (stale binary: rebuild and re-copy)" >&2
    FAIL=1
  fi
fi

# 2. the binary is not older than the newest source it was built from
if [ -n "$SOURCES" ] && [ "$FAIL" = 0 ]; then
  NEWEST_SRC=$(find "$REPO/$SOURCES" -name '*.rs' -newer "$BIN" 2>/dev/null | head -1 || true)
  if [ -n "$NEWEST_SRC" ]; then
    echo "FAIL: $NEWEST_SRC is newer than $BIN (stale binary: rebuild)" >&2
    FAIL=1
  fi
fi

# 3. the load ceiling
if [ -n "$MAX_LOAD" ]; then
  LOAD=$(cut -d' ' -f1 /proc/loadavg)
  PASS=$(python3 -c "print(1 if $LOAD <= $MAX_LOAD else 0)")
  if [ "$PASS" != 1 ]; then
    echo "FAIL: load $LOAD > ceiling $MAX_LOAD (the measurement would measure the box, not the code)" >&2
    FAIL=1
  fi
fi

# 4. the ports are free
if [ -n "$PORTS" ] && command -v ss >/dev/null; then
  START=${PORTS%-*}; END=${PORTS#*-}
  for p in $(seq "$START" "$END"); do
    if ss -uln | grep -q ":$p "; then
      echo "FAIL: udp port $p is already bound (a leaked server from a previous run)" >&2
      FAIL=1
    fi
  done
fi

if [ "$FAIL" = 0 ]; then
  echo "rig-check: clean"
else
  echo "rig-check: the run must not start (fix the failures above)" >&2
  exit 1
fi
