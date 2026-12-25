#!/bin/bash
# The interleaved A/B runner: the single-sample ban made mechanical.
#
# Every arm runs the same number of times, interleaved (A B A B ...), so a
# slow drift of the shared box hits both arms equally. Each run writes its
# log with a metadata header (the date, the load, the arm command) so a
# later analysis can never confuse the arms or the runs.
#
# usage:
#   abrun.sh <runs-per-arm> <name-a> <cmd-a> <name-b> <cmd-b>
#
# example (the tidepool binaries):
#   abrun.sh 2 pre "./tide-pre --port 7100 ..." gov "./tide-gov --port 7100 ..."
#
# Each command runs in its own directory context; the runner only starts
# them in order and records. The commands must be self-terminating (a
# timeout inside the command is the caller's job).
set -u
RUNS=${1:?runs per arm}; shift
NA=${1:?name a}; CA=${2:?cmd a}; shift 2
NB=${1:?name b}; CB=${2:?cmd b}; shift 2
OUT=${AB_OUT:-./ab-logs}
mkdir -p "$OUT"
for i in $(seq 1 "$RUNS"); do
  for pair in "$NA|$CA" "$NB|$CB"; do
    N=${pair%%|*}; CMD=${pair#*|}
    F="$OUT/$N-$i.log"
    {
      echo "# arm=$N run=$i date=$(date -Is) load=$(cut -d' ' -f1 /proc/loadavg) host=$(hostname)"
      echo "# cmd=$CMD"
    } > "$F"
    echo "=== $N run $i -> $F"
    bash -c "$CMD" >> "$F" 2>&1
  done
done
echo "done: $RUNS runs per arm in $OUT"
